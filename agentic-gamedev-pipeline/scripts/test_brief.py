"""Owner choices remain tied to the exact read, including unrelated selected inputs."""

import json
import unittest
from unittest.mock import patch

from ledger import batch, workflow
from ledger.workspace import Rejected, digest
from test_decision import machine
from test_work_ledger import Fixture


class BriefTests(Fixture):
    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]
        self.view = self.op["decision_brief"]
        self.save = self.op["record_decisions"]
        self.args = dict(
            run="r",
            tasks=["a", "b"],
            sources=[
                dict(path="Docs/plan.md"),
                dict(path="jobs", at=["rows", "{task}"]),
                dict(path="lab/{task}", at=[]),
            ],
        )
        steps = []
        for name in "ab":
            self.write(f"Src/{name}/data", "5")
            steps.append(dict(id=name, goal=name, checks=["limit"], areas=[f"Src/{name}"]))
        self.change(
            "r",
            "start",
            "owner",
            "open",
            steps=steps,
            note="Approved",
            plan="Docs/plan.md",
            plan_sha=digest(b"# Plan"),
        )
        rows = {}
        for name in "ab":
            self.change("r", name + "-start", "dev", "begin", name)
            item = self.change(
                "r",
                name + "-submit",
                "dev",
                "submit",
                name,
                1,
                files=[f"Src/{name}/data"],
                note="Submitted",
            )
            row = {k: item[k] for k in ("trial", "candidate", "generation")}
            rows[name] = dict(row, rev=3)
            self.write("lab/" + name, json.dumps(dict(row, result=5)))
            proof = dict(
                id="limit",
                completed=True,
                candidate=item["candidate"],
                trial=item["trial"],
                total=1,
                failed=0,
                expected=5,
                actual=5,
            )
            self.write(name + ".json", json.dumps(proof))
            self.change(
                "r",
                name + "-qa",
                "qa",
                "review",
                name,
                2,
                observed=item["candidate"],
                reports=[dict(id="limit", status="PASS", files=[name + ".json"])],
                note="OK",
            )
        self.write("jobs", json.dumps(dict(run="r", rows=rows)))
        self.initial = self.view(**self.args)
        self.token = self.initial["decision_basis"]
        trial = self.initial["items"][0]["trial"]
        self.go = dict(
            task="a",
            decision="GO",
            request_id="chosen",
            note="Reviewed",
            reports=[machine("limit", 5, 5, "Docs/plan.md", "jobs", "lab/a", trial=trial)],
        )

    def record(self, *decisions):
        return self.save(**self.args, decision_basis=self.token, decisions=list(decisions))

    def test_explicit_decisions_and_lost_reply(self):
        self.assertEqual(self.initial, self.view(**self.args))
        self.assertEqual(self.initial["sources"], {"Docs/plan.md": "# Plan"})
        self.assertEqual(self.initial["items"][0]["sources"]["lab/a"]["facts"], {"result": 5})
        stop = dict(task="b", decision="STOP", note="Ask QA")
        self.assertEqual(self.record(stop), {"items": []})
        self.assertEqual(self.view(**self.args), self.initial)
        saved = self.record(self.go, stop)["items"]
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["result"]["phase"], "ACCEPTED")
        ref = dict(run="r", request_id="chosen")
        self.write("lab/a", "{}")
        recovered = self.op["reconcile_delivery"](items=[ref])["items"][0]
        self.assertEqual(recovered["delivery"], saved[0]["delivery"])
        self.assertEqual(recovered["status"], "found")
        self.assertFalse(recovered["event_current"])
        command = recovered["command"]
        self.assertEqual(command["reports"], self.go["reports"])
        self.assertEqual(set(command["basis"]), {"Docs/plan.md", "jobs", "lab/a"})
        self.assertEqual(command["task"], "a")
        self.assertEqual(command["action"], "accept")
        with self.assertRaises(Rejected):
            self.record(self.go)
        live = self.view(**self.args)
        self.assertEqual(live["seq"], self.initial["seq"] + 1)
        self.assertEqual(live["items"][1]["phase"], "HOLD")

    def test_redisplay_never_refreshes_the_original_choice(self):
        for path in ("lab/a", "lab/b", "jobs", "Docs/plan.md", "a.json", "b.json", "Src/a/data"):
            with self.subTest(path=path):
                target = self.root / path
                raw = target.read_bytes()
                target.write_bytes(raw + b" ")
                self.assertNotEqual(self.view(**self.args)["decision_basis"], self.token)
                with self.assertRaisesRegex(Rejected, "Stale decision"):
                    self.record(self.go)
                target.write_bytes(raw)
        self.assertEqual(self.view(**self.args), self.initial)

    def test_exceptions_and_identity_compare_full_hashes(self):
        self.write("Src/b/extra", "new")
        self.write("Src/b/data", "changed")
        (self.root / "b.json").unlink()
        lab = json.loads((self.root / "lab/a").read_bytes())
        lab["trial"] = lab["trial"][:-1] + ("1" if lab["trial"][-1] == "0" else "0")
        self.write("lab/a", json.dumps(lab))
        view = self.view(**self.args)
        a, b = view["items"]
        self.assertEqual(a["mismatch"]["lab/a"]["trial"][0], lab["trial"])
        self.assertEqual(b["added_inputs"], ["Src/b/extra"])
        self.assertEqual(b["changed_inputs"], ["Src/b/data"])
        self.assertIn("b.json", b["exceptions"]["limit"]["files"])
        with self.assertRaisesRegex(Rejected, "identity mismatch"):
            self.save(**self.args, decision_basis=view["decision_basis"], decisions=[self.go])

    def test_unmet_json_conditions_never_produce_a_transition(self):
        self.args["sources"][-1]["require"] = {"result": True, "ok": 1}
        view = self.view(**self.args)
        self.assertIn("lab/a", view["items"][0]["unmet"])
        with self.assertRaisesRegex(Rejected, "Unmet source"):
            self.save(**self.args, decision_basis=view["decision_basis"], decisions=[self.go])

    def test_hash_only_source_and_untrusted_fields(self):
        data = b"\x00\xff"
        self.write("frame", data)
        fake = dict(compared=["candidate"], facts={"approved": True})
        self.write("raw", json.dumps(fake))
        sources = [dict(path="frame", hash_only=True, sha=digest(data)), dict(path="raw", at=[])]
        result = self.view("r", ["a"], sources)
        self.assertEqual(result["sources"]["frame"], digest(data))
        self.assertEqual(result["sources"]["raw"], dict(compared=[], facts=fake))
        self.write("frame", b"changed")
        with self.assertRaisesRegex(Rejected, "Unexpected source hash: frame"):
            self.view("r", ["a"], sources)

    def test_invalid_queries_and_decisions(self):
        for source in (
            dict(path="jobs", sha="0" * 64),
            dict(path="../out"),
            dict(path="jobs", at=["missing"]),
            dict(path="jobs", at=[], hash_only=True),
        ):
            with self.assertRaises(Rejected):
                self.view("r", ["a"], [source])
        for bad in (
            dict(self.go, decision="auto"),
            dict(self.go, task="x"),
            dict(self.go, action="return"),
            dict(self.go, reports=[]),
            dict(self.go, decision="DONE"),
        ):
            with self.assertRaises(Rejected):
                self.record(bad)
        with self.assertRaises(Rejected):
            self.record(self.go, self.go)
        self.assertEqual(self.view(**self.args), self.initial)

    def test_writer_rereads_sequence_after_prepare(self):
        normal = batch.batch_update

        def intervening_update(ws, commands):
            self.change("r", "recover", "owner", "recover", "b", 3, note="New assignment")
            return normal(ws, commands)

        with patch.object(batch, "batch_update", intervening_update):
            with self.assertRaisesRegex(Rejected, "Stale decision packet"):
                self.record(self.go)
        self.assertEqual(self.view(**self.args)["items"][0]["phase"], "HOLD")
        self.assert_no_bypass()

    def assert_no_bypass(self):
        ref = dict(run="r", request_id="chosen")
        saved = self.op["reconcile_delivery"](items=[ref])["items"][0]
        self.assertEqual(saved["status"], "missing")
        self.assertEqual(saved["brief"], self.token)
        command = saved["command"]
        self.assertEqual(command["reports"], self.go["reports"])
        grant = dict(delivery=saved["delivery"], authorized=True, effect="none")
        self.write("grant", json.dumps(grant))
        request = dict(ref, delivery=saved["delivery"], approval="grant")
        resumed = self.op["resume_delivery"](items=[request])["items"][0]
        self.assertEqual(resumed["status"], "missing")
        self.assertIn("error", resumed)
        self.assertIn("error", self.op["batch_update"]([command])["items"][0])
        with self.assertRaises(Rejected):
            self.change(**command)
        self.assertEqual(self.view(**self.args)["items"][0]["phase"], "HOLD")

    def test_change_in_another_selected_area_rolls_back_before_commit(self):
        normal = workflow.write

        def add_input(*args, **kwargs):
            result = normal(*args, **kwargs)
            self.write("Src/b/new", "new")
            return result

        send = batch.batch_update

        def late_change(ws, commands):
            with patch.object(workflow, "write", add_input):
                return send(ws, commands)

        with patch.object(batch, "batch_update", late_change):
            with self.assertRaisesRegex(Rejected, "Src/b/new"):
                self.record(self.go)
        self.assertEqual(self.view(**self.args)["seq"], self.initial["seq"])
        self.assert_no_bypass()

    def test_missing_command_requires_the_exact_brief(self):
        with patch.object(batch, "batch_update", side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                self.record(self.go)
        self.write("lab/b", "{}")
        newer = self.view(**self.args)["decision_basis"]
        self.assertNotEqual(newer, self.token)
        with self.assertRaises(Rejected):
            self.save(**self.args, decision_basis=newer, decisions=[self.go])
        self.assert_no_bypass()

    def test_missing_command_can_use_original_brief(self):
        with patch.object(batch, "batch_update", side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                self.record(self.go)
        self.assert_no_bypass()
        self.assertEqual(self.record(self.go)["items"][0]["result"]["phase"], "ACCEPTED")


if __name__ == "__main__":
    unittest.main()
