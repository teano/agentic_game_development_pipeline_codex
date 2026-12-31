"""C44: check the actual inputs used by the first consumer, including transient changes."""

import base64
import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from ledger.history import replay_history, validate_history
from ledger.snapshot import capture_files, checked_inputs
from ledger.workspace import Workspace, digest, encode, fingerprint
from test_decision import machine
from test_work_ledger import Fixture, SCRIPT


class SnapshotTests(Fixture):
    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]
        self.snapshot = self.op["input_snapshot"]
        self.files = {"A/data": b"old", "outside.bin": b"\0\xff"}
        for path, data in self.files.items():
            self.write(path, data)
        self.write("B/result", "stage")
        self.change(
            "r",
            "open",
            "owner",
            "open",
            note="approved",
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
            steps=[
                dict(id=k, goal="copy", areas=[k], checks=["copy"], after=after)
                for k, after in (("A", []), ("B", ["A"]), ("C", ["B"]), ("D", ["A"]))
            ],
        )
        self.change("r", "beginA", "dev", "begin", "A")
        self.job = self.change(
            "r", "submitA", "dev", "submit", "A", 1, files=list(self.files), note="ready"
        )
        self.args = "r", "B", 1, 1

    def accept(self, task, job):
        path, basis = f"{task}.json", f"{task}.txt"
        self.write(
            path,
            encode(
                dict(
                    id="copy",
                    candidate=job["candidate"],
                    trial=job["trial"],
                    total=1,
                    completed=True,
                    expected=1,
                    actual=1,
                    failed=0,
                )
            ),
        )
        self.write(basis, "expected 1, actual 1")
        self.change(
            "r",
            "review" + task,
            "qa",
            "review",
            task,
            2,
            observed=job["candidate"],
            reports=[dict(id="copy", status="PASS", automated=True, files=[path])],
            note="matched",
        )
        pin = self.op["plan_get_active"]("r", task)["items"][0]["proof_sha"]
        self.change(
            "r",
            "accept" + task,
            "owner",
            "accept",
            task,
            3,
            observed=job["candidate"],
            trial=job["trial"],
            proof_sha=pin,
            basis={basis: digest(b"expected 1, actual 1")},
            reports=[machine("copy", 1, 1, basis, trial=job["trial"])],
            note="approved",
        )

    def begin(self):
        self.accept("A", self.job)
        self.change("r", "beginB", "dev", "begin", "B")

    def test_transient_addition_and_overwrite_never_reach_child(self):
        self.begin()
        with ThreadPoolExecutor(1) as writer, checked_inputs(self.ws, *self.args) as snapshot:
            added = writer.submit(self.write, "A/new", "unexpected").result()
            changed = writer.submit(self.write, "A/data", "new").result()
            self.assertEqual(dict(snapshot.files), self.files)
            derived = fingerprint({p: digest(data) for p, data in snapshot.files})
            self.write("B/result", derived)
            added.unlink()
            changed.write_bytes(self.files["A/data"])
        self.assertEqual(self.job["candidate"], derived)
        self.change("r", "beginD", "dev", "begin", "D")
        submit = dict(
            run="r",
            request_id="submitB",
            role="dev",
            action="submit",
            task="B",
            rev=1,
            generation=1,
            files=["B/result"],
            note="derived",
        )
        other = self.snapshot("r", "D", 1, 1)["snapshot_sha"]
        for bad in ({}, dict(snapshot_sha=other)):
            with self.assertRaisesRegex(ValueError, "snapshot_sha"):
                self.change(**submit, **bad)
        submit.update(snapshot_sha=snapshot.snapshot_sha)
        job = self.change(**submit)
        self.assertTrue(self.change(**submit)["replay"])
        self.accept("B", job)
        self.change("r", "beginC", "dev", "begin", "C")
        with checked_inputs(self.ws, "r", "C", 1, 1) as child:
            self.assertEqual(dict(child.files), self.files | {"B/result": derived.encode()})
        with self.ws.connect() as db:
            validate_history(db)

    def test_addition_after_last_begin_verification(self):
        self.accept("A", self.job)
        connect = sqlite3.connect
        write = self.write

        class LateWriter(sqlite3.Connection):
            def commit(db):
                if db.total_changes:
                    write("A/late", "not accepted")
                super().commit()

        with patch.object(sqlite3, "connect", lambda *a, **k: connect(*a, factory=LateWriter, **k)):
            self.change("r", "beginB", "dev", "begin", "B")
        with self.assertRaisesRegex(ValueError, "Stale snapshot"):
            self.snapshot(*self.args)

    def test_batch_and_retest_pin_the_current_revision(self):
        self.begin()
        pin = self.snapshot(*self.args)["snapshot_sha"]
        row = dict(
            run="r",
            request_id="s",
            role="dev",
            action="submit",
            task="B",
            rev=1,
            generation=1,
            files=["B/result"],
            note="ready",
        )
        send = self.op["batch_update"]
        self.assertIn("snapshot_sha", send([row])["items"][0]["error"])
        job = send([row | dict(snapshot_sha=pin)])["items"][0]["result"]
        self.change(
            "r", "back", "owner", "return", "B", 2, observed=job["candidate"], note="retest"
        )
        retest = dict(
            run="r",
            request_id="retry",
            role="dev",
            action="retest",
            task="B",
            rev=3,
            generation=1,
            note="fresh assignment",
        )
        with self.assertRaisesRegex(ValueError, "snapshot_sha"):
            self.change(**retest, snapshot_sha=pin)
        current = self.snapshot("r", "B", 3, 1)
        self.assertNotIn("B/result", current["files"])
        result = self.change(**retest, snapshot_sha=current["snapshot_sha"])
        with self.ws.connect(True) as db:
            validate_history(db)
            seq = result["seq"]
            original = db.execute("SELECT body FROM events WHERE seq=?", (seq,)).fetchone()[0]
            event = json.loads(original)
            self.assertEqual(event.pop("snapshot_sha"), current["snapshot_sha"])
            for bad in (event, event | dict(snapshot_sha=pin)):
                db.execute("UPDATE events SET body=? WHERE seq=?", (encode(bad), seq))
                with self.assertRaises(ValueError):
                    replay_history(db)
            db.rollback()

    def test_exit_rechecks_inventory_evidence_and_assignment(self):
        self.begin()
        for path in ("A/new", "A.txt", "A.json", "outside.bin", "Docs/plan.md"):
            previous = (self.root / path).read_bytes() if (self.root / path).exists() else None
            with self.assertRaises(ValueError), checked_inputs(self.ws, *self.args):
                self.write(path, "different")
            if previous is None:
                (self.root / path).unlink()
            else:
                self.write(path, previous)
        with self.assertRaisesRegex(ValueError, "Stale snapshot"), checked_inputs(
            self.ws, *self.args
        ):
            self.change("r", "recover", "owner", "recover", "B", 1, note="restart")

    def test_cli_and_exact_project_manifest(self):
        params = dict(run="r", task="A", rev=2, generation=1)
        cli = [
            sys.executable,
            "-IB",
            str(SCRIPT),
            "--root",
            str(self.root),
            "--cache",
            str(self.cache),
            "input_snapshot",
            "--params",
            "-",
        ]
        result = json.loads(subprocess.check_output(cli, input=encode(params).encode()))
        self.assertEqual({p: base64.b64decode(v) for p, v in result["files"].items()}, self.files)
        expected = {p: digest(v) for p, v in self.files.items()}
        index = self.snapshot(**params, manifest_only=True)
        self.assertEqual(index["manifest"], expected)
        self.assertNotIn("snapshot_sha", index)
        self.assertNotIn("files", index)
        for bad in ({}, None, expected | {"extra": digest(b"")}, expected | {"A/data": "0" * 64}):
            with self.assertRaises(ValueError):
                self.snapshot(**params, manifest=bad)
        check = self.snapshot(**params, manifest=expected)
        self.assertEqual(check["snapshot_sha"], result["snapshot_sha"])
        self.assertEqual(check, self.snapshot(**params, snapshot_sha=check["snapshot_sha"]))
        for bad in (
            dict(rev=True),
            dict(generation=True),
            dict(snapshot_sha="0" * 64),
            dict(manifest_only=1),
            dict(manifest_only=True, manifest=expected),
        ):
            with self.assertRaises(ValueError):
                self.snapshot(**(params | bad))

    def test_bounded_capture_and_checkout_scope(self):
        narrow = Workspace(self.root, self.cache, ["A"])
        with self.assertRaisesRegex(ValueError, "Outside"):
            capture_files(narrow, {"outside.bin": digest(b"\0\xff")})
        with self.assertRaisesRegex(ValueError, "Too many"):
            capture_files(self.ws, {str(i): digest(b"") for i in range(501)})
        with self.write("large", b"").open("r+b") as output:
            output.truncate(32 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "32 MiB"):
            capture_files(self.ws, {"large": digest(b"")})
