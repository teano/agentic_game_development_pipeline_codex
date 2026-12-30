# Comparing a refactoring

## Before editing

Qualify the first real route that could invalidate the approach before costly setup or dependent edits. A build or simplified probe proves only what it exercised. Confirm the required consumers, safe exit and recovery. For a [shared resource](../../gamedev-review/references/survey.md#composite-resources), establish the common boundary across the intended family before piloting a replacement. Preserve instance differences. A successful pair does not establish the scope of a rollout.

Engineer and independent QA agree on a small discriminating observation for each distinct risk. QA selects expected outcomes from the approved invariants and identifies a plausible wrong result the method must reject. The engineer [verifies the trigger](../../gamedev-pipeline/references/verification-scope.md#verify-the-trigger) and captures the original behavior through the real consumer. Confirm the same distinguishing condition on the candidate. The baseline checker inspects primary evidence and returns readiness or gaps for the exact version and routes. Only the assigned coordinator releases the edit. For a shared or doubtful observer use a known failure or an isolated negative control under [evidence checks](../../gamedev-pipeline/references/verification-scope.md#check-the-evidence). Do not alter the product to inject a fault.

Keep a protected baseline outside changing outputs. Bind revision and relevant local state, effective inputs and configuration, environment, case, action, observation point, expected result, allowed variation and evidence locator. Record the shortest repeatable invocation or procedure. Prove one representative case first, then batch compatible repetitions in the same setup. Preserve authorized non-reconstructible local inputs, or report what cannot be replayed and resolve any required gap before editing. Reuse existing records if they establish these facts. Never overwrite the baseline with a candidate or remove a failure by regenerating expected results. A known defect belongs in the exceptions, not in an unapproved repair.

Choose only relevant observations with the [shared profiles](../../gamedev-pipeline/references/engineering-profiles.md). Examples:

- For input distinguish target, delivered event, single effect and the next action. Include a near miss. A hit alone cannot prove the action.
- For visuals compare [matching views](../../gamedev-pipeline/references/visual-sources.md#compare-the-candidate) with equivalent data, viewport, state and motion phase. Align by event and elapsed time. Check transition and stable result. If noise is likely, repeat the original in the same phase with the same input before editing. Set a justified tolerance in advance. Other profiles and later reruns can aid diagnosis only. Never widen it after seeing a failure.
- For state, compare old data, restore, events, cancellation, re-entry and other consumers as relevant. Check inherited and explicit values separately when changing shared data.

Apply [failure and old-data checks](../../gamedev-pipeline/references/verification-scope.md#challenge-changed-dependencies) to the baseline and candidate. Reuse [parameterized probes](../../gamedev-pipeline/references/engineering-profiles.md#test-infrastructure) across equivalent cases. Preserve the small decisive outputs and index bulky evidence in place. Separate access to shared resources, [protect data](../../gamedev-pipeline/references/verification-scope.md#protect-user-data) and capture recovery needs before intrusive work. Unavailable or nondiscriminating baseline means the affected edit waits. If authorized, recover it on a faithful isolated copy.

## Verify a pilot

For a repeated change, the coordinator passes the applicable project and technology checks, protected exceptions and comparison cases into the independent QA assignment. Include requirements identified by the author or reviewer. The checker compares the pilot to the original and checks a contrasting instance when one exists. For a uniform family verify that assumption. Cover affected bindings, actual behavior, lifecycle and [matching views](../../gamedev-pipeline/references/visual-sources.md#compare-the-candidate) for visible results. Report verdict, evidence, exact version and limits. Keep rollout blocked if a required check is missing. The pilot cannot substitute for verifying the delivered family.

## Judge the candidate

The author reruns the matched cases and identifies the precise version, changes and exceptions. Independent QA operates the critical path on the actual joined version, inspects source observations and challenges risky assumptions independently. Reuse verified setup and inputs. A second copy of the author's conclusion cannot establish independence. Sample only where the agreed scope permits. Keep required full coverage and disclose omitted cases.

For a mismatch first check subject, phase, configuration and observation method. Separate a product regression from an observer fault, baseline variation or missing data. Compare repeated originals when needed. Preserve the first divergence. A difference outside the agreed limits stays open until resolved or separately authorized. Compare behavior at supported boundaries so a change of private implementation alone does not break the comparison. Unknown is never a pass. Apply [recovery](../../gamedev-pipeline/references/verification-scope.md#recover-a-failed-check) and [restore the environment](../../gamedev-pipeline/references/verification-scope.md#restore-the-environment).

The architecture reviewer independently [checks the promised gain](#prove-the-maintenance-gain). Behavioral agreement cannot establish it.

## Prove the maintenance gain

The author identifies the old and new points of change. The reviewer checks the actual diff against the plan, contracts and [code organization](../../gamedev-pipeline/references/architecture-review.md#organize-changed-code). Trace one likely future edit through all affected consumers. Look for duplicate decisions, broken bindings, widened access and new coupling. For a [large type](../../gamedev-review/references/survey.md#large-types), identify which responsibility and state actually moved. Check both directions of data transfer and intentional asymmetry. For a repeated resource, verify the shared definition reaches the intended instances while exceptions stay local.

Use a static trace when decisive. If uncertain, have an authorized engineer try a discriminating change on a disposable isolated copy, preserving both original and delivery. The reviewer checks the result independently. Never modify the delivery to demonstrate a future change. Return the specific missing consumer or residual duplication even when behavior passes.
