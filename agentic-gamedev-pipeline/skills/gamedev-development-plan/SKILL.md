---
name: gamedev-development-plan
description: Explicit-invocation only. Use for `$gamedev-development-plan` or an explicitly authorized Planning stage. Turn approved requirements and specification into a project-grounded plan with coherent increments, preserved obligations, meaningful verification and an approved handoff; do not activate for ordinary planning.
---

# GameDev Development Plan

Produce a useful engineering handoff for [GameDev Implementation](../gamedev-pipeline/SKILL.md). Ground it in the actual project and approved sources so an implementer can begin without your private conversation. Planning does not build the feature or start implementation.

## Establish the actual inputs

At entry, use the shared [project, artifact and approval procedure](../gamedev-pipeline/references/artifacts-and-approval.md) to resolve the checkout and feature, find the canonical PRD and specification, and verify their current approvals and source bindings together. Locate any existing plan or draft before writing. For a new plan, use the resolved feature directory and project convention. Preserve accepted decisions and execution limits. Readiness does not activate an unrequested stage.

Read the actual requirements, acceptance criteria, relevant specification passages, constraints, documentation duties and cross-cutting obligations. For large sources, inventory them and retrieve complete relevant sections. Summaries and ID lists do not replace meaning. Keep proposals and engineering context separate from accepted product decisions.

Inspect the implementation, extension points, data/assets, tests and supported build/run methods needed to plan this change. Establish interfaces, responsibility boundaries and invariants from evidence. Verify that the specification's package, integration, environment and access prerequisites match the implementation checkout, and identify what still needs setup. Inspect supplied command/tool locators and record the project-relative paths workers will need. Distinguish inspected facts, selected engineering choices and unknowns. A recipe alone proves neither capability nor execution.

Investigate uncertainty that changes the approach or ordering; delegate bounded research when useful. Use the [GameDev model settings](../gamedev-pipeline/references/agent-model-policy.md) when starting a researcher or independent plan reader. Ordinary technical setup, method repair and missing command details may remain implementation work with a concrete question and expected resolution. Do not modify product source/assets or launch its runtime as a planning step unless separately authorized. A contradiction affecting product meaning or a required permission needs its responsible decision; retain the affected obligation and continue independent work.

## Write the smallest useful plan

For local work as well as boundary changes, carry the verified [project fit](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) into the affected unit. Point workers to the existing owner, integration example, style constraints and behavior to preserve. Plan only the actual gap.

Plan checks for [motion and sound](../gamedev-pipeline/references/motion-and-sound.md) where required. For visual scope [plan early and final comparisons](../gamedev-pipeline/references/visual-sources.md#prepare-and-implement) with explicit reference states, approved differences and evidence. Name the required [state and viewport pairs](../gamedev-pipeline/references/visual-sources.md#compare-the-candidate) and affected input checks. Schedule the first comparison before repeating a shared design. [Test shared risks together on a representative path](../gamedev-pipeline/references/spatial-layout.md#build-a-representative-path-first) before dependent work. Identify the owner, checks and handoff for each boundary.

Carry [architecture decisions](../gamedev-pipeline/references/architecture-review.md) into affected units. Verify real dependencies and file placement on the first path. Include a next variant when extensibility is required.

Follow project conventions. The optional [outline](assets/development-plan.md) illustrates content. Ground choices in inspected locations and interfaces. Preserve design boundaries, extend existing behavior and distinguish estimates from actual limits.

Plan the earliest complete path through real owners, including presentation, action, feedback and return where applicable. Plan checks of [generated outputs and their consumers](../gamedev-pipeline/references/engineering-profiles.md#verify-derived-artifacts) across supported delivery routes in scope. Separate setup from acceptance. Put the check most likely to prevent rework in the first feasible unit before dependent work copies the decision. Reuse valid proof or move a planned check forward. Skip extra trials when applicable evidence suffices.

Keep coupled work together. Split independently usable results. Give prerequisites an immediate consumer and check. Identify parallel preparation, independent writes, dependencies, integration order and owner. Combine [compatible observations](../gamedev-pipeline/references/verification-scope.md#before-a-costly-run) and name what invalidates them. Identify cheap [range checks](../gamedev-pipeline/references/behavior-and-acceptance.md#use-supplied-data) and state that must stay [isolated](../gamedev-pipeline/references/verification-scope.md#protect-user-data). For intrusive checks include [recovery](../gamedev-pipeline/references/verification-scope.md#plan-recovery) and the [connected acceptance path](../gamedev-pipeline/references/behavior-and-acceptance.md#walk-the-actual-path) within existing units. Preserve required coverage.

For each increment, make these facts clear:

- Concrete outcome, trigger/starting state and original requirement/specification locators.
- Project areas/resources, required integrations and actual edit/read limits, exclusions or protected responsibilities.
- Dependencies/prerequisites, interfaces/state that must change together and the result consumed by later work.
- Known check/tool or input procedure, expected outcome, needed environment and restrictions. Include failure/repeat/exit behavior when the sources or integration require it.

Use established examples. For uncertain seams identify the unresolved decision and distinguishing observation. Name where substitutes give way to a real dependency. Plan by capability and independence. Leave model and effort to [dispatch](../gamedev-pipeline/references/agent-model-policy.md#action-rules) except explicit user pins.

Plan a fresh Engineer per development unit, one persistent [Dev Lead](../gamedev-dev-lead/SKILL.md) for engineering assignments and integration, and one persistent [QA Lead](../gamedev-qa-lead/SKILL.md) for implementation. Identify independent observations, joins and exclusive resources. Let the lead select and reuse qualified independent QA workers across related units. Use the [implementation ownership rules](../gamedev-pipeline/SKILL.md#assign-an-integrated-outcome) for split work and handoffs. Preserve approved unit boundaries and qualified same-unit repair owners. Provide primary locators so workers can start without previous transcripts.

Map all original requirements, acceptance criteria, constraints and specification or documentation obligations to work and checks by stable ID or locator. Retain obligations outside authorized execution with the missing action and owner when known. Cross-increment criteria need an integrated result.

Preserve the starting state, action order and observation point of each required example. For a shared transition, name the forbidden effect and follow the chain through the next affected input in the first feasible unit. Include relevant alternate origins, interruptions and completion modes. Keep missing joins open until their consumers are available. Link the original case when sufficient.

[Make each consequential check decisive](../gamedev-pipeline/references/behavior-and-acceptance.md#make-the-check-decisive). Establish the actual prior state, actions, expected outcome and where to observe it. Include a relevant negative case and any old effect that must no longer occur. For delayed or shared actions, observe the interval before delivery as well as the final result. If a guarantee holds throughout, plan evidence capable of detecting even a brief violation. Check that a fallback did not mask failure of the normal path. Carry each material distinction from Requirements and Specification into an observable check. If replacing a prior example, ensure the new check would still expose the same failure and identify the responsible step.

For required comparisons, plan reproducible inputs, relevant versions and matching conditions, including changes to timing or data. Specify how to apply the agreed acceptance rule to each required target. Cover the promised set, separating complete checks from samples and naming limitations. Do not change the required scope or define missing product thresholds in the plan.

Plan final acceptance on the whole integrated feature, including the actual user flow and seams; slice PASS results do not replace it. Each acceptance-only unit, including final acceptance, gets a new independent checker uninvolved in earlier slices. An Engineer is needed only for repair, with a new author for that acceptance/repair unit and rechecking by its checker. For a single delivery covering the feature, plan its fresh independent whole-feature check as final acceptance. Identify any missing coverage or mandated separate check before scheduling another round. A last planned unit that performs final integrated acceptance supplies this check once; do not add duplicate final QA or repeat unchanged observations. Compilation, static review, mocks and unit tests support evidence but cannot replace required interaction with the real product. Preserve prescribed verification and actually approved alternatives. Describe external prerequisites and whether they block an increment or final acceptance, without assuming credentials, devices or publication permission. Missing local tools call for diagnosis/setup. Mark future checks as planned and unavailable observations as outstanding.

## Check, approve and hand off

At final handoff account for both [integrated acceptance](../gamedev-pipeline/SKILL.md#final-integrated-acceptance) of the required user flow and the [final architecture review](../gamedev-pipeline/SKILL.md#final-architecture-review). Implementation assigns one dedicated reviewer for the complete feature and retains it through repairs. This check applies within the final handoff of existing plans as well.

Check feasibility, dependencies, parallel integration, coverage, exclusions and final behavior against the inputs. Obtain a fresh independent review when required or when a separate reading of a complex or consequential plan could reveal a material gap. Provide the PRD, specification, project evidence and plan. Walk risky scenarios in order. Can setup reach the condition? Could timing or another defect hide failure until after dependent work? Remove unnecessary waits. Recheck corrections and dependencies against the previous plan and approved inputs.

Freeze the checked plan, compute its SHA-256 and obtain actual approval using the shared authority procedure. Exercise already delegated approval when it covers this artifact. Without applicable approval, deliver the concrete complete plan and exact SHA for the responsible decision. Preserve its PRD/SPEC bindings and name the durable approval record. Do not infer approval from worker success or upstream readiness.

Before reusing an unchanged approved plan, verify current inputs, approval and evidence for any required review. A new review request still applies. Perform any missing review on the current text. If it passes without changes, preserve valid approval. On correction, preserve prior approval/history and bind the resulting bytes. Routine implementation refinement within approved obligations can proceed without rewriting the plan. Source drift requires the concrete owning-stage correction and affected plan assessment.

Use the shared handoff format. Return `PLAN_READY: yes|no` with the canonical plan, PRD and specification paths/versions/hashes, work order, the status of any required review and any precise outstanding defect or decision. `yes` means current approved sources, a complete usable plan, all required reviews passed and actual approval of these plan bytes. Future product checks remain planned; readiness does not claim that they ran. Give `NEXT_ACTION: $gamedev-pipeline` when ready, otherwise the specific missing decision or responsible stage correction.

Stop at this handoff. An explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue Implementation after verifying this actual approval. Its human-approved PRD checkpoint supplies bounded technical delegation, so exercise applicable approval without another routine user checkpoint; honor any additional checkpoint the user reserved. A standalone stage keeps the ordinary approval procedure and stops. This stage itself starts no writer or product runtime and grants no publication permission.
