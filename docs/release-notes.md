---
title: "MIR 5.0.32 beta release notes"
status: current
applies_to: "MIR 5.0.32 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-11-29
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-532-release-notes
---

This beta fixes a save-load error when Ferrum is restored after a force was reset or merged while Ferrum was absent.

- The surviving force keeps its robot cargo bonus, paid research and queue when Ferrum returns. An intentionally reset force starts with clean worker research.
- MIR checks supported worker-storage migration records against the installed release before applying them.
- If you intentionally reset a force with Ferrum absent before this update, keep the original save. Load a copy with Ferrum still absent and repeat the intended reset before restoring Ferrum.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.32/docs/support.md)
