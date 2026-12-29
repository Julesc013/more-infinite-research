---
title: "MIR5 roadmap"
status: current
applies_to: "MIR5 stable completion and compatible 5.x evolution"
audience: maintainer-and-contributor
doc_type: roadmap
owner: mir-maintainers
last_reviewed: 2026-12-28
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-milestone-sequencing
---

# MIR5 roadmap

[MIR 5.0.58](progress.md#published-5058-first-stable) was the first public stable release. [MIR 5.0.59](progress.md#published-5059-final-planned-stable) closed the earlier foundation scope, and [MIR 5.0.60](progress.md#published-5060-final-planned-stable) completed the planned foundation qualification. **[MIR 5.0.65](progress.md#published-5065-maintenance-release) is the latest public stable release. 5.1 remains the next minor milestone.** The [completion plan](implementation/mir5-completion-plan.md) owns the 16 work packages, [TODO](todo.md#post-stable-work-queue) selects the next work, and [progress](progress.md) records the results.

## Milestones

Milestones 0–2 established the programme and qualified first stable. The [5.0.60 repair](implementation/mir5060-maintenance.md) addressed Factorio+ and passed its recorded gates. The [December incident review](implementation/mir5065-maintenance.md) identifies a worker case outside that coverage. Keep stable maintenance on `dev` and the compatible minor on `dev-5.1`.

| Train | Purpose | Release target |
| --- | --- | --- |
| 5.0.x maintenance | [5.0.65 delivered](progress.md#published-5065-maintenance-release) the worker cargo and braking repairs. Continue Bob and Angel material availability and the Galore investigation as independent cases. | Qualify each follow-up against the current stable origin before selecting it for the next maintenance patch. |
| 5.1.x in development | Shared preservation, declarative families, public infinite-family API and SDK, wider interoperability and Library work. | Keep [draft #3313](https://github.com/Julesc013/more-infinite-research/pull/3313) separate. Reconcile [maintenance regressions](implementation/mir5065-maintenance.md#carry-forward-to-51) before integration review. |
| Later 5.x | Maintain the platform and add independently justified capabilities. | No reserved 5.2, 5.3 or later thematic release. |

Design the trains together and integrate bounded, independently reviewed changes. Do not defer a qualified urgent 5.0 repair until new capabilities are finished.

### Remainder of 5.0.x

**Next maintenance decision.** Use published 5.0.65 as the current upgrade origin. Qualify the Bob and Angel material work and the exact Angel's Galore case independently against [the patch criteria](implementation/mir5065-maintenance.md#release-decision). Keep the reported MIR-only startup open for its original launch inputs. A confirmed in-scope save loss or release regression stops publication. Recheck the upgrade origin at freeze and retain the separate criteria for the designated final 5.0 release.

The following criteria governed the .59 foundation designation and the .60 final foundation qualification. The [December audit](progress.md#5060-qualification-reopened-by-the-december-audit) identifies the reopened gates and their exact results. [Verified 5.0.60 GitHub and primary delivery](progress.md#published-5060-final-planned-stable) closes the supported foundation scope. Human Portal delivery remains a separate obligation. These criteria continue to govern supported 5.0 maintenance.

| Outcome | Work and owner | Evidence to finish |
| --- | --- | --- |
| Portal delivery (WP-15) | Human maintainer reconciles the public listing against the nine eligible frozen ZIPs. | [11 December .59 readback](progress.md#5060-maintenance-intake-and-host-experiment) found all nine matching and also experimental F018 listed; retain its experimental classification, do not repeat the discrepancy without a reviewed support decision. F006–F012 stay GitHub-only. |
| Paid work and original reports (WP-02/03/04/08) | Diagnose the original failing origin, protected save, dependency selection and settings; fix the common invariant. | Original cases carry their own before/after and delivery evidence. For unavailable originals retain controlled results, missing inputs and a way to resume. A known required preservation failure blocks the affected release. |
| Existing commitments (WP-01/07/08/09/14) | Reconcile all 87 requests and 17 continuity subjects by ID, including delivered compatibility, Library, settings and localization. Separate existing obligations from new proposals. | Each disposition identifies the applicable engine/profile, evidence or missing input and remaining action. Delivered, declined, upstream-limited, deferred and unverified stay distinct. |
| High-risk internals (WP-02/05/06/07/09/13) | Consolidate equal queue/paid-work rules in worker cargo, native credits and caps; separate historical readers from current operations; reduce Library duplication. Prepare compatible-minor record readers. | Remove the displaced logic; test valid, adverse, foreign and invested cases. Apply native upgrade and cold-load proof to affected writes. Preserve identities and measured budgets. |
| Tooling and succession (WP-10/12/13/14/15) | Consolidate portable tooling/fixtures, reconcile old PRs, branches, output custody and docs, and begin contributor handoff. | Clean-checkout build, focused checks and evidence recovery work without private instructions. Measure removed duplication, affected runtime and peak output; retire superseded paths after their consumers and custody are resolved. |
| Final foundation (WP-15) | Freeze one coherent release candidate and review actual selected origins and supported scope. | All applicable upgrade, native/client, performance, package, review and delivery gates pass; designate the final stable 5.0 release on its exact qualified bytes before moving the line. |

For supported research-mod interactions cover materially different addition into an existing modded save, coexistence, either removal order, replacement, removal/return, changed startup settings or prices, force lifecycle, invested/queued work and foreign or unknown ownership. Use actual reports and representative same-class and opposing cases, not a Cartesian product. Where historical terms disappear before configuration, qualify a preparation route or retain its explicit support limitation.

The 5.0 exit is finite: no known required supported save-loss or critical regression; existing applicable obligations are qualified and delivered or have their contract-permitted explicit disposition; the five original reports and carried ledger are reconciled without claiming missing inputs passed; all applicable release gates pass. Unavailable originals and unadopted new capabilities do not by themselves veto a qualified patch. Do not move a known required defect to 5.1 to satisfy this exit.

Select patches for concrete qualified benefits or necessary compatible repairs. If the existing stable bytes meet the final 5.0 obligations without a product change, qualify that exact release as final; no new version is needed. Docs and tooling can land without a player version. Retain the [daily decision point](development.md#daily-release-cadence) and skip unqualified slots. Portal delivery remains a separate maintainer-owned obligation; independent development continues.

### Compatible 5.x evolution

**Measure 5.1 by what the next contributor can do.** First protect the [paid-work comparison](implementation/mir5-completion-plan.md#first-paid-work-comparison). Then compare the ordinary worker path with native alternatives, remove displaced decisions and prove one previously unseen same-class provider can be added through declarations and one independent companion through the SDK. The [experiments](implementation/mir5-completion-plan.md#simplification-experiments) define what counts as reuse. A successful demonstration on one class leaves genuinely new behaviour subject to design review. Preserve the 5.0 line and keep [draft #3313](https://github.com/Julesc013/more-infinite-research/pull/3313) open until the maintainer's handoff decision.

Aim to deliver the major compatible platform changes together in 5.1. Prepare the design and tests during 5.0; keep unqualified new capabilities out of its release candidate. The [integration order](implementation/mir5-completion-plan.md#integration-order) determines dependencies between these independent implementation slices.

| Deliverable | Design boundary | Demonstration that earns completion |
| --- | --- | --- |
| Compatible minor (WP-02/05/06/15) | Authenticate prior records; separate observation, admission, native writes and readback where actual callers benefit. Keep edition, product, public API and saved-schema versions distinct. | Actual final-5.0 and required origins upgrade, pay new research and pass two cold reloads with earned effects, original terms, ordered work, foreign state and existing API consumers preserved. |
| Declarative families and interoperability (WP-06/07/08) | Stable identity, science, price, effect and provider bindings; explicit activation and narrow owned transitions. Add operations only for genuinely different semantics. | Add one ordinary built-in family and a further provider instance without editing the Generator. Qualify named new provider/competing-mod routes with meaningful physical results, actual present/absent or replacement cases, and foreign/invested opposition. |
| Public API and SDK (WP-11) | Qualify additive [API-07](../spec/api.md#planned-infinite-family-capability) using the same native constructors and admitted services, preserving API 1.0 behavior. | Independent companion and distinct same-class declaration pay real infinite research and observe the effect; old consumers, optional absence, invalid/conflicting inputs, presentation/settings/caps and applicable save/upgrade/client paths pass. Publish matching docs and SDK examples. |
| Research Library and player integration (WP-09/10/11) | Read-only research projection and native queue authority; select real external query/presentation or queue integration with a usable upstream contract. | New declared families participate in intended views; existing UI behavior and localizations survive. Qualify any named external interface on actual mod/client inputs. Bound closed-view work, latency and retained memory. |
| Sustainable engineering (WP-10/12/13/14/15) | One implemented portable workflow and independent expected results; continue safe consolidation across both trains. | An independent contributor reproduces a modification, check, SDK use, freeze and evidence recovery through the [handoff exercise](../CONTRIBUTING.md#maintainer-handoff). Measure edit spread, duplicated owners, elapsed time and peak output. Record actual publication/custody access separately. |

The [selected 5.1 work](implementation/mir5-completion-plan.md#concrete-51-vertical-slice) defines the integrated scope. Review [research economics and player choices](implementation/mir5-completion-plan.md#economics-and-player-choices) within that programme. Keep the original request IDs and first-stable obligations. Record any proposed scope change, its user impact and the maintainer's decision before changing acceptance. An unavailable input remains open whenever a required claim depends on it. A demonstrated limitation may satisfy a predeclared refusal case. It cannot count as successful interoperability. WP-16 visibility research remains independent.

**Maintainer direction, 22 December 2026.** GitHub prereleases are part of 5.1 development. Only an integrated stable release goes to the Mod Portal. This supersedes the 11 December decision to keep every pre-stable build private. A review date never forces a release. [Stable acceptance](implementation/mir5-completion-plan.md#first-stable-51-decision) still covers the entire agreed product.

### Planning and handoff

**Implementation decision, 23 December 2026.** Keep [draft #3313](https://github.com/Julesc013/more-infinite-research/pull/3313) open. Use temporary `dev-5.1` for implementation, integration and testing throughout major development. This replaces the earlier plan to merge the design first. Commit and push small reviewable changes, starting with WP-05/06. Keep the [completion plan](implementation/mir5-completion-plan.md#integration-order) as the work breakdown, [TODO](todo.md#post-stable-work-queue) as the queue, the specs as contracts and [progress](progress.md) as evidence.

Keep `dev` and `main` available for 5.0 maintenance. Before handoff, reconcile every applicable stable correction, outstanding review and upgrade origin. Require a coherent build, substantial feature completion, independent review, tested representative upgrades and extension cases, and all four checks at the exact head. Report any gaps in qualification, risks and the proposed prerelease sequence. Stop for the maintainer's integration decision before merging into `dev` or publishing 5.1. Verify the resulting tree and release inputs again after any later integration.

### Development stages and publication

| Stage | Evidence to advance | Distribution |
| --- | --- | --- |
| Planning | Reconcile the release baseline, interfaces, adverse cases, intended breaks and first experiment. | Private development on `dev-5.1`. |
| Alpha | Demonstrate each change on protected copies and opposing cases. Integrate and test the full programme on `dev-5.1`. | Iterate privately through handoff. After approved integration, consider a numeric GitHub prerelease when the public gates below pass and outside testing will answer a specific question. |
| Beta | Exercise the integrated systems with real worlds, providers, old consumers and independent SDK users. Document known limits, feedback needed and recovery options. | GitHub prerelease. Include actual tested scope and exact inputs. Triage reports into the existing queue. |
| Release candidate | Freeze features and public contracts. Verify the exact package inventory against the full intended stable matrix. Reopen affected evidence for every change. | Internal or GitHub prerelease. Use a fresh number for another public build. |
| Stable | Complete the integrated verdict, normal promotion, integrity and delivery checks. | Normal GitHub stable release, then the maintainer uploads the identical eligible ZIPs to the Portal. |

Alpha, beta and release candidate describe readiness. They never enter the source version, tag or ZIP name. For example, if `v5.1.0` is a public prerelease, its Factorio 2.1 ZIP is `5.1.21000`. The next public build is `v5.1.1` with `5.1.21001`. The first stable number depends on the actual sequence. Never reuse an earlier version or silently relabel a public candidate. Reserve space for stable and maintenance within the existing patch range. A new stable number needs matching metadata, packages and qualification.

Every public build needs the applicable [upgrade matrix](../spec/migrations.md#release-tier-upgrade-matrix), exact reviewed inputs, checks, supported save safety, package integrity, honest disclosure of outstanding work, checked promotion, tag verification and anonymous readback under the [publication procedure](development.md#github-publication-after-a-reviewed-verdict). The first public prerelease is a landmark release. No 5.0 beta deferral carries forward automatically. Use GitHub prerelease metadata and keep the stable release marked latest. Test on protected copies. A return to stable starts from the original matching save and setup.

## Version and release policy

At freeze identify the most recent actual public stable release and all public releases after it. Upgrade **each origin independently** on Factorio 1.0, 1.1, 2.0 and 2.1 using matching editions. The first prerelease, first stable and designated final stable of a new minor add applicable historical-major and cross-engine routes under the [migration contract](../spec/migrations.md#release-tier-upgrade-matrix). Qualify the exact designated final release before moving the minor line; one stable release can satisfy first and final obligations if both applicable scopes are met. Retain .58 for cumulative checks when economical. Reuse evidence only under [VER-06](../spec/verification.md#additional-determinism-and-consumer-gates), preserving input equivalence and original execution identity.

Follow the [cadence](development.md#daily-release-cadence), [version and maturity policy](development.md#source-release-versions-and-maturity) and [branch policy](development.md#development-line-and-maintenance-branches). Once dev moves to 5.1, a required 5.0 correction starts from its appropriate published tag on a bounded task branch and is reconciled into the active line. There are only three permanent branches: main, dev and legacy.

An incompatible internal representation can still fit MIR5 when authentic saved facts remain readable and public meaning is preserved. Consider a product-major change only when a concrete requirement makes a promised contract impossible to preserve through a supported migration or coexistence path. Record affected users/saves, alternatives, last compatible release and transition/support decision first. Source patch numbers run from 00 to 99; product, edition, saved schema and API versions remain independent.

## What long-term success looks like

MIR5 is ready for maintenance-only operation when a second person can repeat the following work from the public guides and authorized evidence. Record commit, editions, outcome and restrictions in the existing progress or release record.

- A player can choose the edition, back up and upgrade a supported save, and report a failure with enough detail to distinguish lost work from a disabled feature or upstream restriction.
- A modder can build the documented companion, discover capabilities and add an ordinary family through the API. A contributor can trace a declaration to the native effect and run a focused regression.
- A release maintainer can independently assemble and verify a candidate, restore evidence and follow authorized publication and recovery paths. Any remaining dependency on the original maintainer is explicit until authority is delegated and verified.
- Each promised supported behavior has applicable evidence. Every remaining request or unavailable history has a reviewed disposition. A future regression, changed engine/provider, worthwhile capability or loss of evidence/access is a concrete reason to resume work.
