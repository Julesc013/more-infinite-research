---
title: "MIR5 roadmap"
status: current
applies_to: "MIR5 stable completion and compatible 5.x evolution"
audience: maintainer-and-contributor
doc_type: roadmap
owner: mir-maintainers
last_reviewed: 2027-01-01
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-milestone-sequencing
---

# MIR5 roadmap

[MIR 5.0.58](progress.md#published-5058-first-stable) was the first public stable release. [MIR 5.0.59](progress.md#published-5059-final-planned-stable) closed the earlier foundation scope, and [MIR 5.0.60](progress.md#published-5060-final-planned-stable) completed the planned foundation qualification. **[MIR 5.0.66](progress.md#published-5066-maintenance-release) is the latest public stable release. 5.1 remains the next minor milestone.** The [completion plan](implementation/mir5-completion-plan.md) owns the 16 work packages, [TODO](todo.md#post-stable-work-queue) selects the next work, and [progress](progress.md) records the results.

## Milestones

Milestones 0–2 established the programme and qualified first stable. The [5.0.60 repair](implementation/mir5060-maintenance.md) addressed Factorio+ and passed its recorded gates. The [December incident review](implementation/mir5065-maintenance.md) identifies a worker case outside that coverage. Keep stable maintenance on `dev` and the compatible minor on `dev-5.1`.

| Train | Purpose | Release target |
| --- | --- | --- |
| [5.0.67](todo.md#turn-1-for-5067) · ordinary repair | Finish Tin and Zinc, including the distinct narrow Tin path. Add Wooden board, Basic circuit board, Multi-layer circuit board and Advanced processing unit. | All six products work in the promised selections, supported blockers are resolved and exact packages pass [release acceptance](implementation/mir51-research-audit.md#release-evidence). Preserve issued terms and paid predecessors. |
| [5.0.68](todo.md#turn-2-for-5068) · catalogue target | Restore safe coverage across the [twenty materials and wider controls](implementation/mir51-research-audit.md#5068-catalogue-and-switch-work). | Recheck what actually shipped in .67. Close all feasible gaps, account for external owners and prove the actual effect or limitation of every visible control. Apply the [maintenance exit](#remainder-of-50x) before switching lines. |
| Further 5.0.x if needed | Complete an outstanding obligation or repair a supported regression. | A patch number grants no final designation. Keep `dev` on maintenance until the exact designated release qualifies. |
| [5.1.0](todo.md#turn-3-for-510) · compatible redesign | Reconcile [draft #3313](https://github.com/Julesc013/more-infinite-research/pull/3313) after handoff. Simplify ownership, preservation, family declarations, settings, Library and the public API and SDK. | Preserve the [nine stable editions, experimental F018 and early F006–F012 builds](../spec/targets.md) at their existing support levels. Prove an invested upgrade and an independent extension on an unchanged MIR ZIP. |
| Later 5.x | Maintain the platform and add independently justified capabilities. | No reserved 5.2, 5.3 or later thematic release. |

Design the trains together and integrate bounded, independently reviewed changes. Do not defer a qualified urgent 5.0 repair until new capabilities are finished.

### Remainder of 5.0.x

**Release decisions.** Use the [queue](todo.md#post-stable-work-queue) and [research audit](implementation/mir51-research-audit.md). The earlier 5.0.67 build is a comparison input. It contains no circuit additions. Require positive results for every promised product before releasing .67. Keep the original MIR-only startup and Angel’s Galore cases distinct from constructed tests. .68 is the intended catalogue completion point. It can be the final 5.0 release only after a separate assessment on its exact bytes. Neither patch is designated final here.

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

**Exit from maintenance.** Verify delivery of the agreed catalogue scope and the [handoff test](implementation/mir5-completion-plan.md#handoff-test-for-51). Require the existing supported obligations, applicable tests and independent release evidence. Resolve any known required save loss or critical regression. Reconcile the five original reports and carried ledger without claiming that missing inputs passed. An accurate omission reason does not establish playable coverage. Unavailable original installations remain separate from representative qualifications.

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

The [selected 5.1 work](implementation/mir5-completion-plan.md#concrete-51-vertical-slice) defines the integrated scope. Keep the original request IDs and first-stable obligations. Record any proposed scope change, its user impact and the maintainer's decision before changing acceptance. An unavailable input remains open whenever a required claim depends on it. A demonstrated limitation may satisfy a predeclared refusal case. It cannot count as successful interoperability. WP-16 visibility research remains independent.

**Integration boundary.** The [22 and 23 December decisions](https://github.com/Julesc013/more-infinite-research/blob/6ba44f682ed5336ec73533803fdb946b686cad91/docs/roadmap.md#planning-and-handoff) allowed separate development on `dev-5.1`. Use the [handoff test](implementation/mir5-completion-plan.md#handoff-test-for-51) before moving `dev`. Evaluate the combined player tree and real upgrade independently of whether Git reports conflicts. Retain the last published maintenance tag as the base for urgent 5.0 work.

**Evaluate a later major separately.** Compare the same paid saves, settings, API consumers and gameplay with all current builds, a 1.0 floor, a 2.0 floor and 2.1 alone. Identify the code, qualification work and users each option actually affects. Require a supported last build and tested bridge for the affected saves before deciding to change a floor.

### Checkpoints for 5.1.0

Use private engineering builds by default to reserve **5.1.0** for the first public stable. These are review points within the [integration plan](implementation/mir5-completion-plan.md#integration-order).

| Checkpoint | Evidence needed |
| --- | --- |
| Prototype | Test the assumptions about ownership, cap reopening, price boundaries and how little needs to persist. Keep experimental identities out of live saves. |
| Integration alpha | Upgrade a genuine 5.0 investment. Demonstrate one uniform, one staged and one external benefit, worker completion and a working companion. Retire displaced ordinary code where equivalence holds. |
| Beta | Demonstrate the intended features, both external consumers, settings and Library. Freeze identity and migration expectations. |
| Release candidate | Stop unrelated changes. Bind exact inputs, evidence and support claims. A repair reopens affected observations. |
| Stable | Meet the [first stable decision](implementation/mir5-completion-plan.md#first-stable-51-decision), deliver and verify the exact release. Keep Portal publication with the maintainer. |

A decision to seek public prerelease feedback must identify the question requiring it, the public version sequence and the cost of extra upgrade origins. Publishing a numeric prerelease consumes that version. Changed packages need a later number and can move first stable beyond 5.1.0. Never reuse a public ID for different bytes.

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
