---
title: "Current F200 fixed-provider owned-credit round trip"
status: prepared-fixture
audience: developer
---

# Current F200 four-provider round trip

This is a new disposable world on exact published `5.0.20058`, Factorio `2.0.77`, all four official mods and the pinned F200 passive observer. It does not inherit or reconstruct a MIR4 save. Reuse the usual guarded native fixture runner with the normal source→protected successive save path and two immutable cold loads per phase.

Each phase archive has the same fixture identity `mir-fixture-f200-current-fixed-provider-roundtrip`. Copy `control.lua`, `phase.lua`, `data-facts.lua` and the three members of the selected role directory into that archive's root; no historical fixture is edited. Profiles must select the exact four-provider closure (all four official mods, plus the observer `0.1.0`) except at `removed`. Use CaseName `f200-current-fixed-provider-roundtrip`.

| Role | Fixture version | Preference | Providers | Actual new labs |
| --- | --- | --- | --- | --- |
| `preferred` | 0.1.0 | MIR | all four | MIR bioflux, full breeding |
| `foreign` | 0.2.0 | foreign | all four | partial MIR breeding, foreign bioflux, foreign fish |
| `removed` | 0.3.0 | foreign | absent | none |
| `readded` | 0.4.0 | foreign | all four unchanged | none |

The four providers are `plates-n-circuit-productivity` 0.0.2, `Science_packs_productivity` 0.0.1, `bioflux-productivity` 0.1.0 and `fish-productivity` 1.0.0. All phases independently preflight exact original research terms/effects before fixture-only one-unit/one-second lab acceleration. Actual labs finish the named research; the progress fractions on independent work are explicitly seeded, not represented as physical payment.

The native result marker includes complete retained queue and detached work frames, exact measured bonus baseline/values, signed breeding credits, both MIR rows, separately pre-disabled retained MIR row on an independent force, all five observed lab payments (whole-item inputs and remaining counts, not fabricated full-pack debits for partially drained packs), and the actual native provider-only rows and queue. Relative to the native pre-lab baseline, the preferred/foreign/removed/readded phases respectively expect bioflux and fish increments 0.1/0.2/0.1/0.1, egg increments 0.1/0.2/0.2/0.2, and signed positive/negative next levels 1:1/2:1/1:2/2:1. Provider-only rows disappear natively and must return as unearned rows; their old queue and flags are observations, not reconstruction authority. The independent MIR disabled sentinel never becomes available. Only the initial two stages earn new research.

The prepared fixture is not itself a native verdict. Preserve originals, read back exact input/profile/engine/observer/fixture hashes and every stage witness/cold frame, and distinguish this current round trip from the earlier historical and preference-only tests.
