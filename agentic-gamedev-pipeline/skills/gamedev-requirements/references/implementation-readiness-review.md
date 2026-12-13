# Review requirements before asking or approving

## Independent reading

Use the [independent PRD reviewer role](../../gamedev-pipeline/references/agent-model-policy.md#role-defaults) in a fresh, read-only context. The author and project researcher are distinct from this reader. The PRD review is not an implementation review. The owner provides the original task, authoritative decisions, relevant materials, project and boundaries. Supply text in context for chat-only work. No implementation, installation, runtime launch or access changes.

With materials, first have the reviewer form an independent account of intended behavior, conditions and unresolved alternatives from the inputs, without a proposed answer, question list or the author's conclusions. Then let the same reader compare the current draft and research evidence. This may be one assignment with the primary inputs read first. For large work divide coverage explicitly and check the interactions. No need to regenerate an unchanged review.

### Check the meaning in both directions

- From source to draft, can an implementer satisfy every criterion while skipping a requested action, constraint, mode, target, creation step, exception or prior guarantee? Restore any clear omission. Retain the source of each material obligation.
- From draft to source, what authorizes each new or narrowed outcome, including negative rules embedded only in tests? Check whether the quoted condition actually applies to this actor, state, time and version. Separate the level of readiness from the intended style, and who can do something from what it costs or consumes. The answer to one does not settle another.
- Challenge an apparently obvious interpretation before accepting it. Find a reachable counterexample where supported readings produce different outcomes. In particular, test the boundary of the state in which a rule applies, previously acquired capabilities and one plausible failed action. For a new ability, test a user who meets the trigger but has unfinished related actions. A visible invitation does not prove that the action must succeed. For data shared with consumers, check missing and ambiguous lookups. Try to rule out one reading with direct evidence. Report remaining product alternatives even when one seems a better recommendation.
- Challenge the proposed questions separately. For each, locate the obligation that cannot be met without the answer and how two outcomes change its acceptance. Eliminate factual lookups, technical variants of the same outcome, consequences of decisions already made and speculative extensions. Distinguish a required failure response from invented support for optional scenarios. Keep linked consequences under their common decision. Recheck unresolved decisions after the first answers. Finish independent checks even when another question is blocked. Do not prescribe a product result to fill an evidence gap.

## Check a revision

Before replacing a draft, keep its previous meaning available using the current text, history or a scoped diff. No mandatory archive or new document. Give the reader the change, earlier affected wording, actual new inputs and current version. Include related acceptance conditions and shared dependencies. When resuming, also reconcile with the last approved version and subsequent decisions so a gap shared by two drafts cannot pass unnoticed. If that baseline is unavailable, state the affected limit.

For every material addition, deletion, narrowing or weakening, identify the decision or evidence that warrants it. What implementation could pass now while breaking the earlier promise? Could a change in a check silently add a condition? Restore lost obligations and distinguishing checks when their source still applies. Separately test consequences that stayed in **both** drafts. A shared assumption can predate the first answer. If the user changes one aspect of a decision, retain the unaffected parts.

Use the same reader to verify corrections and new interactions. Invalidate affected coverage when a source, answer or project fact changes, even with no wording change. Retain valid coverage elsewhere. Before approval verify coverage of the entire current document against the current sources, including unresolved items from earlier rounds.

## Check project fit and feasibility

Trace a credible route through the actual owner and consumer to an observable result. For a first integration mark the proposed route and how to verify it. Use [the project's working examples](../../gamedev-pipeline/references/architecture-review.md#fit-the-current-project). Look for duplicates, missing reuse, bypassed contracts and incompatible style or data ownership. A requirement may already be implemented. Preserve the supported behavior and identify the gap.

Verify material versions, dependencies, platforms, actual configuration and needed access with project evidence and relevant official documentation. Distinguish available, needs setup and unknown. Published support does not establish project access. Keep secrets out of findings. Do not provision resources, spend funds or request credentials. State what could be checked only in a later authorized environment.

For important acceptance conditions, identify a concrete failure the check must detect, including a fallback that masks it. Show the observation, test data or environment needed to tell the two outcomes apart. Leave detailed design and test steps to later stages.

## Resolve findings

Return each material finding to the owner with its locator, evidence, observable difference, and the needed correction, check or decision. Keep this concise. A finding is not automatic authority to expand scope. The owner verifies it against the primary sources, fixes supported omissions and keeps decisive evidence available in the ordinary handoff. Private reviewer notes alone do not reach the next stage.

Use the interview only for choices that remain after reconciliation. Essential missing evidence, coverage or product decisions keep readiness open. Known setup and future execution checks may remain downstream. If approval is offered with a material gap, resolve it and obtain approval of the complete verified version and SHA-256. A favorable review by itself is not approval. Follow the stage's approval authority.
