---
title: "Stable patch anchor upgrade"
status: prepared
applies_to: "MIR5 post-stable release tier"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-30
supersedes: []
superseded_by: []
---

# Stable patch anchor upgrade

The ordinary 5.0.x release-tier witness is a same-engine, Base-only source/successor pair for each selected supported engine. Each pair starts with an independent save created under the named public MIR version. The [historical transition](../historical-transition/README.md) and [published F100 forward](../published-f100-forward/README.md) actors retain their original IDs, archives and receipts. The same existing native runner owns resource admission, archive selection, immutable input copies, native process execution and two cold reloads; the common actor only defines this bounded scenario.

## 5.0.58 to 5.0.59 original materialization

| Edition | Exact engine | Source actor | Successor actor |
|---|---|---|---|
| F100 | 1.0.0 | `f100-source` 0.1.0 / public 5.0.10058 | `f100-successor` 0.2.0 / private 5.0.10059 |
| F110 | 1.1.110 | `f110-source` 0.3.0 / public 5.0.11058 | `f110-successor` 0.4.0 / private 5.0.11059 |
| F200 | 2.0.77 | `f200-source` 0.5.0 / public 5.0.20058 | `f200-successor` 0.6.0 / private 5.0.20059 |
| F210 | 2.1.26 | `f210-source` 0.7.0 / public 5.0.21058 | `f210-successor` 0.8.0 / private 5.0.21059 |

Compose five ZIP members per role from the original harness commit `ed7226028af0715c636ca70c0b47b83a44d7beaf`. Read the role's `info.json` and `plan.lua` and the three shared Lua files as raw Git blobs at that commit. The original control is `7188828480de47de520eedd6238c16e08af130c8` and its data preflight is `4d7e899cb2beaf0e3c99293bc4ade5dca44d76c4`. The selection `tests/profiles/stable-anchor-upgrade-{edition}-{source,successor}.json` pins the engine and corresponding exact public or frozen private archive. Bind the actual composed fixture hash and retain the package-member readback before native admission. The original source version is the first stable public 5.0.58; private .59 bytes are from committed `a54cf4ae8c6cf59f20b76ff87110fdff40deeaeb` (player tree `361e2ab77f0ee20071f4ac0e9e9c9dfd2b3deee4`), not a published patch. If the candidate bytes or public anchor changes, create an explicit reviewed new selection; never overwrite an earlier protected package or receipt.

Source `Defaults` settings declare native cost base eight, growth two and time one, using the same startup setting identities as the earlier landmark actors. Data preflight verifies the emitted native formula (including the historical `1*(...)` wrapper), native infinite mining identity, two named science inputs and native +5% mining effect. It never rewrites the emitted technology. Named finite science, steel-axe (modern only), railway and chemical prerequisites are clearly administrative setup. One actual ordinary lab earns direct mining level one/+5%, consumes eight of each science pack, then physically pays at least one quarter of price sixteen toward level two. The exact active fraction, observed science debit and ordered native braking follower are the protected work. A separate force supplies fixture-seeded disabled/hidden direct `.27` saved progress and unrelated `.42` braking queue; these are opposing preservation probes, not claimed paid labs.

The successor configuration callback compares the complete saved source frame before making its own lab or otherwise writing scenario state. It requires the exact source/successor MIR and fixture versions, same engine, earned level/effect, all startup values, source lab and protected work, foreign disabled baseline and queue. The successor uses an ordinary powered lab to finish only the remaining level-two payment; the resulting next displayed level three costs 32, earned mining increment totals +10% over the recorded baseline, the original source lab remains frozen, and the braking queue becomes current without additional completion. The legacy adapters use native queue enabled, saved-progress methods, tool durability and writable lab `active`; F200 uses native `LuaTechnology.saved_progress`, tool quality/durability and script-disable freeze; F210 uses its observed plain-item lab-stored durability accounting. Both roles freeze the actual lab, save on the first actual server tick that passes the complete observation, and each requires two unchanged-byte read-only cold reloads. The marker identifies the role, versions, paid units, native queue/progress, foreign state, startup number and actual science representation; the full compared frame is retained in the saved actor state.

Use `Invoke-NativeFixture.ps1` with `CaseName=stable-anchor-upgrade`, the selected exact profile and one projected fixture. Each source begins fresh; each successor requires the exact independently completed source ZIP and its `InputSavePath/ExpectedInputSaveSha256` and must never receive another edition's save. F100/F110 use the existing historical server/reload process path; F200/F210 use the existing modern path. No new native runner or dependency selection is introduced. The profiles define the exact inputs. Native and release claims require separate receipts for the selected packages and save.

## 5.0.59 to 5.0.60 same-actor materialization

Both sides use one actor with the five raw members from harness commit `57325989b7c0e268315921481f61ff10cdc33433`. Project the `info.json` and `plan.lua` for `f100-5960`, `f110-5960`, `f200-5960`, `f210-5960` or `f210-5960-2125`, and the shared control, settings and data preflight. The runner checks the projected historical control against Git blob `ebbf95e6c071df52f1e6fb2f027b1eabf0150a13` without requiring the old commit in its executing checkout. The actor selects the role from the active MIR version, requires the matching `mod_changes` event and compares the retained paid frame before enabling the successor lab.

| Edition | Engine binary SHA-256 | Pinned 5.0.59 source SHA-256 | Same actor |
| --- | --- | --- | --- |
| F100 | `E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B` | `003AB89F9C669FB6F2E7AB897C93EEB56B07EC78E8494719AAE1B9B61695A2D4` | 0.9.0 |
| F110 | `5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104` | `35BE59E13BDFDE395DA5B862303D9830F0A2F7268DD81F655DB7F4345622CFA6` | 0.10.0 |
| F200 | `09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3` | `7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B` | 0.11.0 |
| F210 (2.1.26) | `41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D` | `CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426` | 0.12.0 |
| F210 (2.1.25) | `63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544` | `CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426` | 0.13.0 |

No 5.0.60 package hash is assumed here. At candidate freeze, the staging owner materializes each source/successor profile with a `release_anchor` containing the target, the pinned source version/hash above, the actual frozen 5.0.60 version/hash, and one actual same-actor fixture hash. The runner admits only the selected package hash, exact engine, exact two-version pair and matching actor fields; it does not accept a placeholder or infer a predecessor package from a save.

## 5.0.65 to 5.0.66 MIR-only materialization

Use the checked profiles `tests/profiles/stable-anchor-upgrade-{edition}-6566-{source,successor}.json`. Read both projection files and the three shared Lua files as raw Git blobs from the matching harness revision below. All four projections use control blob `e33a2c04d84ddef37cb800fac0042493960bc1c3` and identical settings and data preflight. Each source is fresh. Each successor uses the identical observer ZIP and the independently hashed completed source save. The first successor configuration event may name only MIR in `mod_changes`.

| Projection | Exact engine | Actor | Harness revision | Observer ZIP SHA-256 |
| --- | --- | --- | --- | --- |
| `f100-6566` | Windows 1.0.0 | 0.14.0 | `a2022c8a3c40208ce9138910db470c921bf45f10` | `B40403A8DB56E7FCA76730D421367766CFB5B4DF03D6FD9BDC74C4CFF4C142A3` |
| `f110-6566` | Windows 1.1.110 | 0.15.0 | `5288d352902e054a21f67fedde81426b5c734fb1` | `3D3ABCADDE07657096F824C9AE7A7CA12B34236BFE404563761560EEC362FDDF` |
| `f200-6566` | Windows 2.0.77 | 0.16.0 | `14b93796bbf76edf34a532f9e0b26395e2be9a15` | `2FD020B3ED1D77923F96B08EDD3CD414AC9F8DEDC8F69E9B9ADE8D2B8C18AC8F` |
| `f210-6566` | Linux 2.1.28 | 0.17.0 | `5602bc94d10da36c7a4ec583c2e3c97bc9e4da05` | `0FBCC3FA8E58AE31E66759A41B90CDA5FCCD9075E6B7ADF026996E319F65D11F` |

## Private F210 5.0.64 to 5.1.0 paid mining anchor

`f210-5064-510` is the deliberately narrow first-minor projection. It uses Factorio 2.1.28 build 88205 (`2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56`) and the published F210 5.0.21064 package (`1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D`). Its source actor earns direct `recipe-prod-research_character_mining_speed-1` through an ordinary lab, records level one and at least a quarter payment toward level two, and freezes the source world. The exact candidate then finishes only the retained ordinary payment and requires two cold read-only loads. This exercises the direct character mining-speed bonus only. Recipe productivity and worker storage require separate paid witnesses.

The runner admits this projection only when `release_anchor.route` is exactly `minor-paid-mining`, its target is F210, the source is 5.0.21064, the successor is private 5.1.21000, the actor is 0.14.0, the exact source hash above is present, and the candidate and composed-fixture SHA-256 values are separately supplied. There is intentionally no checked-in successor profile or placeholder hash: after the candidate ZIP and five-member composed fixture are frozen, the staging owner must create reviewed source and successor selections with those real hashes. The successor selection also carries the retained source-save hash. This route does not generalize minor upgrades, replace the archived 5.0.63 to 5.0.64 inserter actors, or constitute native execution or qualification.

Project its five raw members from `5a169dba639f597fe036cc16b09a5bc397ba60f0`. This minor anchor uses control blob `ebbf95e6c071df52f1e6fb2f027b1eabf0150a13`. The F100 maintenance projection also has version 0.14.0. Select the F210 minor ZIP by its own profile hash in the F210 library.
