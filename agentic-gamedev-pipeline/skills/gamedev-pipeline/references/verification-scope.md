# Choose the next check

Use the current assignment and evidence note. Keep the agreed outcome, quality and required methods for every product. Choose [coverage by risk and cost](#select-checks), then [verify the starting condition](#verify-the-trigger) on the real path. A simple change can need just one focused check.

## Coordination boundary

For implementation, refinement and refactoring start with the request, current handoff, authority and ownership. Each coordinator reads the sections needed for its decisions. Pass specialist references to their users. Reopen details for changed inputs, recovery or a specific gap. Reconcile candidate identity, coverage and verdicts from concise handoffs. Workers own the operational procedures below. Do not routinely reopen source files, captures or traces to repeat their analysis. For a concrete discrepancy request the specific missing observation from its owner. Inspect only the minimum evidence needed for an authority decision or safe recovery. Preserve required source and approval checks.

## Select checks

Trace direct and indirect consumers to a plausible failure and distinguishing observation. Check shared state, events, dynamic and serialized links, overrides, load and recovery where relevant. Stop at a demonstrated unchanged boundary. Group exclusions by reason. Startup alone does not implicate a subsystem. Resolve credible gaps from primary sources or keep them open. An empty map proves nothing. Preserve required coverage, repetition and independence. Reuse evidence only for the same claim under equivalent conditions with its identity and limits intact.

Minimize total cost for equal detection, including setup, repeats, model context, coordination and cleanup. Batch compatible cases by setup and reset. Keep [cheap exhaustive checks](behavior-and-acceptance.md#use-supplied-data) when cheaper than justifying a sample. Expand across distinct mechanisms and uncertain boundaries before dependent work spreads them. Preserve negative controls. Check the combined impact again at integration.

## Before a costly run

Before scaling a new or unreliable method, test the observer against a working example, a plausible violation and missing evidence. Check expectations against the initial state. Before scaling live checks, [verify the trigger](#verify-the-trigger) and input delivery to the product. Reject the violation for the intended reason. Leave the missing observation open. Reuse [qualified tooling](engineering-profiles.md#test-infrastructure) under equivalent conditions. For shared setup problems use the [test infrastructure profile](engineering-profiles.md#test-infrastructure).

On every start, including a clean launch, validate mutable external data against an independent source or a previously approved content digest. A matching cache key alone is insufficient. Block affected checks on disagreement, preserve the wrong value for diagnosis, restore only authorized state and rerun clean on a current assignment. Never turn a skipped case into a pass.

Bound concurrency by peak memory, processes, shared runtime, disk and agent slots. Limit expensive diagnostics, time and output. For large binaries use equality or fingerprints for identity. For visual properties compare decoded regions under matching conditions. Report compact measurements and evidence paths. Avoid assertion libraries that expand binary mismatches into large text diffs. If a resource limit is hit, preserve evidence and outstanding cases, reconcile jobs and retry smaller isolated batches without dropping coverage.

For costly or recurring work use the first representative run to separate setup, calls across process or tool boundaries, execution, evidence capture and restoration. Count expensive operations inside scripts. Optimize the dominant cost before cutting optional cases. Compare equivalent coverage including setup and expected repeats. Prefer a direct check for a one-off when building and qualifying a runner would cost more.

- During editing, isolate competing causes. For a local asset check its actual load and affected states. A shared package change may also affect other screens.
- If only the interpretation changed, evaluate retained inputs and raw observations first. Missing signals require targeted capture. A changed observer invalidates claims that depended on its defect.
- Share expensive setup and batch compatible observations on one real path only if earlier actions cannot mask failure or contaminate later state. Keep each result attributable and independently repeatable. Keep distinct starts, resets, platforms and explicit repetitions separate. A cold start cannot prove a live transition.
- Independent QA exercises required interactions on the candidate. Keep final integrated acceptance and architecture review. Author evidence can guide QA but cannot supply independent execution.

## Verify the trigger

Choose a reachable case that distinguishes success from a plausible failure. Confirm the condition immediately before acting. If setup or an earlier step removed it, keep that claim open and restore the condition safely. Verify delivery at the product boundary, then compare actual routing, rejection or missing response with the expected handling. A valid input misrouted by the product can establish a defect even when the intended handler never ran. Leave unobserved downstream effects open.

For stateful changes enter normally, interrupt or reuse the same instance and observe the first affected frame or event, the stable result and the next action. Do not clear the state under test between dependent steps.

For a switch, reset or restore, distinguish what should transfer, remain or clear for each affected owner. Test leakage with distinguishable, nonempty prior state across independently handled kinds. Where persistence applies, verify the destination and contents of the first affected write before a later save or reload can mask it. Then check the stored result after reopening where supported.

Test the riskiest transition before scaling. Compare a working neighbor. Keep cold entry separate from interruption and live reuse. Check [time boundaries](behavior-and-acceptance.md#check-time-boundaries) around commitment, dismissal or a switch of clocks when relevant. Observer readiness is distinct from first presentation. A later clean frame cannot clear a first-frame defect.

### Challenge changed dependencies

When a changed path depends on initialization, storage or an external result, include a plausible failure before first success. Check what is visible, enabled and written, then the next action or retry. For existing data under changed settings, load a previously valid value outside the new limit whenever possible. A value at the limit cannot cover that case. Otherwise use a relevant old value. Compare the preview before the first action, actual effect, events and state after another reload against the governing rule. Use [isolated data](#protect-user-data) and authorized fault controls. Preserve original failures in a refactoring unless separately approved. If the required failure cannot be exercised, keep that claim open.

## Prepare the environment

### Protect user data

Before an action that can change state, including startup, identify the effective profile, write destinations, pending saves and external effects. Use disposable data and isolate writes from real local and remote records. Enforce separation at the write boundary where available. After selecting a copy, reconnecting or switching targets, confirm the effective destination from independent runtime state or a verified write barrier before allowing input. A successful selection command proves only that the request was accepted. Never queue a potentially writing action behind setup unless it stops on failed verification. If startup itself can write, establish protection before launching. A backup or matching local hash cannot prevent an external write. Keep protection through retries, the last normal entry and cleanup. If isolation is uncertain, skip the unsafe action, report the gap and continue safe checks.

### Protect the next QA decision

QA Lead and the engineering coordinator agree directly on the next blocking observation, the build needed for delivery and their shared resources. Track time to the first actionable defect separately from time until all release conditions are met. Preserve prerequisites, exclusive owners and capacity for mandatory repairs. Never start a build that the pending repair would invalidate.

- During diagnosis, give the next compatible slot to the narrow check that can unblock a repair. Run any required lookup first. Return the first reproducible failure immediately with its version and evidence. Continue independent checks.
- During delivery, start the required independent build alongside QA when feasible. With one slot, after diagnosis keep the ready mandatory repair first unless the waiting independent build is a prerequisite, delaying it would miss its latest safe start, or comparable runs show better release timing without worse tail latency. In those cases run the build first. Hand the slot directly to the other required task on completion. Never put optional diagnostics ahead of either. A required repair that changes its inputs goes first, then rebuild and confirm the resulting candidate. Never let a faster first reply stand in for integrated acceptance.
- Defer unrelated indexing and speculative work on a contended resource. At each completion, release or change of priority, reconsider the oldest waiting job. After three bypasses reserve its next compatible opportunity, or give it a named resumption event if a mandatory dependency still blocks it. Do not interrupt an active owner, delay release for optional indexing or poll on a timer. If release latency worsens, restore the previous allocation and adjust from measured waits.

### Reserve shared resources

Grant the current attempt its required exclusive resources together. Include affected runners, devices, licenses and writable paths. Resolve aliases and parent/child overlaps. Serialize uncertain conflicts. Never hold part of a set while waiting for the rest. Run disjoint work concurrently within capacity. Keep one writer per checkout.

For a lease, check the live owner, generation, scope, token and expiry before use. Reject stale actions, including renewal and release. On timeout or expiry, start no new operation. Neither event proves termination or releases a resource. [Recover](#plan-recovery) before transfer.

### Plan recovery

Before intrusive work preserve a small recovery record outside the test process in the existing handoff or evidence area. Identify the owner, resource, relevant baseline, owned changes, pending jobs and safe recovery method. Share its location with the coordinator responsible for recovery. For author work, including direct QA returns, this is the engineering coordinator. For independent checks it is QA Lead or the direct stage owner when no lead is required.

On interruption or worker loss that coordinator arranges authorized recovery. If the coordinator is lost, the stage owner arranges it. Exclude competing control first. A designated successor may safely stop only positively identified test jobs within existing authority. Confirm termination and [reconcile pending operations](#publish-and-recover) before further changes. Unknown ownership, a timeout or a blocked cleanup grants no authority to stop, delete or bypass restrictions. Preserve concurrent changes. Never roll back unrelated user work.

### Publish and recover

Stage shared outputs and evidence privately. For publication use one protected writer path and consistent lock order. Exclude competing writes and reassignment through confirmation. Under that protection verify the live assignment, phase, owner, generation, attempt, candidate, reservation and target. Before replacement durably record a unique operation ID, assignment, target and exact before/after content or immutable references. Check the original, replace atomically and verify the result before recording completion. A journal transaction alone cannot protect a file.

After interruption, first confirm the old writer stopped. Under the same protection reconcile the intent and actual state before transfer. For a current authorized operation with uninterrupted exclusivity, confirm exact final bytes without rewriting. Complete a pending replacement only from the verified original. If ownership, intervening writes or effects are uncertain, preserve the data and block only affected resources pending resolution. For external effects use native status and deduplication by operation ID. Never repeat a confirmed effect. If the outcome is unknown and safe deduplication is unavailable, seek an authorized decision.

### Prepare checks

Where useful before release, prepare the scenario, expected failure signal or observer on an authorized isolated fixture. Do not touch the live writer’s inputs, occupy the shared runtime or count a rehearsal as acceptance. Preserve final-checker freshness across units. Send preparation findings to engineering only when they affect its work.

Identify required external environments early. Confirm availability, authorization, data isolation and restoration before scheduling a dependent run. If unavailable, keep the exact condition open and proceed with unaffected work. Include setup, observation and restoration costs. If setup dominates, use existing timestamps to isolate initialization, connection, readiness and execution. Compare a minimal safe query with the full probe under matched conditions.

Finish pending changes. Confirm loaded revision, isolation, operator and prerequisites. [Reserve shared resources](#reserve-shared-resources) and verify access without widening permissions. Resolve conflicting readiness signals from the same run. For each attempt isolate writable state, including external caches, profiles, temporary files, outputs and cleanup. Share only verified immutable inputs keyed by content and configuration. A fresh process alone cannot isolate files. If setup is uncertain, keep affected checks open.

[Qualify unfamiliar long runs](#qualify-a-long-run) and apply [process limits](#reuse-a-process). For compatible adapters see `scripts/qa-runtime.md` in the pipeline package. The runner is optional. On every exit follow [restoration and re-entry](#restore-the-environment).

During repair, replay the smallest faithful sequence. Reuse a checkpoint only if it preserves relevant history and dependencies. Invalidate affected setup after a change. Repeat required end-to-end checks on the final candidate from the prescribed entry.

### Reuse a process

Default to a fresh process per independent job with no idle reserve. Where a sustained queue and measured headroom justify it, try one spare first. Prestart only empty single-use processes within measured CPU, memory and process limits. Load no project or test code and acquire no device, license or shared runner before assignment. Count idle reserves against capacity, leave room for active work and repairs, and retire unused processes. Fall back to on-demand starts under pressure.

For compatible cases in a costly session, prove reset for the specific tool and version. Compare a case alone and after a different one. Challenge interruption on a safe fixture. Verify loaded dependencies, subscriptions, pending work, files, caches and environment between independent cases. A reload or reset command proves nothing. Preserve required cold starts and live sequences.

Keep guards where state can change. Matching endpoints can hide transient drift. Preserve timing, sensitivity, independent observations and records per case. On leakage, uncertain reset or lost control, stop affected work, [recover](#plan-recovery) and verify [resource readiness](#release-a-resource) before restarting clean. Limit parallelism to proven isolation and measured capacity. Avoid nested pools.

### Qualify a long run

On a small safe case confirm the first meaningful input reaches the product and [check its handling](#verify-the-trigger). Observe actual progress separately from activity. Bound elapsed time and work between opportunities to return control. Distinguish an expected pause and its exit condition from a stall. Demonstrate cancellation or safe containment and recovery. If a single call can block the host, use an authorized isolated worker with independent control or keep that run blocked. An external timeout alone cannot interrupt a blocked call.

Preserve per-case evidence across exceptions and check terminal status as well as output. On a safe fixture challenge the observer with complete output followed by failure. A failed, aborted or unconfirmed invocation cannot supply a pass, even with complete output. Keep its diagnostics. Distinguish the run failure from any independently confirmed product defect. Continue unaffected independent cases only when safe. Confirm pending effects have settled or been safely cancelled before releasing the environment.

### Independent operation

Resource allocation and operating the environment are separate duties. Preserve active locks and explicit restrictions. A prior operator has no continuing claim after release. Once the writer and previous operator finish, QA Lead assigns one independent checker at a time per shared environment. For local refactoring without leads or an isolated read-only check without a lead, the stage owner assigns the checker directly. The checker chooses a discriminating input for the original risk, operates the stable candidate, observes the first response and next dependent action, then reports the [resource disposition](#release-a-resource). Use compatible checks in one session when safe. If access is restricted, record exactly what supplied evidence proves and keep independent execution open. Do not widen access or treat capture review as a run.

## Restore the environment

After success, failure or interruption, stop new input and stop owned work safely. Settle or safely cancel pending test effects inside isolation before removing it. Never flush a queue into real or uncertain destinations to clear it. If safe cancellation is unavailable, contain further effects within authority, report the exposure and keep the resource blocked. Remove owned hooks, controllers and fixtures and restore changed settings. Check the effective live state against the baseline. A stopped process, empty directory or single negative lookup cannot clear conflicting evidence. Preserve unknown or foreign resources and escalate any remaining conflict.

After the last intervention that could affect startup or input, use the normal entry without test overrides. Confirm usable readiness and the first affected safe action under [data protection](#protect-user-data). A matching final integrated run can supply this proof. Finish its writes and cleanup and verify the resulting state again. Later intrusive changes invalidate the affected proof. Avoid a new launch for passive inspection. If the check is unsafe, forbidden or unavailable, leave that observation open.

## Release a resource

Report separately whether the operator finished, whether the affected resource is ready for reuse, and what product behavior passed or remains open. Release only for uses covered by recovery and re-entry evidence. Name blocked uses when only a safe subset is available. An unrelated product failure alone need not block a restored resource. On uncertainty, report residue, evidence, owner or ownership gap and the next safe action. Keep dependent use blocked, even if the worker has ended or product checks passed. Handing off recovery does not authorize ordinary reuse. Continue independent work.

## Check the evidence

Reuse scenario formats, setup, launch, input and raw capture. QA independently derives the expected cases, observations and tolerances from the governing source before the run. Compare each actual response with that expectation. Match the receipt to this assignment, trial, candidate, case IDs, values, counts and terminal status. Leave conflicts open for the independent checker. For manual success retain expected and observed results, source location, reviewer and version. The coordinator records the independent finding without performing the check. A receipt cannot establish intended coverage or interpret free text.

For automated claims, match the paths actually checked, snapshot and active configuration to the change, including conditional code. A clean exit alone cannot establish coverage. Distinguish out-of-scope inputs from missing required checks. Separate warnings and [tool failures](#recover-a-failed-check) from verified defects.

Bind inputs, phase, subject, expected effect and actual result to each required target. Set route purpose before looking at outcomes. A matching total cannot prove an intermediate interaction or that a visible effect ended. Assert observable behavior independently of private diagnostics. Verify that the caller rejects a known mismatch. If it reads only the exit status, a printed failure with status zero is insufficient. A peak in one phase cannot prove another. Absence throughout an interval needs continuous evidence or an equivalent guarantee.

For a disputed property, compare matched states at the point the user experiences the result. Measure the property directly where possible. If the cause is unclear, vary one factor in an isolated control when feasible and authorized. Trace the first divergence through the consumer. A difference inside a component matters only if it affects the claimed outcome.

Challenge new or changed comparisons offline on copies where possible with good, wrong and missing observations. For critical or recurring defects, or when a check passes too easily, look for a plausible violation that preserves the usual success signal. Prefer an existing failing case. Verify that the check rejects it for the intended reason and accepts the corresponding good case. Keep synthetic faults off the candidate. A verified mismatch fails. Missing, stale, contradictory or ambiguous evidence cannot pass. The assigned independent checker inspects primary evidence. Use another measurement if a shared error could fool both. Resolve observer conflicts before attributing defects. Preserve unaffected comparisons.

Keep unrelated scenarios independently runnable when one assertion fails. If an expected value is disputed, compare its setup with the actual prior state and derive the result from the source rule. For a faulty observer, [recover the check](#recover-a-failed-check). Keep confirmed product defects open until verified.

## Recover a failed check

A failed calibration cannot validate the affected observation or suppress independent findings. Stop scaling a failed method. Reuse raw evidence first. After two failed qualifications of the same claim across workers or probes, return the gap and cheapest discriminating alternative to the decision owner before spending more. Retry only on a changed premise. Preserve the criterion unless explicitly revised by its authorized owner. Recovery still applies.

Locate the first divergence before assigning a product fix. Compare the [actual trigger](#verify-the-trigger), input delivery and routing, raw product response, resulting state and effect at the consumer with the observer’s report. Use the same attempt when possible. Vary one suspected factor against a nearby control. Check whether the observer could detect the effect. Separate a wrong expectation, missed input or broken observer from a verified product failure. They can coexist. Route each by its cause.

- A verified product mismatch follows the existing repair route.
- Operators may fix their isolated probes within scope. Route shared tooling via the assigning lead to the engineering coordinator. Check-only work grants no product edits.
- Missing access, capability or evidence leaves the specific claim open. Seek another authorized observation or report the gap to the assignment owner. Keep independent findings and checks moving.

Record the corrected observer version and [qualify it](#check-the-evidence). For an external observer fix, retest the same product version and reopen claims that relied on the faulty observation. Preserve unaffected evidence and any required full runs. If the delivered tree changed, identify the new candidate and [recheck affected claims](#recheck-a-repair). QA owns independent acceptance.

Record the input, last confirmed event and first divergence. A timeout proves neither failure nor termination. Confirm ownership and quiescence before reuse. An aborted run is diagnostic only. Apply the [recovery plan](#plan-recovery) and [verify restoration](#restore-the-environment).

Before retrying, identify what changed or what the next attempt distinguishes. Test readiness, bindings and the observer on the smallest reproduction. Preserve the criterion and tolerance. Do not extend waits just to pass. Resume the missing path and invalidated checks. Follow the [repair procedure](../SKILL.md#persist-through-recoverable-failures) for recurrence or regression.

## Report coverage

Use the existing evidence note. For each consequential claim distinguish what was observed, whether it met the criterion, and what remains required for delivery. Bind evidence to the actual version, method, state, environment and observer. With multiple criteria per row, report **observed** and **fully accepted** counts separately. Keep confirmed defects, missing observations and explicit exclusions distinct. A proxy covers only the property it exercises. A missing required platform stays `not_run` even if every row has a screenshot. Do not inflate counts with retries or mark an entire row failed for a missing observation alone.

### Keep evidence compact

Compare bulk results at the source with the required precision. Preserve per-case identity, coverage, terminal status, exceptions and a way to reproduce each case. Prefer exact comparisons in memory to printing every value when the required observations remain available. Never infer coverage from a digest or a success count alone. Use disposable outputs for control runs. Check the actual write destinations first and recheck the published evidence after the last control.

Where retention rules allow, store byte-identical artifacts once with an immutable reference per observation. Preserve each version, attempt, input, phase and outcome separately. Keep required originals available through review, repairs and any longer retention period. Do not delete prior evidence, merge merely similar frames or skip a required capture because its output may match.

### Return measurements

Include the decisive result in the message to the recipient. Give the original [assignment and attempt](#deliver-a-result), candidate, check or path, condition, expected and actual values, exceptions, impact, remaining coverage, next action and primary evidence locator. Include the starting point, range, units and denominator when they affect interpretation. Report [resource readiness](#release-a-resource) separately in the same return.

Use [compact evidence](#keep-evidence-compact). Check the full required set, including gaps, duplicates and mixed versions where relevant. Keep raw evidence accessible there. Include the counts inline. Distinguish records from required items. Count an item as accepted only if it meets every criterion, including required uniqueness. Reconcile totals against the distinct affected items. Give exception IDs, or link directly to their list if it is large. Forward the relevant facts with the next assignment, without prescribing the independent verdict. Coordinators use the result once. Route conflicting or incomplete evidence to its owner. Preserve mandatory source readings, independent checks and full runs.

## Recheck a repair

Recreate the original conditions and [actual trigger](#verify-the-trigger). Check the changed property directly. Replace an observation that passes both versions. Include prior failures, new or changed tests, affected direct and transitive consumers, the first dependent action and mandatory repetitions. For observer changes validate the comparison and reopen claims that relied on it.

Narrow an intermediate retest only with a demonstrated impact boundary and equivalent inputs and conditions for omitted claims. Account for shared logic, configuration, file membership and metadata, dynamic inputs, tools and environment. A path name, empty map or missing read trace cannot prove isolation. Run the full relevant suite if impact is uncertain or proving locality costs as much as running it. State remaining coverage after a partial pass.

## Reconcile remaining checks

Recheck accepted inputs and their direct and transitive consumers on the integrated candidate, including after repair or reassignment. Verify actual membership, additions, removals, effective configuration and test changes against the agreed boundary. A completed queue says nothing about later drift. Reopen only affected claims and any unresolved dependencies. Do not silently restore a shared file to an earlier version.

QA Lead or the assigning owner reconciles required observations with evidence on the candidate. Separate confirmed defects, run failures, gaps and invalidated results. Include negative cases and matched inputs across consumers. Apply the [repair rules](#recheck-a-repair).

For each final candidate run the complete mandatory set in a clean environment from the prescribed entry. Use fresh processes where supported and verified clean state for constrained runtimes. Preserve required live transitions. Never filter this set by prior results. Count an existing compliant final run once on the same unchanged candidate and assignment. Preserve fresh independent integrated acceptance and separate architecture review where required.

Schedule remaining intrusive checks before [normal re-entry](#restore-the-environment). Restore after every run. Reopen affected proof after later interventions. One final run can prove both acceptance and restoration if it meets both sets of requirements.

### Estimate remaining work

When asked for timing, use outstanding checks and actual resource availability. Count serialized setup, execution, recovery and closing checks. Overlap only genuinely independent branches and estimate the longest dependent path. State assumptions, unknown waits and what could invalidate the estimate. If the duration is unknown, name the dependency instead of extrapolating from a completion percentage.

## Coordinate the work

Keep one sender per attempt and one current-session owner per mutable resource. An operator returns observations, version and [resource disposition](#release-a-resource) together to the designated recipient. A release conveys availability only. It never authorizes a repair. Do not wake an engineer just to acknowledge a release. The designated lead issues the next assignment, combining permission and resource transfer once. Keep the [repair route](../../gamedev-qa-lead/references/repair.md#select-one-sender) even when another participant is ready to act.

For repeats assign setup, cases, stop conditions, cleanup and recipient together. Keep the operator through compatible runs. Use local completion signals and one return per batch. Do not route each status or sample through a model. Interrupt for safety, authority, changed scope or a decision. Preserve independence and resource checks.

When two sides compare the same batch, send the result to the decision owner after independent review. Do not have both sides wait for each other’s acknowledgement. Send the exact unresolved claim and evidence location to its owner. No wake solely for status.

Keep leads and eligible repair owners. Between completed independent batches consider a fresh specialist if verified re-entry costs less than carrying unrelated context. Require released resources, reproducible steps, evidence, exceptions and open obligations. Never rotate mid-attempt, reset retries or manufacture independence.

Keep the detail with the worker. Reference existing primary data by version, digest and location. For long records report only decisive fields and event positions. Avoid retaining decompressed or re-indented duplicates. Leads coordinate routine returns directly. Send the root only a requested observation, decision, cross-boundary blocker, required gate or consolidated result. One owner updates the shared note on material changes, linking evidence instead of transcribing traffic. Preserve explicit user updates and hand off changed instructions at the next safe boundary. Continue independent work.

### Deliver a result

Verify the role and handle in this root. Preserve requested names. For each assignment and resumption specify who needs the result, the next authorized action and how to deliver it. Parentage never changes on resumption. A final reply alone reaches only the parent. Keep consolidated verdicts with the assigned lead. When delegating, state whether the recipient will wait or must resume. Never infer availability from an earlier message.

- For a parent committed to waiting, use the final reply once. For information only to another active recipient use direct messaging (`collaboration.send_message` in Codex).
- When the recipient must act and may be idle, use one wake-capable dispatch (`collaboration.followup_task` for an eligible handle, even if still active). This includes leads and parents that can end their turn. Give the result or locator, attempt, version, resource status and next authorized action. A passive message cannot restart an idle owner. Do not duplicate the assignment in the final reply.
- Keep the root reachable for its own decisions. It cannot be resumed by that dispatch. A lead committed to waiting must stay available until the result arrives or the sender has the replacement route. For relay delivery the sender must have the relay address and the active relay must accept the handoff first. If uncertain, keep the original route active. Never wake anyone just to acknowledge a release.

On rejection reconcile the local roster once. For confirmed non-delivery retry only the transfer to the verified owner or relay. If capacity depends on the sender freeing its own slot, pass the result and pending action to one active coordinator and end the turn. That coordinator resumes the owner upon release. Without a viable route report the blocker. For uncertain delivery [recover the attempt](#recover-a-missing-result) before any resend.

Match the original assignment carried by the observation itself to current authority, owner, candidate and attempt, including run, task, generation and trial where issued. Preserve those identifiers through relays. Reject relabeled or revoked results even for identical bytes. Consume a matching result once. Keep distinct updates such as a failure and later cleanup. Reconcile conflicts with the current owner. Late copies cannot restart work.

### Before waiting

Supply available inputs. Identify the missing result, a live producer and the path back to you. Never wait on each other or on a final reply addressed elsewhere. Use an expected return event or meaningful deadline when available. Within that window, leave the producer alone unless there is a separate failure signal. A tool timeout alone warrants no polling, list refresh, restart or duplicate work. For a live external operation retain its ID and observe readiness or the relevant deadline.

### Recover a missing result

Reconcile the affected attempt once if dispatch or delivery failed or is uncertain, the return path is missing, or completion arrives without the result. A worker ending without a required handoff, or an inactive recipient still owing an action, warrants this check. Silence or a gap in command logs alone proves neither. Check the existing handoff, owner record or current team's completion for that worker. Keep independent work moving. Match owner, assignment, attempt, version and observation. Account for [resource readiness](#release-a-resource) separately.

- **Still running:** keep the owner and restore the return path if needed. Let the work finish without repeated status checks.
- **Already completed:** recover the original receipt and check current applicability. For a matching result request only missing delivery through its owner or authorized relay. Do not rerun it.
- **Stale or incomplete:** retain original evidence with its limits. For a revoked attempt explicitly recheck under the new assignment. Otherwise request only missing or invalidated checks and any required full run. A status or release cannot pass a check.
- **No reachable producer:** return the precise gap. Keep uncertain resources blocked. For interrupted operations follow [recovery](#plan-recovery) before reassignment. Never substitute another worker to bypass a restriction.

## Close the assignment

Include the applicable release or explicit block in the last substantive result. End the turn when no assigned work remains. Persistent responsibility does not require waiting for a parent's reply or future work. Before reporting delivery, reconcile open IDs and owners against results, including unfinished writes, checks and temporary resources. Before ending a turn with a pending dependency, secure the [return route](#deliver-a-result). Retain ownership until an authorized transfer. Otherwise return the findings and end the turn. For a missing release, reconcile process, version and [recovery evidence](#plan-recovery). Request only the missing fact and keep uncertain use blocked. Leave a job running only with an authorized successor and a named completion condition. Report partial outcomes explicitly. Do not wait for a second acknowledgement of a known result.
