# Refactoring handoff

## Next complete result

The stage owner combines two short parts in the [existing handoff](../../gamedev-pipeline/references/artifacts-and-approval.md#short-stage-handoff), using the reviewers’ findings and the approved [decision plan](plan.md#decision-plan). Keep the approved source unchanged. Detail only the nearest useful result. Retain the order and dependencies of later waves. Pass each engineer and independent QA checker the exact decision sections or chat passages for their work, including dependencies, exceptions and source locations. When leads coordinate, they pass these references directly to their teams. Each recipient verifies the relevant sources against the current state and flags drift before relying on a finding.

- **Compact technical specification.** Identify the maintenance gain, the responsibility moving and what stays with its current owner. Name all affected consumers, intentional differences, protected data and behavior, and one plausible failure the comparison must expose. Leave implementation choices to the engineer.
- **Engineering plan.** Specify the first meaningful result, permitted preparation and writes, dependencies, accountable writer, shared resources and integration order. State how to qualify the original, what to compare on the joined version and which evidence unlocks the next action. Identify independent work that can proceed in parallel.

Use the same short handoff for a local change. The owner coordinates these decisions. Delegate unresolved technical analysis to a qualified specialist only when it affects feasibility, shared contracts or order. This does not start feature specification or planning stages, require extra files or add another approval inside unchanged scope. Surface any change to the agreement through [scope control](plan.md#changes-and-resumption).

## Advance or hold

Dev Lead coordinates writes and QA Lead coordinates independent observations. For one local assignment the stage owner coordinates both. At a handoff, return or resumption:

1. Recover the last completed handoff and actual authority. Act on the sender’s completion event for the exact result version. File appearance, a proposed order and a newer message about an older version are insufficient. Match work IDs or stable names to the approved set and waves. Resolve missing, duplicate or moved entries from the decision itself. A later authorized exception changes only what it names. Keep blocked items visible.
2. Distinguish preparation, permission to edit, local acceptance and release to the next wave. Start only within the approved order and access limits. Before writing require the [applicable baseline](evidence.md#before-editing) and all specific preconditions. A local equivalence argument cannot waive a broader requirement. A free resource grants no authority. A successful check of one part does not release a dependent wave without its agreed prerequisites.
3. On a return, reconcile author, issue and version. Keep [one repair sender](../../gamedev-qa-lead/references/repair.md#select-one-sender). QA Lead can return a confirmed local defect directly to the assigned engineer within existing write authority on a released version with an unchanged scope and valid baseline. This does not bypass the resource or version check. Ignore stale duplicates, preserve applicable evidence and reopen affected checks on changed inputs. For a failed attempt identify a changed condition, a different method or new information before repeating it. Preserve required recovery. Continue only eligible independent work.
4. Advance as soon as the agreed prerequisites hold on the relevant version. For a repeated change, establish the common boundary across the intended family first. Pass the applicable [pilot checks](evidence.md#verify-a-pilot) to independent QA and require their results on the pilot. Require the agreed pilot verdicts on the same version, rollout authority and each affected baseline before spreading it. Record the next owner, remaining gap and release event in the existing handoff only when they change.

## Final readiness

Request intermediate checks for completed parts and risky examples. A joined snapshot alone does not open final acceptance. The stage owner reconciles every approved item against delivered work or an explicit authorized scope revision. Require completed integration, stopped writers for the reviewed state and readiness for all mandatory checks. An unimplemented, partially implemented or blocked obligation still counts. If no permitted progress remains, report the gap and the decision or evidence needed.

Obtain both final verdicts on the same identified state. If it changes, reconcile the diff, repeat affected checks and require both owners to renew their decisions on that state. Preserve stricter project gates and the [comparison procedure](evidence.md#judge-the-candidate).
