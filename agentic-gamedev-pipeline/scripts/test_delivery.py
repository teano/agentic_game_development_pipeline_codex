"""Lost sender and dispatcher, clean restart, integrity and revocation tests."""

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch

from ledger import delivery, history, storage, workflow
from ledger.workspace import Workspace, encode
from test_decision import machine
from test_work_ledger import BUNDLE, SCRIPT, Fixture


class DeliveryTests(Fixture):
    def setUp(self):
        super().setUp()
        self.cli = [
            sys.executable,
            "-I",
            "-B",
            str(SCRIPT),
            "--root",
            str(self.root),
            "--cache",
            str(self.cache),
            "--params",
            "-",
        ]
        steps = [dict(id=name, goal="test", checks=["case"], areas=[name]) for name in "AB"]
        workflow.change(self.ws, "r", "open", "owner", "open", note="approved", steps=steps)
        self.commands = [
            dict(
                run="r",
                task=name,
                role="dev",
                action="begin",
                generation=1,
                rev=0,
                request_id="start-" + name,
                note="Индивидуальный текст " + name,
            )
            for name in "AB"
        ]
        self.ids = [dict(run="r", request_id=c["request_id"]) for c in self.commands]

    def invoke(self, op, items):
        result = subprocess.run(
            self.cli + [op],
            input=encode(dict(items=items)).encode(),
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["items"]

    def grant(self, ref, **overrides):
        path = "Docs/" + ref["request_id"] + ".json"
        data = dict(delivery=ref["delivery"], authorized=True, effect="confirmed")
        self.write(path, encode(dict(data, **overrides)))
        return dict(ref, approval=path)

    def test_loss_before_and_after_commit(self):
        refs = self.invoke("prepare_delivery", self.commands)
        effect = self.root / "effects.log"
        # Separate, disposable sender records a durable outside effect before sending.
        sender = """
import os, sys, time
line = sys.stdin.buffer.readline()
with open(sys.argv[1], "ab") as f:
    f.write(b"sent\\n")
    f.flush()
    os.fsync(f.fileno())
sys.stdout.buffer.write(line)
sys.stdout.buffer.flush()
time.sleep(60)
"""
        writer = """
import sys, time
sys.path.insert(0, sys.argv.pop(1))
stage = sys.argv.pop(1)
import work_ledger
from ledger import history, dispatch

def pause():
    print("halt", flush=True)
    time.sleep(60)

if stage == "before":
    seal = history.seal
    def block(db, version):
        result = seal(db, version)
        if db.execute("SELECT COUNT(*) FROM events").fetchone()[0]:
            pause()
        return result
    history.seal = block
else:
    commit = dispatch.dispatch_batch
    def block(ws, items):
        commit(ws, items)
        pause()
    dispatch.dispatch_batch = block
work_ledger.main()
"""
        for stage, cmd in zip(["before", "after"], self.commands):
            args = self.cli[:3] + ["-c", writer, str(BUNDLE), stage] + self.cli[4:] + ["dispatch"]
            with subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            ) as dispatcher, subprocess.Popen(
                self.cli[:3] + ["-c", sender, str(effect)],
                stdin=subprocess.PIPE,
                stdout=dispatcher.stdin,
            ) as child:
                watchdog = threading.Timer(25, dispatcher.kill)
                watchdog.start()
                try:
                    child.stdin.write((encode(cmd) + "\n").encode())
                    child.stdin.flush()
                    self.assertEqual(dispatcher.stdout.readline().strip(), b"halt")
                    self.assertIsNone(child.poll())
                finally:
                    watchdog.cancel()
                    dispatcher.kill()
                    child.kill()
                for proc in (child, dispatcher):
                    self.assertNotEqual(proc.wait(timeout=10), 0)
        rows = self.invoke("reconcile_delivery", self.ids)
        self.assertEqual([r["command"] for r in rows], self.commands)
        self.assertEqual([r["status"] for r in rows], ["missing", "found"])
        authorized = [self.grant(ref) for ref in refs]
        final = self.invoke("resume_delivery", authorized)
        self.assertTrue(all(r["event_current"] for r in final))
        self.assertEqual(self.invoke("resume_delivery", authorized), final)
        self.assertEqual(effect.read_bytes(), b"sent\nsent\n")
        with self.ws.connect() as db:
            history.validate_history(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 2)

    def test_changed_approval_or_generation_blocks_only_its_command(self):
        a, b = delivery.prepare_delivery(self.ws, self.commands)["items"]
        for invalid in [
            dict(authorized=False),
            dict(authorized=1),
            dict(effect="unknown"),
            dict(delivery=b["delivery"]),
        ]:
            refs = [self.grant(a, **invalid)]
            row = delivery.resume_delivery(self.ws, refs)["items"][0]
            self.assertEqual(row["status"], "missing")
            self.assertIn("error", row)
        workflow.change(self.ws, "r", "rotate", "owner", "recover", "A", 0, 1, note="stopped")
        rows = delivery.resume_delivery(self.ws, [self.grant(a), self.grant(b)])["items"]
        self.assertEqual([r["status"] for r in rows], ["missing", "found"])
        self.assertIn("Obsolete", rows[0]["error"])

    def test_exact_identity_scope_and_import(self):
        refs = delivery.prepare_delivery(self.ws, self.commands)["items"]
        self.assertEqual(delivery.prepare_delivery(self.ws, self.commands)["items"], refs)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            delivery.prepare_delivery(self.ws, [dict(self.commands[0], note="replaced")])
        with self.assertRaisesRegex(ValueError, "Unknown delivery"):
            delivery.reconcile_delivery(self.ws, [dict(refs[0], delivery=refs[1]["delivery"])])
        other = Workspace(self.root, self.cache, includes=["Docs"])
        shutil.copyfile(self.ws.store / storage.DATABASE, other.store / storage.DATABASE)
        with self.assertRaisesRegex(ValueError, "scope"):
            delivery.reconcile_delivery(other, refs)
        shutil.copyfile(self.ws.store / storage.DATABASE, other.store / storage.LEGACY_DATABASE)
        with self.assertRaisesRegex(ValueError, "history"):
            Workspace(
                self.root,
                self.temp / "wrong",
                includes=["Docs"],
                migrate=True,
                legacy_dir=self.cache,
            )
        shutil.copyfile(self.ws.store / storage.DATABASE, self.ws.store / storage.LEGACY_DATABASE)
        moved = Workspace(self.root, self.temp / "restored", migrate=True, legacy_dir=self.cache)
        self.assertEqual(
            delivery.reconcile_delivery(moved, refs), delivery.reconcile_delivery(self.ws, refs)
        )
        with closing(sqlite3.connect(self.ws.store / storage.DATABASE)) as db, db:
            db.execute("UPDATE deliveries SET body='{}'")
        with self.assertRaisesRegex(ValueError, "checksum"):
            delivery.resume_delivery(self.ws, [self.grant(refs[0])])

    def test_legacy_first_save_and_group_rollback(self):
        with closing(sqlite3.connect(self.ws.store / storage.DATABASE)) as db, db:
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=3")
            db.execute("UPDATE integrity SET digest=?", (history.checksum(db, 3),))
        with self.assertRaises(ValueError):
            delivery.prepare_delivery(self.ws, [self.commands[0], dict(self.commands[1], rev=7)])
        with self.ws.connect() as db:
            self.assertEqual(history.schema_version(db), 3)
        delivery.prepare_delivery(self.ws, self.commands)
        with self.ws.connect() as db:
            history.validate_history(db)
            self.assertEqual(history.schema_version(db), 4)

    def test_cli_batch_and_dispatch_save_before_receipt(self):
        batch = self.invoke("batch_update", self.commands[:1])
        result = subprocess.run(
            self.cli + ["dispatch"],
            input=(encode(self.commands[1]) + "\n").encode(),
            capture_output=True,
            timeout=30,
            check=True,
        )
        replies = batch + [json.loads(result.stdout)]
        rows = self.invoke("reconcile_delivery", self.ids)
        self.assertEqual([r["delivery"] for r in rows], [r["delivery"] for r in replies])
        self.assertEqual([r["command"] for r in rows], self.commands)

    def test_qa_receipt_change_and_parallel_resumption(self):
        workflow.change(self.ws, **self.commands[0])
        self.write("A/x", "source")
        task = workflow.change(
            self.ws, "r", "submit", "dev", "submit", "A", 1, 1, note="submitted", files=["A/x"]
        )
        evidence = self.write("QA/check.txt", "success")
        command = dict(
            self.commands[0],
            action="review",
            request_id="review",
            rev=2,
            role="qa",
            observed=task["candidate"],
            reports=[
                dict(
                    id="case",
                    status="PASS",
                    observation="checked",
                    files=["QA/check.txt"],
                    expected="ok",
                    actual="ok",
                )
            ],
        )
        ref = delivery.prepare_delivery(self.ws, [command])["items"][0]
        grant = self.grant(ref)
        evidence.write_bytes(b"changed")
        row = delivery.resume_delivery(self.ws, [grant])["items"][0]
        self.assertIn("Changed delivery", row["error"])
        evidence.write_bytes(b"success")
        with ThreadPoolExecutor(2) as pool:
            outcomes = list(
                pool.map(lambda _: delivery.resume_delivery(self.ws, [grant]), range(2))
            )
        for result in outcomes:
            self.assertEqual(result["items"][0]["current"]["phase"], "HOLD")
        with self.ws.connect() as db:
            history.validate_history(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 3)

    def test_grant_held_through_commit(self):
        ref = self.grant(delivery.prepare_delivery(self.ws, self.commands[:1])["items"][0])
        path = self.root / ref["approval"]
        seal = history.seal
        attempts = []

        def check(db, version):
            attempts.append(True)
            if os.name == "nt":
                with self.assertRaises(PermissionError):
                    path.write_text("{}")
            else:
                path.write_text("{}")
            return seal(db, version)

        with patch.object(history, "seal", check):
            if os.name == "nt":
                self.assertEqual(
                    delivery.resume_delivery(self.ws, [ref])["items"][0]["status"], "found"
                )
            else:
                with self.assertRaisesRegex(ValueError, "changed"):
                    delivery.resume_delivery(self.ws, [ref])
        self.assertEqual(attempts, [True])

    def test_prepared_identity_and_inputs_cannot_change_through_other_writers(self):
        def refused(command, reason):
            with self.assertRaisesRegex(ValueError, reason):
                workflow.change(self.ws, **command)
            with self.assertRaisesRegex(ValueError, reason):
                delivery.prepare_delivery(self.ws, [command])
            result = self.invoke("batch_update", [command])[0]
            self.assertIn(reason, result["error"])
            stream = subprocess.run(
                self.cli + ["dispatch"],
                input=(encode(command) + "\n").encode(),
                capture_output=True,
                timeout=30,
                check=True,
            )
            self.assertIn(reason, json.loads(stream.stdout)["error"])

        command = self.commands[0]
        delivery.prepare_delivery(self.ws, [command])
        refused(dict(command, task="B"), "Conflicting")
        original = delivery.reconcile_delivery(self.ws, self.ids[:1])["items"][0]
        self.assertEqual(original["command"], command)
        self.assertEqual(original["status"], "missing")
        workflow.change(self.ws, **command)
        self.write("A/x", "before")
        submit = dict(command, request_id="s", action="submit", rev=1, files=["A/x"])
        ref = delivery.prepare_delivery(self.ws, [submit])["items"][0]
        self.write("A/x", "after")
        refused(submit, "Changed delivery")
        row = delivery.resume_delivery(self.ws, [self.grant(ref)])["items"][0]
        self.assertEqual(row["status"], "missing")

    def test_invalid_prepare_and_cli_limits(self):
        a, b = self.commands
        with self.assertRaises(TypeError):
            self.op["prepare_delivery"](items=[a], brief="0" * 64)
        for changes in [
            dict(action="unknown"),
            dict(role="writer"),
            dict(role="qa", action="review"),
            dict(action="ack"),
            dict(role="owner", action="accept", basis={"Docs/plan.md": "0" * 64}),
            dict(note="X" * delivery.MAX_LINE),
        ]:
            with self.assertRaises(ValueError):
                delivery.prepare_delivery(self.ws, [b, dict(a, **changes)])
        with self.ws.connect() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0], 0)
        rows = self.invoke("batch_update", [dict(a, note="X" * delivery.MAX_LINE), b])
        self.assertIn("1 MiB", rows[0]["error"])
        self.assertIn("result", rows[1])

    def test_independent_store_never_inherits_a_grant(self):
        original = delivery.prepare_delivery(self.ws, self.commands)["items"][0]
        other = Workspace(self.root, self.temp / "independent")
        steps = [dict(id=name, goal="test", checks=["case"], areas=[name]) for name in "AB"]
        workflow.change(other, "r", "open", "owner", "open", note="different approval", steps=steps)
        copy = delivery.prepare_delivery(other, self.commands)["items"][0]
        self.assertNotEqual(original["delivery"], copy["delivery"])
        with self.assertRaisesRegex(ValueError, "Unknown delivery"):
            delivery.resume_delivery(other, [self.grant(original)])
        row = delivery.resume_delivery(
            other, [dict(copy, approval=self.grant(original)["approval"])]
        )["items"][0]
        self.assertEqual(row["status"], "missing")

    def test_rollback_between_reconciliation_and_recording_loses_authority(self):
        path = self.ws.store / storage.DATABASE
        previous = path.read_bytes()
        grant = self.grant(delivery.prepare_delivery(self.ws, self.commands)["items"][0])
        reconcile = delivery._reconcile

        def rollback(ws, sources):
            rows = reconcile(ws, sources)
            if not getattr(rollback, "done", False):
                path.write_bytes(previous)
                rollback.done = True
            return rows

        with patch.object(delivery, "_reconcile", rollback):
            row = delivery.resume_delivery(self.ws, [grant])["items"][0]
        self.assertIn("no longer present", row["error"])
        self.assertEqual(row["status"], "missing")

    def test_numeric_expansion_exceeds_limit_before_dispatch_and_batch(self):
        a, b = self.commands
        raw = (encode(a)[:-1] + ',"reports":[' + ",".join(["1e6"] * 110000) + "]}").encode()
        self.assertLess(len(raw), delivery.MAX_LINE)
        self.assertGreater(len(encode(json.loads(raw)).encode()), delivery.MAX_LINE)
        for op, payload in (
            ("batch_update", b'{"items":[' + raw + b"]}"),
            ("dispatch", raw + b"\n" + encode(b).encode() + b"\n"),
        ):
            result = subprocess.run(
                self.cli + [op], input=payload, capture_output=True, timeout=30, check=True
            )
            if op == "dispatch":
                first, second = map(json.loads, result.stdout.splitlines())
                self.assertIn("result", second)
            else:
                first = json.loads(result.stdout)["items"][0]
            self.assertIn("1 MiB", first["error"])
            self.assertNotIn("result", first)
            with self.ws.connect() as db:
                self.assertEqual(workflow.load(db, "r")["tasks"]["A"]["rev"], 0)

    def test_interrupted_automatic_save_is_not_an_explicit_preparation(self):
        with patch.object(delivery.batch, "batch_update", side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                delivery.saved_batch(self.ws, self.commands)
        with self.assertRaisesRegex(ValueError, "reconcile_delivery"):
            delivery.prepare_delivery(self.ws, self.commands)
        self.assertEqual(
            delivery.reconcile_delivery(self.ws, self.ids)["items"][0]["status"], "missing"
        )

    def test_only_one_sender_can_prepare_a_live_assignment(self):
        a = self.commands[0]
        b = dict(a, request_id="other-sender", note="different sender")
        with self.assertRaisesRegex(ValueError, "already prepared"):
            delivery.prepare_delivery(self.ws, [a, b])
        barrier = threading.Barrier(2)

        def prepare(cmd):
            barrier.wait(timeout=10)
            return subprocess.run(
                self.cli + ["prepare_delivery"],
                capture_output=True,
                input=encode(dict(items=[cmd])).encode(),
                timeout=30,
            )

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(prepare, [a, b]))
        self.assertEqual(sorted(r.returncode for r in results), [0, 2])
        winner = next(r for r in results if r.returncode == 0)
        loser = next(r for r in results if r.returncode != 0)
        self.assertIn(b"already prepared", loser.stderr)
        ref = json.loads(winner.stdout)["items"][0]
        self.assertEqual(self.invoke("resume_delivery", [self.grant(ref)])[0]["status"], "found")

    def test_owner_can_replace_a_stopped_sender(self):
        a = self.commands[0]
        old = delivery.prepare_delivery(self.ws, [a])["items"][0]
        workflow.change(self.ws, "r", "replace", "owner", "recover", "A", 0, 1, note="stopped")
        fresh = dict(a, request_id="replacement", rev=1, generation=2)
        new = delivery.prepare_delivery(self.ws, [fresh])["items"][0]
        rows = delivery.resume_delivery(self.ws, [self.grant(old), self.grant(new)])["items"]
        self.assertEqual([r["status"] for r in rows], ["missing", "found"])

    def test_prepared_begin_cannot_follow_a_replaced_supplier(self):
        change = self.op["plan_update_step"]
        steps = [
            dict(id="A", goal="supplier", areas=["src"], checks=["case"]),
            dict(id="B", goal="consumer", areas=["out"], checks=["case"], after=["A"]),
        ]
        change("dep", "open", "owner", "open", steps=steps, note="approved")
        cmd = dict(self.commands[1], run="dep")
        for generation, rev in [(1, 0), (2, 5)]:

            def act(role, action, offset, **kwargs):
                return change(
                    "dep",
                    action + str(generation),
                    role,
                    action,
                    "A",
                    rev + offset,
                    generation,
                    note=action,
                    **kwargs
                )

            act("dev", "begin", 0)
            self.write("src/data", str(generation))
            job = act("dev", "submit", 1, files=["src/data"])
            trial, candidate = job["trial"], job["candidate"]
            self.write(
                "qa.json",
                encode(
                    dict(
                        id="case",
                        completed=True,
                        total=1,
                        failed=0,
                        trial=trial,
                        candidate=candidate,
                        actual=1,
                        expected=1,
                    )
                ),
            )
            act(
                "qa",
                "review",
                2,
                observed=candidate,
                reports=[dict(id="case", status="PASS", files=["qa.json"])],
            )
            proof = self.op["plan_get_active"]("dep", "A")["items"][0]["proof_sha"]
            act(
                "owner",
                "accept",
                3,
                observed=candidate,
                trial=trial,
                proof_sha=proof,
                basis={"Docs/plan.md": self.ws.hash_file("Docs/plan.md")},
                reports=[machine("case", 1, 1, "Docs/plan.md", trial=trial)],
            )
            if generation == 1:
                ref = delivery.prepare_delivery(self.ws, [cmd])["items"][0]
                act("owner", "return", 4, observed=candidate)
        with self.assertRaisesRegex(ValueError, "Changed delivery"):
            change(**cmd)
        row = delivery.resume_delivery(self.ws, [self.grant(ref)])["items"][0]
        self.assertIn("Changed delivery", row["error"])
        fresh = dict(cmd, request_id="new-consumer")
        delivery.prepare_delivery(self.ws, [fresh])
        self.assertEqual(change(**fresh)["phase"], "WRITING")
