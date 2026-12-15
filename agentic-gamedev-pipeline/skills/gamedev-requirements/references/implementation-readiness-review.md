# Review requirements before asking or approving

## Assign the review

The Requirements owner chooses coverage from observed facts. Use the [PRD review roles](../../gamedev-pipeline/references/agent-model-policy.md#requirements-assignments). The owner keeps the only working PRD, resolves findings and speaks for the stage. Readers have no product authority.

Use full coverage for a new game, interacting systems, changes to saved state, progression, economy or access, or a result that depends on reconciling interdependent sources. A request plus a working example alone does not imply interdependence. Use the local route only when a rule or active example establishes an isolated change, its consumers and what stays unchanged. If uncertain, use full coverage. Reassess whenever evidence changes.

Use one independent reader for all three directions in order. With full coverage, require a distinct check in each direction and reconcile their interactions before concluding. For an isolated change the same reader can cover all three with one case that also checks an unaffected consumer or behavior.

## Form an independent expectation

Start each reader in a fresh read-only context separate from the author, researcher and other readers. Share the actual assignment, limits, applicable project rules and current sources, including prior decisions and the exact options they answered. Allow the reader to inspect primary evidence. Preserve legitimate ambiguity. No implementation, installation, runtime launch or access changes.

1. First ask for the expected outcomes or open alternatives, a material case that would distinguish them and the supporting locators. Withhold the draft under review, proposed answers, questions, research conclusions and peer findings. Identify any existing draft in the checkout to skip during this pass. If a necessary decision exists only there, supply its relevant prior wording with its status. Report missing evidence. A brief factual reply suffices.
2. Then give the reader the current version, any relevant earlier text, the research evidence and the intended wording of the questions, including a decision to ask none. For chat-only work use the actual text in context. Compare independently before sharing competing assessments. Record which evidence was available if complete separation was impossible.

## Check three directions

Trace material promises from the inputs to the PRD. Trace each addition, restriction, exception or removal, including one hidden in a test, back to authority. Keep prior decisions separate from proposals for first adoption. Apply the [behavior and acceptance checks](../../gamedev-pipeline/references/behavior-and-acceptance.md) to consequential paths. Use the shortest concrete case that could refute the claim.

For visual inputs independently [audit the source](../../gamedev-pipeline/references/visual-sources.md#audit-before-the-interview) across the same three directions before comparing the draft. Challenge both silent redesign and literal reproduction of source defects. Give the owner the actual conflicting state or transition, the governing rule and what must still match.

### Player and product

Recover the intended experience, permissions and constraints. Walk normal progression and a meaningful interruption or return from the state the preceding action actually produced. Find the first unreachable or ambiguous step. Check the actor, control, information, costs and usable rights at that instant. Verify earlier decisions and exclusions across affected states. Show the difference between competing outcomes and whether the inputs settle it.

### Project and integration

Follow the [actual path](../../gamedev-pipeline/references/architecture-review.md#fit-the-current-project) from an active producer through the state owner to a consumer. Inspect local rules, style and extension points. Look for an inherited path still able to produce an unwanted result, a bypass, duplicate ownership, incompatible data or a late effect applied to the wrong subject. Check which configuration runs and what survives a transition. For first use distinguish the proposed integration from a proven one. Verify material dependencies, platforms and access against project evidence and relevant official documentation. Separate an essential unknown from known setup or future technical design. Never request credentials.

### Data and acceptance

Try to pass the written check with a wrong outcome. Use real records, transitions or measurements, including a revealing boundary or negative case. Check whether the purported evidence is reachable and observes the right moment, subject and result. Compare independent outcomes where a total or label could hide the error. Distinguish a guarantee for the required set from selection of test cases. Identify the supported correction, missing product limit or check that belongs to verification.

### Reconcile the directions

Connect the promise, the actual route and the observation that would distinguish success. Check their interactions, especially where a different starting state, previous operation or inherited effect changes what appears to be the same outcome. Follow a material issue across boundaries. Give the owner concrete evidence of coverage or a precise gap in each assigned direction. A section heading or a clean overall verdict is insufficient.

After the independent comparison, [filter the actual questions](collection-and-interview.md#filter-the-interview). Identify any missing choice, leading wording, hidden scope change or unnecessary alternative. Give the basis to remove a settled question. Verify that the actor can still obtain the promised result without an unapproved prerequisite. [Check the round](collection-and-interview.md#check-the-round) as the user would answer it. Tell the owner how many independent choices it contains. Flag a bundled or premature choice even when the list has five or fewer numbers. Recheck only affected wording with the relevant reader.

## Close gaps in coverage

For full coverage, once the first findings are in, ask the **same reader** to compare the independent expectations with the PRD and the evidence actually checked. Do this before the first interview or, if none is needed, before requesting approval. Use the existing question or correction pass when possible. Reuse an explicit comparison already supplied.

Which material expectations lack evidence even in a direction that passed? Check only uncovered interactions where the outcome depends on several conditions. Include what is still owed if one effect commits and the next is interrupted. For each gap give the governing evidence, a concrete counterexample or the missing fact. If there are no gaps, say so briefly. Do not repeat earlier findings or require a new report.

Resolve new findings and update the interview. On later changes revisit only affected obligations. A local change needs no separate follow-up unless new evidence expands its boundaries.

## Resolve findings

Before requiring a return, identify the exact promise the **whole document** leaves wrong, missing, unreachable or impossible to judge. A stronger test for a fully specified rule belongs in Planning when the PRD does not claim that particular proof. Pass a sound document with that advice. Correct a contradictory example or a required check that cannot establish its stated claim. A missing product boundary that permits incompatible outcomes stays open.

Give each material finding a locator, evidence, observable consequence and next action. Merge duplicate causes without losing distinct effects. Keep this brief in the review exchange or existing handoff. No new file or user-facing issue list is required.

The owner checks disputed claims against primary evidence. A majority, silence or a positive summary cannot close a material finding. Retain the outcome and basis for each, including dissent, through later revisions.

| Finding | Owner action |
|---|---|
| Supported | Fix the PRD and its acceptance check. Verify the correction. |
| Refuted | Point to the governing evidence and show why the example cannot violate it. |
| Needs investigation | Obtain the missing fact or calculation. Keep the affected conclusion open until resolved. |
| Technical choice | Keep the outcome and its check. Pass only the method to the responsible stage. |
| Product choice | Keep the consequence open. Apply the interview filter before asking. |
| Missing access | Try permitted alternatives. Ask for the minimum indispensable input if still blocked. |
| Outside the task | Cite the boundary and verify that no in-scope dependency is lost. |

## Check a revision

Compare the exact question, reply and earlier wording with the affected current text. On resumption use the last valid baseline and subsequent decisions. Identify a missing baseline. A clarification request, partial answer or deferral changes only what the user actually decided.

Follow the changed rule to its producers, dependent actions, consumers and acceptance checks, including passages whose words stayed the same. What became possible, impossible or ambiguous? Replay the earlier case and one that would expose a lost guarantee. Keep unrelated evidence valid. Reopen affected coverage when the inputs, project facts or decisions change, even if the PRD did not.

Have only the affected readers check the revision, newly possible states, corrections and changed questions. Reuse their contexts. If a reader is unavailable, reconstruct its affected coverage with a fresh reader before relying on it. Expand coverage when new dependencies appear.

## Before approval

Verify coverage of the exact candidate against the reader's earlier checks, including any previous [coverage gaps](#close-gaps-in-coverage). Resolve new findings under the same rules. Reuse valid evidence and the same reader.

The owner verifies independent coverage of the entire current version, including material sources, decisions, dependencies, reachable paths, project fit and decisive acceptance. Retain valid earlier checks for unchanged obligations. Reconcile all outstanding findings, including those absent from the last summary. Block approval if a required action is inaccessible, the accepted outcome cannot be distinguished from failure, essential evidence is missing or a consequential choice remains unresolved. Future execution checks and optional improvements do not.

If a required review is unavailable, state the gap, preserve completed work and continue independent tasks. Hold affected product questions and the approval request until checked. You may still request the missing access or input. An offer to approve early cannot cure the gap. After resolving it, obtain actual approval for the complete checked version under the stage's rules.
