---
title: "PyBlock maintenance gameplay witness"
status: current
applies_to: "Factorio 2.1.23 private MIR 5.0.63 qualification"
audience: maintainer-and-contributor
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-19
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5063-pyblock-native-fixture
---

# PyBlock maintenance gameplay

Use `tools/Invoke-NativeFixture.ps1 -CaseName maintenance-pyblock-native` with the exact tested F210 engine, factorio-line 2.1 archive library, private fixture projection and pinned candidate ZIP. Start from the same complete mod selection as the successful PyBlock foreign-only baseline, adding MIR and this fixture. Select the fixture's default settings. The small price and time overrides apply only to gameplay. A separate capture of the exact candidate without this actor establishes the shipped default prices and formulas.

The fixture uses the existing Py lab's inputs and accelerates a private copy. It grants only the six continuations' direct native prerequisites and records them separately from the paid subjects. It completes one level of each continuation through the native research queue with two research units per level, exact science bills and no lab productivity. Factorio must emit an ordinary completion, each expected force modifier must advance by its exact amount and the other observed modifiers must stay at their preceding values.

The independent foreign-only observation for PyBlock 3.3.1 established the adjacent finite prices, final 600-second units and the pack amounts in `expectations.lua`. In that engine observation, each terminal used 20 military packs. The separate decoded cache example and host perturbation use 30. The fixture checks 34 breeding effects on their actual recipe prototypes, verifies the presence of the original arqad and later xeno recipients, and checks that the five unrelated cultivation recipes are excluded.

The actor logs the normal runner `initial` and `reload` JSON witnesses and requests the standard completed save. Two new engine processes must observe the six advanced levels, identical force effects and pack contracts, and an empty queue. This scenario covers a fresh world and actual research payments. Existing PyBlock saves, upgrades and exact recovery have separate qualification requirements.
