---
title: "Inserter research payment through a price change"
status: prepared
applies_to: "MIR 5.0.63 F210 maintenance"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-19
supersedes: []
superseded_by: []
---

# Inserter research payment through a price change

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
