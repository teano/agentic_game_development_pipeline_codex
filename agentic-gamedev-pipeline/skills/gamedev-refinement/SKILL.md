---
name: gamedev-refinement
description: Coordinate batches of player feedback on an implemented game feature, verify fixes and reopen returned items. In a new chat require an explicit $gamedev-refinement invocation. In the original chat continue through the Implementation or full-cycle handoff when the user supplies follow-up feedback.
---

# GameDev Refinement

The primary agent of the current chat coordinates this batch within the recorded ownership and [coordination boundary](../gamedev-pipeline/references/verification-scope.md#coordination-boundary). It interprets feedback, authorizes bounded assignments to real subagents and reports the integrated result. Do not start a nested refinement orchestrator.

## Enter from the right chat

- **Continuing the delivery chat.** When the user gives follow-up work on the feature just delivered, or returns an item from its current batch, use this procedure directly. A new command or approval of a batch of clearly authorized changes is unnecessary. Implementation's unfinished slice repairs stay with Implementation. A question, request to discuss, or request for options authorizes only that activity.
- **Different chat.** Require explicit invocation and enough detail to identify the project and feature. Use fresh agents for each required role, including leads, engineers, QA, specialists and architecture reviewer. A new chat alone does not require extra roles or authorize work. Use the [chat boundary](../gamedev-pipeline/references/artifacts-and-approval.md#chat-boundary) before any reuse rule. Do not contact the old team or request access to it.

Use the [project and handoff procedure](../gamedev-pipeline/references/artifacts-and-approval.md). Confirm the affected feature, approvals and applicable instructions against the actual checkout. Distinguish the version showing the symptom from the one being changed. Prior chat links and agent names are provenance only.

## Turn the batch into assignments

Classify each item before handoff. A question, investigation, recheck, plan or options request authorizes only that activity. "Check item 2 again" does not return it for repair. For read-only checks, delegate the requested observations to an independent [checker](../gamedev-qa/SKILL.md) directly or through QA Lead. Preserve method, version and access limits. Report gaps. Do not edit the product, transfer product ownership, reopen repairs or initiate product acceptance for those items. In a mixed batch carry only authorized changes into the repair loop.

Before any write, including in the original chat, apply the transfer and ownership checks above per item. A returning chat does not regain a transferred assignment. For concurrent local work without project coordination, consider the [local reservation procedure](../gamedev-qa-lead/references/repair.md#local-guard).

Preserve item IDs, wording, attachments, requested environment, overrides, exclusions and deferred work. Link authorized changes to expected results, owners, evidence and status in the current note. Keep the history and new observation on a returned item. Apply later scope changes per item.

A clear authorized local change can proceed immediately. For a new product decision or change to approved behavior, preserve the user's decision, update affected obligations through their owner and rebind changed documents. A separate feature can start its own cycle. Routine refinement does not reopen the whole PRD, specification and plan.

Apply [project fit](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) per item. Reconcile supplied materials with the active version, original decision and established examples. Identify the existing owner and gap. Keep authority scoped to the current chat.

Use the [operation policy](../gamedev-pipeline/references/agent-model-policy.md#action-rules) for the work remaining per item. Group fixes by shared cause and checks. Keep [one integration owner](../gamedev-pipeline/SKILL.md#assign-an-integrated-outcome) per connected outcome. Beyond required roles, delegate independent results or narrow questions only where useful. Preserve authority, isolation, transfer rules, item IDs and handles.

## Coordinate authorized changes

- **Engineering.** For multiple owners, shared dependencies or complex integration, retain or appoint one [Dev Lead](../gamedev-dev-lead/SKILL.md). For one small local change the stage owner may coordinate engineering directly. Even then, assign all product edits and integration to an engineer, including configuration, generated outputs and small returns. Reassess if the scope grows. The engineering coordinator assigns a fresh qualified author per new unit and keeps eligible same-unit repair owners.
- **Verification.** For every batch with product changes retain or appoint one persistent [QA Lead](../gamedev-qa-lead/SKILL.md) to manage independent checks.
- **Handoff.** Start new workers without inherited transcripts. Reuse eligible leads and specialist handles only within this chat. The primary chat controls scope, permissions, resource allocation, escalation and delivery. At each new assignment explicitly pass `fork_turns="none"`, `model` and `reasoning_effort`. Use concise handoffs for delivery. Send missing observations to their owners instead of reanalyzing raw results. Route builds, setup and diagnosis to workers through their leads. Relay or queue blocked assignments without taking them over.

Use the [shared handoff](../gamedev-pipeline/references/artifacts-and-approval.md#short-stage-handoff) with original symptoms, stable candidate, constraints, protected behavior, writable items and reachable engineer handles. Identify the single active sender and return address for each assignment. Use the [shared risk profiles](../gamedev-pipeline/references/engineering-profiles.md) and [event-based handoff](../gamedev-pipeline/references/verification-scope.md#coordinate-the-work). Never include a read-only item in an authorization to repair.

## Verify, return and deliver

For product changes have QA Lead delegate every concrete observation with the original symptom, expected result, delivered candidate and required environment. For runtime claims the assigning coordinator must [transfer the released environment](../gamedev-pipeline/references/verification-scope.md#independent-operation) to an independent checker to reproduce the symptom and compare the affected property directly. Keep each mismatch open until verified or explicitly resolved by the user. If the criterion requires a specific environment or external integration, local substitutes leave that observation open. Respect explicit simulation-only scope. Report the specific symptom and missing observation when reproduction fails.

For broad visual feedback give engineers and QA the original complaint and [affected variants](../gamedev-pipeline/references/visual-sources.md#affected-variants). Treat examples as starting points. Account for covered, excluded and unobserved states. Repair confirmed findings only within the authorized scope.

Recheck affected [motion and sound](../gamedev-pipeline/references/motion-and-sound.md) where required. For visual changes [pair the corrected state with its current target](../gamedev-pipeline/references/visual-sources.md#compare-the-candidate). Use the reported view for reproduction. Treat it as a target only if designated. Reuse one comparison across related items with separate conclusions. Apply the requested difference only within its scope and check other consumers of shared elements. Reclassify [spatial and UI assignments](../gamedev-pipeline/references/agent-model-policy.md#spatial-and-interface-assignments) when the repair changes the underlying mapping.

Use [verification scope](../gamedev-pipeline/references/verification-scope.md) and [challenge shared evidence](../gamedev-pipeline/references/verification-scope.md#check-the-evidence) before costly work. For defects, reuse matching reproductions or have the engineer reproduce before edits where feasible. Retain a regression check when practical and authorized. Include the expected continuation after a failed operation before recovery actions can mask damage. Check the first correction against the reported failure and expected result before extending it. Recheck affected neighbors and the first dependent action after [state transfer](../gamedev-pipeline/references/behavior-and-acceptance.md#walk-the-actual-path) where relevant. Check interactions on the combined version. Keep one observation per claim and preserve unresolved items.

On an authorized return, have QA Lead [select the single repair route](../gamedev-qa-lead/references/repair.md) with the engineering coordinator and return affected observations to the same qualified QA owners. Preserve attempt history and [scope the recheck](../gamedev-pipeline/references/verification-scope.md#recheck-a-repair) to the changed behavior and dependencies. Relay only when required by the channel, authority or available slots. A return alone does not raise effort. Recheck affected dependencies and preserve unrelated evidence. For lost or unqualified workers reconcile WIP and transfer after quiescence. Apply the [same diagnosis and escalation triggers](../gamedev-pipeline/SKILL.md#persist-through-recoverable-failures) across follow-ups.

For product changes run [final integrated acceptance](../gamedev-pipeline/SKILL.md#final-integrated-acceptance) on the stable batch candidate, including affected flows, regressions and explicit checks. QA Lead follows the [acceptance assignment rule](../gamedev-qa-lead/SKILL.md#assign-checks). A new batch after delivery needs fresh final QA. For a small change the first fresh checker can own the full acceptance immediately. Retain the same eligible checker for repairs of an open acceptance only within this chat. A new chat appoints fresh independent final QA for its product changes. Retain equivalent evidence without inheriting a prior verdict.

Product changes require [final architecture review](../gamedev-pipeline/SKILL.md#final-architecture-review) of the integrated feature. For this review appoint a fresh independent reviewer if none was assigned to the feature in this root, even on a late return. Return changes to the assigned local reviewer. If that reviewer is lost, keep review pending.

On unchanged product and criteria, retain applicable verification subject to requested rechecks. Keep the current root, candidate, session-local lead and specialist handles, item-to-worker links, repair IDs, reviewer handle and open work in the existing note. A changed item reopens affected claims even if adjacent items were accepted.

Apply [coverage accounting](../gamedev-pipeline/references/verification-scope.md#report-coverage) and [close current assignments](../gamedev-pipeline/references/verification-scope.md#close-the-assignment). Return a short result in the user's numbering: changes or findings, actual verification, unresolved observations and the version/build to check. Distinguish agent verification from the user's manual acceptance. Keep the batch open to further feedback without an idle worker or an automatic new round. Build, release, publication and other external actions retain their original permission boundaries.
