"""Batch writes and real process termination on disposable, isolated ledgers."""

import io
import json
import os
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from ledger import history, workflow
from ledger.batch import batch_update, dispatch_batch
from ledger.workspace import Rejected, Workspace, digest
from test_decision import machine
from test_work_ledger import Fixture


class BatchTests(Fixture):
    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]
        self.paths = ["Docs/plan.md", "Docs/decision.md", "A/file", "QA/A.json"]
        self.write("Docs/decision.md", "approved")
        self.write("QA/actual.txt", "all expected, all true")
        self.basis = {
            "Docs/decision.md": digest(b"approved"),
            "QA/actual.txt": digest(b"all expected, all true"),
        }

    def plan(self, names="AB", after=None):
        steps = []
        for name in names:
            self.write(f"{name}/file", name)
            steps.append(
                dict(
                    id=name,
                    after=(after or {}).get(name, []),
                    goal="verify",
                    checks=["case"],
                    areas=[name],
                )
            )
        self.change(
            "r",
            "open",
            "owner",
            "open",
            steps=steps,
            note="Approved",
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
        )

    def command(self, name, action="begin", rev=0, role="dev", **extra):
        return dict(
            run="r",
            request_id=name + action,
            task=name,
            role=role,
            action=action,
            rev=rev,
            generation=1,
            note=action,
            **extra,
        )

    def send(self, items):
        return batch_update(self.ws, items)["items"]

    def decisions(self, names="AB"):
        self.plan(names)
        for row in self.send([self.command(name) for name in names]):
            self.assertEqual(row["result"]["phase"], "WRITING")
        receipts = self.send(
            [self.command(name, "submit", 1, files=[name + "/file"]) for name in names]
        )
        reviews = []
        accepts = []
        for name, row in zip(names, receipts):
            task = row["result"]
            path = f"QA/{name}.json"
            self.write(
                path,
                json.dumps(
                    dict(
                        id="case",
                        completed=True,
                        total=1,
                        expected=True,
                        actual=True,
                        failed=0,
                        trial=task["trial"],
                        candidate=task["candidate"],
                    )
                ),
            )
            reports = [dict(id="case", status="PASS", automated=True, files=[path])]
            reviews.append(
                self.command(name, "review", 2, "qa", observed=task["candidate"], reports=reports)
            )
            accepts.append(
                self.command(
                    name,
                    "accept",
                    3,
                    "owner",
                    observed=task["candidate"],
                    trial=task["trial"],
                    basis=self.basis,
                    reports=[machine("case", True, True, *self.basis, trial=task["trial"])],
                )
            )
        for row in self.send(reviews):
            self.assertEqual(row["result"]["phase"], "HOLD")
        by_name = {r["task"]: r for r in self.op["plan_get_active"]("r", limit=30)["items"]}
        for decision in accepts:
            decision["proof_sha"] = by_name[decision["task"]]["proof_sha"]
        return accepts

    def audit(self, expected):
        with self.ws.connect() as db:
            history.validate_history(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM events").fetchone()[0], expected)

    def test_limit_order_validation_and_single_compatibility(self):
        self.plan("ABCDEFGHIJKL")
        commands = [self.command(name) for name in "LKJIHGFEDCBA"]
        for invalid in [[], {}, commands + commands]:
            with self.assertRaises(ValueError):
                self.send(invalid)
        with patch.object(history, "verify", wraps=history.verify) as verify, patch.object(
            history, "seal", wraps=history.seal
        ) as seal:
            rows = self.send(commands)
            self.assertEqual(verify.call_count, 1)
            self.assertEqual(seal.call_count, 1)
        self.assertEqual([r["result"]["seq"] for r in rows], list(range(1, 13)))
        self.assertEqual(self.change(**commands[0])["receipt"], rows[0]["result"])
        self.assertIn("error", self.send([dict(commands[0], note="other")])[0])
        self.audit(12)

    def test_independent_items_and_common_predecessor(self):
        self.plan("ABC", {"B": ["A"], "C": ["A"]})
        a, b, c = [self.command(name) for name in "ABC"]
        rows = self.send([a, b, a, None, dict(c, rev=False), dict(c, role="owner")])
        self.assertEqual([i for i, r in enumerate(rows) if "error" in r], [1, 2, 3, 4, 5])
        self.assertIn("independent", rows[1]["error"])
        self.audit(1)

    def test_common_parent_does_not_make_siblings_dependent(self):
        self.plan("ABC", {"B": ["A"], "C": ["A"]})
        self.change(**self.command("A"))
        submit = self.change(**self.command("A", "submit", 1, files=["A/file"]))
        path = "QA/A.json"
        self.write(
            path,
            json.dumps(
                dict(
                    id="case",
                    completed=True,
                    total=1,
                    expected=True,
                    actual=True,
                    failed=0,
                    trial=submit["trial"],
                    candidate=submit["candidate"],
                )
            ),
        )
        self.change(
            **self.command(
                "A",
                "review",
                2,
                "qa",
                observed=submit["candidate"],
                reports=[dict(id="case", status="PASS", files=[path])],
            )
        )
        a = self.command(
            "A",
            "accept",
            3,
            "owner",
            observed=submit["candidate"],
            trial=submit["trial"],
            basis=self.basis,
            proof_sha=self.op["plan_get_active"]("r", "A")["items"][0]["proof_sha"],
        )
        a["reports"] = [machine("case", True, True, *self.basis, trial=submit["trial"])]
        b, c = self.command("B"), self.command("C")
        self.assertIn("independent", self.send([a, b])[1]["error"])
        self.write("Docs/decision.md", "withdrawn")
        self.assertTrue(all("error" in row for row in self.send([b, c])))
        self.write("Docs/decision.md", "approved")
        self.assertTrue(all("result" in row for row in self.send([b, c])))
        self.audit(6)

    def test_invalid_decisions_rollback_individually(self):
        items = self.decisions("ABCDEFGH")
        del items[0]["basis"]
        items[1]["generation"] = 2
        items[2]["observed"] = "wrong"
        self.write("D/file", "wrong")
        self.write("QA/E.json", "{}")
        items[5]["basis"] = {**self.basis, "Docs/decision.md": digest(b"another")}
        items[6]["role"] = "qa"
        rows = self.send(items)
        self.assertEqual([r["request_id"] for r in rows if "result" in r], ["Haccept"])
        self.assertIn("Docs/decision.md", rows[5]["error"])
        self.audit(25)

    def test_basis_cannot_replace_manual_confirmation(self):
        self.plan("A")
        self.change(**self.command("A"))
        submit = self.change(**self.command("A", "submit", 1, files=["A/file"]))
        self.write("QA/A.txt", "expected")
        review = self.command(
            "A",
            "review",
            2,
            "qa",
            observed=submit["candidate"],
            reports=[
                dict(
                    id="case",
                    status="PASS",
                    files=["QA/A.txt"],
                    observation="read A",
                    expected="expected",
                    actual="expected",
                )
            ],
        )
        self.assertEqual(self.send([review])[0]["result"]["phase"], "HOLD")
        accept = self.command(
            "A",
            "accept",
            3,
            "owner",
            observed=submit["candidate"],
            trial=submit["trial"],
            basis=self.basis,
            proof_sha=self.op["plan_get_active"]("r", "A")["items"][0]["proof_sha"],
        )
        self.assertIn("independent", self.send([accept])[0]["error"])
        accept["basis"] = {
            "QA/A.txt": digest(b"expected"),
            "Docs/decision.md": digest(b"approved"),
        }
        accept["reports"] = [
            dict(
                id="case",
                trial=submit["trial"],
                actual="expected",
                files={"QA/A.txt": digest(b"expected")},
                source="QA/A.txt line 1",
                sources=list(accept["basis"]),
                reviewer="qa-2",
            )
        ]
        self.assertEqual(self.send([accept])[0]["result"]["phase"], "ACCEPTED")
        self.audit(4)

    def test_independent_runs_and_acknowledgements(self):
        self.plan("A")
        self.change(
            "other",
            "open",
            "owner",
            "open",
            steps=[dict(id="A", goal="other", checks=["case"], areas=["A"])],
            note="other",
        )
        begin = self.command("A")
        rows = self.send([begin, dict(begin, run="other"), dict(begin, run="absent")])
        self.assertEqual([r["result"]["seq"] for r in rows[:2]], [1, 1])
        self.assertIn("Unknown run", rows[-1]["error"])
        ack = self.command("A", "ack", 1, event=1)
        rows = self.send([ack, dict(ack, run="other", role="owner")])
        self.assertEqual(rows[0]["result"]["acknowledged"], 1)
        self.assertIn("error", rows[1])
        self.assertTrue(self.send([ack])[0]["result"]["replay"])
        self.audit(2)

    def test_invalid_path_and_nested_command_are_local_rejections(self):
        from ledger.dispatch import dispatch

        self.plan()
        self.send([self.command("A"), self.command("B")])
        invalid = self.command("A", "submit", 1, files=["*?invalidpath"])
        valid = self.command("B", "submit", 1, files=["B/file"])
        nested = "leaf"
        for _ in range(550):
            nested = [nested]
        entries = [invalid, dict(valid, task=nested), dict(valid, reports=nested), valid]
        source = io.BytesIO(b"".join(json.dumps(item).encode() + b"\n" for item in entries))
        out = io.StringIO()
        dispatch(self.ws, source, out)
        rows = [json.loads(line) for line in out.getvalue().splitlines()]
        self.assertEqual(["error" in row for row in rows], [True, True, True, False])
        self.audit(3)

    def test_single_accept_lock_survives_until_commit(self):
        a, b = self.decisions()
        real = sqlite3.connect
        calls = []
        test = self

        class Probe(sqlite3.Connection):
            def commit(self):
                if os.name == "nt":
                    with test.assertRaises(PermissionError):
                        test.write("QA/A.json", "changed")
                    calls.append(True)
                super().commit()

        with patch.object(
            sqlite3, "connect", lambda *args, **kwargs: real(*args, factory=Probe, **kwargs)
        ):
            self.assertEqual(self.change(**a)["phase"], "ACCEPTED")
        if os.name == "nt":
            self.assertEqual(calls, [True])
        self.assertEqual(self.change(**b)["phase"], "ACCEPTED")
        self.assertTrue(self.send([b])[0]["result"]["replay"])
        self.audit(8)

    def test_trial_and_proof_bind_owner_decisions(self):
        old = self.decisions("A")[0]
        self.ws = Workspace(self.root, self.temp / "other-cache")
        from ledger import operations

        self.op = operations(self.ws)
        self.change = self.op["plan_update_step"]
        new = self.decisions("A")[0]
        self.assertEqual(old["observed"], new["observed"])
        self.assertNotEqual(old["trial"], new["trial"])
        for invalid in [old, dict(new, trial=None), dict(new, trial=old["trial"])]:
            self.assertIn("trial", self.send([invalid])[0]["error"])
            with self.assertRaisesRegex(ValueError, "trial"):
                self.change(**invalid)
        for invalid in [
            dict(new, proof_sha=old["proof_sha"]),
            {k: v for k, v in new.items() if k != "proof_sha"},
        ]:
            self.assertIn("proof_sha", self.send([invalid])[0]["error"])
        self.assertEqual(self.send([new])[0]["result"]["phase"], "ACCEPTED")
        self.audit(4)

    def test_rollback_to_same_trial_cannot_reuse_decision_for_different_qa(self):
        self.plan("A")
        self.change(**self.command("A"))
        submit = self.change(**self.command("A", "submit", 1, files=["A/file"]))
        path = self.ws.store / "ledger.sqlite3"
        checkpoint = path.read_bytes()

        def review(count):
            self.write(
                "QA/A.json",
                json.dumps(
                    dict(
                        id="case",
                        completed=True,
                        total=count,
                        expected=[True] * count if count > 1 else True,
                        actual=[True] * count if count > 1 else True,
                        failed=0,
                        trial=submit["trial"],
                        candidate=submit["candidate"],
                    )
                ),
            )
            self.change(
                **self.command(
                    "A",
                    "review",
                    2,
                    "qa",
                    observed=submit["candidate"],
                    reports=[dict(id="case", status="PASS", files=["QA/A.json"])],
                )
            )
            return self.op["plan_get_active"]("r", "A")["items"][0]

        before = review(12)
        decision = self.command(
            "A",
            "accept",
            3,
            "owner",
            observed=before["candidate"],
            trial=before["trial"],
            basis=self.basis,
            proof_sha=before["proof_sha"],
            reports=[machine("case", [True] * 12, [True] * 12, *self.basis, trial=before["trial"])],
        )
        self.assertEqual(self.send([decision])[0]["result"]["phase"], "ACCEPTED")
        path.write_bytes(checkpoint)
        after = review(1)
        self.assertEqual(before["trial"], after["trial"])
        self.assertNotEqual(before["proof_sha"], after["proof_sha"])
        self.assertIn("proof_sha", self.send([decision])[0]["error"])
        self.audit(3)

    def test_historical_request_hash_does_not_gain_new_optional_fields(self):
        from ledger.workspace import fingerprint

        a = self.decisions("A")[0]
        for field in ("basis", "trial", "proof_sha", "reports"):
            del a[field]
        with self.assertRaisesRegex(ValueError, "trial"):
            self.change(**a)
        body = dict(a, files=None, reports=None, steps=None, plan="", event=0, plan_sha="")
        self.assertEqual(workflow.request_body(self.ws, a), body)
        self.assertEqual(fingerprint(workflow.request_body(self.ws, a)), fingerprint(body))

    def test_basis_change_replay_and_return(self):
        a, b = self.decisions()
        result = self.send([a])[0]["result"]
        self.write("Docs/decision.md", "withdrawn")
        replay, rejected = self.send([a, b])
        self.assertEqual(replay["result"]["receipt"], result)
        self.assertTrue(replay["result"]["current"]["affected"])
        self.assertIn("error", rejected)
        changed = dict(a, basis={"Docs/decision.md": digest(b"withdrawn")})
        self.assertIn("Conflicting", self.send([changed])[0]["error"])
        self.change(**self.command("A", "return", 4, "owner", observed=a["observed"]))
        now = self.send([a])[0]["result"]
        self.assertEqual(now["current"]["phase"], "REPAIR")
        self.assertFalse(now["current"]["affected"])
        self.audit(8)

    def test_replay_uses_final_state_and_concurrent_writers_do_not_duplicate(self):
        a, b = self.decisions()
        with ThreadPoolExecutor(max_workers=4) as pool:
            groups = list(pool.map(self.send, [[a, b]] * 4))
        for i in [0, 1]:
            self.assertEqual(sum(bool(g[i]["result"].get("replay")) for g in groups), 3)
        self.audit(8)
        row = self.send([a, self.command("B", "return", 4, "owner", observed=b["observed"])])[0]
        self.assertFalse(row["result"]["ready"])
        self.assertEqual(row["result"]["current_seq"], 9)

    def test_corruption_stops_all_writes(self):
        self.plan()
        with closing(sqlite3.connect(self.ws.store / "ledger.sqlite3")) as db, db:
            db.execute("UPDATE requests SET hash='broken'")
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.send([self.command("A"), self.command("B")])

    def test_savepoint_and_unexpected_failure_after_writes(self):
        self.plan()
        original = workflow.write
        for error in (ValueError, RuntimeError, sqlite3.OperationalError, Rejected):

            def inject(*args, **kwargs):
                result = original(*args, **kwargs)
                if kwargs["task"] == "B":
                    raise error("unexpected")
                return result

            with patch.object(workflow, "write", inject):
                items = [self.command("A"), self.command("B")]
                if error is Rejected:
                    self.assertIn("error", self.send(items)[1])
                    self.audit(1)
                else:
                    with self.assertRaises(error):
                        self.send(items)
                    self.audit(0)

    def test_dispatch_preserves_incompatible_suffix(self):
        self.plan()
        a, b = self.command("A"), self.command("B")
        submit = self.command("A", "submit", 1, files=["A/file"])
        self.assertEqual(len(dispatch_batch(self.ws, [a, submit, b])), 1)
        self.audit(1)
        self.assertEqual(len(dispatch_batch(self.ws, [submit, b])), 2)
        self.audit(3)

    def test_unexpected_error_during_freshness_check_stops_all_items(self):
        items = self.decisions()
        original = self.ws.read_digest

        def inject(rel, **kwargs):
            if rel == "B/file":
                raise ValueError("unexpected failure")
            return original(rel, **kwargs)

        with patch.object(self.ws, "read_digest", inject), self.assertRaisesRegex(
            ValueError, "unexpected"
        ):
            self.send(items)
        self.audit(6)

    def test_original_requests_survive_mutation_by_caller(self):
        a, b = self.decisions()
        original = workflow.write

        def inject(*args, **kwargs):
            self.basis.clear()
            return original(*args, **kwargs)

        with patch.object(workflow, "write", inject):
            self.assertTrue(all("result" in r for r in self.send([a, b])))
        self.audit(8)

    def test_new_area_member_after_seal_aborts_batch(self):
        items = self.decisions()
        original = history.seal

        def add(*args):
            original(*args)
            self.write("A/extra", "unreviewed")

        with patch.object(history, "seal", add), self.assertRaisesRegex(ValueError, "A/extra"):
            self.send(items)
        self.audit(6)

    def test_inputs_pinned_through_seal(self):
        items = self.decisions()
        original = history.seal

        def attempt(*args):
            original(*args)
            for path in self.paths:
                if os.name == "nt":
                    with self.assertRaises(PermissionError):
                        self.write(path, "changed")
                    with self.assertRaises(PermissionError):
                        self.write("replace", "changed").replace(self.root / path)
                else:
                    self.write(path, "changed")

        with patch.object(history, "seal", attempt):
            if os.name == "nt":
                self.assertTrue(all("result" in row for row in self.send(items)))
                self.audit(8)
            else:
                with self.assertRaises(ValueError):
                    self.send(items)
                self.audit(6)

    def test_process_exit_at_commit_boundary(self):
        items = self.decisions()
        program = """
import json, os, sqlite3, sys
from ledger.batch import batch_update, dispatch_batch
from ledger.workspace import Workspace
ws=Workspace(sys.argv[1], sys.argv[2])
connect = sqlite3.connect
class Crash(sqlite3.Connection):
    def commit(self):
        if sys.argv[3] == 'after':
            super().commit()
        os._exit(79)
sqlite3.connect=lambda *a, **k: connect(*a, factory=Crash, **k)
batch_update(ws,json.load(sys.stdin))
"""
        for point, events in [("before", 6), ("after", 8)]:
            proc = subprocess.run(
                [sys.executable, "-B", "-c", program, self.root, self.cache, point],
                input=json.dumps(items).encode(),
                cwd=Path(__file__).parent,
                timeout=30,
            )
            self.assertEqual(proc.returncode, 79)
            self.audit(events)
        self.assertTrue(all(r["result"]["replay"] for r in self.send(items)))
        self.audit(8)
