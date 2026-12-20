---
title: "Inserter research payment through a price change"
status: prepared
applies_to: "MIR 5.0.63 and 5.0.64 maintenance"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-21
supersedes: []
superseded_by: []
---

# Inserter research payment through a price change

For the unchanged-price 5.0.63 → 5.0.64 check, project `control.lua`, `data-final-fixes.lua` and the matching `5064-f200.json` or `5064-f210.json` as `info.json`. Use this same projection for both phases of the native fixture chain, with Base alone, the exact MIR edition and the fixture. The actor version selects the required old and new distributions. Both the first configuration observation and the settled result must preserve terms and paid work. Factorio 2.0 uses science tools and requires zero remaining stacks after paying the exact bill. Factorio 2.1 also checks durability held by the lab. For the original 0.4.0 byte-for-byte control use the [5.0.63 fixture](https://github.com/Julesc013/more-infinite-research/tree/v5.0.63/tests/fixtures/maintenance-inserter-native).

Project the three actor files into a fixture source directory and use it for both the `mir-fixture-maintenance-inserter-native` 0.4.0 ZIP and the runner's `FixtureSources`. For the stock test, copy the paid 0.3.0 profiles, replace their actor version and archive hashes, and retain the exact Factorio 2.1.23 binary, Base, MIR 5.0.21062 source archive, MIR 5.0.21063 successor archive and active-mods observer. Select `Defaults` and the generic case `maintenance-inserter-native` in `tools/Invoke-NativeFixture.ps1`. Both legs use the same new actor. The older 0.3.0 completed save belongs to its own 12-unit active-only case.

The source earns 1,008 ordinary laboratory units toward the stock 914,488-unit level 8 on the player force. Its follower is Stone Wall. Another force pays 12 ordinary units and then parks the inserter research through the native queue setter. The actor records the exact progress, preserved queue, native price and bonuses, and reconciles supplied packs against inventory and stored durability on both forces. Freeze both labs before saving.

Copy the completed source through the runner's protected input path and pin its SHA-256. The successor logs both the configuration callback and the settled frame four ticks later. At the inherited price of 900, the 1,008 units either remain available as active paid work or justify one completed level plus 108 remaining units. The 12 parked units stay parked. The result compares native bonuses, levels, prices, pack quantities, flags and queue order. If a check fails, keep the `[MIR_INSERTER_PAYMENT]` observations and the original save. Those records distinguish changes in the native queue and effects from a difference in accounted payment. Each passing leg must still save and pass both cold reads.

To exercise explicitly retained old values, use the same source and destination setting values from the following document as an input to `tools/write_mod_settings_dat.py --engine 2.1.23 --startup-json <input> --output <new-mod-settings.dat>`. Use an admitted settings-file profile and pin the generated file's SHA-256. The generic runner's current case allowlist requires a bounded local admission for that settings-file arm. The actor records whether it actually observes the old settings, formula and native price. An observed old value under `Defaults` belongs to the defaults run and supplies no evidence that the player explicitly selected it.

```json
{
  "mir-cost-base-inserter-capacity-bonus": 200,
  "mir-cost-growth-inserter-capacity-bonus": 3.333333333333
}
```

This covers the stock Base profile with level-8 active and parked research on two forces. Space Age package and compatibility outcomes use their own profiles.
