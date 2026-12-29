# Current artifacts, authority and handoffs

Read this reference to locate the project and artifacts, consume an approved source, record approval or hand off work. Apply the [chat boundary](#chat-boundary) to all stages. Bounded workers use the project and artifact locators relevant to their assignment.

## Resolve the real inputs

Identify the game project, its actual checkout or workspace, and the feature before choosing inputs or writing. Use the request, attached workspace and prior handoff as leads. Verify the root against project instructions and relevant engine or project files. Check the active revision and relevant local changes where version control applies. If several checkouts exist, use the one assigned to the work and verify where artifact paths resolve. Preserve existing user work.

Group known independent reads or queries in one call when they share permissions and scope. Preserve each result and failure, even if the last operation succeeds. Wait for any result that determines the next input or its authority. Fetch only missing details on follow-up.

Use explicit paths and recent handoffs as search leads. Follow repository documentation conventions, feature indexes, links between artifacts, approval records and existing evidence. When a path is missing, search the intended project by feature name, task ID, document title or known obligation. Open plausible candidates. Compare their scope, source links and approval records to identify the canonical PRD, specification and plan for this feature. A matching filename or newer modification time alone does not identify the current artifact. Ask for the smallest clarification only after the available evidence leaves material ambiguity. Show the relevant checkout or candidate paths and what distinguishes them. If an input is absent or stale, identify the missing artifact or binding and the responsible stage.

Use the dedicated feature directory established by Requirements for new specification and plan files unless the project or user specifies a different destination for that artifact. If the handoff omits the folder, resolve it from the located PRD and feature docs. For a legacy feature without a dedicated directory, follow the project's document convention. An authorized sibling of the verified input is a fallback when the destination is unambiguous. Reuse any existing canonical artifact in place, including a current draft when resuming work. Preserve paths, IDs, revision conventions and accepted decision sources. Do not create a duplicate artifact or infer approval from its location.

Read current complete obligations, relevant source sections and actual decisions. An ID inventory or summary helps retrieval but does not replace criterion text. Keep proposals, implementation observations and engineering choices separate from product authority. Stable source file/heading pointers can carry traceability where IDs are absent.

Record the canonical path and exact current SHA-256 of each artifact and file that supplies its approval basis. Distinguish those inputs from evidence of current project behavior. For inspected code, settings or examples that are only evidence, record the relevant locator and observed revision or local state. Recheck affected assumptions when that evidence changes. A planned implementation edit does not by itself invalidate the PRD. Include a revision if one actually exists. For mutable design boards, conversations and other non-file evidence, record a stable locator, inspected section or state, available version and limits. Hash an authorized snapshot when one exists. A URL or summary hash is not a content hash. Preserve all required approval bindings for the actual artifacts. Hash real bytes with an available trusted tool, for example `Get-FileHash -Algorithm SHA256 -LiteralPath <path>` or Python `hashlib.sha256(Path(path).read_bytes()).hexdigest()`. Normalize digest case for comparison. Do not guess a hash from text or put an artifact's own hash inside its approved bytes.

For affected paths, locate the checkout's applicable instruction chain
(`AGENTS.md` or a project equivalent), including nested rules and linked
guidance. Read only the relevant architecture, conventions and checks.
Include the applicable rule/source locators and their concrete constraints
in stage and worker handoffs. Recheck the applicable rules when the affected
paths or checkout change. Apply [project fit](architecture-review.md#fit-the-current-project) at each relevant decision, including local fixes. Pass the established owner, real example, usable integration route and any reason a new mechanism is necessary. A prior handoff is a lead to verify against the active project.

## Actual decisions and approval

Bound discretion to the current session, assigned task, actor and operation. A new task in the same chat or another chat on the same project does not inherit permission to make new choices. Prior approved obligations and decisions still apply within their original scope. Preserve the active assignment through same-chat context recovery only. A newly authorized continuation uses the verified existing decisions and only the authority applicable to that continuation.

In Requirements, include clear, traceable in-scope proposals from supplied materials for first adoption with the complete reviewed PRD. Identify the new scope and its sources at presentation. The approver must have authority to accept that scope, including the first adoption of any proposals. A technical or document-only delegation cannot supply a missing product decision. The approver decides on the exact whole version. Record that scope outside the frozen bytes. Until actual approval, such proposals cannot authorize downstream work. If the project distinguishes draft and approved states inside a document, prepare the exact candidate before approval and follow its version convention. No unapproved rewrite after the decision. A product conflict, material omission or choice beyond the approver's authority stays open.

Decision authority and approval authority are distinct. Direct user confirmation supplies only the content actually confirmed. An explicit delegation supplies only its stated decisions or approval powers, within its target and limits. Preserve the original authorization statement or trusted locator and the actual actor; never label an agent decision as a direct user decision. Silence, permission to continue, upstream readiness, a worker's success and an `approved` label alone do not approve a document.

The approving actor reads the complete current artifact and actually decides on those exact bytes. Direct user approval binds the concrete document/SHA presented to the user. A delegated actor may make and record the real approval when its existing authority covers that artifact; another routine technical approval chain is unnecessary. Permission to approve is not itself the decision. An independent reader checks meaning and sufficiency; a favorable review is approval only if that reader also has actual approval authority and exercises it explicitly.

In an explicitly invoked [GameDev Orchestrator](../../gamedev-orchestrator/SKILL.md) cycle, Requirements always works through the current scope with the user, including an existing PRD. The user must actually approve the complete current PRD before Specification, Planning, product edits or runtime work; this final Requirements approval is never delegated in that mode. The invocation and human PRD checkpoint authorize subsequent technical stages and their approval within those approved obligations and existing execution permissions, unless the user reserved an additional checkpoint. A qualified stage owner or reviewer may then exercise technical approval after reading the complete current artifact and satisfying its stage's independent reading requirements. Draft completion, a favorable review or this authority alone never supplies the actual approval. Material product amendments return to Requirements and the user for the needed current PRD revision and approval.

A new full-cycle invocation may reuse prior direct human approval only after Requirements reconciliation finds no new meaning or unresolved choice and the current user explicitly confirms that this exact unchanged PRD remains the requirements for this cycle. An old record alone is insufficient. Resuming that same confirmed cycle after compaction/restart preserves its checkpoint while current source/approval bindings remain valid; recovery does not itself require another interview or approval.

Keep the decision in the project's existing durable handoff/evidence record. If none exists, one small sibling `<artifact-name>.approval.md` is sufficient. Reuse a matching record rather than generating competing approvals. Preserve these retrievable facts in ordinary prose or a compact table:

- Project/feature, canonical approved artifact path and exact SHA-256; revision when applicable.
- Canonical consumed source paths/versions/hashes, relevant decision locators and actual approval scope.
- Real approving actor and explicit decision on that artifact/SHA.
- Original direct or delegated authority, with its statement/locator, limits and applicable conditions.

Record this only after an actual decision; a placeholder or recommended approval is not a record of consent. Creating the record does not change the frozen document. A conversation approval may be preserved with its actual quote/locator and the exact document/SHA shown there. Existing project records with these facts remain valid without a special heading or serialization.

## Consume and change sources truthfully

The consuming stage reads the explicitly identified approval and authority source, compares artifact/source hashes with current bytes and confirms the actor's actual decision and limits. Conflicting claims require reconciliation. Readiness describes this verified condition; it creates no authority or state by itself.

A changed artifact no longer has approval from its previous exact-byte record. Preserve the old record as history, assess the affected obligations and obtain applicable approval of the current content. If an approved input changed, return its concrete drift to the owning stage, assess affected downstream work and bind current inputs before declaring downstream readiness. Do not rewrite approved product sources to accommodate a convenient implementation. An unrelated technical note or local tool repair does not change product authority or automatically restart upstream stages.

In PRD, specification and plan describe responsibilities, independence and constraints. Leave agent models and effort to [dispatch](agent-model-policy.md#action-rules) unless the user explicitly requires a pin. Retain the actual actor in approval and execution history. A routing update alone does not rewrite approved files or invalidate evidence. Resolve genuine product, permission or mandate changes with their owner. Continue unrelated work.

## Chat boundary

Check the current root conversation before any assignment, resumption or write. This rule takes precedence over all role continuity rules, including architecture review. A subagent in the same root tree or recovery after compaction is still in the same chat. A new root, including a fork, starts with fresh context and fresh agents for **every** role. Handle names can repeat. Never resolve a previous chat's handles, wake its workers, ask for access to them or relay through their parent. Treat an unverified handle as unavailable.

Use the current request and scoped project evidence. Start from the approved sources, actual checkout, baseline and candidate, changes in progress, decisions, known exceptions, open IDs, attempt counts, evidence limits and resource state. Read only the relevant material plus any required full source. Do not fetch a prior conversation by default. A specific request to consult it permits bounded reading only. Missing history alone is not a blocker. If a necessary fact cannot be recovered, ask only for that fact or decision and continue independent work.

Before resuming ordinary work, verify the current owner, revision, active reservations, local changes and stopped writes and jobs. Preserve unrelated work. If the owner is active or the release is uncertain, do not claim the resource for ordinary use. For interrupted work use the limited [recovery procedure](verification-scope.md#plan-recovery) before ordinary transfer. Use an existing atomic ownership check or a single authorized handoff writer. If competing writers cannot be excluded, keep the affected write pending. Update the existing handoff for just the transferred items and bind assignments to the current root and ownership revision. Recheck before writing or retrying. Stale authority never revives when an address is reused.

## Carry forward authority

On a material change, update the existing handoff once. Keep the current target, eligible owners, open obligations and who owes the next result to whom. Pass the decision to affected leads and workers at the next safe boundary, before dependent action. State who changed which permission, for which operation and version, and what remains restricted. Releasing a resource confirms only its readiness for the stated use. A change to one item grants nothing on another.

After a topic switch or compaction in this root, reconcile that state with the current request before dependent action. Keep eligible leads and same-task owners, respect fresh-role requirements and leave completed work closed. Resolve only the missing authority with its owner. Do not revive transferred rights or reuse handles across the [chat boundary](#chat-boundary).

## Short stage handoff

Select [engineering](tech/engineer.md), [QA](tech/qa.md) or [review](tech/review.md) links by current operation and consumer. Pass only relevant links. Combine profiles when needed. Reference equivalent project rules once and retain uncovered constraints. Reselect when the task, path or runtime changes. Without a match, follow common and project rules.

Return the stage's `PRD_READY`, `SPEC_READY` or `PLAN_READY`, checkout, feature directory/ID, canonical artifact and bound source identities, approval actor/locator, limits, evidence, remaining gaps and next action.

Even a short assignment must stand alone. For delegated work include the applicable role entry point, then identify who can act, who needs the result and [how it reaches them](verification-scope.md#deliver-a-result), including after a change of sender. Name the source to start from and the observable check that proves success. Explain the goal, why it matters and what must stay intact. Include relevant criteria, the candidate or preparation fixture as applicable, permitted paths, open findings and direct source links. Locators are starting points. Workers can follow any relevant dependency within scope. Preserve required full readings. Put the decisive [measurements](verification-scope.md#return-measurements) in the handoff itself. Link the full record. No extra form or state file.

A standalone stage stops after this result. Opening a document, receiving readiness or suggesting a next action does not authorize that stage. An explicitly invoked [GameDev Orchestrator](../../gamedev-orchestrator/SKILL.md) parent may consume each actual handoff and delegate the next authorized stage in the same root chat under its human PRD checkpoint and bounded technical delegation. GameDev Implementation does not activate upstream stages. Bounded research/review/correction tasks perform their supplied task and return, without restarting a whole stage.

Before a writer handoff, finish pending mutations and make current ownership/quiescence clear. A replacement reconciles sources, files, useful evidence and real owner/process state before resuming; it does not blindly replay an old next action. Keep brief current notes at the project's existing evidence location when recovery actually needs them. User-owned runtime sessions and unrelated projects remain outside the handoff.
