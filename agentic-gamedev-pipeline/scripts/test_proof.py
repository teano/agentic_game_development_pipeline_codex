"""Regression cases for the C43 counter, machine observations and historical PASS."""

import json
import shutil
import sqlite3
import unittest
from contextlib import closing

from ledger.history import validate_history
from ledger import operations
from ledger.workspace import Workspace, digest, encode
from test_decision import machine
from test_work_ledger import Fixture


class ProofTests(Fixture):
    def prepare(self, *, broken=False):
        body = "x+1" if broken else "min(x+1, cap)"
        self.write("Game/counter.py", f"def inc(x, cap): return {body}")
        self.write("Game/counter.cfg", "10")
        self.update = self.op["plan_update_step"]
        step = dict(id="counter", goal="Respect cap", areas=["Game"], checks=["cap"])
        self.update("run", "o", "owner", "open", steps=[step], note="sandbox")
        self.update("run", "b", "dev", "begin", "counter")
        submit = self.update(
            "run",
            "s",
            "dev",
            "submit",
            "counter",
            1,
            note="counter",
            files=["Game/counter.py", "Game/counter.cfg"],
        )
        self.candidate, self.trial = submit["candidate"], submit["trial"]
        self.receipt = dict(
            id="cap",
            candidate=self.candidate,
            trial=self.trial,
            completed=True,
            total=1,
            failed=0,
            expected=10,
            actual=10,
        )
        self.report = dict(id="cap", status="PASS", automated=True, files=["result.json"])
        self.manual = dict(
            id="cap",
            status="PASS",
            observation="Counter stayed at ten",
            files=["result.txt"],
            expected=10,
            actual=10,
        )
        self.finding = dict(
            id="cap",
            reviewer="qa-reader",
            trial=self.trial,
            actual=10,
            files={"result.txt": digest(b"Actual count 10")},
            source="result.txt L1",
            sources=["result.txt"],
        )

    def review(self, report):
        return self.update(
            "run",
            "q",
            "qa",
            "review",
            "counter",
            2,
            note="review",
            observed=self.candidate,
            reports=[report],
        )

    def accept(self, reports=None):
        card = self.op["plan_get_active"]("run", "counter")["items"][0]
        if (self.root / "result.txt").exists():
            basis = {"result.txt": digest((self.root / "result.txt").read_bytes())}
        else:
            self.write("original.txt", "counter reached 10")
            basis = {"original.txt": digest(b"counter reached 10")}
            reports = [machine("cap", 10, 10, "original.txt", trial=self.trial)]
        return self.update(
            "run",
            "a",
            "owner",
            "accept",
            "counter",
            3,
            note="decision",
            trial=self.trial,
            observed=self.candidate,
            reports=reports,
            basis=basis,
            proof_sha=card["proof_sha"],
        )

    def status(self, detail=False):
        return self.op["evidence_summary"]("run", "counter", detail)["checks"]["cap"]

    def test_copied_checkout_cannot_import_or_use_manual_hold_and_acceptance(self):
        self.prepare()
        self.write("result.txt", "Actual count 10")
        self.review(self.manual)
        card = self.op["plan_get_active"]("run", "counter")["items"][0]
        for phase in ("HOLD", "ACCEPTED"):
            if phase == "ACCEPTED":
                self.accept([self.finding])
            copy = self.temp / phase
            shutil.copytree(self.root, copy)
            other = Workspace(copy, self.cache)
            source = self.ws.store / "ledger.sqlite3"
            shutil.copyfile(source, other.store / "pipeline.sqlite3")
            with self.assertRaises(ValueError):
                Workspace(copy, self.temp / "import", migrate=True, legacy_dir=self.cache)
            # Directly placing the closed database in a different checkout is unsafe too.
            shutil.copyfile(source, other.store / "ledger.sqlite3")
            ops = operations(other)
            with self.assertRaisesRegex(ValueError, "Different assignment checkout"):
                ops["plan_get_active"]("run")
            if phase == "HOLD":
                with self.assertRaisesRegex(ValueError, "Different assignment checkout"):
                    ops["plan_update_step"](
                        "run",
                        "a",
                        "owner",
                        "accept",
                        "counter",
                        3,
                        note="decision",
                        observed=self.candidate,
                        trial=self.trial,
                        reports=[self.finding],
                        proof_sha=card["proof_sha"],
                        basis=self.finding["files"],
                    )

    def test_false_manual_pass_at_eleven(self):
        self.prepare(broken=True)
        self.write("result.txt", "Actual count 11")
        old = {k: v for k, v in self.manual.items() if k not in ("expected", "actual")}
        with self.assertRaisesRegex(ValueError, "expected and actual"):
            self.review(old)
        with self.assertRaises(ValueError):
            self.review(dict(self.manual, actual=11))
        self.assertEqual(self.review(self.manual)["phase"], "HOLD")
        self.assertEqual(self.status(), "REVIEW")
        with self.assertRaises(ValueError):
            self.accept()
        fact = dict(self.finding, actual=11, files={"result.txt": digest(b"Actual count 11")})
        with self.assertRaises(ValueError):
            self.accept([fact])
        self.assertFalse(self.op["plan_get_active"]("run")["ready"])

    def test_independent_source_confirmation_is_required_and_pinned(self):
        self.prepare()
        self.write("result.txt", "Actual count 10")
        self.review(self.manual)
        for change in (
            {"id": "other"},
            {"trial": "old"},
            {"files": {}},
            {"reviewer": "owner"},
            {"reviewer": ""},
            {"source": " "},
            {"actual": 10.0},
            {"actual": 11},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.accept([dict(self.finding, **change)])
        self.assertEqual(self.status(), "REVIEW")
        self.assertEqual(self.accept([self.finding])["phase"], "ACCEPTED")
        self.assertEqual(self.status(True)["confirmed"]["reviewer"], "qa-reader")
        self.assertTrue(self.op["plan_get_active"]("run")["ready"])
        with self.ws.connect() as db:
            validate_history(db)
        self.write("result.txt", "Actual count 11")
        self.assertEqual(self.status(), "STALE")
        self.assertFalse(self.op["plan_get_active"]("run")["ready"])

    def test_invalid_machine_receipts(self):
        self.prepare()
        for change in (
            {"actual": 11},
            {"expected": None},
            {"actual": ""},
            {"actual": 10.0},
            {"actual": True, "expected": 1},
            {"actual": False, "expected": False, "failed": 1},
            {"actual": {}},
            {"expected": 10, "actual": "10"},
            {"failed": False},
            {"total": True},
            {"completed": 1},
            {"trial": "old"},
            {"id": "other"},
            {"status": "FAIL"},
            {"observation": "Input 10 expected 10 got 11"},
            {"total": 2},
            {"expected": [1, 2], "actual": [1, 3], "total": 2},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.write("result.json", json.dumps(dict(self.receipt, **change)))
                self.review(self.report)
        for key in self.receipt:
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.write(
                    "result.json", json.dumps({k: v for k, v in self.receipt.items() if k != key})
                )
                self.review(self.report)
        self.assertEqual(self.status(), "NOT_RUN")

    def test_machine_observation_comes_from_the_receipt(self):
        self.prepare()
        self.write("result.json", json.dumps(self.receipt))
        for observation in (
            "Input 10 expected 10 got 11",
            "Cap works fine",
            None,
            {"expected": 10, "actual": 11},
            {"expected": 10, "actual": 10.0},
        ):
            with self.subTest(observation=observation), self.assertRaisesRegex(ValueError, "Omit"):
                self.review(dict(self.report, observation=observation))
        with self.assertRaises(ValueError):
            self.review(dict(self.report, actual=11))
        self.review(dict(self.report, observation=dict(expected=10, actual=10)))
        self.assertEqual(self.status(True)["machine"]["actual"], 10)
        self.accept()
        self.write("result.json", json.dumps(dict(self.receipt, actual=11)))
        self.assertEqual(self.status(), "STALE")

    def test_receipt_case_only_rename_invalidates_acceptance(self):
        self.prepare()
        receipt = self.write("result.json", json.dumps(self.receipt))
        self.review(self.report)
        renamed = receipt.rename(self.root / "Result.json")
        self.assertEqual(self.status(), "STALE")
        with self.assertRaises(ValueError):
            self.accept()
        renamed.rename(receipt)
        self.accept()
        receipt.rename(renamed)
        self.assertFalse(self.op["plan_get_active"]("run")["ready"])

    def test_consistent_machine_failure(self):
        self.prepare(broken=True)
        self.write("result.json", json.dumps(dict(self.receipt, failed=1, actual=11)))
        self.assertEqual(self.review(dict(self.report, status="FAIL"))["phase"], "REPAIR")
        self.assertEqual(self.status(), "FAIL")

    def test_exact_failure_count(self):
        self.prepare(broken=True)
        multi = dict(self.receipt, total=2, failed=2, expected=[1, 10], actual=[1, 11])
        self.write("result.json", json.dumps(multi))
        with self.assertRaises(ValueError):
            self.review(dict(self.report, status="FAIL"))
        self.write("result.json", json.dumps(dict(multi, failed=1)))
        self.assertEqual(self.review(dict(self.report, status="FAIL"))["phase"], "REPAIR")

    def test_aggregate_receipts_are_visible_but_insufficient_for_acceptance(self):
        self.prepare()
        aggregate = {k: v for k, v in self.receipt.items() if k not in ("expected", "actual")}
        self.write("result.json", json.dumps(dict(aggregate, total=1000)))
        self.review(self.report)
        self.assertEqual(self.status(True)["machine"], {"total": 1000, "failed": 0})
        with self.assertRaisesRegex(ValueError, "Return for retest"):
            self.accept()
        self.assertFalse(self.op["plan_get_active"]("run")["ready"])

    def test_legacy_machine_proof_keeps_history_without_current_trust(self):
        self.prepare()
        self.write("result.json", json.dumps(self.receipt))
        self.review(self.report)
        self.accept()
        self.check_legacy("machine", "Input 10 expected 10 got 11")

    def test_legacy_manual_pass_is_not_confirmed(self):
        self.prepare()
        self.write("result.txt", "Actual count 10")
        self.review(self.manual)
        self.accept([self.finding])
        self.check_legacy("manual", "Observed ten")

    def check_legacy(self, mode, text):
        # Restore the old, unstructured observation in both historical records.
        with closing(sqlite3.connect(self.ws.store / "ledger.sqlite3")) as db, db:
            db.execute("DROP TABLE integrity")
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=1")
            state = json.loads(db.execute("SELECT body FROM runs").fetchone()[0])
            event = json.loads(db.execute("SELECT body FROM events WHERE seq=3").fetchone()[0])
            task = state["tasks"]["counter"]
            task.pop("baseline", None)
            for record in (task["proof"]["cap"], event["checks"]["cap"]):
                record.pop(mode)
                record.pop("confirmed", None)
                record["observation"] = text
            acceptance = json.loads(db.execute("SELECT body FROM events WHERE seq=4").fetchone()[0])
            acceptance.pop("confirmed", None)
            for record in (acceptance, task):
                del record["basis"], record["proof_sha"]
            db.execute("UPDATE events SET body=? WHERE seq=4", (encode(acceptance),))
            db.execute("UPDATE runs SET body=?", (encode(state),))
            db.execute("UPDATE events SET body=? WHERE seq=3", (encode(event),))
        self.assertEqual(self.status(), "REVIEW")
        current = self.op["plan_get_active"]("run", "counter")
        self.assertEqual(current["items"][0]["phase"], "ACCEPTED")
        self.assertIn("counter", current["stale"])
        self.assertFalse(current["ready"])


if __name__ == "__main__":
    unittest.main()
