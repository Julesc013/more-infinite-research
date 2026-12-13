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

MIR 5.0.62 adds a local recovery command for MIR 4.7.20002 saves using Space Exploration 0.7.57 on Factorio 2.0.77.

## Changes since 5.0.61

- The command reads research under your saved mod versions and settings, then verifies each required upgrade until it produces a separate 5.0.20062 save. It can also resume from an exact prepared 5.0.20051 save with its helper and receipt.
- When MIR cannot establish an old native research route, the error identifies the failing check and points to the applicable recovery steps.
- Keep the Base-only upgrade from MIR 5.0.59 on Factorio 2.1.23 to 2.1.25 available when the original native research terms match.

## Upgrade and installation

If the older Space Exploration save still reports a native research history error, start the command with the untouched save and its matching original mod ZIPs. Keep the generated helper installed while it carries transferred research, including parked work. Follow the [local upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/docs/support.md#updating-a-space-exploration-save-using-local-preparation).

[Changelog](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/CHANGELOG.md) · [Supported editions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.62/docs/support.md#mir5-editions)
