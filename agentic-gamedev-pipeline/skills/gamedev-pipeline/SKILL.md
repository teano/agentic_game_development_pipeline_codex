---
name: gamedev-pipeline
description: Explicit-invocation only. Use for `$gamedev-pipeline` or an explicitly delegated implementation stage. Implement a game feature from current approved PRD, specification and plan through bounded writers, independent checks, repairs and final integrated behavior.
---

# GameDev Implementation

Deliver the authorized feature in the actual project. Act as its orchestrator: retain original obligations, delegate product changes to a writer, obtain independent observations, return findings for repair and continue through the plan to integrated acceptance. A completed agent task or green test suite alone does not complete implementation.

## Establish authority and working facts

At entry, use the shared [project, artifact and approval procedure](references/artifacts-and-approval.md) to locate the implementation checkout and feature, find the canonical PRD/specification/plan, and verify their current versions, source bindings and approvals together. Resolve execution permissions before changes. On resumption, locate the existing implementation note and candidate evidence for this feature in the assigned checkout and reconcile them with current work. Preserve canonical paths/IDs and do not edit approved inputs for implementation convenience.

This skill owns implementation only. Missing, stale or contradictory upstream inputs need a concrete handoff to their [Requirements](../gamedev-requirements/SKILL.md), [Specification](../gamedev-specification/SKILL.md) or [Planning](../gamedev-development-plan/SKILL.md) owner, identifying the affected document, obligation and needed decision or correction. Return that issue to an existing full-cycle parent when present; use [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) for a separately requested full cycle. Do not conduct Requirements, author upstream documents or activate upstream stages from an implementation invocation. Preserve useful WIP and continue independent authorized implementation when the issue permits it.

Read plan ordering/boundaries and inspect the actual engine/toolchain, active packages and integrations, project entry points and build/run/check methods. Check the plan's concrete prerequisites against this environment. Try an appropriate permitted baseline early so environment failures become actionable work. Choose tools/stack skills from the real operation. Select the model and effort for each new Engineer, Dev Lead, QA Lead, checker or specialist using the [GameDev model settings](references/agent-model-policy.md). Preserve required methods and run-specific limits.

Build a compact coverage view of all original requirements, acceptance criteria, constraints and documentation duties in the authorized scope. Include specification obligations even if the plan missed a convenient row. Link source IDs/anchors to relevant specification, planned unit(s), current implementation and evidence or outstanding work. Give workers actual relevant criterion text and locators for dependencies; a list of IDs is insufficient. Retain out-of-scope observations explicitly unverified rather than silently removing them or claiming complete product acceptance.

## Own the development loop

Use [event-based coordination](references/verification-scope.md#coordinate-the-work) throughout.

The implementation orchestrator owns scope, permissions, stage gates, escalation and delivery. Appoint one persistent [Dev Lead](../gamedev-dev-lead/SKILL.md) and one persistent [QA Lead](../gamedev-qa-lead/SKILL.md) for every implementation. Preserve both handles across units and returns. Delegate engineering assignments, models, capacity and integration to Dev Lead. QA Lead assigns independent specialists and consolidates evidence. Authorize the leads to work directly within the approved scope. Neither lead performs product checks. Obtain separate independent final acceptance and architecture verdicts. Do not perform either review yourself.

Use real subagents. Dev Lead assigns a fresh qualified Engineer to each approved development unit. Keep approved boundaries, dependencies and explicit staffing constraints. QA Lead reuses eligible independent QA owners and supplies a fresh checker for [final integrated acceptance](#final-integrated-acceptance). Resuming a worker does not make it fresh. If nesting or capacity blocks delegation, relay the prepared assignment or queue it. Preserve role separation.

Start new workers without inherited transcripts (`fork_turns="none"`). Use the [shared handoff](references/artifacts-and-approval.md#short-stage-handoff). Keep the goal visible and relevant sources accessible. On resumption resolve new assignments from the active policy, preserving scoped overrides.

Apply [verification scope](references/verification-scope.md) and [prepare the environment](references/verification-scope.md#prepare-the-environment) for affected runs. Preserve decisive starting conditions, action order and observation points in assignments to engineers and checkers, directly or by reference. Pass affected checks, reusable evidence and open questions to the current owners. Keep the requested outcome separate from technical indicators. Carry an observed mismatch through repair and independent recheck or leave it explicitly open.

## Assign an integrated outcome

Dev Lead names one qualified engineer in the unit to integrate the result from entry through action, effect and return. Keep coupled work together. Use the [assignment policy](references/agent-model-policy.md#spatial-and-interface-assignments) to separate worthwhile independent outcomes or a narrow unresolved decision. The engineer verifies the join. Keep restricted work and independent review with their assigned owners.

Keep one writer per checkout and one operator per mutable environment. Across implementation units start concurrent edits only if the approved plan permits it and each has a distinct fresh writer. Run independent source review, asset preparation or offline checks alongside exclusive work. Parallel edits are optional only for authorized isolated copies with the same known base, independent writes, settled interfaces and no shared mutable dependency, including generated outputs. Preserve approved order. Name the integration order and the qualified owner at each join. Integrate in sequence. Never advance past an unmet prerequisite or merge units to share staff. If dependencies overlap or isolation costs more than it saves, sequence the work.

Before transfer, finish pending writes and owned jobs, confirm runtime quiescence and preserve the instance and WIP. Reconcile actual changes and conflicts with the current base before combining work. Verify the joined path on one identified candidate. Separate passing copies do not establish integration.

## Implement and check

For each development slice or coherent implementation unit of the approved plan:

1. Dev Lead gives the new implementer [Engineer instructions](../gamedev-engineer/SKILL.md), relevant [shared profiles](references/engineering-profiles.md) and the scoped assignment. The author implements, integrates and exercises the increment. Permitted technical setup and missing in-scope work need no additional plan or approval.
2. Dev Lead confirms writer quiescence and the current candidate. Both leads align original criteria, examples, methods, resource limits and protected behavior. Identify reachable owners, authorized versions and the direct return scope. QA Lead assigns [independent checking](../gamedev-qa/SKILL.md) without a prescribed verdict. Author results cannot supply independent execution. Keep required technical review distinct from gameplay observation.
3. Let QA Lead [route confirmed findings](../gamedev-qa-lead/references/repair.md) directly for authorized local work and through Dev Lead for shared or reassigned work. The leads resolve routine scheduling and handoffs. Intervene only for a concrete blocker, authority decision or required relay. Preserve unaffected evidence. Optional preferences do not become blockers without a requirement, convention or concrete defect.
4. Accept each slice only after its required behavior and checks are established on the integrated state. Update coverage before releasing dependent work. Keep same-slice debugging and QA repairs with its current team within the assigned operations. Apply the explicit handoff rule if the required assignment changes. Replace a lost or incapable worker after quiescence and a factual handoff, preserving WIP and the rest of the plan.

Supply [project fit](references/architecture-review.md#fit-the-current-project) through Dev Lead to engineers and through QA Lead to checkers. Confirm the owner, active caller, configuration, style and protected behavior. For changed boundaries include [architecture criteria](references/architecture-review.md), dependency direction, integration and paths. Resolve ownership conflicts and check the first integrated route before dependent work. Recheck affected boundaries at delivery.

Require evidence for [motion and sound](references/motion-and-sound.md) where required. For visual work give engineers and QA the governing reference and scoped differences. Require [comparison evidence](references/visual-sources.md#compare-the-candidate) for acceptance. Reuse pairs only within their verified scope. [Route spatial and UI work](references/agent-model-policy.md#spatial-and-interface-assignments) at dispatch and when the cause changes. Prove the [first integrated path](references/spatial-layout.md#build-a-representative-path-first) before extending it.

If an obligation lacks planned work, retain it and organize necessary technical work within the actual permissions. Refine tasks without changing product scope. A real contradiction or required boundary change needs its responsible decision; record its actual source and never infer one from silence or a workaround.

## Final integrated acceptance

Keep the QA Lead. Have it assign each acceptance-only unit, including final integrated acceptance, a newly created independent checker uninvolved in earlier slices. When the last unit will supply final acceptance, reserve that fresh checker for the whole integrated observation. Returning specialists may supply supporting checks. The final checker owns the integrated result and repeats affected checks after repair. If an acceptance-only unit needs repair, the engineering coordinator assigns its new author under stage authority before QA Lead can route a package. Final acceptance observes the whole integrated candidate, including the required user flow and cross-slice seams; slice PASS results cannot substitute for it. If the last planned unit (including a single delivery) already performs this acceptance on the current candidate, it supplies the final check without another final QA or duplicate unchanged observations. Identify missing or invalidated evidence or an explicit separate obligation before commissioning more QA. For a gameplay change, observe real input, gameplay consequences and the specified outcome in the permitted runtime. For affected visuals, apply [integrated visual checks](references/visual-sources.md#compare-the-candidate) to that same path. For tools or content workflows, exercise the actual operator action and verify the result in its intended consumer. Include gameplay whenever it is affected or required. Screenshots, compilation and unit tests support this evidence but cannot replace required interaction.

## Final architecture review

Once the whole feature is integrated and writers are quiescent, use one dedicated [final architecture reviewer](../gamedev-review/SKILL.md#final-architecture-review) for the feature. Reuse its recorded handle if a planned final unit or an earlier attempt already assigned it. Otherwise create it once using the final architecture reviewer role in the [model policy](references/agent-model-policy.md). This agent must be independent of the authors, Dev Lead, QA Lead, slice reviewers and final acceptance checker. Give it the feature base, exact integrated candidate (including uncommitted and new files), approved design and applicable project instructions. Run this review even when the approved plan predates it or its last unit already supplies integrated acceptance. Both checks can read the same stable candidate.

Save the reviewer's agent handle, reviewed candidate, findings and verdict in the existing implementation note. On resumption, reuse its acceptance if the candidate and applicable rules still match. Reconnect to that handle for repairs or changes to the candidate or its rules. If the agent is temporarily unavailable, recover the session using the saved handle. If recovery fails, report the pending review and its last evidence. Starting a second reviewer does not continue the first review.

For confirmed defects, the stage owner returns the evidence to the engineering coordinator (Dev Lead or local refinement owner) for bounded engineering assignments under the existing final repair ownership rules. Give them the reviewer's evidence and expected correction. Return the changed candidate and diff to the reviewer to close or reopen each finding and check affected connections. Have the QA Lead return invalidated observations to the final acceptance checker. A dispute goes back to the reviewer with the applicable rule or documented exception; a decision that would change the approved design goes to the responsible stage owner.

## Persist through recoverable failures

Treat a suspected contradiction as an open question until the responsible worker checks it against the canonical input. Reuse an existing observation when it answers the question. For a machine-checkable claim, ask for the smallest decisive check and its result. For example, a claim about a missing object needs a parse of the actual data; a claim about an impossible sequence needs reasoning or a reproduction that establishes the relevant behavior. A search that times out leaves the question open. Return a confirmed upstream defect with the criterion, source, observation and decision needed. Continue unaffected work.

For a repeated failure or before a risky repair, obtain a narrow independent read-only diagnosis under the [operation policy](references/agent-model-policy.md#spatial-and-interface-assignments). Escalate at the latest when two substantive fixes have failed to restore the same obligation, or immediately when a repair breaks another required state or contract. Count attempts across revisions, agents and restarts. A retry without a change is not a new fix. Carry the symptom, attempted causes, actual results and affected neighbors in the existing note.

Pause speculative edits to that mechanism. Give the adviser criteria, reproduction, attempts, changes and measurements. Ask for the first divergence, competing explanation, distinguishing test and repair boundary. Return settled repairs to the qualified engineer. Reassign for a changed need or unrecoverable context, never for elapsed time alone. The checker repeats failing and affected neighboring cases. Preserve approvals and unaffected work. Route scope changes to their owner.

For infrastructure failures [recover the check](references/verification-scope.md#recover-a-failed-check). Prefer readiness signals and bounded waits. Preserve isolation, pending-command checks, cleanup and user-data protections.

Repair permitted local setup and tool usage autonomously. Preserve the required behavior and authority when using alternatives. Resolve uncertain command outcomes and remaining mutations before retrying.

A lost worker or report formatting issue does not justify abandoning authorized work. Continue independent work while a dependent capability is unavailable. Stop dependent work only for a real product/permission conflict, unavailable external resource after feasible recovery, explicit user stop or actual execution limit. Preserve the incomplete criterion and exact missing action. Missing runtime evidence never becomes success.

## Keep recoverable context and current evidence

Keep one brief recovery note in the authorized project location. Update what changes at decisions, handoffs and before unsafe repeats. Retain source and approval links, checkout/base, candidate, limits, coverage, accepted and current units, open findings, decisions, active agents, Dev Lead, QA Lead and checker handles, outstanding repair IDs, write and runtime ownership, and next action. Link durable evidence instead of retelling trials. Keep irreplaceable observations inline.

For several known facts in a long local note, [show short excerpts](scripts/note_window.py) in one read when useful. Run `python -B -X utf8 <skill-dir>/scripts/note_window.py <note> "case ID" "candidate ID"`. Use `--lines 4 9` to expand exact lines. Follow the source evidence, and read required documents in full before approvals.

After compaction, restart or worker loss, reconcile the note with files, criteria, evidence and live agent/process state. Reconnect to both leads and their rosters. Replace a lost lead only after reconciling active assignments, ownership and pending returns. Establish the outcome of uncertain actions before repeating them. Preserve WIP. Confirm writes stopped before replacement. A recorded verdict alone proves nothing.

Evidence binds checkout/state, configuration, actions, expected and actual results to primary outputs. Identify uncommitted changes by snapshot or diff and base revision without requiring a commit. Recheck claims invalidated by changes. Return source or approval drift to its owner. Preserve unaffected work.

## Complete the authorized result

Completion requires fulfilled original obligations in scope, no unresolved requirement defect, independent checks, successful final integrated interaction and the final architecture reviewer's explicit acceptance of the delivered candidate with no open architecture defects. Report the two final results separately. Required unperformed observations remain `not_run`; report partial implementation and its exact missing acceptance rather than complete verification. Respect prescribed methods and run-specific scope limits.

Before returning, finish pending mutations and make writers quiescent. Stop owned temporary resources or explicitly hand over a needed running environment; do not stop unrelated user sessions. Return the delivered result, candidate/evidence locators and verification, or the exact incomplete outcome and real blocker. Implementation grants no push, release, spending or unrelated stage activation.

Record the original delivery chat locator and, if Implementation was delegated, its owner handle alongside the existing candidate, feature and final reviewer locators. After delivery, the next user request for refinements to that feature in this same chat enters [GameDev Refinement](../gamedev-refinement/SKILL.md) directly. The primary chat agent coordinates the batch after confirming current item ownership. Wait for actual feedback before starting it; keep unfinished implementation repairs in their existing loop.
