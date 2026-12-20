---
title: "Research prices, defaults and upgrades"
status: proposed
applies_to: "MIR 5.0.63 evidence, possible 5.0.64 maintenance and 5.1 design"
audience: maintainer-and-contributor
doc_type: implementation-plan
owner: mir-maintainers
last_reviewed: 2026-12-20
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-research-price-study
---

# Research prices, defaults and upgrades

**Decision under review.** Preserve an existing owner’s valid price. When a finite series ends, carry an explicit expression across the boundary only if it remains valid there. For individually priced tiers, declare the economic rule per family and resolve it against the installed provider. Let a player compare that recommendation with their current prices before opting in. Keep the six released curves available. No player settings, formulas, effects or save data change in this study.

The [5.0.63 release](../progress.md#published-5063-maintenance-release) remains the baseline. This study supplies evidence and proposals to [WP-05 through WP-11 and WP-13](mir5-completion-plan.md#work-packages). [Settings](../../spec/settings.md), [construction](../../spec/generator.md) and [migration](../../spec/migrations.md) remain the current contracts.

## The six continuations

These are **fixed** prices in the observed finite tiers. The two modern stock profiles have the same counts here. A list of numbers has many possible continuations. For instance, the last two inserter prices support both an increase of 200 and a ratio of 1.5. Neither is a level 8 formula supplied by Wube.

| Family | Finite prices from level 1 | First MIR level N | Published B and G | First price | Seconds per unit, last → first | First pack types, Base / Space Age | Stock MIR reward per level |
| --- | --- | ---: | --- | ---: | --- | --- | --- |
| Braking force | 100, 200, 250, 350, 450, 550, 650 | 8 | 115 × 1.333333333333^(L−1) | 862 | 60 → 60 | 5 / 6 | +15% |
| Inserter capacity | 200, 250, 250, 250, 300, 400, 600 | 8 | 200 × 3.333333333333^(L−1) | 914,488 | 30 → 60 | 5 / 6 | +2 ordinary, +4 bulk |
| Laser shooting speed | 50, 100, 200, 200, 200, 350, 450 | 8 | 60 × 1.5^(L−1) | 1,025 | 60 → 120 | 5 / 6 | +50% |
| Research speed | 100, 200, 250, 500, 500, 500 | 7 | 60 × 1.5^(L−1) | 683 | 30 → 120 | 6 / 12 | +60% |
| Weapon shooting speed | 100, 200, 300, 400, 500, 600 | 7 | 60 × 1.5^(L−1) | 683 | 60 → 120 | 5 / 6 | +40% per authored category |
| Worker robot storage | 200, 300, 450 | 4 | 200 × 1.5^(L−1) | 675 | 60 → 60 | 5 / 6 | +1 item |

All six default to enabled, zero additive increment and no MIR cap. Price figures in the study are rounded for display. The continuation builder rounds the coefficients to six significant digits before constructing its expression. Keep native rounding, technology price multipliers, pack quantities, quality, lab speed and productivity separate from the nominal formula. A research unit is one complete set of the listed ingredients. Capacity and throughput are different measures.

### Compare the rules

Let P be the last finite count, Q the preceding count and n = L − N. Each cell gives the first price and the price five levels later. These mathematical comparisons keep packs, time and effects constant within each row. The benefit column prices the first reward in proportion to the final stock tier’s primary increment, then grows by 1.4× for illustration. A multi-effect modded technology can lack a meaningful common benefit ratio.

| Family | Released | Flat P | Repeat difference P−Q | Repeat ratio P/Q | Benefit parity then 1.4× |
| --- | ---: | ---: | ---: | ---: | ---: |
| Braking | 862 → 3,630 | 650 → 650 | 750 → 1,250 | 768 → 1,771 | 650 → 3,496 |
| Inserters | 914,488 → 376,330,769 | 600 → 600 | 800 → 1,800 | 900 → 6,834 | 1,200 → 6,454 |
| Laser | 1,025 → 7,785 | 450 → 450 | 550 → 1,050 | 579 → 2,033 | 450 → 2,420 |
| Research | 683 → 5,190 | 500 → 500 | 500 → 500 | 500 → 500 | 500 → 2,689 |
| Weapon | 683 → 5,190 | 600 → 600 | 700 → 1,200 | 720 → 1,792 | 600 → 3,227 |
| Worker cargo | 675 → 5,126 | 450 → 450 | 600 → 1,350 | 675 → 5,126 | 450 → 2,420 |

**Recommended first experiments.** Keep worker cargo’s geometric progression. Compare the last-increase rule for braking and weapon speed with their existing prices. Both have several consecutive +100 steps. Test the laser ratio against the existing price because its earlier intervals vary. Research speed has a plateau and adds expensive packs. Keep its current growing curve as the control against flat pricing. For inserters, trial the existing inherited 900 × 1.5ⁿ first and the reward-based 1,200 × 1.4ⁿ second. Test each as an explicit choice. None of these numbers is a universal price for an overhaul.

| Inserter option | L8 | L9 | L10 | L13 | L18 | Sum L8–18 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Released | 914,488 | 3,048,291 | 10,160,961 | 376,330,769 | 154,867,854,726 | 221,239,495,358 |
| Flat final price | 600 | 600 | 600 | 600 | 600 | 6,600 |
| Continue +200 | 800 | 1,000 | 1,200 | 1,800 | 2,800 | 19,800 |
| Continue ×1.5 | 900 | 1,350 | 2,025 | 6,834 | 51,899 | 153,896 |
| Same start, slower ×1.4 | 900 | 1,260 | 1,764 | 4,840 | 26,033 | 88,865 |
| Double the prior reward, then ×1.4 | 1,200 | 1,680 | 2,352 | 6,454 | 34,711 | 118,487 |
| Premium ×1.5 | 2,400 | 3,600 | 5,400 | 18,225 | 138,396 | 410,388 |

The 900 option needs 25% fewer units per extra item than level 7, yet requires 50% more unmodified lab time per extra item. At 1,200 the science sets per item match and the lab time per item doubles. Space Age adds agricultural science. The 1,200 option overtakes the 900 option in affordability by level 13. A 2,400 start charges twice as many sets per item as level 7. Require gameplay evidence to justify that premium. Compare direct insertion, chest and belt transfers and circuit thresholds at equal settings. Extra hand capacity alone cannot predict throughput.

For the observed PyBlock 1,600 → 3,600 boundary, the last difference yields 5,600 and the last ratio yields 8,100. Blindly repeating 2.25× would reach about 467,087 by level 13. Choosing a starting price and setting later growth are separate decisions. Constant and declining pairs, a one-point history and an invalid denominator need a declared fallback. Keep the published configuration when no admissible recommendation exists. Never infer a new price from an unrelated family.

## What 5.0.63 actually resolves

1. [Modern settings](../../source/research/settings.lua) join [117 ordinary declarations](../../source/research/historical_settings.lua) and [six continuations](../../source/compatibility/modern_catalogue.lua) on 2.1. Each has seven settings. Add 27 other options and one import string for 889 prototypes. Factorio 2.0 omits both 2.1 cargo families. **Declared, visible, enabled and emitted are distinct.**
2. For a registered key, a valid imported value for an available startup setting wins over the startup value, which otherwise falls back to its declaration. Literal false and zero survive. A profile supplies values for those same keys. The current resolver compares the value with the declared default. An explicit choice equal to the default cannot be distinguished by that comparison.
3. Ordinary `ips-*` fields give B, D, G, seconds, reward, maximum and enabled state. The price is `(B + D × (L−1)) × G^(L−1)`. Zero time falls back to the ordinary definition unless the selected owner has its own inheritance contract. Effects use the family’s units. A setting called `effect_percent` can mean items.
4. For `mir-*` continuations, zero growth means `max(1,P/Q)`. Zero base means `P/G^(N−2)`. Zero time inherits predecessor time independently. After six-digit coefficient formatting, the [cost builder](../../source/research/cost.lua) emits `(A + D × n) × G^n`, with `A = B × G^(N−1)`. D starts at the continuation. A provider that shifts N can change A dramatically with positive B and G. With both zeros, A is approximately P × G. A zero maximum means no MIR limit. The [player instructions](../support.md#inserter-capacity-prices) cover these controls.
5. For five [Space Age owners](../../source/compatibility/modern_catalogue/space_age.lua) the native price survives by default. Changing **any** cost member selects the entire effective MIR cost tuple after admission. A growth-only edit can switch the first price from 1,500 to 8,000. Time and effect are independent. The [bounded classifier](../../source/compatibility/native_owner_cost.lua) only runs when needed. An unsupported requested transformation can withhold the owner patch. Keep this distinction from a new MIR identity. Worker **speed** has a separate cap control, while worker **storage** is one of the six extensions.
6. The engine’s [map price multiplier](https://lua-api.factorio.com/latest/types/DifficultySettings.html#technology_price_multiplier) is separate and can be [ignored by a prototype](https://lua-api.factorio.com/latest/prototypes/TechnologyPrototype.html#ignore_tech_cost_multiplier). No general MIR global price multiplier or cascading custom family preset was found in this modern settings path. A requirement for global scaling does not prove a delivered MIR slider. Do not apply the engine multiplier again.

### Ordinary declaration inventory

The following is a grouped 5.0.63 snapshot of all 117 Factorio 2.1 ordinary setting families. Names omit `research_`. All are enabled and have D = 0 in the declarations. Effect is the raw setting, before per-effect scaling. Each ordinary generated chain starts at 1 unless a separate provider stage applies. A zero cap means unlimited by that setting. The [report below](#reproduce-the-inventory) identifies dormant settings and native owners.

| Families | B | G | Seconds | Effect | Cap | Keys |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 54 | 8000 | 2 | 60 | 10 | 0 | `advanced_circuit`, `artificial_soil`, `bacteria_cultivation`, `batteries`, `belts`, `bioflux`, `breeding`, `bullets`, `capture_robot_rockets`, `carbon`, `carbon_fiber`, `character_reach`, `concrete`, `copper`, `copper_cable`, `electric_energy`, `electric_engine`, `electronic_circuit`, `engine`, `explosives`, `flying_robot_frame`, `gears`, `grenades`, `heavy_ammo`, `holmium`, `ice`, `inserters`, `iron`, `iron_sticks`, `landfill`, `lithium`, `low_density_structure`, `lubricant_productivity`, `modules`, `molten_metals`, `nutrients`, `oil_cracking_productivity`, `oil_processing_productivity`, `plastic`, `platform`, `processing_unit`, `quantum_processor`, `rails`, `rocket_fuel`, `rockets`, `steel`, `sulfur`, `sulfuric_acid_productivity`, `supercapacitor`, `superconductor`, `thruster_fuel_productivity`, `thruster_oxidizer_productivity`, `tungsten`, `walls` |
| 39 | 200 | 2 | 30 | 2 | 0 | `material_aluminium`, `material_black_paving`, `material_brass`, `material_bronze`, `material_cobalt_steel`, `material_copper_tungsten`, `material_glass`, `material_glycerol`, `material_gold`, `material_gunmetal`, `material_hydrochloric_acid`, `material_hydrofluoric_acid`, `material_invar`, `material_lead`, `material_nickel`, `material_nitinol`, `material_nitric_acid`, `material_platinum`, `material_py_acid_gas`, `material_py_earth_flower_sample`, `material_py_earth_generic_sample`, `material_py_earth_jute_sample`, `material_py_earth_palmtree_sample`, `material_py_earth_potato_sample`, `material_py_earth_shroom_sample`, `material_py_earth_sunflower_sample`, `material_py_earth_tropical_tree_sample`, `material_py_earth_venus_fly_sample`, `material_py_glycerol`, `material_py_log`, `material_py_treated_wood`, `material_py_wood`, `material_rare_metals`, `material_silicon`, `material_silver`, `material_tin`, `material_titanium`, `material_white_paving`, `material_zinc` |
| 5 | 8000 | 2 | 60 | 5 | 0 | `air_scrubbing_clean_filter`, `armor_components`, `character_crafting_speed`, `character_mining_speed`, `character_walking_speed` |
| 4 | 60 | 1.5 | 60 | 10 | 0 | `cannon_shooting_speed`, `electric_shooting_speed`, `flamethrower_shooting_speed`, `rocket_shooting_speed` |
| 2 | 8000 | 2 | 60 | 2 | 0 | `auto_assembling_machine`, `auto_lab` |
| 2 | 8000 | 2 | 60 | 20 | 0 | `furnace`, `mining_drill` |
| 2 | 200 | 2 | 30 | 2 | 3 | `material_imersite`, `material_ric_coke` |
| 1 | 40000 | 1.5 | 90 | 1 | 0 | `agricultural_growth_speed` |
| 1 | 8000 | 2 | 90 | 5 | 0 | `ash_separation` |
| 1 | 100000 | 3 | 120 | 10 | 0 | `cargo_bay_unloading_distance` |
| 1 | 1000000 | 10 | 240 | 1 | 0 | `cargo_landing_pad_count` |
| 1 | 8000 | 1.1 | 60 | 1 | 0 | `inventory_capacity` |
| 1 | 1000 | 1.2 | 120 | 10 | 0 | `lab_productivity` |
| 1 | 8000 | 1.2 | 60 | 10 | 0 | `robot_battery` |
| 1 | 8000 | 2 | 120 | 10 | 0 | `science_pack_productivity` |
| 1 | 50000 | 1.5 | 120 | 1 | 0 | `spoilage_preservation` |

The 2.1 Base declaration selection has 48 generated level-1 rows, six continuations and 69 other settings families. Space Age selects 65 generated level-1 rows, six continuations and five existing owners, leaving 47 other families. The five retained hidden counterparts in the Space Age capture have empty effects. Exclude them from playable counts. The 2.0 selections have 48 and 63 generated level-1 rows respectively. The counts describe these stock selections only.

Review the two Space Age cargo controls separately. Landing pads begin at 1,000,000 and grow tenfold per level at 240 seconds per unit. Unloading distance starts at 100,000 and triples at 120 seconds. Measure the value of an additional landing pad and unloading reach, the effective limits and the intended megabase stage before discounting them. Check the common 8,000 × 2ⁿ productivity group against the 1,500 × 1.5ⁿ native productivity group using actual recipes, productivity limits and science sets. A high price alone is insufficient evidence of a defect.

### Existing infinite formulas

The two retained worlds contain nine and 23 visible existing infinite rows respectively. The rows below group equal formulas. They give examples of the shapes an owner may supply, including linear, exponential and offset exponential. They confer no permission to alter unselected technologies.

| Family | Base start and formula | Space Age start and formula |
| --- | --- | --- |
| Physical projectile damage, stronger explosives, refined flammables, laser weapons damage | 7 · 1000 × 2^(L−7) | Same |
| Artillery range | 1 · 1000 × 2^L | 1 · 1000 × 2^(L−1) |
| Artillery speed | 1 · 1000 + 1000 × 3^(L−1) | 1 · 1000 × 2^(L−1) |
| Follower robot count | 5 · 1000 × (L−4) | Same |
| Mining productivity | 4 · 2500 × (L−3) | 3 · 1000 × (L−2) |
| Worker robot speed | 6 · 1000 × 2^(L−6) | 7 · 1000 × 2^(L−6) |
| Artillery damage, railgun speed and damage | Absent | 1 · 1000 × 2^(L−1) |
| Electric weapons damage | Absent | 4 · 1000 × 2^(L−3) |
| Health | Absent | 1 · 50 × 2^L |
| Asteroid productivity and the five bound native owners (processing unit, steel plate, low-density structure, plastic bar, rocket fuel) | Absent as these native owners | 1 · 1000 × 1.5^L |
| Research productivity | Absent | 1 · 1000 × 1.2^L |
| Scrap recycling productivity | Absent | 1 · 500 × 1.5^L |
| Rocket part productivity | Absent | 1 · 2000 × 1.5^L |

Do not rebase an inherited expression merely because the successor starts later. Worker robot speed shows why. The unchanged formula costs 1,000 at level 6 and 2,000 at level 7. Base artillery speed has ratios 2, 2.5, 2.8 over its first four prices. A constant multiplier cannot represent it exactly.

### Earlier engines and special stages

| Target or provider | Representation to preserve |
| --- | --- |
| 0.6–0.12 | [Fixed finite declarations](../../source/adapters/early/definitions.lua) emit separate counts using 400 + 200n, 500 + 250n or 600 + 300n. See each target’s named families and finite lengths. No configurable infinite research. |
| 0.13–0.14 | Seven direct numeric rows and two fixed extensions. Inserter capacity 8 costs 914,489 and worker storage 4 costs 675. No extension price knobs. |
| 0.15–0.16 | Nine then ten direct formula rows. Braking, inserter, research and storage extensions. The historical settings surface also declares controls for absent extensions. |
| 0.17 | Eleven direct rows and five extensions including weapon. |
| 0.18, 1.0, 1.1 | Eleven direct rows and all six extensions. Laser turret speed 8 becomes laser shooting speed 8 at 1.1. Preserve the historical formula wrapper, explicit identities, numeric types and target admission. 0.18 remains experimental. |
| Material stages and K2SO Imersite | Follow the [material constructor](../../source/research/material_stages.lua) and [Imersite stage](../../source/research/modern.lua). Where selected, the first three levels use ordinary costs, level 4 anchors at (B + 3D) × G³ and subsequent levels add B. Preserve each formatter’s precision and the actual finite limits. K2SO overrides the ordinary Imersite cap of 3 to 0. |
| Other providers | [Live boundaries](../../source/compatibility/native_continuations.lua) may move the start, change units, packs, effects or select an existing owner. Keep provider-specific admission and real science routes. The [finite API](../../source/api/v1/data.lua) and recovery-only price holders have different contracts. Exclude them from global rebalance. |

## Proposed 5.1 design

### One price decision per selected family

Use the existing declarations, settings resolver and cost constructor. No new solver, expression language, per-mod exception registry or separate migration framework is needed.

1. **Observe ownership first.** Reuse the [numbered chain reader](../../source/compatibility/native_continuation_chain.lua) and existing provider bindings. Share the selected prefix index across participating families. Observe a finite range at its last two actual levels with the engine evaluator when available. Never walk a million possible levels, infer ownership from spelling alone or overwrite an existing infinite owner. Use the provider’s real economic boundary and separate effect, price, pack and prerequisite admission.
2. **Choose intent once.** Distinguish keep owner, continue a validated expression, extend fixed tiers, apply the MIR declaration and use an explicit custom curve. A global startup preset supplies policy for eligible families only. Retain target capability gates and individual declarations. A family override selects its strategy. An explicit custom group has a stated anchor, starting price and shape. Unspecified fields inherit from the selected strategy. A new profile records explicit fields even when equal to defaults. Legacy settings and MIRSET1 keep their published tuple and import semantics until the player explicitly converts.
3. **Build once.** Keep the source expression and absolute level when valid. For a new curve, make the first purchasable level N explicit. Derive local n = L−N once. Emit a numeric count or a single native expression through [research.cost](../../source/research/cost.lua). Preserve the historical formatter for legacy inputs and the distinction between counts and constant formulas. Keep the Generator’s finite preflight and one publication. Retire duplicate stage arithmetic only after differential parity tests identify every caller.
4. **Explain the result.** Use the actual published technology and existing Library detail view for owner, level, packs, seconds, current price and setting source. Compute optional preview samples only for a requested family. Distinguish a nominal price from the effective map price. Avoid new persistent per-tech catalogues and closed-view processing.
5. **Handle saved work separately.** Compare the previous owner, level, effects, pack identities and amounts, time, formula, map price policy, paid amount, queue and cap with the new terms. Preserve independent authenticated work. Warn about an unverifiable or unavailable repair and let the world open. No grants, deductions or ownership transfers based on a fitted curve. Keep worker cargo’s special recovery identities, one paid over-cap allowance and foreign disablement independent of ordinary pricing.

### Price shapes and analysis

Treat the formula as the primary value. Report next price, absolute change ΔC, ratio R, change in those values Δ²C and ΔR, cumulative science, lab seconds, each pack’s quantity and price per meaningful effect. At a stage break compare the previous real level with the new one. Avoid division by zero and flag incomparable rewards. The diagnostic should expose jumps without making an outlier a load failure.

| Family of equations | Price C(n) | When to use |
| --- | --- | --- |
| Constant | A | Preserve a legitimate fixed owner or an explicit flat choice. |
| Linear | A + Dn | Repeat an absolute increase. The ratio falls toward 1. |
| Exponential | A × G^n | Repeat a ratio. The absolute increase grows. |
| Current mixed | (A + Dn) × G^n | Preserve MIR’s existing scaled additive term. |
| Offset exponential | H + (A−H) × G^n | Preserve a constant outside the exponential, as in Base artillery speed. |
| Arithmetic change in increment | A + Dn + K n(n−1)/2 | First difference is D + Kn. Use only with a bounded, positive design. |
| Power | A × (1 + n/S)^p | Adjustable long-run growth, S > 0. |
| Logarithmic | A + D × log2(1 + n/S) | Diminishing additions where the target supports the expression. |
| Geometrically changing ratio | A × G^n × H^(n(n−1)/2) | Step ratio is G × H^n. Keep experimental because growth can become extreme or reverse. |
| Staged | Per-stage expression anchored at each actual start | Use known pack, effect or technology boundaries with a reviewed transition. |

For n ≥ 1, ΔC(n) = C(n) − C(n−1) and R(n) = C(n)/C(n−1). Take adjacent differences of both at n ≥ 2. The mixed model has R(n) = G × (A + Dn)/(A + D(n−1)). A general recurrence with arbitrarily varying multiplier and bias may lack a compact native expression. Prefer a known closed form or a small declared set of stages. Avoid iterating from level 1 in Lua and avoid fitting curves to two points. Keep valid opaque owner expressions unchanged even when MIR cannot classify them for editing.

The current [Factorio expression grammar](https://lua-api.factorio.com/latest/types/MathExpression.html) describes operations such as powers and log2. [TechnologyUnit](https://lua-api.factorio.com/latest/types/TechnologyUnit.html) and [LuaTechnology](https://lua-api.factorio.com/latest/classes/LuaTechnology.html#research_unit_count) describe the current engine. The 2.1.28 documentation exposes 64-bit counts. The [older audit](mir5063-maintenance.md#cost-audit) uses a 32-bit comparison. Treat that threshold as a warning. Actual failure levels require engine evidence. Do not widen the production guard on that evidence. Establish each supported engine’s syntax, precision, useful limits and actual rounding independently. Only ship shape constructors exercised by a real requirement. Preserve existing power and logarithmic expressions when safe without promising these as new controls.

### Which defaults apply

Factorio resolves [startup settings before prototypes](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html). Save-specific runtime code comes later. A shared prototype cannot automatically take a different price in each save, force or player context. [Runtime settings](https://lua-api.factorio.com/latest/classes/LuaSettings.html) are suitable for presentation and warnings within their scope.

| Situation | Proposed behaviour |
| --- | --- |
| New world | Offer the recommended economy during startup configuration. Keep the legacy-safe compatibility default while the same installation can open invested worlds. |
| MIR added to an existing world | Use the startup choice for new MIR research. Preserve installed native and foreign terms by default. A save without MIR can still contain paid native work or previously removed providers. |
| Normal update or reinstall | Keep existing choices and the published interpretation of old keys, including explicit custom values. Treat absent history as unknown. Do not automatically opt into repricing. |
| Reset one family or all | Distinguish clearing an individual override, restoring released legacy values, and choosing current recommendations. Preview old and proposed prices and affected owners before changing startup values. Keep the previous profile, check active and parked work on every force, and restart on a copy. An imported profile can still override a reset field. |
| Global and personal controls | Startup settings govern prototype economics. An optional global preset supplies a recommendation to eligible families. Preserve Factorio’s map price factor exactly once. Runtime-global settings can govern report policy. Per-player settings govern display and comparison only. |
| Another mod changes a chain | Read the live validated boundary. Keep a compatible infinite provider. For a recognized finite extension, use the new successor and selected rule. For missing, contradictory or unsupported evidence, isolate the affected operation and report it. No duplicate identities or guessed historical ownership. |

Offer an in-game explanation and read-only preview or export where feasible. Never suggest that an in-game reset changes startup prototypes immediately. Changing a profile may affect every world opened under it. Keep manual backup advice because of autosaves. For older saves that have no reliable paid record, a post-load runtime migration cannot guarantee recovery of a payment already discarded during prototype application.

## Delivery order and acceptance

**5.0.64 if warranted.** Use the diagnostic and player guide first. Explain level-1 coefficient versus first purchasable price, inherited zero versus fixed 1, the three-field native override, imported settings and parked work. Consider a localized tooltip or Library detail correction using existing controls, separately verified on affected clients. Correct an individual default only after proving safe paid upgrades. Keep IDs, startup default values, order, semantics, owner terms and the runtime unchanged for this study. Documentation and host tools alone consume no patch number.

**5.1 implementation.** First freeze the paid-work comparison in WP-05/06. Keep observations, arithmetic and ownership-specific writes separate. Next in WP-07/08 unify direct and continuation formatting where semantics match. Reuse the existing material and provider declarations and remove duplicate equivalent computations only after parity. Add explicit opt-in recommendations and versioned overrides. Then reuse the same constructor for an ordinary new family, another provider and the public companion in WP-11. WP-09 reports current terms. WP-10 and WP-13 measure performance and preserve independent oracles. Deprecate redundant internal fields after mapping readers, writers and rollback requirements. A future breaking default needs its own evidence and decision.

| Evidence | Smallest decisive tests |
| --- | --- |
| Formula and settings | Exact old strings, numeric types, first actual N, N+1, N+5, N+10 and both sides of every stage boundary. Check profile values, explicit default, inheritance, overrides, reset, caps, map price and ignored multiplier. Preserve unrecognized foreign formulas. Verify a ranged stage at a very high start without iterating the range. |
| Price change | Public 5.0.62 and 5.0.63 origins, then every applicable [release-tier route](../../spec/migrations.md#release-tier-upgrade-matrix). Include direct jumps that bypass any new ledger. Compare 0, 12, 899, 900, 901 and 1,008 paid against the 900 trial, active and parked on separate forces, repeated queue levels, completed effects, cancellation, merge, reset and two cold reloads after ordinary lab payments. No free completion or double charge. |
| Overhauls | Base, Space Age, shifted Factorio+ finite successor, Py and PyBlock counts and pack quantities, retained infinite owner, appearance, withdrawal and reinstallation, and an incompatible owner. Exercise a worker with a genuine paid cap exception and an uninvested control. Expose uncertainty and verify continued gameplay. |
| Performance | Count selected rows, formula evaluations and generated settings. One existing selected-family collection, no new scan per family, no per-level walks, no permanent tick work. Compare matched startup, configuration, save reload, closed Library work and retained memory under existing acceptance gates. |
| Decision | Reuse the unchanged-price positive replay and [failed repricing witness](mir5063-maintenance.md#cost-audit). In the failed case the first migration observer saw 0 paid and no completion after 1,008 units were invested. Twelve active units survived a smaller trial and twelve parked units survived on another force. A warning after payment loss is insufficient evidence for a default switch. |

## Reproduce the inventory

Inspect the host plan and use the existing pinned Lua runtime. The [continuation diagnostic](../../tests/probe_native_continuation_boundaries.py) reads the actual family settings, selected catalogue and shared formula builders. `--cost-map` accepts IDs from [editions.json](../../targets/editions.json). Ordinary settings without a selected row remain visible in the report. A native owner reports its expected stock expression separately from MIR’s visible setting defaults. Use the corresponding capture or direct gameplay observation to verify live modded prices. No profile or save is modified.

```powershell
./tests/Test-MIR5HostControls.ps1 -Plan -ControlPath 'tests/test_native_owner_costs.py'
python -B tests/probe_native_continuation_boundaries.py --lua-runtime-dir $luaRuntime --cost-map f210
python -B tests/probe_native_continuation_boundaries.py --lua-runtime-dir $luaRuntime --cost-map f210 --space-age
python -B tests/probe_native_continuation_boundaries.py --lua-runtime-dir $luaRuntime --cost-map f110
python -B tests/probe_native_continuation_boundaries.py --lua-runtime-dir $luaRuntime --cost-map f210 --compare-dump $baseDump
python -B tests/probe_native_continuation_boundaries.py --lua-runtime-dir $luaRuntime --cost-map f210 --space-age --compare-dump $spaceDump
```

Set `$baseDump` and `$spaceDump` to the corresponding files below. Bind the source to `v5.0.63:source` (`86a593ca302a139b604f8cfd8b7ec67928aeed3f`). Verify both the input digest and the number of matches. The comparator checks each selected identity against its actual numeric count, formula and time. It hashes those fields as a sorted JSON object keyed by technology ID. Additional non-catalogue prototypes are outside this assertion.

| Factorio 2.1.23 capture | Matched | SHA-256 of observed terms |
| --- | ---: | --- |
| Base | 54 | `6788cab6997f4b1db90753b690d3f72ade8016a2fa147d6d9f80799fb65033cb` |
| Space Age | 76 | `767aa108d110dc7f3a5fffbca064fdebe0c4205e7fec0b3f8fc6faf5a8ad8ca9` |

The 2.1.23 captures under `/mnt/files/mir5-native/mir563-baseline-r02/{base62,space62}/write-data/script-output/data-raw-dump.json` use public 5.0.62 with MIR enabled. Their SHA-256 values are `DD9FEF933D7143142C72E7791092E81EA35336715B22D59BDDFC5BB49387F5C9` and `DDDDAAB7FF06D24A7CA974280A83FC89C2429B604C04A850F83EBE144F06D7FD`. The 5.0.63 source map matched formula and unit time by technology ID for all 54 Base and 76 Space Age catalogue rows. The additional native rows establish examples of installed terms. These are MIR-enabled captures, so they cannot establish which mod last modified a row. The lower-price early candidate is separate from the [qualified package and native trials](mir5063-maintenance.md#cost-audit). No new native gameplay or performance claim follows from the map.
