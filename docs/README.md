---
title: "MIR documentation"
status: current
applies_to: "MIR development"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-08
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-replacement-readme-guide
---

# MIR documentation

This is the current MIR5 implementation and qualification documentation for the canonical dev tree. Authored research, the Generator, settings, migrations, scripted effects, Library and API are implemented in the [player-source tree](../source/README.md). The [progress record](progress.md) names the first stable release, its applicable evidence and remaining work.

| Need | Read |
|---|---|
| Continue the agreed MIR5 programme | [Next work](todo.md), [complete design and work packages](implementation/mir5-completion-plan.md), and [roadmap](roadmap.md) |
| Understand the whole lifecycle visually | [Architecture explainer](architecture.md) and [offline atlas](diagrams/index.html) |
| Editable/rendered diagrams | [Diagram index](diagrams/README.md) |
| Why this design and what was changed | [Design summary](design.md) |
| Implement a bounded change | [Development](development.md) |
| Read or maintain the complete release history | [Changelog](../CHANGELOG.md) and [formatting workflow](development.md#changelog-ownership-and-formatting) |
| Use the implemented candidate integration | [API guide](api.md) and [SDK](../sdk/README.md) |
| Understand support and safe upgrades | [Support](support.md) |
| Find normative requirements | [Specification index](../spec/README.md) |

Historical evidence is read selectively by pinned source/fixture reference. The [pre-refresh README](https://github.com/Julesc013/more-infinite-research/blob/c11f7dec6d1aa79f3a5766dcf30f355bb80ae77f/README.md) preserves the MIR3/MIR4 release descriptions, browser and upgrade baselines, old generator, integrations, file map, validation commands and diagnostics. The [MIR 4.7.3 release](https://github.com/Julesc013/more-infinite-research/releases/tag/v4.7.3) is the preceding stable release. Historical commands and architectures describe their original versions. One current contract governs each responsibility, and source/qualification gaps remain explicit.
