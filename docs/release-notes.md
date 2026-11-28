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

This beta fixes an early Base-only save upgrade and includes improvements to research queues, worker cargo upgrades and the Research Library.

- A Base-only MIR 5.0.0 save moving from Factorio 2.1.23 to 2.1.24 keeps its earned productivity and unfinished research when startup settings stay the same.
- Legacy module-credit research stays unavailable after changing mods or updating Factorio on Base 2.0 and 2.1.
- Lowering a research cap keeps progress already made on the capped technology and preserves the order of the remaining queue.
- Worker cargo transfers check the full research queue. Upgrade refusals identify the failed check, and Factorio help lists the recovery commands.
- With Krastorio 2 Spaced Out on Factorio 2.1, MIR checks every force before transferring Imersite research after a mod change.
- Startup dropdowns show their descriptions again. Research keeps its scroll position when you search Settings in the Research Library. Mining drill research explains that it improves manufacturing productivity.

[Supported editions and upgrade instructions](https://github.com/Julesc013/more-infinite-research/blob/v5.0.29/docs/support.md)

In the Factorio 2.1.24 imported-save test, both players could search for research and export their own full settings profiles. The English client's profile applied on startup and survived a cold reload with research and queue state intact. Saved Library views after a host restart and comparative performance measurements remain under test.
