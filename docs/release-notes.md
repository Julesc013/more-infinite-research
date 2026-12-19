---
title: "MIR 5.0.63 release notes"
status: current
applies_to: "MIR 5.0.63 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-20
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-563-release-notes
---

MIR 5.0.63 fixes research compatibility with modded science and PyBlock and checks the cargo research cap on older saves that keep the public technology.

## Changes since 5.0.62

- Factorio 2.0 and 2.1. Reordered science packs and technology effect resets can be handled during an upgrade. The migration report identifies weapon research corrections that MIR skipped because the old terms were uncertain.
- Factorio 2.0 and 2.1. Pyanodons continuations accept the installed research chain's prices and science pack quantities. Inherited costs follow the installed chain. This includes PyBlock 3.3.1 on Factorio 2.1.
- Older saves that keep the verified public worker robot cargo technology can still finish already paid work. MIR applies the configured cap to later levels.

## Upgrade and installation

Update MIR and open your world normally. Keep a separate original and save the updated world under a new name if you want to be able to return to it. You can read migration details in Research Library Help or with `/mir-migration-report`. [Upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#first-upgrade)

The default inserter-capacity price is preserved to protect existing paid work. The support guide explains how to use the inherited price on a new world or after finishing affected paid research. [Inserter capacity prices](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#inserter-capacity-prices)

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/CHANGELOG.md) · [Supported editions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.63/docs/support.md#mir5-editions)
