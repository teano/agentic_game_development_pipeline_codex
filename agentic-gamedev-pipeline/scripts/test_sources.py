"""Exercise the same declared facts at read, direct write, QA dispatch and replay."""

import unittest
from copy import deepcopy

import qa_runner
from ledger import sources, workflow
from ledger.history import validate_history
from ledger.workspace import Rejected, Workspace, digest, encode
from test_work_ledger import Fixture


class SourceContracts(Fixture):
    raw = "Cases/data"
    review = "QA/checked"
    meta = dict(primary=raw, review=review, reviewer="second")
    plan = dict(cases=["first", "second", "third"], expected=[1, True, "ok"])

    def setUp(self):
        super().setUp()
        self.change = self.op["plan_update_step"]

    def start(self, count=1, runner=False, manual=False):
        self.plans = {f"x{i}": self.plan for i in range(count)}
        self.plans["x0"] = dict(cases=["first"], expected=[1])
        step = dict(
            id="t", goal="Compare observations", areas=["Docs"], checks=list(self.plans),
            contracts={k: self.meta if runner else self.meta | v for k, v in self.plans.items()},
        )
        if manual:
            step["checks"].append("hand")
        if runner:
            step["suites"] = self.plans
        self.change("r", "open", "owner", "open", steps=[step], note="OK")
        self.change("r", "begin", "dev", "begin", "t")
        job = self.change("r", "submit", "dev", "submit", "t", 1, files=["Docs/plan.md"], note="OK")
        self.ident = dict(run="r", task="t", **{k: job[k] for k in (
            "candidate", "trial", "assignment", "generation"
        )})
        if runner:
            adapter = self.temp / "independent.py"
            adapter.write_bytes(
                b'def run(check, cases, files):\n'
                b'    return {k: {"first":1,"second":True,"third":"ok"}[k] for k in cases}\n'
            )
            (self.root / "Receipts").mkdir()
            return qa_runner.run(
                self.ws, "r", "t", job["assignment"], adapter, digest(adapter.read_bytes()),
                "Receipts", workers=2,
            )["reports"]
        reports = []
        for key, plan in self.plans.items():
            value = plan["expected"] if len(plan["cases"]) > 1 else plan["expected"][0]
            self.receipt = dict(
                id=key, completed=True, expected=value, actual=value, total=len(plan["cases"]),
                failed=0, cases=plan["cases"], trial=job["trial"],
                assignment=job["assignment"], candidate=job["candidate"],
            )
            self.write(f"{key}.json", encode(self.receipt))
            reports.append(dict(id=key, files=[f"{key}.json"], status="PASS"))
        if manual:
            self.write("extra.txt", "green")
            reports.append(dict(
                id="hand", files=["extra.txt"], observation="green", status="PASS",
                expected="green", actual="green",
            ))
        return reports

    def submit(self, reports):
        self.change(
            "r", "review", "qa", "review", "t", 2, reports=reports,
            observed=self.ident["candidate"], note="Checked",
        )

    def hold(self, count=1, runner=False, manual=False):
        self.submit(self.start(count, runner, manual))
        self.primary = dict(**self.ident, results={
            k: dict(cases=v["cases"], actual=v["expected"]) for k, v in self.plans.items()
        })
        self.write(self.raw, "\ufeff" + encode(self.primary))
        card = self.card()
        self.assertEqual(card["structured"]["x0"]["status"], "UNKNOWN")
        self.opinion = dict(
            deepcopy(self.primary), result="approve", reviewer="second",
            proof_sha=card["proof_sha"], note="OK",
        )
        for result in self.opinion["results"].values():
            result["primary_sha"] = self.ws.hash_file(self.raw)
        self.write(self.review, encode(self.opinion))
        checks = self.card()["structured"]
        self.assertEqual(len(checks), count)
        self.accept = dict(
            run="r", request_id="accept", role="owner", action="accept", task="t", rev=3,
            generation=1, note="Reviewed", trial=card["trial"], observed=card["candidate"],
            proof_sha=card["proof_sha"], basis=checks["x0"]["files"],
            reports=[row["report"] for row in checks.values()],
        )

    def card(self):
        return self.op["inspect_tasks"]("r", ["t"])["items"][0]

    def test_bad_declarations(self):
        good = self.meta | self.plan
        for bad in (
            {}, {"other": good}, {"x": self.meta}, {"x": dict(good, expected=[True])},
            {"x": dict(good, cases=["a"] * 3)}, {"x": dict(good, reviewer="dev")},
            {"x": dict(good, primary="../unsafe")}, {"x": dict(good, review=self.raw)},
            {"x": dict(good, unexpected=False)}, {"x": dict(good, primary=".private")},
        ):
            with self.subTest(bad=bad), self.assertRaises(Rejected):
                workflow.build_plan(self.ws, "OK", [dict(id="t", goal="t", checks=["x"], contracts=bad)])
        with self.assertRaises(Rejected):
            sources.configure(
                dict(checks=["x"]), dict(contracts={"x": good}),
                Workspace(self.root, self.cache, includes=["Docs"]),
            )

    def test_contract_files_must_fit_the_decision_basis_at_open(self):
        specs = {
            f"x{i}": self.plan | self.meta | dict(primary=f"p/{i}", review=f"r/{i}")
            for i in range(251)
        }
        step = dict(id="t", goal="t", checks=list(specs), contracts=specs)
        with self.assertRaisesRegex(Rejected, "Too many paths"):
            self.change("r", "open", "owner", "open", steps=[step], note="OK")
        specs["x250"] = specs["x249"]
        self.change("r", "open", "owner", "open", steps=[step], note="OK")

    def test_packet_binds_oversized_sources_and_receipts(self):
        self.hold()
        for path in (self.raw, self.review, "x0.json"):
            with self.subTest(path=path):
                before = (self.root / path).read_bytes()
                versions = set()
                for byte in (b"A", b"B"):
                    self.write(path, byte * 1048577)
                    brief = self.op["role_brief"]("r", ["t"], role="owner")
                    self.assertEqual(brief["items"][0]["checks"]["x0"]["status"], "STOP")
                    versions.add(brief["decision_basis"])
                self.assertEqual(len(versions), 2)
                self.write(path, before)

    def test_receipt_requires_complete_assigned_facts_even_without_runner(self):
        reports = self.start(2)
        for override in (
            dict(assignment="0" * 64), dict(cases=["first", "first", "third"]),
            dict(cases=["third", "second", "first"]), dict(cases=["first", "second"]),
            dict(cases=["first", "second", "other"]), dict(actual=[1, 1, "ok"]),
            dict(actual=["x", True, "ok"], expected=["x", True, "ok"]), dict(total=2),
        ):
            self.write("x1.json", encode(self.receipt | override))
            with self.subTest(override=override), self.assertRaises(Rejected):
                self.submit(reports)
        self.write("x1.json", encode(self.receipt))
        self.submit(reports)

    def test_no_downgrade_with_repinned_documents_or_opaque_sources(self):
        self.hold(14)
        saved = deepcopy(self.accept)
        for field in ("run", "task", "trial", "candidate", "assignment", "generation"):
            doc = self.primary.copy()
            del doc[field]
            self.reject(self.raw, encode(doc))
        for field, value in (
            ("result", "reject"), ("proof_sha", "a" * 64), ("reviewer", "someone"),
            ("generation", True), ("extra", True), ("results", None),
        ):
            self.reject(self.review, encode(self.opinion | {field: value}))
        for result in (
            dict(cases=["first", "third", "second"]), dict(actual=[1, 1, "ok"]),
            dict(actual=[1.0, True, "ok"]), dict(actual=[1, True]),
            dict(primary_sha="0" * 64), dict(actual=[1, True, "wrong"]),
        ):
            doc = deepcopy(self.opinion)
            doc["results"]["x13"].update(result)
            self.reject(self.review, encode(doc))
        for data in ("PASS", '{"x":1,"x":1}', "[]", "{}", '{"a":NaN}', b"\xff"):
            self.reject(self.review, data)
        self.reject(self.raw, encode(self.primary))  # Same facts, different bytes.
        for change in (dict(reviewer="other"), dict(sources=[self.review])):
            cmd = deepcopy(saved)
            cmd["reports"][0].update(change)
            with self.assertRaises(Rejected):
                self.change(**cmd)
        self.assertEqual(self.change(**saved)["phase"], "ACCEPTED")
        self.write(self.review, "{}")
        self.assertTrue(self.card()["stale"])
        with self.ws.connect() as db:
            validate_history(db)

    def reject(self, path, data):
        before = (self.root / path).read_bytes()
        self.write(path, data)
        cmd = deepcopy(self.accept)
        cmd["basis"][path] = self.ws.hash_file(path)
        row = self.card()["structured"]["x13"]
        self.assertEqual(row["status"], "STOP", row)
        self.assertNotIn("report", row)
        with self.assertRaises(Rejected):
            self.change(**cmd)
        self.write(path, before)

    def test_manual_check_alongside_contract(self):
        self.hold(manual=True)
        extra = {"extra.txt": self.ws.hash_file("extra.txt")}
        self.accept["basis"].update(extra)
        self.accept["reports"].append(dict(
            id="hand", reviewer="reader", source="extra.txt", sources=list(extra),
            trial=self.ident["trial"], files=extra, actual="green",
        ))
        self.assertEqual(self.change(**self.accept)["phase"], "ACCEPTED")
        with self.ws.connect() as db:
            validate_history(db)

    def test_shared_invalid_verdict_is_not_repeated_in_the_brief(self):
        self.hold(33)
        self.write(self.review, encode(self.opinion | dict(result="X" * 32768)))
        brief = self.op["role_brief"]("r", ["t"], role="owner")
        rows = brief["items"][0]["checks"]
        self.assertEqual(len(rows), 33)
        self.assertLess(len(encode(brief).encode()), 32768)
        for row in rows.values():
            self.assertEqual(row["status"], "STOP")
            self.assertNotIn("result", row)
            self.assertIn(f"{self.review}: invalid result", row["errors"])

    def test_unknown_does_not_hide_rejection(self):
        self.hold()
        (self.root / self.raw).unlink()
        row = self.card()["structured"]["x0"]
        self.assertEqual(row["status"], "UNKNOWN")
        self.assertNotIn(str(self.root), str(row["errors"]))
        self.write(self.review, encode(self.opinion | dict(result="reject")))
        row = self.card()["structured"]["x0"]
        self.assertEqual(row["status"], "STOP")
        self.assertEqual(row["result"], "reject")
        self.assertEqual(row["findings"], [1])
        self.assertNotIn("actual", row)
        self.assertNotIn("report", row)

    def test_runner_and_shared_documents_beyond_card_preview(self):
        self.hold(13, runner=True)
        self.assertEqual(self.change(**self.accept)["phase"], "ACCEPTED")
        with self.ws.connect() as db:
            validate_history(db)


if __name__ == "__main__":
    unittest.main()
