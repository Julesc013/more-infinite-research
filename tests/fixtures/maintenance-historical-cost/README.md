---
title: "Historical finite cost and display order"
status: current
applies_to: "MIR 5.0.64 historical fixture"
audience: developer
doc_type: reference
owner: mir-maintainers
last_reviewed: 2026-12-21
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-5064-historical-cost-fixture
---

# Historical finite cost and display order

Select the exact Base and MIR archives for one historical edition together with the fixture `mir-fixture-historical-cost` depending on that exact MIR version. Package the two data-stage files and a `mir-historical-price-mode.lua` returning one string. Version 0.1.0 uses `numeric` for 0.13 and 0.14 or `fixed` for the later engines. Version 0.1.1 uses `inherited` and includes the settings update on the separate 0.17 run. Keep this input out of player packages.

The fixture changes only the finite inserter cost and a separate storage display order before MIR emits its continuations. The final data stage checks original and generated terms independently. Require the selected versions in the actual log and a CRC-verified new save. Keep unmodified Base and MIR startup as a separate control. The [host tests](../../test_historical_continuations.py) also exercise altered rewards and missing or invalid inputs.

The [5.0.64 results](../../../docs/implementation/mir5064-maintenance.md#historical-compatibility) cover the seven supported historical engines, with a separate inherited-price control on 0.17.79.
