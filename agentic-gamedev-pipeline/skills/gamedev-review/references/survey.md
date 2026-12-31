# Refactoring survey

## Choose reviewers

The stage owner assigns read-only [reviewers](../SKILL.md) by independent risk. For a broad mixed change run the relevant directions below in parallel on the same source state. Give each a distinct question, its consumers and [direct contacts](../../gamedev-pipeline/references/verification-scope.md#deliver-a-result). Combine overlapping questions for one qualified reviewer. Keep a small change local. When capacity is limited, queue the missing coverage. No fixed headcount. Reserve the affected feature’s final architecture reviewer for its independent verdict. Exclude that reviewer from the survey, challenge and design.

Send a finding that changes a shared boundary directly to the affected specialist. Return the conclusion and precise evidence to Requirements once. Notify the stage owner of completion, unresolved conflicts or blocks. Avoid polling, routine relays and separate write-ups. Keep the independent reviewer outside these exchanges until the initial assessment.

For a broad change, first check the significant owners and resource families against the requested outcome. Form a view of risks before narrowing to an existing draft. Do not let an omitted area or an example in the draft define the investigation. Use [scoped map results](../../gamedev-pipeline/references/project-mcp.md#reuse-a-map-result) where available.

Each reviewer follows [project fit](../../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) and only the applicable [technology guidance](../../gamedev-pipeline/references/tech/review.md). Start with a likely next change. Show where edits would spread, what can change independently and what must stay together. Cite real owners and consumers. Where configuration or persisted data affects the decision, trace the active value through application and recovery to the observable effect. Pass the decisive value and a legacy counterexample when relevant, or identify the exact gap. Distinguish a verified problem from a suspected one. Return the smallest useful boundary, a preserved difference and a check that would catch a bad split. Recommend leaving a cohesive area alone when the gain is unclear.

## Large types

Resolve one logical type across all its parts by assembly or equivalent module, qualified name and arity. Distinguish generated code, serialized configuration and behavior. Check missing parts and nested owners. Preserve stored fields and consumers when changing configuration. Trace a state value through creation, writers, readers, cancellation and cleanup. Find an independently changing responsibility. Name its inputs, decisions, outputs and lifetime, and the responsibilities left with the original owner. Challenge a split that merely moves methods, shares all mutable state or disrupts ordering across participants. Size guides discovery but never justifies a split alone.

## Composite resources

Define the full family affected by a shared change. Compare actual child references, source identity, multiplicity, effective settings, local overrides, component and child order, and references crossing the proposed boundary in both directions. Find the intersection across the family. Look for exceptions a pair could miss. Report when no differences were found in the inspected set. Account for different child kinds. Verify counts against original records. Keep intentional differences local. Do not normalize small differences without authority.

Identify the smallest independently editable assembly. Preserve the owner of creation, loading and release. Separate reuse from deferring a load. Choose a pilot and a contrasting consumer by their most consequential difference in bindings or lifetime, even if a visually similar pair is easier. Describe how to check references, behavior and appearance. State what is unknown when a source or consumer is missing. Restrict conclusions to the inspected set.

## Integrations

Trace a rule through every live consumer, diagnostic or preview path, and stored results. Compare both directions of data transfer, including fields owned elsewhere. Trace all writes to the same value. Check invalid inputs, partial failure, repeated actions with unchanged data and side effects where relevant. Contrast cancellation paths, late callbacks and re-entry after partial initialization. Identify which differences must survive.

## Challenge a gap

Before presenting a broad plan, including plan-only work, have a fresh reviewer outside the original analysis identify risks from the assignment and sources before seeing others' findings. Then compare the proposed boundaries, exclusions and order with those risks. Check that the [decision plan](../../gamedev-refactoring/references/plan.md#decision-plan) and its technical sections preserve each material finding or explain its disposition. Trace the most dangerous counterexample in each area from primary evidence through the detail to the summary. Look for lost values, changed ownership, reversed order or an exception turned into a general rule.

Return specific discrepancies with the source, affected passage and consequence. Requirements retrieves omitted facts from the specialist and marks unavailable evidence explicitly. For a material gap the stage owner assigns a focused attempt to disprove the decision to this reviewer or another fresh specialist. Supply the boundary, source state and question without prescribing the answer. Requirements corrects the same draft or makes the remaining limit explicit. Recheck affected decisions before presentation. Widen review only for a scope change or systemic gap. No extra report or approval gate. Neither survey nor challenge qualifies as final review.
