# Scope and rule procedure

## Boundaries and priorities

Requirements gathers the reason for change, desired depth and priorities, target systems and exclusions, supported consumers, contracts and data to preserve, applicable personal preferences, allowed operations, evidence access and decision owner. Resolve available facts from the checkout and current instructions. Ask together only for missing decisions that affect selection, authority or acceptance. A broad request needs an overview of plausible areas, their relative value and deferred risks. Do not reduce a whole-project request to the easiest example. If there is no demonstrated gain, recommend leaving it alone.

Trace each consequential rule to its source and scope. Respect binding host constraints and the actual instruction hierarchy. Within that hierarchy use the user's explicit task decisions first, applicable project rules for the affected paths and operations next, then pipeline defaults. A standing personal preference guides choices the project leaves open and takes precedence over a pipeline default at the same authority. It does not waive binding project constraints. Prefer specific applicable rules at equal authority. Examples, older sessions and observed behavior supply evidence only. Preserve required approvals. When rules diverge, name the affected decision, source, practical effect and resolution. If priority or authority to make an exception is unclear, stop that part and ask. Never silently choose the easier rule.

For a broad request use the [risk-based survey](../../gamedev-review/references/survey.md#choose-reviewers) and [independent coverage check](../../gamedev-review/references/survey.md#challenge-a-gap) before presenting the plan. For local work trace the affected route from owner to consumers. Verify the proposed gain against the cost of changing a real example.

## Decision plan

Requirements drafts one compact plan in the user's language. Use the project's required destination if authorized, otherwise keep it in chat. Update the same draft. Use the stage plan as the sole approval object for this route, unless the project requires additional artifacts. Keep the [technical scope and near-term plan](delivery.md#next-complete-result) in the execution handoff. Do not start a feature PRD, specification or development plan by default.

Lead with the goal, governing rules, baseline revision plus relevant local state, what must stay unchanged, scope limits and any consequential rule conflict. Present one short row per coherent change, in order.

| System or module | Current problem and evidence | Proposed boundary and expected improvement | How to prove preservation |
|---|---|---|---|
| Area and affected consumers | Concrete example or path | What becomes simpler and how to tell | Risky action, observable outcome and comparison |

For significant exclusions keep a compact decision in the same handoff with the affected owner, why deferred or retained, supporting location and the fact that would reopen it. Distinguish confirmed behavior from unknowns. Keep declined work out of the execution queue. No separate inventory of every file.

Finish with exclusions, dependencies, unavailable checks, any separate decision and, for an execution request, a clear approval question. Aim for one screen. Use everyday language and concrete consequences. Link long paths and technical detail. Group large work into named waves with stable item names or IDs. Show one recommended order, the first complete result, what stays with each owner and what must hold before spreading it. Retain exceptions when shortening the plan. Link supporting detail. Never bury a tradeoff or assume later waves are approved. Keep run logs, task breakdowns and hashes out of the table.

Only when execution is requested, the stage owner presents the complete proposed scope and asks which version and waves may be executed. Bind confirmation to the exact plan in the same handoff (file path and SHA-256 if persisted, otherwise a stable message or version with its unchanged text). Record actor, original authority, permissions and exclusions. Recover the unchanged text and actual confirmation before resuming. If either is unavailable, stop dependent work. No approval by silence, prior feature approval, tool success or another agent's verdict. Even an approved plan cannot lift an execution restriction.

## Changes and resumption

For work beyond the agreement give the concrete discovery, why it matters, smallest extra change, impact, alternative and separately requested decision. Wait on the affected part. A confirmed change to behavior is a distinct fix or feature with its own authority and checks. Keep the original comparison intact. Revise and reapprove affected scope before resuming. Changes to an agreed order or rollout limit also need authority. Technical choices within the approved boundary need no new vote.

On return verify plan identity, approval, current instructions, source state, in-flight work and evidence against the [transition rules](delivery.md#advance-or-hold). Reconcile expected edits against the preserved baseline. Unexpected drift invalidates affected claims. Keep unrelated user changes. Re-establish affected comparisons and reopen approval if the decision basis changed. Never restore over a live checkout to recapture evidence without explicit authorization.
