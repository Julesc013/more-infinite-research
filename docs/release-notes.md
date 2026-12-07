---
title: "MIR 5.0.51 release notes"
status: current
applies_to: "MIR 5.0.51 GitHub release"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-07
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-551-release-notes
---

This update fixes a worker cargo completion crash caused by an accidentally enabled internal debit and gives legacy recipe productivity saves clearer local recovery instructions.

- Factorio 2.0/2.1: when a previously paid internal worker cargo debit is re-enabled before a later ordinary research completion, MIR restores its hidden disabled state without changing earned cargo, research levels, paid work or queues.
- Factorio 2.0: affected legacy recipe-productivity upgrades still require the original historical research values. The error points directly to the local save-preparation procedure; the original save stays on your machine and no GitHub account is required.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.51/docs/support.md)
