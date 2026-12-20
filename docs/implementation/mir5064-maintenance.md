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

## Balance and compatibility decisions

| Question | Decision and evidence |
| --- | --- |
| Should a continuation inherit new defaults? | Retain all six curves. The 18 single-family trials across 2.0 and 2.1 Base and Space Age changed 27, 20 and 32 of 48 constructed compact cases per selection for coefficient, growth and both respectively. All 48 corresponding full cases in each group stayed equal. These counts describe sensitivity to omitted fields. They cannot predict how many players would be affected. |
| Should inserters start at 900 or about 1,202? | Keep 914,488 at stock level 8. The [native trial at 900](mir5063-maintenance.md#cost-audit) lost 1,008 paid units. A first price above that single payment cannot establish that every larger payment survives. Neither proposed curve qualifies for automatic adoption. |
| Should braking and weapon speed use the last increment or lasers use a live ratio? | Earlier steps alone cannot establish the intended next research bill. Preserve existing inheritance and custom combinations. Keep research speed and worker storage unchanged as well. |
| Should cargo and productivity get discounts? | At stock settings the first three landing pad levels total 111,000,000 units at 240 seconds per unit and unloading distance totals 1,300,000 at 120 seconds. The ordinary 8,000 doubling curve totals 56,000 against 7,125 for a native 1,500 curve growing by 1.5. Pack sets, limits and benefits differ. Only the [declared settings and formula comparison](research-costs.md#compare-the-rules) are established here. Changing a default can also change which native formula wins. Keep the prices and defer global adoption and conflict resolution to 5.1. |

## Save safety

The only applicable origin was 5.0.63. The four independent legs in `mir564-routine-matrix-r01` used 1.0.0, 1.1.110, 2.0.77 and 2.1.25. Each paid for a level, carried about 4.0167 units of the next 16-unit level across the upgrade, read it back before further lab work and completed that level. The controls checked science accounting, queued braking, earned mining speed, settings and separate fixture-seeded foreign state. All eight stages passed two cold reloads. Direct library controls were restored. Packet SHA-256 `5BC45F80C00D33AFD50863467A882A9D1249FDD091902BB53312F5A740051DD6` produced matching owner and dispatcher result SHA-256 `5268FBC1E5611B7975C83BAD732AB0414BE006A40A6A91D62BDDE0C305E0E88A`. Retain only the two modern legs for the revised packages.

The [two-force payment fixture](../../tests/fixtures/maintenance-inserter-native/README.md) passed on 2.0.77 and 2.1.23 Base. The laboratory spent the exact science bill under 5.0.63. At configuration entry, settlement and two cold reloads under 5.0.64 the active force retained 1,008 units and the second force retained 12 parked units outside the queue. Both kept the 914,488 price, level 8, existing bonuses, queued work and original startup terms. No free completion occurred. The 2.0 fixture counted tool stacks and the 2.1 fixture accounted for remaining science capacity. Both stages on both engines passed two reloads. Packet `mir564-paid-inserter-r01` SHA-256 `231B3697B4B4F502AFF905B554078DFE589B52AF3CB44CF34D3A2C97653D6912` produced matching owner and dispatcher SHA-256 `64B5B02349E0586E8D39E2C1B81041697B11B8D1EB22B84016C2AD4A80A7CB7E`.
