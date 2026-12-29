---
title: "MIR 5.0.65 release notes"
status: current
applies_to: "MIR 5.0.65 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-29
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-565-release-notes
---

MIR 5.0.65 fixes world-load failures involving worker robot cargo and train braking research on Factorio 2.0 and 2.1.

## Changes since 5.0.64

- Worlds can open when another mod supplies valid infinite worker robot cargo research beginning at level 2, 3 or 4. That mod keeps control of its research.
- MIR keeps paid cargo research and its queue when an eligible mod supplies infinite cargo level 4. After a force change, MIR keeps competing research paused on forces whose original cargo research it can verify. The upgrade report explains the hold.
- The prepared MIR 4.7.21003 Space Age upgrade preserves paid worker cargo research and the following queue.
- A compatible finite braking level named `braking-force-08` can lead to MIR’s level 9. The provider keeps its level 8.
- If a prepared worker cargo upgrade opens with an unexpected research owner, MIR holds the transfer. The Research Library reports the hold.

## Upgrading

Keep a backup of your save and its original mod selection. Update MIR with the same other mods and settings first. If the Research Library reports a held transfer, keep the prepared save and use the original configuration for recovery. [Help with research upgrades](https://github.com/Julesc013/more-infinite-research/blob/v5.0.65/docs/support.md)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.65/CHANGELOG.md) · [Supported editions and installation](https://github.com/Julesc013/more-infinite-research/blob/v5.0.65/docs/support.md#mir5-editions)
