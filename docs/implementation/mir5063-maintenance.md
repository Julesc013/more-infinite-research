---
title: "MIR 5.0.63 maintenance qualification"
status: current
applies_to: "MIR 5.0.63 private maintenance candidate"
audience: maintainer-and-contributor
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-19
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5063-maintenance-qualification
---

# MIR 5.0.63 maintenance qualification

5.0.62 remains the public stable release. The maintenance branch starts from the signed tag and carries its changes onto the identical player tree on `dev`. The first verified private package set is `E:/mir5-freeze/mir563-e1f5a305-r01`, built from `e1f5a305287b45db8b4cf9e7c0a4970ebd0ac3c6` and player tree `c8e1c7d7bb34d1ea85d967b9ddef1b83f1d65ba2`. The inventory rehashed to `F2745522C4F97CE2DD953A1FF9462BF28566768BC777894321BBF800421DCCAF`. The offline verifier independently rebuilt all 17 ZIPs and both checksum assets. The source and its reconciliation are in [PR #3299](https://github.com/Julesc013/more-infinite-research/pull/3299).

## Reported behavior and changes

| Report | Observed baseline | Candidate decision |
| --- | --- | --- |
| Carboncat, including Plutonium Energy | The released code compared the public technology's first science pack with the hidden holder. Swapping equivalent packs reproduced the reported mismatch in the Lua 5.2 configuration and reset paths. Factorio 2.1.23 loaded the data prototypes from both 5.0.21059 and 5.0.21062 with Space Age, Science group 1.13.0 and Plutonium Energy 1.9.2. The reported exception arrives later in runtime. | Use one validated pack selector for private gun, cannon and cargo bookkeeping. Accept a valid legacy holder under its existing native terms. Keep expected gun read failures within the credit and coupled queue scope. Protect synchronous callbacks during the owned operation and reassess a held ledger only when its counts and allowances can be verified. |
| wangxuechun, PyBlock | Factorio 2.1.23 selected the PyBlock 3.3.1 cache and failed through the published 5.0.21062 braking predecessor-cost assertion. Plain Py tripped the icon assertion on the older dependency set, which also failed without MIR because an item still used the removed `fuel_category` field. With the newer retained Py dependencies, PyBlock loaded without MIR and reproduced the braking error with 5.0.62. The first private 5.0.63 passed that check and hit the breeding-target assertion instead. | Derive the six continuations from live named finite stages and verified effects, costs, duration and science quantities. Keep the authored extra space science, explicit prices and valid foreign owners. Bind Py HighTech breeding to its 34 existing named recipients. The broad rule had also matched five unrelated flora, moss and sap recipes in the native capture. Withhold only genuinely incompatible optional routes and carry the reason to control through the existing route data. |
| Damur, inserter capacity | Factorio 2.1.23 Base and Space Age both emitted the old `914488.340211249*3.33333^(L-8)` formula from authored defaults beside native 400- and 600-unit stages. The stock effects are +2 ordinary and +4 bulk capacity per level. | Set the base and growth defaults to the existing inheritance sentinels. Keep the prior explicit values available and use a finite 900-unit row on Factorio 0.13 and 0.14. Use [the settings contract](../../spec/settings.md#required-continuity-subjects) for the units and compatibility rules. |
| Gamer433 representative Space Exploration route | [5.0.62 direct-play evidence](../progress.md#direct-play-regression) verifies the protected representative world and its ordinary 10,251-unit level 9 payment. The original player's installation remains unavailable. | Replay the untouched source and a trusted 5.0.62 successor on the exact F200 package. Observe the configured cargo cap, complete levels 9 and 10 and attempt level 11 through native queue admission. Keep optional exact recovery as its own path. |

The corrected 5.0.63 data build loaded both the plain Py and PyBlock profiles with the same Factorio 2.1.23 binary and newer dependency set as the baseline. The plain and PyBlock profiles had digests `C8342F00` and `8387C79C`, respectively. Exact package `620EE77700CB399D1D18D0D1D3F57B09FFC888BF1351025665C05651226E12DA` supplied both runs. Raw evidence is at `/mnt/files/mir5-native/mir563-f210-py-correction-r01`. Ordinary lab payment and cold reloads are separate checks. [Source and review](https://github.com/Julesc013/more-infinite-research/pull/3299)

The first 5.0.63 F200 run opened the protected representative 4.7.20002 Space Exploration save with 200 units already paid. Ordinary labs completed cargo levels 9 and 10 at the observed prices of 10,251 and 15,377 units. Cargo rose from 8 to 10 and the unrelated queue and conquest state survived. With the cap set to 10, Factorio accepted level 11. The evidence remains at `/mnt/files/mir5-native/mir563-se-held-cap-r02/data/pay-cap-ten/level-11-admission.json`. The repair admits the verified live public identity to the existing cap writer after the unused competing alias is retired. It leaves historical transfer held and carries the exact already paid over-cap level as an allowance. Unverified owners, invested aliases and whole-queue protection continue to prevent these writes.

The exact package `02B5DCCCF93A7B2029EECB72B663306717339F3FDE464A87CC57801FFA5694D6` repeated both native payments from the protected original with cap 10. Factorio reported an infinite level-11 counter with `enabled=false`, rejected `force.add_research`, and left cargo at 10. It also passed two cold process reloads and a further unrelated mod configuration change. Preserve both the earlier adverse run and the corrected result at `/mnt/files/mir5-native/mir563-se-held-cap-r03`. The controller retained the older overlay's `source_commit` label. The execution packet and archive digest bind the actual ZIP to the independently rebuilt `3eca4fbc7a18b1c86b40cc95e8bce3f16ebc32cd` freeze. The exact reporter save remains unavailable.

## Cost audit

The stock rows below use the actual 5.0.62 Base prototype capture from Factorio 2.1.23. Values are the evaluated formulas before integer rounding. The cumulative column covers the first eleven levels of each listed continuation. Research time is the time per unit at speed one. Space Age adds or changes the packs required by its native curriculum, including one agricultural pack for each inserter unit.

| Continuation | First level | Predecessor costs | First unit time | N | N+1 | N+5 | N+10 | Cumulative units | First price above native uint32 range |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Braking force | 8 | 550 → 650 | 60 s | 862 | 1,149 | 3,630 | 15,298 | 58,608 | 62 |
| Inserter capacity, published | 8 | 400 → 600 | 60 s | 914,488 | 3,048,291 | 376,330,769 | 154,867,854,726 | 221,239,495,358 | 16 |
| Inserter capacity, inherited candidate | 8 | 400 → 600 | 60 s | 900 | 1,350 | 6,834 | 51,899 | 153,896 | 46 |
| Inserter capacity, calibrated comparison | 8 | 400 → 600 | 60 s | 1,200 | 1,680 | 6,454 | 34,711 | 118,487 | 53 |
| Laser shooting speed | 8 | 350 → 450 | 120 s | 1,025 | 1,538 | 7,785 | 59,116 | 175,297 | 46 |
| Research speed | 7 | 500 → 500 | 120 s | 683 | 1,025 | 5,190 | 39,410 | 116,865 | 46 |
| Weapon shooting speed | 7 | 500 → 600 | 120 s | 683 | 1,025 | 5,190 | 39,410 | 116,865 | 46 |
| Worker robot storage | 4 | 300 → 450 | 60 s | 675 | 1,013 | 5,126 | 38,924 | 115,422 | 43 |

Inheritance produces a 1.5-fold first step in stock Factorio and keeps the first purchasable bonus within the price range of its neighbors. The calibrated comparison starts at twice the preceding price and needs separately chosen coefficients. For the observed PyBlock boundary of 1,600 → 3,600, inherited settings use 2.25 growth and start around 8,100 units. This curve still becomes steep at higher levels. An explicit player growth setting remains the adjustment for that tradeoff. The check records a theoretical overflow threshold for each formula. It supplies no safety claim about research at those levels. The decoded PyBlock cache used 30 military packs on the six preceding owners. The successful foreign-only native capture with the newer dependencies showed 20 on each terminal predecessor. The candidate must follow the latter live observation in that profile.

## Qualification and preservation

The first source freeze removed 150 net Lua lines and 9,660 Lua bytes while adding the small shared science observer. The six duplicated unused stock formula descriptions and the captured current Py shape locks were removed. The worker fingerprint writer retains its historical byte format. Its fallback comparison admits only validated science permutations with exact other terms. No new player tick registration was introduced by the repair. The modern ZIPs each gained one member and lost 9,014 bytes of uncompressed content including metadata. On this Windows freeze they are 2,006 compressed bytes larger than the corresponding public ZIPs. The release verifier checked each exact candidate archive independently. Host test scope and native performance are separate gates.

The freeze at `3eca4fbc` includes the cargo cap correction. Relative to 5.0.62, it removes 74 net Lua lines and 5,950 Lua bytes. The compatibility code alone removes 411 lines and 20,602 bytes. Runtime grows by 250 lines and 10,851 bytes to validate current ownership and isolate event failures. A lexical count, excluding strings and comments, finds 46 more `if`, `elseif`, `for`, `while` and `until` tokens across the changed production files. It counts syntax rather than path complexity. Each modern ZIP adds one member, grows by 2,802 compressed bytes and drops 5,176 bytes of uncompressed content. The 1.0 and 1.1 ZIPs grow by 2,294 and 3,005 compressed bytes respectively. The complete 17-ZIP freeze and both checksum files were independently rebuilt under inventory SHA-256 `0746ADCD97BFE2B6C2EA9BC1437D96FB3F744D1D2FF7C0BE6386B64117153684`.

The first candidate still requires actual lab payment and cold reload coverage for affected profiles, the four recent-version upgrade routes, the changed historical editions, client and multiplayer checks, matched performance, and independent review. Keep the older Py dependency refusal in the baseline record. Use a newer dependency set that passes without MIR before attributing remaining problems to the candidate. A package build, a gameplay fixture failing before startup, or a clean data capture alone leaves the release assessment at **NO-GO**.

Keep the 5.1 ownership work within [WP-03, WP-05, WP-06 and WP-07](mir5-completion-plan.md#work-packages). The current continuation reader can supply live terms to existing constructor and API work. Historical paid allowances, provider ownership, queue order and the verified application of scoped writes stay independent. Reuse the same pack compatibility and reset regressions when changing those boundaries.
