---
title: "MIR 5.0.35 beta release notes"
status: current
applies_to: "MIR 5.0.35 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-03
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-535-release-notes
---

This beta fixes worker cargo recovery after a force reset or merge.

- When a returned research provider has work waiting on a prerequisite, resetting the affected force or merging it into another force clears the obsolete record. Research and queues on the other forces are preserved.
- If a save already reports pending provider research from a reset or merged force, use a protected copy saved before that action and update MIR before repeating it.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.35/docs/support.md)
