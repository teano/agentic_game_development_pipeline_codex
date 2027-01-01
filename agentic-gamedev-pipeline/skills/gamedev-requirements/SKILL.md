---
name: gamedev-requirements
description: Explicit-invocation only. Use for `$gamedev-requirements` or an authorized Requirements assignment for a feature PRD or a refactoring plan.
---

# GameDev Requirements

Prefer the [configured GameDev MCP](../gamedev-pipeline/references/project-mcp.md#find-relevant-work) for project grounding within the authorized scope. Check storage permission, checkout and scope first. Otherwise use direct sources.

## Refactoring assignment

Only for a delegated [Refactoring](../gamedev-refactoring/SKILL.md) assignment, use the [scope interview and decision plan](../gamedev-refactoring/references/plan.md) instead of the feature PRD procedure below. Own the interview and the single decision plan, even for planning only. For broad work start the short draft early. Link each authorized specialist section in place, retain exceptions and resolve conflicts. Leave the section with its writer. After independent risk discovery, send ready groups to the reviewer in parallel with remaining work. Avoid repeating detail in the summary or in chat. Freeze the current set. Follow the [review handoff](../gamedev-refactoring/references/plan.md#review-handoff) without waiting on the reviewer. Ground it in the actual project and applicable rules. Retain the user's wording for material limits. Reconcile specialist findings directly and [resolve material gaps](../gamedev-review/references/survey.md#challenge-a-gap) with the stage owner. Incorporate actual replies in place. Return the candidate or its locator, key decisions, risks and open questions to the stage owner. On correction, update the affected set and resubmit it. Do not approve the plan or start execution.

## Feature requirements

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

With materials [synthesize sources together](references/collection-and-interview.md#synthesize-supplied-materials). With dictation alone [capture decisions directly](references/collection-and-interview.md#direct-dictation). Follow relevant sections as dependencies appear. Preserve required full readings.

- For recordings [check motion and sound](../gamedev-pipeline/references/motion-and-sound.md) as applicable. For promised behavior [challenge acceptance](../gamedev-pipeline/references/behavior-and-acceptance.md) with a plausible wrong result. For visual evidence [audit the source](../gamedev-pipeline/references/visual-sources.md#audit-before-the-interview) before adoption. Keep the revision, states, available originals, access gaps and authorized differences. For affected world or interface rules [identify spatial obligations](../gamedev-pipeline/references/spatial-layout.md#identify-the-affected-rule).
- With materials [assign the independent review](references/implementation-readiness-review.md#assign-the-review) before interviewing. Obtain the independent expectation before revealing the draft, conclusions or questions. For full coverage [close gaps](references/implementation-readiness-review.md#close-gaps-in-coverage) with that reader. [Resolve findings](references/implementation-readiness-review.md#resolve-findings) against primary evidence.
- [Filter questions](references/collection-and-interview.md#filter-the-interview) and [check the round](references/collection-and-interview.md#check-the-round) with the reader, including exact options. Pure dictation allows direct clarification until review begins. Ask only for outstanding product decisions, required agreement or indispensable input. Otherwise skip the interview.
- Update the same draft after each reply before asking again. [Check affected decisions and dependencies](references/implementation-readiness-review.md#check-a-revision), including unchanged passages. Preserve numbering, deferrals and valid evidence. Do not manufacture revisions.

## Write and finish

Follow the project format or [optional outline](assets/product-requirements.md). State each obligation once with a stable locator and the shortest observation that distinguishes success from a plausible failure. Preserve required conditions, content, platforms, constraints, exclusions and sources. Keep facts and open issues distinct. Combine related conditions. Use one revealing example instead of a list of similar cases. Refer to a stable source for complete data. Keep detailed calculations and implementation traces out of the PRD unless they define acceptance. Leave test procedures to Planning. Omit filler, transcripts and rejected options.

Before requesting approval on either route, [verify independent coverage](references/implementation-readiness-review.md#before-approval) of the entire current text even without an interview. Resolve material reservations even in a favorable verdict. If a required check is unavailable, keep its checkpoint open and continue unaffected work. For chat-only work present the result, proposals and remaining choices without writing or approving files. A standalone continuation may reuse valid approval after verifying unchanged scope, document, inputs and approval evidence.

Freeze the complete checked PRD. Present the path, exact SHA-256 and a short account of significant changes, preserved constraints, first adoption, explicit exclusions and verification limits. Highlight what approval would add or remove without restating the document. Obtain [actual approval](../gamedev-pipeline/references/artifacts-and-approval.md#actual-decisions-and-approval) for this version. Record the decision outside the frozen bytes. Never turn a review into consent or edit the document silently after approval.

In the existing internal handoff state the scope evidence, directions covered on this version, changes rechecked and any remaining gaps. Keep review details out of the user’s approval request.

Return the shared handoff with `PRD_READY: yes|no`, current path and SHA-256 if available, revision if present, changes, decision evidence and precise next action. Only a complete, independently checked and actually approved PRD is ready. Give `NEXT_ACTION: $gamedev-specification` when ready, otherwise the missing check or decision.

Stop at the handoff. Only an explicitly invoked [GameDev Orchestrator](../gamedev-orchestrator/SKILL.md) parent may continue the authorized full cycle. For a new full cycle the user must approve or explicitly reconfirm the exact current PRD, even for an existing document. Resume a verified checkpoint within the same cycle. This final approval cannot be delegated. The stage grants no implementation, runtime launch or publication rights.
