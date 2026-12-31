"""Use real ledger transitions, evidence files and saved deliveries on a disposable checkout."""

import unittest
from unittest.mock import Mock, patch

from ledger import authority, batch, operations, workflow
from ledger.proof import facts_sha
from ledger.workspace import Rejected, digest, encode
from test_work_ledger import Fixture


class RoleBriefTests(Fixture):
    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]
        self.args = dict(run="r", tasks=["t"], sources=None)
        self.go = dict(task="t", decision="GO", note="Checked primary", request_id="save")
        self.ref = dict(run="r", request_id="save")
        self.primary = "Facts/кадры.json"
        self.review = "Review/final.json"
        self.write("Src/data", "content")
        checks = {}
        results = {}
        for i in range(14):
            cases, values = (["a", "b"], [False, "x"]) if i == 0 else (["limit"], [i])
            checks[str(i)] = dict(
                cases=cases, expected=values, primary=self.primary, review=self.review, reviewer="qa2"
            )
            results[str(i)] = dict(cases=cases, actual=values)
        step = dict(id="t", goal="test", checks=list(checks), areas=["Src"], contracts=checks)
        self.change(
            "r", "start", "owner", "open", steps=[step], note="Approved",
            plan="Docs/plan.md", plan_sha=digest(b"# Plan"),
        )
        self.change("r", "begin", "dev", "begin", "t")
        submit = self.change(
            "r", "submit", "dev", "submit", "t", 1, files=["Src/data"], note="Submitted"
        )
        identity = {k: submit[k] for k in ("trial", "candidate", "assignment")}
        reports = []
        for key, entry in results.items():
            path = f"Receipts/{key}.json"
            total = len(entry["cases"])
            value = entry["actual"] if total > 1 else entry["actual"][0]
            receipt = dict(
                identity, id=key, cases=entry["cases"], expected=value, actual=value,
                completed=True, total=total, failed=0,
            )
            self.write(path, encode(receipt))
            reports.append(dict(id=key, status="PASS", files=[path]))
        self.change(
            "r", "review", "qa", "review", "t", 2,
            observed=submit["candidate"], reports=reports, note="Reviewed",
        )
        self.raw = dict(identity, run="r", task="t", generation=1, results=results)
        self.write(self.primary, encode(self.raw))
        self.pending = self.view("qa")
        card = self.pending["items"][0]
        self.finding = dict(
            identity, run="r", task="t", generation=1, reviewer="qa2", result="approve",
            proof_sha=card["proof_sha"],
            results={
                k: dict(value, primary_sha=card["checks"][k]["primary_sha"])
                for k, value in results.items()
            },
        )
        self.write(self.review, encode(self.finding))

    def view(self, role="owner"):
        return self.op["role_brief"](role=role, **self.args)

    def record(self, version, choice=None):
        return self.op["record_decisions"](
            **self.args, decision_basis=version, decisions=[choice or self.go]
        )

    def reconcile(self):
        return self.op["reconcile_delivery"](items=[self.ref])["items"][0]

    def test_role_views_and_explicit_choice(self):
        qa, owner = self.view("qa"), self.view()
        full = self.op["decision_brief"](**self.args)
        self.assertEqual(full["decision_basis"], owner["decision_basis"])
        self.assertNotEqual(qa["review_basis"], self.pending["review_basis"])
        self.assertNotIn("decision_basis", qa)
        with self.assertRaisesRegex(Rejected, "Stale decision"):
            self.record(qa["review_basis"])
        with self.assertRaises(Rejected):
            self.view("dev")
        for view in (qa, owner):
            self.assertEqual(view["format"], "role_brief/1")
            self.assertLess(len(encode(view).encode()), len(encode(full).encode()))
            checks = view["items"][0]["checks"]
            self.assertEqual(len(checks), 14)
            self.assertEqual(checks["0"]["cases"], ["a", "b"])
            item = checks["13"]
            self.assertEqual(item["status"], "OK")
            self.assertEqual(item["primary"], self.primary)
            self.assertEqual(item["receipt"], "Receipts/13.json")
            self.assertEqual(item["review"], self.review)
            for name in ("expected", "actual", "findings"):
                self.assertEqual(item[name], [13])
            self.assertEqual(item["machine"]["actual"], 13)
            self.assertNotIn("report", item)
        self.assertEqual(qa["items"][0]["candidate"], self.raw["candidate"])
        self.assertNotIn("assignment", owner["items"][0])
        token = owner["decision_basis"]
        for decision in ("STOP", "DONE"):
            self.assertEqual(
                self.record(token, dict(task="t", decision=decision, note="No action")),
                {"items": []},
            )
        with self.assertRaises(Rejected):
            self.record(token, dict(self.go, reports=[]))
        self.assertEqual(self.view(), owner)
        self.assertEqual(self.record(token)["items"][0]["result"]["phase"], "ACCEPTED")
        command = self.reconcile()["command"]
        self.assertEqual(set(command["basis"]), {self.primary, self.review})
        report = next(x for x in command["reports"] if x["id"] == "13")
        wanted = facts_sha(13, 13, ["limit"], trial=self.raw["trial"], check="13")
        self.assertEqual(report["facts_sha"], wanted)

    def test_missing_revoked_or_changed_evidence(self):
        original = self.view()["decision_basis"]
        for path, replacement in (
            (self.review, None),
            (self.review, encode(dict(self.finding, result="reject"))),
            (self.primary, encode(self.raw) + " "),
            ("Receipts/13.json", "{}"),
        ):
            with self.subTest(path=path, missing=replacement is None):
                target = self.root / path
                before = target.read_bytes()
                if replacement is None:
                    target.unlink()
                else:
                    self.write(path, replacement)
                with self.assertRaisesRegex(Rejected, "Stale decision"):
                    self.record(original)
                current = self.view()
                row = current["items"][0]
                check = row["checks"]["13"]
                if path == "Receipts/13.json":
                    self.assertIn(path, row["exceptions"]["13"]["files"])
                else:
                    self.assertNotEqual(check["status"], "OK")
                    self.assertTrue(check["errors"])
                with self.assertRaises(Rejected):
                    self.record(current["decision_basis"])
                target.write_bytes(before)
        self.assertEqual(self.view()["decision_basis"], original)

    def test_pass_does_not_replace_a_missing_primary_fact(self):
        del self.raw["results"]["13"]["actual"]
        self.write(self.primary, encode(self.raw))
        for role in ("qa", "owner"):
            view = self.view(role)
            row = view["items"][0]
            self.assertEqual(row["evidence"], {"PASS": 14})
            tail = row["checks"]["13"]
            self.assertNotIn("actual", tail)
            self.assertEqual(tail["machine"]["actual"], 13)
            self.assertEqual(tail["status"], "STOP")
            self.assertTrue(any(self.primary in e for e in tail["errors"]))
            query = view["details"].copy()
            detail = self.op[query.pop("operation")](**query)["items"][0]
            self.assertEqual(detail["structured"]["13"]["errors"], tail["errors"])
        with self.assertRaises(Rejected):
            self.record(view["decision_basis"])

    def test_manual_sources_require_explicit_reports(self):
        strict = self.view()["decision_basis"]
        self.args["sources"] = [dict(path=self.review, hash_only=True)]
        full = self.op["decision_brief"](**self.args)
        version = self.view()["decision_basis"]
        reports = [x["report"] for x in full["items"][0]["structured"].values()]
        with self.assertRaisesRegex(Rejected, "Stale decision"):
            self.record(strict)
        with self.assertRaisesRegex(Rejected, "reports"):
            self.record(version)
        saved = self.record(version, dict(self.go, reports=reports))
        self.assertEqual(saved["items"][0]["result"]["phase"], "ACCEPTED")

    def test_interrupted_write_and_lost_reply(self):
        token = self.view()["decision_basis"]
        with patch.object(batch, "batch_update", side_effect=TimeoutError()):
            with self.assertRaises(TimeoutError):
                self.record(token)
        pending = self.reconcile()
        self.assertEqual(pending["status"], "missing")
        with self.assertRaises(Rejected):
            self.change(**pending["command"])
        send = batch.batch_update

        def lose_reply(*args):
            send(*args)
            raise TimeoutError()

        with patch.object(batch, "batch_update", side_effect=lose_reply):
            with self.assertRaises(TimeoutError):
                self.record(token)
        found = self.reconcile()
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["delivery"], pending["delivery"])
        self.assertTrue(found["event_current"])
        with self.assertRaisesRegex(Rejected, "Stale decision"):
            self.record(token)


class BriefAuthorityTests(Fixture):
    def test_manual_source_cannot_export_another_tasks_private_inputs(self):
        private = dict(
            id="t", goal="test", checks=["x"], areas=["Src"],
            authority=dict(provider="lead", recipient="target"),
            contracts={"x": dict(
                cases=["one"], expected=[3], primary="Facts/t", review="Reviews/t", reviewer="qa2"
            )},
        )
        public = dict(id="b", goal="other", checks=["m"], areas=["Other"])
        self.op["plan_update_step"](
            "r", "start", "owner", "open", steps=[private, public], note="OK"
        )
        read = self.op["role_brief"]
        allowed = read("r", ["b"], "owner", sources=[dict(path="Docs/plan.md")])
        self.assertEqual(allowed["sources"], {"Docs/plan.md": "# Plan"})
        for path in ("Src/Sub/secret", "Facts/t", "Reviews/t"):
            self.write(path, "secret")
            for hash_only in (True, False):
                with patch.object(self.ws, "read_digest", side_effect=AssertionError):
                    with self.assertRaisesRegex(Rejected, "Access denied"):
                        read("r", ["b"], "owner", sources=[dict(path=path, hash_only=hash_only)])

    def test_external_version_and_access(self):
        step = dict(
            id="t", goal="test", checks=["x"], areas=["Src"],
            authority=dict(provider="lead", recipient="target"),
        )
        self.op["plan_update_step"]("r", "start", "owner", "open", steps=[step], note="OK")
        with self.ws.connect() as db:
            task = workflow.load(db, "r")["tasks"]["t"]
        provider = Mock()
        args = dict(run="r", tasks=["t"], sources=[dict(path="Docs/plan.md")])

        def guarded(version, access=True, proceed=True):
            permit = authority.permit(
                self.ws, "r", "t", task, version=version, actor="lead",
                action="read", key="0" * 64, effect=None,
            )
            provider.current.return_value = authority.Grant(permit, access, proceed)
            return operations(authority.Guarded(self.ws, [permit], {"lead": provider}, {}))

        first = guarded("v1")["role_brief"](**args, role="owner")
        second = guarded("v2")
        other = second["role_brief"](**args, role="owner")
        self.assertEqual(other["items"][0]["authority_version"], "v2")
        self.assertNotEqual(first["decision_basis"], other["decision_basis"])
        with self.assertRaisesRegex(Rejected, "Stale decision"):
            second["record_decisions"](
                **args, decision_basis=first["decision_basis"],
                decisions=[dict(task="t", decision="STOP", note="Recheck")],
            )
        stopped = guarded("v2", proceed=False)["role_brief"](**args, role="owner")
        self.assertFalse(stopped["items"][0]["authority_current"])
        with patch.object(self.ws, "read_digest", side_effect=AssertionError):
            with self.assertRaisesRegex(Rejected, "Access denied"):
                guarded("v2", access=False)["role_brief"](**args, role="owner")


if __name__ == "__main__":
    unittest.main()
