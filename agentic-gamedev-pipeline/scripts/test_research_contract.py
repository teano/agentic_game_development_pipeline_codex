"""Regression checks for the single research document and optional integration."""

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
