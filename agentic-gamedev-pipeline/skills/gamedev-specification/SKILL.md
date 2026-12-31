---
name: gamedev-specification
description: Explicit-invocation only. Use for `$gamedev-specification` or an explicitly authorized Specification stage. Design a project-grounded, sufficient technical specification from approved requirements, check its coverage and bind its actual approval; do not activate for ordinary design.
---

# GameDev Specification

Prefer the [configured GameDev MCP](../gamedev-pipeline/references/project-mcp.md#find-relevant-work) for existing ownership, dependencies and integration points. Check storage permission, checkout and scope first. Otherwise use direct sources.

Describe how the confirmed feature can be implemented in the actual project. Preserve every original obligation and explicit constraint while choosing the smallest sufficient technical design. Specification does not create new product requirements or implement the feature.

## Read authority and project evidence

At entry, use the shared [project, artifact and approval procedure](../gamedev-pipeline/references/artifacts-and-approval.md) to resolve the checkout and feature, find the canonical PRD and verify its current approval. Locate any existing specification or draft before writing. For a new specification, use the resolved feature directory and project convention. An incomplete or stale PRD needs its specific Requirements correction. Use current technical evidence to inform the design within the approved requirements.

Read the complete requirements, acceptance criteria, constraints and exclusions. Preserve existing IDs/anchors or stable file/heading locators. Inspect the actual code/assets/data, extension points, conventions and available verification methods needed to design this feature. Check relevant engine and package versions, enabled integrations, supported targets and feasibility findings from Requirements against the current project. Use bounded repository research or current authoritative API documentation where a concrete uncertainty changes the design. Record observed facts separately from selected engineering details and unresolved questions. Do not invent existing APIs, commands, ownership or capability.

Choose routine technical details within scope. Distinguish settled decisions and their limits from implementation choices. Preserve the owner, behavior and critical boundaries needed to implement and verify. Return product gaps to Requirements and the responsible decision maker. Resolve permission changes with their owner. Continue independent design. Leave recoverable setup questions to implementation with their dependencies and expected result. Product execution or edits require separate authority.

## Author the sufficient design

Apply the [project fit check](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) to local changes as well. Verify the proposed integration against the actual contract and existing consumers. Where no consumer exists yet, identify the intended caller and the check at first integration. Preserve project style and the behavior already supplied. If the design specifies types or file placement, check [code organization](../gamedev-pipeline/references/architecture-review.md#organize-changed-code). Explain any concrete limitation that requires another mechanism. Trace each new user-visible effect to an approved decision. If the design quietly removes a supported path or changes the meaning of an accepted rule, resolve that difference before proceeding.

Define observable [motion and sound](../gamedev-pipeline/references/motion-and-sound.md) where required. For visual obligations [map targets to actual resources and integration](../gamedev-pipeline/references/visual-sources.md#prepare-and-implement). Trace one real state change through its owner, rendered result and input or return. Identify shared consumers, adaptation rules and observable failure. Preserve approved differences. For spatial changes [derive and test the mapping](../gamedev-pipeline/references/spatial-layout.md#design-and-test-the-mapping) with limiting inputs. Carry runtime-only questions forward.

For new modules, state ownership changes, cross-module links or public boundaries, apply the [architecture baseline](../gamedev-pipeline/references/architecture-review.md). Record ownership, direction, composition and placement. Require an independent reader to challenge those decisions before approval.

Use the project's specification format and one author for the canonical file. The stage owner may author directly or delegate bounded authoring; another writer starts only after ownership is safely transferred. Give delegated work the actual criterion text, relevant project evidence, existing design state and concrete write boundaries. Apply the [specification assignment rule](../gamedev-pipeline/references/agent-model-policy.md#specification-assignments) to the owner, delegated authors and independent readers.

Make the following clear where they matter to this feature:

- Observable behavior, its original requirement/criterion sources and the production path that supplies it.
- Responsibilities and extension points, data/state changes, interfaces and integration seams that must agree.
- Important invariants, lifecycle/failure/repeat behavior actually required by sources or necessary for those integrations.
- When a preview, forecast or displayed value represents an operation, specify what must match the actual result from the same state and inputs. Identify intended differences and affected consumers.
- For a consequential boundary, [walk a concrete case](../gamedev-pipeline/references/behavior-and-acceptance.md#walk-the-actual-path) from a reachable starting state through its real consumer. Show how the design preserves prior records, handles changed meanings and prevents superseded effects where relevant. Include failures, interruptions and recovery that affect the outcome. Preserve the case that exposed a risk during Requirements. Show where the design enforces the approved distinction, including any inherited route that could bypass it. If two product outcomes remain possible and the difference matters, return the choice to Requirements.
- Show how to fulfill and verify each obligation, including documentation and cross-cutting constraints. Preserve the approved comparison basis and coverage. State how to observe the decisive result. Do not turn an example into a tolerance or a technical workaround into a new product rule. Route a missing product decision back to Requirements.
- Genuine prerequisites, technical uncertainty and explicit exclusions; separate selected technical choices from product decisions still needed.

Scale detail to risk. Preserve mandated methods and interfaces. Avoid inventories, empty sections, duplicated requirements and invented product rules. If an assumption could force rework, consider a simpler extension and its downstream cost. Identify the earliest observation that could disprove the assumption even when a typical case passes, and which decision would change. Leave runtime proof to implementation. Use exact contracts or examples where needed.

## Check and correct the current artifact

Compare the complete draft with the actual PRD and project: every obligation is covered, exclusions survive, interfaces are plausible, responsibilities fit and an implementer can understand the approach. For a substantial or consequential design, obtain an independent read by someone who did not author it; also perform any independent review explicitly required by the task. Give the reader raw criteria, relevant project facts and current specification, without an intended verdict. Verify that each proposed result has a basis and each required action still appears. Meeting the same end state by a different path may violate a required creation, integration or preservation constraint.

Return concrete defects to the author with source locator, affected passage and expected correction. Resolve missing coverage, contradictions and unsupported complexity; optional preferences are not blockers without a requirement, convention or demonstrated defect. Reuse the author for related corrections. The independent reader rechecks affected content on the changed draft, preserving unaffected valid observations. Do not silently omit a finding, fabricate review credit or accept a different document than the one inspected.

Ordinary technical recovery, research and correction stay within this stage's authorization. Change the hypothesis or method when an attempt fails repeatedly. Ask only for a real unresolved product/permission decision or an unavailable external prerequisite after feasible recovery, keeping the precise outstanding item visible.

## Finish this stage

Freeze the checked specification, compute its SHA-256 and obtain actual approval within the shared authority procedure. Preserve current PRD bindings and useful independent findings/evidence. If approval is not delegated, present the complete concrete document and exact SHA for the responsible user's decision. Favorable author/reviewer reports alone do not provide that approval.

Use the shared handoff format. Return `SPEC_READY: yes|no` with the canonical specification and PRD paths/versions/hashes, actual check locators and remaining defects or decisions. `yes` requires current approved inputs, sufficient complete design, required independent checking and actual approval of these bytes. Give `NEXT_ACTION: $gamedev-development-plan` when ready, otherwise the specific owning-stage correction or missing decision.

Stop at the handoff. An explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue Planning after verifying this actual approval. Its human-approved PRD checkpoint supplies bounded technical delegation, so exercise applicable approval without another routine user checkpoint; honor any additional checkpoint the user reserved. A standalone stage keeps the ordinary approval procedure and stops. This stage itself grants no implementation, publication or additional permissions.
