---
title: "MIR5 completion and long-term engineering plan"
status: current
applies_to: "MIR5 completion and compatible 5.x development"
audience: maintainer-and-contributor
doc_type: implementation-plan
owner: mir-maintainers
last_reviewed: 2027-01-01
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-completion-work-packages
---

# MIR5 completion and long-term engineering plan

## Decision and scope

Complete MIR5 and evolve it through compatible 5.x releases. Preserve its native research model, deterministic Generator, shared edition source and public identities. Judge complexity across the entire path from selection through publication and use. Concentrate redesign on ownership, saved-work preservation, cohesive feature boundaries, useful public extension capabilities and a simpler developer loop. Reduce duplicated policy and unnecessary work; do not reduce the product, erase history or hide complexity in a large data interpreter to obtain a smaller line count.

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

1. Name the responsibility, its owner, readers/writes and actual second consumer or safety boundary before extracting it.
2. Preserve public entry points and saved identities behind a small facade while moving one cohesive responsibility at a time.
3. Keep historical readers separate from live operations and independently frozen expectations separate from candidate declarations.
4. Do not combine mechanical relocation, behavior correction and performance optimization in one opaque change.
5. Delete the superseded active implementation after callers move and equivalence is established. Preserve necessary historical Git/artifact references; do not leave a permanent dual system.
6. Measure changed authority count, edit spread, imports, work, allocations and state in addition to LOC. A necessary correctness fix may initially add code.

<a id="catalogue-coverage-before-minor-integration"></a>

## Catalogue coverage by release

**Revised maintainer decision, 1 January 2027.** Target 5.0.67 as the final stable 5.0 release. Move directly to 5.1.0 after the [handoff test](#handoff-test-for-51). The [maintenance scope](mir51-research-audit.md#what-enters-the-final-50-release) covers the two metals, narrow Tin, all four electronics, supported blockers and independently qualified bounded extras. Finish the [wider catalogue and switch work](mir51-research-audit.md#catalogue-and-switch-work-in-51) under WP-07/08/09/13 before 5.1 stable. Keep [#3313](https://github.com/Julesc013/more-infinite-research/pull/3313) separate until the integration comparison is reviewed. Preserve the [nine stable editions, experimental F018 and build-only F006–F012](../../spec/targets.md) at their current support levels through 5.1. A later support floor requires explicit evidence and a separate decision.

### What counts as restored

- Begin with the player’s promised product, setting or native bonus. Match an actual usable process and the full effect vector. A new uniform family normally starts at one. Extend an existing verified finite chain at its true successor. Retain a verified equivalent infinite owner. An occupied ID alone establishes none of these benefits.
- Every new or restored MIR productivity family has an attainable native repeatable stage, the seven effective controls and a useful factory result. Preserve public IDs, valid imported values, old bills, existing direct, narrow and combined histories, active and saved science, queue order, earned rights and foreign disables. Treat a user maximum, an engine limit and the end of useful output separately. Verify the last partial reward and the first useless payment.
- Record the comparison by edition, exact selection, item or fluid, recipe, unlock, beneficiary, payer, stage and force. Reconcile the native tree, working factory, Library, profile and API. An accurate explanation satisfies the need for a reason. Only an actual playable benefit counts as restored. Count an equivalent external reward separately. Keep a missing or unsafe route visible as an outstanding gap.
- Qualify the [material and settings review](mir51-research-audit.md#remaining-material-work) independently of the release split. Reconcile BA-01 through BA-16 and PROG-01 against the [original ledger](../../spec/programmes/community-requests.json). At each freeze list the exact profiles and visible controls under review. Require playable coverage for the four electronics and the named metals from .67 onward. Close each of the twenty materials where safe by 5.1 stable. Identify the precise failed invariant for any withheld route. For every other ineffective switch, restore its promised benefit, identify the actual external owner, demonstrate the separate setting action or explain the real restriction. Reconcile changed terms and new unsafe cases before the affected freeze. Further product discovery by class belongs to future intake. A name match, a theoretical yield or a passing previous version is insufficient. The [research audit](mir51-research-audit.md) identifies the controls and counterexamples.
- For the price study, compare the time the benefit first becomes usable, units of each pack, lab time, output per input, effect already supplied by the machine, permitted recovery and the last representable useful purchase. Choose new prices only after comparing the closest existing policy, a stage-appropriate alternative and independent factory outcomes. Record why a default was selected, its settings and what a future reader must preserve. Keep existing prices and the failed lower-price witness. An explicit opt-in still requires a safe upgrade. Do not change current defaults through a declaration refactor.

### Which results can close a release

Keep one record per promised selection, family and process in the applicable [progress evidence](../progress.md#coverage-baseline-for-the-two-releases). A row starts unknown. Record identity, tested scenario and result separately from explanation, introduction into a branch, delivery and reporter confirmation. One cited receipt can cover several rows when it checks each independently.

| Observed result | Evidence and disposition |
| --- | --- |
| Working through MIR | Show the reachable first and next purchases, actual incremental reward, repeatable stage where promised, settings and retained rights. Count as restored only when the new route is proved against the missing or defective precursor. |
| Supplied externally | Verify actual owner, eligible effect, access and MIR control semantics. Retain the foreign award and count this as external coverage. |
| Disabled by choice | Verify the exact off control, retained entitlements and reversal. Also test on. An intentionally disabled case cannot satisfy the positive case. |
| Limited or exhausted | Show the last partial or full benefit, next refusal and whether a maximum can be lifted. Keep the native ceiling distinct from the player setting. |
| Unavailable | Give the failed fact, player impact and safe behaviour. A promised route stays open. A genuinely impossible case needs the failed comparison, explicit scope decision and a condition for reopening. |
| Unknown | Record missing or conflicting evidence and the smallest decisive observation. Never award a pass by default. |

A scripted control needs its documented action in the actual world. A setting may affect only MIR’s contribution to a surviving upstream offer. Explaining a gap satisfies the explanation requirement alone. For each release require all its positive cases and resolve applicable supported blockers. At .67 handoff separate what shipped from the named outstanding catalogue work. Require every promised safe process and every other visible ineffective control to be resolved before 5.1 stable. Only the maintainer can accept a change in promised scope.

### How much redesign belongs in maintenance

Use WP-07/08/13 to share the minimum operation used by real new cases. A second board or plate with the same semantics should add a declaration, presentation data if needed, and independent expectations. Prefer ordinary Lua tables. Keep separate public admission and privileged preservation logic. Reuse the small native constructor and Generator. Verify the old positive and adverse cases before deleting displaced selection, price, catalogue or runtime logic. A new research category must justify any new behaviour and cost.

| Decision | Source of truth and consumer test | Scope limit |
| --- | --- | --- |
| What can be requested? | Small family identity, supported targets and defaults supply startup fields. An imported zero or false survives. | No recipe scan during settings. |
| What can be installed? | Check the named producer, effect, owner, real unlock and science against the selected environment. Preflight the complete local family and publish once. | Keep discovery, recursive traversal and ecosystem policy outside the Generator. |
| What is installed now? | Compare the final native prototype, its provenance, stage and actual effects. Use the same facts for the cap, Library and API. | A startup decision cannot identify a force’s prior investment. |
| What was earned or paid? | Reconcile real force state and earlier evidence only at the applicable transition. Verify the result including queue and other forces. | No ordinary reward polling, authority inferred from the current owner or unrestricted rewrite of another mod’s research. |
| How is an exception explained? | Give the affected process, failed fact, observed owner or limit and safe action. Protect unrelated play when rights survive. | Refuse an unsafe transfer before writes. Preserve evidence even when the later outcome is good. |

### Handoff test for 5.1

Before moving `dev`, verify final 5.0.67 on its actual delivered release ID, commits, trees, package hashes, [catalogue outcomes](#which-results-can-close-a-release) and adverse evidence. For .67 the routine origin is currently 5.0.66 on Factorio 1.0, 1.1, 2.0 and 2.1 independently. Recalculate at freeze. Add the [landmark matrix](../../spec/migrations.md#release-tier-upgrade-matrix) for the final 5.0 stable, including applicable MIR 1–4, cross-engine bridges and edition obligations. Declare final only after qualification. Capture which controls each .67 package actually offers and the precise missing comparisons for 5.1.

The first stable 5.1 release qualifies independently against the delivered final 5.0 on those four lines, any intervening public releases, the applicable landmarks and the [upgrade cases](#upgrade-and-removal-cases). A lab-paid private integration test is the entry proof for moving development. It cannot substitute for the final tests on the release bytes. No public stepping-stone release is required by this plan.

1. Re-read both heads, merge base, open reviews and dependent jobs. Start a disposable reconciliation branch from the actual minor head. Bring accepted `dev` history forward with ancestry and each repair’s failing test. Preserve [#3313](https://github.com/Julesc013/more-infinite-research/pull/3313) and contributors’ original commits. Resolve real conflicts against current files. Review automatically merged paths too.
2. Preserve metal and electronics identities, prices, settings, owner checks, worker and laser history, cap repairs, Library selection and fixture identities. Reconcile minor changes to arithmetic, science, cost, catalogue, Generator, events and Library. Test the combined result against both parents. Equal settings or a conflict-free merge can hide a missing technology.
3. Run the frozen maintenance comparisons and [first paid upgrade](#first-paid-work-comparison) with a genuine minor package. Independently review the resulting tree, including the adverse transfer cases. Integrate through the [checked branch process](../development.md#development-line-and-maintenance-branches) only when the handoff holds. Recheck the actual resulting tree, checks and ancestry. Preserve the minor review until every commit and dependency is accounted for. Leave `main` at the published stable until a separate qualified promotion.
4. Continue the remaining work on `dev`. Bring any subsequent maintenance repair from its published-tag branch forward with its regression. Re-evaluate changed evidence and freeze origins again before delivery.

On the minor line use the [existing comparison](#simplification-experiments) and [API-07](../../spec/api.md#planned-infinite-family-capability). Make MIR the first consumer of the same ordinary operations the SDK exposes. Exercise one real independent companion with an unchanged MIR ZIP. Do not give a companion access to historical transfer authority or a general patch language. Retire the previous ordinary writer once all consumers agree. Keep published readers while an actual upgrade depends on them. Measure across all modules and their callers.

### What may change in 5.1

Use the freedom to replace internals. Retain externally observable contracts by default. An implementation detail can disappear when no caller or save depends on it. A changed public meaning needs a documented transition. Handle each proposed incompatibility in its own review under the [migration](../../spec/migrations.md), [settings](../../spec/settings.md) and [API](../../spec/api.md) contracts.

| Change | First choice | Before retiring anything |
| --- | --- | --- |
| Source paths, private functions or duplicate construction | Write an independent expectation, compare old and new on isolated identical inputs and replace one real caller at a time. | Remove the old writer and imports once the last caller moves. Only one implementation publishes or writes a given reward. Measure the whole change, including adapter and test cost. |
| Display name, group or ordering | Change locale or display metadata. Keep the stable key, native ID and payment identity. | Verify search, selected row, pinned choices, profiles, translations and saved games. Presentation carries no ownership information. |
| Technology rename or split | Keep issued native IDs when the process still means the same thing. Treat a changed beneficiary as a new process. | If a rename is essential, state old and new identifiers, exact applicable versions and recipients, ranges, price and effect mapping. Test the supported engine migration or retain a compatibility identity. Never split one credit into two or merge two by a title match. Keep issued migration filenames. |
| Setting rename, different range or default | Keep the old key, unit, explicit zero, false, precedence and import reader. Add a new opt-in when a different meaning is useful. | Read an unedited old startup file and profile including conflicting old and new values. Declare precedence and explain rejected values. Test alternating installed worlds, explicit reset, caps and payment. A runtime migration happens too late to choose startup prototypes. |
| API or stored record | Add a capability or versioned reader. Keep v1 consumers and original fixtures working. | Document replacements, examples and deprecation. Exercise old and new clients together. Preserve unknown or newer records without destructive normalization. Give no ordinary caller migration privileges. |

For any proposed break, record what fails today, who benefits, old consumers and affected saves, migration and recovery steps, the promised retirement point and opposing tests. With no safe bridge keep the compatible path and bring the exact trade-off back for a scope decision. This plan permits a redesign and deprecations. It gives no blanket authority to discard data or retire a supported engine.

### Upgrade and removal cases

Use disposable branches of a protected predecessor. At each applicable boundary record the actual technology ID and creator, recipe and reward, level and researched flag, configured and effective terms, active progress and parked progress separately, original and remaining pack quantities, ordered queue with repetitions, held work and actual factory or robot result for two independent forces. Compare the first load, two independent cold loads, cancellation, resumption, next purchase and another configuration change. Verify no double award, lost payment, free completion, spurious enablement or unrelated writes.

| Starting world and change | Required observation |
| --- | --- |
| .66 → .67 → 5.1, direct .67 → 5.1 and the targeted .66 → 5.1 skip | Compare earned level 3 and an unfinished early purchase. From .67 also carry a paid 4, a partially paid 5 and the new boards. A skipped release cannot confer unearned late work. Check the actual edition version change and applied versus new migrations. |
| Fresh world, existing world adding MIR, or a world with another provider alone | Establish present ownership and usable effect. Preserve the upstream investment without creating a second award or fabricating prior MIR work. |
| Same owner changes a recipe, prerequisites, terms, settings or cap | Challenge unchanged names with different beneficiaries and costs. Preserve authentic prior terms and remaining work. Reopen only a restriction MIR actually owns. Treat the next unpurchased bill separately. |
| Provider added, disabled, removed, replaced or returned while MIR remains | Compare direct smelting, narrow and full casting in both directions. Distinguish foreign and MIR progress. Where needed keep a historical holder inert. Restore a verified claim once, with its original attribution. Test foreign disablement, two previously paid owners and changed recipients. |
| MIR removed first, provider removed first, both changed together, or save written during absence | Run each materially different order on its own copy, including reinstall and return. MIR cannot execute while absent. Compare a protected original and the resaved copy. If a required fact vanishes before callbacks, qualify a preparation or bridge on the original. State the exact limit and recovery path. Never reconstruct rights from a matching name or recommend a downgrade as an undo. |
| Missing, malformed or newer history, merged forces, reset or administrative grants | Verify present state independently of previous rights. Hold the affected adjustment when provenance is insufficient. Keep coherent unrelated play usable. Refuse an unsafe transfer before writing. Recheck isolated failures and an actual recoverable case. |

Read the [engine lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html), [storage timing](https://lua-api.factorio.com/latest/auxiliary/storage.html) and [migration order](https://lua-api.factorio.com/latest/auxiliary/migrations.html) alongside the version-specific evidence. Prototype compatibility must exist when the game reads the world. Top-level control parsing cannot recover a missing paid history. A safe transition observes first, validates prior authority and the complete proposed change, then applies and reads back only the affected work. Keep the native unchanged case free of transfer writes.

## Integration order

The [roadmap](../roadmap.md#milestones) places verified .67 first and the wider catalogue inside 5.1. Build the integrated 5.1 platform in small reviewed changes. Each change should answer one question about player behaviour, implementation cost or both. Write the expected result before using the candidate to measure it.

Treat these as reviewable outcomes. Each row names the first evidence that permits the next dependent change. Existing [work package exits](#work-packages) and the [selected cases](#concrete-51-vertical-slice) still apply. Design fixtures, disclosures and performance observations alongside each change.

| Order | Work packages | Deliverable and independent check |
| --- | --- | --- |
| 1. Baseline and upgrade | WP-01/02/03/05/15 | At handoff prove the protected public investment survives an actual minor-version package. Cover original, held and unknown histories, foreign state, two loads and independent replay before broad refactoring. |
| 2. Ordinary runtime | WP-02/05/06/10/13 | Reconcile the existing minor worker shortcut. Measure [ordinary completion and transfers](#can-factorio-own-the-ordinary-case), isolate actual writers, delete a duplicate operation and preserve the counterexample requiring separate handling. |
| 3. Family construction | WP-04/07/08 | Demonstrate a uniform board, staged metal and upstream-owned progression using [one ordinary decision](../architecture.md#one-family-and-several-possible-outcomes). Exercise hidden holders, real output, reachable science and truthful absence. Replace one competing live decision at a time. |
| 4. Economics and settings | WP-05/07/08/09 | Verify old formulas and imports, [family caps before stage pricing](research-costs.md#resolve-the-family-before-the-stage), opt-in first-price policies, bounded high levels, both reset meanings and alternation between fresh and invested worlds. Preserve active and parked work. |
| 5. Bundled providers | WP-07/08/11/13 | Implement the BZ pair with declared physical expectations. Reuse the operation for the second member. Exercise absent, changed and competing production. Record the exact edit boundary before the [unseen-provider trial](#can-a-contributor-add-a-mod-with-data-alone). |
| 6. Public API and SDK | WP-07/09/11/14 | Freeze the shared operation for the trial. Run the held-back provider and two installable independent consumers, including optional absence and a late caller, alongside v1. Compare with equivalent bundled rows on an unchanged MIR ZIP. Only then finalize advertised capabilities. |
| 7. Provider changes and parity | WP-02/03/06/07/08 | Pay through the selected Factorio 2.0 provider substitution and challenge it with ambiguous history. Complete the [wider catalogue and switch cases](mir51-research-audit.md#catalogue-and-switch-work-in-51). Reconcile required transitions, settings, compatibility and omissions against the original 87 decisions and 17 continuity subjects. |
| 8. Library and external services | WP-04/09/10/11 | Prove stable selection, native versus external queue, changed language, settings, input, export, stale actions and two independent clients. Measure [latency, work and retention](#library-measurement). |
| 9. Integrated release | WP-10/13/14/15 | Demonstrate the [four maintenance exercises](#execution-contract-and-stopping-conditions), genuine upgrades, all applicable editions and landmarks. Use the [private checkpoints](../roadmap.md#checkpoints-for-510) and [stable verdict](#first-stable-51-decision). |

Run WP-12/13/14 throughout. Keep one portable operation per task, independent expectations and clean-checkout reproduction. Measure author effort and actual work. Keep WP-16 discovery and feedback research independent of technical readiness.

For every change, update the affected tests, documentation and tooling in the same review. Distinguish a test that characterises working behaviour from a regression that must fail on the old code. Keep structural moves separate from behavioural corrections. Review the original and proposed code, remove superseded implementations, run affected controls and require normal checked integration. Record the exact inputs, outcome, adverse cases and outstanding native obligations in [progress](../progress.md). A merged change can still have open release obligations. Stop an extraction when it adds indirection without reducing duplicated decisions, repeated work or the cost of the next comparable change.

<a id="concrete-51-vertical-slice-planning-not-implemented"></a>

### Concrete 5.1 vertical slice

The original planning sequence below is retained for traceability. [Draft #3313](https://github.com/Julesc013/more-infinite-research/pull/3313) has reached its [first host checkpoint](https://github.com/Julesc013/more-infinite-research/blob/6ba44f682ed5336ec73533803fdb946b686cad91/docs/progress.md#first-51-architecture-checkpoint) on `dev-5.1`. Keep [maintenance](../todo.md#post-stable-work-queue) independent on `dev`. Carry each accepted correction into the reviewed minor reconciliation at handoff and recheck every affected upgrade origin.

The [verified 5.0.60 stable delivery](../progress.md#published-5060-final-planned-stable) closes the Factorio+ maintenance scope. The [5.0.64 maintenance release](../progress.md#published-5064-maintenance-release) remains a historical worker origin. Use the [current stable](../todo.md#current-release-and-next-work) for the next upgrade, then recheck at freeze. Keep [5.0.62](../progress.md#published-5062-playable-save-upgrades) as an independent paid-work regression origin. Preserve the historical [first stable 5.0.58](../progress.md#published-5058-first-stable), [5.0.59 delivery](../progress.md#published-5059-final-planned-stable), and [87-request/17-subject reconciliation](../progress.md#post-stable-foundation-obligation-reconciliation) within their original scopes. The first 5.1 implementation unit selected WP-05/06. Authenticate a public 5.0 ZIP and a protected paid save, then isolate the shared ownership rule their transition actually exercises. Freeze proposed identities, terms, capability bounds and independent native expectations before implementation. Disposition any failed preflight while preserving existing supported rights.

| Dependency and owner | Selected input and first implementation boundary | Independent acceptance / opposing boundary |
| --- | --- | --- |
| WP-05/06, MIG-06 through MIG-08: current readers and owned native work | Use the final-5.0 protected actual paid worker/recipe and separate competing-provider witnesses. Preserve the existing [saved ownership table](../architecture.md) and numeric source/edition parser, stable schema keys and exact historical producer masks. Move only genuinely equal operations into their existing owner; preserve distinct migration preparation, application and readback. | Authentic old saved effects/terms/ordered active and parked work and foreign enablement; on new actual minor finish a useful ordinary paid level and cold-reload twice. Oppose unknown producers, malformed records, moved provider/engine inputs and no-op unchanged records. No version-derived payment or blanket clearing. |
| WP-07/08, ECO-BZ: ordinary family and further provider instance | Start with exact previously valid data profile [bzzirconium Base q033](../../tests/profiles/bzzirconium-base-f210-2123.json), provider 2.1.14 (SHA `CC2B262CD4C042198317BF8BD2982D10BFFB9A736DB3A8B7137ED1922138080E`) and Factorio 2.1.23. Its actual archive declares ordinary productivity-permitted smelting `zirconia` (1 zircon → 2 zirconia in the named single-provider Base profile) and `zirconium-plate` (1 zirconium sponge → 1 plate). Propose a new bundled ordinary zirconia family by declaration and a second independent same-class zirconium-plate binding through the existing provider operation; first independently confirm native recipe terms, unlock, no existing owner and no alternate-product/catalyst duplication. Do not edit the Generator for either addition. | Use ordinary native labs with authored cost/science/cap, verify finite/infinite native identity and physical equal-input output (for proposed +10% step and 100 crafts: 200→220 zirconia and 100→110 plates independently). These are explicit proposed oracles, not current gameplay results. Oppose absent provider, denied recipe permission, already-owned product, changed chemistry/byproducts and the separate [Space Age q034](../../tests/profiles/bzzirconium-space-age-f210-2123.json) and six-BZ q021 closure; no broad coverage inferred from existing startup-only results. |
| WP-11, API-07: public independent infinite family | Use the [API extension contract](../../spec/api.md#planned-infinite-family-capability) and existing [SDK required/optional examples](../../sdk/README.md#canonical-consumer-examples). Build two independent companion-owned native recipes/families (unique companion namespaces, e.g. distinct one-output calibration recipes), one required and one independent same-class declaration; choose and freeze meaningful formula, science packs, native levels and cap with the actual consumers. Same constructor as bundled ordinary family; no private imports or callback/patch language. | Each pays an ordinary native formula level and produces independently expected additional physical output, exposes correct locale/icon/level/settings/cap/Library view, survives pending and paid save/2 cold loads and applicable minor and companion upgrades. Preserve old API1.0 two-consumer and optional absence. Reject invalid/duplicate namespace, unsupported effects/targets, cost bounds and foreign ownership before mutation; no synthetic arbitrary native state. |
| WP-03/06/07/08, expanded competing migration | Reuse the exact actual paid [F200 competing preference predecessor](../progress.md#post-stable-f200-competing-preference-preservation-on-published-5058) with plates-n-circuit-productivity 0.0.2 and real earned basic-plate effect, not an invented old source. Evaluate one explicit prepared provider-replacement adapter: authenticate the old producer, exact earned native effect vector and remaining work/price, determine independently whether a single equivalent MIR family and its level offset conserve those terms, and record the approved source frame before the foreign prototype can disappear. Decline a non-equivalent or ambiguous mapping. | Actual removal from that verified source, no duplicate effect, no more award than earned, unrelated current/parked/ordered/foreign rights preserved and ordinary successor payment plus two cold loads. Independently compare coexistence, removal/return with both providers and unknown/unprepared foreign-only loss; no inferred past payment/reconstruction. If no safe equivalent exists, retain explicit support limitation rather than introduce a general solver. |
| WP-09/10/11 and UI-03/PLAT-UI-01: external interface | Actual available UltimateResearchQueue2 2.0.9 (SHA `44122B6932C17B0809DF5A276BF5AC0F6F2A18E1786C17C3DBEAA23D5BC93262`) + flib 0.16.5 and 2.1.3 (SHA `7CCA7637BCEBC292D7A132E4D7D50F8565109138B608320D3FB63AC0EA3A4D48`) + flib 0.17.2 have the same public read-only `urq.get_queue(force)` returning an ordered list of native technology objects; their legacy queue-disable helper is a no-op in these versions. Use this exact optional upstream contract for an observed external queue projection in the Library, without private mod storage, queue mutation or replacing native research authority. Returned handles alone do not authenticate per-occurrence queued levels; display only observable identities/order/current native terms. | Actual English graphical client inputs in URQ and MIR with exact dependency-valid selection and two independent peer views, queue ordering, ordinary research, saved/reloaded state and optional-absent/no-interface/changed-interoperation opponents; existing MIR native Queue remains available. Keep closed-view work bounded and run affected original latency/retained-memory and active-runtime thresholds. No automatic external interface qualification from archive presence or headless research alone. |
| WP-12/13/14/15: integration and handoff | Use canonical source, named host controls, shared native fixture runner/ownership and exact merge/release procedures, not a new framework. Execute the [contributor handoff](../../CONTRIBUTING.md#maintainer-handoff) with another reader and independently recover one retained native evidence item, then obtain a separately authorized human release-deputy custody decision. | Record actual edit spread, removed duplicate decisions, peak output/time, independent clean-checkout package member/source verification and scoped tests. Exact candidate uses the stable anchor and every intervening public release separately on the four current upgrade engine families, plus applicable historical and cross-engine landmark matrix at the first new minor. Apply the [current handoff and release decisions](../roadmap.md#compatible-5x-evolution) to the actual sequence. Internal preparation consumes no public version. |

### First paid-work comparison

Use the [research price study](research-costs.md) for the six stock boundaries, existing formula and override behaviour, proposed player choices and the opposing price-change trials. Keep initial price, subsequent growth and historical payment as separate decisions. Carry the protected inserter and worker cases into WP-05/06 before changing defaults in WP-07/08.

1. **Preserve a real origin.** Verify the latest published stable 5.0 F210 ZIP and the protected save, engine, dependencies and settings by identity and hash. If no suitable paid save survives, create one on the verified public package using ordinary labs and preserve it before upgrading a copy. Record levels, earned effects, original price and investment, ordered repeats, active and parked work, unrelated progress, enablement, ownership and Library preferences. Use separate controlled inputs where these states cannot coexist.
2. **Characterise unchanged callers.** Inspect `tests/Test-MIR5HostControls.ps1 -Plan`. Start with [worker history](../../tests/test_worker_storage_history.py), [recipe credits](../../tests/test_native_credits.py) and [native gun credits](../../tests/test_native_gun_credits.py). Keep the existing 5.0.28 host case and extend coverage to the current origin. Its simulated 5.1 metadata establishes reader behaviour only. Run the same focused controls after the change.
3. **Compare the arithmetic below.** Inspect [worker snapshots](../../source/runtime/worker_robot_storage.lua), [recipe observations](../../source/runtime/native_credits.lua), [gun observations](../../source/runtime/native_gun_credits.lua) and [existing work accounting](../../source/runtime/native_credit_work.lua). Share only the calculation after each caller has established what the queue and current observation mean. Keep the historical readers, cancellation authority, price decisions and write permissions separate.
4. **Qualify the change.** If a common operation reduces total work or removes a second decision, route the applicable callers through it and check imports on affected editions. Otherwise record the distinguishing case and choose another supported operation. Revalidate before writes and compare the actual result afterwards. Preserve the native evidence and any refusal before retiring temporary output.

| Independently established input | Expected behaviour |
| --- | --- |
| Empty queue, no current or saved work | Zero outstanding levels |
| One occurrence with 42% invested | One outstanding level, with its investment intact |
| Two occurrences with 42% invested | Two outstanding levels, original order and a single invested fraction |
| Cancellation retains 42% of an existing obligation | Retain that one obligation. With no prior right, cancellation grants nothing. |
| Current item absent from the queue, or completion leaves a successor with no current item | Exercise each caller's documented event state separately. Require the existing decision and exact progress. Never infer a new current item. |
| Unchanged valid history, foreign work, unknown producer, malformed record or incomplete queue | Check the appropriate unchanged, preserved or refusal result before any unauthorised write. Include a later failing force and a stale plan. |

Run an isolated [local minor build](../development.md#local-development-builds-upstream-changes-and-advanced-forks) with the correct edition identity. For Factorio 2.1 retain `5.0.21064` as a historical witness. Derive the direct origin from the verified final 5.0 release and the destination from the real minor source version (`5.1.21000` for 5.1.0). Recheck all public successors under the [upgrade matrix](../../spec/migrations.md#release-tier-upgrade-matrix) before execution. Retain earlier applicable paths and record any changed inputs. Record commit and ZIP hash for each build even when the displayed version stays constant. Start each upgrade from a fresh copy of the protected origin. Complete ordinary lab research, verify the remaining debit and resulting effect, save and perform two independent cold loads. Confirm a second reconciliation cannot award the effect again. Preserve every missing or failed result. Repeat on the exact frozen candidate unless the existing evidence rules establish applicability.

### Library measurement

Count declaration visits, queue reads and widget updates for the same fixed inputs before comparing native latency and retained memory. Keep the prepared index and static choices scoped to the configuration. Keep live queue facts within one unchanged render. Exercise repeated entries, unavailable observations, translated search, close and reopen, force changes, configuration changes, reconnect and two independent client views. Confirm closed views schedule no ongoing work. Keep the simpler implementation when extra caching fails to earn its memory or invalidation cost.

Use family ID, displayed technology ID, force and view generation when handling a selection. Revalidate permissions and current queue facts before any supported action. Resort, complete a translation out of order, remove the selected row, switch force and reconnect. A stale click must refresh or retain the same subject. Never operate on the new occupant of the old row index. Keep native active work distinct from an external plan. Show supplier, pack amounts, next price and benefit, paid work, chosen and effective limits and first blocking fact. Explain uncertain history without promising that a payment survived. Keep detailed identifiers in opt-in diagnostics.

### Simplification experiments

Use the [additional research cases](mir5065-maintenance.md#further-research-failures) as independent tests of WP-06 through WP-09. Preserve the exact foreign spelling and the numeric level separately, resolve the direct bonus owner once, and check the final research offer after both authored and collected effects are present. A provider switch must protect previously paid work on either chain. Confirm each affected visible setting and each Library explanation in the actual profile. Keep the [published data-stage evidence](../progress.md#research-admission-audit-on-28-december) distinct from native payment, gameplay and save comparisons.

**Decision on 28 December.** Optimise for the work needed to add and maintain the next research family, including a real save upgrade. The first minor checkpoint remains a starting point. These comparisons describe experiments under the existing work packages. Keep 5.0 repairs independent and bring their regression cases forward. See [measured baselines](../progress.md#branch-and-diagnostic-review-on-28-december) and the [three maintenance incidents](mir5065-maintenance.md).

#### Can Factorio own the ordinary case?

WP-02/05/06 should compare three implementations against the same independently observed outcomes. Retain the real paid 5.0.64 inputs and add every later applicable stable origin. Exercise the current split path as the control. Build alternatives as bounded experiments outside delivered ZIPs until their claims hold. A same-name public prototype edit can destroy progress before control runs. Factorio selects prototypes before it restores a particular save. Test a single installed package against both clean and invested histories. A runtime choice cannot restore a prototype that was already removed.

| Case | Smallest implementation to try | Deciding counterexample |
| --- | --- | --- |
| Ordinary external infinite owner | Classify the already validated complete chain once. Leave research, queue, cap and bonuses to the owner. Retain only the proven minimum observation needed for a later transition. | A Base-created stage modified by another mod, same provider moving its start, foreign prerequisite, or an unexpected prepared record. Current ownership alone grants no transfer authority. |
| Ordinary MIR continuation | Try one public native research identity with the existing explicit cost and effect. Compare with the current public, owner and debit arrangement. Keep required historic identities available in the same installed build. | Completion of 4 needed by a foreign dependent, bonus 0 or +2, a cap at 4, duplicate queue entries, scripted grant, reset, and both completion representations. If a single ID violates these obligations, record the smallest failing example and retain only the needed mechanism. |
| Invested or changing provider | Decode frozen producer formats independently, compare observed current state, plan only a proved change, revalidate before writes and verify afterward. | Stale prices, paid active and parked work, pending finish, provider absent at reset or merge, force index reuse, cancellation, return, interrupted preparation and replay. Test in-place edits and replacement of the shared unit table. |

In the [measured first checkpoint](../progress.md#ordinary-worker-completion-work) a coherent later completion planned a full transfer twice. The [minor shortcut](https://github.com/Julesc013/more-infinite-research/commit/2a2afb801a64cebaf26f4f1f904c686267756e15) already addresses part of that case. Check its actual work on the reconciled tree, including roster visits, before proposing another change to [worker storage](../../source/runtime/worker_robot_storage.lua). On the ordinary unchanged path require zero unrelated force technology or queue reads, no whole-roster clone, no cross-force writes, no duplicate grant and no new tick registration. Test 1, 2, 4, 8 and 32 forces, including another force with a pending legacy finish. Count calls and visits separately from native timings. Confirm a mutation between validation and application still invalidates a real transfer. A missing fact should withhold only dependent changes where the world remains coherent. Do not catch unexpected faults indiscriminately.

Separate the current route, the evidence of past payment and the right to change it. One observation can serve diagnostics and ownership without becoming a new permanent ledger. Keep the dedicated finite boundary explicit where a range covers 4. If only one legacy transition needs a special reader, put the decision there and remove the corresponding ordinary branch. Keep old readers and disabled prototypes while any supported save, force or external prerequisite consumes them.

#### Can a contributor add a mod with data alone?

Use WP-07/08/11 with one small, explicit research definition for each supported behaviour. The intended ordinary record names the family, stable setting and technology IDs, applicability, owner and stage boundaries, named recipes and expected products, unlocks, science quantities, progression, effect, ceiling and localisation. Reuse existing literals and typed operations where their meaning agrees. A finite stage can stand alone. An absent continuation must never imply an infinite one. Express exceptional transfer work as a separately reviewed operation with its own proof. Do not expose an executable callback language, arbitrary native writes or a second compiler in the definition.

| Phase | Resolve once | Independent check |
| --- | --- | --- |
| Settings | Possible stages from target and available mod facts. Keep explicit overrides and saved sentinels. | A visible switch has a specified enabled and disabled outcome. Distinguish a future conditional recipe from a known unsupported target. |
| Final prototypes | Validate only named candidates or reuse an existing bounded index. Select the effective owner, eligible contributions, terms and reasons before publication. | Compare actual emitted IDs, full effect vectors, science amounts, costs and gates. Reject crossed switches and duplicate ownership. Keep an earned vector intact where a partial omission would remove rights. |
| Runtime | Verify transported facts against live identities at the existing boundary. Keep historical admission separate. | Demonstrate one bonus per contribution and one owner for cap and transfer decisions across reset, update, removal and return. |
| Library, support and public queries | Derive the explanation from the same effective outcome, with bounded read-only data per request. | Match actual level availability, finite stop, owner, disablement or specific omission. An unreadable observation stays unknown. Avoid per-open prototype rediscovery. |

**Test the claim with a held-back mod.** First implement the selected BZ pair. Freeze the constructor, activation mechanism, SDK and expected edit boundary. Then give a second author a same-class provider from a different namespace, with independently fixed expected behaviour. For a bundled integration allow only literal family data, explicit registration and dependency metadata, locale or art, independent expectations and documentation. Require zero edits to shared behaviour, settings algorithms, bootstrap, packager, migration algorithms, Library handlers or API dispatch. Verify edition membership because [the packager](../../tools/package.py) follows literal imports. For an external companion the MIR ZIP must stay byte-identical. Demonstrate the same outcome using the documented public surface alone. Include a provider-absent launch, conflicting owner, late override, bad amount, unreachable stage, lab payment, output, upgrade, two cold loads and multiplayer where affected. Record changed files by role, first failed step, diagnostics, author time, idle work and active cost.

A required core edit falsifies data-only support for that class. Explain the missing operation, implement it once if justified, remove the displaced path and repeat with a fresh unseen instance. A new effect type, a novel payment transfer or a lifecycle feature beyond Factorio's capabilities deserves an explicit scope decision. Do not promise arbitrary mod support from a successful recipe example.

#### What gets deleted?

| Surface | First comparison and retirement rule |
| --- | --- |
| Catalogue and materials | Compare [BobTech rows and the shared row builder](../../source/research/catalogue.lua) with the guarded-return option off. Verify row order, the historical finite Tin origin and its repeatable successor, recipe lists, ceilings, caps and disabled or returning behaviour. Remove the duplicate builder when equal. Preserve explicit limits of [the existing material stages](../../source/research/material_stages.lua), including single-amount packs and the 1–3 to 4 price step. Test non-unit quantities and a different first level before generalising. |
| Public API and SDK | Preserve finite v1 behaviour, error and absence contracts. A constructor that defaults a missing maximum to infinity or forces upgrade flags cannot take finite v1 input unchanged. Compare equivalent native bodies field by field, package a required and optional companion, and test conflict and load order. Reuse admitted construction after boundary validation. Remove duplicated assembly only after old consumers and new capabilities pass. |
| Economics and profiles | Run unchanged-price and earned-work comparisons before opt-in policies. Separate first price from growth, native formula from fallback, explicit settings from defaults and shared economy from presentation. Test below, at and above the proposed price before switching. Preserve the legacy choice if a direct transition cannot recover prior work. |
| Library, diagnostics and tools | Move selection out of rendering only where a real duplicate goes away. Measure closed, open, filter, navigation, locale change, join and stale-cache invalidation. Keep one implementation per workflow and thin platform launchers where needed. Verify clean-checkout build and recovery before retiring scripts. Preserve original reports, adverse results and their reproducible inputs. |

For each replacement name the old caller, the predicate or traversal removed, what still requires special treatment and the executable case that proves it. Report the total change across callers, helpers, data, tests, modules loaded, generated packages, retained state, reads, writes and timings. Reject a second live implementation with no retirement point. A smaller file or favourable average alone cannot justify deleting a protected path. Keep a reversible commit boundary and the last qualified package for comparison.

For the next ten comparable additions, separate authoring, host feedback, native preparation, gameplay, waiting and release work. Record the middle and slowest cases, changed policy sites and what was deleted. Try a warm preview in five seconds and focused ordinary feedback in a minute. These are experiments. Never replace [performance controls](../../spec/performance.md), skip a counterexample or impose a Generator line quota to meet a target. For large evidence files, first map real readers and prove clean-checkout and offline recovery before any separate retirement.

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

Include the [worker control-import regression](mir5065-maintenance.md#first-repair-and-regression) at the real caller boundary before changing ownership code. Separate current provider recognition from earlier entitlement. Demonstrate an ordinary externally owned path without MIR native writes and a changed, invested path that still protects paid work.

**Priority:** first structural implementation after the relevant counterexamples/frames are preserved; continue in bounded slices. **Depends on:** WP-02 and WP-05's contract, not a big-bang rewrite. **Contracts:** `ARCH-02/07/10/12`, `RUN-02/03`, `MIG-01`.

Separate frozen origin readers, current observations, admission, native application and operator/lifecycle commands behind the existing worker entry points. Move family policy out of bootstrap where it obscures event composition. Reuse queue/paid-work primitives in other actual consumers only after comparing their full semantics; worker economics and provider-specific history do not become Generator responsibilities. Ordinary completion should observe only the affected force/family when valid; configuration still preflights every affected force before dependent writes.

Trace each actual writer through cancellation, cap holds, transfer, reset, force merge and provider return. Keep event-transient observations separate from settled queues. Audit version checks as source readers, destination gates or display logic. Authenticate old economics before transfer and recheck immediately before writes. Test simultaneous held work on an old process and a valid current cap. A hold on one obligation cannot authorize a later purchase elsewhere. Use the [137 of 1,012 worker witness](../progress.md#paid-worker-research-lost-when-an-early-provider-is-added) with exactly 875 remaining and the separate 83 of 675 parked. Require 874 to be insufficient and measure the final unit, cargo and unrelated queue.

Explicitly settle provider removal -> force merge/reset while absent -> provider return. Define source/destination ownership, archival remapping/retirement and repeated application using native evidence; do not assume bonuses or histories add. A deleted/reused force index must not revive another force's work.

**Exit per slice:** one reason to change is isolated, the old duplicate active implementation is removed, callers retain their public/saved identities, adversarial histories still differ correctly, and applicable configuration/completion/provider/force/save/client cases pass. Native mutation retains pre-write revalidation and post-write observations. Record logic/declaration/import/state/work deltas; fewer files or shorter functions alone do not complete the package.

### WP-07: Current declarations and compatibility composition

Use the [twenty-family review](mir5065-maintenance.md#twenty-family-route-review) and [Angel preflight opponents](mir5065-maintenance.md#angels-galore-and-nearby-preflights) as required examples with WP-09/13. Compare each visible setting to its effective outcome through construction, ownership and Library presentation. Include finite-only, continued, disabled, external and unavailable outcomes. Preserve historical evidence separately from current acceptance.

**Priority:** fix required supported behavior before stable; wider additive integrations follow the roadmap. **Contracts:** `ARCH-06/09/10/12`, `COMP-01..03`, `SET-01/04`, `CONT-01/02/04/05/12`.

Consolidate current identity/settings facts that must change together, equivalent recipe/product validators and reusable native cost/science operations. Keep tuple/named ingredients, catalyst/probability, difficulty and return-value differences explicit until equivalence is proven. Replace incidental packaging-floor, icon or table-order predicates only when they are not part of the required economic/ownership contract. Harmless rename/order/cosmetic opponents and truly changed economics must produce different decisions.

Use keyed reads for known producers. Where unnamed competitors matter, collect effects once for the requested recipients outside the Generator. Account for all inspected technologies and effects, selected bindings, local dependency edges and sorting. Choose the overlap winner after science admission. Use only bounded local cycle checks and named acquisition facts. Transport only facts the next phase cannot recover, with origin validation and explicit reduced-edition behaviour. Prefer zero new saved fields or event handling for an ordinary fully native family.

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

Start with a real independently named companion mod that adds an ordinary infinite productivity family using documented public/native interfaces only. Define the smallest capability needed for native formulas/levels, effect targets, icon/localization, native settings-stage definitions, effective tuning, cap/Library participation and dependency/load-order behavior. API version/capability changes must advertise what is actually implemented. Existing finite API 1.0 inputs/results and absence guards stay compatible. Data calls retain their documented immediate-stage operation rather than queuing work for a MIR finalizer that may already have run.

Extend the proof to genuinely different consumers: an ordinary native bonus, finite-to-infinite continuation and an explicitly admitted provider/earned-work transition where required. External data never grants ownership of another mod's saved state. Use the same supported internal constructors/operations, not a second external implementation or unlimited prototype pass-through.

Make the bundled caller the first user of the ordinary operation. Compare native results after accounting for namespace, phase, admission, authority and declared services. No self-remote call or privileged history API is necessary. Document every ordinary operation’s public or native equivalent and any restriction. Exercise a required early consumer and an optional late consumer together with v1. Check missing packs, stale metadata, duplicate keys, late replacement and caller mutations. Include uniform and staged examples, seven-setting registration, annotations, pack and launch steps, diagnosis, removal and migration limits in the SDK. Proposed entry names remain private until conformance and version review.

**Exit per capability:** complete public contract, executable example/types and independently authored conformance for defaults, nondefault cost/cap, disabled settings, meaningful ordinary output, supported stage ordering, MIR absent, old consumer, conflicting/invalid input, upgrade/save/cold-load and actual two-client boundaries where affected. Native formulas remain native. Specify removal/deprecation behavior before claiming it. Unknown legacy consumers remain unknown; an unconsumed preview does not become a second platform. First working example is the initial vertical slice, not proof of every future effect or migration.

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

**Exit:** respect the [5.1 handoff boundary](../roadmap.md#compatible-5x-evolution). Review progress at 18:00 Australia/Sydney and keep urgent 5.0 maintenance independent. Check the numeric source version against actual public releases at freeze. Internal builds consume no public version. Agent-managed publication remains GitHub-only. The maintainer owns Portal upload and readback.

Repository readiness is also an explicit stable obligation: retire completed non-permanent branches and disposable worktrees, reconcile redundant outputs on participating machines and leave clean synchronized primary source with verified delivery. Keep offline locations explicitly unverified and outside the release dependency chain. Confirm exact merged PR/head and actual local worktree state, preserve unmerged/dirty/unique commits, original saves and active/adverse evidence, retain one verified copy and locator before duplication retirement, and account for reclaimed/retained bytes per volume. A branch name or old output directory alone is not authorization to destroy unique work.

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

The integration owner selects one bounded outcome with existing requirement/incident IDs, exact inputs, permitted files, independent expected result and cheapest decisive checks. Use root plus at most two explicitly owned workers, with one active native assignment and at most one pending across both lines under the [two-machine procedure](../development.md#two-machine-start-and-recovery). One reviewer checks semantics independently; routine hashing, parsing and polling use ordinary tools. Worker assignments and queued jobs require actual acknowledgement, not an assumption that a comment starts an agent.

For every change record: problem/invariant; present/absent/foreign/invested boundaries; implementation and removed duplication; code/data/import/state/work cost; host result; applicable native/result reuse; independent review; remaining uncertainty; delivery status and next concrete action. Existing PR fields and progress are sufficient. Do not build a new governance platform, demand repeated approvals already covered by standing authorization, or reset another contributor's work to a planning commit.

Each stable candidate has a finite stopping rule: applicable stable obligations and selected supported failures have adequate coherent-candidate verdicts; unavailable historical routes have their permitted explicit support disposition; exact artifacts are verified and delivered. The designated final 5.0 release additionally closes the existing foundation scope in the roadmap. The first 5.1 stable qualifies its selected integrated platform scope and applicable landmark matrix. Optional further decomposition, wider unadopted capabilities and growth research do not veto an independently qualified maintenance release. An applicable delivered feature cannot be removed from a gate by moving its task to a later milestone.

Four maintenance demonstrations assess whether the design improved: add an ordinary built-in family by declarations; add a provider instance through an existing adapter contract; ship an independent ordinary infinite-family consumer through public capabilities; and advance a compatible source minor without losing saved rights. Measure edit spread and remaining policy duplication. These demonstrations remain open until recorded against actual inputs. Pair them with the [maintainer handoff](../../CONTRIBUTING.md#maintainer-handoff) to establish that another person can sustain the product.

<a id="first-public-510-decision"></a>

### First stable 5.1 decision

These outcomes apply to the first stable release of the minor, whatever its number. A public prerelease would need its own reviewed verdict and applicable landmark checks.

Keep the existing work packages as the scope record. Review the following outcomes together before promoting the release. Each required result needs an exact evidence reference or a permitted, justified equivalence to an earlier execution. A missing, failed, unreviewed or inapplicable test supplies no passing result. Record scope decisions separately from test outcomes. Hold release while any required result is unresolved.

- Complete the [carried catalogue](mir51-research-audit.md#catalogue-and-switch-work-in-51), [upgrade and removal comparisons](#upgrade-and-removal-cases) and transitions for changed identities or APIs. Require real coverage for safe promised routes and explicit evidence for each remaining restriction.
- Demonstrate all four maintenance exercises above. Finish the shared preservation, BZ, public companion, provider-transition and read-only external Library cases against their named acceptance and refusal conditions. Verify the SDK from an independent checkout, including the old consumers and optional absence.
- Close the selected Library efficiency work with measured results and preserve gameplay, settings, translations, client interaction, determinism and the existing performance and memory thresholds. Reconcile contributor handoff, support limits, tooling, documentation and active review branches. Keep custody delegation with its human owner.
- Freeze the integrated candidate and record the actual origin list under the [release-tier matrix](../../spec/migrations.md#release-tier-upgrade-matrix). Cover all four routine engine lines, the applicable historical and cross-engine landmarks, all nine stable editions and the complete distribution inventory. Retain failures and original evidence. A changed input reopens the dependent decisions.
- Obtain independent review of the exact candidate and the required checks. Reconcile intentional changes on `main` before promotion. Follow the [publication procedure](../development.md#github-publication-after-a-reviewed-verdict) for checked promotion, tagging, public asset verification and primary delivery. Record post-publication checks only after observing them. The maintainer reconciles the identical eligible Portal ZIPs separately.

## Sources and intake custody

The [source inventory](../../spec/inventory/sources.json) retains the names, sizes and SHA-256 identities of all 19 supplied inputs plus their evidence classification and this plan's intake source. The source atlas and 51-row question reconciliation are explanatory projections, not a second feature ledger. Original attachment bytes remain unchanged; they are not imported into player source or made mandatory contributor reading.

Primary project references: [intake source](https://github.com/Julesc013/more-infinite-research/tree/cf9403eccd42192b4049a3ada4634f5aba4b98d0), [published release](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.27), [current open work](https://github.com/Julesc013/more-infinite-research/pulls), [Portal observation](https://mods.factorio.com/mod/more-infinite-research). Official engine references inspected on 28 November 2026 served version 2.1.25: [data lifecycle](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html), [LuaForce queue/force lifecycle](https://lua-api.factorio.com/latest/classes/LuaForce.html#research_queue). These documentation observations do not establish native results or every historical engine's behavior. [Portal API metric documentation](https://wiki.factorio.com/Mod_portal_API#Result_Entry) supports the metric-semantics caution in WP-16.
