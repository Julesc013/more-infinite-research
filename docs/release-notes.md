---
title: "MIR 5.0.47 beta release notes"
status: current
applies_to: "MIR 5.0.47 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-06
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-547-release-notes
---

This beta extends the protected Space Age worker cargo upgrade route to Factorio 2.1.23 and corrects scripted worker research completion.

- Factorio 2.0/2.1: fix the crash when Sandbox grants current worker cargo research by script.
- Factorio 2.1: prepare affected MIR 4.7 Space Age saves under their original mod selection, then upgrade a separate copy with the same engine. The process preserves authenticated earned and unfinished research.
- If a direct upgrade reports an unverified add-on predecessor, restore the untouched original and follow the [Space Age worker upgrade guide](https://github.com/Julesc013/more-infinite-research/blob/v5.0.47/docs/support.md#preparing-a-mir-47-space-age-worker-save). Do not discard the helper while transferred research remains outstanding.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.47/docs/support.md)
