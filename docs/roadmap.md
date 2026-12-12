---
title: "MIR5 roadmap"
status: current
applies_to: "MIR5 stable completion and compatible 5.x evolution"
audience: maintainer-and-contributor
doc_type: roadmap
owner: mir-maintainers
last_reviewed: 2026-12-11
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-milestone-sequencing
---

# MIR5 roadmap

[MIR 5.0.58](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.58) was the first public stable release; its [first-stable acceptance and delivery](progress.md#published-5058-first-stable) remains immutable. [MIR 5.0.59](progress.md#published-5059-final-planned-stable) is the latest stable and designated final planned 5.0 release: [exact candidate qualification](progress.md#exact-5059-final-stable-qualification-verdict), checked GitHub and primary delivery, individual support dispositions and umbrella closure all passed. **The bounded [5.0.60 maintenance correction](implementation/mir5060-maintenance.md) is now first; 5.1 remains the next minor train.** Select current assignments in [TODO](todo.md#post-stable-work-queue). The [completion plan](implementation/mir5-completion-plan.md) owns the 16 work packages and [progress](progress.md) records results.

## Milestones

Milestones 0–2 established the programme and qualified first stable. The exact .59 stable passed its then-applicable foundation qualification and checked delivery. The new Factorio+ report reopens a specific compatibility obligation. Complete the .60 maintenance plan before proceeding with the single compatible 5.1 platform train.

| Train | Purpose | Release target |
| --- | --- | --- |
| 5.0.x foundation — bounded maintenance reopened | Retain the accepted foundation and correct the shared native continuation interval and ownership mechanism across the six existing families, preserving saved rights. | [5.0.60 maintenance plan](implementation/mir5060-maintenance.md); keep .59 stable until qualified .60 receives the maintainer's GO and delivery. Preserve .58 as first stable. |
| 5.1.x — after qualified .60 | One compatible platform: shared preservation, declarative families, public infinite-family API/SDK, selected wider interoperability and Library integration. | One integrated first stable minor, with maintenance patches as needed; [concrete first slice](implementation/mir5-completion-plan.md#concrete-51-vertical-slice-planning-not-implemented) reviewed and next, not yet implemented. |
| Later 5.x | Maintain the platform and add independently justified capabilities. | No reserved 5.2, 5.3 or later thematic release. |

Design the trains together and integrate bounded, independently reviewed changes. Do not defer a qualified urgent 5.0 repair until new capabilities are finished.

### Remainder of 5.0.x

The following finite exit criteria governed the .59 foundation designation and remain the supported-scope acceptance contract. The focused .60 work is reopened under its own plan, without automatically reopening unrelated evidence. The [independent audit](progress.md#final-50-release-reopened-after-independent-audit) names the concrete reopened native gates and issue dispositions; the [exact 5.0.59 qualification verdict](progress.md#exact-5059-final-stable-qualification-verdict) and [verified final publication/primary delivery](progress.md#published-5059-final-planned-stable) record actual closure. Human Portal custody remains distinct. These are not unbounded requirements to test every historic or unadmitted combination before 5.1; neither a release label nor new completion wording substitutes for actual evidence.

| Outcome | Work and owner | Evidence to finish |
| --- | --- | --- |
| Portal delivery (WP-15) | Human maintainer reconciles the public listing against the nine eligible frozen ZIPs. | [Current .59 readback](progress.md#5060-maintenance-intake-and-host-experiment) found all nine matching and also experimental F018 listed; retain its experimental classification, do not repeat the discrepancy without a reviewed support decision. F006–F012 stay GitHub-only. |
| Paid work and original reports (WP-02/03/04/08) | Diagnose the original failing origin, protected save, dependency selection and settings; fix the common invariant. | Original cases carry their own before/after and delivery evidence. For unavailable originals retain controlled results, missing inputs and a way to resume. A known required preservation failure blocks the affected release. |
| Existing commitments (WP-01/07/08/09/14) | Reconcile all 87 requests and 17 continuity subjects by ID, including delivered compatibility, Library, settings and localization. Separate existing obligations from new proposals. | Each disposition identifies the applicable engine/profile, evidence or missing input and remaining action. Delivered, declined, upstream-limited, deferred and unverified stay distinct. |
| High-risk internals (WP-02/05/06/07/09/13) | Consolidate equal queue/paid-work rules in worker cargo, native credits and caps; separate historical readers from current operations; reduce Library duplication. Prepare compatible-minor record readers. | Remove the displaced logic; test valid, adverse, foreign and invested cases. Apply native upgrade and cold-load proof to affected writes. Preserve identities and measured budgets. |
| Tooling and succession (WP-10/12/13/14/15) | Consolidate portable tooling/fixtures, reconcile old PRs, branches, output custody and docs, and begin contributor handoff. | Clean-checkout build, focused checks and evidence recovery work without private instructions. Measure removed duplication, affected runtime and peak output; retire superseded paths after their consumers and custody are resolved. |
| Final foundation (WP-15) | Freeze one coherent release candidate and review actual selected origins and supported scope. | All applicable upgrade, native/client, performance, package, review and delivery gates pass; designate the final stable 5.0 release on its exact qualified bytes before moving the line. |

For supported research-mod interactions cover materially different addition into an existing modded save, coexistence, either removal order, replacement, removal/return, changed startup settings or prices, force lifecycle, invested/queued work and foreign or unknown ownership. Use actual reports and representative same-class and opposing cases, not a Cartesian product. Where historical terms disappear before configuration, qualify a preparation route or retain its explicit support limitation.

The 5.0 exit is finite: no known required supported save-loss or critical regression; existing applicable obligations are qualified and delivered or have their contract-permitted explicit disposition; the five original reports and carried ledger are reconciled without claiming missing inputs passed; all applicable release gates pass. Unavailable originals and unadopted new capabilities do not by themselves veto a qualified patch. Do not move a known required defect to 5.1 to satisfy this exit.

Select patches for concrete qualified benefits or necessary compatible repairs. If the existing stable bytes meet the final 5.0 obligations without a product change, qualify that exact release as final; no new version is needed. Docs and tooling can land without a player version. Retain the [daily decision point](development.md#daily-release-cadence) and skip unqualified slots. Portal delivery remains a separate maintainer-owned obligation; independent development continues.

### Compatible 5.x evolution

Aim to deliver the major compatible platform changes together in 5.1. Prepare the design and tests during 5.0; keep unqualified new capabilities out of its release candidate. The [integration order](implementation/mir5-completion-plan.md#integration-order) determines dependencies between these independent implementation slices.

| Deliverable | Design boundary | Demonstration that earns completion |
| --- | --- | --- |
| Compatible minor (WP-02/05/06/15) | Authenticate prior records; separate observation, admission, native writes and readback where actual callers benefit. Keep edition, product, public API and saved-schema versions distinct. | Actual final-5.0 and required origins upgrade, pay new research and pass two cold reloads with earned effects, original terms, ordered work, foreign state and existing API consumers preserved. |
| Declarative families and interoperability (WP-06/07/08) | Stable identity, science, price, effect and provider bindings; explicit activation and narrow owned transitions. Add operations only for genuinely different semantics. | Add one ordinary built-in family and a further provider instance without editing the Generator. Qualify named new provider/competing-mod routes with meaningful physical results, actual present/absent or replacement cases, and foreign/invested opposition. |
| Public API and SDK (WP-11) | Qualify additive [API-07](../spec/api.md#planned-infinite-family-capability) using the same native constructors and admitted services, preserving API 1.0 behavior. | Independent companion and distinct same-class declaration pay real infinite research and observe the effect; old consumers, optional absence, invalid/conflicting inputs, presentation/settings/caps and applicable save/upgrade/client paths pass. Publish matching docs and SDK examples. |
| Research Library and player integration (WP-09/10/11) | Read-only research projection and native queue authority; select real external query/presentation or queue integration with a usable upstream contract. | New declared families participate in intended views; existing UI behavior and localizations survive. Qualify any named external interface on actual mod/client inputs. Bound closed-view work, latency and retained memory. |
| Sustainable engineering (WP-10/12/13/14/15) | One implemented portable workflow and independent expected results; continue safe consolidation across both trains. | An independent contributor reproduces a modification, check, SDK use, freeze and evidence recovery through the [handoff exercise](../CONTRIBUTING.md#maintainer-handoff). Measure edit spread, duplicated owners, elapsed time and peak output. Record actual publication/custody access separately. |

After the .60 work closes, the [selected 5.1 work](implementation/mir5-completion-plan.md#concrete-51-vertical-slice-planning-not-implemented) defines the integrated scope. Keep the original request IDs and first-stable obligations. Record any proposed scope change, its user impact and the maintainer's decision before changing acceptance. An unavailable input remains open whenever a required claim depends on it. A demonstrated limitation may satisfy a predeclared refusal case. It cannot count as successful interoperability. WP-16 visibility research remains independent.

**Development decision, 11 December 2026: the first public 5.1 release is 5.1.0 stable.** Develop through checked PRs into `dev`. Keep candidate packages internal. No public 5.1 beta, RC, prerelease, release tag or Portal upload precedes full stable acceptance. A review date never forces publication. The [completion criteria](implementation/mir5-completion-plan.md#first-public-510-decision) apply to the entire integrated candidate. Keep 5.0 maintenance available independently. Preserve published bytes and use a new version for any subsequent public correction.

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
