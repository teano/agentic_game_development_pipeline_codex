"""Small, deterministic comparisons for baseline acquisition only."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline_batch import summarize, summarize_cases
from test_work_ledger import Fixture
from ledger.workspace import digest

BASE = "a" * 64
SOURCE = "b" * 64


def event(label, value, source=SOURCE):
    return BASE, label, value, source


class TestBatch(unittest.TestCase):
    def test_exact_identity(self):
        required = {"a": False, "b": 3}
        data = [event("a", False), event("b", 3)]
        result = summarize(BASE, required, data)
        self.assertEqual(result, summarize(BASE, required, reversed(data)))
        self.assertEqual((result["missing"], result["different"]), (0, 0))
        for changed in (
            summarize(BASE, {"a": 0, "b": 3}, data),
            summarize(BASE, required, [data[0], event("b", 3, "c"*64)]),
            summarize(BASE, required, [data[0], event("b", 2)]),
        ):
            self.assertNotEqual(changed["comparison"], result["comparison"])

    def test_missing_and_different(self):
        result = summarize(BASE, {"later": 2, "undo": True}, [event("undo", 1)])
        self.assertEqual(result["first_missing"], "later")
        self.assertEqual(result["first_difference"], "undo")
        self.assertEqual(result["observed"], 1)
        self.assertEqual(result["required"], 2)

    def test_ambiguous_evidence_is_invalid(self):
        for rows in (
            [event("x", True)]*2, [event("other", True)], [event("x", True, "")],
            [event("x", 1.0)], [event("x", None)], [event("x", "")], [event("x", " ")],
            [("b"*64, "x", True, SOURCE)],
        ):
            with self.assertRaises(ValueError):
                summarize(BASE, {"x": True}, rows)
        for expected in ({}, {"x": None}, {"": "x"}, {"a\nb": True}, {" space": 1}):
            with self.assertRaises(ValueError):
                summarize(BASE, expected, [])

    def test_lazy_reader_cannot_rewrite_the_approved_criteria(self):
        required = {"first": 6, "late": 1}

        def observations():
            yield event("first", 7)
            required.clear()

        report = summarize(BASE, required, observations())
        self.assertEqual(report["required"], 2)
        self.assertEqual(report["first_missing"], "late")
        self.assertEqual(report["first_difference"], "first")

    def test_independent_record_errors_do_not_hide_later_failures(self):
        expected = {"a": 1, "bad": 2, "late": 3}

        def load(case):
            expected.clear()
            return event(case, {"a": 1, "bad": None, "late": 99}[case])

        report, errors = summarize_cases(BASE, expected, load)
        self.assertEqual(list(errors), ["bad"])
        self.assertEqual(report["first_missing"], "bad")
        self.assertEqual(report["first_difference"], "late")
        self.assertEqual(report["required"], 3)

    def test_case_reader_keeps_bad_bindings_and_errors_open(self):
        def load(case):
            if case == "absent":
                raise FileNotFoundError("absent")
            if case == "wrong":
                return event("ok", 1)
            if case == "stale":
                return ("b"*64, case, 1, SOURCE)
            return event(case, 1)

        expected = dict.fromkeys(["absent", "wrong", "stale", "ok"], 1)
        report, errors = summarize_cases(BASE, expected, load)
        self.assertEqual(set(errors), {"absent", "wrong", "stale"})
        self.assertEqual(report["observed"], 1)
        self.assertEqual(report["missing"], 3)

    def test_unencodable_fact_does_not_hide_later_defects(self):
        bad_values = ["\ud800"]
        if sys.get_int_max_str_digits():
            bad_values.append(10 ** sys.get_int_max_str_digits())
        for bad in bad_values:
            report, errors = summarize_cases(
                BASE, {"bad": 1, "late": 3},
                lambda key: event(key, bad if key == "bad" else 99),
            )
            self.assertEqual(list(errors), ["bad"])
            self.assertEqual(report["first_missing"], "bad")
            self.assertEqual(report["first_difference"], "late")

    def test_scale_and_late_loss(self):
        expected = {str(i): i for i in range(10000)}
        result = summarize(BASE, expected, (event(str(i), i) for i in range(9999)))
        self.assertEqual(result["first_missing"], "9999")
        self.assertLess(len(str(result)), 500)

class FrozenOriginal(Fixture):
    def test_partial_or_stale_batches_never_unlock_first_change(self):
        actions = self.op["plan_update_step"]
        active = self.op["plan_get_active"]
        batches = ["entry", "late"]
        steps = [
            dict(id=k, goal="capture", areas=["Original/" + k], checks=["read"])
            for k in batches
        ] + [dict(id="first", after=batches, goal="proposed change", checks=["verify"])]
        actions("run", "start", "owner", "open", steps=steps, note="fixture")
        for k in batches:
            self.assertTrue(active("run", "first")["items"][0]["blocked_by"])
            path = "Original/" + k
            self.write(path, k)
            actions("run", k+"1", "dev", "begin", k)
            job = actions("run", k+"2", "dev", "submit", k, 1, files=[path], note=k)
            report = "Check/" + k + ".txt"
            self.write(report, "independent " + k)
            actions("run", k+"3", "qa", "review", k, 2, observed=job["candidate"],
                    note="lab", reports=[dict(id="read", status="PASS", files=[report],
                    observation=k, expected=k, actual=k)])
            held = active("run", k)["items"][0]
            basis = {report: digest(("independent " + k).encode())}
            actions("run", k+"4", "owner", "accept", k, 3,
                    note="fixture decision", trial=held["trial"], observed=job["candidate"],
                    proof_sha=held["proof_sha"], basis=basis, reports=[dict(
                        id="read", reviewer="checker", source=report, sources=[report],
                        files=basis, actual=k, trial=held["trial"])])
        self.assertEqual(active("run")["items"][0]["task"], "first")
        self.write("Original/late", "unapproved")
        self.assertEqual(active("run")["total"], 0)

    def test_role_routes_agree_on_complete_original(self):
        skills = Path(__file__).resolve().parents[1] / "skills"
        for path, phrase in (
            ("refactoring/SKILL.md", "No partial release or rolling originals"),
            ("refactoring/references/evidence.md", "before the first product edit"),
            ("refactoring/references/plan.md", "proposed waves before approval"),
            ("refactoring/references/delivery.md", "complete frozen set"),
            ("qa-lead/SKILL.md", "Do not release a partial baseline"),
            ("dev-lead/SKILL.md", "every affected consumer across the approved scope"),
            ("review/references/survey.md", "unjustified checks"),
        ):
            with self.subTest(path=path):
                self.assertIn(phrase, (skills / ("gamedev-" + path)).read_text(encoding="utf-8"))

    def test_coordinators_share_bounded_replay_policy_and_delivery_route(self):
        skills = Path(__file__).resolve().parents[1] / "skills"
        policy = "agent-model-policy.md#original-capture"
        for role in ("refactoring", "qa-lead", "dev-lead"):
            body = (skills / ("gamedev-" + role) / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(policy, body)
            self.assertIn("followup_task", body)
        rules = (skills / "gamedev-pipeline/references/agent-model-policy.md").read_text(
            encoding="utf-8"
        )
        section = rules.split("## Original capture", 1)[1].split("## ", 1)[0]
        self.assertIn("separate gpt-6.1-terra medium workers", section)
        self.assertIn("elevated risk", section)
        qa = (skills / "gamedev-qa/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("before reading results", qa)
        self.assertIn("Continue checking other claims after a failure", qa)

    def test_shared_preflight_and_original_state_boundaries(self):
        skills = Path(__file__).resolve().parents[1] / "skills"

        def text(relative):
            return (skills / ("gamedev-" + relative)).read_text(encoding="utf-8")

        for role in ("orchestrator", "refactoring"):
            self.assertIn("project-mcp.md#benchmark-preflight", text(role + "/SKILL.md"))
        for role in ("dev-lead", "qa-lead"):
            self.assertIn("Only for refactoring, use the [original capture", text(role + "/SKILL.md"))
        self.assertIn("## Benchmark preflight", text("pipeline/references/project-mcp.md"))
        evidence = text("refactoring/references/evidence.md")
        self.assertIn("versioned setup procedure", evidence)
        self.assertIn("independently proved opening value", evidence)
        self.assertIn("before the first product write", text("refactoring/references/delivery.md"))
        self.assertIn("even if the ledger permits work", text("engineer/SKILL.md"))

    def test_disabled_or_failed_observer_cannot_satisfy_an_unrelated_case(self):
        expected = {"attempt.denied": False, "attempt.retried": True, "late.delivered": True}
        result = summarize(BASE, expected, [
            event("attempt.denied", True), event("attempt.retried", True)
        ])
        self.assertEqual(result["first_difference"], "attempt.denied")
        self.assertEqual(result["first_missing"], "late.delivered")


if __name__ == "__main__":
    unittest.main()
