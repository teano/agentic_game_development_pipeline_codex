# Shared engineering and QA profiles

Use only the relevant sections. Combine methods freely. These are prompts for judgment, not separate jobs or required reports. Start from the approved example, the current consumer and allowed differences. Agree on a stable consumer observation and a nearby wrong outcome for each consequential effect. Prefer existing observations. If necessary, agree on an authorized test adapter without changing production behavior or exposing internals. Let the author choose a solution and [independent QA](../../gamedev-qa/references/profiles.md) choose how to challenge it on the same candidate. A missing view or inaccessible runtime leaves that claim open.

## Gameplay and rules

**Author.** Trace one action through the real state owner, effects and next action. Check an invariant at a boundary and after rejection.
**QA.** Change order, repeat or cancel the action. Compare the preview, actual effect and next available action using the [real path](behavior-and-acceptance.md#walk-the-actual-path).

## UI and layout

**Author.** Apply [shared layout rules](spatial-layout.md#build-ui-from-shared-rules) once. Verify the first rendered component with actual text, constrained space, resizing and focus return. Check clipping ancestors and layers behind a modal.
**QA.** Compare anchors, visible paint and [actual input](../../gamedev-qa/references/profiles.md#interface-and-input) separately. Recheck what remains visible after a shared layer changes.

## Graphics and assets

**Author.** [Trace the selected source](visual-sources.md#prepare-and-implement) to its runtime instance. Check scale, origin, transparent margins, seams, interior shading and silhouette on the working background before reusing a pattern.
**QA.** [Compare matching views](visual-sources.md#compare-the-candidate) at delivery scale and inspect a close view of suspect regions. Check for duplicated layers or incorrect masks in another state using the same resource. Compare a smooth region against its source at the displayed scale.

## Animation and motion

**Author.** Follow the [common timeline](motion-and-sound.md) through anticipation, contact, effect and return. Inspect neighboring frames and extremes in context. For articulated poses check the whole chain, bend direction and surface contact from useful angles. Exercise interrupted and resumed movement when supported.
**QA.** Check [time boundaries](behavior-and-acceptance.md#check-time-boundaries) and switch timing sources when relevant and allowed. Check the visible transition and effect count around the decisive frame. A correct endpoint can hide a jump, twist or overlapping contour. Seek another view when contact is hidden.

## Spatial behavior and physics

**Author.** Verify the [mapping](spatial-layout.md#design-and-test-the-mapping), coordinate spaces, units, origin and active modifiers before applying a change across objects. Compare predicted and actual contact or hit positions.
**QA.** Change an applicable transform, aspect or boundary. Exercise input through the real consumer. Distinguish visual alignment from the intended interaction distance.

## Systems and integration

For an authorized build, the engineer checks the selected target, revision and effective loaded inputs against approved changes before expensive work. Resolve stale state only within authority. Preserve the previous artifact and user state. Identify the resulting package, report errors even on nominal success and confirm [release or block](verification-scope.md#release-a-resource). For authorized package verification, independent QA confirms the actual artifact. A source run cannot establish the package result.

**Author.** Exercise the first real producer-to-consumer path. Check initialization, lifetime, disposal and an interrupted return. On close, replacement or reuse, invalidate stale work before callbacks. Have the owner release each acquisition once, including late results. Preserve borrowed resources. Record which consumers become stale after a shared change.
**QA.** Check the joined version. Reorder callbacks or deliver an old result after reopening. Check cleanup and re-entry. Verify one effect and the first dependent action. Mark simulated boundaries explicitly.

### Verify derived artifacts

Apply the same checks to every supported delivery route in scope, including direct export, reuse and repackaging. For each affected generated or compiled component trace the actual output back to the source, dependencies, tool version and settings that produced it. A matching output hash or current manifest alone cannot establish that link. Bind the delivered bytes to trusted build evidence. A clean rebuild establishes the origin of its own output only. If authorized to replace the artifact, update candidate identity and reopen affected claims for authorized recheck. Accept equivalence only where allowed. Leave missing required provenance open.

For a build-only request report inputs, origin and build outcome without starting package tests. For authorized package verification, independent QA checks the loaded interface and exercises the risky behavior in each affected consumer. Include a discriminating input beyond basic startup. Use a known incompatible variant as an isolated negative control where available. Cover cheap bounded ranges when an interior case could differ. Report untested routes separately. Preserve build, verification and publication permissions.

## Test infrastructure

Before building a runner, try the existing one on a known good case and a plausible violation. Reuse matching qualification evidence. Verify it rejects the violation for the intended reason and flags missing evidence. Parameterize the source version, case selection, input data and fresh output location per attempt. Reuse the runner across versions only while its assumptions hold. Keep reusable mechanics separate from versioned expectations. If several workers rebuild the same setup, the observer repeatedly fails or a long run cannot be stopped safely, the engineering coordinator can assign one qualified engineer to the shared tooling. This is an optional engineering specialization. Keep simple, isolated probes with their operators.

The engineer owns authorized changes to the common launcher, capture and cleanup. Provide the invocation, prerequisites, method version, limits, controls and evidence locations. Share the shortest repeatable command and [batch compatible cases](verification-scope.md#prepare-checks) under the [process reuse rules](verification-scope.md#reuse-a-process). Keep [compact evidence](verification-scope.md#keep-evidence-compact) at source and return [coverage and exceptions](verification-scope.md#report-coverage). Use isolated fixtures to [qualify long runs](verification-scope.md#qualify-a-long-run). QA can reuse setup, input delivery and capture. Independently derive expectations, run the decisive path and add a counterexample for the changed risk. Preserve earlier expectations for unaffected behavior. Version authorized differences separately. Never count fixture results as product evidence.

## Data and persistence

**Author.** Verify the next read after writing and the identity that binds stored state to content. Use [isolated data](verification-scope.md#protect-user-data) for migration or recovery.
**QA.** Change applicable ordering, version or input defaults. Check backward compatibility, retries, retained values and unrelated records after reopening. After restore, verify the next action, emitted events and slot isolation where applicable. Do not write to user data for a test.

## Performance and diagnosis

**Author.** Reproduce the problem with a matched working case. Isolate preparation, operation, observation and cleanup. Bound resource use and preserve the first useful divergence. For repeated work, measure relevant peaks, cumulative writes and retained state after cleanup at representative volume. Time saves and loads separately.
**QA.** Separate measured facts from possible causes and technical recommendations. Identify version, environment, workload and observer limits. [Challenge the measurement](verification-scope.md#check-the-evidence) with a control before a large run. Compare equivalent workloads and outcomes, including failed or skipped cases. Distinguish product cost from the test harness.
