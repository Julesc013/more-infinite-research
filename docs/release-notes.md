---
title: "MIR 5.0.58 release notes"
status: current
applies_to: "MIR 5.0.58 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-08
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-558-release-notes
---

**MIR 5.0.58 is the first stable MIR 5 release.** This summary covers the changes since the previous stable release, MIR 4.7.3, including the MIR 5 beta series. The gameplay code is the same as in 5.0.57.

## Research and settings

- Reworked research generation around Factorio's native technologies and effects, retaining supported research names, progression and configurable costs.
- Expanded and corrected research for production, science packs, logistics, robots, combat, character bonuses and supported Space Age content. Science requirements account for the selected technology and available labs.
- Configure individual research families, caps, cost growth and research time. Optional settings adjust supported native productivity, module, recycling and other limits.

## Research Library

On Factorio 2.0 and 2.1, open the Library to search research, inspect costs and science packs, check availability and prerequisites, view the native queue, and review settings.

- Personal filters and views, retained selection and scroll position, localized search, and layouts that adapt to the window size.
- Export full or compact settings profiles and a local diagnostic report. Nothing uploads automatically. Attach Factorio's log separately when reporting a load or crash issue.

## Compatibility

- Updated integrations for supported Bob's, Angel's, Krastorio 2, Space Exploration, Pyanodons, ATAN and other configurations.
- Restored missing Bob's and Angel's research and corrected Extended Angels replacement recipes. Bob's Technology Space Age science research keeps the original paid terms when its science-pack requirements change.
- Corrected supported worker-cargo, recipe-productivity and research-cap transitions, including selected provider removal, return and force-merge cases. Electronic Locomotives braking research continues from its existing levels.
- Mod combinations and upgrade histories have specific tested scopes. See the [support and upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/docs/support.md).

## Existing saves

MIR preserves earned effects, levels, active and parked work, paid research terms, and queue order on the documented upgrade routes. Some older saves need a local preparation step or an intermediate MIR release while their original mods and settings are still available. If history cannot be established safely, MIR reports the problem and retains the recovery route.

1. Back up the save, mod archives and startup settings.
2. Choose the ZIP for your current Factorio version. Follow the [first-upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/docs/support.md#first-upgrade), including any preparation needed before updating.
3. Update MIR on a copy with the same engine, other mods and startup settings. Check your research and bonuses, save under a new name, and reload it. Make any engine or other mod changes separately.

Some original reporter saves and mod selections remain unavailable for verification. See the [known support limits](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/docs/support.md#support-limits).

## Performance

| Tested Bob/Angel profile | Reduction in MIR-added startup time vs MIR 4.7.3 |
| --- | ---: |
| Factorio 2.0 | **86.5%** |
| Factorio 2.1 | **92.8%** |

Each comparison used 38 launches and a no-MIR baseline. The percentages describe MIR's added startup time in those profiles. The qualified 5.0.57 gameplay code is unchanged in 5.0.58. Library timing and retained-memory, Foundation III, and all 16 selected active-runtime checks also passed. [Factorio 2.0 results](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7499748840) · [Factorio 2.1 results](https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7501037037)

## Downloads

| Factorio | Minimum | Edition |
| --- | --- | --- |
| 2.1 | 2.1.23 | Research, Library and supported Space Age content |
| 2.0 | 2.0.77 | Research and Library |
| 1.1 / 1.0 | 1.1.110 / 1.0.0 | Historical direct-effect research |
| 0.17 / 0.16 / 0.15 / 0.14 / 0.13 | 0.17.79 / 0.16.51 / 0.15.40 / 0.14.23 / 0.13.20 | Historical direct-effect research |

Older editions have reduced capabilities. Factorio 0.18 is experimental, and the GitHub-only 0.6–0.12 packages are best-effort, finite data-only builds. See the [edition details](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/docs/support.md#mir5-editions) before choosing an archive.

## For modders and contributors

- The documented MIR API 1.0 subset supports finite data-stage technology declarations on modern targets and read-only runtime research queries on supported targets. The broader formula-priced infinite-family interface remains planned.
- All 50 included locale directories cover the current English keys. The shared source, SDK, tests and contribution guides are available in the repository.

[Complete version-by-version changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/CHANGELOG.md) · [Support and upgrades](https://github.com/Julesc013/more-infinite-research/blob/v5.0.58/docs/support.md) · [Mod Portal](https://mods.factorio.com/mod/more-infinite-research)
