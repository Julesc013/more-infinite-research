---
title: "MIR 5.0.48 beta release notes"
status: current
applies_to: "MIR 5.0.48 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-06
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-548-release-notes
---

This beta makes Research Library exports easier to use and improves safe handling of affected Space Age and worker cargo research transitions.

- Factorio 2.0/2.1: automatically reveal the copyable result of settings and diagnostics exports. The exported data is unchanged.
- Factorio 2.0.77: safely prepare affected saves for Space Age removal and re-addition when the disappearing fixed-credit research is entirely uninvested. If removal reports `MIR-FIXED-CREDIT`, restore the untouched original and follow the [Space Age removal guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.48/docs/support.md#removing-space-age-from-a-mir5-save). Invested or unknown histories remain refused.
- Factorio 2.0/2.1: validate the complete saved worker cargo provider record before resuming research, protecting unrelated technologies from an invalid restoration record.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.48/docs/support.md)
