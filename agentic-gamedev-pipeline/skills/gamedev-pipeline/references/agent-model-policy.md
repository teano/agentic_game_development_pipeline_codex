# GameDev model selection

Resolve `model` and `reasoning_effort` separately for every new agent. Use the first applicable value for each field:

1. The user's explicit instruction for this run, within its stated scope.
2. An applicable project instruction, such as `AGENTS.md`.
3. The rule for the actual operation in the current stage.
4. The role default.

A model-only override leaves effort to the next matching rule. Apply the most specific instruction within one source. A stage owner who delegates a task keeps the owner's settings. Pass applicable overrides and their scope to the next owner.

## Action rules

Refinement uses the same operation rules and final architecture reviewer as Implementation. The primary chat agent is the refinement orchestrator. A new chat is recommended to start at the role default below; an existing chat retains its actual model and effort.

At every stage the coordinator chooses a worker for the outcome, the judgement it needs and the consequence of a mistake. Keep related routine steps with the current worker. Use an available script for deterministic operations. Apply the operation settings below to delegated work throughout the cycle. Stage ownership, specification work and dedicated reviews use the role table.

| Delegated operation | Model | Reasoning effort |
| --- | --- | --- |
| Run a known CLI build or test recipe, collect specified logs, verify hashes or tabulate results with a fixed rule | `gpt-6-luna` | `low` |
| Apply a verified example to bounded data, localization, configuration or repeatable test cases | `gpt-6-luna` | `medium` |
| Implement game logic against a defined contract, design its tests, or independently review code and invariants | `gpt-6.2-sol` | `medium` |
| Design, compute, implement or independently review spatial mapping or shared UI architecture | `gpt-6.3-astra` | `xhigh` |
| Diagnose repeated repair failure or a regression caused by a repair | `gpt-6.3-astra` | `xhigh` |
| Implement UI integration against an established design, including state and lifecycle wiring | `gpt-6.2-sol` | `high` |
| Implement a specified layout or 3D operation, operate the editor or browser, or check observable behavior and visual fidelity against a reference | `gpt-6.1-terra` | `medium` |
| Capture specified views through the editor or UI with a known procedure | `gpt-6.1-terra` | `low` |
| Diagnose a bounded integration or concurrency issue with a known owner and no material data risk | `gpt-6.2-sol` | `high` |
| Resolve a consequential conflict across sources that survives factual checks and changes behavior, scope or acceptance | `gpt-6.3-astra` | `xhigh` |
| Diagnose a complex cross-system failure or race, assess a migration or independently evaluate a credible risk to saved data, progress or access | `gpt-6.3-astra` | `xhigh` |
| Resolve an open art-direction decision or another specialist design question outside the higher-risk cases above | `gpt-6.3-astra` | `high` |

Use the [spatial and interface rules](#spatial-and-interface-assignments) for affected assignments. Use Sol for other implementation briefs that follow an approved technical design. For an open visual decision use the specialist rule above. Provide the expected outcome, boundaries, relevant primary sources and criteria. For a specialist assessment or final architecture review, provide the specific question, exact candidate, relevant diff and primary evidence. The coordinator assigns any missing reproduction, measurement or capture to the appropriate worker and sends the evidence back to the reviewer.

For mixed work, apply the spatial and escalation triggers first. For the remaining operations route by the decision that determines success. A specified HUD on an existing layout with finished bindings can stay with one Terra worker. A Sol engineer implements an agreed state contract and its tests. For combined review and QA, choose Sol when the decisive question is correctness of code or data, or Terra when it is the observed player flow. Final acceptance of a defined playable flow uses a fresh independent Terra checker; route a materially different risk by the table. Retain all required observations.

For the dedicated final architecture review use its named role below. Generic code-review, visual QA and final gameplay settings do not apply to this assignment. Keep its agent for every recheck. If the required model or effort is unavailable, report the missing review rather than silently substituting a cheaper worker. Honor an explicit user instruction for this role; surface a conflicting constraint before dispatch.

Outside explicit operation and role assignments, reserve `xhigh` for an identified difficult question that warrants more reasoning. Describe the question and why the lower setting is insufficient. If a selected default model is unavailable, use an available model capable of the assignment and record the substitution. Preserve explicit user and project constraints.

Assign stage ownership and independent document review by the role table. Keep project investigation and PRD review separate. An independent plan reader uses the plan review role when a review is needed. A role default does not mandate an extra agent.

A researcher locates evidence, traces ownership and reconciles versions from primary sources. If a complex conflict remains after that work, the Requirements owner can assess it directly or delegate the specific question under the conflict rule. The specialist does not gain product authority. Use the operation settings for bounded checks, reference capture and specified visual work. For image or 3D work, the selected model operates the available tool. The tool controls its own backend.

## Spatial and interface assignments

Classify the operation by [what it changes](spatial-layout.md#identify-the-affected-rule), regardless of file, engine, apparent difficulty or the name of the wider task. Apply the spatial and escalation rows ahead of general implementation, art direction and visual QA. Preserve explicit overrides and the dedicated role rules.

- Use the spatial row for camera or viewport interaction, world fitting, projection, inverse input, shared scaling, physical-to-visual alignment, or motion that couples simulation and display. It covers design, calculations, implementation, repair and independent technical review, including a one-line adjustment to such a rule. New shared UI architecture also uses this row. Do not trade this assignment down on model unavailability. Report the specific missing capability and preserve independent work.
- Keep an ordinary screen on a settled mapping with the layout worker. Use the UI integration row for state, lifecycle and component wiring against an established interface design. Isolated observation of visual fidelity remains a visual check. A fixed measurement procedure may use the routine data row. An independent gameplay check alone cannot certify transformation math. The author cannot sign off their own math. A read-only adviser may check the resulting implementation independently if they did not author it.
- Choose the qualified [integration owner](../SKILL.md#assign-an-integrated-outcome) by the decision that controls the connected result. Keep routine dependent steps with that worker. Split distinct operations with their own required assignments. If a repair changes the spatial rule, explicitly assign that portion to a qualified writer and an independent qualified reviewer. Keep the visual checker for observation. Reuse qualified people within the same unit and preserve independent final acceptance. A running agent cannot change model through a prompt.

## Requirements assignments

Use the [review procedure](../../gamedev-requirements/references/implementation-readiness-review.md#assign-the-review) to decide coverage from the task and project evidence. The owner chooses the route. The orchestrator checks coverage. The same role settings apply at every scope. The `Independent PRD reviewer` assignment covers a single reader, a generalist and each separate reader for player and product, project and integration, data and acceptance, or a fresh final PRD review when called for. Use separate fresh contexts for independent assignments. Reuse an assigned reader for its own corrections.

Do not combine a PRD review with authorship, research, technical specification or the final architecture review of the implementation. When an independent PRD assignment cannot run with its required settings, report the gap to the owner. Do not silently substitute a different role, model or effort, or reduce required coverage.

## Specification assignments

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
| Implementation engineer or independent code reviewer | `gpt-6.2-sol` | `medium` |
| Independent gameplay QA and final integrated acceptance | `gpt-6.1-terra` | `medium` |
| Final architecture reviewer | `gpt-6.3-astra` | `xhigh` |
| Documentation from verified results | `gpt-6-luna` | `medium` |

These are recommended starting settings for a user-started chat. A running owner keeps its actual selection. On an authorized `spawn_agent` call pass `fork_turns="none"`, `model` and `reasoning_effort` as tool arguments. Where the stage already requires an implementation note, record the assignment there at dispatch. Do not create a file just to log routing. Reuse the same author and checker for same-slice repairs within their assigned operations. Add a read-only adviser only for a specific diagnostic or design question; return the actionable result to the original team.
