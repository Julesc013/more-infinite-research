---
title: "MIR 5.0.33 beta release notes"
status: current
applies_to: "MIR 5.0.33 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-02
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-533-release-notes
---

This beta preserves paid research in more upgrades and reduces repeated work in the Research Library.

- Prepared Space Exploration upgrades on Factorio 2.0.77 retain original recipe prices, earned effects and unfinished work, including repeated levels and parked progress. The update fixes a crash when resetting a force with unfinished prepared recipe research.
- Prepared Space Age upgrades retain paid Worker Robot Cargo Size research on Factorio 2.1.24 and when moving to 2.1.25 with the matching official mods. Worker cargo transfers preserve queue order through a force merge. The prepared bridge from Factorio 1.1.110 to 2.0.77 also carries paid cargo research.
- The supported Space Age upgrade from MIR 4.7.21003 accepts unchanged Alien Biomes Graphics 0.8.0 on Factorio 2.1.25. The supported standalone Elevated Rails upgrade on Factorio 2.1.24 accepts saves with no paid, unfinished or queued worker cargo research in the affected series.
- The supported MIR 3.1.9 upgrade on Factorio 2.1 preserves paid assembler productivity research.
- With Electronic Locomotives on Factorio 2.1, MIR keeps braking levels 8–11 and continues from level 12. The 4.1.0 checks used the author's source build. Keep the same braking provider when updating an existing save.
- The Research Library keeps the selected family when its choices stay the same and does less repeated work when filtering research.

For MIR 4.7.20002 saves with Space Exploration 0.7.57, run the [5.0.33 upgrade command](https://github.com/Julesc013/more-infinite-research/blob/v5.0.33/docs/support.md#updating-a-prepared-space-exploration-save-to-5033) on the original save before opening it in this beta. The command captures the old research, creates an upgraded copy and checks two reloads. Direct loads without the old history stop with `MIR-CREDIT-HISTORY`. Keep the helper installed until all transferred levels using it have finished, including parked work. The controlled upgrade checks used Linux. Stable performance qualification remains in progress.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.33/docs/support.md)
