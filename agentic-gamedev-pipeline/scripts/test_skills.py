#!/usr/bin/env python3
"""Check the current skill package's metadata and local references.

Requires PyYAML, also used by Codex skill-creator's syntax validator.
This suite reads package files only; it does not run a workflow or product.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True

import yaml


BUNDLE = Path(__file__).resolve().parents[1]
REPOSITORY = BUNDLE.parent
SKILLS = BUNDLE / "skills"
PUBLIC_SKILLS = {
    "gamedev-requirements",
    "gamedev-specification",
    "gamedev-development-plan",
    "gamedev-orchestrator",
    "gamedev-refactoring",
    "gamedev-pipeline",
    "gamedev-refinement",
    "gamedev-engineer",
    "gamedev-qa",
    "gamedev-qa-lead",
    "gamedev-dev-lead",
    "gamedev-review",
    "gamedev-documentation-finisher",
}
MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


class SkillPackageTests(unittest.TestCase):
    def test_scoped_navigation_and_review(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        guide = (refs / "project-mcp.md").resolve()
        survey = (SKILLS / "gamedev-review/references/survey.md").resolve()
        plan = SKILLS / "gamedev-refactoring/references/plan.md"
        self.assertIn((survey, "challenge-a-gap"), self.local_routes(plan))
        for src in (survey, refs / "artifacts-and-approval.md"):
            self.assertIn((guide, "reuse-a-map-result"), self.local_routes(src))
        text = guide.read_text(encoding="utf-8")
        for contract in ("map_format=2", "map_format=1", "map_batch", "truncated", "ticket", "generation",
                         "boundary_links", "original query", "context", "order", "work_ledger.py"):
            self.assertIn(contract, text)
        self.assertIn("including plan-only", survey.read_text(encoding="utf-8"))
        self.assertIn("final architecture reviewer", survey.read_text(encoding="utf-8"))

    def test_discoverable_entry_points(self) -> None:
        entries = {path.parent.name: path for path in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(PUBLIC_SKILLS, set(entries))
        for name, path in entries.items():
            with self.subTest(skill=name):
                text = path.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                frontmatter, body = text[4:].split("\n---\n", 1)
                metadata = yaml.safe_load(frontmatter)
                self.assertEqual(name, metadata["name"])
                self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
                self.assertIsInstance(metadata["description"], str)
                self.assertTrue(metadata["description"].strip())
                self.assertTrue(body.strip())
                # A routing index alone cannot guide an assigned role.
                instructions = MARKDOWN_LINK.sub("", body)
                self.assertTrue(any(line.strip() and not line.startswith("#")
                                    and any(ch.isalpha() for ch in line)
                                    for line in instructions.splitlines()),
                                f"{name} has no instructions outside links")

    def test_refactoring_has_distinct_plan_and_feature_routes(self) -> None:
        entry = (SKILLS / "gamedev-refactoring/SKILL.md").resolve()
        interview = (SKILLS / "gamedev-requirements/SKILL.md").resolve()
        plan = (entry.parent / "references/plan.md").resolve()
        full = SKILLS / "gamedev-orchestrator/SKILL.md"
        self.assertIn((entry, ""), self.local_routes(full))
        self.assertIn((interview, "refactoring-assignment"), self.local_routes(full))
        self.assertIn((interview, ""), self.local_routes(full))
        self.assertIn((plan, ""), self.local_routes(interview))
        self.assertIn((entry, ""), self.local_routes(interview))
        routes = self.local_routes(entry)
        self.assertIn((interview, "refactoring-assignment"), routes)
        self.assertIn((plan, "decision-plan"), routes)
        self.assertIn((plan, "changes-and-resumption"), routes)
        for stage in ("specification", "development-plan", "pipeline"):
            with self.subTest(stage=stage):
                skill = (SKILLS / f"gamedev-{stage}/SKILL.md").resolve()
                self.assertIn((skill, ""), self.local_routes(full))
                self.assertNotIn(skill, {path for path, _ in routes})

    def test_refactoring_uses_one_shared_comparison_and_repair_route(self) -> None:
        entry = (SKILLS / "gamedev-refactoring/SKILL.md").resolve()
        evidence = (entry.parent / "references/evidence.md").resolve()
        routes = self.local_routes(entry)
        for role in ("engineer", "qa", "dev-lead", "qa-lead"):
            with self.subTest(role=role):
                owner = (SKILLS / f"gamedev-{role}/SKILL.md").resolve()
                self.assertIn((owner, ""), routes)
                self.assertIn((evidence, "before-editing"), self.local_routes(owner))
        review = (SKILLS / "gamedev-review/SKILL.md").resolve()
        self.assertIn((review, "final-architecture-review"), routes)
        self.assertIn((evidence, "judge-the-candidate"), self.local_routes(review))
        self.assertIn((evidence, "before-editing"), routes)
        self.assertIn((evidence, "judge-the-candidate"), routes)
        repair = (SKILLS / "gamedev-qa-lead/references/repair.md").resolve()
        self.assertIn((repair, "select-one-sender"), routes)
        scope = (SKILLS / "gamedev-pipeline/references/verification-scope.md").resolve()
        for section in ("coordination-boundary", "recover-a-missing-result", "recheck-a-repair", "release-a-resource",
                        "close-the-assignment", "coordinate-the-work"):
            with self.subTest(section=section):
                self.assertIn((scope, section), routes)
        checks = self.local_routes(evidence)
        for section in ("check-the-evidence", "protect-user-data", "recover-a-failed-check",
                        "restore-the-environment"):
            with self.subTest(section=section):
                self.assertIn((scope, section), checks)

    def test_refactoring_survey_and_challenge_reach_the_decision_plan(self) -> None:
        review = SKILLS / "gamedev-review"
        refactor = SKILLS / "gamedev-refactoring"
        survey = (review / "references/survey.md").resolve()
        plan = (refactor / "references/plan.md").resolve()
        for role, section in (("refactoring", "choose-reviewers"),
                              ("refactoring", "challenge-a-gap"),
                              ("requirements", "challenge-a-gap"),
                              ("review", "choose-reviewers"),
                              ("review", "challenge-a-gap")):
            with self.subTest(role=role, section=section):
                routes = self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md")
                self.assertIn((survey, section), routes)
        self.assertIn((plan, "decision-plan"), self.local_routes(survey))
        self.assertIn((survey, "choose-reviewers"), self.local_routes(plan))
        tech = SKILLS / "gamedev-pipeline/references/tech"
        # Specialization must still go through the role's technology selector.
        tech_links = {path for path, _ in self.local_routes(survey)
                      if path.is_relative_to(tech.resolve())}
        self.assertEqual({(tech / "review.md").resolve()}, tech_links)

    def test_refactoring_preserves_one_handoff_across_roles(self) -> None:
        refs = SKILLS / "gamedev-refactoring/references"
        delivery = (refs / "delivery.md").resolve()
        for section, roles in (
            ("next-complete-result", ("refactoring", "dev-lead", "engineer")),
            ("advance-or-hold", ("orchestrator", "refactoring", "dev-lead", "qa-lead")),
            ("final-readiness", ("refactoring", "qa-lead", "qa")),
        ):
            for role in roles:
                with self.subTest(role=role, section=section):
                    routes = self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md")
                    self.assertIn((delivery, section), routes)
        for doc, section in (("plan", "decision-plan"), ("plan", "changes-and-resumption"),
                             ("evidence", "before-editing"), ("evidence", "judge-the-candidate")):
            self.assertIn(((refs / f"{doc}.md").resolve(), section),
                          self.local_routes(delivery))
        # Neither the local specification nor the near-term plan starts a feature stage.
        feature_stages = {(SKILLS / f"gamedev-{role}/SKILL.md").resolve()
                          for role in ("specification", "development-plan", "pipeline")}
        for source in (delivery, refs / "plan.md"):
            self.assertTrue(feature_stages.isdisjoint(p for p, _ in self.local_routes(source)))

    def test_refactoring_pilot_and_local_repair_routes(self) -> None:
        refs = SKILLS / "gamedev-refactoring/references"
        delivery = refs / "delivery.md"
        evidence = (refs / "evidence.md").resolve()
        for source in (delivery, SKILLS / "gamedev-qa-lead/SKILL.md",
                       SKILLS / "gamedev-qa/SKILL.md"):
            with self.subTest(path=source):
                self.assertIn((evidence, "verify-a-pilot"), self.local_routes(source))
        repair = (SKILLS / "gamedev-qa-lead/references/repair.md").resolve()
        for source in (delivery, SKILLS / "gamedev-dev-lead/SKILL.md"):
            with self.subTest(path=source):
                self.assertIn((repair, "select-one-sender"), self.local_routes(source))

    def test_refactoring_shares_the_maintenance_check_with_author_and_reviewer(self) -> None:
        evidence = (SKILLS / "gamedev-refactoring/references/evidence.md").resolve()
        for role in ("engineer", "review"):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((evidence, "prove-the-maintenance-gain"), self.local_routes(owner))
        survey = (SKILLS / "gamedev-review/references/survey.md").resolve()
        for section in ("large-types", "composite-resources"):
            self.assertIn((survey, section), self.local_routes(evidence))

    def test_dependent_returns_and_reuse_have_shared_rules(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        profiles = (refs / "engineering-profiles.md").resolve()
        evidence = SKILLS / "gamedev-refactoring/references/evidence.md"
        for role in ("qa", "engineer", "dev-lead", "qa-lead", "refactoring"):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((scope, "deliver-a-result"), self.local_routes(owner))
        for source in (evidence, SKILLS / "gamedev-engineer/SKILL.md",
                       SKILLS / "gamedev-qa/SKILL.md"):
            with self.subTest(source=source.name, role=source.parent.name):
                self.assertIn((scope, "challenge-changed-dependencies"), self.local_routes(source))
                self.assertIn((profiles, "test-infrastructure"), self.local_routes(source))
        self.assertIn((scope, "prepare-checks"), self.local_routes(profiles))
        self.assertIn((scope, "report-coverage"), self.local_routes(profiles))
        instructions = scope.read_text(encoding="utf-8")
        delivery = instructions.split("### Deliver a result", 1)[1].split("\n### ", 1)[0]
        self.assertIn("collaboration.followup_task", delivery)
        self.assertIn("collaboration.send_message", delivery)
        self.assertIn("#recover-a-missing-result", MARKDOWN_LINK.findall(delivery))

    def test_explicit_invocation_and_ui_metadata(self) -> None:
        for name in sorted(PUBLIC_SKILLS):
            with self.subTest(skill=name):
                path = SKILLS / name / "agents" / "openai.yaml"
                metadata = yaml.safe_load(path.read_text(encoding="utf-8"))
                self.assertIs(metadata["policy"]["allow_implicit_invocation"], False)
                interface = metadata["interface"]
                self.assertTrue(interface["display_name"].strip())
                self.assertGreaterEqual(len(interface["short_description"]), 25)
                self.assertLessEqual(len(interface["short_description"]), 64)
                self.assertIn(f"${name}", interface["default_prompt"])

    def test_local_references_and_supporting_document_reachability(self) -> None:
        linked_files: set[Path] = set()
        documents = list(BUNDLE.rglob("*.md")) + [REPOSITORY / "README.md"]
        for document in documents:
            for match in MARKDOWN_LINK.finditer(document.read_text(encoding="utf-8")):
                href = match.group(1).strip().strip("<>")
                if urlsplit(href).scheme:
                    continue
                path = unquote(urlsplit(href).path)
                target = (document.parent / path).resolve() if path else document.resolve()
                with self.subTest(document=document.relative_to(REPOSITORY), href=href):
                    self.assertTrue(target.is_relative_to(REPOSITORY))
                    self.assertTrue(target.is_file(), f"Missing local reference: {target}")
                    section = unquote(urlsplit(href).fragment)
                    if section and target.suffix == ".md":
                        # Local cross-skill routes use simple ATX headings.
                        headings = re.findall(
                            r"^#{1,6}\s+(.+)$", target.read_text(encoding="utf-8"), flags=re.M
                        )
                        anchors = {
                            re.sub(r"[^\w -]", "", h.lower()).strip().replace(" ", "-")
                            for h in headings
                        }
                        self.assertIn(section, anchors, f"Missing section in {target}")
                linked_files.add(target)
        supporting = {
            path.resolve()
            for directory in SKILLS.glob("*/references")
            for path in directory.rglob("*.md")
        } | {
            path.resolve()
            for directory in SKILLS.glob("*/assets")
            for path in directory.rglob("*.md")
        }
        self.assertFalse(supporting - linked_files, "Unreferenced supporting instructions")

    def test_behavior_checks_reach_authors_and_reviewers(self) -> None:
        reference = SKILLS / "gamedev-pipeline/references/behavior-and-acceptance.md"
        for relative in (
            "gamedev-requirements/SKILL.md",
            "gamedev-requirements/references/collection-and-interview.md",
            "gamedev-requirements/references/implementation-readiness-review.md",
            "gamedev-pipeline/references/architecture-review.md",
            "gamedev-specification/SKILL.md",
            "gamedev-development-plan/SKILL.md",
            "gamedev-engineer/SKILL.md",
            "gamedev-qa/SKILL.md",
        ):
            with self.subTest(source=relative):
                source = SKILLS / relative
                links = MARKDOWN_LINK.findall(source.read_text(encoding="utf-8"))
                targets = {
                    (source.parent / unquote(urlsplit(href).path)).resolve()
                    for href in links if not urlsplit(href).scheme
                }
                self.assertIn(reference.resolve(), targets)

    def test_requirements_owner_and_reader_share_interview_rules(self) -> None:
        requirements = SKILLS / "gamedev-requirements"
        interview = requirements / "references/collection-and-interview.md"
        for source in (
            requirements / "SKILL.md",
            requirements / "references/implementation-readiness-review.md",
        ):
            with self.subTest(source=source.relative_to(SKILLS)):
                links = MARKDOWN_LINK.findall(source.read_text(encoding="utf-8"))
                sections = {
                    unquote(urlsplit(href).fragment)
                    for href in links
                    if not urlsplit(href).scheme
                    and (source.parent / unquote(urlsplit(href).path)).resolve() == interview.resolve()
                }
                self.assertFalse(
                    {"filter-the-interview", "check-the-round"} - sections,
                    "Missing shared question filter or round check",
                )

    def test_requirements_review_entry_points(self) -> None:
        review = "references/implementation-readiness-review.md"
        policy = "../gamedev-pipeline/references/agent-model-policy.md#requirements-assignments"
        for name, prefix in (
            ("gamedev-requirements", ""),
            ("gamedev-orchestrator", "../gamedev-requirements/"),
        ):
            with self.subTest(skill=name):
                links = MARKDOWN_LINK.findall((SKILLS / name / "SKILL.md").read_text(encoding="utf-8"))
                self.assertIn(policy, links)
                for section in ("assign-the-review", "close-gaps-in-coverage", "before-approval"):
                    self.assertIn(f"{prefix}{review}#{section}", links)

        owner = SKILLS / "gamedev-requirements"
        links = MARKDOWN_LINK.findall((owner / "SKILL.md").read_text(encoding="utf-8"))
        self.assertIn(f"{review}#resolve-findings", links)
        self.assertIn(f"{review}#check-a-revision", links)
        interview = owner / "references/collection-and-interview.md"
        self.assertIn(
            "implementation-readiness-review.md#check-a-revision",
            MARKDOWN_LINK.findall(interview.read_text(encoding="utf-8")),
        )
        self.assertIn(
            "../" + policy, MARKDOWN_LINK.findall((owner / review).read_text(encoding="utf-8"))
        )

    def test_requirements_review_coverage_and_dispositions(self) -> None:
        path = SKILLS / "gamedev-requirements/references/implementation-readiness-review.md"
        review = path.read_text(encoding="utf-8")
        sections = re.findall(r"^## (.+)$", review, re.M)
        checkpoints = [
            "Assign the review", "Form an independent expectation", "Check three directions",
            "Close gaps in coverage", "Resolve findings", "Check a revision", "Before approval",
        ]
        self.assertEqual(checkpoints, [title for title in sections if title in checkpoints])
        directions = review.split("## Check three directions\n", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(
            ["Player and product", "Project and integration", "Data and acceptance", "Reconcile the directions"],
            re.findall(r"^### (.+)$", directions, re.M),
        )
        findings = review.split("## Resolve findings\n", 1)[1].split("\n## ", 1)[0]
        actions = re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", findings, re.M)
        dispositions = {name for name, action in actions if name != "Finding" and action.strip()}
        self.assertEqual(
            {"Supported", "Refuted", "Needs investigation", "Technical choice",
             "Product choice", "Missing access", "Outside the task"},
            dispositions,
        )

    def test_visual_guidance_reaches_each_responsible_stage(self) -> None:
        reference = (SKILLS / "gamedev-pipeline/references/visual-sources.md").resolve()
        routes = {
            "gamedev-requirements/SKILL.md": {"audit-before-the-interview"},
            "gamedev-requirements/references/collection-and-interview.md": {
                "establish-the-reference", "resolve-discrepancies",
            },
            "gamedev-requirements/references/implementation-readiness-review.md": {
                "audit-before-the-interview",
            },
            "gamedev-orchestrator/SKILL.md": {"resolve-discrepancies"},
            "gamedev-specification/SKILL.md": {"prepare-and-implement"},
            "gamedev-development-plan/SKILL.md": {"prepare-and-implement"},
            "gamedev-engineer/SKILL.md": {"prepare-and-implement", "compare-the-candidate"},
            "gamedev-pipeline/SKILL.md": {"compare-the-candidate"},
            "gamedev-qa/SKILL.md": {"compare-the-candidate"},
            "gamedev-refinement/SKILL.md": {"compare-the-candidate"},
        }
        for name, needed in routes.items():
            with self.subTest(source=name):
                source = SKILLS / name
                links = MARKDOWN_LINK.findall(source.read_text(encoding="utf-8"))
                actual = {
                    unquote(urlsplit(link).fragment)
                    for link in links
                    if not urlsplit(link).scheme
                    and (source.parent / unquote(urlsplit(link).path)).resolve() == reference
                }
                self.assertFalse(needed - actual, f"Missing visual workflow links in {name}")

    def test_motion_and_sound_guidance_reaches_affected_roles(self) -> None:
        target = (SKILLS / "gamedev-pipeline/references/motion-and-sound.md").resolve()
        sources = [
            SKILLS / f"gamedev-{role}/SKILL.md"
            for role in ("requirements", "orchestrator", "specification", "development-plan",
                         "pipeline", "engineer", "qa", "refinement")
        ]
        for name in ("collection-and-interview", "implementation-readiness-review"):
            sources.append(SKILLS / f"gamedev-requirements/references/{name}.md")
        for source in sources:
            with self.subTest(source=source.relative_to(SKILLS)):
                self.assertIn((target, ""), self.local_routes(source))

    def test_shared_integration_rules(self) -> None:
        implementation = SKILLS / "gamedev-pipeline/SKILL.md"
        roles = ("orchestrator", "development-plan", "engineer", "refinement")
        routes = [SKILLS / f"gamedev-{role}/SKILL.md" for role in roles]
        routes.extend(
            implementation.parent / "references" / name
            for name in ("spatial-layout.md", "agent-model-policy.md")
        )
        for owner in routes:
            with self.subTest(owner=owner):
                self.assertIn(
                    (implementation.resolve(), "assign-an-integrated-outcome"),
                    self.local_routes(owner),
                )

    def test_code_organization_reaches_design_local_repairs_and_review(self) -> None:
        rules = (SKILLS / "gamedev-pipeline/references/architecture-review.md").resolve()
        for role in ("specification", "development-plan", "dev-lead", "pipeline",
                     "refinement", "engineer", "review"):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((rules, "organize-changed-code"), self.local_routes(owner))

        review = (SKILLS / "gamedev-review/SKILL.md").read_text(encoding="utf-8")
        general, heading, _ = review.partition("## Final architecture review")
        self.assertTrue(heading)
        self.assertIn("../gamedev-pipeline/references/architecture-review.md#organize-changed-code",
                      MARKDOWN_LINK.findall(general))

        engineer = (SKILLS / "gamedev-engineer/SKILL.md").resolve()
        for role in ("dev-lead", "refinement"):
            with self.subTest(coordinator=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((engineer, ""), self.local_routes(owner))

    def test_time_boundaries_reach_planning_authors_and_independent_checks(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        rules = (refs / "behavior-and-acceptance.md").resolve()
        sources = [SKILLS / f"gamedev-{role}/SKILL.md"
                   for role in ("development-plan", "engineer", "qa")]
        sources.extend((refs / "engineering-profiles.md", refs / "verification-scope.md"))
        for source in sources:
            with self.subTest(source=source.relative_to(SKILLS)):
                self.assertIn((rules, "check-time-boundaries"), self.local_routes(source))

    def test_documented_roles_are_reachable_from_the_package(self) -> None:
        entries = {(SKILLS / name / "SKILL.md").resolve() for name in PUBLIC_SKILLS}
        documented = {path for path, _ in self.local_routes(REPOSITORY / "README.md")}
        self.assertFalse(entries - documented)
        pipeline = SKILLS / "gamedev-pipeline/SKILL.md"
        finisher = SKILLS / "gamedev-documentation-finisher/SKILL.md"
        self.assertIn((finisher.resolve(), ""), self.local_routes(pipeline))

    def test_technology_routes_are_scoped_to_the_assignment(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        tech = refs / "tech"
        roles = {
            "engineer": ("engineer", "dev-lead"),
            "qa": ("qa", "qa-lead"),
            "review": ("review",),
        }
        for role, owners in roles.items():
            entry = (tech / f"{role}.md").resolve()
            self.assertIn((entry, ""), self.local_routes(refs / "artifacts-and-approval.md"))
            for owner in owners:
                with self.subTest(owner=owner):
                    routes = self.local_routes(SKILLS / f"gamedev-{owner}/SKILL.md")
                    direct = {p for p, _ in routes if p.is_relative_to(tech)}
                    self.assertEqual({entry}, direct)

            # A selected file must not pull in another role or technology.
            suffix = "author" if role == "engineer" else role
            expected = {
                "C#": "csharp-qa" if role == "qa" else "csharp",
                "Unity": f"unity-{suffix}",
                "JavaScript": f"javascript-{suffix}",
                "Web UI": f"web-ui-{suffix}",
            }
            links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", entry.read_text(encoding="utf-8"))
            for label, name in expected.items():
                with self.subTest(role=role, technology=label):
                    card = tech / f"{name}.md"
                    self.assertIn((label, card.name), links)
                    self.assertTrue(card.read_text(encoding="utf-8").strip())
                    self.assertFalse(self.local_routes(card))

        declarations = (tech / "declarations.md").resolve()
        architecture = self.local_routes(refs / "architecture-review.md")
        self.assertEqual({declarations}, {p for p, _ in architecture if p.is_relative_to(tech)})
        self.assertIn(((tech / "csharp.md").resolve(), ""), self.local_routes(declarations))

    def test_prefab_guidance_is_optional_and_shared_by_author_and_review(self) -> None:
        tech = SKILLS / "gamedev-pipeline/references/tech"
        prefab = (tech / "unity-prefab.md").resolve()
        sources = {
            path.name for path in tech.glob("*.md")
            if (prefab, "") in self.local_routes(path)
        }
        self.assertEqual({"engineer.md", "review.md"}, sources)
        self.assertTrue(prefab.read_text(encoding="utf-8").strip())
        self.assertFalse(self.local_routes(prefab))

    def test_automation_coverage_uses_shared_evidence_and_recovery(self) -> None:
        def automation_links(source: Path) -> set[str]:
            return {
                link
                for paragraph in source.read_text(encoding="utf-8").split("\n\n")
                if re.search(r"\bautomat(?:ed|ion)\b", paragraph, re.IGNORECASE)
                for link in MARKDOWN_LINK.findall(paragraph)
            }

        scope = "gamedev-pipeline/references/verification-scope.md"
        for role in ("engineer", "qa", "review"):
            with self.subTest(role=role):
                links = automation_links(SKILLS / f"gamedev-{role}/SKILL.md")
                self.assertIn(f"../{scope}#check-the-evidence", links)
        self.assertIn("#recover-a-failed-check", automation_links(SKILLS / scope))

    def test_observation_and_recovery_follow_existing_roles(self) -> None:
        ref = (SKILLS / "gamedev-pipeline/references/verification-scope.md").resolve()
        for role, section in (("development-plan", "check-the-evidence"),
                              ("qa", "recover-a-failed-check"),
                              ("qa-lead", "recover-a-failed-check")):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((ref, section), self.local_routes(owner))
        self.assertIn((ref, "recheck-a-repair"), self.local_routes(ref))

    def test_setup_and_evidence_rules(self) -> None:
        scope = (SKILLS / "gamedev-pipeline/references/verification-scope.md").resolve()
        for role, anchor in (
            ("engineer", "prepare-the-environment"),
            ("pipeline", "prepare-the-environment"),
            ("pipeline", "recover-a-failed-check"),
            ("qa", "check-the-evidence"),
            ("refinement", "check-the-evidence"),
        ):
            with self.subTest(role=role, anchor=anchor):
                self.assertIn((scope, anchor), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_verification_scope_reaches_run_owners(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = refs / "verification-scope.md"
        for role, anchor in {
            "development-plan": "before-a-costly-run",
            "orchestrator": "coordinate-the-work",
            "pipeline": "",
            "engineer": "",
            "qa": "",
            "refinement": "",
        }.items():
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((scope.resolve(), anchor), self.local_routes(owner))
        self.assertIn(
            ((refs.parent / "SKILL.md").resolve(), "persist-through-recoverable-failures"),
            self.local_routes(scope),
        )

    def test_check_selection_reaches_planning_and_both_verification_roles(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        for role in ("development-plan", "engineer", "qa-lead", "qa"):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((scope, "select-checks"), self.local_routes(owner))
        self.assertIn(((refs / "behavior-and-acceptance.md").resolve(), "use-supplied-data"),
                      self.local_routes(scope))
        self.assertIn((scope, "before-a-costly-run"),
                      self.local_routes(SKILLS / "gamedev-qa-lead/SKILL.md"))

    def test_trigger_is_shared_by_author_reviewer_and_recheck(self) -> None:
        scope = (SKILLS / "gamedev-pipeline/references/verification-scope.md").resolve()
        for path in ("gamedev-engineer/SKILL.md", "gamedev-qa-lead/SKILL.md",
                     "gamedev-qa/SKILL.md", "gamedev-refactoring/references/evidence.md"):
            with self.subTest(path=path):
                self.assertIn((scope, "verify-the-trigger"), self.local_routes(SKILLS / path))
        profiles = SKILLS / "gamedev-qa/references/profiles.md"
        for source, headings, link in (
            (scope, ("Before a costly run", "Qualify a long run", "Recover a failed check",
                     "Recheck a repair"), "#verify-the-trigger"),
            (profiles, ("Gameplay and user flow", "Data and recovery"),
             "../../gamedev-pipeline/references/verification-scope.md#verify-the-trigger"),
        ):
            text = source.read_text(encoding="utf-8")
            for heading in headings:
                with self.subTest(section=heading):
                    match = re.search(r"^#{2,3} " + re.escape(heading) + r"$", text, re.M)
                    self.assertIsNotNone(match)
                    body = re.split(r"^#{1,6} ", text[match.end():], maxsplit=1, flags=re.M)[0]
                    self.assertIn(link, MARKDOWN_LINK.findall(body))

    def test_process_reuse_preserves_recovery_and_resource_checks(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        for owner in (refs / "engineering-profiles.md", SKILLS / "gamedev-qa/SKILL.md"):
            with self.subTest(owner=owner):
                self.assertIn((scope, "reuse-a-process"), self.local_routes(owner))
        text = scope.read_text(encoding="utf-8")
        setup, reuse = text.split("### Reuse a process\n", 1)
        self.assertIn("#reuse-a-process", MARKDOWN_LINK.findall(
            setup.split("### Prepare checks\n", 1)[1]))
        links = MARKDOWN_LINK.findall(reuse.split("\n### ", 1)[0])
        for route in ("#plan-recovery", "#release-a-resource"):
            self.assertIn(route, links)

    def test_infrastructure_and_diagnosis_use_the_shared_evidence_rules(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        self.assertIn((scope, "keep-evidence-compact"),
                      self.local_routes(refs / "engineering-profiles.md"))
        measurements = scope.read_text(encoding="utf-8").split(
            "### Return measurements\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("#keep-evidence-compact", MARKDOWN_LINK.findall(measurements))
        for role in ("engineer", "qa", "qa-lead"):
            with self.subTest(role=role):
                self.assertIn((scope, "recover-a-failed-check"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_qa_handoffs_reach_the_same_lead_and_repair_policy(self) -> None:
        lead = SKILLS / "gamedev-qa-lead"
        entry = (lead / "SKILL.md").resolve()
        guard = (lead / "scripts/repair_guard.py").resolve()
        repair = (lead / "references/repair.md").resolve()
        profiles = (SKILLS / "gamedev-qa/references/profiles.md").resolve()
        for role in ("development-plan", "orchestrator", "pipeline", "refinement", "qa", "review"):
            with self.subTest(role=role):
                self.assertIn((entry, ""), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        for role in ("pipeline", "refinement", "engineer", "qa-lead"):
            with self.subTest(role=role):
                self.assertIn((repair, ""), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        for owner in (entry, SKILLS / "gamedev-qa/SKILL.md"):
            self.assertIn((profiles, ""), self.local_routes(owner))
        self.assertIn((guard, ""), self.local_routes(repair))
        self.assertIn(((SKILLS / "gamedev-qa/SKILL.md").resolve(), ""), self.local_routes(entry))
        self.assertIn(((SKILLS / "gamedev-pipeline/SKILL.md").resolve(), "final-integrated-acceptance"),
                      self.local_routes(entry))

    def test_dev_lead_and_shared_risk_routes(self) -> None:
        lead = (SKILLS / "gamedev-dev-lead/SKILL.md").resolve()
        refs = SKILLS / "gamedev-pipeline/references"
        profiles = (refs / "engineering-profiles.md").resolve()
        coordination = ((refs / "verification-scope.md").resolve(), "coordinate-the-work")
        for role in ("development-plan", "orchestrator", "pipeline", "refinement", "engineer", "qa-lead"):
            with self.subTest(role=role):
                self.assertIn((lead, ""), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        for role in ("dev-lead", "pipeline", "engineer", "qa", "qa-lead", "refinement"):
            with self.subTest(role=role):
                routes = self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md")
                self.assertIn((profiles, ""), routes)
                self.assertIn(coordination, routes)
        routes = self.local_routes(profiles)
        for file, section in (("spatial-layout", "build-ui-from-shared-rules"),
                              ("visual-sources", "compare-the-candidate"),
                              ("motion-and-sound", ""),
                              ("verification-scope", "check-the-evidence")):
            self.assertIn(((refs / (file + ".md")).resolve(), section), routes)
        repair = (SKILLS / "gamedev-qa-lead/references/repair.md").resolve()
        self.assertIn((repair, ""), self.local_routes(lead))
        self.assertIn((lead, ""), self.local_routes(repair))
        self.assertIn(coordination, self.local_routes(repair))

    def test_current_recipient_and_wait_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        repair = SKILLS / "gamedev-qa-lead/references/repair.md"
        for section, roles in (
            ("deliver-a-result", ("pipeline", "refinement", "dev-lead", "qa-lead",
                                  "engineer", "qa", "review")),
            ("before-waiting", ("orchestrator", "pipeline", "refinement", "dev-lead", "qa-lead")),
        ):
            for role in roles:
                with self.subTest(section=section, role=role):
                    self.assertIn((scope, section), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
            self.assertIn((scope, section), self.local_routes(repair))
        self.assertIn((scope, "deliver-a-result"), self.local_routes(refs / "artifacts-and-approval.md"))

    def test_result_and_authority_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        handoff = (refs / "artifacts-and-approval.md").resolve()
        repair = SKILLS / "gamedev-qa-lead/references/repair.md"
        for target, section, roles in (
            (scope, "return-measurements", ("engineer", "qa", "dev-lead", "qa-lead")),
            (handoff, "carry-forward-authority",
             ("orchestrator", "pipeline", "refinement", "dev-lead", "qa-lead")),
            (scope, "recover-a-missing-result",
             ("orchestrator", "pipeline", "refinement", "dev-lead", "qa-lead")),
        ):
            for role in roles:
                with self.subTest(section=section, role=role):
                    routes = self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md")
                    self.assertIn((target, section), routes)
        self.assertIn((scope, "recover-a-missing-result"), self.local_routes(repair))
        self.assertIn((scope, "return-measurements"), self.local_routes(handoff))

    def test_infrastructure_and_delivery_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        profiles = (refs / "engineering-profiles.md").resolve()
        scope = (refs / "verification-scope.md").resolve()
        for target, section, roles in (
            (profiles, "test-infrastructure", ("dev-lead", "engineer", "qa-lead", "qa")),
            (profiles, "verify-derived-artifacts",
             ("development-plan", "dev-lead", "engineer", "qa", "refinement")),
            (scope, "qualify-a-long-run", ("engineer", "qa", "qa-lead")),
            (scope, "reconcile-remaining-checks", ("pipeline", "refinement", "qa-lead")),
            (scope, "estimate-remaining-work", ("orchestrator", "pipeline", "refinement")),
            ((refs / "visual-sources.md").resolve(), "compare-the-candidate",
             ("development-plan", "pipeline", "engineer", "qa-lead", "qa", "refinement")),
        ):
            for role in roles:
                with self.subTest(section=section, role=role):
                    self.assertIn((target, section), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        self.assertIn((scope, "qualify-a-long-run"), self.local_routes(profiles))
        self.assertIn((scope, "recheck-a-repair"), self.local_routes(scope))

    def test_related_followups_reach_refinement(self) -> None:
        owner = (SKILLS / "gamedev-refinement/SKILL.md").resolve()
        for role in ("orchestrator", "pipeline"):
            with self.subTest(role=role):
                self.assertIn((owner, "continue-across-requests"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_build_and_preparation_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        build = (refs / "engineering-profiles.md").resolve()
        for role in ("refinement", "dev-lead", "engineer", "qa"):
            with self.subTest(role=role):
                self.assertIn((build, "systems-and-integration"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        self.assertIn(((refs / "verification-scope.md").resolve(), "prepare-the-environment"),
                      self.local_routes(SKILLS / "gamedev-qa-lead/SKILL.md"))

    def test_stateful_check_and_recovery_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = (refs / "verification-scope.md").resolve()
        for section, roles in (
            ("protect-user-data", ("development-plan", "engineer", "qa")),
            ("plan-recovery", ("development-plan", "pipeline", "refinement", "dev-lead",
                               "engineer", "qa-lead", "qa")),
            ("restore-the-environment", ("engineer", "qa", "qa-lead")),
            ("release-a-resource", ("orchestrator", "pipeline", "refinement", "dev-lead",
                                    "engineer", "qa-lead", "qa")),
        ):
            for role in roles:
                with self.subTest(section=section, role=role):
                    self.assertIn((scope, section), self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        self.assertIn((scope, "plan-recovery"), self.local_routes(refs / "artifacts-and-approval.md"))
        self.assertIn((scope, "release-a-resource"),
                      self.local_routes(SKILLS / "gamedev-qa-lead/references/repair.md"))

    def test_connected_path_from_planning_through_acceptance(self) -> None:
        path = (SKILLS / "gamedev-pipeline/references/behavior-and-acceptance.md").resolve()
        for role in ("development-plan", "pipeline", "refinement", "qa-lead", "qa"):
            with self.subTest(role=role):
                self.assertIn((path, "walk-the-actual-path"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_documentation_returns_to_delivery_owner(self) -> None:
        refs = SKILLS / "gamedev-pipeline"
        links = self.local_routes(SKILLS / "gamedev-documentation-finisher/SKILL.md")
        self.assertIn(((refs / "references/verification-scope.md").resolve(), "deliver-a-result"), links)
        self.assertIn(((refs / "SKILL.md").resolve(), "final-integrated-acceptance"), links)

    def test_runtime_and_repair_handoffs(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        scope = refs / "verification-scope.md"
        repair = SKILLS / "gamedev-qa-lead/references/repair.md"
        for section, roles in (
            ("coordination-boundary", ("orchestrator", "pipeline", "refinement")),
            ("independent-operation", ("pipeline", "refinement", "qa-lead", "qa")),
            ("recheck-a-repair", ("engineer", "refinement", "qa")),
        ):
            for role in roles:
                with self.subTest(section=section, role=role):
                    self.assertIn((scope.resolve(), section),
                                  self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        self.assertIn((scope.resolve(), "recheck-a-repair"), self.local_routes(repair))

    def test_visual_variants_reach_both_sides_of_handoff(self) -> None:
        source = SKILLS / "gamedev-pipeline/references/visual-sources.md"
        for role in ("refinement", "engineer", "qa-lead", "qa"):
            with self.subTest(role=role):
                self.assertIn((source.resolve(), "affected-variants"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_fresh_dispatch_arguments_at_assignment(self) -> None:
        for role in ("pipeline", "refinement", "qa-lead"):
            body = (SKILLS / f"gamedev-{role}/SKILL.md").read_text(encoding="utf-8")
            with self.subTest(role=role):
                self.assertTrue(any(all(field in line for field in
                                        ('fork_turns="none"', "model", "reasoning_effort"))
                                    for line in body.splitlines()))

    def test_session_and_delivery_rules_are_reachable(self):
        refs = SKILLS / "gamedev-pipeline/references"
        boundary = ((refs / "artifacts-and-approval.md").resolve(), "chat-boundary")
        for role in ("orchestrator", "pipeline", "refinement", "review", "dev-lead",
                     "qa-lead", "engineer", "qa"):
            with self.subTest(role=role):
                self.assertIn(boundary, self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        policy = (refs / "verification-scope.md").resolve()
        for role in ("pipeline", "refinement", "orchestrator", "dev-lead", "qa-lead"):
            with self.subTest(role=role):
                self.assertIn((policy, "close-the-assignment"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))
        for role in ("pipeline", "refinement", "qa", "qa-lead"):
            with self.subTest(role=role):
                self.assertIn((policy, "report-coverage"),
                              self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md"))

    def test_diagnostic_routes(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        for section, guide, roles in (
            ("check-the-evidence", "verification-scope", ("engineer", "qa", "review", "refinement")),
            ("use-supplied-data", "behavior-and-acceptance", ("development-plan", "engineer", "qa")),
        ):
            for role in roles:
                with self.subTest(role=role, section=section):
                    routes = self.local_routes(SKILLS / f"gamedev-{role}/SKILL.md")
                    self.assertIn(((refs / f"{guide}.md").resolve(), section), routes)

    def test_visual_comparison_helper_is_reachable(self) -> None:
        owner = SKILLS / "gamedev-pipeline"
        guide = owner / "references/visual-sources.md"
        compare = guide.read_text(encoding="utf-8").split("## Compare the candidate", 1)[1]
        helper = owner / "scripts/compare_visual.py"
        self.assertIn("../scripts/compare_visual.py", MARKDOWN_LINK.findall(compare))
        self.assertTrue(helper.is_file())

    def test_note_window_is_reachable_from_pipeline(self) -> None:
        owner = SKILLS / "gamedev-pipeline"
        helper = owner / "scripts/note_window.py"
        self.assertTrue(helper.is_file())
        self.assertIn((helper.resolve(), ""), self.local_routes(owner / "SKILL.md"))

    def test_spatial_and_ui_routing(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        policy = refs / "agent-model-policy.md"
        layout = refs / "spatial-layout.md"
        routes = {
            "requirements": (layout, "identify-the-affected-rule"),
            "specification": (layout, "design-and-test-the-mapping"),
            "development-plan": (layout, "build-a-representative-path-first"),
            "engineer": (layout, "build-ui-from-shared-rules"),
            "qa": (layout, "verify-the-integrated-result"),
            "pipeline": (layout, "build-a-representative-path-first"),
        }
        for name, (destination, anchor) in routes.items():
            src = SKILLS / f"gamedev-{name}/SKILL.md"
            with self.subTest(stage=name):
                self.assertIn((destination.resolve(), anchor), self.local_routes(src))
        for name in ("pipeline", "orchestrator", "refinement"):
            src = SKILLS / f"gamedev-{name}/SKILL.md"
            with self.subTest(coordinator=name):
                self.assertIn(
                    (policy.resolve(), "spatial-and-interface-assignments"), self.local_routes(src)
                )
        self.assertIn(
            ((refs.parent / "SKILL.md").resolve(), "persist-through-recoverable-failures"),
            self.local_routes(layout),
        )

    @staticmethod
    def local_routes(source: Path) -> set[tuple[Path, str]]:
        return {
            ((source.parent / unquote(url.path) if url.path else source).resolve(), unquote(url.fragment))
            for link in MARKDOWN_LINK.findall(source.read_text(encoding="utf-8"))
            if not (url := urlsplit(link)).scheme
        }

    def test_bundle_version_is_identified(self) -> None:
        version = (BUNDLE / "VERSION").read_text(encoding="utf-8").strip()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        for name in ("README.md", "CHANGELOG.md"):
            with self.subTest(document=name):
                content = (REPOSITORY / name).read_text(encoding="utf-8")
                if name == "CHANGELOG.md":
                    latest = re.search(r"(?m)^## \[(\d+\.\d+\.\d+)\]", content)
                    self.assertIsNotNone(latest)
                    self.assertEqual(latest.group(1), version)
                else:
                    self.assertIn(f"[{version}](agentic-gamedev-pipeline/VERSION)", content)

    def test_stage_and_implementation_role_defaults(self) -> None:
        policy = SKILLS / "gamedev-pipeline" / "references" / "agent-model-policy.md"
        role_section = policy.read_text(encoding="utf-8").split("## Role defaults\n", 1)[1]
        rows = re.findall(r"^\| ([^|]+?) \| `([^`]+)` \| `([^`]+)` \|$", role_section, re.M)
        defaults = {name: (model, effort) for name, model, effort in rows}
        self.assertEqual(len(rows), len(defaults), "Duplicate role defaults")
        expected = {
            "Full-cycle orchestrator": ("gpt-6.2-sol", "high"),
            "Requirements owner and PRD interview": ("gpt-6.3-astra", "xhigh"),
            "Independent PRD reviewer": ("gpt-6.3-astra", "xhigh"),
            "Research to locate a known fact": ("gpt-6.2-sol", "low"),
            "Research to trace behavior, feasibility or factual discrepancies between sources": ("gpt-6.2-sol", "high"),
            "Technical specification and architecture": ("gpt-6.3-astra", "xhigh"),
            "Development plan": ("gpt-6.3-astra", "xhigh"),
            "Independent development plan reviewer": ("gpt-6.3-astra", "xhigh"),
            "Implementation orchestrator": ("gpt-6.2-sol", "high"),
            "Refinement orchestrator": ("gpt-6.2-sol", "high"),
            "Refactoring owner": ("gpt-6.2-sol", "high"),
            "Implementation engineer or independent code reviewer": ("gpt-6.2-sol", "medium"),
            "Dev Lead (coordination only)": ("gpt-6.2-sol", "high"),
            "QA Lead (coordination only)": ("gpt-6.1-terra", "medium"),
            "Independent gameplay QA and final integrated acceptance": ("gpt-6.1-terra", "medium"),
            "Final architecture reviewer": ("gpt-6.3-astra", "xhigh"),
            "Documentation from verified results": ("gpt-6-luna", "medium"),
        }
        self.assertEqual(expected, defaults)

    def test_specification_assignment_entry_points(self) -> None:
        rule = "../gamedev-pipeline/references/agent-model-policy.md#specification-assignments"
        for skill in ("gamedev-orchestrator", "gamedev-specification"):
            with self.subTest(skill=skill):
                source = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(rule, MARKDOWN_LINK.findall(source))

    def test_delegated_operation_settings(self) -> None:
        policy = SKILLS / "gamedev-pipeline" / "references" / "agent-model-policy.md"
        actions = policy.read_text(encoding="utf-8").split("## Role defaults", 1)[0]
        rows = re.findall(r"^\| ([^|]+?) \| `([^`]+)` \| `([^`]+)` \|$", actions, re.M)
        for keyword, model, effort in (
            ("known CLI", "gpt-6-luna", "low"),
            ("verified example", "gpt-6-luna", "medium"),
            ("game logic", "gpt-6.2-sol", "medium"),
            ("spatial mapping", "gpt-6.2-sol", "high"),
            ("shared UI architecture", "gpt-6.3-astra", "high"),
            ("new complex design", "gpt-6.3-astra", "high"),
            ("localized spatial ambiguity", "gpt-6.3-astra", "medium"),
            ("conflicting technical measurements", "gpt-6.3-astra", "high"),
            ("agreed animation keys", "gpt-6.2-sol", "medium"),
            ("stage poses", "gpt-6.1-terra", "medium"),
            ("coupled constraints", "gpt-6.3-astra", "xhigh"),
            ("repeated repair failure", "gpt-6.3-astra", "xhigh"),
            ("regression caused by a repair", "gpt-6.3-astra", "xhigh"),
            ("UI integration", "gpt-6.2-sol", "high"),
            ("specified layout", "gpt-6.1-terra", "medium"),
            ("specified views", "gpt-6.1-terra", "low"),
            ("bounded integration", "gpt-6.2-sol", "high"),
            ("conflict across sources", "gpt-6.3-astra", "xhigh"),
            ("migration", "gpt-6.3-astra", "xhigh"),
            ("art-direction", "gpt-6.3-astra", "high"),
        ):
            with self.subTest(operation=keyword):
                assigned = [(m, e) for name, m, e in rows if keyword in name]
                self.assertEqual([(model, effort)], assigned)

    def test_implementation_roles_share_operation_rules(self) -> None:
        policy = (SKILLS / "gamedev-pipeline/references/agent-model-policy.md").resolve()
        for role in ("engineer", "qa", "refinement"):
            with self.subTest(role=role):
                owner = SKILLS / f"gamedev-{role}/SKILL.md"
                self.assertIn((policy, "action-rules"), self.local_routes(owner))

    def test_briefs_share_primary_context_and_routing(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        for name in ("orchestrator", "pipeline", "refinement"):
            with self.subTest(stage=name):
                links = self.local_routes(SKILLS / f"gamedev-{name}/SKILL.md")
                self.assertIn(
                    ((refs / "artifacts-and-approval.md").resolve(), "short-stage-handoff"), links
                )
                self.assertIn(
                    ((refs / "agent-model-policy.md").resolve(), "spatial-and-interface-assignments"),
                    links,
                )

    def test_plan_and_handoff_use_dispatch_policy(self) -> None:
        refs = SKILLS / "gamedev-pipeline/references"
        for source in (refs / "artifacts-and-approval.md", SKILLS / "gamedev-development-plan/SKILL.md"):
            with self.subTest(source=source):
                self.assertIn(
                    ((refs / "agent-model-policy.md").resolve(), "action-rules"),
                    self.local_routes(source),
                )

    def test_final_architecture_review_handoff(self) -> None:
        for owner, target in (
            ("gamedev-orchestrator", "gamedev-pipeline"),
            ("gamedev-development-plan", "gamedev-pipeline"),
            ("gamedev-refinement", "gamedev-pipeline"),
            ("gamedev-pipeline", "gamedev-review"),
        ):
            with self.subTest(owner=owner, target=target):
                source = (SKILLS / owner / "SKILL.md").read_text(encoding="utf-8")
                links = MARKDOWN_LINK.findall(source)
                self.assertIn(f"../{target}/SKILL.md#final-architecture-review", links)
                target_text = (SKILLS / target / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("## Final architecture review", target_text.splitlines())

    def test_refinement_continuation_entry_points(self) -> None:
        for owner in ("gamedev-pipeline", "gamedev-orchestrator"):
            with self.subTest(owner=owner):
                source = (SKILLS / owner / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("../gamedev-refinement/SKILL.md", MARKDOWN_LINK.findall(source))


if __name__ == "__main__":
    unittest.main(verbosity=2)
