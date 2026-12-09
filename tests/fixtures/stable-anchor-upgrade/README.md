---
title: "Stable patch anchor upgrade"
status: prepared
applies_to: "MIR5 post-stable release tier"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-09
supersedes: []
superseded_by: []
---

# Stable patch anchor upgrade

The ordinary 5.0.x release-tier witness is a same-engine, Base-only source/successor pair for each selected supported engine. This is a new independent .58 source, not a reconstructed historical MIR1–4 save or a relabelled earlier actor. The [historical transition](../historical-transition/README.md) and [published F100 forward](../published-f100-forward/README.md) actors retain their original IDs, archives and receipts. The same existing native runner owns resource admission, archive selection, immutable input copies, native process execution and two cold reloads; the common actor only defines this bounded scenario.

| Edition | Exact engine | Source actor | Successor actor |
|---|---|---|---|
| F100 | 1.0.0 | `f100-source` 0.1.0 / public 5.0.10058 | `f100-successor` 0.2.0 / private 5.0.10059 |
| F110 | 1.1.110 | `f110-source` 0.3.0 / public 5.0.11058 | `f110-successor` 0.4.0 / private 5.0.11059 |
| F200 | 2.0.77 | `f200-source` 0.5.0 / public 5.0.20058 | `f200-successor` 0.6.0 / private 5.0.20059 |
| F210 | 2.1.26 | `f210-source` 0.7.0 / public 5.0.21058 | `f210-successor` 0.8.0 / private 5.0.21059 |

Compose five ZIP members per role: its `info.json` and `plan.lua`, plus this directory's `control.lua`, `settings-updates.lua` and `data-final-fixes.lua`. The selection `tests/profiles/stable-anchor-upgrade-{edition}-{source,successor}.json` pins the engine and corresponding exact public or frozen private archive. Bind the actual composed fixture hash and retain the package-member readback before native admission. The original source version is the first stable public 5.0.58; private .59 bytes are from committed `a54cf4ae8c6cf59f20b76ff87110fdff40deeaeb` (player tree `361e2ab77f0ee20071f4ac0e9e9c9dfd2b3deee4`), not a published patch. If the candidate bytes or public anchor changes, create an explicit reviewed new selection; never overwrite an earlier protected package or receipt.

Source `Defaults` settings declare native cost base eight, growth two and time one, using the same startup setting identities as the earlier landmark actors. Data preflight verifies the emitted native formula (including the historical `1*(...)` wrapper), native infinite mining identity, two named science inputs and native +5% mining effect. It never rewrites the emitted technology. Named finite science, steel-axe (modern only), railway and chemical prerequisites are clearly administrative setup. One actual ordinary lab earns direct mining level one/+5%, consumes eight of each science pack, then physically pays at least one quarter of price sixteen toward level two. The exact active fraction, observed science debit and ordered native braking follower are the protected work. A separate force supplies fixture-seeded disabled/hidden direct `.27` saved progress and unrelated `.42` braking queue; these are opposing preservation probes, not claimed paid labs.

The successor configuration callback compares the complete saved source frame before making its own lab or otherwise writing scenario state. It requires the exact source/successor MIR and fixture versions, same engine, earned level/effect, all startup values, source lab and protected work, foreign disabled baseline and queue. The successor uses an ordinary powered lab to finish only the remaining level-two payment; the resulting next displayed level three costs 32, earned mining increment totals +10% over the recorded baseline, the original source lab remains frozen, and the braking queue becomes current without additional completion. The legacy adapters use native queue enabled, saved-progress methods, tool durability and writable lab `active`; F200 uses native `LuaTechnology.saved_progress`, tool quality/durability and script-disable freeze; F210 uses its observed plain-item lab-stored durability accounting. Both roles freeze the actual lab, save on the first actual server tick that passes the complete observation, and each requires two unchanged-byte read-only cold reloads. The marker identifies the role, versions, paid units, native queue/progress, foreign state, startup number and actual science representation; the full compared frame is retained in the saved actor state.

Use `Invoke-NativeFixture.ps1` with `CaseName=stable-anchor-upgrade`, the selected exact profile and one projected fixture. Each source begins fresh; each successor requires the exact independently completed source ZIP and its `InputSavePath/ExpectedInputSaveSha256` and must never receive another edition's save. F100/F110 use the existing historical server/reload process path; F200/F210 use the existing modern path. No new native runner or dependency selection is introduced. This is prepared input and independent host selection only; no real Factorio execution, migration, historical landmark qualification, general modpack behavior, ordinary balance or final release verdict is claimed yet.
