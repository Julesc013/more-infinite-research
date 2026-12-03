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

This beta fixes worker cargo research recovery after a force resets or merges.

- When a reset clears paid work or a merge destroys the source force, MIR clears that force's obsolete parked record so another preparation can proceed.
- The destination force keeps its earned cargo capacity, paid progress and research queue. Work on an untouched force remains available to resume.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.35/docs/support.md)
