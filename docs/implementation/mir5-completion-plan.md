---
title: "MIR5 completion and long-term engineering plan"
status: current
applies_to: "MIR5 completion and compatible 5.x development"
audience: maintainer-and-contributor
doc_type: implementation-plan
owner: mir-maintainers
last_reviewed: 2026-12-23
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-completion-work-packages
---

# MIR5 completion and long-term engineering plan

## Decision and scope

Complete MIR5 and evolve it through compatible 5.x releases. Preserve its native research model, deterministic Generator, shared edition source and public identities. Judge construction across provider selection, the finalizer, public admission and publication. The [Generator contract](../../spec/generator.md) bounds its responsibilities without a file-length target. Concentrate redesign on ownership, saved-work preservation, cohesive feature boundaries, useful public extension capabilities and a simpler developer loop.

The maintainer requested this consolidated programme on 28 November 2026, including source, tooling, documentation, API, support and release improvements. This document is the accepted implementation direction and work-package catalogue. [5.0.58 met the first-stable gates](../progress.md#published-5058-first-stable) for the reviewed supported scope on 8 December. Use the [post-stable queue](../todo.md#post-stable-work-queue) to select a bounded unit and the [5.x roadmap](../roadmap.md#compatible-5x-evolution) to judge its exit condition. Work-package descriptions preserve the original intake and their acceptance criteria. The [specification](../../spec/README.md) owns behavior, the [existing request ledger](../../spec/programmes/community-requests.json) owns the original 87 decisions, the [continuity inventory](../../spec/inventory/continuity.json) owns the 17 carried subjects, and [progress](../progress.md) owns current execution/evidence. [TODO](../todo.md) selects the next work; [roadmap](../roadmap.md) sequences it. These views link the same packages rather than creating another request database.

**Evidence baseline:** the five supplied audits and source atlas largely inspect `7a61a657bfc61f10a57ff6e4434ee8db2c070bde`. Repository inspection for this synthesis starts at `cf9403eccd42192b4049a3ada4634f5aba4b98d0`, whose additional [PR #2500](https://github.com/Julesc013/more-infinite-research/pull/2500) identifies failed legacy-worker admission predicates. That is a diagnostic change, not proof of original-save admission. Refresh the actual branch and active PRs before each implementation batch. Supplied pasted texts are earlier assistant reports, not a complete authenticated transcript of every user conversation. Their observations are dated evidence; their suggestions become requirements only through the decisions and existing contracts identified here.

## Intake facts, limits and existing work

[Progress](../progress.md) records current releases, held candidates and evidence. [TODO](../todo.md) selects the next execution batch.

| Subject | Observation at intake | Consequence |
| --- | --- | --- |
| Published source | GitHub `v5.0.27` is a prerelease, published 27 November 2026; main/tag source is `30e2f04abd5e49d4efb7497e289335dd1434c698`. | Published bytes remain immutable inputs. New dev changes are not a new execution of that release. |
| Held candidate | GitHub `v5.0.25` remains an unpublished draft; later `.26` and `.27` are public. | Preserve the adverse upgrade history and draft disposition; do not publish `.25` merely to fill a sequence. |
| Portal | The public page was observed on 28 November displaying a `.27` edition, including latest-listed `5.0.10027`. | Portal presence does not establish stable acceptance, every edition's delivery or package equality. The maintainer owns that channel. Reconcile standing channel-policy wording explicitly; no publication waiver follows from this observation. |
| Active preservation work | [#2498](https://github.com/Julesc013/more-infinite-research/pull/2498) changed shared worker queue handling; [#2501](https://github.com/Julesc013/more-infinite-research/pull/2501) proposes ordinary-cap readback. | Inspect ownership and merged state; adopt the existing counterexample/change and qualify affected paths rather than implement a competing fix. |
| Active settings/status work | [#2502](https://github.com/Julesc013/more-infinite-research/pull/2502) proposes 110 visible option explanations; [#2503](https://github.com/Julesc013/more-infinite-research/pull/2503) updates current release status. | Review integration, translation/fallback and native rendering independently of source/CI completion. Do not call open PRs merged. |
| Historical native results | [#2499](https://github.com/Julesc013/more-infinite-research/pull/2499) records exact historical upgrades. | Review the original source/package/save and consumed-input applicability; a result-record PR is not a new run on current dev. |
| Original cases | #1806, #1871, #1942, #1944, #1959 and #1961 remain open at intake; #1768 tracks Library and #446 stable acceptance. | Keep each original report's unresolved scope independent of representative successes. |
| Public API | The documented API 1.0 subset is implemented and has scoped evidence. It does not admit ordinary infinite-family declarations, formulas and arbitrary native presentation. | Preserve the current API; implement the expanded capability as an explicitly versioned, tested addition. |
| Stable acceptance | Library timing/retained memory, affected transitions, carried parity and coherent final-candidate applicability remain unfinished. | Neither beta publication nor a passing host suite is the stable verdict. |

Repository census at the intake commit, using tracked-file physical lines including blanks/comments: `source/` has 158 Lua files / 42,269 lines; worker storage 3,817, Library controller 3,437, bootstrap 916, Generator 143. `tools/` has 26 Python files / 10,468 lines and 33 PowerShell files / 15,021 lines; `tests/` has 241 Python files / 133,208 lines and 682 Lua files / 57,983 lines. These are reproducible footprint baselines, not complexity scores; Python files include embedded Lua and some PowerShell includes embedded C#. Different reports' counters must not be combined as a measured trend without the same method and revision.

## Target architecture and deliberate limits

The normative refinements are in [architecture](../../spec/architecture.md), [migrations](../../spec/migrations.md), [runtime](../../spec/runtime.md), [API](../../spec/api.md) and [repository](../../spec/repository.md). The following map explains the design and the cost of each boundary.

| Responsibility | Intended owner | Boundary that keeps it small |
| --- | --- | --- |
| Current family/settings facts | Cohesive ordinary Lua declarations shared only where stages need the same identity or setting fact | No independent copies of current defaults; no production JSON catalogue/compiler. Frozen predecessor facts remain independent. |
| Current research construction | Existing constructors and finite Generator validation/publication | Native tables and formulas; explicit effects and references. No global discovery solver, runtime imports or mod-name branches in the Generator. |
| Provider compatibility | Explicit activation, named bindings and narrow capability adapters | Reuse existing semantics for new names/numbers. Optional absence exits before expensive imports/scans. Different economics or ownership remains a real distinction. |
| Historical interpretation | Small readers for actual published producers and persisted schemas | Return authenticated facts. Never derive an unknown paid price, mask or owner from current defaults or aggregate bonuses. |
| Native observation | Bounded readers with an explicit lifecycle/force scope | Complete-empty, unavailable, malformed and legitimate event-transition observations stay distinct. A frame does not itself grant write authority. |
| Transition admission | Feature-specific decision using known history and current observations | Select a named operation and expected preserved fields; no engine writes and no general serialized transaction language. |
| Native application | One writer for each owned operation | Revalidate at writes, handle reentry and verify outcomes. Preserve foreign fields. A failed setter postcondition is not success or a promise of automatic rollback. |
| Feature lifecycle | Worker, caps, credits and necessary scripted-effect modules | Thin event wiring; ordinary events target the affected force/family where valid. Configuration retains required all-force preflight. |
| Library | Per-player view/state, read-only research projection, rendering/input and translation lifecycle | No second research queue, migration authority, closed-view polling or unconditional refresh. Separate a mechanical move from behavior changes. |
| MIR API / SDK | Versioned capabilities and independently installable examples | Public calls share supported internal operations, detach caller data and preserve ownership. No callbacks, arbitrary patch language or third-party save authority. |
| Developer workflow | One maintained implementation per portable task, narrow OS adapters | Python is the consolidation direction; working PowerShell commands remain real until replaced and verified. No parallel scheduler, runner or evidence platform. |

**Data-driven means extending understood semantics with facts.** A new engine capability or preservation invariant may require a small readable operation. Moving branching into strings, callbacks, giant generated tables or an interpreter does not satisfy this design. Equally, one special case's historical price cannot be generalized away because its data looks similar to another case.

**Compatible evolution means stable contracts, not frozen internals.** Keep technology/setting IDs, public API semantics, published migration filenames, saved schema readers and edition identities stable. Product release, distribution edition, API major/capability and persisted schema are distinct axes. Internal modules and algorithms may evolve without creating MIR6. No design guarantees arbitrary-mod compatibility or zero future defects.

### Rules for decomposition

Use the [5.1 architecture review](mir51-architecture-review.md) for the 5.0.59–64 comparison, merge and deletion candidates, and opposing examples. Apply these rules to consolidation as well as extraction.

1. Name the responsibility, its owner, readers/writes and actual second consumer or safety boundary before extracting it.
2. Preserve public entry points and saved identities behind a small facade while moving one cohesive responsibility at a time.
3. Keep historical readers separate from live operations and independently frozen expectations separate from candidate declarations.
4. Do not combine mechanical relocation, behavior correction and performance optimization in one opaque change.
5. Delete the superseded active implementation after callers move and equivalence is established. Preserve necessary historical Git/artifact references; do not leave a permanent dual system.
6. Measure changed authority count, edit spread, imports, work, allocations and state in addition to LOC. A necessary correctness fix may initially add code.

## Integration order

The [roadmap](../roadmap.md#milestones) records the completed 5.0 foundation and [5.0.64 delivery](../progress.md#published-5064-maintenance-release). Build the integrated 5.1 platform in small reviewed changes. Keep justified maintenance independently releasable. Each change should answer one question about player behaviour, implementation cost or both. Write the expected result before using the candidate to measure it.

1. **Pin the baseline (WP-01/02/03/04/08).** Preserve 5.0.58 as first stable and retain the intervening qualification packages in their original roles. Start with the published 5.0.64 package and the applicable earlier origins. Reconcile any subsequent maintenance releases at freeze. Check overlapping PRs and active work before editing. Preserve the affected player contract and the smallest real input that exercises it.
2. **Make record and operation boundaries compatible (WP-02/05/06).** Inventory persisted readers/writers and validate compatible product/edition/schema decoding before the first 5.1 boundary. Extract equal queue and paid-work operations from worker cargo and native credits, retain family-specific ownership rules, and prove preflight/application/readback with adverse and valid inputs. Separate mechanical movement from semantic fixes and remove the displaced active implementation.
3. **Prove ordinary construction (WP-07/08/11).** Specify the bundled BZ pair and a companion's expected results together. Separate common construction from provider selection and public input checks. Prove the second ordinary binding without changing core algorithms, runtime ownership or saved schemas. Keep the Generator bounded by its responsibilities. Measure the files and decisions touched by each addition.
4. **Measure the Library and prove the public API (WP-09/10/11).** First isolate one existing render cost at a time. Compare the indexed detail lookup, static family choices, same-render queue reuse and targeted updates against unchanged inputs. Then exercise two independent companion declarations through the public boundary. Preserve API 1.0, optional absence, caps, settings, presentation and client state. Freeze the added API and SDK only after both work. Complete the selected provider replacement and external queue cases below once their owners are proven.
5. **Make these changes sustainable and freeze the combined result (WP-10/12/13/14/15).** Tooling, independent fixture reuse, documentation and succession may progress alongside any independent ready unit. Retain one implementation per portable operation, check physical behavior where needed, measure actual code/logic and maintenance cost, and use the established release-tier matrix and exact-input evidence reuse. Run the four maintenance demonstrations and the contributor/authorized custody handoff. A single integration owner selects the candidate; do not start competing heavy native campaigns or invalidate an admitted run for unrelated work.

For every change, update the affected tests, documentation and tooling in the same review. Distinguish a test that characterises working behaviour from a regression that must fail on the old code. Keep structural moves separate from behavioural corrections. Review the original and proposed code, remove superseded implementations, run affected controls and require normal checked integration. Record the exact inputs, outcome, adverse cases and outstanding native obligations in [progress](../progress.md). A merged change can still have open release obligations. Stop an extraction when it adds indirection without reducing duplicated decisions, repeated work or the cost of the next comparable change.

### From the last maintenance fixes to first beta

The [5.1 review](mir51-architecture-review.md#decisions-by-responsibility) proposes where to merge, remove or extract code. Use the following as the review order inside the existing work packages. Each row can require several commits. None consumes a release number by itself.

| Review | First independent proof | Decision before moving on |
| --- | --- | --- |
| Implementation entry, WP-01/14/15 | Check the exact diff against current `dev`, active reviews, late maintenance, direct origins, proposed breaks and the [release stages](../roadmap.md#development-stages-and-publication). | Use `dev-5.1` for all sixteen packages through [integration readiness](../roadmap.md#planning-and-handoff). Select the first protected copy and keep its original untouched. |
| Alpha, WP-05/06/02 | First PR adds or strengthens independent tests on unchanged code. Cover 5.0.64, 5.0.62 held work, the pre-minor record reader, cancelled work, a transient finish, a stale observation and an unrelated force. | Next PR shares only the paid count after caller-specific validation, if justified. Keep prices and saved shapes unchanged. Retire the duplicate calculation only after the [paid-work comparison](#first-paid-work-comparison). |
| Alpha, WP-03/04/05/06 | Exercise one ambiguous ownership case alongside one unrelated valid one. Distinguish prove, preserve without adjustment, and refuse an unsafe mutation. Repeat after load and with the provider changed. | Demonstrate that historical uncertainty cannot inadvertently disable an independently authorised future cap. Keep one writer and a bounded explanation for every hold. |
| Alpha, WP-07/08/11 | Start with identical output for an ordinary family, a continuation and a retained native formula. Trial the gear construction cleanup separately. Prove both bundled zirconium cases and one outside companion. | Record the next addition's actual edit spread. Only then evaluate optional pricing changes against both a protected world and a new world. Choose or reject each policy separately. |
| Alpha, WP-09/10/11 | Compare one Library observation at a time. Build public examples alongside the actual consumer needs. Exercise the external queue reader and independent provider. | Run the [public integration matrix](../../spec/api.md#proposed-51-integration-coverage). A new effect or migration cannot silently bypass eligibility, ownership or readback. |
| Beta entry, WP-01 through WP-16 | Integrate the chosen capabilities. Use clean installations, realistic existing worlds, independent mod authors and multiplayer clients. Complete a first supported upgrade before inviting broader use. | Publish the tested scope and known gaps. Keep every issue tied to an existing work package, a reproducer and a disposition. Go through [release candidate and stable](#first-stable-51-decision) with the full evidence matrix. |

Keep tooling, tests, localisation and diagnostics alongside each review. For each changed operation record its owner, independent expectation, affected historical versions, negative case, observed cost, retiring implementation, evidence and remaining decision. Commit the decision with its owning document when it changes. A rejected experiment needs its conclusion and the input that falsified it. It does not need a permanent feature flag.

**Breaks to consider.** Replace private layouts, internal calls, duplicated representations and algorithms freely behind characterised behaviour. For a player-visible or extension-visible break, write down who is affected, a concrete improvement, a conversion or coexistence path, last compatible version, failure message, rollback using a protected original and the test that proves it. For an ambiguous saved value, preserve its established meaning or provide an informed opt-in. Where the promised behaviour cannot be migrated safely, keep the old path or obtain an explicit product-major decision. No blanket schema bump for 5.1.

### Carry the incidents forward

| Evidence or open question | Next use and opposing case |
| --- | --- |
| [5.0.60 continuation ownership](mir5060-maintenance.md) and [5.0.62 direct play](../progress.md#published-5062-playable-save-upgrades) | Keep collision, missing predecessor and ambiguous history distinct. Show ordinary unrelated play continues where safe. Test a genuine owner change separately from an irrelevant configuration change. |
| [Worker cap and paid upgrades](mir5063-maintenance.md) | Preserve 200 paid units through the representative 4.7.20002 route. With maximum ten, finish nine and ten and reject eleven. Repeat from the held 5.0.62 state and exact recovery. Keep original reporter installations unverified unless recovered. |
| [Science order](https://mods.factorio.com/mod/more-infinite-research/discussion/6b21159f02299243e588460d) and [inserter pricing](https://mods.factorio.com/mod/more-infinite-research/discussion/6b217eba02299243e588461c) | Reordering equal science quantities must preserve terms. A changed pack or amount is material. Compare active and parked payments below, equal to and above the trial price. The [lost 1,008 units](mir5063-maintenance.md#cost-audit) prohibit assuming a later callback can reconstruct them. |
| [PyBlock](https://mods.factorio.com/mod/more-infinite-research/discussion/6b213b2e94aaa4bd668e9be2) | Distinguish the [5.0.63 inherited-cost repair](mir5063-maintenance.md#reported-behavior-and-changes), the later vessel graphics failure and a possible registration failure. Start the [matched startup comparison](#pyblock-dependency-and-save-checks) with Alien Life 3.1.9 and Post Processing 3.1.8. Keep 3.1.7 as a diagnostic control. |
| [5.0.64 maintenance results](mir5064-maintenance.md) | Carry precision, partial override, historical ordering, native price and investment display into new profiles. Retain paired timing controls and failed calibrations. Both 2.1.28 stock upgrades are scoped evidence. A final 5.0 designation still needs the landmark decision. |
| [Open review branches at intake](mir5064-maintenance.md#maintenance-closeout) | The planning branch incorporates [#3304](https://github.com/Julesc013/more-infinite-research/pull/3304) at `486b01b6` with the updated anchor. Compare any later head before handoff. For [#2741](https://github.com/Julesc013/more-infinite-research/pull/2741), compare ASCII rejection, positive, non-ASCII and memory cases after the simpler Library work. Preserve worker and SE witnesses. Keep the Electronic Locomotives projection distinct from the missing original. Never bulk-merge or discard these branches. |

For support, lead with what the player can do, what was preserved, and the one action that might help. Show a short localised reason once per affected change, with details on demand and a retrievable record after dismissal. Separate a blocking invalid prototype from a recoverable historical hold and an informational tuning difference. Test an administrator, an ordinary player and a late joiner. Keep optional diagnostics bounded and redact private paths. Never request an entire installation for a problem the retained fixture already reproduces.

### PyBlock dependency and save checks

[Alien Life 3.1.9](https://github.com/pyanodon/pyalienlife/blob/v3.1.9/info.json#L11-L12) allows Post Processing 3.1.7. During prototype loading, [Digosaurus](https://github.com/pyanodon/pyalienlife/blob/v3.1.9/prototypes/mod-data/digosaurus.lua#L86-L87) and [Biofluid](https://github.com/pyanodon/pyalienlife/blob/v3.1.9/prototypes/mod-data/biofluid.lua#L83) register callbacks in tables [introduced in Post Processing 3.1.8](https://github.com/pyanodon/pypostprocessing/blob/v3.1.8/lib/data-stage.lua#L11-L15). An isolated host review without MIR reported a missing `py.yafc_integrations` on 3.1.7, then a missing `py.postprocessing` when only the first table was supplied. Registration succeeded on 3.1.8 in that model. This explains why testing the [vessel change](https://github.com/pyanodon/pyalienlife/commit/b499a018e1c3088bddcac66eb37b6191c23786b8) with 3.1.7 alone could obscure the result. Full native compatibility remains open.

1. **Isolate startup.** Use [Factorio 2.1.28 build 88205 and the published 5.0.21064 ZIP](mir5064-maintenance.md#factorio-2128-upgrades), PyBlock 3.3.1, HighTech 3.1.5 and no Space Age. Verify all official archive hashes and settings. With Alien Life 3.1.9 and Post Processing 3.1.8, start without MIR, then add only MIR. Keep the test actor out. Save the first complete failure and stage. To isolate registration, change only Post Processing to 3.1.7. To isolate the vessel change, compare Alien Life 3.1.8 at fixed Post Processing. Reuse exact earlier results where applicable. If only MIR fails, compare 5.0.21063 on the same inputs before attributing a regression.
2. **Read the installed terms.** Compare all six finite predecessors and their continuations against the [earlier observations](mir5063-maintenance.md#qualification-and-preservation). Check prices, durations, pack identities and quantities, consuming labs, eligible recipes, effects and the 34 breeding recipients with five exclusions. Investigate any difference before revising expectations. The earlier engine saw 20 military packs where a cache example had 30.
3. **Separate payment from pricing.** Use a private projection of the [historical fixture](../../tests/fixtures/maintenance-pyblock-native/README.md) only after the baseline is understood. Pin the runner, dependencies, metadata and runtime version checks together. The proposed version checks accepted the intended inputs up to the first missing technology in a host double and rejected eight adverse selections. Try a fresh world and adding MIR to a copy of a world without it. Verify six ordinary completions, exact bills, one reward each, unrelated modifiers, queue and two cold loads. Its two-unit price and accelerated lab cannot prove published prices or existing investments.
4. **Protect existing worlds.** Start from fresh copies for an upstream-only change and a MIR-only upgrade at published prices. Check active and parked work on separate forces, repeated entries, owners and effects at entry, settlement and two cold loads. Pay the remainder once. For a pre-3.1.9 world with a delivery in flight, first check the [Biofluid migration](https://github.com/pyanodon/pyalienlife/blob/v3.1.9/migrations/3.1.9.lua) with only upstream changes. Require the intended fluid, amount and temperature to arrive exactly once. Keep a missing save or failed fixture selector distinct from a supported MIR regression.

### Concrete 5.1 vertical slice

Implementation is under way on `dev-5.1`. The [first architecture checkpoint](../progress.md#first-51-architecture-checkpoint) records the working subset. The table below gives acceptance criteria for the complete slice. Start the next session with a paid 5.0.64 worker or recipe save. The direct mining fixture exercises a different path.

The [verified 5.0.60 stable delivery](../progress.md#published-5060-final-planned-stable) closes the Factorio+ maintenance scope. The [5.0.64 maintenance release](../progress.md#published-5064-maintenance-release) is the current public upgrade anchor. Keep [5.0.62](../progress.md#published-5062-playable-save-upgrades) as an independent paid-work regression origin. Preserve the historical [first stable 5.0.58](../progress.md#published-5058-first-stable), [5.0.59 delivery](../progress.md#published-5059-final-planned-stable), and [87-request/17-subject reconciliation](../progress.md#post-stable-foundation-obligation-reconciliation) within their original scopes. WP-05/06 remains the first native acceptance decision. Authenticate a public 5.0 ZIP and a protected paid save, then verify the shared accounting rule on its actual transition. Freeze proposed identities, terms, capability bounds and independent native expectations before implementation. Disposition any failed preflight while preserving existing supported rights.

| Dependency and owner | Selected input and first implementation boundary | Independent acceptance / opposing boundary |
| --- | --- | --- |
| WP-05/06, MIG-06 through MIG-08: current readers and owned native work | Use the final-5.0 protected actual paid worker/recipe and separate competing-provider witnesses. Preserve the existing [saved ownership table](../architecture.md) and numeric source/edition parser, stable schema keys and exact historical producer masks. Move only genuinely equal operations into their existing owner; preserve distinct migration preparation, application and readback. | Authentic old saved effects/terms/ordered active and parked work and foreign enablement; on new actual minor finish a useful ordinary paid level and cold-reload twice. Oppose unknown producers, malformed records, moved provider/engine inputs and no-op unchanged records. No version-derived payment or blanket clearing. |
| WP-07/08, ECO-BZ: ordinary family and further provider instance | Start with exact previously valid data profile [bzzirconium Base q033](../../tests/profiles/bzzirconium-base-f210-2123.json), provider 2.1.14 (SHA `CC2B262CD4C042198317BF8BD2982D10BFFB9A736DB3A8B7137ED1922138080E`) and Factorio 2.1.23. Its actual archive declares ordinary productivity-permitted smelting `zirconia` (1 zircon → 2 zirconia in the named single-provider Base profile) and `zirconium-plate` (1 zirconium sponge → 1 plate). Propose a new bundled ordinary zirconia family by declaration and a second independent same-class zirconium-plate binding through the existing provider operation; first independently confirm native recipe terms, unlock, no existing owner and no alternate-product/catalyst duplication. Do not edit the Generator for either addition. | Use ordinary native labs with authored cost/science/cap, verify finite/infinite native identity and physical equal-input output (for proposed +10% step and 100 crafts: 200→220 zirconia and 100→110 plates independently). These are explicit proposed oracles, not current gameplay results. Oppose absent provider, denied recipe permission, already-owned product, changed chemistry/byproducts and the separate [Space Age q034](../../tests/profiles/bzzirconium-space-age-f210-2123.json) and six-BZ q021 closure; no broad coverage inferred from existing startup-only results. |
| WP-11, API-07: public independent infinite family | Use the [API extension contract](../../spec/api.md#planned-infinite-family-capability) and existing [SDK required/optional examples](../../sdk/README.md#canonical-consumer-examples). Build two independent companion-owned native recipes/families (unique companion namespaces, e.g. distinct one-output calibration recipes), one required and one independent same-class declaration; choose and freeze meaningful formula, science packs, native levels and cap with the actual consumers. Same constructor as bundled ordinary family; no private imports or callback/patch language. | Each pays an ordinary native formula level and produces independently expected additional physical output, exposes correct locale/icon/level/settings/cap/Library view, survives pending and paid save/2 cold loads and applicable minor and companion upgrades. Preserve old API1.0 two-consumer and optional absence. Reject invalid/duplicate namespace, unsupported effects/targets, cost bounds and foreign ownership before mutation; no synthetic arbitrary native state. |
| WP-03/06/07/08, expanded competing migration | Reuse the exact actual paid [F200 competing preference predecessor](../progress.md#post-stable-f200-competing-preference-preservation-on-published-5058) with plates-n-circuit-productivity 0.0.2 and real earned basic-plate effect, not an invented old source. Evaluate one explicit prepared provider-replacement adapter: authenticate the old producer, exact earned native effect vector and remaining work/price, determine independently whether a single equivalent MIR family and its level offset conserve those terms, and record the approved source frame before the foreign prototype can disappear. Decline a non-equivalent or ambiguous mapping. | Actual removal from that verified source, no duplicate effect, no more award than earned, unrelated current/parked/ordered/foreign rights preserved and ordinary successor payment plus two cold loads. Independently compare coexistence, removal/return with both providers and unknown/unprepared foreign-only loss; no inferred past payment/reconstruction. If no safe equivalent exists, retain explicit support limitation rather than introduce a general solver. |
| WP-09/10/11 and UI-03/PLAT-UI-01: external interface | Actual available UltimateResearchQueue2 2.0.9 (SHA `44122B6932C17B0809DF5A276BF5AC0F6F2A18E1786C17C3DBEAA23D5BC93262`) + flib 0.16.5 and 2.1.3 (SHA `7CCA7637BCEBC292D7A132E4D7D50F8565109138B608320D3FB63AC0EA3A4D48`) + flib 0.17.2 have the same public read-only `urq.get_queue(force)` returning an ordered list of native technology objects; their legacy queue-disable helper is a no-op in these versions. Use this exact optional upstream contract for an observed external queue projection in the Library, without private mod storage, queue mutation or replacing native research authority. Returned handles alone do not authenticate per-occurrence queued levels; display only observable identities/order/current native terms. | Actual English graphical client inputs in URQ and MIR with exact dependency-valid selection and two independent peer views, queue ordering, ordinary research, saved/reloaded state and optional-absent/no-interface/changed-interoperation opponents; existing MIR native Queue remains available. Keep closed-view work bounded and run affected original latency/retained-memory and active-runtime thresholds. No automatic external interface qualification from archive presence or headless research alone. |
| WP-12/13/14/15: integration and handoff | Use canonical source, named host controls, shared native fixture runner/ownership and exact merge/release procedures, not a new framework. Execute the [contributor handoff](../../CONTRIBUTING.md#maintainer-handoff) with another reader and independently recover one retained native evidence item, then obtain a separately authorized human release-deputy custody decision. | Record actual edit spread, removed duplicate decisions, peak output/time, independent clean-checkout package member/source verification and scoped tests. Exact candidate uses the stable anchor and every intervening public release separately on the four current upgrade engine families, plus applicable historical and cross-engine landmark matrix at the first new minor. Classify the first GitHub prerelease and first stable separately under the [stage policy](../roadmap.md#development-stages-and-publication). Internal preparation consumes no public version. |

### First paid-work comparison

Use the [research price study](research-costs.md) for the six stock boundaries, existing formula and override behaviour, proposed player choices and the opposing price-change trials. Keep initial price, subsequent growth and historical payment as separate decisions. Carry the protected inserter and worker cases into WP-05/06 before changing defaults in WP-07/08.

1. **Preserve a real origin.** Verify the latest published stable 5.0 F210 ZIP, currently 5.0.64, and the protected save, engine, dependencies and settings by identity and hash. If no suitable paid save survives, create one on the verified public package using ordinary labs and preserve it before upgrading a copy. Record levels, earned effects, original price and investment, ordered repeats, active and parked work, unrelated progress, enablement, ownership and Library preferences. Use separate controlled inputs where these states cannot coexist.
2. **Characterise unchanged callers.** Inspect `tests/Test-MIR5HostControls.ps1 -Plan`. Start with [worker history](../../tests/test_worker_storage_history.py), [recipe credits](../../tests/test_native_credits.py) and [native gun credits](../../tests/test_native_gun_credits.py). Keep the four 5.0.28 and 5.0.64 producer combinations across F200 and F210 in `test_current_paid_owner_survives_minor_update`. All four passed before and after the shared accounting change with pinned Lupa 2.6 and Lua 5.2. Require unchanged producer, owner, force state and zero native writes on compatible input. Keep the malformed and future-producer cases. The simulated version change exercises the reader only. Run the same focused controls after the change.
3. **Compare observations before counting.** Inspect [worker snapshots](../../source/runtime/worker_robot_storage.lua), [recipe observations](../../source/runtime/native_credits.lua), [gun observations](../../source/runtime/native_gun_credit_state.lua) and [existing work accounting](../../source/runtime/native_credit_work.lua). Test the [limits of shared counting](mir51-architecture-review.md#where-shared-counting-stops) below. Keep historical readers, cancellation authority, price decisions and write permissions separate.
4. **Qualify the change.** The callers now share the outstanding level count after admitting their own observations. Check each affected edition, including active work absent from the queue and parked progress after cancellation. Revalidate before writes and compare the actual result afterwards. Preserve the native evidence and any refusal before retiring temporary output.

| Independently established input | Expected behaviour |
| --- | --- |
| Empty queue, no current or saved work | Zero outstanding levels |
| One occurrence with 42% invested | One outstanding level, with its investment intact |
| Two occurrences with 42% invested | Two outstanding levels, original order and a single invested fraction |
| Cancellation retains 42% of an existing obligation | Retain that one obligation. With no prior right, cancellation grants nothing. |
| Current subject absent from an otherwise empty queue, even at zero progress | An ordinary worker snapshot refuses the mismatch. Recipe and gun observers count one. Recipe checks the name while gun checks the native object. Include a same-name, distinct-object double to catch a change in that distinction. |
| One waiting successor, no current research and zero current progress | Ordinary worker observation refuses. A worker finish callback can count the waiting entry without starting it. Recipe and gun counters each see one queued entry. Their actual completion handlers settle previously authorised work separately. |
| Sparse queue, foreign work, unknown producer or malformed record | Reject an incomplete queue. Preserve foreign rights. Exercise the specific refusal or deferral for unverifiable history. A queued notification alone cannot settle prepared worker work. |
| Invalid later force or stale plan | First invalidate the last force before a shared preflight and require no earlier mutation from the rejected operation. Separately change a queue or owner after preflight. Require fresh validation before the affected write. Protect every retained entry on a shared queue and show that an independent force can still progress. |

**Protected payment controls.** In the [2.1.28 upgrade archive](mir5064-maintenance.md#factorio-2128-upgrades), select the completed `5.0.21064` stages in `independent-readback.json`. Both save ZIPs passed hash and integrity readback. Preserve level 8 at 914,488 units, 1,008 active on one force, 12 parked on the other, queue order and bonuses without completion.

| Saved world | SHA-256 of completed save | Archived fixture ZIP SHA-256 prefix |
| --- | --- | --- |
| Base, `mir564-inserter-2128-r01` | `2A9F58A687D03FF761FF45B8DA846CDE5BB8432E64D20EE2B6D3D021D991280D` | `BB1322CF33C817F1` |
| Space Age, `mir564-sa-inserter-2128-r02` | `FED753E0C32C1801A7CD4E64C8999131822BF86E8D36636419781EACD3E9663E` | `EB8444B55DE94756` |

Both archived [actors](../../tests/fixtures/maintenance-inserter-native/control.lua) identify as 0.5.0 and accept only 5.0.21063 → 5.0.21064. Their bytes differ. Verify the full hashes in `custody.json`, retain the Space Age fresh-pack correction and bind a reviewed successor route to the actual packages. Use these copies to test unchanged pricing. Select a separate authentic worker or recipe origin for the paid completion. The ordinary mining save in that archive already completed its level on 5.0.64. Its original partial payment belongs to 5.0.63.

Run an isolated [local minor build](../development.md#local-development-builds-upstream-changes-and-advanced-forks) with the correct edition identity. For the Factorio 2.1 edition the current published origin is `5.0.21064` and the planned minor destination is `5.1.21000`. Verify the actual public origin again before execution. Retain earlier applicable paths and record any changed inputs. Record commit and ZIP hash for each build even when the displayed version stays constant. Start each upgrade from a fresh copy of the protected origin. Complete ordinary lab research, verify the remaining debit and resulting effect, save and perform two independent cold loads. Confirm a second reconciliation cannot award the effect again. Preserve every missing or failed result. Repeat on the exact frozen candidate unless the existing evidence rules establish applicability.

### Economics and player choices

After the unchanged paid-work comparison, test [one price decision](research-costs.md#resolve-one-family-and-keep-its-meaning) with an ordinary family, a finite continuation and an existing native owner. Reproduce old terms first. Keep [entry and growth trials](research-costs.md#separate-the-entry-price-from-later-growth) independent of preservation work. Review the [profile comparison](research-costs.md#compare-an-existing-setup-with-a-proposed-baseline) and [player workflow](research-costs.md#give-players-a-short-decision-path) before selecting new defaults. Treat proposed profiles, experiments and controls as design choices under the existing work packages. Record adoption, deferral and affected tests explicitly. A gameplay improvement cannot justify loss of an existing payment.

### Library measurement

Count declaration visits, queue reads and widget updates for the same fixed inputs before comparing native latency and retained memory. Keep the prepared index and static choices scoped to the configuration. Keep live queue facts within one unchanged render. Exercise repeated entries, unavailable observations, translated search, close and reopen, force changes, configuration changes, reconnect and two independent client views. Confirm closed views schedule no ongoing work. Keep the simpler implementation when extra caching fails to earn its memory or invalidation cost.

## Work packages

Package IDs below organize execution; they are not replacement requirement IDs. A package is finished only when its listed endpoint is evidenced. Implementation, host verification, native qualification, delivery and original-report resolution remain separate. Dependencies are semantic; independent ready work may proceed while one native job runs.

### WP-01: Current truth and existing work

**Priority:** start now; maintain throughout. **Owners:** documentation/integration. **Contracts:** `REPO-01..03`, `VER-01`, `VER-07..08`, `CONT-15/17`.

Reconcile the active PRs, original incidents and recent release facts in the existing authorities. Mark old current-candidate/worklist entries as historical rather than overwriting their observations. Retain all 87 original IDs/text/decisions and 17 subjects. A source route, archive signature or implemented feature is not a completed qualification. Consolidate equivalent open PRs only after comparing their unique commits, tests and evidence; retain a disposition for every unmatched obligation.

**Exit:** the current progress entry identifies released source, selected candidate or absence of one, owned work, exact remaining gates and next decisive action. TODO and roadmap point to this plan and progress. No original case is closed through a release umbrella, and no obsolete `.4/.5` instruction is active by accident. Existing #2503 is reconciled rather than discarded.

### WP-02: Queue preservation at every actual writer

**Priority:** affected preservation before stable. **Depends on:** current owner/PR inspection in WP-01. **Contracts:** `RUN-02`, `SET-03`, `MIG-01`, `VER-02/03/08`.

Adopt #2501's ordinary-cap setter counterexample and common readback path. Enumerate real queue writers/readers in caps, worker storage, recipe/gun credits, Imersite, finite speed and bootstrap; share only equal semantics. Preserve ordered repeated entries, active/parked research, original paid work and foreign disablement. The native setter can silently omit unqueueable research; success requires a verified resulting frame. Keep unavailable observations distinct from empty queues and handle setter reentry without detached ownership ledgers.

**Exit:** the prior implementation fails an independent retained-entry opponent; the corrected caller detects silent omission, reorder, duplicate loss and failed readback without reporting success. Positive cases preserve unrelated work and write only once where intended. Run the minimum affected native/save/cold-load sequence on the actual candidate; #2498's affected worker routes retain their own replay. The separate sparse-Lua-table audit probe remains a robustness question until native reachability is shown, not invented proof of a current player crash. Do not add speculative rollback or a universal queue journal.

### WP-03: Original incidents and historical recovery

**Priority:** required supported failures before stable; unavailable originals remain individually explicit. **Depends on:** affected repairs, not completion of all restructuring. **Contracts:** `MIG-01`, `VER-03/07/08`, `CONT-07/11/15`.

| Original case | Next discriminating work | Boundary retained |
| --- | --- | --- |
| [#1806](https://github.com/Julesc013/more-infinite-research/issues/1806), first paid mask | Locate original producer/provider/settings history and determine which surviving fact can authenticate rights. | A known Base route cannot authenticate unknown original paid state. |
| [#1871](https://github.com/Julesc013/more-infinite-research/issues/1871), Ferrum addition | Recover the original predecessor state; compare its owner history with the controlled provider sequence. | Controlled removal/return success is not original-case closure. |
| [#1942](https://github.com/Julesc013/more-infinite-research/issues/1942), native credits | Resolve the reported 230/233 archive closure and exact original recipes/references; retain distinct failing versions. | Reduced F200 physical output and all-family host tests do not qualify the missing F210 original. |
| [#1944](https://github.com/Julesc013/more-infinite-research/issues/1944), worker upgrade/fresh initialization | Split reporter routes, including the reported 157-mod history and each fresh-init operation; reuse retained inputs before requesting them again. | Fresh and historical ownership are different admissions. Another reporter's success does not close this one. |
| [#1959](https://github.com/Julesc013/more-infinite-research/issues/1959), SE extraction | Credit existing scoped native measurements; recover actual factory/settings for the reported discrepancy. | Prototype or representative extraction success is not original-factory verification. |
| [#1961](https://github.com/Julesc013/more-infinite-research/issues/1961), K2SE science | Identify exact recipes/profile and native productivity permissions. | Do not override upstream denial or claim all advanced cards from a tested subset. |
| [Freaky_Lord and DEMEMZEA](https://mods.factorio.com/mod/more-infinite-research/discussion/6af888ce0e266ead1a557049) | Carry the [verified 5.0.33 graphics predecessor repair](../progress.md#5033-paid-assembler-replacement) into the next qualified Factorio 2.1 package. Check each original save if it becomes available. | The controlled replays cover the named unchanged graphics archive and DEMEMZEA's listed selection separately. Keep both original reports open for their own applicability. |
| [Gamer433's unprepared 4.7.20002 upgrade](../progress.md#5033-hold-on-unprepared-space-exploration-recipe-history) | Use the verified local preparation route for the supported predecessor. It authenticates the original configuration and captures paid effects and work before Factorio builds the successor prototypes. The old cap record identifies the research and cap settings only. | The [opposing native replays](../progress.md#different-paid-histories-at-the-direct-upgrade-boundary) show two different historical bonuses becoming identical before successor Lua can read them. The [published prepared replays](../progress.md#local-preparation-of-the-protected-foundry-save) preserved both. A new direct admission needs an independent predecessor observation that distinguishes them. For later upgrades, keep paid effects and work in the existing saved records before changing recipe membership. |

Retain DEMEMZEA/imkas's exact successes and changed-dev applicability; Jivaii/Sandeep's distinct initialization cases; and Driku's nondefault **2x research-cost** boundary. Preserve `SCI-UNLOCK-01`, `SCI-RESEARCH-01`, `COMP-TRUE-NUKES-01` and `MP-JOIN-01` in their existing ledger. Reporter silence is not acceptance.

**Exit per case:** original symptom and custody; old failing behavior; independently specified correction; applicable original candidate/native paid completion and save/client observations; verified delivery, or a precise unresolved/support disposition with the missing input named. Never guess lost rights to remove a refusal. Missing one case's inputs does not halt unrelated ready work.

### WP-04: Bounded diagnostics and usable support

**Priority:** independent low-cost repairs alongside preservation. **Contracts:** `RUN-04/05`, `VER-08`, `CONT-16`.

Complete the large-modpack diagnostic roster without truncating through a UTF-8 value or hiding the decisive owner/version. Distinguish required internal hooks from optional integrations; a required missing restoration interface must not silently disable its behavior. Recheck the catalogue's documented lifetime and malformed spoilage-state reachability before changing either contract. Include the available operation, source/engine/owner/schema, stable error category and relevant observed/expected values. Full settings, private paths and saves remain explicit support exports, not automatic telemetry.

**Exit:** focused formatter/contract opponents fail on the old source and verify deterministic bounded output, omission counts and missing-versus-empty behavior. A diagnostic-only change does not claim save repair or trigger an unrelated native campaign. A player can report a symptom without designing a test matrix; maintainers use existing custody and own diagnosis. A one-line report carries available decisive facts, never pretends to reconstruct absent history.

### WP-05: Record compatibility and minimal provenance

**Priority:** first compatible minor transition. **Contracts:** `MIG-01/02/06/07/08`, `RUN-02`, `API-01`, `CONT-11/14`.

Exercise the existing numeric edition and version reader against real previous-minor records. Correct it only if a supported case demonstrates a defect. Module movement alone requires no schema increment. Keep deliberate historical producer bounds fixed where they authenticate a genuinely different format. Inventory every persisted record's creator, reader, writer, schema, cleanup and force/player lifecycle. Capture only the authentic facts needed for the next supported transition before they disappear; preserve original price/effect/setting provenance where required. No recurring full-history mirror or generic mutation journal.

**Exit:** actual current-record host controls accept compatible same-major/minor progression and reject unsupported future schemas or forged owners with zero unauthorized writes. Qualify the real future package when it exists; simulated metadata is not native 5.1 evidence. Save/configuration/repeat/cold-load behavior is idempotent. Published migration filenames and existing readers survive. The ownership table includes worker route, native owner, provider removal, engine checkpoint and SE policy records as well as existing state.

### WP-06: Worker and shared native-work boundaries

**Priority:** first structural implementation after the relevant counterexamples/frames are preserved; continue in bounded slices. **Depends on:** WP-02 and WP-05's contract, not a big-bang rewrite. **Contracts:** `ARCH-02/07/10/12`, `RUN-02/03`, `MIG-01`.

Separate frozen origin readers, current observations, admission, native application and operator/lifecycle commands behind the existing worker entry points. Move family policy out of bootstrap where it obscures event composition. Reuse queue/paid-work primitives in other actual consumers only after comparing their full semantics; worker economics and provider-specific history do not become Generator responsibilities. Ordinary completion should observe only the affected force/family when valid; configuration still preflights every affected force before dependent writes.

Explicitly settle provider removal -> force merge/reset while absent -> provider return. Define source/destination ownership, archival remapping/retirement and repeated application using native evidence; do not assume bonuses or histories add. A deleted/reused force index must not revive another force's work.

**Exit per slice:** one reason to change is isolated, the old duplicate active implementation is removed, callers retain their public/saved identities, adversarial histories still differ correctly, and applicable configuration/completion/provider/force/save/client cases pass. Native mutation retains pre-write revalidation and post-write observations. Record logic/declaration/import/state/work deltas; fewer files or shorter functions alone do not complete the package.

### WP-07: Current declarations and compatibility composition

**Priority:** fix required supported behavior before stable; wider additive integrations follow the roadmap. **Contracts:** `ARCH-06/09/10/12`, `COMP-01..03`, `SET-01/04`, `CONT-01/02/04/05/12`.

Consolidate current identity/settings facts that must change together, equivalent recipe/product validators and reusable native cost/science operations. Keep tuple/named ingredients, catalyst/probability, difficulty and return-value differences explicit until equivalence is proven. Replace incidental packaging-floor, icon or table-order predicates only when they are not part of the required economic/ownership contract. Harmless rename/order/cosmetic opponents and truly changed economics must produce different decisions.

Maintain dependency-valid, meaningful profiles for Base/Space Age, AAI, K2/K2SO/K2SE, SE, Bob/Angel/BobTech/Bob-core, BZ, Py, Armor, ATAN, IR3/IR4, planets, OmniAB and RIC according to their actual ledger decisions. Keep K2SO separate from K2SE, Bob alone separate from Bob+Angel and named supported subsets separate from full suites. Preserve the six OmniAB and eight RIC obligations, including exclusions and unpromised feasibility work.

**Exit:** adding an instance of an existing family/adapter changes declarations, activation and focused tests/docs without a new Generator or runtime mod-name branch. Verify useful research, ordinary effect/physical output, progression and applicable transition/Library behavior; load success alone does not establish compatibility. An unsupported existing identity is preserved or receives its explicit supported transition, never silently discarded to improve speed.

### WP-08: Product, settings and historical parity

**Priority:** all applicable delivered/accepted replacement behavior before stable. **Contracts:** all `CONT-01..16`, `SET-01..04`, `VER-07`.

Reconcile actual historical output, intended settings and test expectations by existing IDs. Finish #2502's native dropdown rendering and fallback/translation checks for the 110 visible values. Determine the two conditional assembling-machine/lab manufacturing families' actual old target/profile output and withholding decisions before restoring or retiring them; their hidden setting IDs alone do not establish universal lost functionality. Preserve science retirement, accepting-lab checks, early/late stages, native owners, cap-zero semantics, nondefault costs, icons, locales and the full authored README.

Retain useful physical outcomes for productivity, machine/module effects, efficiency/speed/quality, recycling, pipeline extent and receiver limits. Check repair, agriculture and spoilage at their actual global/force scope, useful rate, external-writer boundary and remove/readd/clone/destroy/load/client lifecycle. Preserve earned-above-cap and native gun/Tesla/module/cannon/mining/inserter and other admitted continuation obligations. Do not make a negative or upstream-withheld feature appear supported to meet a count.

**Exit:** every existing request/continuity obligation has a current implementation/verification mapping or its preserved explicit accepted/deferred/rejected/upstream/unavailable disposition. Delivered applicable behavior cannot be deferred merely to ease stable. Unadopted weapon-range/health/stack/fuel/queue ideas, required feature-pack splits and default permanent downsides are not silently promoted into stable promises.

The 7 December maintainer direction also requires a complete visible startup-settings audit before stable: ordering, grouping, labels, values and help must be coherent with the Library's setting views, and all supported locale keys, placeholders and terminology must be reconciled. Preserve identities and value semantics unless the actual defect requires a reviewed correction. Verify the actual affected native output and English graphical presentation, with separately labelled localization regressions.

### WP-09: Research Library ownership and interaction

**Priority:** existing correctness/interaction before stable; structural extraction as needed. **Depends on:** relevant native readers in WP-02/06. **Contracts:** `RUN-04/05`, `CONT-10`, #1768.

Preserve the accepted stable window, split browse/detail view and narrow fallback, continuous lists, search/dropdowns, localized discovery, availability reasons, effective settings/provenance, personal state, exports and native research handoff. Complete exact-current input, translation, selection/scroll/focus, reconnect and host-restart applicability. Separate per-player state, view projection, translation lifetime, rendering and event orchestration when an actual change/safety boundary warrants it. Any chosen directory move is a separate semantic-neutral operation with import/package checks; no six-file scaffold is required to qualify the existing UI.

**Exit:** two real clients with independent views/languages retain the specified behavior across open/filter/export/close/rejoin/restart. Failed observations display unavailable rather than a convincing zero; recovered observations restore counts and repeated positions. Closed/cleaned views schedule no ongoing Library work; settled views do not repaint merely because they exist. Coalescing refreshes or caching immutable text has explicit invalidation and preserves input responsiveness. Performance conclusions belong to WP-10.

The 7 December maintainer direction makes the visible product review a stable gate as well: all tabs/views, ordinary/narrow layouts, alignment, details/science readability, empty states, startup/Other options consistency and actual usage must receive an explicit English visual and interaction verdict. Fix real layout/functional issues, not just capture screenshots. Keep the original accepted behavior, actual client evidence and complete locale support.

### WP-10: Performance and bounded resource evidence

**Priority:** existing stable gates; optimize only demonstrated cost. **Contracts:** `PERF-01..06`, `VER-05/06`, `CONT-09/10/13`.

Credit already accepted exact startup, Foundation III update/load/soak and API observations without relabelling them current. Bind final applicability by consumed inputs. Repair Library A/A repeatability and restart/save/client attribution before scoring candidate memory or latency; unexplained baseline drift establishes neither a leak nor a pass. Preserve the responsive-menu objective of at least 50% less MIR-added time where the denominator is meaningful, with separately reported total seconds and unchanged product scope.

Measure matched startup, load, update, first/warm Library open, search/translation bursts, post-close retained memory and necessary scripted work. Vary active definitions, unrelated recipes, forces/players and scheduled entities separately. Keep fixed-seed work counts separate from native timing; no hardware clock controls gameplay. Record host preparation, historical fetch, control runtime and native orchestration time separately to target developer-loop cost. The existing runner/governor owns execution and restoration; use one heavy native workload per admitted machine and do not duplicate an active assignment.

**Exit:** predeclared valid controls/tolerances and independent results for the claimed exact candidate; known unexplained variance remains unscored. Reuse unaffected observations under their original identity. No minification, reduced feature set, weakened queue/history checks, unsupported progress bar, or extra permanent polling to make numbers look better. Official lifecycle documentation supplies no general mod-owned loading-bar percentage callback; use bounded phase logs and measured work instead.

### WP-11: Useful public MIR API and SDK

**Priority:** preserve the released API throughout 5.0.x; implement the qualified additive extension programme in the integrated 5.1 platform. **Depends on:** WP-05/07 contracts and relevant WP-02/06 operations. **Contracts:** `API-01..07`, `VER-05/06`, `CONT-14`.

Use the [5.1 integration coverage matrix](../../spec/api.md#proposed-51-integration-coverage) to account for all supported internal research services, provider bindings, Library participation, diagnostics and developer examples. Start with a real independently named companion mod that adds an ordinary infinite productivity family using documented public/native interfaces only. Define the smallest capability needed for native formulas/levels, effect targets, icon/localization, native settings-stage definitions, effective tuning, cap/Library participation and dependency/load-order behavior. API version/capability changes must advertise what is actually implemented. Existing finite API 1.0 inputs/results and absence guards stay compatible. Data calls retain their documented immediate-stage operation rather than queuing work for a MIR finalizer that may already have run.

Extend the proof to genuinely different consumers: an ordinary native bonus, finite-to-infinite continuation and an explicitly admitted provider/earned-work transition where required. External data never grants ownership of another mod's saved state. Use the same supported internal constructors/operations, not a second external implementation or unlimited prototype pass-through.

**Exit per capability:** complete public contract, executable example/types and independently authored conformance for defaults, nondefault cost/cap, disabled settings, meaningful ordinary output, supported stage ordering, MIR absent, old consumer, conflicting/invalid input, upgrade/save/cold-load and actual two-client boundaries where affected. Native formulas remain native. Specify removal/deprecation behavior before claiming it. Unknown legacy consumers remain unknown; an unconsumed preview does not become a second platform. The first working example opens the review. Before beta, require a second author to complete the SDK-only exercise, close missing ordinary capabilities and record residual target and ownership limits. Freeze the implemented interface only after testing distinct consumers.

### WP-12: Portable tooling with one owner per task

**Priority:** bounded independent improvements throughout; no wholesale language rewrite before preservation. **Contracts:** `REPO-02/03`, `VER-01/06`, `CONT-17`.

Inventory real entry points/callers. Consolidate portable packaging, changelog/release utilities, plan selection, result analysis and reusable process mechanics under Python where replacement reduces duplication. Retain narrowly justified Windows input/process and player-report adapters; do not make players install Python solely to report a bug. Current PowerShell entry points continue until a reviewed replacement exists. Temporary wrappers delegate and own no second plan or policy.

Migrate the host-plan owner only with exact ordered selection, isolated subprocesses, explicit runtime requirements, exit/failure behavior and bounded per-control timeout/cancellation preserved. A non-Lua selection should require only its actual dependencies. CI must install the interpreter before invoking it and bind the implementation/plan, not merely the wrapper hash. Consolidate duplicated historical-fetch declarations while retaining exact commits and each job's isolated checkout. Use the existing dispatcher; do not add a scheduler or giant command framework.

**Exit per seam.** Actual Linux invocations demonstrate the affected preparation, child identity, timeout and output bounds, cancellation, terminal status, restoration and custody. Remove superseded active duplication. Check changed Windows adapters under Windows when making a Windows-specific compatibility claim. Preserve unique receipts, protected originals and the difference between timeout, unavailable, pass and fail. Document implemented commands.

### WP-13: Independent, smaller test support

**Priority:** affected regressions mandatory; support cleanup in bounded slices. **Depends on:** named invariant/consumer. **Contracts:** `VER-01..03/05..08`, `ARCH-12`.

Move reusable construction out of executable sibling test modules and mutable global injection into explicit builders with runtime/source inputs. Reuse existing conversion helpers after comparing sparse arrays, cycles, boolean/numeric keys and failure semantics. Expected science/cost/effect/ownership results stay independently specified or frozen from authenticated historical evidence; never generate the oracle from candidate declarations. Reconcile the retired gear-slice runner's assertions with surviving fixtures or a reasoned historical disposition.

Choose behavior equivalence classes and targeted event sequences rather than all mod combinations. Include relevant fresh/earned/current/parked/queued states, add/remove/readd/replacement, changed price/settings, force lifecycle and cold loads. Deliberate bounded mutations must be detected on high-risk changed rules. Run affected controls first through the actual plan; required CI still applies. Do not impose a new permanent all-repo campaign for every formatting edit.

**Exit:** less setup/policy duplication with the same independent obligations and correct failure sensitivity; old broken implementation still fails. Count assertions only as host scope, never as native coverage. When an oracle was wrong, record the independent reason for correcting it and retain the adverse observation.

### WP-14: Documentation and source atlas that stay useful

**Priority:** current entry points in this change; deeper consolidation alongside touched work. **Contracts:** `REPO-01..05`, `CONT-15/16/17`.

Route contributors through a short current task -> owning contract -> owning source -> actual test command. Keep requirements in specs, implementation facts in source, independent expectations in tests, procedures in development, current execution in progress and original decisions in the existing ledgers. Replace stale active summaries with links; preserve dated evidence through exact Git/artifact references. Do not import all 19 supplied files as another active audit estate or append every terminal transcript to current guidance.

Retain the useful source atlas: intuitive tree, size distribution, dependency navigation, desktop/mobile behavior and downloadable source inventory. Refresh snapshots atomically at one exact commit; mixed-revision views are invalid. Identify literal/static analysis limits, current snapshot identity and offline versus live-network refresh separately. Prefer one reproducible developer extraction path, outside player ZIPs; no runtime catalogue dependency.

**Exit:** working entry links and real clone/build/selected-test/API examples; no duplicate writable acceptance authority; source atlas downloads match displayed revision and live refresh is claimed only when observed. A completed audit finding has an owner/task/disposition instead of surviving as a misleading present-tense paragraph. Preserve full README/catalogue/troubleshooting, licenses, locale keys and complete release histories.

Before stable, the maintained README and player/developer entry guides must be evergreen MIR5 material: concise sections, useful tables and contents links where long, English default, one logical paragraph line under GitHub wrapping. Preserve the useful catalogue, settings, examples and troubleshooting; route retired MIR4 implementation detail to its immutable historical source rather than maintain obsolete active procedures. Do not claim stable before the release verdict.

### WP-15: Edition qualification and repeatable releases

**Priority:** final stable gate and every subsequent release. **Depends on:** applicable WP-02..14 evidence; optional restructuring is not an extra veto. **Contracts:** `VER-01/03/05..08`, targets/delivery, `CONT-13/16/17`.

Keep nine stable edition subsets (F013-F017, F100, F110, F200, F210) distinct from the 17 distributed archives and best-effort extras. F018 retains its limited experimental scope and declared floor. Confirm actual installed engine/mod hashes, exact minimum Base floor and modern/historical adapter behavior. A 2.1 minimum is not proof of every later patch. Preserve published archive bytes, migration names, tag identities and historic receipts.

Build one coherent candidate and assemble independent verdicts for feature parity, supported-profile usefulness, migration/client safety, performance improvement, non-regression/determinism and package/delivery identity. Record reused evidence with its original identity plus the consumed-input argument; execute changed/uncertain paths. Review release notes and support limits against those verdicts. Continue using the existing package/freeze/release tools, administration and immutability checks, full draft inventory, anonymous hash readback and primary delivery procedure.

**Exit.** Apply the [5.1 release policy](../roadmap.md#development-stages-and-publication) to the actual candidate. Review progress at 18:00 Australia/Sydney and keep urgent 5.0 maintenance independent. Check the numeric source version against actual public releases at freeze. Internal builds consume no public version. Agent-managed publication remains GitHub-only. The maintainer owns Portal upload and readback.

Repository readiness is also an explicit stable obligation: retire completed non-permanent branches and disposable worktrees, reconcile redundant build/test/caches across all three machines and leave clean synchronized primary source with verified delivery. Confirm exact merged PR/head and actual local worktree state, preserve unmerged/dirty/unique commits, original saves and active/adverse evidence, retain one verified copy and locator before duplication retirement, and account for reclaimed/retained bytes per volume. A branch name or old output directory alone is not authorization to destroy unique work.

### WP-16: Release visibility and growth research

**Priority:** separate non-blocking research; not a product release gate. **Source:** supplied release-cadence analysis.

Preserve the intended question about genuine update timing, visibility and acquisition, while discarding unsupported certainty. Validate Portal counter semantics, edition effects, API/rendered ranking delay and sampling permissions before collecting a bounded timestamped series. The official API describes `downloads_count` as downloads; neither that field nor a screenshot establishes active users, unique new users or causal growth. Preserve release quality, publicity, audience trends, competition and timing selection as confounders.

**Exit of research design:** an explicit metric/data dictionary, rate limits/backoff and retention, reproducible genuine-release observations, preregistered comparison and uncertainty/out-of-sample checks. Earlier screenshot-derived ratios, release markers and decay estimates stay unverified exploratory associations. No meaningless rank-refresh releases, hidden telemetry, automatic scheduled collection or change to safety gates is authorized by this roadmap. Further forecasting/optimization follows only useful evidence.

## Complete continuity routing

This is a routing map, not a claim that the subject is finished. Update existing subject/request evidence when work lands; do not replace their original fields with this summary.

| Existing subject | Work packages |
| --- | --- |
| CONT-01 catalogue/IDs/effects | WP-07, WP-08 |
| CONT-02 stages/native owners | WP-02, WP-06, WP-07, WP-08 |
| CONT-03 settings/precedence | WP-07, WP-08, WP-11 |
| CONT-04 product targeting | WP-07, WP-08, WP-10 |
| CONT-05 science/labs | WP-07, WP-08, WP-03 |
| CONT-06 overrides/physical outcomes | WP-08, WP-10 |
| CONT-07 caps/paid work/foreign state | WP-02, WP-03, WP-05, WP-06 |
| CONT-08 global contribution scope | WP-06, WP-08 |
| CONT-09 agriculture/repair lifecycle | WP-08, WP-10 |
| CONT-10 Research Library | WP-09, WP-10 |
| CONT-11 persisted history/migrations | WP-03, WP-05, WP-06 |
| CONT-12 bundled integrations | WP-07, WP-08 |
| CONT-13 engine editions | WP-10, WP-15 |
| CONT-14 API/legacy consumers | WP-05, WP-11 |
| CONT-15 original requests/incidents | WP-01, WP-03, WP-08, WP-14 |
| CONT-16 authored player material | WP-04, WP-08, WP-14, WP-15 |
| CONT-17 evidence/artifact custody | WP-01, WP-12, WP-13, WP-15 |

All 87 request records remain in [their existing ledger](../../spec/programmes/community-requests.json). Route UI-01..04/PLAT-UI-01 to WP-09; PROG-01/PIPE-01/K2-01..07/BA-01..16/ECO-*/OAB-01..06/RIC-01..08/SIF-01 to WP-07/08; FLUID-*/NATIVE-01/REPAIR-02 and the other capability proposals to WP-08 under their existing decision; DEV-01 to WP-12/14; DLC-01 and the four named crash/multiplayer records to WP-03/08/15. RIC-07 remains a feasibility probe. `MODE-01`, `PACK-01`, upstream-limited and deferred requests retain their actual dispositions. A count of 87 records or 17 partial subjects is not a completion percentage.

## Execution contract and stopping conditions

The integration owner selects one bounded outcome with existing requirement/incident IDs, exact inputs, permitted files, independent expected result and cheapest decisive checks. Use root plus at most two explicitly owned workers, with one heavy native assignment per admitted machine. One reviewer checks semantics independently; routine hashing, parsing and polling use ordinary tools. Worker assignments and queued jobs require actual acknowledgement, not an assumption that a comment starts an agent.

For every change record: problem/invariant; present/absent/foreign/invested boundaries; implementation and removed duplication; code/data/import/state/work cost; host result; applicable native/result reuse; independent review; remaining uncertainty; delivery status and next concrete action. Existing PR fields and progress are sufficient. Do not build a new governance platform, demand repeated approvals already covered by standing authorization, or reset another contributor's work to a planning commit.

Each stable candidate has a finite stopping rule: applicable stable obligations and selected supported failures have adequate coherent-candidate verdicts; unavailable historical routes have their permitted explicit support disposition; exact artifacts are verified and delivered. The designated final 5.0 release additionally closes the existing foundation scope in the roadmap. The first 5.1 stable qualifies its selected integrated platform scope and applicable landmark matrix. Optional further decomposition, wider unadopted capabilities and growth research do not veto an independently qualified maintenance release. An applicable delivered feature cannot be removed from a gate by moving its task to a later milestone.

Four maintenance demonstrations assess whether the design improved: add an ordinary built-in family by declarations; add a provider instance through an existing adapter contract; ship an independent ordinary infinite-family consumer through public capabilities; and advance a compatible source minor without losing saved rights. Measure edit spread and remaining policy duplication. These demonstrations remain open until recorded against actual inputs. Pair them with the [maintainer handoff](../../CONTRIBUTING.md#maintainer-handoff) to establish that another person can sustain the product.

<a id="first-public-510-decision"></a>

### First stable 5.1 decision

Keep the existing work packages as the scope record. Review the following outcomes together before promoting the release. Each required result needs an exact evidence reference or a permitted, justified equivalence to an earlier execution. A missing, failed, unreviewed or inapplicable test supplies no passing result. Record scope decisions separately from test outcomes. Hold release while any required result is unresolved.

- Demonstrate all four maintenance exercises above. Reconcile the [5.1 integration matrix](../../spec/api.md#proposed-51-integration-coverage) with tested capabilities, exclusions and SDK deliverables. Finish the shared preservation, BZ, public companion, provider-transition and read-only external Library cases against their named acceptance and refusal conditions. Verify the SDK from an independent checkout, including the old consumers and optional absence.
- Close the selected Library efficiency work with measured results and preserve gameplay, settings, translations, client interaction, determinism and the existing performance and memory thresholds. Reconcile contributor handoff, support limits, tooling, documentation and active review branches. Keep custody delegation with its human owner.
- Freeze the integrated candidate and record the actual origin list under the [release-tier matrix](../../spec/migrations.md#release-tier-upgrade-matrix). Cover all four routine engine lines, the applicable historical and cross-engine landmarks, all nine stable editions and the complete distribution inventory. Retain failures and original evidence. A changed input reopens the dependent decisions.
- Obtain independent review of the exact candidate and the required checks. Reconcile intentional changes on `main` before promotion. Follow the [publication procedure](../development.md#github-publication-after-a-reviewed-verdict) for checked promotion, tagging, public asset verification and primary delivery. Record post-publication checks only after observing them. The maintainer reconciles the identical eligible Portal ZIPs separately.

## Sources and intake custody

The [source inventory](../../spec/inventory/sources.json) retains the names, sizes and SHA-256 identities of all 19 supplied inputs plus their evidence classification and this plan's intake source. The source atlas and 51-row question reconciliation are explanatory projections, not a second feature ledger. Original attachment bytes remain unchanged; they are not imported into player source or made mandatory contributor reading.

Primary project references: [intake source](https://github.com/Julesc013/more-infinite-research/tree/cf9403eccd42192b4049a3ada4634f5aba4b98d0), [published release](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.27), [current open work](https://github.com/Julesc013/more-infinite-research/pulls), [Portal observation](https://mods.factorio.com/mod/more-infinite-research). Official engine references inspected on 28 November 2026 served version 2.1.25: [data lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html), [LuaForce queue/force lifecycle](https://lua-api.factorio.com/latest/classes/LuaForce.html#research_queue). These documentation observations do not establish native results or every historical engine's behavior. [Portal API metric documentation](https://wiki.factorio.com/Mod_portal_API#Result_Entry) supports the metric-semantics caution in WP-16.
