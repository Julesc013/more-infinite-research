---
title: "MIR 5.0.45 beta release notes"
status: current
applies_to: "MIR 5.0.45 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-05
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-545-release-notes
---

This beta strengthens research preservation when transferring worker robot cargo and prepared recipe work, resuming parked research, and switching competing productivity research.

- Factorio 2.0 and 2.1: verify every retained queue level as well as research progress when restoring worker cargo and prepared recipe work, including unrelated later or displaced research.
- Factorio 2.0: only newly retire competing productivity research when its lack of paid work and queue investment is known; preserve existing restoration rights.
- If an earlier beta stopped while loading, retry from your protected original save. Existing legacy preparation requirements still apply.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.45/docs/support.md)
