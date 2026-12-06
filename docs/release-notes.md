---
title: "MIR 5.0.50 release notes"
status: current
applies_to: "MIR 5.0.50 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-07
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-550-release-notes
---

This update corrects a worker cargo research upgrade refusal when moving from MIR 4.7 and Factorio 2.1.24 to Factorio 2.1.26 with Space Age.

- Factorio 2.1: the admitted historical worker upgrade preserves the original research terms, earned cargo capacity, paid progress and queue when the supported official engine transition matches.
- Prepared Space Age upgrades can attempt a synchronized forward Factorio 2.1 patch only if the complete captured research state agrees with the loaded copy. Unknown or inconsistent history still stops with recovery guidance rather than resetting research.
- Keep the original save and matching mods/settings. For an unverified add-on history, use the local preparation instructions instead of removing the add-on or resetting research.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.50/docs/support.md)
