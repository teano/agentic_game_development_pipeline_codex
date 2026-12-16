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

Follow the [project fit check](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) at the scale of this change. Find the applicable rules, active path, state owner, a real consumer, current configuration and relevant style or content workflow. Even for a new product, check whether it inherits an earlier installation, data or behavior. Identify what to preserve, extend, replace or prevent and the evidence for each material difference. Separate a genuinely new integration from inaccessible evidence.

Use the [model policy](../gamedev-pipeline/references/agent-model-policy.md#requirements-assignments). As soon as substantive investigation is needed, delegate bounded read-only work to a researcher. Give the primary inputs, checkout, question and limits. Let the researcher reconstruct behavior independently without the author's proposed solution. Ask for locators, discrepancies and limits of evidence. Include active alternate paths and relevant data checks in the assignment. Reuse the researcher for follow-ups. The owner handles quick lookups, synthesis and the interview. Continue independent work while waiting for findings.

Check actual engine, versions, targets, dependencies and access where material. When a different approach could materially affect feasibility, cost, behavior or effort, compare viable project, built-in and external routes using current official documentation. Check migration, licensing and prerequisites. Verify credible routes before reporting a capability unavailable. Keep routine technical choices downstream.

## Discover first, then decide what to ask

1. Read the primary inputs together using [collection and interview](references/collection-and-interview.md). Apply the [behavior and acceptance checks](../gamedev-pipeline/references/behavior-and-acceptance.md) to the promised paths. Try to produce a wrong result that would pass the written check. Audit relevant [visual sources](../gamedev-pipeline/references/visual-sources.md#audit-before-the-interview) before adopting their claims. Preserve the governing revision, affected states, available originals, access gaps and authorized differences in the PRD. Reuse source locators. For world or interface changes [identify spatial obligations](../gamedev-pipeline/references/spatial-layout.md#identify-the-affected-rule) before filtering questions. With pure dictation, capture decisions and clarify genuine gaps as they arise.
2. With materials, before the interview [assign the independent review](references/implementation-readiness-review.md#assign-the-review). Give each reader the primary evidence first. Wait for a brief factual account of the expected result before sharing the draft, conclusions or questions. Check the player experience, project integration, data and acceptance. The researcher cannot cover a reader's assignment. If required delegation is unavailable, identify the missing check, continue unaffected work and keep that checkpoint open.
3. For full coverage, [close gaps](references/implementation-readiness-review.md#close-gaps-in-coverage) with the same reader after the first findings. [Resolve findings](references/implementation-readiness-review.md#resolve-findings) against primary evidence. Fix supported omissions. [Filter the interview](references/collection-and-interview.md#filter-the-interview) and [check the round](references/collection-and-interview.md#check-the-round) with the relevant independent reader. Include missing choices and the exact options. During pure dictation the owner may ask directly until review begins. Ask only for a remaining product decision, required agreement or indispensable missing input. Skip the interview when none remain.
4. Apply each reply to the same draft before the next question. [Check the revision](references/implementation-readiness-review.md#check-a-revision) against the original question, previous text and sources. Revisit dependent actions and checks, even in unchanged sections. Reuse the affected readers and valid evidence. Preserve unaffected decisions, numbering and deferrals. Do not manufacture a revision without a change.

## Write and finish

Follow the project format or [optional outline](assets/product-requirements.md). State each obligation once with a stable locator and the shortest observation that distinguishes success from a plausible failure. Preserve required conditions, content, platforms, constraints, exclusions and sources. Keep facts and open issues distinct. Combine related conditions. Use one revealing example instead of a list of similar cases. Refer to a stable source for complete data. Keep detailed calculations and implementation traces out of the PRD unless they define acceptance. Leave test procedures to Planning. Omit filler, transcripts and rejected options.

Before requesting approval on either route, [verify independent coverage](references/implementation-readiness-review.md#before-approval) of the entire current text. Use the assigned review even when no interview was needed. Check material findings individually, including reservations in a favorable verdict. Keep the document open if a required action is unreachable, a material outcome cannot be judged or an essential gap remains. Leave routine implementation choices, known setup and future execution checks downstream. For chat-only work, present the result, proposals and remaining choices without writing files or creating approval. A standalone continuation may reuse a still-valid approval for the same unchanged scope after verifying document, inputs and approval evidence.

Freeze the complete checked PRD. Present the path, exact SHA-256 and a short account of significant changes, preserved constraints, first adoption, explicit exclusions and verification limits. Highlight what approval would add or remove without restating the document. Obtain [actual approval](../gamedev-pipeline/references/artifacts-and-approval.md#actual-decisions-and-approval) for this version. Record the decision outside the frozen bytes. Never turn a review into consent or edit the document silently after approval.

In the existing internal handoff state the scope evidence, directions covered on this version, changes rechecked and any remaining gaps. Keep review details out of the user’s approval request.

Return the shared handoff with `PRD_READY: yes|no`, current path and SHA-256 if available, revision if present, changes, decision evidence and precise next action. Only a complete, independently checked and actually approved PRD is ready. Give `NEXT_ACTION: $gamedev-specification` when ready, otherwise the missing check or decision.

Stop at the handoff. Only an explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue the authorized full cycle. For a new full cycle the user must approve or explicitly reconfirm the exact current PRD, even for an existing document. Resume a verified checkpoint within the same cycle. This final approval cannot be delegated. The stage grants no implementation, runtime launch or publication rights.
