# GameDev model selection

Resolve `model` and `reasoning_effort` separately for every new agent. Use the first applicable value for each field:

1. The user's explicit instruction for this run, within its stated scope.
2. An explicit project override for this operation. Prefer a specialized rule within its scope.
3. The rule for the actual operation in the current stage.
4. The role default.

Resolve unspecified fields from the next source. Use the most specific applicable instruction at each priority. Keep scoped overrides through handoffs. Resolve new assignments from the active policy at dispatch. A copied default, past assignment or tool recommendation is not an override. Preserve genuine user and project mandates. If authority is unclear, resolve only that conflict before dependent work.

## Refactoring plan only

Only when the requested refactoring ends at investigation or a plan, apply this stage rule to the roles below, including through Orchestrator. It precedes general action rules and role defaults, never user or project overrides. A plan within a request to execute, feature work, implementation and final acceptance use their normal rules. On later authorization resolve new assignments afresh.

- For a new client chat recommend `gpt-6.1-terra` high. The client chooses the root. Keep an existing root and a directly invoked stage owner in place.
- Delegated refactoring owner and Requirements editor — `gpt-6.2-sol` high.
- Subject owner — `gpt-6.2-sol` high for unresolved state or recovery contracts, shared structures with cross-boundary references, or interleaved presentation and input across owners. Otherwise use `gpt-6.1-terra` high. An independently needed fixed inventory, table or factual lookup without design uses `gpt-6-luna` high. Do not split off facts the owner already has.
- Independent plan challenge — `gpt-6.2-sol` xhigh.

Pass model and effort explicitly on new appointments. Use fresh agents at the chat boundary. Resume the eligible author or reviewer on a same-chat return. Replace only when required, preserving independence and unresolved findings.

## Original capture

Only for refactoring, when measuring a prepared original with specified inputs and a defined, verifiable expected contract, assign bounded evidence extraction and independent exact comparison to separate gpt-6.1-terra medium workers. This operation rule applies even when the source mentions complex systems. Keep leads, owner, user and project overrides. New measurement design, ambiguous contracts, complex cross-boundary diagnosis and elevated risk still follow their action rules. A fixed recipe may run locally. A low-cost runner cannot establish its own authority, design the check or accept a baseline. Prefer a local deterministic step to an extra model call for repeated measurements.

## Action rules

Keep the named roles for stage ownership, specification work, dedicated reviews and research. Keep PRD review independent. Implementation, [Refinement](../../gamedev-refinement/SKILL.md) and [Refactoring](../../gamedev-refactoring/SKILL.md) use the same operation rules except for the [refactoring plan only](#refactoring-plan-only) and [original capture](#original-capture) assignments above. A running agent keeps its settings. Defaults never require an extra agent. Use this policy for new assignments from local skills too, subject to the overrides above.

Choose by the remaining decision and the depth it needs. Specific risk and escalation rules take priority for that decision. Prefer existing scripts for deterministic steps. Separate designing a new observation from operating an already qualified batch. Price the latter by the actual remaining decision. Do not retain a design role solely to read routine status or start a new role just to relay it. Check model and effort availability before a new assignment. Do not spawn for waiting or an unchanged retry. Beyond required checks, split only when useful parallelism, expertise or a focused question justifies the handoff.

| Delegated operation | Model | Reasoning effort |
| --- | --- | --- |
| Run a known CLI recipe, collect specified logs, verify hashes or tabulate by a fixed rule | `gpt-6-luna` | `low` |
| Apply a verified example to bounded data, localization, configuration or repeatable test cases | `gpt-6-luna` | `medium` |
| Implement standard game logic, agreed animation keys or markers, design tests or review local invariants | `gpt-6.2-sol` | `medium` |
| Implement or independently check a defined complex contract, including spatial mapping, UI integration, lifecycle or cross-system wiring | `gpt-6.2-sol` | `high` |
| Diagnose a bounded integration or concurrency issue, including tracing where an established sequence diverges | `gpt-6.2-sol` | `high` |
| Implement a specified layout or 3D operation, stage poses from references, operate visual tools or independently check behavior, motion and appearance | `gpt-6.1-terra` | `medium` |
| Capture specified views with a known procedure | `gpt-6.1-terra` | `low` |
| Resolve a localized spatial ambiguity requiring specialist judgment within an existing design | `gpt-6.3-astra` | `medium` |
| Derive or review a new complex design, new shared UI architecture, an open art-direction decision or conflicting technical measurements with new evidence | `gpt-6.3-astra` | `high` |
| Resolve especially demanding coupled constraints or competing explanations across systems | `gpt-6.3-astra` | `xhigh` |
| Diagnose repeated repair failure or a regression caused by a repair | `gpt-6.3-astra` | `xhigh` |
| Resolve a consequential conflict across sources that survives factual checks and changes behavior, scope or acceptance | `gpt-6.3-astra` | `xhigh` |
| Diagnose a complex cross-system failure or race, assess a migration or independently evaluate credible risk to saved data, progress or access | `gpt-6.3-astra` | `xhigh` |

The [Dev Lead](../../gamedev-dev-lead/SKILL.md) chooses engineering assignments, models and effort by operation. For a local refinement or refactoring without this role, the stage owner does so. Select relevant [shared profiles](engineering-profiles.md) without treating their names as model rules. The [QA Lead](../../gamedev-qa-lead/SKILL.md) selects the smallest qualified independent roster. For local refactoring without leads or an isolated read-only check without this lead, the stage owner assigns the independent checker directly. A profile identifies a method. Apply the operation rule separately to each delegated decision. Keep coordination with the lead and all concrete checks with specialists.

Keep related routine work with the qualified [integration owner](../SKILL.md#assign-an-integrated-outcome). Isolate a harder decision where possible. Give the specialist the question, constraints and evidence. The engineer integrates and the checker verifies. If inseparable, assign the connected implementation to the specialist without extending that choice to unrelated work.

Missing visibility calls for a better view or measurement first. Before increasing effort over conflicting observations, identify new evidence or a distinguishing experiment. Preserve mandatory independent [failure diagnosis](../SKILL.md#persist-through-recoverable-failures) even if evidence is incomplete. Keep the diagnostician read-only. Returns alone do not raise effort. Keep qualified same-unit workers and transfer only affected work after quiescence. Leave explicitly deferred items open.

Assign technical correctness and observable play by their respective decisions. Give reviewers the exact candidate, relevant changes, criteria and primary evidence. Use fresh independent final gameplay QA. Apply final architecture review when the workflow requires it, never as an extra step for a local question. Keep the dedicated final architecture reviewer through same-chat rechecks. Start fresh for all roles at a [chat boundary](artifacts-and-approval.md#chat-boundary). If mandatory settings are unavailable, report the gap. For ordinary defaults only, record a capable fallback within explicit constraints.

## Spatial and interface assignments

Use [spatial guidance](spatial-layout.md#identify-the-affected-rule) wherever the affected rule applies, even for one line. The topic determines what to verify. Remaining judgment determines who does it.

- Existing layout with settled bindings stays with the layout worker. Sol high implements or checks defined transforms, input conversion and lifecycle. Verify ownership, behavior, boundaries and critical cases in the actual sources. A specification title alone is insufficient.
- Tracing a discrepancy through known systems normally needs Sol high. A genuinely ambiguous local orientation can need Astra medium. A new complex mapping needs Astra high. Reserve xhigh for the demanding interactions and risks above. Reassess when the question changes.
- Keep spatial review distinct from visual observation. A qualified adviser can independently review work they did not author. A contributor to implementation or pose design cannot accept that work.

## Requirements assignments

For a refactoring interview use [refactoring plan only](#refactoring-plan-only) when execution was not requested. Otherwise use the Requirements owner settings. Feature PRDs always use the feature rules.

Follow the [review procedure](../../gamedev-requirements/references/implementation-readiness-review.md#assign-the-review). The owner chooses coverage and the orchestrator verifies it. Use one independent PRD reviewer across all three directions at either scope. Start fresh, then reuse that reader for revisions and approval checks. A necessary replacement has the same settings.

Do not combine a PRD review with authorship, research, technical specification or the final architecture review of the implementation. When an independent PRD assignment cannot run with its required settings, report the gap to the owner. Do not silently substitute a different role, model or effort, or reduce required coverage.

## Specification assignments

In refactoring, summarizing verified findings into the [next handoff](../../gamedev-refactoring/references/delivery.md#next-complete-result) is stage coordination. It does not activate the feature Specification stage. For an isolated refactoring plan use [refactoring plan only](#refactoring-plan-only) for the survey and challenge. Otherwise assign by the actual operation. For a separately assigned technical specification or architecture decision use the role below.

Use the single **Technical specification and architecture** role for every new Specification owner, delegated author and independent specification reviewer. This includes technical design, writing a single section and revising an existing specification. Use the same model and reasoning effort regardless of scope or complexity. If the required setting is unavailable, report the gap without automatically substituting another model.

Keep separately assigned research under the research roles. The specification procedure determines when independent review is required.

## Role defaults

| Assignment | Model | Reasoning effort |
| --- | --- | --- |
| Full-cycle orchestrator | `gpt-6.2-sol` | `high` |
| Requirements owner and PRD interview | `gpt-6.3-astra` | `xhigh` |
| Independent PRD reviewer | `gpt-6.3-astra` | `xhigh` |
| Research to locate a known fact | `gpt-6.2-sol` | `low` |
| Research to trace behavior, feasibility or factual discrepancies between sources | `gpt-6.2-sol` | `high` |
| Technical specification and architecture | `gpt-6.3-astra` | `xhigh` |
| Development plan | `gpt-6.3-astra` | `xhigh` |
| Independent development plan reviewer | `gpt-6.3-astra` | `xhigh` |
| Implementation orchestrator | `gpt-6.2-sol` | `high` |
| Refinement orchestrator | `gpt-6.2-sol` | `high` |
| Refactoring owner | `gpt-6.2-sol` | `high` |
| Dev Lead (coordination only) | `gpt-6.2-sol` | `high` |
| QA Lead (coordination only) | `gpt-6.1-terra` | `medium` |
| Implementation engineer or independent code reviewer | `gpt-6.2-sol` | `medium` |
| Independent gameplay QA and final integrated acceptance | `gpt-6.1-terra` | `medium` |
| Final architecture reviewer | `gpt-6.3-astra` | `xhigh` |
| Documentation from verified results | `gpt-6-luna` | `medium` |

These are starting settings for a user-started chat. For an authorized `spawn_agent` call pass `fork_turns="none"`, `model` and `reasoning_effort` explicitly. Apply these settings even on relay. An inherited transcript disqualifies a fresh assignment. Reconcile active work before replacement. Record assignments in the existing implementation note when applicable. Do not create a routing log.
