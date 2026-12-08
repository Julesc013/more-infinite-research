---
title: "MIR5 roadmap"
status: current
applies_to: "MIR5 stable completion and compatible 5.x evolution"
audience: maintainer-and-contributor
doc_type: roadmap
owner: mir-maintainers
last_reviewed: 2026-12-08
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir5-milestone-sequencing
---

# MIR5 roadmap

[MIR 5.0.58](https://github.com/Julesc013/more-infinite-research/releases/tag/v5.0.58) is the first public stable release. Its [acceptance and delivery record](progress.md#published-5058-first-stable) identifies the tested editions, saves, clients, performance comparisons and distributed bytes. Keep that release available as a regression reference. Select current assignments in [TODO](todo.md#post-stable-work-queue). The [completion plan](implementation/mir5-completion-plan.md) owns the 16 work packages and [progress](progress.md) records results.

## Milestones

The original milestones 0–2 established the programme, delivered corrections and qualified first stable. Milestones 3 and 4 cover compatible extension and lower maintenance cost. Work below uses the same packages. An owner can land a useful slice when its dependencies and evidence are ready.

### Remainder of 5.0.x

| Outcome | Work and owner | Evidence to finish |
| --- | --- | --- |
| Deliver the stable bytes through the Portal | The human maintainer reconciles the public listing against the frozen inventory for the nine eligible editions and uploads outstanding identical ZIPs through the official route. | Record edition, distribution version and downloaded hash against the GitHub freeze, or the exact undelivered edition. F018 and the early best-effort builds stay GitHub-only. |
| Resolve paid-work and support incidents (WP-02/03/04/08) | The support owner starts with a reported failing origin and its protected save, dependency selection and settings. The source owner tests the smallest mechanism that can account for the observed result. | An original case carries its own before/after and delivery evidence. If the original is unavailable, retain the controlled result, the missing input and a way to resume. A confirmed supported loss of research blocks the affected candidate. |
| Reconcile historical commitments (WP-01/08/14) | The ledger owner works through the existing 87 requests and 17 continuity subjects by ID. Begin with the Library and the paid-work cases that have newer release receipts. | Each disposition identifies the affected engine/profile, evidence or missing input, and remaining action. Keep delivered, explicitly declined, upstream-limited and unverified cases distinguishable. A family-level pass supports only the rows it actually exercises. |
| Make high-risk fixes cheaper (WP-05/06/09/12/13) | Start with one repeated decision in worker cargo or native credits. Trace both callers and their different ownership rules. Use the existing ordered-queue and paid-work helpers where the contracts agree. Perform the same exercise in the Library when a real change touches it. | Show which independent policy copy, native read/write, fixture setup or developer step disappeared. Run the old adverse case and the valid, foreign or already-invested case. For persistent writes include the applicable native upgrade and cold reloads. |
| Keep a repeatable patch path (WP-10/12/14/15) | The release owner freezes one qualified candidate. Retain the edition matrix, release inventory, protected inputs, measured budgets and evidence locations. The reviewer checks any claimed reuse against the inputs actually consumed. | The [release-tier matrix](../spec/migrations.md#release-tier-upgrade-matrix), affected controls, exact package verification and public download readback pass. A second person can locate the same evidence and identify the next safe action. |

Choose the next patch for a concrete player benefit, supported regression or warranted compatible repair. Documentation, evidence reconciliation and internal reviews can land on `dev` without a product version. Keep the [daily decision point](development.md#daily-release-cadence) and skip a release slot when there is no qualified change to ship. The 5.0 line can remain quiet indefinitely for its declared engines and support scope.

### Compatible 5.x evolution

| Deliverable | Design boundary | Demonstration that earns completion |
| --- | --- | --- |
| First compatible minor (WP-05/06/15) | Keep published IDs and migration filenames. Read authentic historical records with their original bounds. Separate observation, eligibility, native writes and readback only where an actual caller benefits. Keep product, edition, API and saved-schema versions independent. | Take an actual prior-minor save through the supported configuration change, new paid research and two cold reloads. Check the earned effect, original paid terms, queue order and levels, foreign state and existing API consumers. Apply all landmark routes required for that release tier. |
| Ordinary families and providers (WP-07/08) | Use declarations for identities, science, costs, effects and known bindings. Code owns selection, conflicts and engine operations. Add a new operation only when existing families cannot express the semantics faithfully. | Add one ordinary built-in family and one further instance of a known provider class without editing the Generator. Test the applicable edition, provider present/absent, a conflicting owner and an independent physical result. Record the files and policy decisions a contributor had to change. |
| Public API and SDK (WP-11) | Keep the released API 1.0 subset working. Develop the smallest additive capability needed by a real external author. The [API-07 contract](../spec/api.md#planned-infinite-family-capability) owns stage, formula, presentation, cap and removal semantics. | An independent companion uses only public imports to add a useful infinite family. Ordinary labs pay its authored cost and physical output reflects the award. A second same-class declaration, existing consumers, optional absence and applicable save/upgrade cases pass. Publish matching capabilities, example and conformance results. |
| Research Library (WP-09/10) | Separate selection/query state from rendering and event ownership at a demonstrated change boundary. Preserve lazy subscriptions, accurate availability, selection, scroll, localization and exports. | Compare the affected real client interactions, closed-view work, latency and memory to the qualified reference. Record raw observations and disposition. A smaller controller alone does not establish a performance improvement. |
| Tooling, tests and stewardship (WP-12/13/14/15) | Give each build, test-selection and release operation one implementation. Keep platform or engine adapters where they own a real difference. Share fixture construction while keeping independent expected results. Start the contributor and release handoff during 5.0.x. | An independent contributor completes the [handoff exercise](../CONTRIBUTING.md#maintainer-handoff). Superseded entry points can be retired after callers migrate and a clean checkout reproduces the supported path. Measure commands, dependencies, elapsed time and peak output for the affected workflow. |

The first compatible minor will be 5.1 if a minor is needed. These deliverables do not reserve 5.2, 5.3 or any later number. An API addition can ship when qualified, and a Library repair can ship on 5.0.x. WP-16 release visibility research remains independently scoped.

## Version and release policy

At freeze, find the most recent actual public stable release and all public releases after it. Upgrade **each origin independently** to the candidate on Factorio 1.0, 1.1, 2.0 and 2.1 using the matching editions. The first prerelease, first stable and designated final stable of a new minor add the applicable historical-major and cross-engine routes under the [migration contract](../spec/migrations.md#release-tier-upgrade-matrix). Qualify the exact designated final release before moving the minor line. Retain 5.0.58 for cumulative checks when economical.

An incompatible internal representation can still fit MIR5 when authentic saved facts can be read and the public meaning preserved. Use capability discovery and versioned API paths for extensions. Consider a product-major change only when a concrete product or engine requirement makes a promised contract impossible to preserve through a supported migration or coexistence path. Record affected users and saves, alternatives tried, the last compatible release and a transition/support decision before selecting a major. Patch numbers run from 00 to 99 under the [edition version scheme](development.md#source-release-versions-and-maturity).

## What long-term success looks like

MIR5 is ready for maintenance-only operation when a second person can repeat the following work from the public guides and authorized evidence. Record the commit, editions, outcome and remaining restrictions for each demonstration in the existing progress or release record.

- A player can choose the right edition, back up and upgrade a supported save, and report a failure with enough detail to distinguish lost work from a disabled feature or an upstream restriction.
- A modder can build and test the documented companion, discover what the selected engine supports and add an ordinary family through the qualified public API. A contributor can trace a policy from its declaration to the native result and run a focused regression.
- A release maintainer can independently assemble and check a candidate, restore the necessary evidence, explain support limits and follow the authorized publication and recovery paths. Any dependency on the original maintainer for official publication is recorded until the necessary authority has actually been delegated and verified.
- Each promised supported behavior has applicable evidence. Each remaining request or unavailable history has a reviewed disposition. The next actual release can repeat those controls with preserved inputs. A supported regression, changed engine or provider behavior, new justified capability, or loss of evidence or release access gives the project a concrete reason to resume work.
