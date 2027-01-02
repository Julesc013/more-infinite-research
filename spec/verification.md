---
title: "Verification and acceptance"
status: current
applies_to: "MIR development"
audience: developer
doc_type: specification
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-verification-specification
---

# Verification and acceptance

`VER-01` — A plan, source review, registered scenario, assertion count or archive signature is not a native result. Each claim records its exact source/player ZIP, target engine and official mods, mod/settings closure, relevant harness revision, command, endpoint and observed result. The same semantic assertion may share a launch with others; do not equate scenario count with native-launch count.

## Ordered test ladder

| Tier | Run for | Purpose |
|---|---|---|
| 0 — Fast static | Every affected change | Syntax, imports, package membership, local links, IDs, obvious duplicate declarations and native shape basics |
| 1 — Host behavior | Changed pure/data logic | Exact independent outputs, settings boundaries, ownership/alias tests, deterministic properties and targeted mutations |
| 2 — Native slice | Changed gameplay/engine/API consumer | Actual load, effect, progression, physical output and applicable save/reload |
| 3 — Integration | Migration, runtime, combined adapters, public API | Historical states, upstream changes, two independent extensions and genuine multiplayer |
| 4 — Candidate stress/performance | Coherent freeze or significant shared-path change | Matched menu measurements, large valid profiles, peak memory, long-running runtime/Library and exact release artifacts |

Documentation-only edits do not trigger the full native matrix unless a change alters an actual contract. Shared generator/setting/adapter behavior expands affected coverage. Uncertain impact is exposed for review, not used to skip tests. Reuse equivalent player bytes/harness inputs under their original identities; never relabel an old receipt as a new execution.

## Negative and property tests

`VER-02` — Require missing optional input, missing required historical identity, duplicate IDs, native-owner collision, finite/infinite boundaries, unsupported effect/engine, malformed/nonfinite costs, unknown API capability, external input mutation, output mutation, arbitrary foreign-state preservation, mod disable/readdition, event re-registration, late translation callbacks and invalid object references.

Properties: identical ordered input gives the same intended native output; an unrelated adapter cannot alter a family's output; each emitted effect is authorized; preflight rejection makes no MIR writes; public queries cannot mutate state; settings serialization round trips meaning; directory relocation does not alter player members. Property/mutation/fuzz work is offline, fixed-seed/reproducible where appropriate, and confined to small components. Do not generate an unbounded discovery engine merely to test one.

Test mutations should deliberately remove validation, shift a formula level, change an effect target, alias an array or grant a hidden carrier; the independent oracle must fail. Correct a bad oracle only using independent engine/source evidence, not by copying the candidate's unexpected output.

For each behavioral repair, name the violated invariant and every current consumer of that rule. Reproduce the triggering instance and at least one distinct instance of the same semantics when one exists; use a bounded synthetic instance when it is needed to expose name-specific behavior. Vary irrelevant names, unrelated settings/mods and representation order only where the contract says they are irrelevant. Include the applicable opposing cases: a genuinely changed contract, unavailable history, missing authority, foreign state and invested work. Exercise relevant add/remove/re-add, replacement, no-op, initialization/configuration, completion and save/load boundaries; justify excluded axes rather than requiring their full Cartesian product. At least one independently specified regression must reject the old behavior. Select cheap work-count/ownership checks and native cases by the changed paths, retain applicable unchanged evidence under its original identity, and disclose unresolved resource impact. A passing fixture must not turn its incidental mod list, version or ordering into production policy. See [declarative support and bounded behavior](architecture.md#declarative-support-and-bounded-behavior).

When replacing a structural test, state the contract it protects. Prove a harmless private rename passes and a deliberate behavioural violation fails under the replacement before deleting the old assertion. Preserve exact checks on public and persistent identities, target contents and independent historical fixtures. See the [5.1 review examples](../docs/implementation/mir51-architecture-review.md#requirements-to-retire-or-qualify). Compare native reads and writes separately from user-visible latency. A lower host counter alone cannot qualify a performance claim.

## Native matrix

Preserve previously useful qualified profiles and known incident configurations. Implement modern Base/Space Age plus a difficult K2 and Bob/Angel case early; historical targets follow their own actual capabilities before stable replacement acceptance. Other ecosystems use dependency-valid closures, not all overhauls combined. Broad ecosystem claims require actual useful effects, progression and saves, not only boot success.

Prefer Linux and headless execution for native checks whose required observations are independent of platform and display mode. An available governed alternative is equally admissible when it supplies the exact required scenario and observations; test actual platform-specific or graphical behavior on a suitable platform or real client. Preserve matched performance controls, all required CI checks, and record the actual engine, platform, distribution and input identities. Do not make the machine name a qualification gate.

Settings coverage combines defaults, per-setting boundaries and targeted interactions. No claim of exhaustive arbitrary-mod combinations. Stress varies definitions, products, prerequisites, research levels, players/forces and scheduled entities independently so the source of growth is visible.

`VER-03` — Production-save tests require a complete relevant catalogue. Partial development slices use disposable worlds. Test first loaded state, upgrade, save, two cold reloads and distinct clients after host restart as applicable.

The [required migration boundaries](migrations.md#required-origin-coverage) retain every actual 4.7.3 stable predecessor route, representative older saves for each materially distinct known identity/effect/settings/schema/ownership change, and future MIR 5 stable save continuity. Apply the [release-tier upgrade matrix](migrations.md#release-tier-upgrade-matrix): routine pre-stable betas primarily exercise recent MIR5 on 2.1 and affected routes; after first stable every release exercises the latest stable MIR5 anchor and every intervening public release in the four separate same-engine families. The first stable and named minor landmarks add the applicable major-history/cross-engine modded-save matrix. The 28 October maintainer clarification removes a separate every-old-patch campaign as a 5.0.0 prerequisite. Grouping guides scenario selection, never relabels evidence: each claimed native route still needs its actual source/candidate/save/two-reload proof. Keep direct mod upgrades, engine/DLC/provider changes and cold reloads separately observable. Uncertain or unavailable older cases may be recorded as deferred/unverified with preserved inputs and explicit support limits; known failures in required current or selected boundary routes remain blockers. Historical byte variants and adverse receipts remain distinguishable.

## Release verdicts

Keep these independent: feature parity; supported-profile correctness; migration/client safety; performance improvement; non-regression controls; package/delivery identity. A public release deadline or green host CI does not override a missing stable-acceptance verdict. A separately reviewed community prerelease identifies its exact bytes, completed/failed/unverified gates and support limits; its GitHub prerelease flag does not claim stable acceptance. The maintainer authorizes the first `v5.0.0` GitHub beta with unfinished Library input/export/personal-view checks and performance tests disclosed as unverified and deferred to stable. Package integrity, exact source/package/controller provenance, upgrade safety and normal checked publication remain mandatory; no missing or adverse result is reclassified as passed. Stable publication still requires every applicable verdict. No native test is counted as passed when unavailable, refused or not run.

Do not execute another local native job if the maintainer's worker already owns the same scenario. Three total agent slots and one heavy native workload per admitted machine remain the working capacity rule; a multiplayer scenario may require its intended simultaneous participants. Preserve and restore mod-list/settings controls.

## Report resolution

`VER-08` — Each reported player failure retains its own open issue or linked canonical incident until its actual scope is resolved. A release-delivery umbrella, diagnostic patch or reduced reproduction MUST NOT absorb or close an unresolved original case. Preserve the original wording, attachments, known working/failing versions and exact-input custody once; check existing custody before asking for anything again. Maintainers own reduction, investigation, testing and delivery. Reporter confirmation is optional, and silence is not evidence of success.

After exhausting reasonably available original inputs, relevant independent reductions and subsequent public reports, the maintainer may disposition an inactive tracking issue individually as incomplete/not planned pending new evidence, rather than as fixed. Its separately linked canonical original incident remains explicitly unverified, with the existing evidence, exact missing inputs and actionable reopening condition. A reproducible supported failure or credible unresolved current defect remains active; a timeout disposition cannot waive actual required preservation or release acceptance.

For a functional repair, demonstrate that the original failing implementation fails the regression and the repaired implementation passes independently specified behavior. Keep the reduced mechanism test and the original configuration's verdict separate. Before public repair claims, review every affected family/reference, engine capability and relevant fresh/earned/partial/queued state; deliberately exercise multiple related invalid inputs when first-failure termination could hide another defect. Record selected boundaries and omissions instead of claiming all arbitrary mod combinations are covered.

Qualify the actual candidate package on the retained original input and the applicable initialization, configuration, ordinary completion, save/reload, client and performance paths. Preserve foreign state and all adverse observations. Missing inputs or unavailable execution leave that case unverified; they do not stop independent ready work or authorize a guessed repair. A complete resolution includes the exact delivered version/artifact and verified delivery, not only a merged source change.

The PR's report-resolution fields distinguish diagnostic, partial, unverified, functional-candidate and complete work. The existing branch-policy check rejects automatic issue-closing directives in PR descriptions or introduced commit messages unless the declaration is complete and its required evidence fields are populated. This is a structural consistency check. Independent review must still verify that linked evidence proves the claimed case, that native applicability is justified and that delivery refers to the tested bytes. Manual issue closure remains subject to the same evidence requirement.

Suggestions preserve the original intended use and receive an explicit accepted, declined, deferred or superseded decision with a reason. For accepted work, define observable acceptance criteria and applicable compatibility constraints before implementation, then verify and deliver them without requiring the requester to manage the work or act as its acceptance tester. A declined or duplicate request may close with that actual disposition and canonical link; it must not be described as implemented or repaired.

## Historical preservation before stable

`VER-07` — Before declaring MIR5 stable, reconcile the historical tests, fixes, accepted requests and design decisions in the existing [continuity inventory](inventory/continuity.json) and [original request ledger](programmes/community-requests.json). Inventory published tags/packages, changed tests and fixtures, issue/PR discussions, changelogs, accepted design/playtest records and retained screenshots; deduplicate identical Git blobs instead of rereading each release. Account for all inventoried sources, grouping equivalent test intents or superseded machinery with their original references rather than requiring separate semantic work per blob or patch. Every applicable delivered behavior or accepted decision needs its original identity/decision, current implementation and adequate verification mapping. Unreviewed source groups, missing inputs and uncertain intent remain unresolved. An initial source inventory or source-route mapping does not complete this gate.

Retain correct tests; port only obsolete harness boundaries around valid independent expectations; consolidate duplicates while preserving their obligation links. Retire implementation-only compiler assertions, and preserve proposed, rejected and superseded decisions without turning them into promised features. Do not import the old framework or automatically rewrite/rerun every historical campaign. A changed oracle or mock needs an accepted historical decision or independent engine evidence. New regression controls must detect the known broken behavior, not merely accept the candidate's element names or mock geometry.

Start with the accepted 4.2 Library interaction amendment recorded under `CONT-10`: retained stable window, usable split browse/details with a narrow-screen fallback, continuous lists, working search/dropdowns, localized discovery, settings provenance, personal state, diagnostics/exports and native-research handoff. Do not restore superseded pagination/shrinking tabs or withheld queue authority. Host behavior, rendered screenshots and actual mouse/keyboard input establish separate scopes. Check the affected tabs, sizes/scales, long English/German text, lifecycle and burst/closed-view costs on the changed candidate; retain unrelated technology/migration results under their original inputs. Published 5.0.0 bytes remain fixed, and affected beta-to-successor state continuity needs its own result.

Native UI preparation must exercise the dispatcher's actual path resolution, archive-role binding, directory creation and launch validation before starting Factorio. Validate the complete config/write-data/output/capture composition with a cheap temporary-directory control. Review a bounded permitted action sequence before dispatch, then enforce desktop, process/window identity, foreground, geometry and state guards at each action and stop on an unexpected state. This does not bypass any existing safeguard or turn preparation into native acceptance.

## Implementation status

The companion case catalogue preserves the original acceptance requirements and their initial not-run status; it is not a native-result registry. The current ordered host driver exercises Generator, settings, compatibility, runtime, SDK, packaging and fixture controls, while exact native evidence and remaining gates are recorded in [progress](../docs/progress.md) and its named chains. The layout exporter was retired after canonical adoption. Host assertion counts, fixture controls and repository checks do not qualify native saves, clients or elapsed speed.

Two independent API consumer mods must pass before API 1.0 stability. Keep the host-only mock run, native load and actual effect/state observations separate.

## Additional determinism and consumer gates

`VER-05` — The deterministic property cases in [Determinism](determinism.md) are required wherever applicable. Repeat equal-input runs, vary irrelevant inputs and insertion histories independently, distinguish ordering-sensitive from ordering-insensitive contracts, and record semantic output separately from elapsed-time samples. Test a real second client; multiple forces in one process are not a multiplayer test.

`VER-06` — A cached test result is reusable only when all consumed inputs are demonstrably unchanged: relevant source/package members, actual engine and mod bytes, settings, save/fixture bytes, harness, scenario and measurement endpoint. Shared path or uncertain impact widens coverage. A reused result retains its original execution identity. No candidate may revise its oracle or lower its threshold as part of claiming that it passed. Before a native replay, bind the previously qualified actual fixture/controller bytes, including any private correction; either adopt that correction in the versioned canonical fixture or explicitly reuse its exact retained overlay. Check runtime selection guards as well as archive metadata. Qualification fixtures must not blanket-enable or research all prototypes on MIR-owned forces unless the operation itself is an explicitly named adversarial input; grant only the authored prerequisites needed for the independent observation and preserve unrelated retirement/debit state.

These remain product acceptance requirements. Current host tests and source/package checks cover their named boundaries; native acceptance requires the exact engine/profile/scenario evidence above. Canonical relocation preserves original receipt and fact bytes, resolving only former source/spec/tests root prefixes at consuming lookup boundaries.
