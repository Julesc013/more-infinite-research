---
title: "MIR 5.0.67 release notes"
status: current
applies_to: "MIR 5.0.67 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2027-01-02
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-567-release-notes
---

MIR 5.0.67 continues tin and zinc plate productivity past level three and adds infinite productivity for four Bob's Electronics products in supported Bob and Angel games.

## Changes since 5.0.66

- In the full Bob and Angel setups, finish level three and unlock utility science to research level four. Both casting methods keep earning the bonus. Existing levels count.
- In the narrower BobTech and Angel Smelting Space Age setup, tin continues with space science.
- The Wooden board, Basic circuit board, Multi-layer circuit board and Advanced processing unit have configurable infinite productivity from level one. The supported combinations include Factorio 2.0 Space Age and Factorio 2.1 Base and Space Age.
- Tin and zinc stop at the last useful level with fractional bonuses on Factorio 2.1. Fixed a startup crash in full Bob and Angel Base games with an imported zero recipe ceiling. Check the Research Library for the effective limit of an imported ceiling.
- On Factorio 2.0, material research now gives at least +1% per level. A setting of +53% gives the full +53%, and very high settings no longer prevent startup.
- The Research Library settings now show the live price and paid work for the relevant stage of multi-stage research. Platinum has a fallback name if the other mod supplies no translation.
- Research Library clicks follow the displayed technology when the research list changes. Angel startup recognizes equivalent recipe flags and explicitly enabled native research.

## Upgrading

Keep a backup and update MIR with your existing mods and startup settings. Set the maximum level to zero for no player limit. Research stops when no recipe can benefit further. The support guide describes [tin and zinc](https://github.com/Julesc013/more-infinite-research/blob/v5.0.67/docs/support.md#tin-and-zinc-with-bob-and-angel) and [board productivity](https://github.com/Julesc013/more-infinite-research/blob/v5.0.67/docs/support.md#board-productivity-with-bob-and-angel).

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.67/CHANGELOG.md) · [Supported editions and installation](https://github.com/Julesc013/more-infinite-research/blob/v5.0.67/docs/support.md#mir5-editions)
