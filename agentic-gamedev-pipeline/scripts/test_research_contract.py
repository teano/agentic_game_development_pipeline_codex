"""Keep one approval boundary across the plan, contributions and optional navigation."""

from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def text(path):
    return (SKILLS / path).read_text(encoding="utf-8")


class ResearchContract(unittest.TestCase):
    def test_decision_record_and_permissions(self):
        plan = text("gamedev-refactoring/references/plan.md")
        for term in (
            "Requirements writes and updates one plan",
            "even without an execution request",
            "outside the checkout",
            "ban on writes",
            "significant decision",
            "decisive values",
            "SHA-256 of the whole document",
        ):
            self.assertIn(term, plan)

    def test_review_and_handoff(self):
        review = text("gamedev-review/references/survey.md")
        for term in (
            "directly to the affected specialist",
            "counterexample in each area",
            "through the detail to the summary",
            "Recheck affected decisions",
        ):
            self.assertIn(term, review)
        delivery = text("gamedev-refactoring/references/delivery.md")
        self.assertIn("each engineer and independent QA checker", delivery)
        self.assertIn("exact decision sections or chat passages", delivery)

    def test_section_ownership_and_final_identity(self):
        plan = text("gamedev-refactoring/references/plan.md")
        survey = text("gamedev-review/references/survey.md")
        stage = text("gamedev-refactoring/SKILL.md")
        author = text("gamedev-requirements/SKILL.md")
        self.assertIn("one owner per shared decision", stage)
        self.assertIn("Check available capacity", stage)
        self.assertIn("after writers stop", plan)
        self.assertIn("SHA-256 of every final section", plan)
        self.assertIn("presentation and resumption", plan)
        self.assertIn("Keep a single file where required", plan)
        self.assertIn("distinguishing input", plan)
        self.assertIn("closest alternative", plan)
        self.assertIn("Link each authorized specialist section", author)
        self.assertLess(survey.index("independent assessment"), survey.index("check ready sections"))
        self.assertIn("exact section identities", survey)
        self.assertIn("closest differing input", survey)

    def test_review_handoff_reaches_the_stage_owner(self):
        plan = text("gamedev-refactoring/references/plan.md")
        self.assertIn("without waiting for the verdict", plan)
        self.assertIn("Never wait for a sibling's final reply", plan)
        self.assertIn("joins the matching candidate and verdict", plan)
        for route in ("gamedev-requirements/SKILL.md", "gamedev-refactoring/SKILL.md",
                      "gamedev-review/references/survey.md"):
            self.assertIn("#review-handoff", text(route))
        self.assertIn("wake-capable correction", text("gamedev-review/references/survey.md"))
        self.assertNotIn("Return the checked version", text("gamedev-requirements/SKILL.md"))

    def test_plan_only_model_policy(self):
        policy = text("gamedev-pipeline/references/agent-model-policy.md")
        rule = policy.split("## Refactoring plan only", 1)[1].split("## Action rules", 1)[0]
        self.assertIn("never user or project overrides", rule)
        self.assertIn("A plan within a request to execute", rule)
        self.assertIn("client chooses the root", rule)
        self.assertIn("Delegated refactoring owner and Requirements editor — `gpt-6.2-sol` high", rule)
        self.assertIn("Subject owner — `gpt-6.2-sol` high", rule)
        self.assertIn("Otherwise use `gpt-6.1-terra` high", rule)
        self.assertIn("`gpt-6-luna` high", rule)
        self.assertIn("Independent plan challenge — `gpt-6.2-sol` xhigh", rule)
        self.assertIn("Resume the eligible author or reviewer", rule)
        for skill in ("gamedev-orchestrator", "gamedev-refactoring"):
            self.assertIn("#refactoring-plan-only", text(skill + "/SKILL.md"))

    def test_orchestrator_passes_both_owner_fields(self):
        entry = text("gamedev-orchestrator/SKILL.md").split("## Optional refactoring", 1)[1]
        example = entry.split("Only on explicit request", 1)[0]
        self.assertIn('fork_turns="none"', example)
        self.assertIn('model="gpt-6.2-sol"', example)
        self.assertIn('reasoning_effort="high"', example)
        self.assertIn("user or project overrides that field", example)
        self.assertIn("including execution", example)

    def test_blind_ready_event_and_multi_author_returns(self):
        plan = text("gamedev-refactoring/references/plan.md")
        for term in ("signals readiness to Requirements once", "without sharing findings",
                     "one consolidated list of open findings", "including unchanged sections",
                     "Any changed byte", "once all material returns are closed"):
            self.assertIn(term, plan)
        review = text("gamedev-review/references/survey.md")
        self.assertIn("Compare shared claims across all relevant sections", review)
        self.assertIn("If the map is unavailable or incomplete, enumerate directly", review)
        guide = text("gamedev-pipeline/references/project-mcp.md")
        self.assertIn("external cache permission", guide)
        self.assertIn("Never widen a scope", guide)

    def test_scoped_review_search(self):
        scope = text("gamedev-pipeline/references/artifacts-and-approval.md")
        self.assertIn("each resolved path and pass it as one argument", scope)
        self.assertIn("Replace a reviewer whose independence was compromised", scope)
        self.assertIn("authorized search root", text("gamedev-review/SKILL.md"))
        self.assertIn("authorized search roots", text("gamedev-refactoring/SKILL.md"))

    def test_scoped_navigation_and_waits(self):
        guide = text("gamedev-pipeline/references/project-mcp.md")
        self.assertIn("1–16", guide)
        self.assertIn("1–60", guide)
        self.assertIn("boundary_links", guide)
        self.assertIn("Expand a full-page ticket", guide)
        self.assertIn("directly", guide)
        self.assertIn("long interruptible wait", text("gamedev-orchestrator/SKILL.md"))

    def test_navigation_independent_of_ledger(self):
        guide = text("gamedev-pipeline/references/project-mcp.md")
        self.assertIn("optional navigation", guide)
        self.assertIn("skip MCP, its CLI and the ledger", guide)
        self.assertIn("without the journal", guide)
        for skill in SKILLS.glob("*/SKILL.md"):
            body = skill.read_text(encoding="utf-8")
            self.assertIn("Check storage permission", body)
            for name in ("plan_update_step", "plan_get_active", "evidence_summary", "task_context"):
                self.assertNotIn(name, body)
