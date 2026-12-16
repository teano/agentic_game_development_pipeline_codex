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

For visual scope [plan early and final comparisons](../gamedev-pipeline/references/visual-sources.md#prepare-and-implement) with explicit reference states, approved differences and evidence. Schedule the first before repeating a shared design. [Separate shared risks and stage a representative path](../gamedev-pipeline/references/spatial-layout.md#build-a-representative-path-first) before dependent work. Identify the owner, checks and handoff for each boundary.

For a boundary change, carry the [architecture decisions](../gamedev-pipeline/references/architecture-review.md)
into the affected units and checks. Plan the first integrated route early
enough to check its real dependency and file layout before dependent work
repeats it. Use the plan review to verify the route against the specification
and project. Include a representative next variant when extensibility is required.

Use the project's plan convention. The optional [outline](assets/development-plan.md) illustrates useful content, not a heading schema. Add detail at risky seams and dependencies; avoid a second specification, universal manifest or prescribed test implementation.

Explain the concrete approach using inspected project locations and interfaces. Name necessary integrations and important engineering choices with their basis. Respect specification responsibilities and explicit boundaries. Prefer extending established behavior over introducing architecture the feature does not need. Likely filenames are estimates unless they are actual user-imposed write limits.

For new plans, separate independently demonstrable outcomes when one could be checked and used while another is still being built. Keep tightly coupled work together. Identify [which checks can share a run](../gamedev-pipeline/references/verification-scope.md#before-a-costly-run) and which changes would reopen a completed outcome.

Arrange coherent work in dependency order. A small feature may be one unit; larger features benefit from increments with a dependable behavior/interface for the next unit. Use sequential ownership for coupled files or mutable scenes. A technical enabler is a valid increment when its immediate dependent behavior and verification are clear. Arbitrary file/layer splits are insufficient handoffs. Sequential ownership limits parallel mutation; it does not permit agent reuse across slices.

For each increment, make these facts clear:

- Concrete outcome, trigger/starting state and original requirement/specification locators.
- Project areas/resources, required integrations and actual edit/read limits, exclusions or protected responsibilities.
- Dependencies/prerequisites, interfaces/state that must change together and the result consumed by later work.
- Known check/tool or input procedure, expected outcome, needed environment and restrictions. Include failure/repeat/exit behavior when the sources or integration require it.

For an established operation, a verified example or check locator can be sufficient. At an uncertain seam, state the question the worker must resolve and the observation that distinguishes the outcomes. If an early check uses a substitute, identify where the real dependency becomes available for acceptance. The implementation owner chooses models at dispatch.

Plan a fresh Engineer and independent QA/checker for every development slice or coherent implementation unit, regardless of its name; any separate reviewer or specialist actually needed is also new to that unit. Preserve the approved plan's unit boundaries, including unstarted units; do not merge or rename units to bypass fresh teams because files are coupled, scope is small or reuse is convenient. Explicitly user-authorized plan changes remain valid. Make compact factual handoffs and relevant primary sources sufficient for workers without inherited root/prior-slice transcripts. Transfer ownership only after previous writes/jobs and runtime operations are quiescent, preserving the runtime instance and code/WIP. Same-slice debugging and repair stay with that team. A changed operation may require a qualified specialist within the same unit.

Map all original requirements, acceptance criteria, constraints and specification or documentation obligations to work and checks by stable ID or locator. Retain obligations outside authorized execution with the missing action and owner when known. Cross-increment criteria need an integrated result.

[Make each consequential check decisive](../gamedev-pipeline/references/behavior-and-acceptance.md#make-the-check-decisive). Establish the actual prior state, actions, expected outcome and where to observe it. Include a relevant negative case and any old effect that must no longer occur. For delayed or shared actions, observe the interval before delivery as well as the final result. If a guarantee holds throughout, plan evidence capable of detecting even a brief violation. Check that a fallback did not mask failure of the normal path. Carry each material distinction from Requirements and Specification into an observable check. If replacing a prior example, ensure the new check would still expose the same failure and identify the responsible step.

For required comparisons, plan reproducible inputs, relevant versions and matching conditions, including changes to timing or data. Specify how to apply the agreed acceptance rule to each required target. Cover the promised set, separating complete checks from samples and naming limitations. Do not change the required scope or define missing product thresholds in the plan.

Plan final acceptance on the whole integrated feature, including the actual user flow and seams; slice PASS results do not replace it. Each acceptance-only unit, including final acceptance, gets a new independent checker uninvolved in earlier slices. An Engineer is needed only for repair, with a new author for that acceptance/repair unit and rechecking by its checker. A last planned unit that performs final integrated acceptance supplies this check once; do not add duplicate final QA or repeat unchanged observations. Compilation, static review, mocks and unit tests support evidence but cannot replace required interaction with the real product. Preserve prescribed verification and actually approved alternatives. Describe external prerequisites and whether they block an increment or final acceptance, without assuming credentials, devices or publication permission. Missing local tools call for diagnosis/setup. Mark future checks as planned and unavailable observations as outstanding.

## Check, approve and hand off

At final handoff account for both [integrated acceptance](../gamedev-pipeline/SKILL.md#final-integrated-acceptance) of the required user flow and the [final architecture review](../gamedev-pipeline/SKILL.md#final-architecture-review). Implementation assigns one dedicated reviewer for the complete feature and retains it through repairs. This check applies within the final handoff of existing plans as well.

Read the complete draft against its sources: an implementer can start, dependencies are feasible, every original obligation survives, exclusions remain and final checks observe the requested behavior. Use the independent development plan reviewer in a fresh context for complex or consequential plans when a separate reading can expose a real coverage or integration defect. Always perform a review explicitly required by the task. Give the reader the actual PRD, specification, applicable project evidence and current plan. Have the reader walk each high-risk scenario in its written order. Confirm that the setup can produce the expected result and the actual observation falls inside the relevant interval. One defect can hide another in a neighboring case. After corrections, verify the changed scenarios and dependent checks against the previous version and the approved inputs. Correct valid findings without accepting optional scope expansion.

Freeze the checked plan, compute its SHA-256 and obtain actual approval using the shared authority procedure. Exercise already delegated approval when it covers this artifact. Without applicable approval, deliver the concrete complete plan and exact SHA for the responsible decision. Preserve its PRD/SPEC bindings and name the durable approval record. Do not infer approval from worker success or upstream readiness.

Before reusing an unchanged approved plan, verify current inputs, approval and evidence for any required review. A new review request still applies. Perform any missing review on the current text. If it passes without changes, preserve valid approval. On correction, preserve prior approval/history and bind the resulting bytes. Routine implementation refinement within approved obligations can proceed without rewriting the plan. Source drift requires the concrete owning-stage correction and affected plan assessment.

Use the shared handoff format. Return `PLAN_READY: yes|no` with the canonical plan, PRD and specification paths/versions/hashes, work order, the status of any required review and any precise outstanding defect or decision. `yes` means current approved sources, a complete usable plan, all required reviews passed and actual approval of these plan bytes. Future product checks remain planned; readiness does not claim that they ran. Give `NEXT_ACTION: $gamedev-pipeline` when ready, otherwise the specific missing decision or responsible stage correction.

Stop at this handoff. An explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue Implementation after verifying this actual approval. Its human-approved PRD checkpoint supplies bounded technical delegation, so exercise applicable approval without another routine user checkpoint; honor any additional checkpoint the user reserved. A standalone stage keeps the ordinary approval procedure and stops. This stage itself starts no writer or product runtime and grants no publication permission.
