# Design and review project boundaries

## Fit the current project

Check who owns state, how consumers use it, and what happens on cancellation, failure, re-entry and cleanup. For a major proposed split trace the shared state and one case that should behave differently. Use [targeted challenge](../../gamedev-review/references/survey.md#challenge-a-gap) during refactoring planning. Keep final review independent.

Apply this check to the relevant part of any assigned game, feature, fix or refinement, including changes inside an existing module. Scale the evidence to the change. A verified call site and local rule can settle a small fix.

1. Read the applicable instruction chain, nested path rules and relevant project decisions. Inspect the active configuration or scene and a working example with the same responsibility. Check actual code structure, terminology, data ownership, visual language, components and content workflow as relevant.
2. Follow the normal entry point to the owner of the behavior or state. Verify how a real consumer uses the owner's contract, including relevant lifecycle, configuration, errors and cleanup. Look beyond names. A utility, inactive example, registration or obsolete implementation may not supply the required guarantee. If a game or capability has no such path yet, show how you established that. Follow the available rules and authorized design. Label the proposed path and state how to verify the first real integration. Missing access to an existing project does not establish a new project.
3. Reuse a suitable existing operation, configuration, component or asset. If it covers only part, preserve that path and extend the missing behavior at the intended boundary. Before proposing a new system, state store, service, parallel UI or substitute, identify the specific gap that rules out reuse or extension. Keep a single authoritative owner. Do not copy logic, bypass the supported entry point or adopt an incompatible mechanism just because it has a similar name.
4. For a replacement, follow the active path and other ways to reach the same effect, including old configuration, shortcuts and delayed callbacks. Check what still fires after the requested change. Follow the actual subject through secondary outputs such as statistics and messages. A current selection and a stored progress position may identify different items. For an authoring or test route, check isolation from live records and external effects. Preserve supported consumers, extend the real gap and identify obsolete effects that would violate the new contract. A new component or visible control alone may leave the old path active.
5. Check whether an existing installation, shared identity or persisted record can reach the new path. Read a representative old value under the new meaning. A reused key or position may refer to a different object even if the data loads. Preserve unrelated data. Do not silently authorize a reset, new identity, conversion or loss of access. An unshipped implementation attempt alone does not establish a compatibility obligation. For authored content, follow an edit through storage to its real consumer and preserve unrelated uses of the same original.
6. If ownership, eligibility or identity can change mid-operation, trace an accepted action through that change. Check the original actor, the current holder and every recipient of later effects. Identify which result the current project would produce and whether an explicit rule authorizes it. Keep the product obligation distinct from its eventual mechanism.
7. Follow applicable rules and scoped exceptions. Distinguish an established convention from a rule requiring explicit agreement. For the latter, locate the actual decision covering this use. A matching configuration or an adjacent choice alone cannot supply that consent. If rules, live behavior, supplied references or approved decisions diverge, locate the exact consequence. A legacy example alone does not grant an exception. Resolve ordinary technical details against the project. Raise only a remaining material choice or permission change with the responsible actor.

Carry forward the relevant locator, reuse or extension point, necessary change and constraint in the existing artifact or assignment. Distinguish current behavior, chosen design and product obligations. On changes to the task, paths, active data or candidate, recheck affected [behavior and acceptance](behavior-and-acceptance.md). No separate report is needed.

## Organize changed code

Write for the next engineer who must diagnose or change the behavior. Keep the existing integration path. It can forward events and consume results without owning every decision. When adding state, identify who starts, updates, completes and resets it. For an independent lifecycle, prefer a focused type that holds the state and rules together. Keep a simple change local if extraction would only add forwarding or split one decision across types.

For tuning, give each value one owner. Name fixed rules as constants. Serialize editable local overrides where supported. Prefer existing shared configuration for reusable settings. Derive coupled layers from shared geometry. Keep live state private and out of shared defaults.

Make responsibilities discoverable in the source tree. Group related files by purpose within the project's layout. When designing or checking types, apply any [declaration rules](tech/declarations.md) missing from the assignment. Minimize visibility, keep state private and preserve public contracts, serialization and required generated bindings. Do not widen access to the host's internals to make an extraction work.

For coupled outputs, trace one proposed parameter change in review. Check evidence that intended dependents follow it, allowed differences persist and unrelated instances and saved overrides remain intact.

Apply these rules to new work inside existing files too. Preserve unrelated legacy declarations and generated code. A permitted local pattern or a nearby example is not a mandate. If a binding project rule conflicts, use the [project fit check](#fit-the-current-project) before the affected edit.

## Check changed boundaries

Apply the following criteria when a change introduces a module, a dependency between owners, a new owner of state, a public contract or extension point, or moves files across modules. During final architecture review apply them to the complete feature, including local changes. Scale checks to the affected responsibilities. Apply [code organization](#organize-changed-code) to local changes even when module boundaries stay fixed.

- **Responsibility and state.** Identify who owns each affected decision and
  write. Keep a coherent responsibility in each module. A coordinator owns
  sequencing and coordination state. A domain owner owns its rules, data and
  invariants. Follow creation, failure and cleanup where the change affects
  them. Look for a second source of truth or unrelated decisions in one facade.
- **Dependency direction.** Keep stable policy independent of specific
  consumers, extensions and replaceable infrastructure. Point source
  dependencies at the relevant contract and connect implementations at the
  established composition point. Inspect imports and package boundaries, plus
  semantic coupling through registries, events, data types and configuration.
  A runtime call through an injected contract can legitimately reach a concrete
  extension. A registry in the core with a case for each child is a different
  dependency even if the imports are acyclic.
- **Public contracts.** Prefer an existing operation when it has the correct
  owner and semantics. Give consumers capabilities appropriate to their role.
  Keep operation contracts expressed in the owner's vocabulary. A replacement
  implementation must preserve callers' guarantees for results, errors and
  lifecycle. Split interfaces or introduce an abstraction for a demonstrated
  boundary. Class size or number of interfaces alone does not establish a defect.
- **Extension.** When extensibility is part of the task, walk one representative
  next variant through registration and the normal entry point. List the code
  and configuration it would change. Check whether reusable components must
  learn the new variant's ID, type or policy. A project composition point can
  legitimately register a new implementation.
- **Placement.** Determine the owner, location and owning package or assembly
  for new or moved files. Use the project's layout and checks. If no layout is
  documented, use the neighboring example that fulfills the same role.
- **System and script decomposition.** Follow the affected production paths
  between peer systems and components, and through their internal layers. Check which
  element makes each decision and which collaborators it may call or mutate.
  Inspect changed scripts for mixed responsibilities, duplicate decisions,
  hidden dependencies and lifecycle or initialization in the wrong layer.
  Read the affected responsibility across all its files. Trace a plausible
  next change to the same behavior. Identify which decisions and state would
  have to change together. Flag avoidable coupling with its concrete effect
  and the smallest correction in scope.
- **Naming and file structure.** Compare directories, filenames, symbols,
  module exports and script organization with the applicable project rules
  and terminology. Check that names communicate the real responsibility and
  that callers use the intended entry point. Explain any finding with the
  specific rule or its effect on navigation, ownership or safe extension.

## Show the evidence at the existing checkpoints

Before code, trace one relevant route from the normal entry point through the
coordinator and public contract to the state owner. Record the affected
ownership, dependencies, composition point and locations in the current
specification, plan or assignment. Include only facts that affect the change.
Use the existing independent review to challenge the route against the
project and these criteria.

On the first integrated implementation of the boundary, check the actual
route and diff before dependent work repeats the pattern. Check the affected
boundaries again in the integrated candidate. Report a finding with the path
or symbol, expected ownership or dependency, and concrete consequence. Use
the existing repair or decision path. State verified architecture and
observed product behavior separately, against the same candidate. Use a
project's static checks when available and the normal product path for
required integration evidence.
