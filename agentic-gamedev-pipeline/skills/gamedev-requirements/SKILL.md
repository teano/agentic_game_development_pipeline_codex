---
name: gamedev-requirements
description: Explicit-invocation only. Use for `$gamedev-requirements` or an explicitly authorized Requirements stage. Turn dictation and supplied game materials into a project-grounded PRD automatically, resolve consequential gaps with the user and review the current document before approval.
---

# GameDev Requirements

Collect and verify one product requirements document (PRD) for the assigned game, feature, fix or other change. In an authorized Requirements session, receiving relevant materials automatically starts [synthesis](references/collection-and-interview.md#synthesize-supplied-materials). No mode selection or vote on extracted passages. An attachment outside the stage does not start it.

## Start or resume

Establish the actual project, outcome, scope and destination from the request and [shared procedure](../gamedev-pipeline/references/artifacts-and-approval.md). Resolve accessible facts first. Ask a short routing question only when there is a real risk of working on the wrong task or document. State the target in the first substantive exchange.

- For continuation, find and verify the canonical PRD using project conventions, handoffs, prior decisions and relevant session history. Reuse its path, IDs, accepted meaning and pending questions. Keep legacy statements separate until reconciled. Resolve competing matches or an unsuccessful lookup with the smallest missing clue. Do not fork another draft on a failed search.
- For new work, rule out overlap and create the initial draft as soon as the goal and destination are known, before the product interview. Use the project's location or `docs/<feature-slug>/`. Preserve existing files. Share the path in the next substantive response.
- Discussion-only, read-only or restricted writing keeps the result in chat. Do not write a draft or approval record then. Product requests made during collection describe future work unless the user specifically authorizes an operation now. Keep project investigation read-only.

## Respect the task and decision authority

Limit discretion to this session and assignment. Carry the assignment through context recovery. Recheck authority for another session or a different task. Prior approved decisions retain their original scope. A feature can depend on a shared system without reopening its other uses.

Separate direct decisions, choices actually made under explicit product delegation, clear source proposals, project facts and open decisions. Preserve each material basis, actor and limits. A source may bind just one aspect. Include clear in-scope proposals automatically for first adoption with approval of the complete version, unless the user restricts adoption. An unresolved choice, new exclusion, loss of a supported capability or unsupported addition cannot become a default through silence, research or a request for fewer questions.

## Investigate the project

Follow the [project fit check](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) at the scale of this change. Find the applicable rules, active path, state owner, a real consumer, current configuration and relevant style or content workflow. Identify what already works, what needs extending and what must remain intact. Distinguish a genuinely new integration from inaccessible evidence. Keep the decisive rule, example and constraint available to later stages.

Use the [model policy](../gamedev-pipeline/references/agent-model-policy.md). As soon as substantive investigation is needed, delegate bounded read-only work to a researcher. Give the primary inputs, checkout, question and limits. Let the researcher reconstruct behavior independently without the author's proposed solution. Ask for locators, discrepancies and limits of evidence. Reuse the researcher for follow-ups. The owner handles quick lookups, synthesis and the interview. Continue independent work while waiting for findings.

Check actual engine, versions, targets, dependencies and access where material. When a different approach could materially affect feasibility, cost, behavior or effort, compare viable project, built-in and external routes using current official documentation. Check migration, licensing and prerequisites. Verify credible routes before reporting a capability unavailable. Keep routine technical choices downstream.

## Discover first, then decide what to ask

1. Read relevant inputs together using [collection and interview](references/collection-and-interview.md). Recover obligations and unresolved alternatives before shortening the interview. For a newly available action, check both the stated trigger and whether related unfinished work prevents it. For shared data, check what a consumer receives for an absent or ambiguous identity at each relevant boundary. Record the governing evidence or the open consequence. In mixed input, direct corrections apply to the aspect they change. With pure dictation, capture decisions and clarify genuine gaps as they arise.
2. With materials, have a **separate independent PRD reviewer** examine the primary evidence and the assembled draft [before the interview](references/implementation-readiness-review.md). Start the reader in a fresh context without the author's preferred answers. The researcher cannot act as this reader. Reconcile findings with actual project evidence. If delegation is unavailable, state the missing check, keep affected conclusions open and continue independent work.
3. Filter the combined findings. Fix omissions from the evidence. Keep implementation details with their owner. Resolve a delegated choice only within its mandate. Ask only about remaining consequential alternatives. Check the exact questions against earlier answers, source authority and project facts before sending. Keep the specific unsettled consequence of each in the draft or handoff. If none remain, skip the interview. Ask once for a decision shared by several effects. Preserve their existing relationship unless the sources require a split. Do not stop discovery at the first blocker or at the round limit.
4. Apply each answer or correction to the same draft before the next question. [Compare the changed meaning](references/implementation-readiness-review.md#check-a-revision) against the previous text and primary inputs, including acceptance and dependencies. Restore unsupported losses before continuing. Reuse the independent reviewer for affected follow-up. Preserve unaffected evidence. Do not restart numbering, repeat a deferred question or manufacture a new revision without a change.

## Write and finish

Follow the project format or [optional outline](assets/product-requirements.md). State each obligation once with a stable locator and the shortest observation that distinguishes success from a plausible failure. Preserve required conditions, content, platforms, constraints, exclusions and sources. Keep facts and open issues distinct. Group checks that share a setup and keep technical rationale with its project locator. Leave detailed test procedures to Planning. Omit filler, transcripts, rejected options and internal research logs.

Both routes require independent coverage of the entire current text before approval. Reuse coverage only while the reviewed text, decisions, applicable sources and relevant project facts still match. Recheck affected portions even if only an input changed. Resolve material findings and essential feasibility gaps. Known setup and future execution checks can remain downstream. For chat-only work, present the result, proposals and any unresolved choices without writing files or creating approval. A standalone continuation may reuse a still-valid approval for the same unchanged scope after verifying the document, inputs and approval evidence.

Freeze the complete checked PRD. Present the path, exact SHA-256 and a short account of significant changes, preserved constraints, first adoption, explicit exclusions and verification limits. Highlight what approval would add or remove without restating the document. Obtain [actual approval](../gamedev-pipeline/references/artifacts-and-approval.md#actual-decisions-and-approval) for this version. Record the decision outside the frozen bytes. Never turn a review into consent or edit the document silently after approval.

Return the shared handoff with `PRD_READY: yes|no`, current path and SHA-256 if available, revision if present, changes, decision evidence and precise next action. Only a complete, independently checked and actually approved PRD is ready. Give `NEXT_ACTION: $gamedev-specification` when ready, otherwise the missing check or decision.

Stop at the handoff. Only an explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue the authorized full cycle. For a new full cycle the user must approve or explicitly reconfirm the exact current PRD, even for an existing document. Resume a verified checkpoint within the same cycle. This final approval cannot be delegated. The stage grants no implementation, runtime launch or publication rights.
