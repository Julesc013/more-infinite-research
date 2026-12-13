---
title: "MIR 5.0.61 release notes"
status: current
applies_to: "MIR 5.0.61 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-13
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-561-release-notes
---

MIR 5.0.61 fixes a save-load refusal when a Base-only MIR 5.0.59 save moves from Factorio 2.1.23 to 2.1.25.

## Changes since 5.0.60

- Allow this Base-only save upgrade with the original startup settings. Previously earned and in-progress research stays with its existing owner.
- When an older save has no recorded native research history and the mod selection changed, the error now shows which versions changed and how to upgrade from a protected copy.

## Upgrade and installation

Keep a backup of your save with its original mod versions and startup settings. For other mod or engine changes, upgrade MIR on a copy under the original setup first, then apply the other changes separately. See the [support guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.61/docs/support.md#changing-mod-extended-native-research) for the supported preparation and recovery steps.

For the prepared Space Exploration 0.7.57 route on Factorio 2.0.77, update from 5.0.20051 through 5.0.20059 before installing 5.0.20061. Keep the preparation helper, the other mod versions and the recovered startup settings. [Staged upgrade instructions and scope](https://github.com/Julesc013/more-infinite-research/blob/v5.0.61/docs/support.md#updating-a-prepared-space-exploration-save-to-5061)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.61/CHANGELOG.md) · [Supported editions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.61/docs/support.md#mir5-editions)
