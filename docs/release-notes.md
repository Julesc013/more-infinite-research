---
title: "MIR 5.0.36 beta release notes"
status: current
applies_to: "MIR 5.0.36 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-03
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-536-release-notes
---

This beta fixes Ferrum worker cargo recovery after an earlier force merge.

- On Factorio 2.0 and 2.1, MIR clears obsolete records from a destroyed source force during preparation and removal. The receiving force keeps its cargo bonus, paid progress and research queue when Ferrum returns.
- On Factorio 2.1, prepared removal can proceed when the engine re-enables a retired research holder with no unfinished work.
- Start on a copy with Ferrum still installed and follow the preparation steps before removing it.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.36/docs/support.md)
