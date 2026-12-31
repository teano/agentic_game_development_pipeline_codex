# Direct repair procedure

Use this for QA findings in authorized implementation, refinement or refactoring. Only in a local refactoring without leads, the stage owner fills both coordination roles below, sends repairs and assigns independent retests. Keep execution and diagnosis with the appropriate workers. The QA Lead manages the exchange. The stage owner grants scope and permissions. The [Dev Lead](../../gamedev-dev-lead/SKILL.md) assigns engineers, resources and integration order within them. For small refinements without a Dev Lead, the stage owner coordinates engineering through an assigned engineer. Reviewer findings from the separate final architecture review stay with the stage owner.

## Select one sender

1. Check coordinated cases first. For shared changes, multiple owners, new assignments (including the first repair of an acceptance-only unit by a fresh engineer), authorized requirement changes, a regression or repeated failure, QA Lead sends the affected IDs and evidence to the engineering coordinator. Use the direct [delivery route](../../gamedev-pipeline/references/verification-scope.md#deliver-a-result) to Dev Lead when assigned. That coordinator resolves ownership, preserves required diagnosis, dispatches one package per owner, integrates through the responsible engineer and sends one stable candidate back to QA Lead. Escalate unresolved authority and product decisions to the stage owner before changing scope.
2. Only for remaining local cases with an assigned engineer, send a confirmed local defect on a released version directly from QA Lead to the single authorized owner. The engineer returns the candidate to QA Lead directly.
3. QA specialists send findings and [release or block](../../gamedev-pipeline/references/verification-scope.md#release-a-resource) together to QA Lead. Never wake the writer to confirm transfer. The sole designated sender combines a ready resource with the next authorized action. Changing route requires reconciling active attempts before transfer.

## Before dispatch

Use one stable repair ID for a given package and attempt. Bind the feature, checkout or isolated copy, actual candidate including uncommitted changes, authorized resource and named engineer to the request. Preserve the original QA assignment, generation and trial where issued. Give the recipient’s handle, delivery route, affected IDs and paths or checks, criteria, minimal reproduction, expected and actual effects, evidence locations and next action for closure. Group related findings for one owner. Keep distinct symptoms and trace each ID through verification. If the check itself is wrong, correct the check through its owner.

Check the live assignment, readiness and source identity. Never issue writes for questions, rechecks, unapproved changes or unresolved decisions. Require a verified release for each shared resource needed by the next operation. Observers may continue on isolated snapshots. Keep one writer per checkout. A separate path in the same checkout does not give a second writer ownership. Serialize overlapping assignments. Independent owners can work concurrently on approved isolated resources. Do not let verification jobs occupy all slots needed for a required repair.

## Send and acknowledge

- **Lead → assigned engineer.** The selected sender uses [event-based dispatch](../../gamedev-pipeline/references/verification-scope.md#coordinate-the-work) to activate the assigned engineer. Use a wake-capable follow-up for work, even if the worker seemed active at the previous observation. Resolve the actual team address. An inactive chat, a file drop or a queued message does not prove receipt. Use only recipients in the current root. No cross-chat relay.
- **Engineer → lead.** Verify the [engineer assignment](../../gamedev-engineer/SKILL.md#accept-a-repair) before editing. Acknowledge a long or ambiguous assignment with its ID and ownership. Finish writes, jobs and tests, then reply directly to the designated sender with the ID, base, resulting candidate, affected files, disposition per finding, evidence and resource status. The parent of an engineer may differ from the lead. When the designated sender differs from the parent, explicitly address that sender. For coordinated work, Dev Lead or the local coordinator reports integration and resource status to QA Lead. Mark a failed or partial repair as such.
- **QA Lead → checker.** A matched local or integrated handoff must confirm writer quiescence and readiness of each required resource. Operator completion alone cannot release it. Match the response to the active ID, resource, owner and requested base. Reject an outdated result or changed candidate. Reconcile the actual integrated version with the responsible owner. Have the independent specialist confirm identity before testing and on completion. Send the original failure and changed dependencies for [targeted rechecking](../../gamedev-pipeline/references/verification-scope.md#recheck-a-repair). Start a ready branch without waiting for unrelated work when its state is isolated. Do not wait for another final message that only the parent will receive. If a necessary field is missing, ask its owner for that field. If the checker cannot start because all slots are occupied, resume on a known release event or return the pending assignment to the coordinator. Check the [producer and return path](../../gamedev-pipeline/references/verification-scope.md#before-waiting) before any further wait. Preserve the final integrated check.

If direct routing is unavailable or capacity prevents nested work within this chat, return the ready package, destination and missing action to the authorized coordinator for relay. Preserve the original ID. For a [missing result](../../gamedev-pipeline/references/verification-scope.md#recover-a-missing-result), reconcile the attempt, current files and outstanding work before any resend. Request delivery alone when the repair already ran. Keep one sender and one route active. Elapsed time is never authority to duplicate a repair.

## Prevent duplicate or stale work

Use existing project coordination if available. A single owner serializes requests by resource. Before writing, [reserve the ID and resources together](../../gamedev-pipeline/references/verification-scope.md#reserve-shared-resources) and verify the assigned engineer and actual input version. [Protect shared publication](../../gamedev-pipeline/references/verification-scope.md#publish-and-recover) through confirmation and recovery. For an identical active request, report in progress. For an identical finished request on the same resulting version, return its existing result. A conflicting ID, different owner, stale base or changed resource requires reconciliation. Never treat a completed repair as acceptance. Keep active work reserved after interruption until writes, remaining jobs and WIP have been checked. A changed package or new repair attempt needs a new attempt ID linked to the prior findings.

If there is no shared atomic reservation and duplicate delivery is possible, use the optional [local guard](../scripts/repair_guard.py) on one machine or keep a single serialized dispatch path. Do not invent a mandatory database, receipt file or separate reporting stage.

## Local guard

Use Python 3.10+ and a shared writable **local** evidence directory outside source inputs. One store per coordination domain. All participants must use the same path and canonical resource ID. The tool records the identity of an existing immutable package and the version supplied by the caller. It cannot grant permissions, discover the current revision, lock other tools or authenticate a caller. Verify the actual checkout and version independently before claiming, immediately before editing and after finishing.

For a cross-chat handoff with this tool, use the same local store, canonical resource and current tool version in every participant. After independently confirming authority, stopped work, unchanged handoff and preserved WIP, bind once using the current root ID. Use epoch 0 for initial adoption. Otherwise read `scope` and use the exact expected epoch from the handoff. Never refresh a stale request merely to take ownership. Only one coordinator updates the note with the resulting epoch. If that update is interrupted, reconcile the store and note before dispatch.

~~~text
python -B repair_guard.py bind team.db checkout1 --session chatA --epoch 0 --quiescent
python -B repair_guard.py scope team.db checkout1
~~~

Every issue, claim, finish and cancel on a bound resource must include its current `--session chatA --epoch 1` (use the actual values). A change of owner increments the epoch and retires outstanding unclaimed requests. Active claims block the transfer. Reissue unfinished work with a fresh attempt ID after reconciliation. Status remains readable. Unbound resources keep the original interface. Binding upgrades the local store in place. A legacy client cannot modify bound repairs. Upgrade all participants before use. The store checks supplied IDs, not liveness or authorization. It cannot stop a writer that ignores this protocol.

Run `python -B repair_guard.py --help` from the script directory. The separate unbound example below uses an existing report and illustrative IDs. Use the actual candidate, including local changes. Preserve the package bytes until completion.

~~~text
python -B repair_guard.py issue qa.db R1 --resource checkout1 --owner eng1 --packet findings.md --source rev1
python -B repair_guard.py claim qa.db R1 --resource checkout1 --owner eng1 --packet findings.md --current rev1
python -B repair_guard.py finish qa.db R1 --resource checkout1 --owner eng1 --packet findings.md --current rev2
python -B repair_guard.py status qa.db R1
~~~

Only a new `CLAIMED` reply permits the assigned engineer to proceed under existing authority. Any other claim result, unavailable store or uncertain command stops that write. The assigned engineer records `finish` only after a completed repair. Failed or interrupted work remains open. Use `cancel` with the original owner, resource and packet only after the stage owner confirms quiescence and reconciles work. A cancelled ID stays spent. Keep the receipt and actual evidence together. Never delete reservations to force progress.
