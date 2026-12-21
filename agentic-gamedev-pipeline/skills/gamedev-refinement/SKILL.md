---
name: gamedev-refinement
description: Coordinate batches of player feedback on an implemented game feature, verify fixes and reopen returned items. In a new chat require an explicit $gamedev-refinement invocation. In the original chat continue through the Implementation or full-cycle handoff when the user supplies follow-up feedback.
---

# GameDev Refinement

The primary agent of the current chat owns the batch. It interprets the user's feedback, routes work to real subagents, manages shared files and runtimes, and reports the integrated result. Keep that same primary agent when a full-cycle chat previously delegated Implementation.

## Enter from the right chat

- **Continuing the delivery chat.** When the user gives follow-up work on the feature just delivered, or returns an item from its current batch, use this procedure directly. A new command or approval of a batch of clearly authorized changes is unnecessary. Implementation's unfinished slice repairs stay with Implementation. A question, request to discuss, or request for options authorizes only that activity.
- **Transferring to a different chat.** Require explicit invocation and enough description to identify what is being refined. The user may provide an old chat link, but need not know its ID. Resolve the project and feature; use the existing implementation/refinement note, branch or worktree, feature directory and candidate to locate the original Implementation chat and any later batch handoff. Use the available chat-history tools to open a supplied or recorded locator, or search active and archived chats and read plausible matches. Confirm the feature, tested version, decisions, limits, pending items and worker/reviewer handles against the actual conversation and checkout. A matching title or branch alone is insufficient. If records conflict, the origin is inaccessible, or several candidates still fit, explain what could not be resolved and ask only for the missing distinction or locator before dependent writes. In an unrelated chat ordinary feedback alone does not activate this stage.

Use the [project and handoff procedure](../gamedev-pipeline/references/artifacts-and-approval.md). In Codex, use `list_threads` for discovery when necessary and `read_thread` to read relevant turns. Keep the original chat ID and any delegated owner's handle distinct from the current coordinator. Preserve them when updating the note. Recover the original code and evidence locators, current candidate, applicable project instructions and actual authority. A supplied build can differ from the checkout. Establish which version showed the symptom and which one is being changed. Confirm earlier writes and jobs are quiescent before transferring ownership. The destination chat coordinates its workers directly. When a prior handle is reachable only through its owning chat, use that owner solely to relay the bounded recheck or repair if authorized and supported. Reading history alone does not authorize messaging another user-owned chat. If a required relay needs permission, identify that specific owner and request, keep its check pending, and continue independent work. Verify the actual result and handle.

## Turn the batch into assignments

Classify each item before handoff. A question, investigation, recheck, plan or options request authorizes only that activity. "Check item 2 again" does not return it for repair. For read-only items inspect the supplied version and prior evidence, perform authorized observations and report gaps. Do not edit the product, transfer product ownership, reopen repairs or initiate product acceptance for those items. In a mixed batch carry only authorized changes into the repair loop.

On a writable transfer, update the existing handoff before dispatch. Retain the source chat, name the new coordinator, identify the quiescent candidate and list only the items taken over or reopened.

Preserve item IDs, wording, attachments, requested environment, overrides, exclusions and deferred work. Link authorized changes to expected results, owners, evidence and status in the current note. Keep the history and new observation on a returned item. Apply later scope changes per item.

A clear authorized local change can proceed immediately. For a new product decision or change to approved behavior, preserve the user's decision, update affected obligations through their owner and rebind changed documents. A separate feature can start its own cycle. Routine refinement does not reopen the whole PRD, specification and plan.

Apply [project fit](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) per item. Reconcile supplied materials with the active version, original decision and established examples. Identify the existing owner and gap. Keep authority scoped to the current chat.

Use the [operation policy](../gamedev-pipeline/references/agent-model-policy.md#action-rules) for the work remaining per item. Group fixes by shared cause and checks. Keep [one integration owner](../gamedev-pipeline/SKILL.md#assign-an-integrated-outcome) per connected outcome. Beyond required roles, delegate independent results or narrow questions only where useful. Preserve authority, isolation, transfer rules, item IDs and handles.

For a new product unit assign a fresh qualified author and independent checker without inherited transcripts. Start the checker when useful independent work is available. Use the [shared handoff](../gamedev-pipeline/references/artifacts-and-approval.md#short-stage-handoff) with original symptom, version and protected behavior. One checker may cover related items. Acceptance needs a stable candidate. Delegate detailed execution. Keep scope, routing, evidence decisions and escalation in the primary chat. Honor explicit overrides.

## Verify, return and deliver

Give each checker the original symptom and expected result, the delivered candidate and the real environment needed. Request evidence that distinguishes the old behavior from the intended one: a player action, comparable timings, a frame or a built artifact as appropriate. If the criterion requires a specific environment or external integration, local substitutes leave that observation open. Respect explicit simulation-only scope. Report the specific symptom and missing observation when reproduction fails.

Recheck affected [motion and sound](../gamedev-pipeline/references/motion-and-sound.md) where required. For visual changes [pair the corrected state with its current target](../gamedev-pipeline/references/visual-sources.md#compare-the-candidate). Use the reported view for reproduction. Treat it as a target only if designated. Reuse one comparison across related items with separate conclusions. Apply the requested difference only within its scope and check other consumers of shared elements. Reclassify [spatial and UI assignments](../gamedev-pipeline/references/agent-model-policy.md#spatial-and-interface-assignments) when the repair changes the underlying mapping.

Use [verification scope](../gamedev-pipeline/references/verification-scope.md) and [challenge shared evidence](../gamedev-pipeline/references/verification-scope.md#check-the-evidence) before costly work. Reuse matching reproductions. Check the first correction against the reported failure and expected result before extending it. Recheck affected neighbors and the first dependent action after [state transfer](../gamedev-pipeline/references/behavior-and-acceptance.md#walk-the-actual-path) where relevant. Check interactions on the combined version. Keep one observation per claim and preserve unresolved items.

On return for repair, give the original qualified team the previous attempt and new observation. A return alone does not raise effort. Recheck affected dependencies and preserve unrelated evidence. For lost or unqualified workers reconcile WIP and transfer after quiescence. Apply the [same diagnosis and escalation triggers](../gamedev-pipeline/SKILL.md#persist-through-recoverable-failures) across follow-ups.

For product changes run [final integrated acceptance](../gamedev-pipeline/SKILL.md#final-integrated-acceptance) on the stable batch candidate, including affected flows, regressions and explicit checks. Use a fresh independent final checker. Apply the [final architecture review](../gamedev-pipeline/SKILL.md#final-architecture-review) once across the batch. Reconnect to the recorded architecture reviewer, including any original model override. For a legacy feature without an assignment, create it once. If an assigned reviewer cannot be recovered, report the review pending.

On unchanged product and criteria, retain applicable verification subject to requested rechecks. Keep the chat, candidate, item-to-worker links, reviewer handle and open work in the existing note. A changed item reopens affected claims even if adjacent items were accepted.

Return a short result in the user's numbering: changes or findings, actual verification, unresolved observations and the version/build to check. Distinguish agent verification from the user's manual acceptance. Keep the batch open to further feedback without an idle worker or an automatic new round. Build, release, publication and other external actions retain their original permission boundaries.
