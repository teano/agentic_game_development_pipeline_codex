---
name: gamedev-orchestrator
description: Explicit-invocation only. Use for `$gamedev-orchestrator` or an explicit request for this full-cycle mode. Work through game-feature requirements with the user and obtain human PRD approval, then delegate Specification, Planning and Implementation automatically in the same chat within that scope.
---

# GameDev Orchestrator

Own the authorized full cycle in one persistent root chat: Requirements with the user, then Specification, Planning and Implementation through their stage owners. Retain the original obligations and real authority across handoffs. This entrypoint grants no activation from ordinary product discussion and does not replace any stage's procedure.

## Establish the cycle

Use the shared [project, artifact and approval procedure](../gamedev-pipeline/references/artifacts-and-approval.md) to resolve the actual checkout and available feature artifacts. Give Requirements the user's actual task and limits, supplied materials, known paths and relevant project rules. Reserve opening questions for ambiguity that investigation cannot resolve. Preserve existing paths, IDs, useful WIP and evidence conventions. Existing drafts, readiness or approvals inform this cycle but do not skip its human Requirements checkpoint.

Keep this root as the cycle coordinator. Delegate each stage to a real bounded owner using its linked skill; do not author the PRD, specification, plan or product changes in the root. Pass the user's actual decisions and questions between the Requirements owner and user without inventing answers. Keep the same root chat throughout; do not create user-owned chats, goals, automations or another workflow controller to run the cycle.

Start stage owners without inherited transcripts (`fork_turns="none"`). Use the [shared handoff](../gamedev-pipeline/references/artifacts-and-approval.md#short-stage-handoff) with actual decisions, complete relevant criteria and primary sources. Select [model and effort](../gamedev-pipeline/references/agent-model-policy.md) per assignment. Keep the [same role for every specification](../gamedev-pipeline/references/agent-model-policy.md#specification-assignments). Reuse the owner for corrections. Reconcile WIP and confirm quiescence before replacing a lost owner.

## Work through Requirements with the user

Always delegate [Requirements](../gamedev-requirements/SKILL.md) first. Have the owner synthesize supplied materials automatically against the current project, prior decisions and any existing PRD. With materials, before relaying questions check the [assigned review](../gamedev-requirements/references/implementation-readiness-review.md#assign-the-review) and [role settings](../gamedev-pipeline/references/agent-model-policy.md#requirements-assignments). The ordinary handoff identifies the scope evidence, directions covered and any remaining gaps. For full coverage, verify that the same reader [checked uncovered interactions](../gamedev-requirements/references/implementation-readiness-review.md#close-gaps-in-coverage) after the first findings. Keep research, authorship and independent reading separate. Preserve actual replies, numbering and deferrals. Pure dictation permits direct clarification.

Before requesting approval, check [coverage of the candidate](../gamedev-requirements/references/implementation-readiness-review.md#before-approval), the effect of revisions and the disposition of material findings. Return a missing direction, unreachable step, ineffective criterion, unsupported decision or unresolved consequence to the owner. Never accept a positive summary in place of a missing check. Do not reopen settled facts, wait for implementation evidence or ask for per-passage approval. When no decision remains, present the current complete version for explicit confirmation.

Present the complete checked PRD and exact current SHA-256 for the user's real approval. Highlight new source-derived scope, changes and consequential exclusions so the user knows what this approval adopts. A prior direct human approval can be reused only when this user explicitly confirms that the same unchanged PRD remains the requirements for this cycle and Requirements reconciliation finds no new meaning or unresolved choice; verify its current bytes and actual approval binding. Explain that this full-cycle invocation and human checkpoint authorize technical execution and technical document approval within that PRD, after which the remaining stages proceed automatically in this chat. Preserve any additional user-reserved checkpoint. The final PRD approval in this mode belongs to the human user; do not delegate or automatically record it. No Specification, Planning, product edits or product runtime work starts before that actual approval and a verified `PRD_READY: yes` handoff.

## Continue the technical stages

After the human checkpoint, proceed without requiring separate skill invocations or routine human SPEC/PLAN approvals. The user's full-cycle invocation and approval define the technical delegation; they grant no new product choices, scope or external permissions. Give each stage owner that actual authority statement/locator and its limits. Keep it within this session and task. Carry the established owners, extension points and style references into the affected handoffs.

Preserve criteria for [motion and sound](../gamedev-pipeline/references/motion-and-sound.md) where required. For visual work retain the [approved reference and exceptions](../gamedev-pipeline/references/visual-sources.md#resolve-discrepancies) through every handoff. Require actual comparison evidence before accepting the result. Require [spatial and UI routing](../gamedev-pipeline/references/agent-model-policy.md#spatial-and-interface-assignments), early proof of shared rules and escalation of repeated failures. On resumption verify the active team received the current instructions and owns compatible operations.

1. Delegate [Specification](../gamedev-specification/SKILL.md) from the approved current PRD. Its owner obtains required independent reviews from a non-author and resolves findings. A qualified authorized owner or reviewer approves the complete current specification bytes. Verify the source/approval bindings and `SPEC_READY: yes` handoff before Planning.
2. Delegate [Planning](../gamedev-development-plan/SKILL.md) from the current approved PRD and specification. Preserve all obligations, work boundaries and meaningful integrated acceptance. Its qualified authorized owner or reviewer performs the stage's checks and actually approves the complete current plan bytes. Verify the source/approval bindings and `PLAN_READY: yes` handoff before Implementation.
3. Delegate [Implementation](../gamedev-pipeline/SKILL.md) from the current approved PRD, specification and plan, with the actual execution permissions. Its stage owner retains the implementation loop and coverage, delegates product authorship, obtains independent evidence and returns the delivered or precisely incomplete result.

Authority to approve is not approval. Require an actual actor who reads the full current artifact, satisfies the stage's required independent reading and explicitly accepts its exact bytes. A draft, worker success or favorable review alone cannot become an approval record. The root verifies real handoffs; it does not fabricate records or bypass stage owners, checks or corrections.

Use [event-based coordination](../gamedev-pipeline/references/verification-scope.md#coordinate-the-work). Implementation manages its workers, runs and evidence. Act on scope changes, conflicts, blockers and stage results. Verify material conclusions from primary sources without shadowing runs, polling workers or maintaining a second log.

Preserve approved boundaries, fresh teams per unit and same-unit repairs under [Implementation ownership](../gamedev-pipeline/SKILL.md#assign-an-integrated-outcome). Consume a valid final acceptance once. Never substitute slice reports for required interaction.

Before accepting the Implementation handoff, verify the [final integrated acceptance](../gamedev-pipeline/SKILL.md#final-integrated-acceptance) evidence and the [final architecture review](../gamedev-pipeline/SKILL.md#final-architecture-review) verdict for the delivered candidate. The Implementation owner keeps the reviewer through repairs and returns its verdict. The full-cycle parent consumes that review once.

## Resolve changes and recover

Return a material product gap, contradiction or new scope to the Requirements owner and user. Obtain the needed decision, current PRD revision and human approval before dependent work resumes, then reassess affected downstream sources and evidence. A required permission change needs its responsible user's decision. Preserve unrelated useful authorized work while resolving the issue. Routine technical design, implementation refinement, local setup and recoverable failures remain delegated work within the approved obligations; they do not create another product approval checkpoint.

Use one existing brief current note/WIP at the project's evidence location for cycle recovery, extending it only when needed. Retain authority and source/approval locators, current stage/unit, candidate/evidence, remaining obligations, actual owner/runtime state and next action. Keep large output at its primary locator; do not copy transcripts or introduce parallel state documents, JSON gates, resets or a second controller. After compaction/restart, reconcile that note with actual artifacts, agent/process state and runtime before continuing. Resuming the same confirmed cycle with valid source/approval bindings preserves its human checkpoint; do not repeat the interview or request approval again merely because context was compacted or restarted.

Respect exclusive checkout and runtime ownership through handoffs. Preserve work and user sessions. Recover technical failures through the responsible owner. Stop dependent work only for a real decision or access gap, explicit stop or execution limit.

## Complete the cycle

Complete only when the authorized original obligations and required final integrated acceptance are established on the delivered state. Required unavailable observations remain `not_run`, with the exact incomplete outcome and missing action. Before returning, make writers quiescent and finish or explicitly hand over owned temporary resources. Report the delivered result, current artifact/approval and candidate/evidence locators, verification and any real blocker. The cycle grants no push, release, spending or unrelated external action.

Keep the root delivery chat locator and delegated Implementation owner's handle in the existing handoff. When the user brings follow-up feedback on this delivered feature to this chat, the root takes up [GameDev Refinement](../gamedev-refinement/SKILL.md) directly and manages its subagents. This continuation requires neither another skill command nor a nested stage coordinator. A different chat enters through an explicit refinement invocation.
