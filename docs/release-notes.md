---
title: "MIR 5.0.64 release notes"
status: current
applies_to: "MIR 5.0.64 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-22
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-564-release-notes
---

MIR 5.0.64 fixes rounding errors in new settings exports. On Factorio 2.0 and 2.1, the Research Library now estimates how many research units your force has already earned toward a level. Default research prices are unchanged.

## Changes since 5.0.63

- **Profile exports on Factorio 2.0 and 2.1.** Full and compact exports now preserve numbers that could previously round to a different value. If you still have the original settings, export them again. MIR cannot recover precision already lost in an older export.
- **Research Library on Factorio 2.0 and 2.1.** Open **Settings → Research settings** and select a research line. When one visible technology matches, you can see its price, science packs and estimated active or saved work for your force. Hover over a displayed setting to see its source, startup value and default.
- **Profile imports.** A valid imported value takes priority, including zero or false. Compact exports omit settings equal to MIR defaults. Omitted fields keep their values on the receiving installation.
- **Factorio 0.13 through 1.1.** Compatible mods can change the display order or cost of earlier finite research without blocking startup.

## Upgrading

Back up your save and update normally. Before changing prices, check each affected force for partially paid research, including work saved after switching topics. On Factorio 2.0 and 2.1, select **Refresh observations** in Research settings. Finish the level or keep its cost settings. Lowering the price can erase paid progress. [Research prices and settings](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/docs/support.md#inserter-capacity-prices)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/CHANGELOG.md) · [Supported editions and installation](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/docs/support.md#mir5-editions)
