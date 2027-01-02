---
title: "MIR API and SDK"
status: current
applies_to: "MIR development"
audience: developer
doc_type: specification
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-api-specification
---

# MIR API and SDK

## Identity and maturity

`API-01` — **MIR API** is the sole current public integration name. The former MEP document at the inspected baseline described a data-only, read-only developer preview whose discovery did not authorize player emission. It is therefore not semantically identical to this interface. Unify naming and responsibility; do not reinterpret old envelopes as executable contributions or merely rename their wire keys.

Before retiring a real externally consumed old contract, record its consumers, preserved fields, explicit converter/adapter or documented major-version transition. Unconsumed previews retain their history and unresolved status without their platform being copied into the player mod. No new parallel `mep/` subsystem.

This file freezes **MIR API 1.0.0** for MIR5. The [scoped qualification decision](evidence/api1-documented-subset-qualification-r01.json) reconciles actual F2002.0.77/D3 and F2102.1.23/8DC present-MIR boundary, physical/save and client evidence, exact original absence guards and combined host admission budgets. [MIR 5.0.58](../docs/progress.md#first-stable-5058-exact-freeze-and-reviewed-acceptance) shipped this documented subset. The qualification retains its original source, package and execution identities. For each successor compare the inputs consumed by the documented methods and recheck the affected methods and dependency selections.

The [published5.0.10 method comparison](evidence/candidate510-api-method-applicability-aero-r01.json) verifies unchanged data/runtime API modules in both modern packages, unchanged registration helpers and a Generator change confined to duplicate diagnostics. It supports reuse of the original documented method semantics; changed bootstrap, saved-state and client paths remain subject to the existing affected lifecycle checks. The later [first-stable review](../docs/progress.md#first-stable-5058-exact-freeze-and-reviewed-acceptance) records final candidate applicability.

The native interface uses `api/v1/` and `more-infinite-research.api.v1`; this major-version boundary is independent of the product staging directory. It does not reuse the old `MIR4ApiResponseV1` wire contract. The supplied earlier pack's unversioned candidate paths are superseded before implementation; no deployed consumer compatibility is asserted. Product `5.0.0`, API `1.0`, target engine and SDK versions are distinct. Additive compatible capability changes can increment an API minor; changed meaning/removal requires a major transition. Preserve existing externally consumed identifiers where their audit establishes an obligation.

## Two surfaces, native settings

| Surface | Mechanism | Allowed time |
|---|---|---|
| Settings | The extension's native setting prototypes | Its settings-stage files, before settings are finalized |
| Data | `require("__more-infinite-research__.api.v1.data")` | The extension's suitable data-stage round |
| Runtime | `remote.call("more-infinite-research.api.v1", function_name, ...)` | Documented callbacks where required game state is available |

An extension that unconditionally requires MIR must declare a required Factorio dependency. An optional dependency needs an actual `mods[...]` guard and an explicit absent-MIR behavior. Dependencies determine ordering; MIR's final-fixes file is not globally last.

The `mods` guard belongs to settings/data stages. A runtime optional consumer checks `script.active_mods[...]`; the data-stage `mods` global is unavailable there. Runtime examples must parse without reading `game` or saved state.

`API-02` — Data calls execute their declared operation **immediately in the caller's stage**. No central contribution queue waiting for a MIR finalizer that may already have run. Forward references needed by a batch must have an explicit local contract; ordinary callers invoke the helper after its dependencies exist. Later mods may still mutate the result.

Use fully qualified internal imports for modules reachable from external callers where needed, and test loading from two differently named extension mods. Do not assume one private registry instance or a shared mutable module cache across callers makes registration reliable.

## Qualified documented surface

| Function | Signature and result | Status |
|---|---|---|
| `get_version` | `() -> {major=1, minor=0, product=string}` | Data and runtime |
| `get_capabilities` | `() -> {capability_name=boolean, ...}` | Data and runtime; small detached table |
| `add_technology` | `(prototype) -> technology_name` | Data; admitted F200/F210 declaration, immediate creation |
| `add_technologies` | `(prototypes) -> technology_names` | Data; ordered finite admitted family, complete local preflight, immediate publication |
| `add_productivity` | `(prototype, recipe_names, change) -> technology_name` | Data; admitted numeric unit/prerequisite fields; append named recipe-productivity effects |
| `get_research` | `(force_index, technology_name) -> status or nil, error_code` | Runtime; read-only, no whole-catalogue traversal |

Capabilities describe implemented target operations, not claimed modpack compatibility. Do not return `true` because a test was planned. The scoped qualification records two independently installable consumers, late data-stage use, physical/save and actual client behavior. Optional absence retains its exact F200/D3 and F210/FE4 no-MIR identities; it is not a new standalone8DC absence run.

`add_productivity` takes an admitted technology declaration with no caller effects, a dense ordered list of distinct recipe names, and a positive native `change` no greater than `1`. It appends the fresh productivity effects itself. Its supported engine/effect range is advertised; it does not emulate unavailable native productivity on old targets. The extension resolves its own settings before the call. Both inputs and returned queries are isolated from internal mutable state.

The API1.0.0 declaration subset is deliberately not a general native prototype pass-through: it accepts only `type="technology"`, control-byte-free native IDs, optional ordered prerequisites, a `unit` with positive numeric `count`, nonempty distinct ingredients and finite positive `time`, and (for ordinary creation) exact bounded `character-crafting-speed` effects. F200 ingredients must name existing `ToolPrototype`s. F210 ingredients may name existing entries in the explicit concrete `ItemPrototype` categories `ammo`, `armor`, `blueprint`, `blueprint-book`, `capsule`, `copy-paste-tool`, `deconstruction-item`, `gun`, `item`, `item-with-entity-data`, `item-with-inventory`, `item-with-label`, `item-with-tags`, `module`, `rail-planner`, `repair-tool`, `selection-tool`, `space-platform-starter-pack`, `spidertron-remote`, `tool`, or `upgrade-item`. Its count is a lossless Lua integer at most `9007199254740991`; ingredient amounts are `1..65535`; time is `1/60..3600000` seconds; effect values are in `(0, 1]`. It rejects formulas, caller icons/localization/triggers/flags, arbitrary fields and every other effect before intended writes. MIR supplies its own packaged thumbnail, so caller asset paths cannot reach the generated prototype. The subset is qualified only within the exact modern scope of the linked decision; other engines and arbitrary consumers retain their own obligations. This is a safety admission contract, not a reimplementation of Factorio's full schema or a new declaration DSL.

## Planned infinite-family capability

`API-07` — The accepted extension goal is an independent mod declaring a useful infinite research family through supported shared semantics, without private MIR imports or core edits. This is planned work in the [completion plan](../docs/implementation/mir5-completion-plan.md), not an expansion of the currently implemented API1.0.0 allowlist or qualification. Do not advertise a new method, field or capability until its implementation and acceptance exist.

Use a real consumer to define the smallest additive surface. It must exercise a native `count_formula`, finite/infinite `max_level` semantics, authored science/costs, its own stable namespace and presentation, and the admitted native effect. Document explicitly which MIR services it uses: settings resolved in the correct stage, cap meaning, Library family/details presentation and any continuation/provider behavior. Native prototype creation alone does not enroll a family in those services. Reuse the internal constructor where the contracts match; keep public admission, copying, work budgets and error behavior explicit rather than exposing every native field.

| Acceptance boundary | Required result |
|---|---|
| Independent consumers | The new companion installs and operates without private imports or MIR edits; a distinct same-class declaration exercises the shared operation. The existing two API1.0 consumers retain their documented behavior. |
| Stage and ownership | Immediate finite publication, required and optional dependency paths, settings resolved before data calls, duplicate/collision refusals before intended writes, and detached inputs/results. No implicit authority over foreign technology, cap rights or saved history. |
| Useful research | Ordinary labs pay the authored cost and advance the expected finite/infinite boundary; physical output verifies the intended effect. A native setter-only demonstration cannot substitute for this new acceptance. |
| Presentation and limits | The declared name/icon/localization, science, native level meaning, cap and intended Library behavior agree with actual native state; unsupported target/services are explicit capabilities or documented exclusions. |
| Evolution and absence | Save, independent cold reloads, companion upgrade and applicable MIR upgrade preserve owned state and foreign work. Optional absence and supported removal/return are explicit; unsupported loss-before-callback cases retain their preservation boundary. Include actual client lifecycle when shared runtime/UI state is affected. |

Freeze the added capability and its combined bounds in this contract and the SDK before publication. Compatible additions retain the API-major path and existing behavior; changed meaning or removal requires the documented major transition. Product source version, encoded edition version and each persisted record schema remain separate. Do not add callbacks, a plugin registry or a migration language to make an external family possible. A declaration can request a documented service; historical recovery authority requires its own proven contract under [migrations](migrations.md).

## Proposed 5.1 integration coverage

This is the WP-11 design under review. API1.0.0 remains the shipped contract. Define completeness by what an independent author can accomplish. For every supported internal research operation, identify its public equivalent, an equivalent documented Factorio operation, or a specific restriction and its owner. A missing ordinary capability blocks the claim of parity. Require an explicit scope decision for every gap before beta. Do not infer support from a successful module import.

| Author's task | Proposed boundary | Demonstration before claiming support |
| --- | --- | --- |
| Add a research family | A companion supplies its namespace, ordered finite levels or infinite continuation, prerequisites, science amounts, duration, effect targets, presentation and resolved economy. Use the same native constructor as the bundled case after public input validation. | A required productivity mod and an independent optional peer work without MIR edits. Add an ordinary bonus and a finite-to-infinite boundary. Compare actual paid levels and output against independently specified results. |
| Tune research | Companion defines its own startup settings at the correct stage. Offer the shared resolver for supported continuation and growth policies. Distinguish inherited, pinned and explicitly overridden fields. | Defaults, disabled, partial override, declared zero, selected preset, caps and non-stock predecessors produce the same effective terms as equivalent bundled input. Explicitly test next-level versus highest-completed semantics. |
| Supply compatibility | Allow a companion to bind concrete provider IDs, recipe targets, prerequisites and pack amounts to admitted semantics. A request to present or extend an existing technology is separate from creating one. | With the same MIR archive, change only the external binding to support another provider. Demonstrate missing, partial, reversed-order, duplicate and foreign-owner cases. Preserve unrelated fields and refuse ambiguity without last-writer wins. |
| Appear in the Library | Supply family, native IDs, locale keys and setting references. Attach only requested, supported services. The Library reads native level, price, availability, queue and effects for the selected force. | An externally constructed family and an independently native-authored one appear correctly with personal filters, search, changed language, discovery restrictions and reconnect. Removal invalidates stale metadata. The Library cannot grant cap or queue authority. |
| Query or react at runtime | Use bounded read-only facts, a stable reason for unavailable data and native events where sufficient. Evaluate a narrow notification only when a consumer demonstrates a missing transition. Extensions retain their own handlers and scripted effects. | A companion explains a named technology and observes completion without polling, a full-catalogue dump or private reads. Two clients agree. An absent force, unsupported target or old consumer has a documented result. |
| Preserve earned and paid work | Keep ownership, admissible historical evidence, allowed transitions and recovery explicit per service. Requesting a service cannot confer rights to another provider's state. | A real provider change preserves terms and earned effects, active and parked research and foreign queue order. Test missing evidence, competing claims, interrupted handover, removal and return. Report engine-discarded data accurately. |
| Diagnose or upgrade a companion | Provide exact capabilities, version ranges, stable errors, affected family/field and a suggested correction. Keep product, API, edition, descriptor and save versions independent. | A developer can diagnose a deliberately invalid declaration from public output alone. An older v1 consumer still works beside the new consumer. Incompatible meaning requires a separate API major, overlap and upgrade instructions before retirement. |

### Stage and ownership experiment

Keep the existing immediate data-stage calls. Test one companion calling before and one after MIR's own finalizer where dependencies permit. Preflight all intended local output and cross-references before publishing the batch. No callback into a consumer, late queue awaiting MIR or global search for technologies with a familiar prefix. Detect a collision without replacing the first owner's output. Check the result after a later mod edits a prototype.

First evaluate direct native queries for runtime facts. Where a Library or cap service needs information unavailable natively, trial a small versioned [ModData](https://lua-api.factorio.com/latest/prototypes/ModData.html) declaration per participating companion on applicable engines. Define a bounded lookup rule, such as one deterministic key per active companion name on configuration change. Measure the cost even with zero participants. Compare against the existing authored index and a consumer-owned native-only route. Verify actual support on each minimum target before selecting a transport. Treat descriptor contents as untrusted metadata. Reject unknown shapes, excessive rows/bytes/depth, duplicates, conflicting claims or invalid native references. Never serialise code, live handles, payment evidence or mutation rights in that channel.

Build detached lookup data in a lifecycle-safe way. Verify initialisation, configuration change, cold load, client join and removal under the [Factorio lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html). A local cache must reconstruct deterministically without a save mutation at load or reliance on an event a joining client missed. A missing transport disables only the explicitly dependent capability. An author can still use native prototypes and own bespoke behaviour independently. Keep ordinary paid research native.

### What the SDK must deliver

Ship developer material separately from player ZIPs. Include a short start-to-finish tutorial, version and target table, Lua annotations checked against actual return values, required and optional projects, the provider example, Library integration, a v1 migration example, and a troubleshooting table keyed by diagnostic. Include manifests, settings, localisation, assets or valid references, packaging instructions and a small conformance command using the existing host and native controls. Run examples directly as independent mods, without MIR's private source path. Freeze examples, docs and supported interfaces together.

Use a second implementer working from the SDK alone. Record every required private workaround as a defect. Run both modern engine families, unaffected older target absence, altered dependency order, missing MIR, input mutation after return, rejected partial batches, near-limit and over-limit input, ordinary labs, effect readback, saves, independent cold reloads, mixed-version consumers and affected multiplayer paths. Measure cumulative cost with several independent consumers. List evidence by target and capability. A successful first example closes only that example.

## Deliberately not part of the initial general API

No universal `extend_technology(name, arbitrary_changes)` patch language, ownership-arbitration registry, arbitrary event callback host, factory scanner, filesystem cache, dynamic code loading or complete configuration dump. Internal narrow native-owner patches remain supported. A future **specific** external patch operation requires a real consumer and independent precondition/unowned-field tests.

`has_prototype` is unnecessary ceremony around native lookup. `get_extension_status` requires an authoritative cross-stage status mechanism that does not yet exist; do not invent a registry to justify that method. Bounded settings queries or small extension metadata may be added when an actual consumer needs them. Native technology declaration remains a supported integration route without MIR helper calls.

## Types and errors

Use Lua strings for stable IDs; booleans for actual flags; finite numbers with explicit native units; dense arrays where order/multiplicity matters; ordinary maps for named lookup. Do not convert all integer fields to a new ID/handle system. Avoid LuaObjects, callbacks, metatables and persistent-state references in public result records. At the public input boundary, reject cycles/executable values; limits should bound only the submitted record, not scan the world. The existing measured admission contract combines64 family rows,512 traversed definition entries,depth16 and4096 bytes per string/key,with at most64 recipe targets. All limits apply together;the row ceiling does not override the shared entry budget. The [host boundary observation](evidence/api-boundary-host-aero-measurement-r01.json) records bounded named-shape measurements without changing these limits or claiming native timing. The aggregate qualification adopts only these combined host admission limits.

Runtime `ResearchStatus` exposes native semantics explicitly:

```text
name: string
force_index: positive uint32
researched: boolean
level: integer                 # native current level, NOT universally completed count
enabled: boolean
saved_progress: number|null    # absent where unsupported; do not invent zero
max_level: number|"infinite"    # normalize only with a tested target adapter
```

Do not compute completed levels as `level - 1` for every finite or staged technology. Do not expose a derived total unless its family-specific semantics are defined. Missing/invalid force and missing technology are distinct results. Snapshot queries do not promise live subscription or ownership attribution from aggregate engine values.

`get_research` rejects nonpositive, fractional, nonfinite or out-of-uint32 force IDs as `invalid_force`. On F210, an unused uint32 key can make the native forces table throw instead of returning nil; the public query contains that lookup and returns `force_not_found`. It preserves the runtime native infinite maximum (`4294967295` on 2.1.23), rather than changing it to the data-stage string.

Programming errors in explicit data calls fail with a stable prefix and contextual code, such as `MIR_API:invalid_definition`, `duplicate_identity`, `missing_target`, `unsupported_capability`, `unsupported_engine` or `ownership_conflict`. Optional integration absence is handled by the caller before mutation. Runtime queries return an unavailable/error result for expected missing state; they must not initialize storage, change research or throw merely because a requested optional technology is absent. Do not promise an `unsupported_api_version` error if the caller has not actually negotiated a version.

The Generator reports an authored rejection category through a fresh call-local output table; the API renders that category separately from the unchanged human error text. Unexpected lookup/publication exceptions retain `invalid_definition` and their original text, even when they contain words such as “missing” or “duplicate technology”. The output table is internal and transient, not a public result or saved history. Preflight refusals precede intended prototype writes; a native publication exception does not promise rollback of writes the engine may already have performed.

`API-03` — No claim that this API authenticates an extension's identity or sandboxes Lua. Mods sharing the data stage can bypass it. Runtime interface names may already have consumers: inspect existing registration before adding/replacing one. Never remove another interface to resolve a collision.

## Runtime registration

Register a small static function table at control parsing. No Generator import; no runtime `require` inside event or remote handlers. Query functions needing `game` are callable only in documented game-available contexts, not `on_load`. External mods own their event handlers and storage. MIR does not execute arbitrary foreign callbacks.

Factorio's remote transport copies arguments and does not preserve metatables; functions cannot be passed. That does not remove the need to return bounded, deliberate results or prove ownership in MIR's own data surface. [LuaRemote](https://lua-api.factorio.com/latest/classes/LuaRemote.html)

## SDK and conformance

`API-04` — The SDK contains examples, annotations and a small conformance entrypoint around actual MIR/native test commands, not another player implementation. Lua-first; add other-language tooling only for a named consumer. Never ship the SDK, schemas, test harness or evidence inside MIR's player ZIP.

Required cases: required dependency and optional absence; data versus final-fixes ordering; two extensions creating different names; duplicate same name; invalid field before writes; input/output mutation isolation; supported/unsupported capability; exact native effect; runtime query without mutation; save/reload and actual joining client; no private imports; old real consumer transition.

Optional `mod-data` metadata is a separate capability on engines that support it. Its absence must not prevent creating native research. No automatic interpretation of historical MEP fragments. [ModData](https://lua-api.factorio.com/latest/prototypes/ModData.html)

## Deterministic family API

`API-05` — `add_technologies` accepts a dense array of native technology tables, returns names in caller order, and checks the entire family before intentional publication. It permits local forward references through one name map. Duplicate IDs, references absent from both the family and current visible prototypes, local cycles or invalid consumed values reject the call before MIR writes. Single creation delegates to the same bounded path; an arbitrary global dependency plan is not created.

`add_technology` and `add_productivity` do not implicitly defer unresolved foreign references. A caller needing later upstream prototypes calls in its appropriate later round; a caller declaring a mutually related family uses the batch operation. This is why the batch is included now rather than adding a general pending-contribution registry.

`API-06` — Same complete ordered inputs give the same semantic result. Unordered capability maps do not convey priority. Return finite primitive/plain-table results; preserve documented native level semantics. `get_research` returns `nil, error_code` for an absent optional force/technology and performs no state initialization. Unknown methods still follow Factorio's native remote error behavior. Never remove or replace a foreign remote interface on collision.

A caller checks version and capability before performing its intended operation. Metadata is a capability report, not a support certificate. A single published API-major path may be implemented by multiple compatible MIR product releases. Do not create `api/mir5/`.
