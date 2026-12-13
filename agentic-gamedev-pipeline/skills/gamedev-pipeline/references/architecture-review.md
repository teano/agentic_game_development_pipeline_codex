# Design and review project boundaries

## Fit the current project

Apply this check to the relevant part of any assigned game, feature, fix or refinement, including changes inside an existing module. Scale the evidence to the change. A verified call site and local rule can settle a small fix.

1. Read the applicable instruction chain, nested path rules and relevant project decisions. Inspect the active configuration or scene and a working example with the same responsibility. Check actual code structure, terminology, data ownership, visual language, components and content workflow as relevant.
2. Follow the normal entry point to the owner of the behavior or state. Verify how a real consumer uses the owner's contract, including relevant lifecycle, configuration, errors and cleanup. Look beyond names. A utility, inactive example, registration or obsolete implementation may not supply the required guarantee. If a game or capability has no such path yet, show how you established that. Follow the available rules and authorized design. Label the proposed path and state how to verify the first real integration. Missing access to an existing project does not establish a new project.
3. Reuse a suitable existing operation, configuration, component or asset. If it covers only part, preserve that path and extend the missing behavior at the intended boundary. Before proposing a new system, state store, service, parallel UI or substitute, identify the specific gap that rules out reuse or extension. Keep a single authoritative owner. Do not copy logic, bypass the supported entry point or adopt an incompatible mechanism just because it has a similar name.
4. When repairing or replacing a path, check compatibility against the established base, actual consumers and saved or shipped data. A field introduced only by an attempted implementation does not justify maintaining a parallel representation. Verify any real compatibility need before adding another read or write path. For content, trace what the author edits and how updates reach each consumer. Permission to reuse a shared original does not authorize changing it for other uses. Preserve unaffected consumers and the supported editing path. A matching appearance can hide a disconnected copy.
5. Follow applicable rules and scoped exceptions. If rules, live behavior, supplied references or approved decisions diverge, locate the exact consequence. A legacy example alone does not grant an exception. Resolve ordinary technical details against the project. Raise only a remaining material choice or permission change with the responsible actor.

Carry forward the relevant locator, reuse or extension point, necessary change and constraint in the existing artifact or assignment. Distinguish evidence of current behavior from a chosen design or a product obligation. Recheck when the task, paths, active data or candidate change. No separate report is needed.

## Check changed boundaries

Apply the following criteria when a change introduces a module, a dependency between owners, a new owner of state, a public contract or extension point, or moves files across modules. During final architecture review apply them to the complete feature, including local changes. Scale checks to the affected responsibilities.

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
