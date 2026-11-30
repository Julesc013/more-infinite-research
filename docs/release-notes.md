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

This beta fixes save upgrade refusals with Elevated Rails and Alien Biomes Graphics and improves preservation of queued research during worker cargo recovery.

- On Factorio 2.1.24, MIR 3.1.9 saves with unchanged standalone Elevated Rails, Recipe Tweaker 0.2.2 and glib 0.2.3 keep their assembler productivity and paid research. This route requires that no force has started or queued repeating worker cargo research.
- On Factorio 2.1.24, the verified MIR 4.7.3 upgrade keeps earned Lab productivity and paid Lab research with unchanged standalone Elevated Rails and Recipe Tweaker. This route requires that no force has started repeating worker cargo research.
- The MIR 4.7.3 Space Age upgrade from Factorio 2.1.24 to 2.1.25 admits unchanged Alien Biomes Graphics 0.8.0 and keeps paid worker cargo research on the supported mod selection.
- MIR verifies queue order, active progress and parked work before clearing the saved recovery record. Legacy cargo preparation rechecks each force before recording the transfer.
- When a removed provider returns, MIR checks the archived worker cargo before changing each force, including forces reset while the provider was absent.
- The prepared worker upgrade from Factorio 1.1 to 2.0 uses the same MIR edition and version checks at both ends.
- If a recovery command stops after native changes begin, reload the protected original save before retrying.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.33/docs/support.md)
