---
title: "How MIR fits together"
status: current
applies_to: "MIR development"
audience: developer
doc_type: explanation
owner: mir-maintainers
last_reviewed: 2027-01-01
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-architecture-explainer
---

# How MIR fits together

## Follow the product flow

Settings select the effective configuration and integrations. Authored research modules construct native technology tables. The Generator validates and publishes those tables. Factorio then owns ordinary research and its native effects; MIR's runtime handles caps, earned-credit reconciliation, repair, agriculture, spoilage and the Research Library.

Start with the [source map](#where-to-change-a-feature) to find a feature and the [completion plan](implementation/mir5-completion-plan.md) for the ordered remaining work. The [offline visual atlas](diagrams/index.html) offers additional lifecycle diagrams with editable Mermaid source, SVG and PNG. Exact Factorio observations and remaining qualification are recorded in [progress](progress.md).

![The whole mod](diagrams/01_overview.png)

`research/generator.lua` receives already-built technology tables through `install(prototypes, data_stage)`. It does not resolve player settings, choose integrations or construct their research effects and formulas.

There is no always-running Generator, no intelligent discovery engine and no cross-stage Lua object that secretly connects everything.

## 1. Settings stage: define the controls

`settings.lua` and any genuinely needed settings-stage rounds declare the existing controls. A lightweight catalogue supplies stable setting identities and defaults. It must not import the Generator, inspect a non-existent factory or resolve arbitrary recipe chains.

Factorio then loads configured values. Keep declaration, raw value and effective value distinct. A profile import may affect the effective value; MIR preserves the actual inherited precedence rather than assuming raw `settings.startup` is the complete answer. Runtime-global and per-user settings retain their own lifetimes. See diagram 04 and [settings contract](../spec/settings.md).

## 2. Prototype stage: build the native mod

All mods run `data.lua`, then all run `data-updates.lua`, then all run `data-final-fixes.lua`, in the engine's mod order. MIR does not own the final position. A supported integration declares the phase/dependency assumptions it actually needs. This ordering is why an external API call publishes immediately rather than registering work for a finalizer that may have already finished. See diagrams 02 and 06.

For each applicable authored family:

1. Check cheap activation conditions, then load that integration body only when needed.
2. Resolve the relevant effective settings and approved compatibility variant.
3. Bind exact recipes/prerequisites/science, or use one explicitly justified shared collector for existing broad behavior.
4. Construct fresh native technology tables; preserve established names and cost/effect semantics.
5. Preflight the finite family against its own name map and current relevant prototypes.
6. Publish new prototypes once. An existing-owner modification follows a separately specified narrow patch, not duplicate-tolerant creation.

The Generator does not invent a technology or decide gameplay balance. Those decisions exist in reviewed declarations and tests. A recipe's presence is not a global proof of researchability, economics or compatibility.

<a id="3-a-worked-path-with-illustrative-numbers"></a>

## 3. From a setting to a paid level

Start with the player’s question. Can this team buy the next level, and which process benefits? A **family** is one benefit such as Tin plate productivity. A **stage** is the range of purchases covered by one native technology. Its **targets** are the actual recipes or other effects it improves. One team can be paying for a later stage while another still needs the first.

| Situation | What to look for |
| --- | --- |
| New uniform reward | One technology from 1 with `max_level="infinite"`. Ordinary Gears uses this shape. |
| Existing finite research | Verify the actual owner, effects, predecessor links and end of the chain. With six levels already in place, a valid continuation can begin at 7. |
| Existing infinite owner | Respect its identity. Verify separately whether it provides usable coverage and whether a named edit is allowed. |
| Different science or effect after an early range | Use another prototype for the later stage. Keep issued IDs and earlier work. |
| No useful owner or route | A saved identity can still be needed. Explain the missing reward and preserve prior investment. |

The number three comes from the issued early material tiers. [PROG-01](../spec/programmes/community-requests.json) asked for early usefulness and continued demand. It prescribes neither three levels nor a particular percentage. The [4.2 record](https://github.com/Julesc013/more-infinite-research/blob/v4.2.0-stable/docs/releases/mir4-community-outcomes-2026-09-06.md#L31) recorded the early part. [5.0.66](progress.md#published-5066-maintenance-release) shipped combined Tin and Zinc through 3. [#3340](https://github.com/Julesc013/more-infinite-research/pull/3340) added the repeatable definitions on the development line.

### Trace Tin on full Bob and Angel

1. [Setting declarations](../source/research/historical_settings.lua) supply the family key `research_material_tin`. [Settings resolution](../source/research/settings.lua) applies enablement, base cost, linear increment, growth, maximum, time and effect. A valid imported field can change the effective value. A visible switch alone cannot guarantee a later recipe match.
2. [Profile selection](../source/compatibility/modern_catalogue.lua) selects the combined definition. [Casting checks](../source/compatibility/bob_angel_casting.lua) examine `angels-plate-tin` and `angels-plate-tin-2`, their unlocks, output and ownership. Both produce `bob-tin-plate`. A purchase gives each process its own increment. One craft runs one recipe.
3. [Range defaults](../source/research/material_progression.lua) and [material_stages.technology](../source/research/material_stages.lua) construct two native rows. The published 5.0.66 ID ends in `tin-casting-1`. The development change adds `tin-casting-4`. The suffix supplies the initial level. The first maximum is 3. The second row requires the first and utility science and has an infinite maximum. Narrow BobTech Tin targets the same two casting recipes in its captured selection. Its own later ID uses space science.
4. [Data-final](../source/data-final-fixes.lua) completes science and owner checks. [Generator.install](../source/research/generator.lua) validates the local batch and publishes once. A native owner edit has its own preflight. Factorio evaluates the formula, runs labs and applies researched effects for the force.
5. [Catalogue declarations](../source/research/catalogue.lua) and the [live catalogue](../source/runtime/catalogue.lua) connect settings, identity and actual installed prototypes. Read active work, saved progress and queue independently. Check [caps](../source/runtime/caps.lua), [availability](../source/presentation/availability.lua) and the [Library](../source/runtime/library.lua) against the same stage. Establish who disabled a technology before enabling it again.

| Tin purchase on the development line | Formula with default settings | Units of each listed pack | Cumulative change on either recipe |
| --- | --- | --- | --- |
| 1, 2, 3 | `200*2^(L-1)` | 200, 400, 800 red | +2%, +4%, +6% |
| 4, 5, 6 | `1600+200*(L-4)` | 1,600, 1,800, 2,000 red **and** yellow | +8%, +10%, +12% |

These numbers assume map multiplier one and sufficient headroom. Zinc also uses green packs in both stages. Each default unit takes 30 nominal seconds. The early rule combines base, increment and growth. The entry price at 4 uses that curve. Each subsequent bill adds the original base cost. This is a particular material policy. [Factorio’s formula rules](https://lua-api.factorio.com/latest/types/TechnologyUnit.html#count_formula) allow any valid authored start. A setting maximum of zero removes the player’s stop. A final recipe ceiling, an unavailable owner or a bill outside the engine’s supported range is a different issue.

For a missing level, trace the same identity from the setting through selection, the native row and the live team before debugging the screen. The [research audit](implementation/mir51-research-audit.md) records examples where these answers differ. [Public API 1.0](../spec/api.md) supports a smaller fixed-count subset. The internal material path does not currently use a public infinite-family method.

### Where an ordinary product decision belongs

This is the proposed path for the [circuit repair](implementation/mir51-research-audit.md#5067-execution-order) and [5.1 consolidation](implementation/mir5-completion-plan.md#integration-order). The present gap is visible before publication. Four declarations and their settings can produce correctly shaped research while rewarding the wrong process. Giving those same rows the casting validator rejects legitimate crafting triggers. Share the decision about ordinary benefits and leave special requirements with their actual consumers.

| Step | Owner to inspect first | Result and boundary |
| --- | --- | --- |
| Define | [Settings](../source/research/settings.lua), [catalogue](../source/research/catalogue.lua), [provider declarations](../source/compatibility/modern_catalogue.lua) | Family key and aliases, defaults, effect kind and typed product. Keep only cheap selection facts in settings. Exact producers, unlocks and edition pack vectors belong to the active binding. |
| Observe | [Product targets](../source/compatibility/product_targets.lua), [continuations](../source/compatibility/native_continuations.lua) | Read the named process, positive output, ignored quantities, actual unlock, occupant, full effects and competing recipients. Preserve original spellings, including padded foreign IDs, separately from numerical intervals. |
| Decide | [Research construction](../source/research/modern.lua), [science](../source/research/science.lua), [data-final](../source/data-final-fixes.lua) | Check final science, one lab, prerequisites and headroom before selecting winners. Resolve availability for each promised contribution. Occupancy reserves a name. Only a verified usable effect counts as coverage. Editing a provider requires independent authority. |
| Construct | [Cost](../source/research/cost.lua), [stage terms](../source/research/material_stages.lua), [Generator](../source/research/generator.lua) | Use one uniform range by default or explicit ordered stages with predecessor, pack quantities and pricing rule. Preflight detached local rows and permitted edits before any MIR writes. Publish the admitted batch once. Later mods can still change the result. |
| Verify | [Lifecycle](../source/runtime/lifecycle.lua), [availability](../source/presentation/availability.lua), [runtime catalogue](../source/runtime/catalogue.lua) | Compare final identity, origin, interval and effects with the admitted result. Combine them with current force observations for owned limits, Library and supported queries. Keep a past investment separate from the current provider and from authority to change either. |

For example, one proposed Basic circuit board binding names an item, `bob-basic-circuit-board`, its ordinary same-named recipe, one eligible output, unlock `electronics`, an early electronics policy and a repeatable range from one. The policy supplies the seven defaults and actual pack vector. No per-item recovery function belongs in this data. The native technology, settings and Library use their own lifecycle inputs. They share identities and policy without assuming that Lua tables survive between phases.

If there is no useful offer, report the first relevant fact for this process, its supplier, the attempted stage and what could change it. A hidden holder may preserve work without supplying current output. A stale assertion about another provider must never suppress a good alternative or authorize a duplicate. Reject malformed required definitions and unsafe writes. Isolate an optional missing contribution only where old rights and unrelated work remain safe.

## 4. Missing, disabled and historical are different

Diagram 03 intentionally does **not** say "disabled → delete technology".

A new optional feature whose upstream content is absent can remain inactive. A released identity needed for save continuity must follow its existing disable/preservation policy. The data stage cannot inspect a particular save to ask whether it was researched. If there is no accepted preservation policy, the upgrade claim is blocked—not silently treated as supported.

Malformed explicit definitions and duplicate ownership are errors, caught before release qualification. A broad `pcall` that hides partial writes is not graceful compatibility. Local preflight is also not an engine-wide transaction that rolls back arbitrary other mods.

## 5. Overrides are independent

Productivity ceilings, module permissions and recycler changes can require visiting many prototypes. That is explicit work for an enabled feature, not research discovery. Engine-default settings return before enumeration. Do not remove useful broad behavior just to claim that no scan exists.

An approved collector may add targets to an already-authored family. It cannot invent new family IDs, science or prerequisites. Diagram 12 separates this cost from the exact-binding Generator.

## 6. Cross-stage data: most Lua does not survive

The engine retains recognized prototype information, but discards startup Lua state. A table returned by `require`, a Generator registry or a data-stage closure is not runtime storage.

Runtime obtains research from native force technologies, configuration from accepted setting rules, presentation from compact authored metadata, and required mutable state from explicitly owned persistent fields. An engine-supported metadata transport is optional and must have a real consumer. Diagram 05 shows this boundary.

## 7. Runtime: native first; necessary Lua only

`control.lua` imports modules and registers handlers while being parsed. Relevant native save hooks initialize, migrate or reconnect state. `on_load` must not write saved state or use unavailable `game`; joining clients reconstruct handlers without rerunning the host's migrations. Diagram 07 shows the different branches.

Native effects add no recurring MIR Lua loop. A repair feature may legitimately need periodic work: use ticks and declared work counts, preserve rate/fairness and test backlog behavior. Do not decide gameplay by the local wall clock. Turning off a previously active feature may require one cleanup/restoration before becoming idle.

The Library reads native state and needed metadata. It builds requested views and handles per-player presentation without recreating the former compiler. Translations and display order cannot select force-wide research semantics.

## 8. One API, two engine lifetimes

The data interface lives at `__more-infinite-research__.api.v1.data`; the runtime remote interface is `more-infinite-research.api.v1`. `v1` is an API-major boundary, independent of the MIR product version.

A data caller can create a native technology or finite family through the thin helper. Native `data:extend` remains valid. A runtime consumer queries bounded native state in a game-available callback and owns its own effect handlers/storage. It cannot create technology prototypes at runtime. The SDK is optional examples/annotations/conformance, never a player dependency.

The [API guide](api.md) describes the frozen API 1.0 modern subset and its independently tested consumers. That subset does not accept formula costs, maximum levels or caller presentation, and creating a technology does not automatically enroll MIR cap/Library/history services. A real external infinite family is an accepted extension goal under [API-07](../spec/api.md#planned-infinite-family-capability), with implementation and qualification still separate. Existing subset evidence does not establish support on every engine or complete stable acceptance of MIR.

## 9. Determinism is an input contract

Diagram 09 identifies build, Generator, runtime and migration inputs separately. Factorio already makes several Lua operations deterministic; this does not make arbitrary insertion histories or mod orders semantically equivalent. MIR uses explicit sequence, ownership and conflict rules.

Equal complete inputs must give equal semantic output. Elapsed startup time and peak RAM still vary. A deterministic wrong effect is still a bug. Read the focused [determinism contract](../spec/determinism.md) for the exact guarantees.

## 10. The development loop remains outside the game

Specs constrain source; tests compare against independent expected behavior; tools build packages and retain exact results. Diagram 10 shows cheap affected checks before expensive native, save, client and performance qualification. Diagram 11 shows that none of those tools or diagrams ships inside the player ZIP.

History supplies obligations and regression evidence, not an excuse to retain the former compiler. AIDE remains optional assistance. No model agreement, line-count target or archive checksum replaces native proof.

## Implementation and qualification

The [player source](../source/README.md) implements the Generator, authored modern and historical catalogues, compatibility bindings, settings, runtime effects, migrations, Library and API. The [continuity inventory](../spec/inventory/continuity.json) records retained obligations and remaining qualification. Exact native catalogue, lab, save and client observations are linked from [progress](progress.md); earlier receipts retain their original source identities. The diagrams describe responsibilities, while final-source, performance, layout and publication acceptance remain separate work.

## Intended responsibility improvements

The [architecture contract](../spec/architecture.md#cohesive-features-and-preservation-boundaries) keeps the native lifecycle at the top level and groups private implementation by feature ownership. The following are planned cuts within existing responsibilities, not files created or runtime changes completed by this documentation update.

| Area | Current concentration | Intended separation |
|---|---|---|
| Worker cargo | `runtime/worker_robot_storage.lua` combines history, observations, transition selection/application, force lifecycle and commands | Frozen origin readers; current observation/admission; explicit native operations; event/command facade. Keep stable saved keys and callbacks. |
| Shared research boundary | Queue/progress observations and readback are spread across caps, worker and credit consumers | Share bounded operations with equal semantics; keep repeated-queue counting, membership and callback-specific frames explicit. |
| Current declarations | Defaults, provider identities and recipe validation have multiple consumers | One current fact owner where values must change together; frozen historical facts and independent test oracles remain separate. |
| Compatibility | Central selection mixes composition, bindings and presentation | Explicit composition rules and cohesive provider declarations; inactive providers do not load full mappings. Cosmetic equivalence requires evidence before relaxing economic admission. |
| Library | GUI/input/view state remains concentrated despite separate model/layout/translation modules | Use the grouping direction below when a responsibility warrants relocation; keep the mechanical move separate, then extract coherent rendering/interaction responsibilities and remove measured repeated work. |
| Public API | The qualified numeric-cost subset exposes less than internal native construction | Add only the supported capabilities proved by an independent infinite-family consumer; preserve API1.0 behavior. |

Worker cargo complexity largely concerns preserving research through changed ownership and historical prices. It is not a per-robot inventory loop. Current `research/worker_storage_checkpoint.lua` and `runtime/worker_storage_provider_queue.lua` already hold reusable pieces; the target is fewer independently maintained decisions, not another framework or one file per function. The affected force should bound ordinary completion work where possible, while configuration-wide preflight and immediate revalidation remain when required.

For a preservation operation, read the supported history, observe the relevant native frame, admit the transition, revalidate before each affected write, then verify its postconditions. A queue setter can produce a different result from its input. Owned paid work, unrelated queued/current/parked work, native effects and foreign disablement therefore need explicit comparisons. A failed read is not an empty queue, and a post-mutation failure is not safe success. The detailed requirements and failure boundary are in [MIG-07](../spec/migrations.md#observation-application-and-preservation).

Product version, edition, public API version and saved-record schema serve different purposes. Compatible MIR5 minor releases can retain old record schemas and API-major paths. The released worker checkpoint decoder and producer reader already decode canonical MIR5 edition versions and compare the numeric source minor and patch together, while the archived predecessor selectors retain their exact historical admission bounds. The [existing owner and engine checkpoint host controls](progress.md#worker-owner-version-ordering-on-development-source-2026-11-29) cover simulated compatible progression and future/malformed opponents; an actual later-minor package and protected native save/cold-load qualification are still required. No old paid work may be inferred from a newer version label. See [MIG-08](../spec/migrations.md#record-schemas-and-compatible-version-evolution).

Review each extraction by the ownership it clarifies, policy duplication it removes and work it avoids. Record source size/import changes as evidence, not a quota: moving lines is not reducing complexity, and a necessary preservation check may add code. Separate mechanical moves from semantic changes so that unchanged behavior and the intended repair can be reviewed independently.

## Where to change a feature

These are the current paths. Entrypoints compose feature modules; feature modules use small helpers and engine adapters. Runtime code must not import modules that require the prototype-stage `data` object.

| Responsibility | Current implementation |
|---|---|
| Declare settings and resolve imported/effective values | [settings entrypoint](../source/settings.lua), [research/settings.lua](../source/research/settings.lua), [research/settings_profile.lua](../source/research/settings_profile.lua); [runtime/configuration.lua](../source/runtime/configuration.lua) resolves the shared runtime values at control parsing |
| Select integrations and compose technology output | [data-final-fixes.lua](../source/data-final-fixes.lua), [compatibility/modern_catalogue.lua](../source/compatibility/modern_catalogue.lua) and the relevant `compatibility/` binding |
| Change the named RIC Marine carbonisation route | [integrations/ric/profile.lua](../source/integrations/ric/profile.lua) for shared identity/activation, [integrations/ric/research.lua](../source/integrations/ric/research.lua) for its binding and native construction |
| Check selected RIC or Bob material process returns | [compatibility/material_returns.lua](../source/compatibility/material_returns.lua) for the shared typed proof; the data-stage entrypoint owns its lazy ingredient index |
| Build research tables, costs and science | [research/modern.lua](../source/research/modern.lua), authored definitions in `research/` and `compatibility/`, [research/cost.lua](../source/research/cost.lua), [research/science.lua](../source/research/science.lua) |
| Validate and publish the finite submitted technology set | [research/generator.lua](../source/research/generator.lua) |
| Change existing prototype fields explicitly | `overrides/`, for example [pipeline_extent.lua](../source/overrides/pipeline_extent.lua); these operations have their own activation and preflight boundaries |
| Register runtime handlers and compose lifecycle operations | [control.lua](../source/control.lua), [runtime/bootstrap.lua](../source/runtime/bootstrap.lua) |
| Apply cap policy and preserve its disablement rights | [runtime/lifecycle.lua](../source/runtime/lifecycle.lua), [runtime/caps.lua](../source/runtime/caps.lua), [runtime/cap_admission.lua](../source/runtime/cap_admission.lua) |
| Preserve earned contributions across ownership changes | [runtime/native_credits.lua](../source/runtime/native_credits.lua), [runtime/native_gun_credits.lua](../source/runtime/native_gun_credits.lua) and their authored `research/` contracts |
| Preserve worker cargo history, paid work and provider transitions | [runtime/worker_robot_storage.lua](../source/runtime/worker_robot_storage.lua), [research/worker_storage_recovery.lua](../source/research/worker_storage_recovery.lua), [research/worker_storage_checkpoint.lua](../source/research/worker_storage_checkpoint.lua), [runtime/worker_storage_provider_queue.lua](../source/runtime/worker_storage_provider_queue.lua) |
| Run repair, agriculture and spoilage | [runtime/passive_repair.lua](../source/runtime/passive_repair.lua), [runtime/scripted_effects.lua](../source/runtime/scripted_effects.lua), [runtime/agriculture.lua](../source/runtime/agriculture.lua), [runtime/spoilage.lua](../source/runtime/spoilage.lua) |
| Change Library rendering, input or personal state | [runtime/library.lua](../source/runtime/library.lua), `runtime/library_translations.lua`, `runtime/library_production.lua`, and the `presentation/library_*` modules |
| Query shared research metadata | [runtime/catalogue.lua](../source/runtime/catalogue.lua); the Library reads this state rather than owning force research |
| Adapt engine capabilities or extend the public API | [platform/target.lua](../source/platform/target.lua), [api/v1/data.lua](../source/api/v1/data.lua), [api/v1/runtime.lua](../source/api/v1/runtime.lua) |

Some implementation is still split across directories. The move map below describes the first bounded reorganisation; it does not describe paths that already exist.

## Data and saved-state owners

Factorio owns raw settings, technology prototypes, force research, progress, queues and native bonuses. Startup Lua tables and module-local caches are not a persistent MIR database. Persistent MIR bookkeeping uses `storage` on modern engines; historical adapters use the engine's earlier `global` facility.

| Saved key | Reader/writer owner | Accepted schema | Lifecycle, retention and cleanup |
|---|---|---|---|
| `storage.mir_library` | `runtime/library.lua`, with the translation helper | 1, including a versioned translation ledger | Open/player/GUI callbacks; configuration imports applicable legacy views. Removal clears the player's live view and retires issued translation identities; closing is not permission to erase preserved personal choices. |
| `storage.mir_caps` | `runtime/lifecycle.lua` | 1 | Cap reconciliation and admitted legacy-rights import; force creation/reset removes obsolete rights for reused indices. Merge reconciliation preserves explicitly excluded/unqualified family rights. |
| `storage.mir_finite_research_speed` | `runtime/finite_research_speed.lua` | 1 | Init/admitted configuration records finite level-7 to MIR level-8 provenance. Retained provider identity is checked on load/configuration; unexplained disappearance does not authorize deleting history. |
| `storage.mir_native_credits` | `runtime/native_credits.lua` | 1 | Init/configuration/research callbacks retain per-force recipe history; force reset/merge preflights and reconciles the affected records before replacing them. |
| `storage.mir_native_gun_credits` | `runtime/native_gun_credits.lua` | 1 | Init/configuration/research callbacks retain electric/Tesla masks and holders; creation/reset/merge reconciles the affected force records and pending work. |
| `storage.mir_worker_storage_route` | `runtime/worker_robot_storage.lua` | 1 finite route; 2 route/prepared state | Init/configuration/recovery and paid-work settlement. Retire prepared quota only after the admitted owner handover; schema readers preserve the original route/contract. |
| `storage.mir_worker_storage_native_owner` | `runtime/worker_robot_storage.lua` | 3 and 4 | Validated owner provenance, current/native-holder terms and per-force rights; written by admitted transfers and affected research/force operations. File moves and version changes do not authorize clearing it. |
| `storage.mir_worker_storage_provider_removal` | `runtime/worker_robot_storage.lua` | 1 preparation/archive; 2 pending restored queue | Explicit prepare/cancel, admitted removal/return and resume. Cancel removes only an unapplied preparation. During provider absence, a native reset clears the affected force's archived record after its credit holder is empty. A native merge removes the destroyed source's record by identity. On return, older stale source records retire only when the native and stored owner rosters agree and both the recorded index and name are absent. Retained pending records clear after their force work is restored. |
| `storage.mir_worker_storage_engine_checkpoint` | `research/worker_storage_checkpoint.lua` on the source; `runtime/worker_robot_storage.lua` on the destination | 1 | Source command records a paused copy in historical `global`; cancellation or resumed ticks invalidate it. Destination consumes and clears its own checkpoint only after admitted transfer. External preparation-mod custody remains separate. |
| `storage.mir_se_conquest_policy_force` | `runtime/space_exploration_system_force.lua` | Unversioned native force reference | `observe` records a proved supported NPC frame or clears the observation; admitted `apply` revalidates/writes and retains the force reference. It grants no general foreign-force restoration right. |
| `storage.mir_competing_productivity` | `runtime/competing_productivity.lua` | 1 | Applicable suppression reconciliation; removed when its owned-disablement records become empty |
| `storage.mir_k2_imersite_state` | `runtime/bootstrap.lua` with `runtime/k2_imersite_migration.lua` | 1 | Selected K2SO lifecycle reconciliation; imports the retained historical staged-migration record |
| `storage.mir.passive_repair` | `runtime/bootstrap.lua` with `runtime/passive_repair.lua` | Historical, unversioned | Repair lifecycle and scheduled work when the feature needs state |
| `storage.mir.agricultural_growth_speed` and `storage.mir.spoilage_preservation` | `runtime/scripted_effects.lua` | Historical, unversioned | Named lifecycle/research/force callbacks; calculation modules receive these buckets explicitly |
| `storage.mir.maximum_level_control` | Historical MIR4 input; current read-only consumers `runtime/legacy_caps.lua`, `runtime/lifecycle.lua`, `runtime/finite_research_speed.lua`, `runtime/worker_robot_storage.lua` | Transported policy version 3 and admitted named-row fingerprints | Configuration authenticates exact managed/disabled/visibility records against current native ownership; current `mir_caps` owns imported rights and the `legacy_caps_checked` marker. Finite speed and worker origin admission read only their exact historical row. The old bucket is neither a current cap writer nor proof of paid history. |
| `storage.mir.research_browser` and `storage.mir_library.legacy_browser` | Historical published browser input; `runtime/library.lua` owns current view and preservation-envelope reader/writer | Published view schema 3; current snapshot envelope version 1 | Configuration copies supported per-player fields into the current view only when it has no newer choice, and records a bounded convenience snapshot with a link to the untouched authoritative legacy bucket. Retired player indices suppress repeated import. Original historical browser state is not erased by closing/reopening the Library. |
| `storage.mir.productivity_family_adoption.k2_imersite_staged_migration` | Historical named K2SO migration input; current `runtime/bootstrap.lua` and `runtime/k2_imersite_migration.lua` | Historical staged-migration per-force records; current `mir_k2_imersite_state` schema 1 | Read only the retained per-force legacy record when the named current migration applies. Current reconciliation owns the resulting admitted state and native effects; unknown/absent history is not permission to reconstruct an award. |

These are the main durable bookkeeping keys and active historical reader boundaries. The named owners read/validate these records and alone perform their admitted updates or cleanup. `bootstrap` coordinates order but does not acquire blanket ownership. Source-side checkpoint handling uses the earlier engine's `global` name for the same persisted key. `runtime/prepared_recipe_checkpoint.lua` reads the authenticated private helper's `prototypes.mod_data["mir-prepared-recipe-work"]` and checks its native holder/quoted terms against the saved `mir_native_credits` record; that versioned helper input is not a second MIR-owned storage writer. Init/configuration and named event handlers may change owned state; load callbacks reconnect subscriptions/caches and validate permitted observations without writing saved state. Moving a Lua file must preserve keys, schema readers and published migration filenames.

## First source move: keep the Library together

The destination is `source/ui/library/`. Keep the current GUI/input/personal-state owner intact for the mechanical move; splitting it is a separate decision based on responsibility and actual use.

| Current file under `source/` | Destination under `source/` |
|---|---|
| `runtime/library.lua` | `ui/library/browser.lua` |
| `runtime/library_translations.lua` | `ui/library/translations.lua` |
| `runtime/library_production.lua` | `ui/library/production.lua` |
| `presentation/library_model.lua` | `ui/library/model.lua` |
| `presentation/library_layout.lua` | `ui/library/layout.lua` |
| `presentation/library_localization.lua` | `ui/library/localization.lua` |

Keep `runtime/catalogue.lua`, cap/credit ownership, `presentation/availability.lua`, `presentation/shortcut.lua`, public API paths and `platform/` in their current roles in this first move. Decide shared helper placement from its consumers rather than pulling gameplay state into the UI directory. Later integration moves should group each ecosystem's definitions and adaptation under `integrations/`, one ecosystem at a time; do not create a second competing integration tree.

Before moving these files, coordinate ownership with the current writer. Update `runtime/bootstrap.lua`, imports among the six modules, and live test/tool path references in the same mechanical commit. Historical executed scripts and receipts retain their original paths and source refs. Compare package members using the explicit old-to-new map, check case-sensitive import resolution, run the affected Library/model/translation/Discovery Tree controls and inspect generated research for unintended changes. The integration owner then runs the affected packaged Library lifecycle/input check. File moves change ZIP members and bytes; they do not consume a release version until publication or require replaying unrelated historical routes.

The remaining acceptance work continues against its fixed packages while this separate change is reviewed. There is no repository-wide reorganisation prerequisite for stable.
