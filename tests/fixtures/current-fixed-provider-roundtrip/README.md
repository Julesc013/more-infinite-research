---
title: "Current F200 fixed-provider owned-credit round trip"
status: prepared-fixture
audience: developer
---

# Current F200 four-provider round trip

The current versioned input is a new disposable world on exact private `5.0.20059`, Factorio `2.0.77`, all four official mods and the pinned F200 passive observer. The candidate F200 ZIP SHA-256 is `7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B`, source `a54cf4ae8c6cf59f20b76ff87110fdff40deeaeb`, player tree `361e2ab77f0ee20071f4ac0e9e9c9dfd2b3deee4`; this is not a published .59 release. It does not inherit or reconstruct a MIR4 or an earlier fixture save. Reuse the usual guarded native fixture runner with the normal source→protected successive save path and two immutable cold loads per phase.

The prior actual published `5.0.20058` chain retains fixture versions 0.1.0–0.4.0 at exact Git source `3d0aa6de8da47b4240a1d243842b249ab0be7722` and the [original native receipt](../../../spec/evidence/competing-owned-provider-roundtrip-5058-native-chain.json). Those archives, profiles, saves, role selectors, and results remain immutable. The newly selected current .59 route has new versions and must earn its own native results.

Each phase archive has the same fixture identity `mir-fixture-f200-current-fixed-provider-roundtrip`. Copy `control.lua`, `phase.lua`, `data-facts.lua` and the three members of the selected role directory into that archive's root; no historical fixture is edited. Profiles must select the exact four-provider closure (all four official mods, plus the observer `0.1.0`) except at `removed`. Use CaseName `f200-current-fixed-provider-roundtrip`.

| Role | Fixture version | Preference | Providers | Actual new labs |
| --- | --- | --- | --- | --- |
| `preferred` | 0.5.0 | MIR | all four | MIR bioflux, full breeding |
| `foreign` | 0.6.0 | foreign | all four | partial MIR breeding, foreign bioflux, foreign fish |
| `removed` | 0.7.0 | foreign | absent | none |
| `readded` | 0.8.0 | foreign | all four unchanged | none |

Use the four exact `tests/profiles/current-fixed-provider-roundtrip-{preferred,foreign,removed,readded}-f200-2077.json` selections. Each pins the engine, candidate archive, passive observer and applicable unchanged provider ZIPs. Bind the actual newly composed six-member fixture archive hash and each immediate predecessor's protected completed save hash before admission. Do not reuse historical fixture archive names or hashes for these new roles.

The four providers are `plates-n-circuit-productivity` 0.0.2, `Science_packs_productivity` 0.0.1, `bioflux-productivity` 0.1.0 and `fish-productivity` 1.0.0. All phases independently preflight exact original research terms/effects before fixture-only one-unit/one-second lab acceleration. Actual labs finish the named research; the progress fractions on independent work are explicitly seeded, not represented as physical payment.

The native result marker includes complete retained queue and detached work frames, exact measured bonus baseline/values, signed breeding credits, both MIR rows, separately pre-disabled retained MIR row on an independent force, all five observed lab payments (whole-item inputs and remaining counts, not fabricated full-pack debits for partially drained packs), and the actual native provider-only rows and queue. Relative to the native pre-lab baseline, the preferred/foreign/removed/readded phases respectively expect bioflux and fish increments 0.1/0.2/0.1/0.1, egg increments 0.1/0.2/0.2/0.2, and signed positive/negative next levels 1:1/2:1/1:2/2:1. Provider-only rows disappear natively and must return as unearned rows; their old queue and flags are observations, not reconstruction authority. The independent MIR disabled sentinel never becomes available. Only the initial two stages earn new research.

The prepared fixture is not itself a native verdict. Preserve originals, read back exact input/profile/engine/observer/fixture hashes and every stage witness/cold frame, and distinguish this current round trip from the earlier historical and preference-only tests.
