---
title: "Maintenance science order and effects reset"
status: current
applies_to: "MIR 5.0.63 native regression fixture"
audience: maintainer-and-contributor
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-19
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5063-science-fixture-operation
---

# Maintenance science order and effects reset

Run the generic `tools/Invoke-NativeFixture.ps1` with `-CaseName maintenance-science-native` and the exact packaged members in `-FixtureSources`. The governed archive library needs `mir-fixture-maintenance-science-native_0.5.0.zip` and one pinned MIR package. Use the Factorio 2.1.23 executable with Base, Elevated Rails, Quality, Recycler and Space Age 2.1.23, or an independently pinned later 2.1 engine with its synchronized official archives. Use default settings so this actor can select the eight-unit price, growth 1 and increment 0 through the gun stream's `ips-` settings while retaining its native 60-second unit time. The runtime observes that time as 3,600 ticks.

Add optional `science-tab` 1.13.0 and `PlutoniumEnergy` 1.9.2 together and independently. The primary save comparison starts with a completed fixture on published 5.0.21059 or 5.0.21062, with neither optional mod. Replay the identical sealed save with the old MIR archive, then the candidate. Pass its path and SHA-256 as `-InputSavePath` and `-ExpectedInputSaveSha256`. Separate output roots preserve the adverse old load. Select the same actor version on every leg. An already-present optional profile can also run from a fresh world.

The fixture logs the authored and native ordered science lists, named quantities, private and public prices, four holder flags and levels, effects and both forces' bonus totals. It reads the live inserter capacity level 8 price, effects and startup base and growth settings. It grants only the gun row's direct prerequisites. An ordinary completion in the accelerated laboratory must spend the exact selected bill using native research items. The two forces receive explicit synchronous `reset_technology_effects()` calls after the completed research. When Plutonium Energy is selected, the fixture also counts reset events reported by the time its own configuration callback runs. Inspect each run's native log for any MIR migration warning. Factorio isolates each mod's persistent storage, so the actor observes native facts through the game API and leaves MIR's own report to its log or client interface.

To force an independent order change, add the [permutation fixture](../maintenance-science-permutation/info.json) only in the successor profile. It rearranges the named public packs after MIR has defined its holders and changes test-only item display order. The saved and runtime amounts, costs, effects and paid levels must still match. The observer requires a different first pack in this arm, so a passing save without a real native order change cannot satisfy it.

The standard `[MIR5_NATIVE_FIXTURE]` results use stages `initial` and `reload`. The generic runner checks two fresh-process reads of the completed save and verifies the original bytes. This actor exercises full public electric and Tesla research with private bookkeeping, one fresh or successive paid level, two forces and empty settled queues. It leaves partial provider retirement, archived private credits, active or parked paid queues, graphical regrouping and the original reporter save to separate runs.
