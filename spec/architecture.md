---
title: "MIR architecture"
status: current
applies_to: "MIR development"
audience: developer
doc_type: specification
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-architecture-specification
---

# MIR architecture

## Decision

Use direct Factorio definitions with a small Generator. Remove general research discovery, factory-acquisition proof, whole-world snapshots, generic transformation plans and routine identity/serialization chains from player execution. Preserve the product contract rather than every old internal representation.

The [completion plan](../docs/implementation/mir5-completion-plan.md) sequences implementation of this architecture. Requirements below describe the accepted target; updating this contract does not establish that responsibility extraction, shared preservation operations or expanded API capabilities are implemented or qualified. Current paths and saved-state owners are mapped in the [architecture guide](../docs/architecture.md).

`ARCH-01` — Production research MUST come from authored identities, explicit progression and approved effect/binding rules. Selecting recipes for an existing authored family is not permission to invent new families or science progression.

`ARCH-02` — Keep four independent execution paths: research construction, optional prototype overrides, necessary scripted effects, and Library presentation. The API is a thin boundary around useful operations, not a mandatory fifth pipeline. Runtime and migrations MUST NOT import the Generator.

`ARCH-03` — The canonical player root is `source/`; packaging selects its one active implementation during transition. Production modules MUST NOT import tests, developer SDK, evidence, subprocesses, network services or the retired implementation. No player-side preprocessing, custom binary research format, required artifact cache, fallback compiler, class hierarchy or general intermediate representation.

`ARCH-04` — Native Factorio behavior is preferred where it preserves semantics. The engine computes native research effects and formulas. Native bonuses MUST NOT be reapplied by Lua. Existing scripted behavior is not silently deleted because it is harder to simplify.

## Final responsibility layout

```text
source/
  settings.lua
  data.lua
  data-final-fixes.lua
  control.lua
  research/
    generator.lua
    settings.lua
    identity.lua
    productivity.lua
    bonuses.lua
    continuations.lua
  compatibility/
    dispatch.lua
    bindings.lua
    <actual_integration>.lua
  overrides/
    productivity.lua
    modules.lua
    recycling.lua
  runtime/
    events.lua
    caps.lua
    spoilage.lua
    agriculture.lua
    repair.lua
    library.lua
  api/v1/
    data.lua
    runtime.lua
  migrations/
  locale/
  graphics/
targets/
spec/
docs/
sdk/
tests/
tools/
```

This is a responsibility map, not a scaffolding order. Create a file only when it contains real work. Keep cohesive declarations together rather than one file per trivial technology. An empty data-updates entrypoint is unnecessary; add it only for a demonstrated load-order contract. `identity.lua` contains compact IDs/setting metadata shared between stages, not emitted prototype copies or a second catalogue language.

`ARCH-05` — Source is ordinary Lua. Native prototype tables are the only production construction representation. Small JSON inventories are developer records, not game inputs. One target adapter supplies real shape/API differences; do not duplicate the complete product per engine.

## Boundaries and activation

`research/` may use small identity/settings/target helpers and native prototypes. Compatibility selects a variant and passes exact names/values to the Generator. The Generator MUST NOT contain Bob/Angel/K2/SE-specific policy. Overrides own broad prototype property changes. Runtime owns persistent contributions and lifecycle; Library owns view state, not research semantics.

`ARCH-06` — Check an absent integration or inactive override before importing its body or enumerating prototypes. A small dispatch table is not free, but an absent mod must not construct its mapping tables or run analysis. Disabling a feature with an already-applied saved contribution may still require one explicit cleanup/reconciliation; it is not an excuse for ongoing polling.

`ARCH-07` — Each mutable table has a clear owner. Construct nested output arrays once; do not alias shared mutable templates or a caller's arrays into emitted prototypes. Copy only the necessary boundary data. Internal ownership conventions are checked with opposing tests, not runtime proxy/certificate frameworks. Never mutate foreign fields outside the explicit patch scope.

`ARCH-08` — Native research has no recurring MIR tick work. Necessary runtime scheduling is deterministic by tick/work count, never machine wall time. Shared event registration is explicit and only as centralized as needed to prevent handler replacement.

## Failure and safety model

Expected optional absence may omit a new contribution with a reason. Required historical identities, unexpected duplicate owners, malformed definitions and unsupported migrations are not ordinary optional absence. Follow [compatibility](compatibility.md) and [migration](migrations.md) rules. Do not blanket-catch startup errors and continue after partial mutation.

Local validation is not a sandbox: data-stage mods share prototype access and can change results after MIR. API code cannot prevent arbitrary other Lua code from bypassing it. Define tested profiles and failure boundaries, not universal crash-freedom.

## Complexity and maintainability

`ARCH-09` — No per-family whole-recipe scan, repeated world graph construction, fixed-point research generation or generic serialized mutation journal. A declared parity requirement can justify one bounded collector outside the Generator or one relevant graph check; it requires a named consumer, work-bound test and native evidence. Do not remove useful broad behavior to obtain a cleaner complexity slogan.

`ARCH-10` — A new ordinary family should change its declaration and focused test; a new integration should change its adapter, one activation entry and relevant tests/docs. Changes to many infrastructure authorities require design review before proceeding.

Readable compact code is preferred over compressed code. Core LOC/import growth, output size and tooling latency are review signals, not numerical substitutes for maintainability. No dependency-injection container, universal event bus, plugin registry or schema platform without a demonstrated consumer that cannot be served directly.

## Cohesive features and preservation boundaries

`ARCH-13` — Keep engine lifecycle entrypoints visible and thin; group private implementation by feature ownership below them. Extract a module when its responsibility, state or change cadence is distinct, not to meet an arbitrary line limit. Separate mechanical relocation, semantic extraction and behavior changes into reviewable units. Preserve public imports, prototype/settings IDs, saved keys and migration filenames; module movement alone grants no compatibility exception.

Review consolidation under the same rule. A single implementation may live alongside its only consumer when they share authority, activation and lifetime. Compare the cost of the complete operation across modules, tests and tools. A thin facade that relocates the same decisions earns no simplification credit. The [5.1 review](../docs/implementation/mir51-architecture-review.md) records candidates and counterexamples.

Worker cargo must distinguish the following responsibilities. Other preservation features reuse only operations with the same semantics; they do not inherit worker history or provider policy merely by sharing a queue helper.

| Responsibility | Contract |
|---|---|
| Frozen origins and readers | Decode supported historical records and authenticated predecessor facts; perform no native writes and never regenerate old prices/effects from current defaults. |
| Native observation | Read a bounded frame for the actual callback/force; distinguish an established empty value from unavailable or incomplete state. |
| Admission and planning | Prove saved authority and select a supported transition, its exact owned fields and required order. Return current-only observations or deferred adjustments with reasons when proof is incomplete. The plan performs no writes and historical provenance stays explicit. |
| Native application | Revalidate immediately before affected writes, apply each admitted operation, compare required postconditions and release temporary guards. Keep dependent work in the same scope. Isolate a failed operation once its actual state can be reobserved. |
| Lifecycle and commands | Invoke those same operations with explicit force/event scope; diagnostics and command policy do not implement another transition. |

The [migration contract](migrations.md#observation-application-and-preservation) owns the queue/work and foreign-state invariants. A shared observer is a small boundary operation, not a serialized plan, generic transaction engine or global rollback guarantee. Different event frames, repeated-queue counting and membership queries retain their distinct contracts. An ordinary single-force event should not build all-force plans unless the invariant actually requires them; configuration-wide preflight and immediate revalidation remain where needed.

The Research Library has one owner for each player's saved view and translation lifetime, separate from force research authority. Keep model, rendering/interaction, layout, translation and export responsibilities cohesive. Preserve the accepted interaction design during extraction. Reuse immutable metadata only with an explicit lifetime; live force/queue/cap facts must remain current. Measure remaining repeated work and retained memory before claiming an improvement.

`ARCH-14` — Review reduction in independently maintained decisions and unnecessary work, not only file or line counts. For an affected family/provider change, name the declaration owner, shared operation, activation point, owned state and focused acceptance cases. Consolidate current defaults, provider identities and validators only when they express the same contract; historical expectations stay independent. A second instance of an existing semantic class should use the same operation without another core policy branch. A new semantic class needs the bounded operation and evidence required by `ARCH-12`.

## Declarative support and bounded behavior

`ARCH-12` — Extend existing semantics through authored data. New technologies, native effects, science/cost vectors, settings metadata, explicit provider bindings and authenticated historical constants should reuse the existing constructors, validators and lifecycle operations whenever their behavior is already supported. Do not add a mod-name or technology-name branch to a shared algorithm merely to supply different facts. Keep one owner for each current fact; frozen historical contracts remain separately identified evidence and must not be regenerated from current defaults.

A genuinely new engine capability, side effect or preservation invariant may require a small named Lua operation. Explain the concrete consumer and why the existing operation cannot express its behavior safely; define its authority, inputs, writes, failure behavior and work bound. Keep instance-specific choices in declarations. Do not encode arbitrary callbacks, control flow, recursive discovery, a mutation journal or a new expression interpreter in data to make the code count appear smaller. Native engine formulas remain native engine inputs. Prefer direct readable Lua tables over another production schema, registry or compiler.

Fix the violated invariant across its actual consumers. Define the supported equivalence class by relevant contracts, authority and state, not by the first reporter's mod name. Addition, removal, replacement, setting changes and engine updates belong to the same repair only where those obligations match; inspect the relevant directions and lifecycle paths and explain exclusions. Successful handling of one member does not establish arbitrary-mod support. A missing historical fact remains unknown even when a descriptor names an intended transition.

Declarations do not grant ownership or make mutation atomic. A historical reader may select a proven predecessor contract and supply constants to an existing transition; the transition still authenticates saved authority, distinguishes empty from invested work on every affected force, revalidates observations before its permitted writes and checks the result. Preserve published migration filenames and identities. Do not create a universal migration executor merely to represent every older branch as data.

Third-party support uses the existing MIR API's documented lifecycle, dependency and capability boundaries. Its current admitted declaration subset is not a complete technology or migration API. Any added capability needs a real consumer, compatible versioning and independent tests; an external declaration cannot silently expand the existing API or authorize writes to another owner's saved state. Dependencies do not make MIR's final-fixes stage globally last, and this boundary cannot sandbox other mods.

Evaluate the complete change: executable logic, declarations, shared helpers, retained state, emitted prototypes, imports and developer tooling. Prefer removing duplicated policy and unnecessary work; do not hide growth in generated tables or reject a necessary correctness repair solely because it adds lines. New output has an unavoidable processing/storage cost. After lightweight activation selection, an absent integration or inactive override must not import its implementation body, construct its mapping tables or enumerate prototypes, except for explicit reconciliation of existing saved obligations. For affected paths, demonstrate unchanged or justified bounded work and resource use through the existing `PERF-05` controls and applicable native evidence. No new acceptance framework or blanket full-campaign rerun follows from this requirement.

## References

Engine stage constraints: [Factorio lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html). Package conventions: [Factorio mod structure](https://lua-api.factorio.com/latest/auxiliary/mod-structure.html). The inherited pack recorded a 2.1.14 documentation observation. Reverification on 2026-10-22 found the official latest lifecycle/libraries/migrations/remote pages identifying themselves as 2.1.23. This is documentation verification, not native execution. Exact-version URL fetches were unavailable during this revision; preserve the observed version and check each actual implementation target.

## Determinism is a cross-cutting contract

`ARCH-11` — Apply [Determinism](determinism.md) across build, settings, Generator, runtime and migration boundaries. Same complete inputs give equal semantic outputs; hardware timing is not part of that promise. Ordering/ownership must be specified rather than inferred from traversal order. No data-stage Lua state is assumed to persist into gameplay.

The visual atlas is explanatory, not an alternate authority. Its graphs are generated from one developer-only diagram catalogue; no diagram, inventory or SDK file is loaded by Factorio.
