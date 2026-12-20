---
title: "MIR 5.0.63 release notes"
status: current
applies_to: "MIR 5.0.63 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-20
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-563-release-notes
---

MIR 5.0.63 fixes crashes with modded science packs and PyBlock. It also restores the worker robot cargo limit on affected older saves.

## Changes since 5.0.62

- **Weapon research.** Changing the order of the same science packs no longer interrupts an upgrade or a technology effect reset. This includes resets triggered by Plutonium Energy. If MIR cannot verify an earlier weapon bonus, it skips that correction and tells you in the migration report.
- **Pyanodons and PyBlock.** MIR now reads the installed technologies’ costs and science pack quantities when extending six research lines. This fixes the braking force error at startup with PyBlock 3.3.1 on Factorio 2.1.
- **Worker robot cargo.** Older saves that keep the original cargo technology can finish research they already paid for. The configured limit applies to later levels.

## Upgrading on Factorio 2.0 and 2.1

Back up your world, update MIR and open the save normally. If a warning appears, select **View changes** or keep playing and read the report later in Research Library Help or with `/mir-migration-report`. [Upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#first-upgrade)

**Inserter capacity still uses the previous price by default.** Lowering it during an upgrade can erase paid progress. On a new stock Factorio 2.1 world, you can set the level-1 cost coefficient and exponential multiplier to `0` for a level 8 price of about 900 research units. [Settings and precautions for existing saves](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#inserter-capacity-prices)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/CHANGELOG.md) · [Supported editions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#mir5-editions)
