---
title: "MIR 5.0.60 release notes"
status: current
applies_to: "MIR 5.0.60 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-12
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-560-release-notes
---

MIR 5.0.60 fixes a startup conflict with Factorio+ and other mods that extend native research chains, preserving the original research instead of replacing it.

## Changes since 5.0.59

- Factorio 1.0, 1.1, 2.0 and 2.1: continue valid research chains for braking force, inserter capacity, laser and weapon shooting speed, laboratory research speed, and robot cargo from the correct native successor.
- Fix the duplicate weapon shooting speed level 7 startup error with Factorio+. The support guide lists tested versions and limitations.
- Keep dedicated weapon speed options when another mod's research is hidden, has a hidden direct prerequisite, or has effects that cancel out.
- On an existing save, use the support guide's administrator command if an eligible dedicated weapon option remains disabled for your force.
- Preserve supported earned and paid research, foreign ownership and research settings. The administrator preparation command protects later changes to the mod selection; unsupported invested or unknown research is refused rather than guessed.
- Compatibility-only dependencies are hidden and optional; only the matching Base version is required.

## Upgrade and installation

Back up your save and keep the original mod versions and startup settings. Upgrade MIR alone before changing other installed mods. If you later add or remove a mod that extends native research, follow the [prepared upgrade procedure](https://github.com/Julesc013/more-infinite-research/blob/v5.0.60/docs/support.md#changing-mod-extended-native-research). Do not bypass a preservation refusal.

| Factorio | Minimum |
| --- | --- |
| 2.1 | 2.1.23 |
| 2.0 | 2.0.77 |
| 1.1 / 1.0 | 1.1.110 / 1.0.0 |
| 0.17 / 0.16 / 0.15 / 0.14 / 0.13 | 0.17.79 / 0.16.51 / 0.15.40 / 0.14.23 / 0.13.20 |

Older editions have reduced capabilities. Separate GitHub-only historical builds remain experimental or best-effort; see the [edition details](https://github.com/Julesc013/more-infinite-research/blob/v5.0.60/docs/support.md#mir5-editions).

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.60/CHANGELOG.md) · [Support and upgrades](https://github.com/Julesc013/more-infinite-research/blob/v5.0.60/docs/support.md) · [Mod Portal](https://mods.factorio.com/mod/more-infinite-research)
