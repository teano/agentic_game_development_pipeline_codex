# Cameras, viewport and interface

Apply the relevant sections only. Use existing project conventions and approved behavior. Keep the decisions in the ordinary design, plan and evidence. No new document, engine, fixed screen list or user checkpoint is required.

## Identify the affected rule

Trace changes to transforms, framing, viewport, shared scale or offset, camera interaction, alignment, input mapping and occlusion even inside a widget. Use [operation settings](agent-model-policy.md#spatial-and-interface-assignments) for the remaining decision. Applying a known rule still requires checking its effects.

During Requirements recover what must stay visible, aligned, readable, reachable and stable from the [visual sources](visual-sources.md#establish-the-reference), real content, target devices and prior decisions. Separate an intentional camera move, crop or overview from unwanted drift. If constraints conflict, demonstrate the smallest real case, try authorized adaptations and ask only about a remaining product tradeoff. Leave formulas and implementation to the team.

## Design and test the mapping

Before dependent implementation, identify the active path and owner of each transformation. Reuse existing cameras, layout systems, styles and input services. Establish the following where applicable.

- Trace content or simulation coordinates through world transforms, camera projection, render target and final display. Include aspect, origins, units, pivots, viewport offsets, scaling, masks, compositing order and any rounding. Identify when each value is refreshed. Trace input back through the same displayed state to the intended target, including an explicit depth or surface for perspective views. Account for animation, camera motion and frame order.
- Derive the playable area from effective screen bounds, safe insets and actual occupied UI. Distinguish reservations from overlays. Count each inset once. State how simultaneous views share space and depth, what clears or clips what and which view owns input. A fitting canvas alone does not establish that the world fits. Do not require multiple cameras or a new global controller.
- Define the anchors and allowed movement in each mode and transition. Specify what scales together, what remains screen-sized, and how to handle overflow, pan, zoom, following, aspect changes and restoration. Recompute from a stable baseline, avoiding accumulated offsets on re-entry. Keep display adjustments out of authoritative simulation and content. Check alignment of visible silhouettes, contacts, indicators, trails, hit regions and physical effects throughout motion.

Use the actual transform math and real limiting records before repeating a pattern. Calculate projected bounds and a forward/inverse input example at the reference size and relevant supported extremes. Include the effects of rounding and any required tolerance. Derive acceptance from the governing source. Do not invent a universal pixel threshold.

For example, if one edge of a usable interval moves by 2d while the opposite edge stays fixed, centering moves an otherwise unchanged object by d. Compare the same world point immediately before and after the change. Test each boundary and the combined case where constraints compete. A viewport that contains a pivot may still crop the image. When the contract cannot be met, identify the failing constraint before adding local offsets or changing behavior.

## Build a representative path first

Keep projection, layout, motion and input together in the first working example where they interact. Distinguish their risks and owners. Use the [integration assignment](../SKILL.md#assign-an-integrated-outcome) within approved units without adding approval gates.

Before scaling implementation, test a representative integrated path that exercises the risk. Use the actual camera stack or equivalent, a real consumer, a limiting content case and the affected layout transition. Compare predicted and observed anchors, occupied bounds and effective input at both ends and during the change. Verify the return path. Check a materially different supported aspect and applicable reserved space. If the runtime is unavailable, preserve the unverified dependency and advance only work independent of it.

## Build UI from shared rules

Locate the existing component, event owner, data source, resources and actual loading path. Establish shared layout constraints, typography, states and interaction patterns once at the appropriate project boundary. Confirm font face and fallback, visible glyph size, stroke and contrast at the final render scale. Match the first working instance against its [target and scoped differences](visual-sources.md#compare-the-candidate) before copying it. Do not fix each instance with unrelated constants when a shared conversion is wrong.

Use real text and data extremes. Exercise nested windows, input focus, blocking, cancellation, reuse and return. Check state ownership from the first visible frame, including late callbacks, effects and pooled objects from the previous state. Verify that controls remain operable during transitions as specified. A static image, matching material parameter or simulated end state alone cannot establish this.

## Verify the integrated result

The independent spatial reviewer checks the actual math, candidate and project integration against predicted cases. The visual checker observes the working candidate and compares matched frames or sequences. Keep both judgments distinct. A prepared capture cannot prove normal reachability. Verify the real runtime path at least once per affected behavior and recheck changed dependencies.

For overlapping regions, check the active stack at the smallest clearance and around changes in layout rules. Include dense content, opening and closing, reuse and resizing where applicable. Verify which pixels are visible, which surface receives input, what must be blocked and what resumes after dismissal. A nonempty button rectangle can be clipped by an ancestor. An interactive overlay can still be visually covered. Trace draw order, masks, compositing and hit testing separately before changing shared ordering.

Group compatible observations into the same authorized run. Track coverage by state, content, viewport, input and candidate. Include a contrasting case that would expose a false pass. When a shared rule changes, repeat affected consumers, transitions and device conditions. Preserve unrelated valid evidence. If actual positions differ, locate the first stage of divergence before another adjustment. Apply the [repair procedure](../SKILL.md#persist-through-recoverable-failures) for recurring defects or regressions.
