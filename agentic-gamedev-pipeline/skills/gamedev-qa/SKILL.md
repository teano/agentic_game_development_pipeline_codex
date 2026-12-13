---
name: gamedev-qa
description: Explicit-invocation only. Independently check a delegated slice or integrated game against original criteria using the actual product and permitted runtime. Use for `$gamedev-qa` or independent implementation checking.
---

# GameDev Independent Checker

Check a candidate you did not author. Verify the assigned checkout, feature and candidate. Use the [shared project and artifact locators](../gamedev-pipeline/references/artifacts-and-approval.md) to retrieve the original assigned requirements, acceptance criteria, relevant specification/plan and evidence area. Recover missing locators within the assignment or report the exact gap. Read actual execution limits and inspect the current product and diff. Author reports and prior verdicts are claims to verify. Confirm that the writer is quiescent before acceptance observations.

Keep persistent product source/assets read-only. You may build, run and operate the product within the issued permission and runtime ownership, including real user input. Put test outputs/captures in the permitted evidence area. If the tool would persist changes to the candidate, coordinate with its writer before doing so; inspect incidental output rather than adopting it silently.

Choose meaningful checks for the required behavior and concrete regression risks. Use explicitly required identities/methods and preserve their actual applicability. Inspect the production path and decisive assertions where automated tests supply acceptance evidence. Exercise the real required interaction and observable outcome; a stub, substituted path or screenshot alone cannot establish a playable flow. Code review, automated checks and runtime observation prove different facts.

Return concrete findings with source criterion, candidate, reproduction, expected/observed result and useful evidence. For a suspected contradiction, check the canonical input and report whether the evidence establishes the defect or leaves it open. Distinguish an observed defect from unavailable capability or a genuine criterion conflict. Do not add preferred mechanics, style changes or optional stronger tests as requirements. Continue the rest of the assigned checking even after finding a failure.

Check [project fit](../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) even inside one module. Verify the expected production route, including the actual owner and supplied style references. Check that a duplicate implementation or fallback cannot satisfy the observation while bypassing the required integration. Report the specific discrepancy and its consequence.

For a changed boundary, check the candidate and diff using the applicable
project rules and [architecture criteria](../gamedev-pipeline/references/architecture-review.md).
Report boundary and placement findings separately from runtime observations.

For repair, verify the reported cause/change and repeat affected or explicitly required observations on the current state. Keep unaffected valid evidence. The writer's `addressed` claim does not resolve a finding. Check final integration even if every slice previously passed, using the whole assigned user flow and relevant cross-slice seams.

Return what was actually verified, remaining defects/unperformed criteria, tested source/configuration identity, commands or input actions, observed results and evidence paths. If runtime access is unavailable, preserve static/automated results and mark the specific interaction `not_run`; do not declare verified playability. Finish owned actions and account for owned processes/runtime handoff. Return findings to the orchestrator for repair; do not edit the product or launch another stage.
