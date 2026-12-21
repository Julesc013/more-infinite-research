---
title: "MIR 5.0.64 release notes"
status: current
applies_to: "MIR 5.0.64 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-21
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-564-release-notes
---

MIR 5.0.64 preserves precise settings in new profile exports and helps you check paid research before changing its cost. Existing research prices keep their defaults.

## Changes since 5.0.63

- **Factorio 2.0 and 2.1.** Full and compact exports preserve custom numbers that could previously round to a different value. If you still have the original settings, export them again. MIR cannot restore precision already lost in an older string.
- **Research Library.** In **Settings → Research settings**, select a research line to see the current price, science packs and active or saved work for your force when a single technology matches. Hover over the displayed value to see its source, startup value and declared default.
- **Profile imports.** A valid imported value takes priority for that setting on your installation. Compact exports omit values equal to MIR defaults. Omitted fields keep the receiving values.
- **Factorio 0.13 through 1.1.** Compatible mods can reorder earlier research or adjust its finite cost without blocking startup.

## Upgrading

Back up your save and update normally. Before changing costs, use **Refresh observations** on each affected force. Finish any partially paid level or keep its current terms. Lowering the price can erase paid progress. [Research prices and settings](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/docs/support.md#inserter-capacity-prices)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/CHANGELOG.md) · [Supported editions and installation](https://github.com/Julesc013/more-infinite-research/blob/v5.0.64/docs/support.md#mir5-editions)
