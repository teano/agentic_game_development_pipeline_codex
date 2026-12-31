"""Independent, explicit observations for the disposable ledger tests."""

import json
import sqlite3
from contextlib import closing

from ledger import history, workflow
from ledger.proof import facts_sha
from ledger.workspace import digest, encode, fingerprint
from test_work_ledger import Fixture


def machine(check, expected, actual, *sources, trial, cases=None):
    return dict(
        id=check,
        reviewer="qa-reader",
        source="Compared the recorded observations with the test plan",
        sources=list(sources),
        facts_sha=facts_sha(expected, actual, cases, trial=trial, check=check),
    )


class DecisionTests(Fixture):
    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]
        self.db = self.ws.store / "ledger.sqlite3"
        self.write("a.py", "inc")
        self.write("b.py", "consume")
        self.write("raw.txt", "counter 10")
        self.write("approval.txt", "counter approved")
        steps = [
            dict(id=name, areas=[name + ".py"], checks=["cap"], goal=name, after=after)
            for name, after in (("a", []), ("b", ["a"]))
        ]
        self.change("r", "open", "owner", "open", note="approved", steps=steps)
        self.decision = self.hold("a")

    def hold(self, name):
        self.change("r", name + "begin", "dev", "begin", name)
        args = {}
        if name == "b":
            args["snapshot_sha"] = self.op["input_snapshot"]("r", name, 1, 1)["snapshot_sha"]
        job = self.change(
            "r",
            name + "submit",
            "dev",
            "submit",
            name,
            1,
            files=[name + ".py"],
            note="changes",
            **args,
        )
        return self.review(name, job)

    def review(self, name, job):
        raw = dict(
            id="cap",
            trial=job["trial"],
            candidate=job["candidate"],
            expected=10,
            actual=10,
            total=1,
            failed=0,
            completed=True,
        )
        path = name + ".json"
        self.write(path, encode(raw))
        self.change(
            "r",
            name + "qa" + str(job["rev"]),
            "qa",
            "review",
            name,
            job["rev"],
            job["generation"],
            observed=job["candidate"],
            note="observed 10",
            reports=[dict(id="cap", status="PASS", files=[path])],
        )
        card = self.op["plan_get_active"]("r", name)["items"][0]
        basis = {"raw.txt": digest(b"counter 10"), "approval.txt": digest(b"counter approved")}
        return dict(
            run="r",
            request_id=name + "accept",
            action="accept",
            role="owner",
            task=name,
            rev=card["rev"],
            generation=card["generation"],
            note="counter confirmed",
            trial=card["trial"],
            proof_sha=card["proof_sha"],
            observed=card["candidate"],
            reports=[machine("cap", 10, 10, *basis, trial=card["trial"])],
            basis=basis,
        )

    def test_decision_rejects_missing_incomplete_or_wrong_sources(self):
        cmd = self.decision
        (report,) = cmd["reports"]
        for field in ("trial", "proof_sha", "reports", "basis"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.change(**{k: v for k, v in cmd.items() if k != field})
        self.write("copy.txt", (self.root / "a.json").read_bytes())
        self.write("empty", b"")
        for path in ("a.py", "a.json", "copy.txt", "empty"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.change(
                    **dict(
                        cmd,
                        basis={path: self.ws.hash_file(path)},
                        reports=[dict(report, sources=[path])],
                    )
                )
        for patch in (
            dict(basis={}),
            dict(basis={"raw.txt": digest(b"counter 10")}),
            dict(reports=[]),
            dict(reports=[report, report]),
            dict(reports=[dict(report, sources=["raw.txt"])]),
            dict(reports=[dict(report, reviewer="owner")]),
            dict(reports=[machine("cap", 11, 11, *cmd["basis"], trial=cmd["trial"])]),
            dict(
                reports=[
                    dict(machine("other", 10, 10, *cmd["basis"], trial=cmd["trial"]), id="cap")
                ]
            ),
            dict(reports=[machine("cap", [10, 10], [10, 10], *cmd["basis"], trial=cmd["trial"])]),
        ):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.change(**dict(cmd, **patch))
        self.write("approval.txt", "withdrawn")
        with self.assertRaisesRegex(ValueError, "approval.txt"):
            self.change(**cmd)
        self.write("approval.txt", "counter approved")
        receipt = self.change(**cmd)
        self.write("raw.txt", "counter 11")
        replay = self.change(**cmd)
        self.assertEqual(replay["receipt"], receipt)
        self.assertTrue(replay["current"]["affected"])
        with self.ws.connect() as db:
            history.validate_history(db)

    def test_same_facts_new_assignment_cannot_reuse_old_report(self):
        job = self.change("r", "new", "owner", "recover", "a", 3, note="reader replaced")
        fresh = self.review("a", job)
        with self.assertRaisesRegex(ValueError, "machine facts"):
            self.change(**dict(fresh, reports=self.decision["reports"]))
        self.assertEqual(self.change(**fresh)["phase"], "ACCEPTED")

    def legacy(self, *, child=False):
        receipt = self.change(**self.decision)
        dependent = self.hold("b") if child else None
        # Reconstruct the v3 single-command wire record and its original request fingerprint.
        old = {k: v for k, v in self.decision.items() if k not in ("proof_sha", "basis", "reports")}
        with closing(sqlite3.connect(self.db)) as db, db:
            history.validate_history(db)
            state = json.loads(db.execute("SELECT body FROM runs").fetchone()[0])
            event = json.loads(db.execute("SELECT body FROM events WHERE seq=4").fetchone()[0])
            task = state["tasks"]["a"]
            for row in (task, event):
                del row["basis"], row["proof_sha"]
            del task["proof"]["cap"]["confirmed"], event["confirmed"]
            db.execute("UPDATE runs SET body=?", (encode(state),))
            db.execute("UPDATE events SET body=? WHERE seq=4", (encode(event),))
            db.execute(
                "UPDATE requests SET hash=? WHERE id='aaccept'",
                (fingerprint(workflow.request_body(self.ws, old)),),
            )
            if child:
                db.execute("UPDATE events SET body=json_remove(body,'$.snapshot_sha') WHERE seq=6")
            db.execute("DROP TABLE deliveries")
            db.execute("PRAGMA user_version=3")
            db.execute("UPDATE integrity SET digest=?", (history.checksum(db, 3),))
            history.validate_history(db)
        original = self.db.read_bytes()
        replay = self.change(**old)
        self.assertEqual(replay["receipt"], receipt)
        self.assertTrue(replay["current"]["legacy_acceptance"])
        self.assertEqual(replay["legacy_acceptances"], ["a"])
        self.assertFalse(replay["ready"])
        self.assertEqual(self.db.read_bytes(), original)
        return old, dependent

    def test_v3_replay_and_upgrade_require_recheck_before_start(self):
        old, _ = self.legacy()
        before = self.db.read_bytes()
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            self.change("r", "begin", "dev", "begin", "b")
        self.assertEqual(before, self.db.read_bytes())
        self.change(
            "r", "back", "owner", "return", "a", 4, observed=old["observed"], note="recheck"
        )
        job = self.change("r", "again", "dev", "retest", "a", 5, 2, note="renew")
        fresh = self.review("a", job)
        self.change(**dict(fresh, request_id="confirmed"))
        self.change("r", "begin", "dev", "begin", "b")
        replay = self.change(**old)
        self.assertEqual(replay["legacy_acceptances"], [])
        self.assertEqual(replay["current"]["generation"], 2)
        with self.ws.connect() as db:
            self.assertEqual(history.schema_version(db), 4)
            history.validate_history(db)

    def test_v3_started_child_cannot_promote_legacy_chain(self):
        _, dependent = self.legacy(child=True)
        card = self.op["plan_get_active"]("r", "b")["items"][0]
        self.assertEqual(card["blocked_by"], ["a"])
        with self.assertRaisesRegex(ValueError, "prerequisite"):
            self.change(**dependent)
        self.assertFalse(self.op["plan_get_active"]("r")["ready"])
