---
title: "MIR 5.0.59 release notes"
status: current
applies_to: "MIR 5.0.59 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-09
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-559-release-notes
---

MIR 5.0.59 is the designated final planned stable release of the MIR 5.0 foundation. It focuses on safe continuation of already earned and paid research and clearer recovery guidance.

## Changes since 5.0.58

- Factorio 2.0 and 2.1: consolidate the signed research-credit checks without changing the rules for preserving earned bonuses, paid work or foreign-mod research.
- Factorio 2.0: give a more specific reason when a guarded Space Age removal cannot safely continue. The guard still refuses unknown or invested research that cannot be protected; do not bypass it.
- The supported upgrade paths include native research completion and cold reloads. Unsupported or unprovided mod configurations remain subject to the documented support limits.

## Upgrade and installation

Back up your save and keep the original mod versions and startup settings available. Choose the archive for your actual Factorio version. Existing MIR 5.0.58 users can upgrade within Factorio 1.0, 1.1, 2.0 and 2.1; the [support and upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.59/docs/support.md) describes tested historical and prepared transitions, including when to keep the original environment before removing mods.

| Factorio | Minimum |
| --- | --- |
| 2.1 | 2.1.23 |
| 2.0 | 2.0.77 |
| 1.1 / 1.0 | 1.1.110 / 1.0.0 |
| 0.17 / 0.16 / 0.15 / 0.14 / 0.13 | 0.17.79 / 0.16.51 / 0.15.40 / 0.14.23 / 0.13.20 |

Older editions have reduced capabilities. Separate GitHub-only historical builds remain experimental or best-effort; see the [edition details](https://github.com/Julesc013/more-infinite-research/blob/v5.0.59/docs/support.md#mir5-editions).

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.59/CHANGELOG.md) · [Support and upgrades](https://github.com/Julesc013/more-infinite-research/blob/v5.0.59/docs/support.md) · [Mod Portal](https://mods.factorio.com/mod/more-infinite-research)
