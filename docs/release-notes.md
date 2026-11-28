---
title: "MIR 5.0.29 beta release notes"
status: current
applies_to: "MIR 5.0.29 GitHub prerelease"
audience: player
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-11-29
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-529-release-notes
---

This beta preserves imported Base research across the Factorio 2.1.24 upgrade and improves research queue handling, worker cargo upgrades and the Research Library.

- On supported Base-only upgrades, MIR preserves the paid research and earned productivity carried forward from older saves.
- The hidden technologies that hold older module productivity credits stay disabled during upgrades.
- Saved worker cargo ownership remains readable across compatible MIR5 minor versions.

- Lowering a research cap keeps the progress you already made on the capped technology. MIR checks that the remaining research queue keeps its order.
- Worker cargo transfers require a complete native research queue. Older upgrade refusals include the specific check that failed. Factorio help lists the worker cargo recovery commands.
- On Factorio 2.1 with Krastorio 2 Spaced Out, MIR checks every force before transferring Imersite research after a mod change.
- Upgrade diagnostics list full mod names and versions up to the report limit and count any omitted mods.
- Startup dropdown options include their descriptions again. Revised descriptions use English where translations are pending.
- Searching Settings in the Research Library keeps your scroll position in Research.
- The mining drill research description clarifies that it increases manufacturing productivity. Placed drills follow Mining productivity and their own rules.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.29/docs/support.md)

This is a GitHub beta. Research Library restart and personal-view coverage and matched timing and retained-memory measurements are pending.
