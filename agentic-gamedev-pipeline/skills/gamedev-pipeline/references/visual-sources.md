# Visual sources and acceptance

Apply only to affected visuals, interactions and content. Use the existing PRD, stage handoff and evidence. This procedure grants no file edits, external actions, additional reviewers or user checkpoints.

## Establish the reference

Determine what each source governs from the request, its purpose, current decisions and project rules. One source can set different expectations for different properties.

- A target design controls the depicted appearance and arrangement, including component states and composition. Preserve it except for grounded corrections, agreed changes and necessary adaptation within the approved constraints. A detailed design for the requested product normally serves as the target for the depicted states.
- A style reference guides the specified qualities. A wireframe may establish hierarchy and navigation only. A prototype may establish behavior only. A motion reference may govern poses, timing, framing or transitions. Do not copy incidental content or infer reuse rights from appearance.
- For a resource library identify which originals or existing project equivalents can actually be used. Permission to create missing material does not authorize replacing supplied design choices.

Identify the applicable revision, frame, layer, asset, timestamp or view and the relevant conditions. Prefer primary evidence. Inspect both rendered appearance and available structure, variants, actions, styles and dependencies. For flattened images or recordings distinguish observation from inference. A contact sheet can orient the reader but cannot establish small details. A failed connector is not proof of absence. Try permitted alternatives such as native export, archived sources and project resources. Never edit the original or change access to inspect it.

## Audit before the interview

Test the source itself before treating it as a requirement. The owner and independent reader each apply these checks within the normal review. Work from actual states and data. For each material problem show a locator, a reproducible case, its user-visible effect and the basis for the proposed resolution.

- **Layout and legibility.** Inspect bounds, clipping, overlap, alignment, hierarchy, contrast, safe areas and scaling. Combine actual extremes of content, counts and supported text with the available space. Trace offsets through parent containers, masks and scrolling to the last reachable item. Distinguish visible geometry from the effective hit region. Check text by role, including face, weight, size, spacing, wrapping, color, stroke and shadow where material.
- **Flow and states.** Trace entries, controls, destinations and return states for each relevant origin. Include overlays, conditional actions, blocked or empty states, interruptions and restoration when applicable. Compare the pictured state, actual connections and governing rules. Check direct destinations as well as variable updates. A sample progression, missing prototype link or variable write alone does not establish product behavior. A return path does not prove a usable entry. Check for dead ends, unreachable states and actions without a usable control.
- **Game and motion.** Compare what the player sees with what can be selected, reached or affected. Check silhouettes, depth, camera framing, occlusion, poses, timing and feedback under real combinations of objects or effects. Inspect representative frames across transitions. Mark claims about motion, input and device behavior that need runtime evidence.
- **Feasibility.** Inspect availability and suitability of layers, variants, fonts and glyphs, resolution, transparency, animation parts and existing project components. Locate real project consumers and fallbacks. Separate missing evidence from missing content.

Use [decisive examples](behavior-and-acceptance.md#make-the-check-decisive). Record proven defects separately from risks that require execution. Do not label every overlap, decorative overhang, hidden layer or unlinked screen a defect.

## Resolve discrepancies

Respect explicit decisions and the authority of each source for the disputed property. Keep unaffected details of the target. Where a single correction follows from the sources, existing design system and project rules, incorporate it in the requirements with its basis. Apply established component patterns to required additions when they fit. This does not authorize editing the source or inventing a missing state.

Before asking, try preserving both the approved rule and the visual cue through placement, spacing or an existing equivalent. Do not offer to discard a cue just because the first arrangement fails. If a control is missing, distinguish a required path from a proposed way to reach it. Check prior decisions across related screens before raising defaults or triggers. Keep choices outside the assignment with their existing owner.

If viable outcomes still differ materially in appearance, interaction, scope or rights, [filter the question](../../gamedev-requirements/references/collection-and-interview.md#filter-the-interview). Show the smallest revealing example, preferably the affected region or state, and the tradeoff. Ask once about the governing choice. Do not ask the owner to supply measurable values or solve routine implementation details. Request missing access only when essential. Aesthetic preference alone cannot block approval.

Bind each meaningful difference to its source, affected state, expected result and authority or open decision. Retain the target plus those scoped differences as the comparison basis through approval and revision. Never silently adopt a later design or restore a known design defect. An unresolved product choice stays open. Transfer only execution-dependent checks to the plan with a concrete failure they must distinguish.

## Prepare and implement

Before dependent work, locate the actual original or authorized equivalent, its consumers and a revealing state. Identify unavailable layers, fonts, exports and runtime limitations early. Link each shared element to its source or approved substitute in the existing handoff. On an authorized revision, trace the changed properties through shared components, transitions and input. Retain unaffected evidence.

For target designs use authorized originals or faithful project components. Preserve editable text, controls and actual behavior. A full-screen mockup cannot stand in for working elements. A text-only approximation, a similar generated asset or a generic widget cannot satisfy a prescribed target by resemblance alone. Recreate an unavailable element only within the assigned authority and verify it against the reference. Escalate a material departure before relying on it. Identify temporary substitutes, their replacement and the affected checks. Keep incomplete work open.

## Affected variants

For a broad complaint, scope the affected family by observable property, consumers and reachable states. Share the original symptom and expected differences with author and checker. Compare each distinct path or name the missing view. Group uses only when source, styling, transform and state are equivalent for that property. For color, sample matching interior regions across the fill, away from edges and text. Geometry cannot establish color. For motion, check origin and trajectory across phases. A still establishes presence only. Keep unrelated styling intact.

## Compare the candidate

For each material visual risk tie the source and allowed differences to a plausible false pass. Reproduce the actual combination of content, viewport, loaded resources, active layers and transition phase. Observe the composition and any affected interaction together on the [normal path](spatial-layout.md#verify-the-integrated-result). A shortcut bypassing loading, layout, animation or layer creation cannot verify the property it bypassed. Record that gap. Distinguish an incorrect first visible frame from an unsettled test capture. Check both first display and stable presentation when relevant. Preserve the affected states before repair.

Before repeating a design, compare its first integrated instance with the target. Identify the remaining distinct state and viewport pairs for final acceptance. A representative example cannot close those pairs. Reuse existing captures at matched viewport, state, data, camera and phase. Check actual dimensions and loaded assets. For comparable stills, prepare and inspect a [side-by-side PNG](../scripts/compare_visual.py) in the authorized evidence area. Resolve `scripts/compare_visual.py` from `gamedev-pipeline`. Pass reference, actual and a new output path (Pillow). Reuse equivalent pairs. If unavailable, read-only or mismatched, inspect originals directly. Compare only invariant properties across differing conditions. Resolve variant-dependent claims against their actual states.

Inspect the full composition, then affected text, icons, palette, masks, transparency on the real background, layering and interaction. Compare exact labels from matching data when available. For geometry questions prefer project bounds. Use `--data fields.json` or `--data -` (stdin) for known text or bounds per ID. See `--help`. Use `--measure` only for approximate pixel regions if needed. Estimates are unpaired and may split or merge shapes. Never infer acceptance or hit areas from them. Avoid extra launches just for presentation.

For a smooth fill, compare the interior as well as the boundaries at delivery scale. Inspect several quiet regions or cross-sections along and across the transition. Trace the first mismatch from source through import, compression, scaling, compositing and final display. Check transparency against the working background. Separate intentional texture or dithering from newly introduced grain, banding or capture artifacts. Preserve intended detail outside the affected fill.

For matched equal-size frames, optional `--sample X Y W H` on the same command reports directional changes in decoded RGB after matting. Frequent reversals can increase mean bend. Bands can produce many equal neighbors with occasional large steps. Exclude text, edges and intentional detail. Check source profiles and capture settings first. Neither a score nor a palette match proves fidelity.

For a disputed edge, use available layer data or add `--layer source.png` per transparent source to the same comparison. Inspect component bounds, edge lengths and median colors against the matched detail in the final composition. Vary `--min-alpha` if faint pixels connect regions. A source edge may be hidden or intentional. Confirm its visible effect against the reference before reporting a defect.

The author corrects shared causes and checks affected consumers before claiming readiness. Functional review may proceed with disclosed visual gaps retained by the author. Independent QA judges the actual product against primary sources and approved differences. A missing original, substitute, font name or passing input check alone cannot establish fidelity.

Keep reference, actual observation, candidate, conditions and outcome together. For affected interactions give separate outcomes for appearance and input. When authorized, probe the center, a usable edge and a nearby outside point against the intended hit region. Matching rectangles or pixels cannot prove input. Separate approved differences, defects and open claims. Use originals for fine detail or color and sequences for motion and return where required. A crop cannot prove composition. Respect style-only scope, other supported conditions and required comparisons. Recheck affected states after repairs.
