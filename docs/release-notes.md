---
title: "MIR 5.0.31 beta release notes"
status: current
applies_to: "MIR 5.0.31 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-11-29
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-531-release-notes
---

This beta restores Lab manufacturing research in eligible Factorio 2.1 opt-in setups and preserves paid research on older save upgrades.

- MIR now recognizes the required science packs when Factorio 2.1 defines them as items. The Lab research still requires a productivity-enabled recipe with a guaranteed lab result.
- When carrying over paid recipe research from a supported older Factorio 2.0 or 2.1 save, MIR checks the installed edition and keeps its checks on research cost and queue order.
- On Factorio 2.0.77 with Space Exploration 0.7.57, preparing a verified MIR 4.7.2 save preserves its earned recipe bonuses and the research terms for unfinished work. [Save preparation](https://github.com/Julesc013/more-infinite-research/blob/v5.0.31/docs/support.md#preparing-a-space-exploration-save)
- On Factorio 2.1.23, eligible MIR 4.7.3 saves keep paid Lab research with unchanged mods and settings when no force has completed, queued or started repeating Worker Robot Cargo Size research.
- The startup setting help now identifies Factorio 2.0 and 2.1 as the editions with the Lab manufacturing opt-in.
- Choose the ZIP for your Factorio version. Keep an untouched original save, and preserve your mod selection and startup settings when retrying an upgrade.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.31/docs/support.md)
