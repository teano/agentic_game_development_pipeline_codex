# Refactoring survey

## Choose reviewers

The stage owner assigns read-only [reviewers](../SKILL.md) by independent risk. For a broad mixed change run the relevant directions below in parallel on the same source state. Give each a distinct question, its consumers and a return route. Combine overlapping questions for one qualified reviewer. Keep a small change local. When capacity is limited, queue the missing coverage. No fixed headcount or separate reports required. Reserve the affected feature’s final architecture reviewer for its independent verdict. Exclude that reviewer from the survey, challenge and design.

For a broad change, first check the significant owners and resource families against the requested outcome. Form a view of risks before narrowing to an existing draft. Do not let an omitted area or an example in the draft define the investigation. Use [scoped map results](../../gamedev-pipeline/references/project-mcp.md#reuse-a-map-result) where available.

Each reviewer follows [project fit](../../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) and only the applicable [technology guidance](../../gamedev-pipeline/references/tech/review.md). Start with a likely next change. Show where edits would spread, what can change independently and what must stay together. Cite real owners and consumers. Distinguish a verified problem from a suspected one. Return the smallest useful boundary, a preserved difference and a check that would catch a bad split. Recommend leaving a cohesive area alone when the gain is unclear.

## Large types

Resolve one logical type across all its parts by assembly or equivalent module, qualified name and arity. Distinguish generated code, serialized configuration and behavior. Check missing parts and nested owners. Preserve stored fields and consumers when changing configuration. Trace a state value through creation, writers, readers, cancellation and cleanup. Find an independently changing responsibility. Name its inputs, decisions, outputs and lifetime, and the responsibilities left with the original owner. Challenge a split that merely moves methods, shares all mutable state or disrupts ordering across participants. Size guides discovery but never justifies a split alone.

## Composite resources

Define the full family affected by a shared change. Compare actual child references, source identity, multiplicity, effective settings, local overrides, component and child order, and references crossing the proposed boundary in both directions. Find the intersection across the family. Look for exceptions a pair could miss. Report when no differences were found in the inspected set. Account for different child kinds. Verify counts against original records. Keep intentional differences local. Do not normalize small differences without authority.

Identify the smallest independently editable assembly. Preserve the owner of creation, loading and release. Separate reuse from deferring a load. Choose a pilot and a contrasting consumer by their most consequential difference in bindings or lifetime, even if a visually similar pair is easier. Describe how to check references, behavior and appearance. State what is unknown when a source or consumer is missing. Restrict conclusions to the inspected set.

## Integrations

Trace a rule through every live consumer, diagnostic or preview path, and stored results. Compare both directions of data transfer, including fields owned elsewhere. Trace all writes to the same value. Check invalid inputs, partial failure, repeated actions with unchanged data and side effects where relevant. Contrast cancellation paths, late callbacks and re-entry after partial initialization. Identify which differences must survive.

## Challenge a gap

Before presenting a broad plan, including plan-only work, have a fresh reviewer outside the original analysis identify material risks from the assignment and sources first, then compare them with proposed boundaries, exclusions and order. Requirements reconciles findings by responsibility and flags omissions, contradictions or unsupported assumptions. For a material gap the stage owner assigns a focused attempt to disprove the decision to that independent reviewer or another fresh specialist. Supply the proposed boundary, source state and question, without prescribing the answer. For example, ask which variant would break a shared replacement or which cleanup runs if setup fails halfway. Check whether the counterexample changes the recommendation or leaves an explicit open condition. Reopen only affected questions unless scope or a systemic gap warrants a wider review.

Keep the check bounded, without a new report or approval gate. Have the checker verify contested facts at their source. Feed corrections into the same [decision plan](../../gamedev-refactoring/references/plan.md#decision-plan) before presenting it. Preserve unresolved limits and seek a decision on affected scope where needed. Neither survey nor challenge qualifies as final review.
