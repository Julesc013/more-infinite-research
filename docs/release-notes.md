---
title: "MIR 5.0.33 beta release notes"
status: current
applies_to: "MIR 5.0.33 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-11-30
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-533-release-notes
---

This beta checks that restoring parked worker cargo research also preserves unrelated research in the same force.

- MIR verifies queue order, active progress and parked work before clearing the saved recovery record. Legacy cargo preparation rechecks each force before recording the transfer.
- When a removed provider returns, MIR checks the archived worker cargo before changing each force, including forces reset while the provider was absent.
- The prepared worker upgrade from Factorio 1.1 to 2.0 uses the same MIR edition and version checks at both ends.
- If a recovery command stops after native changes begin, reload the protected original save before retrying.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.33/docs/support.md)
