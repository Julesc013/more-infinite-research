---
title: "Current F210 Ultimate Research Queue coexistence"
status: prepared-fixture
audience: developer
---

# Current URQ coexistence

This disposable Base-only fixture uses Factorio 2.1.24, MIR 5.0.21058, UltimateResearchQueue2 2.1.3 and flib 0.17.2. Archive only the three mod files in a root named `mir-fixture-current-urq-coexistence_0.2.0`; use CaseName `f210-current-urq-coexistence`, `mir5-native-complete.zip` and two independent cold loads. Bind actual dependencies and engine in the governed profile, with the canonical independent active-mods observer 0.1.0 as a test-only read-only roster witness; no other providers.

The data control checks the independent default gear facts, then accelerates only the ordinary MIR gear laboratory cost and time. Initiate native research using `LuaForce.add_research`, observe one head through native research and upstream's public read-only `urq.get_queue` query, pay one actual level with physical lab inputs, let both queues retire it, then start another level and freeze actual partial laboratory progress. Observe the paid .1 gear bonus, active head and native partial work, and a separately seeded stock Base reward and disabled-progress sentinel. The native and URQ queue observations, payment receipt and unrelated foreign state must match both cold loads. Remaining packs are whole-item counts, not claimed full pack deductions.

No upstream private-state writes, invented URQ queue operations, GUI, queue disabling, extension API or presentation claim. Upstream's old native queue disabling helper is a no-op for 2.x. The single-head coexistence observation does not qualify multiple URQ rows or any queue-hosted MIR feature. A prepared fixture is not a native verdict.
