---
title: "MIR 5.0.64 maintenance qualification"
status: current
applies_to: "MIR 5.0.64 maintenance release"
audience: maintainer-and-contributor
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-21
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5064-maintenance-qualification
---

# MIR 5.0.64 maintenance qualification

The [maintenance proposal](research-costs.md#5064-maintenance-proposal) and [implementation](https://github.com/Julesc013/more-infinite-research/pull/3303) keep all published price defaults. This patch fixes numeric export and historical load errors and lets players check their own force's current research before changing settings. It adds no migration, recurring scan, new startup setting or persisted history.

## Frozen inputs

The first package source was `e9dbe9c1661f3ba7dd0674a0e666d46c1a2a23d8`, player tree `96a570c50004672f76b8ab7371dfaf77d38b7958`, inventory file SHA-256 `126EE1E82467433FC432133B930B22840746246701384779543E1C83776BE250`. Commit `a81704c4315a70a5bf1e077415975f0f4f9a6ad9` binds both modern payment fixtures to that tree. Review reproduced a changed cost with an unrelated reward amount and an old storage reward written as a string. The correction checks the complete finite reward independently of the authored successor whenever a named cost pair differs. For example, weapon speed's finite predecessor grants four bonuses and only the two authored categories continue. Previously accepted cost pairs retain their behavior.

The revised source is `8eb83389661795ff84953663b42752eafd73ff34`, player tree `846d03154f3b221f05fec1e6aeea400b0f84f8e8`. An independent rebuild verified 17 archives and both checksum files in `E:/mir5-freeze/mir564-8eb83389-r02`. The inventory file hashes to `EA16C84AD10534014C36B680BCD1AFDF1E6CD12D92CED5E70712C08FE787804B`. The execution account rehashed all ten main distributions. Only 0.13 through 1.1 changed. Both freezes have SHA-256 `28E7D937D6DEEDB23794736AD813A246FC6805C01F4361DC0D22498E30A3EABD` for 2.0 and `1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D` for 2.1.

Testing the other finite level independently exposed another counterexample. Changing the pair from 400/600 to 401/600 and substituting an unrelated reward at level 6 still reached inheritance. Commit `286e70a31b751a4ebe99b23e488b893f7647088a` verifies both finite reward vectors when either cost changes. The [isolated case and opposing controls](../../tests/test_historical_continuations.py) passed with pinned Lua 5.2. The resulting player tree `b6484394ed14fc21af86876c0cd050fd921e64a5` produced the independently rebuilt 17 archives and both sums in `E:/mir5-freeze/mir564-286e70a3-r03`, inventory SHA-256 `3E0ED84AB0C96CA4B2B725C2C9557A594759B45DFFF96945184D6D8CAB0C5775`. Only 0.13 through 1.1 changed again. Reuse the exact modern bodies above.

## Balance and compatibility decisions

| Question | Decision and evidence |
| --- | --- |
| Should a continuation inherit new defaults? | Retain all six curves. The 18 single-family trials across 2.0 and 2.1 Base and Space Age changed 27, 20 and 32 of 48 constructed compact cases per selection for coefficient, growth and both respectively. All 48 corresponding full cases in each group stayed equal. These counts describe sensitivity to omitted fields. They cannot predict how many players would be affected. |
| Should inserters start at 900 or about 1,202? | Keep 914,488 at stock level 8. The [native trial at 900](mir5063-maintenance.md#cost-audit) lost 1,008 paid units. A first price above that single payment cannot establish that every larger payment survives. Neither proposed curve qualifies for automatic adoption. |
| Should braking and weapon speed use the last increment or lasers use a live ratio? | Earlier steps alone cannot establish the intended next research bill. Preserve existing inheritance and custom combinations. Keep research speed and worker storage unchanged as well. |
| Should cargo and productivity get discounts? | At stock settings the first three landing pad levels total 111,000,000 units at 240 seconds per unit and unloading distance totals 1,300,000 at 120 seconds. The ordinary 8,000 doubling curve totals 56,000 against 7,125 for a native 1,500 curve growing by 1.5. Pack sets, limits and benefits differ. Only the [declared settings and formula comparison](research-costs.md#compare-the-rules) are established here. Changing a default can also change which native formula wins. Keep the prices and defer global adoption and conflict resolution to 5.1. |

## Historical compatibility

The stock Base and MIR controls created and verified new saves on 0.13.20, 0.14.23, 0.15.40, 0.16.51 and 0.17.79. The independent checks verified the actual selected versions, archive hashes and restored library. Packet `mir564-historical-load-r03` SHA-256 `96AD984B64EACB53F255EF4FC1F547C9822A4DB3052AD4E15F667C687B1640B2` yielded matching owner and dispatcher SHA-256 `5F963024ADEF18BBD18BFC24B88A1F93A2DDA5CB2DB60008CB1FC132FD570BE4`.

The [finite-cost and order fixture](../../tests/fixtures/maintenance-historical-cost/README.md) raised the finite inserter count from 600 to 601 and changed the unrelated storage display order. All seven supported historical engines passed the independent data-stage checks, including the fixed numeric results on 0.13 and 0.14. A separate 0.17.79 run with both inputs explicitly zero selected the live 601/400 ratio. The original fixed-price controls held. The fixture and the release archives were separately selected and verified. Packet `mir564-historical-cost-r02` SHA-256 `F108A4CF61865137DAE344AD4EF716A8097598D03F1B1C17048B40451D8F5154` produced result `6D38E3DE53F20BE09A6290775B8D2AA232EA629228983F9C3EBEEF6B7059685E`. The overlay restricts the extra archive to the named fixture and its exact version and hash. All eight runs restored the library.

The host controls include 0.18. An exact 0.18 engine was unavailable, so the 0.18.47 package retains its experimental best-effort limit. The seven 0.6 through 0.12 packages have integrity checks only in this campaign.

## Save safety

The only applicable origin was 5.0.63. The four independent legs in `mir564-routine-matrix-r01` used 1.0.0, 1.1.110, 2.0.77 and 2.1.25. Each paid for a level, carried about 4.0167 units of the next 16-unit level across the upgrade, read it back before further lab work and completed that level. The controls checked science accounting, queued braking, earned mining speed, settings and separate fixture-seeded foreign state. All eight stages passed two cold reloads. Direct library controls were restored. Packet SHA-256 `5BC45F80C00D33AFD50863467A882A9D1249FDD091902BB53312F5A740051DD6` produced matching owner and dispatcher result SHA-256 `5268FBC1E5611B7975C83BAD732AB0414BE006A40A6A91D62BDDE0C305E0E88A`. Retain only the two modern legs for the revised packages.

For 1.0.0 and 1.1.110, the intermediate check `mir564-routine-matrix-r02` passed only on the superseded `8eb83389` packages, result `D9C2F9D992E343D295BEB1CF5C78445D37ED104906381961E5BA334B1F0181C2`. The final `mir564-routine-matrix-r03` repeated both paid routes from the published origin on the two revised `286e70a3` archives, including two cold reloads of each stage. All four stages passed and restored the direct controls. Packet `A72685B460FE3F9A621FC92F9F1AE8B20F2B91E6174E669BB087385DCEB9E46F` produced matching owner and dispatcher result `4AA8D46421FAC04B89E26388FAEF98309F62380A0A68A72C4F02DCBD82ACDF3B`.

The [two-force payment fixture](../../tests/fixtures/maintenance-inserter-native/README.md) passed on 2.0.77 and 2.1.23 Base. The laboratory spent the exact science bill under 5.0.63. At configuration entry, settlement and two cold reloads under 5.0.64 the active force retained 1,008 units and the second force retained 12 parked units outside the queue. Both kept the 914,488 price, level 8, existing bonuses, queued work and original startup terms. No free completion occurred. The 2.0 fixture counted tool stacks and the 2.1 fixture accounted for remaining science capacity. Both stages on both engines passed two reloads. Packet `mir564-paid-inserter-r01` SHA-256 `231B3697B4B4F502AFF905B554078DFE589B52AF3CB44CF34D3A2C97653D6912` produced matching owner and dispatcher SHA-256 `64B5B02349E0586E8D39E2C1B81041697B11B8D1EB22B84016C2AD4A80A7CB7E`.

## Native profile transfer

The published 5.0.63 sender on 2.0.77 and 2.1.23 Space Age priced steel at 8,000 with growth `1.9999999999999998`. Both exports decoded to `2`. Import over a direct growth of 1.25 then selected the native 1,500 price. Retain the original initial and two cold observations at `mir564-settings-r01/{f200-source-02,f210-source-02,f200-receive-01,f210-receive-02}` on the native evidence volume. Precision already lost in an old export cannot be recovered from that string.

The packaged 5.0.64 senders preserved the original value and round-tripped 7,178 numeric samples apiece. Independent full and compact receivers on each engine returned 8,000 at initial load and both cold restarts. With an inserter coefficient of 100 and direct receiving growth of zero, the native compact result was 1,708 and the full result was 457,244. The [nominal comparison](research-costs.md#qualify-defaults-individually) rounds the first 1,708.59375 to 1,709 for display. Use the observed integer for the in-game bill.

| Packet | Scope | Receipt |
| --- | --- | --- |
| `mir564-profile-transfer-r01` | 2.0 sender and compact receiver passed. The next process failed to supply an ownership receipt within two seconds. | Failed owner `9C407A2800DE1C8D3B86AB1F6FDE0BA46309525BA227545560C4C0B468AD13B8`, restored lease `BC38B568440E782032745638299C11FE930E39EF09EA9669162C2D8E1BC1A127` |
| `mir564-profile-transfer-r02` | Pinned the earlier verified results, wires and unchanged actor hashes. Completed the 2.0 full receiver and all three 2.1 cases. | Packet `D1AD1980ADF4A490A7EE1E52200ECE6B218DCAB11EF8A7937342E9C6CA6F119F`, owner and dispatcher `4CFF43BAF66416D9FC7A65F1F65C464088D7136F3D995A1648748FD12FE97AC6` |

## Library and client safety

Use a private copy of the verified paid Base save and the same payment actor. Join two real graphical clients on a matching dedicated server. The English player belongs to the active force. The second client uses German to check localization on the force with parked work. Open Settings from the public Library interface and search for inserter capacity. The test changes one GUI label on the English client, clicks the visible **Refresh observations** button and verifies restoration of the real label. Compare each force's actual research, price, level, progress, saved work, bonuses, enablement and queue before opening, after the click, after both clients rejoin and after restarting the saved server. No observation reads another force for the player. The independent test controller reads both for comparison.

On 2.0.77 both clients rendered the expected personal rows at 1280 by 720. The English capture showed level 8, 914,488 units at 60 seconds, all five science packs, one queued entry, about 1,008 active units and a warning to finish or retain the terms. The German client's field values showed 12 parked units and zero queue entries. All four readbacks matched the protected states. The host restart used save `3B2F134034C227B3B5EE8062535B964762A44F45D02CA07383B1DB70B77179B9`. The shared library was restored.

| Test | Evidence |
| --- | --- |
| 2.0.77 controller failures | Retain `mir564-f200-paid-library-r03` result `7EA45D1EDE82139971A1F8CD3EA79B51B51CD1D128BBE038B4211497F944460B` for the display-root disagreement and `r04` result `A9014B290D9B3976DBF8BBD4848EBCCF71D7FA117963E246724DF806AF5D18B6` for the empty initial reply. No client joined in either case. Corrected path resolution, added a readiness probe and checked both native version logs. |
| 2.0.77 complete | `mir564-f200-paid-library-r05` packet `9179F9494055365ADA809BBE289BFD1BC55E3CF052EE38C15C32ED1DB6A9CD2C`, owner and dispatcher `0AB40D20800D5B1887CB8B44097C27026AA524E32A6E215D109B9B123F3F3E9F`. The initial English and German opens took 52.75 and 18.10 ms in the native profiler. The refresh took 1,974 ms from the physical input helper's start to the observed field update over loopback. This includes test infrastructure and cannot isolate Lua execution. |
