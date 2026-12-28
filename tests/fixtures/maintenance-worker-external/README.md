---
title: "Paid external worker storage fixture"
status: current
applies_to: "MIR 5.0.65 worker admission"
audience: developer
doc_type: test-fixture
owner: mir-maintainers
last_reviewed: 2026-12-28
source_of_truth_for: []
---

# Paid external worker storage fixture

Project `info.json`, `data-updates.lua` and `control.lua` into the private fixture archive. For Factorio 2.0, project `info-f200.json` as `info.json`. Keep the same fixture archive across all arms on each engine. Bind versions and hashes in the governed profile and execution record.

Use `tools/Invoke-NativeFixture.ps1 -CaseName maintenance-worker-external` with the projected fixture and active-mods observer. Start with Base and the fixture, `-MIRAbsent`, and no input save. Protect and hash the resulting `mir5-native-complete.zip`. Use that exact save and hash as the input to separate published and candidate MIR runs. Add only the selected MIR archive. Installation checks record the first observation in the fixture's configuration callback and the settled frame four ticks later. The runner opens the completed save twice with independent processes.

The fixture pays external level four in an ordinary accelerated lab. After its ordinary completion, the player force has seven units active at level five, followed by stone wall and steel processing. Another force has five units parked at level four, with the same two followers queued. The initial level costs 12 units and the next costs 24. Each unit uses one automation and two logistic packs. The candidate must retain the complete paid frame and allow the lab to finish the remaining 17 units exactly once. The fixture checks native cargo, creator, terms, queues and paid science. It reports each absent MIR owner or debit and requires each present one to be MIR-created, hidden, disabled and unresearched at level four, with zero active, parked or queued work and no research-finished event. The existing cargo and payment checks independently verify the external reward. Both labs are disabled before each save and stay disabled on cold load.

The fixture introduces a synthetic provider using the actual Base prerequisite. The packs go directly into the test labs. After each paid endpoint, a separate physical check uses one normal Base logistic robot, one roboport, one passive provider and one requester. The fixture supplies port energy and inserts the robot and iron plates only during labelled setup. It observes one full six-item load on the provider-only source and one full eight-item load after the candidate pays level five. Each flight must show the same loaded robot at two distinct positions, then delivery and docking. The source's six plates remain in the requester during the successive eight-plate delivery. Native research and both frozen labs are checked during the flights. Cold loads verify the settled delivered inventories and robot and research frames.

Use actor 0.2.1 from source creation through both MIR arms. Its provider data is byte-identical to 0.2.0. A separate fixture-only read of a protected 0.2.0 save can check observer continuity. The installation witness adds MIR alone to the paid 0.2.1 source. This fixture covers the representative provider and does not establish results for third-party installations or player interaction.
