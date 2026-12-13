---
title: "MIR 5.0.62 release notes"
status: current
applies_to: "MIR 5.0.62 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-14
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-562-release-notes
---

MIR 5.0.62 lets you open a world and keep playing when some older research history cannot be verified.

## Changes since 5.0.61

- MIR keeps the research it observes and skips historical adjustments it cannot verify. A dismissible warning describes the affected research. Read the details in Research Library Help or with `/mir-migration-report`.
- Exact recovery is also available for MIR 4.7.20002 on Factorio 2.0.77 with Space Exploration 0.7.57. It can start from the original save or resume from a verified 5.0.20051 preparation with its helper and receipt.
- Base-game saves can still carry verified 5.0.59 research from Factorio 2.1.23 to 2.1.25 when their research terms match.

## Upgrade and installation

Update MIR and open the world normally. If you want a recoverable original, keep it separately and save the updated world under a new name. If you choose exact recovery, use the original save and its matching mod versions. Keep its helper while it carries unfinished or parked work. [Upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/docs/support.md#first-upgrade) · [Optional Space Exploration recovery](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/docs/support.md#updating-a-space-exploration-save-using-local-preparation)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/CHANGELOG.md) · [Supported editions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/docs/support.md#mir5-editions)
