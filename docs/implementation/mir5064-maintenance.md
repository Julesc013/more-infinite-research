---
title: "MIR 5.0.64 maintenance qualification"
status: current
applies_to: "MIR 5.0.64 maintenance release"
audience: maintainer-and-contributor
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5064-maintenance-qualification
---

# MIR 5.0.64 maintenance qualification

**Stable maintenance qualification passed for the tested player tree.** The independent [controlled comparison](#controlled-factorio-comparison) resolved the reset timing hold. This is an ordinary patch. A final 5.0 designation would require separate landmark qualification. [GitHub delivery](../progress.md#published-5064-maintenance-release) is complete.

The [maintenance proposal](research-costs.md#5064-maintenance-proposal) and [implementation](https://github.com/Julesc013/more-infinite-research/pull/3303) keep all published price defaults. This patch fixes numeric export and historical load errors and lets players check their own force's current research before changing settings. It adds no migration, recurring scan, new startup setting or persisted history.

## Frozen inputs

The first package source was `e9dbe9c1661f3ba7dd0674a0e666d46c1a2a23d8`, player tree `96a570c50004672f76b8ab7371dfaf77d38b7958`, inventory file SHA-256 `126EE1E82467433FC432133B930B22840746246701384779543E1C83776BE250`. Commit `a81704c4315a70a5bf1e077415975f0f4f9a6ad9` binds both modern payment fixtures to that tree. Review reproduced a changed cost with an unrelated reward amount and an old storage reward written as a string. The correction checks the complete finite reward independently of the authored successor whenever a named cost pair differs. For example, weapon speed's finite predecessor grants four bonuses and only the two authored categories continue. Previously accepted cost pairs retain their behavior.

The revised source is `8eb83389661795ff84953663b42752eafd73ff34`, player tree `846d03154f3b221f05fec1e6aeea400b0f84f8e8`. An independent rebuild verified 17 archives and both checksum files in `E:/mir5-freeze/mir564-8eb83389-r02`. The inventory file hashes to `EA16C84AD10534014C36B680BCD1AFDF1E6CD12D92CED5E70712C08FE787804B`. The execution account rehashed all ten main distributions. Only 0.13 through 1.1 changed. Both freezes have SHA-256 `28E7D937D6DEEDB23794736AD813A246FC6805C01F4361DC0D22498E30A3EABD` for 2.0 and `1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D` for 2.1.

Testing the other finite level independently exposed another counterexample. Changing the pair from 400/600 to 401/600 and substituting an unrelated reward at level 6 still reached inheritance. Commit `286e70a31b751a4ebe99b23e488b893f7647088a` verifies both finite reward vectors when either cost changes. The [isolated case and opposing controls](../../tests/test_historical_continuations.py) passed with pinned Lua 5.2. The resulting player tree `b6484394ed14fc21af86876c0cd050fd921e64a5` produced the independently rebuilt 17 archives and both sums in `E:/mir5-freeze/mir564-286e70a3-r03`, inventory SHA-256 `3E0ED84AB0C96CA4B2B725C2C9557A594759B45DFFF96945184D6D8CAB0C5775`. Only 0.13 through 1.1 changed again. Reuse the exact modern bodies above.

## Balance and compatibility decisions

| Question | Decision and evidence |
| --- | --- |
| Should a continuation inherit new defaults? | Retain all six curves. The 18 single-family trials across 2.0 and 2.1 Base and Space Age changed 27, 20 and 32 of 48 constructed compact cases per selection for coefficient, growth and both respectively. All 48 corresponding full cases in each group stayed equal. These counts describe sensitivity to omitted fields. They cannot predict how many players would be affected. |
| Should inserters start at 900 or 1,201? | Keep 914,488 at stock level 8. The [native trial at 900](mir5063-maintenance.md#cost-audit) lost 1,008 paid units. A first price above that single payment cannot establish that every larger payment survives. Neither proposed curve qualifies for automatic adoption. |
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

An independent installation test began with MIR absent on 2.0.77 and 2.1.23 Base. A separate lab actor paid 48 units on active native inserter level 7 and 12 units on the other force, then parked the latter outside the queue. Adding MIR preserved the native 600-unit level and both paid amounts, the follower, the bonuses and the queues at configuration entry and settlement. The new level 8 was unresearched at 914,488. Both original and installed stages on both engines passed two cold reloads. The exact fixture overlays use level 7 in the existing paid controller with optional MIR, versions 0.8.0 and 0.7.0 respectively. Packet `mir564-paid-install-r01` SHA-256 `EB35E6E711C690ADAE64C26D149E993AD557DA6815B20EC8C32FDB8E6822255B` produced owner result `930CC6B5D2185D928CE0EE6BF227276B3137BA7D3AB749BE162D23C5A77EFF7E`.

## Factorio 2.1.28 upgrades

The [official Linux headless build](https://factorio.com/get-download/2.1.28/headless/linux64) was 88205, binary SHA-256 `2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56`. The supplemental routes used the published 5.0.21063 ZIP (`C40BCC1580B92F42891EB0D6695D1C67B165923ADE7F5294432FD12071D3F17B`) and unchanged 5.0.21064 ZIP (`1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D`). The original four-engine matrix and timing scope stand separately.

| Case | Native result |
| --- | --- |
| Base, ordinary upgrade (`mir564-stable-2128-r01`) | Labs carried 4.0167 of 16 paid units into the upgrade, then supplied the remaining 11.9833. The mining bonus increased from 1.05 to 1.10 once. Braking force stayed queued. Other-force progress and 889 startup settings passed readback. |
| Base, inserter capacity (`mir564-inserter-2128-r01`) | Level 8 cost 914,488. The first force retained 1,008 active units and its queue. The second retained 12 parked units with stone wall active. Effects and bonuses were unchanged. |
| Space Age, bulk supply (`mir564-sa-inserter-2128-r01`) | Source preparation failed. At tick 10,800 on 5.0.63, 1,008 of each of six packs yielded 1,007.7182777777779 units. The source assertion failed and the controller timed out before migration. |
| Space Age, fresh supply (`mir564-sa-inserter-2128-r02`) | The lab consumed the original six-pack bill for both forces. The active lab reached 1,008 at tick 1,009 and the other reached 12 at tick 13. Both labs were disabled and empty at upgrade entry. The same price, paid amounts, queue order, effects and bonuses survived without a completion. |

[Agricultural science loses research value as it ages](https://wiki.factorio.com/Agricultural_science_pack). The second Space Age fixture supplied one agricultural pack at a time and logged freshness, inventory, durability and spoilage. It kept the original quantities, deadline and credit assertions. No player code or lab prototype changed between the Space Age runs. Each successful route used a byte-identical copy of its completed source save and checked two independent cold reloads on each version. Independent review accepted these functional results for the ordinary patch.

The verified archive at `/mnt/files/mir5-native/mir564-f210-stable-2128-r01/verified-paid-upgrades.zip` has SHA-256 `9893BEFFB9002C3B377B2BA5049010E8934EA4B88F2DB1ACD4ED1F9E2F3E563D`. Its index covers 288 files, including the adverse source log, exact fixture projections, save hashes and controller results. The separate engine index covers 3,881 data files.

## Native profile transfer

The published 5.0.63 sender on 2.0.77 and 2.1.23 Space Age priced steel at 8,000 with growth `1.9999999999999998`. Both exports decoded to `2`. Import over a direct growth of 1.25 then selected the native 1,500 price. Retain the original initial and two cold observations at `mir564-settings-r01/{f200-source-02,f210-source-02,f200-receive-01,f210-receive-02}` on the native evidence volume. Precision already lost in an old export cannot be recovered from that string.

The packaged 5.0.64 senders preserved the original value and round-tripped 7,178 numeric samples apiece. Independent full and compact receivers on each engine returned 8,000 at initial load and both cold restarts. With an inserter coefficient of 100 and direct receiving growth of zero, the native compact result was 1,708 and the full result was 457,244. The [nominal comparison](research-costs.md#qualify-defaults-individually) rounds the first 1,708.59375 to 1,709 for display. Use the observed integer for the in-game bill.

| Packet | Scope | Receipt |
| --- | --- | --- |
| `mir564-profile-transfer-r01` | 2.0 sender and compact receiver passed. The next process failed to supply an ownership receipt within two seconds. | Failed owner `9C407A2800DE1C8D3B86AB1F6FDE0BA46309525BA227545560C4C0B468AD13B8`, restored lease `BC38B568440E782032745638299C11FE930E39EF09EA9669162C2D8E1BC1A127` |
| `mir564-profile-transfer-r02` | Pinned the earlier verified results, wires and unchanged actor hashes. Completed the 2.0 full receiver and all three 2.1 cases. | Packet `D1AD1980ADF4A490A7EE1E52200ECE6B218DCAB11EF8A7937342E9C6CA6F119F`, owner and dispatcher `4CFF43BAF66416D9FC7A65F1F65C464088D7136F3D995A1648748FD12FE97AC6` |

## Stock comparisons

On 2.0.77 and 2.1.23 Space Age, separate disposable new saves and two cold restarts per save gave the same integer counts. The injector changes only the direct startup inputs in the designated trials. The production declarations are unchanged. In the last row, the steel edit is independent of the inserter edit.

| Inserter coefficient and growth | Inserter level 8 | Steel growth setting | First steel level |
| --- | ---: | ---: | ---: |
| 200 and 3.333333333333 | 914,488 | 2 | 1,500 |
| 0 and 0 | 900 | 2 | 1,500 |
| 114 and 1.4 | 1,201 | 1.5 | 8,000 |

The slower inserter formula starts at 1,201.7139456. Factorio charged 1,201. The two-zero formula starts at 900.00004921875. Neither fresh-world result qualifies repricing invested saves. Changing only steel's growth switches the price from the native formula to MIR even though the same 1.5 ratio is requested. Packet `mir564-stock-prices-r01` SHA-256 `F7462538CC4987B8D01C92910FFED0A24399750E868EA389DFA62D1A7B099D6D` produced result `865BC2F13A3458E74413F83B72B4328772ED740C76C2E4F820223A77EEB73CD1`.

Using those actual strings, both engines passed all three receiving cases at initial load and two cold restarts. A receiving installation with both direct inputs set to zero kept 900 after a stock compact transfer and returned to 914,488 after a stock full transfer. A compact transfer with explicit zeros over the published direct defaults selected 900. Steel stayed at 1,500 throughout these receiving controls. Packet `mir564-stock-receive-r01` SHA-256 `6B5C428EB1F03FC80787E595700315C2321FE00F65A2B4FF7683A2F741CB436F` produced result `994AA84AE19ABF7B490BDEDE0041E2276366D5CE24B51CDB9734C63753E442BF`.

## Library and client safety

Use a private copy of the verified paid Base save and the same payment actor. Join two real graphical clients on a matching dedicated server. The English player belongs to the active force. The second client uses German to check localization on the force with parked work. Open Settings from the public Library interface and search for inserter capacity. The test changes one GUI label on the English client, clicks the visible **Refresh observations** button and verifies restoration of the real label. Compare each force's actual research, price, level, progress, saved work, bonuses, enablement and queue before opening, after the click, after both clients rejoin and after restarting the saved server. No observation reads another force for the player. The independent test controller reads both for comparison.

On 2.0.77 both clients rendered the expected personal rows at 1280 by 720. The English capture showed level 8, 914,488 units at 60 seconds, all five science packs, one queued entry, about 1,008 active units and a warning to finish or retain the terms. The German client's field values showed 12 parked units and zero queue entries. All four readbacks matched the protected states. The host restart used save `3B2F134034C227B3B5EE8062535B964762A44F45D02CA07383B1DB70B77179B9`. The shared library was restored.

| Test | Evidence |
| --- | --- |
| 2.0.77 controller failures | Retain `mir564-f200-paid-library-r03` result `7EA45D1EDE82139971A1F8CD3EA79B51B51CD1D128BBE038B4211497F944460B` for the display-root disagreement and `r04` result `A9014B290D9B3976DBF8BBD4848EBCCF71D7FA117963E246724DF806AF5D18B6` for the empty initial reply. No client joined in either case. Corrected path resolution, added a readiness probe and checked both native version logs. |
| 2.0.77 complete | `mir564-f200-paid-library-r05` packet `9179F9494055365ADA809BBE289BFD1BC55E3CF052EE38C15C32ED1DB6A9CD2C`, owner and dispatcher `0AB40D20800D5B1887CB8B44097C27026AA524E32A6E215D109B9B123F3F3E9F`. The initial English and German opens took 52.75 and 18.10 ms in the native profiler. The refresh took 1,974 ms from the physical input helper's start to the observed field update over loopback. This includes test infrastructure and cannot isolate Lua execution. |

For the 2.1 client check the payment save came from 2.1.23. The dedicated server and both graphical clients use 2.1.24. The activation guard rejected the 2.1.23 fixture dependency before launching the first attempt, result `0A7192DDB914067EF24EB10179BBFB4E66108558AA5DCB4F2C0664E96DDE56E9`. The revised controller verifies dependencies before activation. The only changed fixture content is its exact Base dependency. The original fixture archive `3AA3A3FEE3C973C4CF322B72EF1820C3E9A9BDBADDF7513367C311EB4DDC43A3` and graphical overlay `ED9F1A08E9F17C988D0B4C2D8A7DA61DC5D40297951F89344E45FC9B904E31DF` contain byte-identical Lua. The input save and player ZIP are unchanged.

Two further 2.1 test-controller failures remain in custody. Run `mir564-f210-paid-library-r02` used the older profiler API and stopped before opening the Library, result `B6FDF7377B99847FCC45B18EBED3360E5663798FC2676F06385BDABF2675A99F`. With the correct helper, `r03` opened both clients. The 2560 by 1440 English and German captures showed 1,008 active units and 12 parked units respectively. The German warning wrapped without obscuring the controls. The older 1280 by 720 click limit refused the larger coordinates before sending any input, result `BF0CDC0E37F4A4892923CBCF45501F7BDA7BEF8B32B51B9806E91D2A16906E10`. The corrected controller checks the actual bound resolution, the observed position and all four edge refusals in preflight.

Run `mir564-f210-paid-library-r04` passed the 2.1.24 click, personal observations, rejoin and restart checks with the native version-specific profiler. The English and German initial opens took 94.20 and 6.39 ms. The input-to-readback interval was 2,197 ms with the same scope as on 2.0. The restarted save hashed to `CBE90F2D9B73379C73C53088FB4401AC7C40F2C7A4CBA0280121C46668F55113`. All four states matched both forces and the library was restored. Packet `B6F34F781EE5AD12C0A0445F3DB5F40C533E38454CC49052B447A26385A119E7` produced matching owner and dispatcher `2B8986F4511540D73FD37363CB9BBB5CD781E712EEF84F379366D1E11F24002E`. These are individual interaction observations. The new observation path runs only on demand. It adds no periodic work to a closed Library.

## Evidence custody

The functional evidence archive at `/mnt/files/mir5-native/mir564-functional-custody-r01/verified-functional-evidence.zip` rehashed to `B56AA572F0DE33B7D03F149BE9D27A580D5C3C5ED559A31BD5ABCF45189F52E7`. Its `custody.json` maps 1,844 original paths to 1,336 distinct retained bodies and previously verified package or dispatch records. Resolve a body by its uppercase SHA-256 under `bodies/`, or follow the row's verified-copy locator. The archive preserves failed runs separately from completed checks, the exact overlays, screenshots, native saves and receipt hashes. The three freezes above identify the tested archives. The dispatcher keeps successful result files under `~/.local/state/mir/native-dispatch-results/<request>/result.json`. The earlier published-version reproductions stay in `/mnt/files/mir5-native/mir564-settings-r01`.

## Matched performance

The comparison used one governed Linux host (Gunmetal), the published 5.0.63 packages and the matching 5.0.64 archives above. No independent second-machine timing is claimed. These are patch non-regression controls. The point estimates do not establish an improvement over 5.0.63.

An initial Foundation composition stopped before launching Factorio. Invocation `b821bee113da49349fd2f06006815030`, packet `35BF206D94B539688523991B31BACC9358609DF32A8D94D1D6B4F395F39296CC`, failed the resource governor's output-root check. The corrected plans use the checkout's admitted build directory for controls. All 24 paths passed the real governor's check, and the menu and event plans passed non-launching preflight again. The comparison inputs, schedules and scoring rules stayed fixed.

**Foundation III.** All 18 launches of 601 updates passed, including the three same-build pairs. Checksums were stable within each arm. Over six pairs the means were 11.0610 ms per update on the published version and 11.0662 ms on the candidate. The change was +0.0052 ms with a 95% interval from -0.0666 to +0.0769 ms, under the +1 ms ceiling. The native controls were restored. The working save was identical to the verified original before disposal.

| Measurement | Invocation | Plan SHA-256 | Independent score SHA-256 |
| --- | --- | --- | --- |
| Foundation III | `213f85666df04b8d9313304656a79ab6` | `BED5D3A8AEFE31F4689205E2CCA81A3511AFD6D2434A5D665062174CEF882A93` | `08A96E90A71950FD73070287E1AFB027EF968CBE09F60568CD57F8EFC7F43CB3` |
| Responsive menu | `a07c0d1a06524f2d8f90badccf743df9` | `F536ED79EFDF67B22B037260D23835BC474BE728AF6D11C38C2506A479099397` | `E10B6BDFEC5257F3E75D89990C115BFF4394504680004FC0F5EF547CB9A50A6B` |
| Configuration and resets, adverse | `be31087c8f1f4f4d881e10bab2562368` | `F9F46B9329E60F4A4DBD05D2E7080050D1BC5ADED401223723CEE62519A199EE` | `94A00693FD797E352F0029B2886D8E1E30BE38E24CE1D2126E04CE9EDD93E94B` |

**Responsive menu.** All 41 graphical launches on 2.1.24 and the same-build check passed. The endpoint was a distinct Settings response. Across 12 blocks the direct mean change was -0.0189 seconds with a 95% interval from -0.2828 to +0.2451 seconds. Its upper end was below +0.5 seconds. The mean added time against the matching no-MIR control was 0.1650 seconds on the published version and 0.1461 seconds on the candidate. The archive lease completed.

**Configuration and effects, initial comparison.** On 2.1.23 the 20 cases used the 5.0.62 paid source, Science group 1.13.0, Plutonium Energy 1.9.2, both exact maintenance packages, ordinary research completion, two synchronous force resets and two cold reloads. The payment and reset outcomes agreed. The configuration interval from map load to the fixture's configuration-ready marker passed with a paired mean difference of -0.17 ms and a 95% interval from -16.03 to +15.70 ms.

**The reset comparison failed.** Published and candidate means of 8.344 and 6.765 ms gave a paired mean change of -1.579 ms with a 95% interval from -6.011 to +2.853 ms. Both the upper bound and a same-build pair missed the 1 ms ceiling. The same-build differences were 0.059, 9.674 and 0.017 ms. The published warmup, AA2a and A6 took 17.310, 16.872 and 16.731 ms while the other measured calls took about 6 to 7 ms. The logs do not identify a cause. Keep every reading. These measurements cannot qualify the candidate.

**Second comparison plan.** Constrain only the transient timing unit to logical CPUs 1, 2 and 3 on distinct physical cores. Exclude CPU 0 and select at most one hardware thread per core. This tests sensitivity to scheduling. It neither eliminates contention from other processes nor attributes the earlier spikes to scheduling. Use a single new 20-case run. Keep the engine, arms, fixture, settings, order, controls, observers and scorer byte-identical, with separate fresh output paths. Require both same-build limits and the paired 95% upper bounds of +500 ms for configuration and +1 ms for the two synchronous resets. Report both comparisons separately, without trimming or pooling. Plan SHA-256 `7A61D98560807881D33550DEAB144CB0980DEE37F599057CB528869431700251` and timing policy `93BF73D449840B24BA96DA18BB11AD93F74BDB25F92ED25A458C55C6D8FCAC4E` bind this comparison before execution.

**Second comparison result.** The published reset control failed again. Unit `2c7b2165c9984aca924af56d7379683a` stopped after two warmups and three published pairs. Their configuration differences were 55, 4 and 3 ms. Their reset differences were 0.179464, 0.055982 and 9.618916 ms. AA3a measured 16.931508 ms and AA3b measured 7.312592 ms on the same published package. All 24 process receipts matched the selected CPU mask. Each case preserved the paid work and completed two cold reloads. The lease closed and the borrowed archive rehashed correctly. The 12 scored launches never ran. These observations do not provide a paired estimate or establish the cause of the variation on 2.1.23.

The checked launch policy `5D1B72C4FD98862640FACEC6292CF11C49CD125BBA2A40C4678DAFECB04019A2` binds the original policy, topology, process observer and stop condition. The readback in `f210-events-r03/plan/stopped-calibration.json` hashes to `DD1F42498695CC67B146D3802FAD43F474DE7DAFAF43F562C48D60F685105002`.

**Published-only diagnosis on 2.1.23.** Six separate 5.0.63 launches divided the same two calls with temporary timers and log markers. Only the diagnostic fixture changed. Each launch matched the control prototype checksum `3257493326`, payment, effects and two cold reloads. Five recorded 8.61–8.89 ms for the player and 8.26–8.43 ms for the companion. The other recorded 4.53 and 1.80 ms. Process CPU time between the outer markers was approximately 13–19 ms for the five slower pairs and 8 ms for the other pair. These samples cover all threads and have imprecise boundaries. Individual thread readings were unavailable. There is no evidence for subtracting a fixed wait or assigning the difference to a particular handler. These instrumented cases do not enter either score.

Diagnostic invocation `70165e41918e43a3a8d395109e50ff1f` used packet `7EAE6A1D1D1EA93E2BC5D2132E5165D6D06809367727E28902E8F4C2FECD0CF4` and policy `2417F6BD24F98D50A0CE97201A3F5F7D700426401ED25137654D29980973137C`. The readback in `f210-events-diag01/plan/diagnostic-readback.json` hashes to `F5957FDD1B3993BE0C1B3B08953090CE3A46FB46CE13FDE0E8EF813E39B09F1C`.

**Release engine scope.** The [upgrade matrix](#save-safety) selected 2.1.25 for the 2.1 release leg before any timing. Independent review accepted a single separate event comparison for that engine. Use Gunmetal's original unconstrained timing unit, the original uninstrumented fixture and scorer, the same 5.0.62 input and published 5.0.63 and candidate 5.0.64 archives. Run the fixed two warmups, three published pairs and six counterbalanced measured pairs. Stop after the first failed published pair. Require at most 500 ms for configuration and 1 ms for resets on each published difference and the corresponding paired 95% upper bounds. No extension, trimming, pooling, alternate engine or reuse of the diagnostic observations. This verdict can cover event non-regression on 2.1.25 only. The two 2.1.23 results remain adverse.

Linux headless build 88022 hashes to `63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544`. The index of all 3,881 official data files hashes to `250C29166E6978E97DB672B4563680DB6A7D8B2289AF820F13ED7760BBA63FE1`. Plan `6AE5321B1302CA5CB2CEA54CDA0FC8492749B3133A0680F1AE77288C370BE21E` and launch policy `6030DE22C40375A46DB07037EC7DF3D5CFA041BF082746B4EC7637C9F72B3E73` pin both arms and the between-case stop check.

**2.1.25 result and release hold.** Invocation `5898f2b5b5f8413e85ea8206ed6e0cd5` stopped at AA2b. The first published pair differed by 7 ms for configuration and 0.350494 ms for resets. The second differed by 18 ms and 9.996138 ms. The same 5.0.63 package took 6.916411 ms and 16.912549 ms for the two resets. The 1 ms control failed. All six completed cases matched the expected inputs, ordinary lab payment, effects and two cold reloads. The third published pair and all six measured pairs were never launched. There is no candidate estimate for this run.

The stopped readback in `f210-events-r04/plan/stopped-calibration.json` hashes to `526B7B45BA2871091FA74AF922180ED845924D05A187428D487BAFFA352D541D`. The completed archive lease receipt hashes to `A9D224A2049598A40EEBD8A3D499D73725C761E69F3A276AAD561AC1E7835729`. The borrowed archive returned to its original path and hash. The library had no active profile or remaining game process. The readback checked the original input and all official data files again.

| 2.1.25 event input | SHA-256 |
| --- | --- |
| Published 5.0.63 | `C40BCC1580B92F42891EB0D6695D1C67B165923ADE7F5294432FD12071D3F17B` |
| Candidate 5.0.64 | `1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D` |
| Paid 5.0.62 save | `56075A3E05945B5627A73AF91EB5F201F46C3BD27A9F30155CB352E9698A66E0` |
| Uninstrumented acceptance fixture | `BB98E0671128BFD80983A63D5AD5B4D84740A8B63804BDFC067DA9CCA0865BC4` |
| Native fixture driver | `8890B1CC920E6C8F667DAA1266820E0FB4A185FF12347FD56E49E6488A17FE7C` |
| Event controller | `DC038FA7137DFB801359F823CFE2170326ECD1ABA91EF7A403AC8804F8259BA4` |
| Published calibration guard | `36421C8B7CA1BD3FEB5943D9499D053DE0D4F901C38D79DB832903B92768D9B7` |
| Original scorer | `B0495E6D3F2F1CEA8B1616A24CFD03387CFD8B452C89725F5C687CA33A242935` |

The original review supported development integration and withheld stable acceptance. The published control was not repeatable on either tested engine under the agreed tolerance. The initial 2.1.23 comparison also missed the candidate interval bound. Neither result identifies a candidate regression. The bounded campaign is closed. A new comparison needs a specific independently reviewed change to the measurement method or mechanism, with the same workload, comparator, endpoint and limits. Retain all three failures. No promotion, tag or release is authorized by these results.

## Reset timing investigation

The passing 5.0.63 campaign used 5.0.62 as its published arm. Its seven 5.0.63 candidate observations, including the warmup, spanned 6.698398 to 7.197462 ms. Rebinding those observations to the 5.0.63 arm of the first 5.0.64 campaign matches the exact archive, engine, input save, effective profile, active mod selection, fixture members, observer, native driver and full initial state. The production log and controller readback found different output paths and inactive archive inventories. The active mods and prototype output matched. The same-version slow and fast logs within the newer campaign show no identified work difference. The scorer changes only the plan and result type names. The older result remains a prior comparison with 5.0.62.

**Diagnostic plan.** Independently reviewed six fixed launches on the 2.1.25 upgrade engine will measure the two reset calls and the complete MIR callback for each force. The original aggregate clock and both reset operations stay in place. Report the callback and per-force intervals after the timed calls. The original released package stays in custody. The private diagnostic derivative changes only its reset observation in `runtime/bootstrap.lua`. The fixture changes only `control.lua`. Keep the paid save, exact selected dependency bytes and default inputs. Require the expected prototype checksum, both payments, all research state and two cold reloads.

For attribution only, below 10 ms defines the fast band and above 12 ms the slow band. Keep all readings, including intermediate values. An increase in the MIR subtotal that accounts for the extra time supports inspecting the handler. A flat subtotal directs investigation outside it. These intervals cannot distinguish every native or scheduling cause. Stop after six launches. If either band is absent, the diagnostic is inconclusive. The data will not be scored against the acceptance limits.

| Diagnostic input | SHA-256 |
| --- | --- |
| Plan | `6F425D067F75BB4CA41F4F9C435DEE9619E7E5DEF126DFFBA0F003840FFDF998` |
| Policy | `4A273070CDE06FE0F856E8312E6446C311CC9AE21D0177B67C2FEF3D2BF93DF3` |
| Launcher | `53EFD0AA906AF85046C16989B3ECD4A54A08D9002E004127CB9551C3AD5CA985` |
| Private 5.0.63 derivative | `385AE234046F33EE9EA9CE85DB913F27E2CB3BD70A260B79C00A5D1B2794FC08` |
| Instrumented fixture | `3B619205043B13265966A4651B6883D18875A8DE0944F362FA45783622842F6D` |

**Diagnostic result.** Invocation `9d393a67027d4a8cb9eff71707e2a7d1` completed all six planned launches. Every run matched the 2.1.25 functional witness and the prototype checksum `3759576292`. Each completed both cold reloads and retained the original research terms. Both forces reset on tick 481 with Library refresh work inactive.

| Launch | Aggregate ms | Player reset ms | Companion reset ms | MIR callback total ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 7.097105 | 5.316033 | 1.779125 | 4.194429 |
| 2 | 7.107169 | 5.310587 | 1.794475 | 4.149342 |
| 3 | 6.540705 | 4.790729 | 1.747695 | 3.645917 |
| 4 | 6.951644 | 5.138206 | 1.811275 | 4.003319 |
| 5 | 6.465818 | 4.693734 | 1.770027 | 3.590895 |
| 6 | 7.105996 | 5.183735 | 1.920285 | 4.125896 |

All six fell in the fast band. The observed remainder outside the nested clocks ranged from 2.875 to 2.980 ms. The earlier slow observations remain unattributed. The diagnostic completed its fixed scope and cannot resolve the failed calibration. The completed lease returned the original inputs and removed both diagnostic archives from the direct library.

**Offline score readback.** The original scorers reproduced the 5.0.63 pass and the first 5.0.64 adverse score exactly. Their reset upper bounds were +0.483810 and +2.852912 ms, respectively. Independent reading of the raw logs reproduced both guarded stops at 9.618916 and 9.996138 ms. The original scorer refused a missing marker, duplicate marker, wrong archive, changed active mod set, missing cold reload, changed case order and failed terminal in a read-only exercise. The copied records used for these seven controls never replaced retained results.

**Decision after attribution — HELD.** The uninstrumented 2.1.25 control exceeded the 1 ms ceiling by 8.996138 ms. The six diagnostic observations could establish neither a measurement artifact nor a reason to change production code. Further comparison required an independently reviewed mechanism with the same comparator, paid workload, endpoints and limits.

### Simulation thread diagnostic

The first diagnostic changed the Lua callback and produced six fast observations. Independently reviewed follow-up uses the exact published 5.0.63 archive, unmodified fixture and observer, paid input and headless 2.1.25 engine. Use six published-only launches under the original ordinary scheduler. A bounded external debugger places four hardware execution breakpoints on the test process after the configuration marker. Observe entry and return for the actual native reset and for the complete engine event dispatch within each of the two calls. Bind the engine SHA-256, build ID, mapped addresses, task identity and exact hit order. The debugger writes no executable instructions. Release the traced tasks after the existing aggregate marker. Keep both cold loads and confirm the original state and prototype checksum.

Read the Linux thread CPU and runnable-wait counters while each boundary is stopped. An owned local target distinguished roughly 4 ms of CPU work with and without an intentional 12 ms sleep. A separate same-CPU competition probe recorded 20.947 ms of runnable wait during about 20.17 ms of CPU work. The local debugger stop processing took about 0.1 ms per stop. For each real case require at most 0.6 ms per stop, 3 ms in total, and arrival of the original marker within 45 ms after the final boundary. Retain raw elapsed readings with the debugger pauses included.

Treat below 10 ms and above 12 ms as diagnostic bands only. Keep intermediate cases and close after the fixed six. Compare CPU and runnable delay only if both bands occur. Additional runnable wait indicates scheduling. Additional CPU outside dispatch points to native reset work. Additional dispatch CPU still combines engine and subscriber work. An all-one-band result provides no attribution. These readings carry no stable timing verdict.

| Thread diagnostic input | SHA-256 |
| --- | --- |
| Plan | `CA093649890A1181B6CC121B4EF689A13F00F2A89F122E172666992F72BA602F` |
| Policy | `1514058E1044BE6BBF2EAFAF7574C2F82B666A51AF1DA210DABAAACFB810C48D` |
| Launcher | `2A89B02C46874ED1459FADF85BECDAE610AD40D440C73A3CD16FC8AD2142AA81` |
| Thread observer | `457F4E128E8180DD02F57EA0B4298080104B5D02676C955213A34FFB08C32E7D` |

**Result.** Invocation `ec3dbd3420284d31bc1fbcf278d7d990` completed the six fixed launches. Every debugger receipt met the stated observation limits. The exact profile, loaded archive hashes, prototype checksum, ordinary lab payments, force state and both cold reloads verified. The six output saves share SHA-256 `FF880EEDD90F70C723BA88B3A52CBFAF1217E23F9EC9433EFCD46D05FE97A50A`. The direct library lease closed and returned the borrowed archive with matching bytes.

| Case | Original elapsed resets (ms) | Player reset CPU (ms) | Player dispatch CPU (ms) | Companion reset CPU (ms) | Companion dispatch CPU (ms) | Runnable wait in both resets (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 19.280171 | 8.909 | 6.494 | 8.538 | 6.337 | 0 |
| 2 | 19.487158 | 8.961 | 6.575 | 8.664 | 6.421 | 0 |
| 3 | 10.963602 | 8.053 | 5.648 | 1.849 | 1.257 | 0.007170 |
| 4 | 10.962577 | 8.069 | 5.699 | 1.823 | 1.256 | 0 |
| 5 | 19.247065 | 8.839 | 6.464 | 8.514 | 6.278 | 0 |
| 6 | 7.235616 | 4.874 | 2.544 | 1.798 | 1.237 | 0 |

Three launches were slow, two intermediate and one fast. In the slow cases the pair used 17.353–17.625 ms of CPU against 6.672 ms in the fast case. Dispatch accounted for 8.96–9.22 ms of the 10.68–10.95 ms excess. CPU before dispatch stayed at 2.319–2.395 ms for the player. The companion used 2.164–2.206 ms before dispatch in the slow cases and 0.552–0.582 ms in the other three. The intermediate cases combine a longer player reset and a shorter companion reset in the same process. Every slow case recorded zero runnable wait. The evidence locates additional on-CPU work within engine dispatch and native companion preparation. Dispatch includes engine overhead and all runtime subscribers. The elapsed values include debugger overhead and carry no acceptance score.

The independent review ruled out a scored retry on the available evidence. A change in 5.0.64 cannot alter a comparison of two published 5.0.63 launches. The next discriminator is a bounded, published-only observation at the exact engine receiver calls. It must verify named receiver identity and distinguish receiver CPU from the native work between receivers. The earlier adverse results and acceptance limits remain authoritative.

The verified archive `/mnt/files/mir5-native/mir564-reset-thread-custody-r01/verified-reset-thread.zip` hashes to `362B8369F08546531B5D2562F2D5F224B0E5066250EA6E4377F38ED813E89516`. The readback hashes to `B7F46315B8A1EDBD88F48D542C5E08F03A0EB82264DBE327074E676AE08CA5B7` and the restore receipt to `F0C5A008A83CC68EDB3708CC1CBB8876C3D1CDDD2626EC8A1610488476ED1F69`. After hash readback, cleanup recovered 1,257,472 bytes on `/home` and 26,083,328 bytes on `/mnt/files`. The archive retains 1,202,924 logical bytes, using 1,441,792 measured bytes including its directory.

### Engine receiver diagnostic

The independently reviewed plan starts from the exact 5.0.63 package, fixture, paid input, ordinary two-reset calls and 2.1.25 headless engine above. On the simulation task, observe entry and return of engine reset dispatch. Inside it use hardware breakpoints at the two direct receiver call sites and their continuations. Match each receiver's name and version against the loaded profile using the engine's own mod identity layout. The mod-name getter and ModID formatter independently bind the relevant fields. Restrict reads to mapped readable ranges. Authenticate each context at its first observed call and reuse its identity only within those two synchronous dispatches. Reject unknown, duplicate, nested or unpaired receivers. Require MIR and the original fixture once on every dispatch, with the same order on both forces. Permit the exact selected PlutoniumEnergy version if called and exclude the passive mod observer.

Run six fixed published-only launches. Retain the original aggregate elapsed clock and its diagnostic bands. For the ownership comparison use total dispatch CPU below 5 ms and above 10 ms, selected from the prior 3.781 ms, 6.905–6.955 ms and 12.742–12.996 ms observations. Retain the middle band. Measure each receiver invocation and the remaining engine dispatch CPU on the same stopped thread. The invocation includes any engine work the callback calls synchronously. Keep the per-stop 0.6 ms, two-force total 3 ms and terminal marker 45 ms observer bounds. Verify ordinary lab payment, both resets, unchanged prototype and force observations, and two cold reloads. These observations have no acceptance score.

The toy exercised two complete dispatches and twelve hardware stops. The first implementation exceeded the 3 ms total. A second failed the 0.6 ms single-stop and 3 ms total limits. The retained revision switched only the active receiver breakpoint, precompiled owner validation and reused the authenticated context across the two observed calls. It measured a 0.371132 ms maximum and 2.891237 ms total. The two receiver workloads separated from the gap, and wrong owner, version, pointer and length controls all refused and detached.

| Receiver diagnostic input | SHA-256 |
| --- | --- |
| Plan | `999418E51ADD6CE960D589694B58E6473F147C4874B70F4A9250EAC8719D6117` |
| Policy | `8048676108E8F8CA952F6822E57BDDB8D4FB2E9BD6786B5B020AC10754DBF53E` |
| Launcher | `3A7DED2BEE937C87BA2FD6B489B187CD1AA9A04531D51871BC0B6113A5D97722` |
| Thread observer | `15CE8BC667AD66D8383624AB7D7BB81B2F311ACCF33E384B0CB481E97175060E` |
| Exact engine symbol readback | `32243C5739039A4A45189771B870836884A6B1D700F1B908E72401DC5F7AD678` |
| Two-dispatch toy preflight | `E10E939C7EB49B84083F7BCA2F1B6E0AC5BF1AA75D31116BA920CD79843D2E0D` |

**Result.** Invocation `3c312ef9e2d3478593a07224629c3b3a` completed all six launches. The direct library was restored and the borrowed archive rehashed. The same two receivers ran in the same order for both forces, with MIR first and the original fixture second. Every record met the observation limits. Both ordinary payments and both cold reloads agreed with the previous published controls. All output saves match SHA-256 `FF880EEDD90F70C723BA88B3A52CBFAF1217E23F9EC9433EFCD46D05FE97A50A`.

| Case | Raw reset pair (ms) | Dispatch CPU (ms) | MIR receiver CPU (ms) | Fixture receiver CPU (ms) | CPU between receivers (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 22.194689 | 13.094025 | 12.634867 | 0.109677 | 0.349481 |
| 2 | 12.120903 | 7.344342 | 7.218886 | 0.016529 | 0.108927 |
| 3 | 22.265167 | 13.293625 | 12.829967 | 0.109680 | 0.353978 |
| 4 | 11.802211 | 7.002884 | 6.874470 | 0.016703 | 0.111711 |
| 5 | 22.383957 | 13.284351 | 12.818574 | 0.109062 | 0.356715 |
| 6 | 11.625767 | 6.901154 | 6.773886 | 0.016308 | 0.110960 |

Three cases reached the high dispatch CPU band and three fell between the bands. The planned low band was absent. In the intermediate cases the companion MIR receiver used 1.236–1.249 ms. In the high cases it used 6.224–6.373 ms. The unchanged fixture counter, engine gaps and debugger stop times also rose in the high cases. Together with the earlier variation before dispatch, the observations support testing a host-throughput explanation. The receiver trace leaves MIR-specific fault attribution unresolved. Seven core reset modules have identical Git blobs in v5.0.63 and the frozen 5.0.64 candidate. The raw elapsed samples include measured stop overhead.

**Standalone host probe.** After Factorio exited, an independently reviewed diagnostic ran the same register-only instruction loop twice per pair on each of two non-sibling logical CPUs. Two fixed batches each contained six pairs per CPU. The second batch reversed CPU order. Every checksum matched. All runnable-wait controls passed. The preregistered rule required at least two fast and two slow observations in both same-core batches, with the second-largest to second-smallest thread CPU ratio at least three in each. CPU 1 met that rule with ratios of 5.640413 and 5.646238. The measured extremes across the study were 1.778254 ms and 10.057388 ms. Every pair recorded at most 0.029512 ms runnable wait. Slow pairs' frequency snapshots stayed around 800 MHz. The readings rose after fast second bursts. These sampled values show a coarse association with throughput. Effective frequency throughout each interval remains unmeasured. [Linux CPU frequency documentation](https://www.kernel.org/doc/html/v6.12/admin-guide/pm/cpufreq.html#policy-interface-in-sysfs)

**Decision after receiver tracing — HELD.** The host exhibited enough on-CPU variation to overwhelm the reset calibration even with identical instructions. The trace established the callback order but left the cause of each original Factorio observation unproven. The three earlier published calibration failures, including the 9.996138 ms difference on 2.1.25, remain adverse. The native account had read-only access to the host power policy. The kernel lacked task utilization clamping. Prewarming the reset would have changed the endpoint. A further attempt required a reviewed host condition that preserved the ordinary workload and observer.

The verified archive `/mnt/files/mir5-native/mir564-reset-receiver-custody-r01/verified-reset-receivers-and-host.zip` hashes to `BB35653A4951B199D874BEB93AD1AF03CF154978BE6340212FCE286F8365BE05`. The receiver readback hashes to `069752472058FC34FFEC5B6E631FED480FD27666DF64D08E0B1714C20A4AA23C` and the archive lease receipt to `835B7207074C4C1007B9A1D86E126E8FB1792319254CBEAE69C7A66F94F85C74`. The standalone plan and readback hash to `391B8CB02F44B83A865654DE40ACFB30E73D24E168A78913D92B58FAF2B42441` and `04690CFF46026A7E34ECB29A87B50840B817AFFB40F285CDC5DE44C7DCD79F88`. The read-only policy receipt hashes to `C3499F9E52B1D3747A18DEFDFD4A208344E6617213DD4146B51B0EF44FEC4489`. After verifying all references, cleanup returned 1,429,504 bytes on `/home` and 26,083,328 bytes on `/mnt/files`. The archive retains 381,824 logical bytes and uses 524,288 bytes including its directory.

### CPU power control

A separate, unscored experiment changed activity on a different physical core while keeping the fixed probe and its checksums unchanged. A was the isolated probe. B added one temporary, low-priority `SCHED_IDLE` process executing `PAUSE` on CPU 3. The probe ran on CPUs 1 and 2 in each of the fixed ABBA and BAAB orders. CPU 0 and all four SMT siblings were outside the test. Each of 16 blocks contained six pairs of identical instruction bursts. No Factorio process ran. The decision rule used the second-largest divided by the second-smallest thread CPU time in each block, the prior diagnostic statistic. All raw times remain available.

| Arm | Blocks | Within-block ratios | Raw CPU time range | Largest runnable wait |
| --- | ---: | ---: | ---: | ---: |
| A, probe alone | 8 | 5.635935–5.654189 | 1.778248–10.093262 ms | 45.479 µs |
| B, separate core active | 8 | 1.002547–1.003480 | 1.778247–1.785137 ms | 3.630 µs |

All isolated ratios met the minimum of 3. All active ratios met the maximum of 1.25. Every checksum and wait control passed, and each core and order met the median condition. Plan SHA-256 `4CA78CD4382987300E17880F8FFCB220D970354931C155939B414D327B9F659F` and result `0ADBEE9199F90E6EEDBEA427A91E2855B6F19A0DA6CD722992BF11966C10ADAE` bind the test. Activity elsewhere on this host can change the spread in fixed work. This supports a host power hypothesis without establishing the cause of any specific game reading. The extra CPU workload is excluded from qualification.

The independently reviewed follow-up requests a temporary 4.2 GHz minimum and maximum on the six policies for CPUs 1–3 and their siblings 5–7. CPU 0 and its sibling keep their existing limits. The test account runs the game on CPUs 1–3. Readback of requested bounds alone cannot establish effective clock speed. Each eligible core must reproduce the fixed work twice before the two warmups and again after the last case. Each core's full range across both batches must stay within a ratio of 1.15, every checksum must match and every wait must be at most 100 µs. Temperatures above 80 °C, a throttle increment, a policy or affinity mismatch, or failed restoration invalidate the comparison.

The original published comparator, candidate ZIP, paid world, 2.1.25 engine, official data, fixture, observer, settings, three cold processes per case and scoring rules remain fixed. The [original tolerances](#matched-performance) apply separately to each published pair and the paired upper bounds. The first published miss ends the run. The plan does not permit an extension. The service must restore the original 0.8–4.5 GHz range and leave the governor and preference unchanged. An unprivileged simulation verified cleanup after normal exit, error, termination, forced kill, timeout and a partial write.

Independent review caught two shutdown gaps before the first launch. A power fault could let the current case finish, and a timeout could restore settings with processes still active. The ordinary account now watches the root-owned service marker through a kernel notification. If the marker changes, the supervisor records a refusal and stops its own test group. The restore code requires an empty or absent group. A group that remains populated requires explicit recovery. The integrated simulation killed the mock policy supervisor and confirmed that the worker stopped and all six original limits returned. Separate tests covered unavailable and unwritable shutdown controls and a deliberately lingering service. No game or privileged operation was part of those simulations.

The case plan for this follow-up hashes to `6AF38C4C4AB2EC53B51FBC19530B268A7FE8BD1CDA4B3C92EE1FF42A49418226`. The reviewed control policy hashes to `05EE4886CDE9D0DE5571142AD68C117EF54A428D8D177CFFFE64730E13530285`. The checked launcher hashes to `F7A60908734D340A4CF83B0997F058BEBF83613AA8D2276D3E9C26E837552782`. All 67 input pins and the 3,881 official data files verified before the static 20-case preflight.

The first private sign-in did not complete. The unattended window was closed. Readback verified that no power change or native launch occurred during that attempt. The administrator subsequently authenticated the same reviewed packet in a private terminal.

The consumed Windows launcher `Start-ReviewedTiming.ps1` hashes to `E255AB333E4866707EB5F369E4E6287AFC7997DA11A843EB495849F1D39AB305`. The bootstrap hashes to `A15EBF9D3378763B4188011784810394BEDEEC0B3C8485351D2AD082BCBDE279`. The controlled archive retains the launcher as `Windows-Start-ReviewedTiming.ps1` for audit.

The pre-execution archive `/mnt/files/mir5-native/mir564-reset-power-custody-r01/verified-reset-power.zip` hashes to `807865F0769CD32653CF01ABBF194CFF48EC0409F9373C3D0DB5C488970DEB0A`. Its verified index maps 111 paths to 87 distinct internal bodies and existing evidence or private freeze files. Checkpoint preparation used 3,420,160 allocated bytes on Linux `/home` and recovered 286,720 before execution. Linux `/mnt/files` retained the archive with its directory in 262,144 bytes and empty case roots in 2,752,512 bytes. The 4,165-byte local launcher was the only new primary build output at this stage. The freeze volume was read only.

### Controlled Factorio comparison

On 21–22 December 2026, the administrator authenticated privately for the temporary policy on Gunmetal. The game ran under the ordinary native account. Invocation `19a727725bda4010953008f223221aa3` used the [reviewed plan](#cpu-power-control) and power service `17d3c06a9f154a3886b5e93f5c4d8467`. The extra process used in the 16-block diagnostic was absent. The Factorio 2.1.25 engine, original paid world, startup values, mod selection, production observer and two synchronous resets were unchanged from the [earlier comparison](#matched-performance). Arm A used the public 5.0.63 ZIP and B used the tested 5.0.64 ZIP. Both unscored warmups and the three A/A pairs preceded the six fixed pairs AB, BA, AB, BA, AB, BA. No observation was excluded or added.

| Endpoint in ms | Three published absolute differences | Published mean | Candidate mean | Paired change | Paired 95% interval | Limit |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Two synchronous resets | 0.003402, 0.002217, 0.001787 | 4.014236 | 4.018258 | +0.004022 | −0.054077 to +0.062121 | 1 |
| Configuration response | 7, 24, 4 | 190.000 | 200.167 | +10.167 | −19.325 to +39.659 | 500 |

The original scorer and independent raw-log readback passed both endpoints. Each published difference and the corresponding upper confidence bound stayed below its limit. The paired intervals use the six candidate-minus-published differences and the original Student t critical value. The result supports maintenance non-regression on this controlled host. It establishes neither a speedup nor the exact cause of each earlier slow reading. Preserve all three adverse comparisons. No second-machine performance claim is made.

| Observed control | Before | After |
| --- | ---: | ---: |
| CPU 1 full burst ratio | 1.005982 | 1.004752 |
| CPU 2 full burst ratio | 1.017355 | 1.004610 |
| CPU 3 full burst ratio | 1.003787 | 1.075299 |
| Maximum runnable wait | 7.390 µs | 3.889 µs |

All 60 observed game process identities and CPU masks matched the launch records. The maximum temperature at case entry or exit was 55 °C. No throttle count changed. The native unit exited successfully, the temporary service ended and all eight policies matched the original readings, including 0.8–4.5 GHz bounds, governor and energy preference. The direct library lease completed and the original archives, save and 3,881 official data files rehashed correctly.

A supplemental check initially assumed every process would exit zero. The [fixture](../../tools/Invoke-NativeFixture.ps1) and [governor](../../tools/lib/validation/ResourceGovernor.ps1) require the live server to reach its completion condition before the controller stops it. All 20 server runs recorded that event and exit 137, matching the prior accepted 5.0.63 comparison and the six cases of the stopped 2.1.25 comparison. All 40 cold reloads exited zero. Every case kept its two eight-unit payments, research snapshot and observer facts through both reloads. Each arm had one completed save digest across its cases, and each reload preserved its own completed save byte for byte.

| Evidence | SHA-256 |
| --- | --- |
| Original score | `7E2D70A841F4C5A11D2F5E9BAAB5394D3A697A9946C159CD51279B84C86081A7` |
| Process, power and restoration readback | `11E08E5B3A3118610CD81F442CADF34F64AA9A6E689266C4483D4627FB9E9168` |
| Independent log, save and cold readback | `E3AC9090B3C5FC497108B99F0DAE8CDCC28E055DD8EB51D7ADDB796352471D06` |
| Completed direct library lease | `F0F0AC927327BF4BD5E84B468D7F551FADEFFA8C984E43238AD35B8288017610` |
| Controlled comparison archive | `B7D717C2287ADF88714A220B867AA86F0F64924D3AD23BE88B68598AFEBDF5CA` |

The verified archive `/mnt/files/mir5-native/mir564-controlled-events-custody-r01/verified-controlled-events.zip` maps 475 paths to 316 internal bodies and verified external copies. It preserves the successful terminal, exact plans, original scorer, Windows launcher, case logs, resource ledgers, saves, reloads and both readbacks. Follow `custody.json` and the [verified-copy convention](#evidence-custody). The earlier power-control archive retains the diagnostic and simulated failures separately.

### Additional maintenance checks

[PR #3309](https://github.com/Julesc013/more-infinite-research/pull/3309) tests profile re-export across three independent sets of startup values in Lua 5.2. The four combinations of compact and full transfer preserved a one-step difference from the default steel multiplier. The inserter result reflected the receiving installation when a default field was omitted, while an explicit zero still selected inheritance. The Library kept active work separate from stale saved work and hid an incomplete queue count beyond 1,000 entries. The historical tests accepted a four-billion-unit first level and rejected a 6.4-billion-unit inherited level, including a separate refusal with only one changed predecessor. The fixed-price control stayed unchanged. All 218 selected tests passed with pinned Lua 5.2.

An independent ZIP inspection checked all 1,730 members across the 17 archives, including path and case collisions, manifest hashes, edition identities and intact published changelog history and licences. All 1,007 packaged locale files decoded as UTF-8. The six new pricing labels kept their required placeholders in all 50 languages in each modern edition. Those 600 checks establish structural consistency. Translation quality still requires language-specific review.

### Maintenance closeout

The [host control plan](../../tests/Test-MIR5HostControls.ps1) selected 14 affected controls with the pinned Lua 5.2 runtime. Settings, current owner costs, historical costs and orders, Library, continuations, locales, API, package and changelog checks passed. The release adapter independently rebuilt all 17 archives and verified both sums, both target records and the unchanged player tree. The notes and upload text agree on where to read setting provenance and what a compact import keeps. The [5.1 origin example](mir5-completion-plan.md#first-paid-work-comparison) now follows the actual 5.0.63 package.

The repository had twelve open PRs and no open issues at this review. The older [review dispositions](../progress.md#post-stable-dormant-review-branch-reconciliation) still govern preservation of contributors’ heads and dependent evidence. #3304 proposes later pricing policy. #2741 still needs a measured benefit. The worker and Space Exploration chains retain their distinct witnesses under #2312, #2227/#2232, #2142/#2152, #2021, #1878/#2169 and #1810. None identifies a new in-scope regression on the current package.

The observed [Electronic Locomotives collision](https://github.com/Julesc013/more-infinite-research/pull/2616) is addressed in the existing 8–11 to 12 continuation. The [opposing tests](../../tests/test_continuation_ownership.py) cover a disconnected tail, mixed rewards and existing or unavailable successor ownership. Retained qualification used a controlled 4.1 source projection. The exact original upstream 4.1.0 archive and reporter setup remain unavailable. The existing original-input follow-ups retain their [individual limits](../progress.md#9-december-original-report-support-dispositions). The public [Portal discussions](https://mods.factorio.com/mod/more-infinite-research/discussion) still describe the earlier high price, known science-group reset problem, PyBlock issue and save-load reports. The public discussion review supplies no new current reproduction. The candidate keeps all tested prices. Agent release readiness is independent of the maintainer’s Portal work.

### Diagnostic custody

The verified archive `/mnt/files/mir5-native/mir564-reset-attribution-custody-r01/verified-reset-attribution.zip` hashes to `A9490DD20C09C32F6FD27E6CA7A4B7BFB334A4F13472B141F087C76B68CAC5BB`. Its index maps 122 paths to 94 internal bodies and the retained original save. It contains the private instrumented archives, exact patches, plan, restore receipt, logs, completed save and cold-load records. `plan/readback.json` hashes to `8604DDF321A076896FD6047DCC45839C9D86D5440F9A59C4B12E4116504AC792`. `plan/offline-score-readback.json` hashes to `9B8CAB420FFD17DE13FECF8E069F53F736A710B06592161C54E4B1C90A68EEEE`. The archived replay script uses the prior authoritative archives and recorded terminal lines.

This batch recovered 2,641,920 bytes on Linux `/home` and 26,083,328 bytes on `/mnt/files` after hash readback. The sole new Linux archive occupies 2,883,584 bytes including its directory. The Windows deterministic rebuild used an admitted 32 MiB allowance and closed with zero retained build growth. The full freeze on E and the published local delivery remain verified. Both earlier Linux custody archives remain available.

## Retained evidence and storage

The verified archive `/mnt/files/mir5-native/mir564-performance-custody-r01/verified-performance-evidence.zip` hashes to `53A1DD3EB9D79D1890BDD7BB635BCE4B0AB375BFF43AB76D3A5CAC1C578748B4`. Its `custody.json` maps 1,455 paths to 974 distinct internal bodies and verified external copies using the [functional archive convention](#evidence-custody). It retains the unmodified logs for all 40 event cases, the 41 menu responses, Foundation measurements, controllers, scores, both early stops and the separate diagnostics. Read the seven exit records in `mir564-performance/systemd-terminal-receipts.txt` under the recorded checkout path. SHA-256 `419B5AF90F7C5674A715264F4929FEB69ACC33AD515A977119670111C03061EA` binds those records. A successful execution of the first event campaign still yielded an adverse score.

The tested player ZIPs and the original 20-file inventory came from `E:/mir5-freeze/mir564-286e70a3-r03`. The two earlier directories retain their distinct historical editions, main checksums and inventories. All 60 file references were verified. The final documentation and test commits leave the player tree, release adapter, package tool and edition records unchanged.

| Volume | Measured recovery in bytes | Retained output |
| --- | ---: | --- |
| Primary C | 20,402,176 of graphical review scratch plus 32,322 logical bytes of preflight cache | No new delivery or test outputs. The original study, local input packages, Git history and 5.0.63 delivery remain. |
| Freeze E | 8,019,968 | 40 files, 29,382,990 logical bytes and a 29,544,448-byte drop in free space across all three freezes and cleanup. |
| Linux `/home` | 599,465,984 | Recovery includes 282,333,184 of interrupted Git scratch. The dispatcher retained 1,095,477 logical bytes of results and 47,801 of named control records. The reused checkout and prior inputs remain. |
| Linux `/mnt/files` | 1,327,128,576 | The functional and performance archives alone total 241,840,120 logical bytes and occupy 242,352,128 bytes including directories. The attribution, thread and receiver archives add 4,216,028 logical bytes and occupy 4,849,664 bytes including directories. Original saves and prior campaign evidence remain. |


### Release handoff

The reviewed freeze at `E:/mir5-freeze/mir564-reviewed-r04` binds the [checked development commit](https://github.com/Julesc013/more-infinite-research/commit/d79d378c2c3192a96e05d845d91e8edfc19faeba) to the accepted 17 ZIPs and two checksum files. Inventory SHA-256 is `2495a3c90006bb0b613e9cb984dd38b6de933ba7908101c79b5c5e3fc87560a5`. The separate `E:/mir5-freeze/mir564-reviewed-r04-readback.json` records the independent verdict and matches the tested per-member, target and controller data. The [published delivery](../progress.md#published-5064-maintenance-release) retains the identical files in `dist/v5.0.64` for distribution.

Keep `MIR5ReleaseAssetInventoryV1.json` and the two ZIPs `more-infinite-research_5.0.20064.zip` and `more-infinite-research_5.0.21064.zip` in `E:/mir5-freeze/mir564-286e70a3-r03` at their original paths. The immutable evidence indexes rely on those locations. Their respective SHA-256 prefixes are `3E0ED84A`, `28E7D937` and `1ED308D6`. Preserve the published 5.0.63 comparator (`C40BCC15`), every distinct earlier archive and all receipts.

After byte and hash comparison, the verified handoff replaced the other 15 ZIPs for Factorio 0.6 through 1.1 and both checksum files previously held in r03. Resolve those names and shared provisional files through the handoff receipt. The r03 inventory and the two modern ZIPs above remain at the paths used by the evidence indexes.

The controlled trial and its preparation used 3,739,648 allocated bytes on Linux `/home` and 86,638,592 on `/mnt/files` before cleanup. These totals include the previously prepared inputs and empty roots. Cleanup released both allocations. The controlled archive occupies 1,310,720 bytes including its directory on `/mnt/files`. The consumed Windows launcher was retired after its archived SHA-256 matched, reclaiming 4,165 logical bytes on C. The existing handoff documents, original saves, published local delivery and adverse records remain intact.

The supplemental runs and publication used the existing checkouts. The [delivery record](../progress.md#published-5064-maintenance-release) identifies the receipt digests. Reclaimed space was measured after archive verification and public delivery.

| Volume | Closeout |
| --- | --- |
| Linux `/home` | Retired controls, staging and temporary verifier files recovered 14,876,672 bytes. The installed 2.1.28 headless engine occupies 312,213,504 bytes and dispatcher records occupy 290,816. The checkout retained the promoted Git objects. |
| Linux `/mnt/files` | Removing runs recovered 48,365,568 bytes. Retiring 19 verified private downloads recovered another 13,762,560 bytes. The temporary 62,999,124-byte engine download was retired after installation. The retained supplemental evidence and draft metadata occupy 10,092,544 bytes including directories. |
| Windows C | The delivery added 12,223,904 logical bytes. The promotion and download records added 88,458. All 21 files of the prior 5.0.63 delivery still matched their receipt. |
| Windows E | The original freeze remains intact. Automatic command policy blocked removal of the eight original public receipt files at `E:/mir5-freeze/mir564-public-readback-r01`. Their 82,746 logical bytes match the copies in the primary checkout. |
