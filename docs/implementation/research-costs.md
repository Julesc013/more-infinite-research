---
title: "Research prices, defaults and upgrades"
status: proposed
applies_to: "MIR 5.0.63 and 5.0.64 history, 5.0.67 electronics trials and 5.1 design"
audience: maintainer-and-contributor
doc_type: implementation-plan
owner: mir-maintainers
last_reviewed: 2027-01-01
supersedes: []
superseded_by: []
source_of_truth_for:
  - mir-research-price-study
---

# Research prices, defaults and upgrades

**Decision under review.** Preserve an existing owner’s valid price. When a finite series ends, carry an explicit expression across the boundary only if it remains valid there. For individually priced tiers, declare the economic rule per family and resolve it against the installed provider. Let a player compare that recommendation with their current prices before opting in. Keep the six released curves available. No player settings, formulas, effects or save data change in this study.

The price study uses [5.0.63](../progress.md#published-5063-maintenance-release) as its baseline. [5.0.64](../progress.md#published-5064-maintenance-release) and its paid saves are historical witnesses. Select the actual final 5.0 origin and all other [required origins](../../spec/migrations.md#release-tier-upgrade-matrix) at the minor handoff. This study supplies evidence and proposals to [WP-05 through WP-11 and WP-13](mir5-completion-plan.md#work-packages). [Settings](../../spec/settings.md), [construction](../../spec/generator.md) and [migration](../../spec/migrations.md) remain the current contracts.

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
4. For `mir-*` continuations, zero growth means `max(1,P/Q)` for the selected pair. Positive growth below 1 is also clamped to 1. Zero base means `P/G^(N−2)`. Zero time uses the selected row’s inheritance time. Generic unshifted modern chains can use declared terms even when a provider changed the live predecessor. For example, the stock inserter row supplies 60 seconds while its level 7 predecessor takes 30. After six-digit coefficient formatting, the [cost builder](../../source/research/cost.lua) emits `(A + D × n) × G^n`, with `A = B × G^(N−1)`. D starts at the continuation. A provider that shifts N can change A dramatically with positive B and G. With both zeros, A is approximately P × G. A zero maximum means no MIR limit. The [player instructions](../support.md#inserter-capacity-prices) cover these controls.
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

## 5.0.64 maintenance proposal

**Historical test plan.** The [5.0.64 qualification](mir5064-maintenance.md) records delivered behaviour and limits. Preserve the pricing controls, recent [native profile transfer](mir5064-maintenance.md#native-profile-transfer) and [Library observations](mir5064-maintenance.md#library-and-client-safety) as regression inputs. A rounded export cannot recover the original choice. Re-export from the intact configuration where possible.

**Test the whole path before changing a default.** Prepare the comparisons, fix misleading guidance and isolate the historical display-order failure. Qualify small corrections one family at a time. Protect existing choices and paid work. Reserve global adoption and conflict handling for the [5.1 design](#proposed-51-design). This proposal changes no player code, prices or saves.

### Reproductions to carry into the tests

These are local Lua 5.4 characterisations of the [5.0.63 source](https://github.com/Julesc013/more-infinite-research/tree/v5.0.63/source), with synthetic engine objects. The standard pinned controls and packaged Factorio runs are still required. The comparison covers the two modern targets, each with Base and Space Age, except where a row specifies another scope.

| Case | Smallest input | Observed result and proposed acceptance |
| --- | --- | --- |
| Order-only abort | For each historical target 0.13–0.18, 1.0 and 1.1 construct the accepted named chains. Change only the `order` of `inserter-capacity-bonus-7`. | All eight constructors raised an unexpected source order error. A valid reorder should load with unchanged MIR prices, gates, science, effects and IDs. Repeat on another family. Keep the declared output order unless that route already inherits presentation. |
| Cost drift on those same targets | Restore order, change 600 to 601, leave every other field intact. | All eight stopped at the separate exact-count check. Keep this as a separate test. When a price is fixed by the MIR declaration, an upstream numeric difference alone cannot justify a fatal stop. Preserve structural checks and the defined inputs of inherited prices. |
| Same names, different terms | On a generic modern chain, keep all names. Set inserter levels 6 and 7 to 400 and 800 with 45 seconds at level 7. Set MIR base, growth and time to 0. | MIR used declared 400, 600 and 60, giving about 900 at 60 seconds. A live ratio would give 1,600 at 45 seconds. Treat changing this interpretation as a potential repricing. Separate this from valid Py live inheritance and shifted successors. |
| Price versus visible settings | For each of the five stock Space Age owners start with 8,000, 0, 2. Change only growth to 1.5. | With defaults the owner formula starts at 1,500. Each isolated edit selected `8000*1.5^(L-1)`. The player must be able to see that switching to the owner's own growth still raises the starting price. Restoring all three effective defaults returns control to the admitted owner. |
| Profile precedence | Export untouched defaults in full and compact form. Set the receiving direct inserter coefficient and growth to 0. Apply each profile separately. Then test a profile containing both zeros over restored direct defaults. | Compact kept about 900. Full selected about 914,488. Imported zeros still selected about 900 after the direct reset. The exercise used the real profile builder and resolver with stubbed transport. Qualify the actual string round trip. |

The older direct experiment used the [historical constructor](../../source/research/historical_continuations.lua) with the expected named costs, icons, orders, prerequisite and tool lookups, and consecutive finite identities for the interval reader. It establishes a Lua refusal, without identifying a specific broken player installation. The modern simulation used [catalogue selection](../../source/compatibility/modern_catalogue.lua) with a synthetic provider, the [ordinary resolver](../../source/research/settings.lua) and [native constructors](../../source/research/modern.lua). No game was launched for these observations. The regenerated 2.1 stock selection projections matched the two published [comparison digests](#reproduce-the-inventory) below. This only verifies the projected IDs, counts, formulas and times against the retained results.

### What can be tried with existing settings

For a disposable, fresh stock level-8 comparison use the current inserter setting names. These are nominal results from the released cost function, with D = 0 and a map factor of 1. Keep time and reward unchanged. B is an integer coefficient for absolute level one. The alternative prices are examples for comparison, without a recommendation to edit an invested world.

| B | G | First units before native rounding | Interpretation |
| ---: | ---: | ---: | --- |
| 200 | 3.333333333333 | 914,488.34 | Published defaults |
| 0 | 3.333333333333 | 1,999.99 | Start near 600 times the selected growth, then keep the high growth |
| 200 | 0 | 3,417.19 | Use the preceding ratio with the published coefficient |
| 0 | 0 | 900.00 | Both inherited from selected stock terms |
| 0 | 1.4 | 840.00 | Choosing slower growth also changes the first price |
| 85 | 1.4 | 896.01 | Near the 900 experiment at slower growth |
| 114 | 1.4 | 1,201.71 | Near the 1,200 experiment without adding a setting |

For actual integer prices, see the [5.0.64 stock comparisons](mir5064-maintenance.md#stock-comparisons) on Factorio 2.0.77 and 2.1.23. The game charged 1,201 for 114 and 1.4. In the [compact transfer](mir5064-maintenance.md#native-profile-transfer) with coefficient 100 and inherited growth it charged 1,708. The nominal tables round for display.

Given an intended A and G, compare the adjacent valid integer coefficients around A/G^(N−1) through the released formatter. This approximation depends on N. Never copy a fitted coefficient into a different provider's defaults. For 5.0.64, use this only as a design and test aid.

### Qualify defaults individually

**A preserved number can still buy different research.** To isolate that risk, build a full and compact profile with the 5.0.63 registry. In an isolated host state set only the two inserter defaults to 0 and rebuild the registry. Populate the receiving startup table from those trial defaults, import the old profile and compare the emitted formulas. The table shows nominal first prices rounded for display. The test models a receiver with the new values. It does not predict which settings Factorio will synchronize from a save.

| 5.0.63 inserter choices | Before | Compact on trial values | Full on trial values |
| --- | ---: | ---: | ---: |
| No edits, or explicit values equal to the defaults | 914,488 | 900 | 914,488 |
| Coefficient 100 only | 457,244 | 1,709 | 457,244 |
| Growth 1.4 only | 2,108 | 840 | 2,108 |
| Coefficient 100 and growth 1.4 | 1,054 | 1,054 | 1,054 |
| Both zero | 900 | 900 | 900 |

On both Space Age targets, a separate trial changed the declared growth for steel productivity from 2 to 1.5. Replaying the full old 8,000 / 0 / 2 values selected MIR's 8,000 start. Before that change the very same values preserved the owner's 1,500 start. A compact profile with no edits kept the owner in this trial. The [settings resolver](../../source/research/settings.lua) compares effective values with the current defaults to decide whether a field is configured. A numeric snapshot alone cannot preserve the decision. The [profile](../../tests/test_settings_profile.py) and [owner](../../tests/test_native_owner_costs.py) controls pin representative old inputs independently of future declarations. They exercise the released contract with explicit receiver values. The declaration changes above are experiments only.

1. **Screen each candidate.** Name the family, affected editions, provider, defect, proposed change and player benefit. Compare against the tag with unchanged defaults, explicit old values, individual edits, imports, zero, false, missing and invalid inputs. Compare actual owner, ID, level, formula or numeric count, packs, time, effects, gates and cap. Include the next ten levels or the legal remainder, stage boundaries and the map multiplier. Retain the unchanged result for every unrelated row.
2. **Prove the transition.** Extend the [existing lab case](../../tests/fixtures/maintenance-inserter-native/README.md) in a separately identified trial. Preserve its original replay. Run the [payment matrix](#delivery-order-and-acceptance) at the candidate's actual price as well as the known 900 control. Pay below, exactly at and above the new price on active and parked forces. Confirm the credited amount before saving, at the earliest observable load stage and after settlement. Resume from cancellation, complete in labs, reconcile remaining work, actual pack use and rewards, then save and cold-load twice. An automatic switch fails if the outcome relies on reconstructing unavailable history. Reject that switch and keep the existing world playable.
3. **Choose per family.** Ship a small default correction only after these comparisons and the applicable native cases pass. Where preservation is uncertain, retain the published default and trial the alternative explicitly on new copies. Start with inserter 0/0 against unchanged pricing and the slower 114/1.4 trial. The 900 automatic upgrade has already failed. Keep worker storage as a positive ratio control. Keep research speed as the flat-boundary counterexample. Defer global resets, new formulas and economy-wide adoption to 5.1.

### Small implementation slices

1. **Make settings truthful.** Correct [Export Compact](../../source/locale/en/mir-library.cfg) and [startup help](../../source/locale/en/more-infinite-research.cfg) with the same semantics in supported translations. Compact omits default-valued keys. Each missing key keeps its receiving direct value or falls back to its declaration. A valid imported key wins, including zero, false and a value equal to the default. An export carries effective settings. It cannot establish which values were chosen manually. Keep the current import format, setting identities, bounds and order. No implicit clearing of the whole import.
2. **Show the price the game is charging.** Keep the current [Research detail](../../source/presentation/library_model.lua) as the source for the selected force's count, packs, time and level. In [Settings detail](../../source/runtime/library_settings_detail.lua) distinguish a level-one coefficient, growth and increment from an actual price. Label zero inheritance in its own field context. Indicate the native three-field rule only for an applicable owner. Link to the actual selected technology when available. Report an unavailable or withheld owner honestly. A declaration alone proves neither publication nor a successful patch. Never recalculate a foreign price from two settings or multiply a native count twice.
3. **Remove duplicated decisions as the code is touched.** The [Library](../../source/runtime/library.lua) obtains effective values, then decodes the same profile again to infer provenance. Let the existing resolver optionally supply accepted-key provenance to that consumer as part of the same pass. Preserve the existing return contract for other callers, and the session cache for immutable settings. A missing direct key and a direct value equal to its default are different observations. Avoid per-force data in that cache. Share the single three-field override predicate across the owner preflight, planning and unit construction. Preserve the lazy classifier. Never infer an applied override from a requested one.
4. **Remove the cosmetic refusal.** Separate the historical exact-order assertion from the facts actually required to build a valid continuation. Use the existing historical and interval readers. Keep missing anchors, occupied successors, incompatible effects, missing packs, invalid times and nonfinite counts as opposing cases. Do not introduce a new provider list or copy an arbitrary predecessor effect onto every infinite level. Preserve fixed numeric identities on 0.13–0.14. Review the 601 case independently, including baselines with and without a zero input. If a correction would change the price of a formerly loadable world, retain its released interpretation until the payment tests pass. A remedy that simply drops an existing technology can also destroy investment.
5. **Make risk visible before a change.** Use the bounded read-only design below if qualified. Avoid relabelling a change made after the engine has discarded progress as recovery.

### Check paid work while the old settings are active

Start with inserter capacity on 2.0 and 2.1. Use the existing current [route](../../source/runtime/catalogue.lua), [progress readers](../../source/runtime/native_continuation_history.lua) and an explicit player action in the Library or diagnostics. Select by the actual family route, including a shifted successor. Never assume the current identity ends in `-8`. A foreign, absent, withheld or ambiguous route needs an explicit scope statement. Avoid inventing a new persistent record or a second price engine.

- Read the selected technology once per authorised force. Identify the active technology and level before interpreting [force progress](https://lua-api.factorio.com/latest/classes/LuaForce.html#research_progress). For a suspended technology read [saved progress](https://lua-api.factorio.com/latest/classes/LuaTechnology.html#saved_progress) even if absent from the queue. Retain queue membership as separate context. Do not sum two readings for the same level, or treat queue membership as payment. An unreadable observation is unknown.
- Show the scope, technology, level, effective current count, active or parked state and an approximate number of credited units where reliable. This estimate is progress times effective count. It measures work. Physical pack consumption can differ. Detect small positive progress before display rounding. If any payment is visible, advise finishing or keeping those terms. Zero observed on one force is never a guarantee about another force or another world.
- Ordinary players see only their own force. Permit an all-force summary only for an authorised administrator or server invocation. Incomplete checks must say which scope was checked. Keep the report local, bounded and explicitly refreshed. No automatic export, persistent scan, startup pass, new tick subscription, force write, queue change, settings edit, research grant or modal gate. Recheck after further research and before changing startup settings.
- Prove the read path leaves levels, progress, effects, pending credits, queues and storage unchanged. Exercise tiny fractions, 12 parked units on another force, repeated queued levels, foreign disabled rows, no force, missing technology, join/reload and a case where the active and durable fields describe the same work. Verify multiplayer visibility and readable localized labels. Reuse the diagnostic and settings surfaces only where this stays simpler than a separate UI.

### Release decision

Branch an actual 5.0 repair from the applicable stable tag under the [maintenance policy](../development.md#development-line-and-maintenance-branches). Begin with the corresponding planned host controls for [historical continuations](../../tests/test_historical_continuations.py), [settings profiles](../../tests/test_settings_profile.py), [owner prices](../../tests/test_native_owner_costs.py), [Library](../../tests/test_library.py) and [locales](../../tests/test_locale_catalogue.py). Preserve independent historical fixtures. Compare the original output with each single-variable perturbation. Verify new and existing worlds, adding MIR, paid and parked work, actual laboratory completion and two cold restarts on affected engines. Apply the [release-tier matrix](../../spec/migrations.md#release-tier-upgrade-matrix) and [target rules](../../spec/targets.md). Confirm no new closed-Library workload and measure opening and refresh separately.

Accept the maintenance change only with a demonstrated player benefit and preserved economics for existing supported configurations. Retain the [lost 1,008-unit trial](mir5063-maintenance.md#cost-audit) as a negative control. Documentation and investigation alone do not consume the patch number. Carry applicable fixes into development. Qualify each price trial separately. Keep changes to published inheritance semantics and the broader architecture review separate.

## New electronics trials

For the [four new products](mir51-research-audit.md#four-bob-electronics-products) try the following ordinary settings. These are hypotheses for new, unowned 5.0.67 processes. Preserve published direct, narrow and full casting terms. Keep general repricing and new settings formats outside this patch.

| Trial | Base, step, growth | First three bills per pack at unit map multiplier | Reward and seconds per unit | Units per pack for the first +10 points |
| --- | --- | --- | --- | --- |
| Wooden board and Basic circuit board | 200, 200, 1 | 200 / 400 / 600 | +2 points, 30 s | 3,000 over five purchases |
| Multi-layer circuit board and Advanced processing unit | 1,000, 500, 1 | 1,000 / 1,500 / 2,000 | +5 points, 60 s | 2,500 over two purchases |
| Existing Advanced circuit comparison | 8,000, 0, 2 | 8,000 / 16,000 / 32,000 | +10 points, 60 s | 8,000 in one purchase |

For the first pair try automation and logistic packs. For the second add chemical and production. Verify the whole vector under each edition’s own mapping, the real unlock and an accepting lab. Compare affordability at the first useful factory, time to +10, throughput and input savings with and without each upstream award. Two consecutive +10% processes could multiply one input’s yield by 1.21. Measure independent ingredients, machine limits and returns at the highest supported award before inferring a saving. Record the selected policy, measured results and why the closest alternative lost. If all options fail, retain the failing control and revisit the terms before allocating permanent identities.

## Proposed 5.1 design

### One price decision per selected family

Use the existing declarations, settings resolver and cost constructor. No new solver, expression language, per-mod exception registry or separate migration framework is needed.

1. **Observe ownership first.** Reuse the [numbered chain reader](../../source/compatibility/native_continuation_chain.lua) and existing provider bindings. Share the selected prefix index across participating families. Observe a finite range at its last two actual levels with the engine evaluator when available. Never walk a million possible levels, infer ownership from spelling alone or overwrite an existing infinite owner. Use the provider’s real economic boundary and separate effect, price, pack and prerequisite admission.
2. **Choose intent once.** Distinguish keep owner, continue a validated expression, extend fixed tiers, apply the MIR declaration and use an explicit custom curve. A global startup preset supplies policy for eligible families only. Retain target capability gates and individual declarations. A family override selects its strategy. An explicit custom group has a stated anchor, starting price and shape. Unspecified fields inherit from the selected strategy. A new profile records explicit fields even when equal to defaults. Legacy settings and MIRSET1 keep their published tuple and import semantics until the player explicitly converts.
3. **Build once.** Keep the source expression and absolute level when valid. For a new curve, make the first purchasable level N explicit. Derive local n = L−N once. Emit a numeric count or a single native expression through [research.cost](../../source/research/cost.lua). Preserve the historical formatter for legacy inputs and the distinction between counts and constant formulas. Keep the Generator’s finite preflight and one publication. Retire duplicate stage arithmetic only after differential parity tests identify every caller.
4. **Explain the result.** Use the actual published technology and existing Library detail view for owner, level, packs, seconds, current price and setting source. Compute optional preview samples only for a requested family. Distinguish a nominal price from the effective map price. Avoid new persistent per-tech catalogues and closed-view processing.
5. **Handle saved work separately.** Compare the previous owner, level, effects, pack identities and amounts, time, formula, map price policy, paid amount, queue and cap with the new terms. Preserve independent authenticated work. Warn about an unverifiable or unavailable repair and let the world open. No grants, deductions or ownership transfers based on a fitted curve. Keep worker cargo’s special recovery identities, one paid over-cap allowance and foreign disablement independent of ordinary pricing.

### Resolve the family before the stage

Resolve the effective family maximum before asking the [draft stage resolver](https://github.com/Julesc013/more-infinite-research/blob/5b34dff6b79ac1289de362bd233b7322e694595e/source/research/cost.lua) to price a purchasable range. A first level above a positive family maximum leaves no new purchase there. Preserve issued identities and work as required by the ownership contract. Never convert the maximum to zero or pass an empty interval to a validator requiring a first purchase. Zero removes only the user limit.

| Actual progression | Expected with sufficient useful headroom |
| --- | --- |
| 1–3 then 4+ | 0 permits both ranges, 2 leaves 1–2, 3 leaves 1–3 and 4 permits exactly one later purchase. Raising 2 to 5 must retain prior work and admit the correct next bill. |
| Existing 1–7, MIR starts at 8 | A cap of 7 suppresses new MIR purchases. Existing foreign research and earned bonuses retain their own terms. |
| Uniform 1+ | A cap of 1 stops after one award. Lowering it below earned work preserves that work. Reopening requires evidence that MIR owns the restriction. |

Test clean and invested forces, including a partially paid later stage, foreign disablement, effective exhaustion and two reloads. The [detached result](../progress.md#engineering-reset-evidence) shows a future caller hazard. A valid stage-specific rejection is useful protection.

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

Test the first unusable number and last useful effect. At 8,000 doubling, level 20 costs 4,194,304,000 and level 21 costs 8,388,608,000 at unit multiplier. Compare [edition limits](mir51-research-audit.md#formula-and-setting-boundaries), map scaling and actual payments. A wider native counter cannot make adjacent Lua integers above 2^53 distinguishable. Use bounded evaluation for supported shapes and keep foreign expressions intact.

### Which defaults apply

Factorio resolves [startup settings before prototypes](https://lua-api.factorio.com/latest/auxiliary/data-lifecycle.html). Save-specific runtime code comes later. A shared prototype cannot automatically take a different price in each save, force or player context. [Runtime settings](https://lua-api.factorio.com/latest/classes/LuaSettings.html) are suitable for presentation and warnings within their scope.

| Situation | Proposed behaviour |
| --- | --- |
| New world | Offer a tested recommendation explicitly before map creation. Keep the compatible baseline when startup cannot distinguish an old installation or another invested world. |
| MIR added to an existing world | Use the startup choice for new MIR research. Preserve installed native and foreign terms by default. A save without MIR can still contain paid native work or previously removed providers. |
| Normal update or reinstall | Keep existing choices and the published interpretation of old keys, including explicit custom values. Treat absent history as unknown. Do not automatically opt into repricing. |
| Reset one family or all | Distinguish clearing an individual override, restoring released legacy values, and choosing current recommendations. Preview old and proposed prices and affected owners before changing startup values. Keep the previous profile, check active and parked work on every force, and restart on a copy. An imported profile can still override a reset field. |
| Global and personal controls | Startup settings govern prototype economics. An optional global preset supplies a recommendation to eligible families. Preserve Factorio’s map price factor exactly once. Runtime-global settings can govern report policy. Per-player settings govern display and comparison only. |
| Another mod changes a chain | Read the live validated boundary. Keep a compatible infinite provider. For a recognized finite extension, use the new successor and selected rule. For missing, contradictory or unsupported evidence, isolate the affected operation and report it. No duplicate identities or guessed historical ownership. |

Offer an in-game explanation and read-only preview or export where feasible. Never suggest that an in-game reset changes startup prototypes immediately. Changing a profile may affect every world opened under it. Keep manual backup advice because of autosaves. For older saves that have no reliable paid record, a post-load runtime migration cannot guarantee recovery of a payment already discarded during prototype application.

Use the [settings contract](../../spec/settings.md) for published precedence. For new policy experiments show the source of each effective value, including provider, baseline, history, user and import. Distinguish explicit zero or false from omission. Test one-field reset, compatible reset and opt-in to recommendations separately. Keep compact and full MIRSET1 files readable. Preserve historical interpretations of absent keys. Alternate between an invested custom world and a fresh recommended world twice, including the startup mismatch path. A runtime preview cannot protect a payment already erased before the first callback.

### Separate future defaults from existing worlds

For 5.1, offer the current recommendation when configuring a fresh setup. Keep that recommendation versioned separately from a world's last chosen economy. A saved choice needs the applicable baseline, the selected owner or pricing strategy and any explicit fields, including a deliberate zero, false or value equal to the old default. Carry forward the meaning of omitted companion fields. Old profiles cannot reveal all manual choices. Preserve their effective behaviour where known and make ambiguity visible. A changed provider needs a fresh comparison before adopting new terms.

- Compare the previous choice, applicable recommendation and explicit edits before switching. Offer **Keep this setup**, **Adopt recommendations for untouched families** and **Review conflicts**. If both the recommendation and any field in a coupled price group changed, keep the whole old group until reviewed. Clearing one override, restoring a previous profile and replacing every setting are separate actions. Make repeated application a no-op.
- Test Factorio's [startup settings sync](https://wiki.factorio.com/Installing_Mods#Automatic_mod_sync_for_saves_and_multiplayer_games) before promising automatic selection. The sync can also change mod versions. Record the actual versions and the resolved settings separately. If an old save lacks the new selector or sync cannot reproduce the required terms, use an explicit compatible startup profile and restart before opening it. Keep the old interpretation available. Runtime storage can explain a mismatch only after prototypes exist.
- On one installation alternate a custom invested world A, a fresh recommended world B, A again, then a new world C. Verify A kept the original terms, overrides and payments, B kept its own inputs, and C still gets the global recommendation. Exercise sync accepted and declined, a missing setting, active import, manual reset, server join and a direct jump from an older release. A dependency on which world was opened last rules out claiming automatic isolation. Fall back to a documented profile choice without blocking load.

### Separate the entry price from later growth

The design question for inserters is how quickly the next improvement should compete with other research. Level 8 doubles the previous absolute reward but costs about 1,524 times as many sets. It also doubles seconds per set. That is about 762 times the sets per extra item, 1,524 times the unmodified lab seconds per extra item and 3,048 times the total lab seconds. These comparisons treat the ordinary and bulk reward separately. They do not price changes in pack mix or predict throughput.

Vary **one parameter at a time**. Compare the four exact trial curves below with unchanged 5.0.63. Treat levels 8–18 as a common comparison window. None of these trials authorises a price change on upgrade.

| First price A | Later ratio G | L9 | L13 | L18 | Total L8–18 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 900 | 1.5 | 1,350 | 6,834 | 51,899 | 153,896 |
| 900 | 1.4 | 1,260 | 4,840 | 26,033 | 88,865 |
| 1,200 | 1.5 | 1,800 | 9,113 | 69,198 | 205,194 |
| 1,200 | 1.4 | 1,680 | 6,454 | 34,711 | 118,487 |

Round only the reported totals and samples, with halves rounded up. At fixed G, the premium adds a third at every level. At fixed A, moving from 1.5 to 1.4 reduces the total by about 42%. The 1,200 × 1.4 option becomes cheaper per level at 13 and cumulatively at 14 than 900 × 1.5. The existing 0 / 1.4 inputs give roughly **840**, so they cannot isolate that comparison.

1. Use identical fresh setups with the same packs, research speed, productivity, lab uptime, effect and map multiplier. Record actual level counts, lab payments and elapsed ticks. Use 900 × 1.5 as the trial reference. Compare 1,200 × 1.5 to isolate the entry price and 900 × 1.4 to isolate growth. Use 1,200 × 1.4 to repeat both comparisons at the other setting. Keep the published default throughout the preservation tests.
2. At **equal completed levels** compare the level 7 and 8 factory on direct insertion, train loading, belt-limited service and a circuit threshold. Record delivered items, idle time and overfill. The same reward should give the same result across price variants. Use this test to evaluate the effect.
3. At **equal science and time budgets** measure which level is reachable, output gained and the next competing research forgone. Use this test to choose the entry price and repeat cadence. Repeat against a provider with a different boundary. Record which trade-off the maintainer chooses before changing a recommendation. Leave +2 / +4, the cap and pack policy fixed during price trials.

### Resolve one family and keep its meaning

Use the existing [settings resolver](../../source/research/settings.lua), selected provider binding and [cost constructor](../../source/research/cost.lua). Extend their inputs only where a second caller or a preservation case requires it. Keep 5.0 interpretation as an explicit path. Do not translate legacy zero into a generic missing value.

| Decision in evaluation order | Example or guard |
| --- | --- |
| Is this operation allowed? | Resolve target, enabled state, actual owner, supported capabilities and the affected identity. An existing infinite owner keeps its terms unless a specifically supported change was requested and admitted. Never activate an absent integration through a preset. |
| Which defaults apply? | Choose a named, versioned startup baseline. Apply the eligible family declaration in that baseline. An optional global custom rule fills only fields the family delegates. Show exceptions. Keep the game’s own cost multiplier separate. |
| What was chosen explicitly? | Resolve the selected family strategy, then its specified fields. A valid import wins for the fields it supplies under the relevant format. Keep zero, false, explicit equality and absence distinct. A manual reset removes an override at its own source. A remaining import still wins. |
| What is the price? | Preserve a valid owner expression in absolute L, or resolve the admitted finite boundary and emit one native count or expression. For new curves use A at N, then growth relative to N. Validate bounds, stage joins and rounding on that target. |
| What actually happened? | Separately report requested terms, admitted action and observable native result. A later provider can change the result. Show an unknown source when attribution cannot be established. The Library reads the current force's native price. |

For example, a stock recommendation could select the last ratio for the **start** and 1.4 for **later** levels. With Q = 400 and P = 600 the constructor emits the equivalent of `900*1.4^(L-8)`. A custom first price of 1,200 changes A only. Clearing that one field restores 900 under this baseline. A shift to a different N or provider invalidates the comparison. Re-evaluate a fresh setup and review an established one. A new family using this rule supplies its declaration, activation, localisation and tests. The same inputs from an admitted API companion should reach the same constructor.

Keep two different meanings of “add 100 and multiply by 1.5” distinct. With A = 900, MIR's mixed curve gives (900 + 100) × 1.5 = 1,500 next. A recurrence C(n+1) = r C(n) + d gives 1,450. The latter has closed form A r^n + d (r^n − 1)/(r − 1), with the linear branch A + dn at r = 1. Test near-one precision and overflow before adopting it. Retain it as an analysis option until a family needs it. Never execute user text or add a per-level Lua evaluator.

### Compare an existing setup with a proposed baseline

Use an explicit startup choice such as **Compatible 5.0** or **Recommended 1**. Names are illustrative. A recommendation revision pins a policy and its family data. Changing its meaning in place would recreate the default problem. Keep compatible behaviour when the selector is absent or the installation's history is ambiguous. Make the recommended option easy to select before starting a new world. Test automatic selection independently. Choosing a new world and opening an old one can share the same startup settings.

In a proposed versioned transfer distinguish a **snapshot** (baseline, family strategy, relevant resolved fields and explicit choices) from an **overlay** (a named parent plus selected fields). Check the parent before applying an overlay. Never fill a missing parent from the latest recommendation silently. Preserve the old decoder for MIRSET1, including receiver-dependent omissions. A value equal to a legacy default cannot prove that the family was untouched. Exporting or inspecting a legacy profile must not convert it.

Compare the old baseline, effective local choice and proposed baseline per family. Carry provenance only where needed for a decision. A comparison can include provider identity, target, N, selected rules, fields and their sources. Keep the price group together where inputs are coupled. Preserve effect, time, pack policy and cap independently unless a capability actually links them. A profile is evidence of settings intent only. It confers no authority over history, force state or paid work.

| Evidence before adoption | Proposed result |
| --- | --- |
| Same effective terms, different label | Show the source change. No research mutation or new migration record. |
| Known untouched group and a new recommendation | Offer adoption in a preview. Keep the old terms until selected and checked. |
| Explicit edit with unchanged parent | Carry its meaning across. Preserve the original parent if the omitted fields depend on it. |
| Both sides changed a coupled group, or parent unknown | Keep the group together for review. Show the old, current and proposed effective prices and the origin of any import. |
| Missing provider, changed boundary, unsupported edition or unreachable old terms | State which fact is absent. Preserve the unaffected families. Offer the previous working setup where available. Never promise that restoring an absent technology will recover a payment. |
| Invested, uncertain or incomplete force coverage | Recommend keeping those terms. Show the affected scope and how to finish the work or check the old copy. No automatic conversion. A clean check in this world says nothing about other saves. |

Apply the comparison **before** loading with changed startup values. An old-world check can describe the present setup. It cannot know a future provider graph. Label projected changes as conditional until the restarted copy confirms them. Where exact comparison needs different mod versions, use a separate test configuration. Keep an untouched save and its matching startup profile. Rolling back only a setting after a destructive load may leave the loss in place.

### Give players a short decision path

Start with the existing Library and startup controls. Keep ordinary play quiet. Make advanced arithmetic available on demand.

| Where | Default experience | Advanced action or limit |
| --- | --- | --- |
| Startup, shared by installations using this settings file | Choose a versioned economy. Explain which research it can affect and that a restart is required. | Retain existing keys and an explicit import. Expose only supported changes. Prototype a profile editor before multiplying the seven settings per family. A startup control cannot show save-specific payments. |
| Research detail, current force | Show next level, cost in sets, pack quantities, seconds, effect, cap, queue and any visible invested work. | **Why this price?** shows owner where known, applicable baseline, override source, start, current raw formula where available and whether the map factor applies. Mark unavailable data explicitly. |
| Settings and comparison | Show **Current**, **Proposed**, **What changes** and **What to do** for the selected family. Default to a list of differences. | Offer **Clear my override**, **Restore a saved profile** and **Use recommendations** as distinct preview actions. Explain any import still in effect. Export a proposal only on request. Require a restart and verify the resulting native terms on a copy. |
| Map or server | Reserve shared runtime policy for administrator-controlled report scope if needed. | Never use a per-map or per-force runtime setting to promise a different prototype price. Server settings govern multiplayer. |
| Player | Keep existing personal views, search and pins where supported. Offer simple units and an expandable explanation. | Persist only durable preferences where useful. Invalidate force data on transfer or merge, and UI references on close, reconnect, locale or configuration change. |

A useful message is **“Inserter capacity 8 has work in progress. Finish it before switching prices, or keep your current settings. Other forces were not checked.”** Show the safe action first. Keep warnings dismissible and scoped to the affected operation. Distinguish an unavailable observation from zero investment, and withheld adjustments from failed research. One uncertain historical record should not suppress a separately authorised future cap. Preserve paid exceptions and foreign disablement.

Reuse [diagnostics](../../source/runtime/diagnostics.lua) for a bounded, opt-in explanation. Include a stable reason code, build and edition, family, stage, observed state, requested and applied action, relevant mod versions and inspection scope. Omit raw profiles, personal identifiers, paths and unrelated force data. Let the player review and copy a local summary. No automatic upload, unbounded history or repeated log per tick. Preserve the detailed cause for support even if a notification is dismissed. Check translated labels, keyboard access, small screens, reconnect and simultaneous players. Exercise a deliberately long locale and a missing translation.

### Delete work as each change lands

- **WP-05/06.** Use the [first paid-work comparison](mir5-completion-plan.md#first-paid-work-comparison). Share only the arithmetic proved equivalent. Keep historical readers and native observation separate from the single authorised writer. At an event boundary, verify what a current item means before combining it with queued and parked work. Never grant a level from a price estimate.
- **WP-07/08/11.** Start with one unchanged ordinary row, the inserter continuation and an existing Space Age owner. Compare exact emitted terms before introducing policy changes. Reuse the same path for both bundled families and the independent companion. A narrow new provider binding should leave the Generator and saved schemas alone. Retain immutable historical readers when retiring a duplicate live path. For any deliberate break, list affected versions, old and new meaning, conversion, rollback and the specific maintainer decision.
- **WP-09/10.** Reuse the prepared declaration index and static family choices. Share a queue observation only within one unchanged render. Re-read after an action or invalidation. Keep the window closed during the idle control. Measure lookups, queue reads, widget updates, first and warm open, translation bursts and retained memory separately. Reject a cache that hides changed native data.
- **WP-12/13/14/15.** Use one portable comparison command through the existing host plan. Keep independently frozen expected results outside production declarations. Compare edit spread, removed implementations, time, peak disk and remaining scratch per change. Use one reusable test area and retire only verified disposable output. Keep protected saves, failed evidence and exact input hashes. Re-run the applicable full gates at integration.

## Delivery order and acceptance

**5.0.64 delivered.** The [maintenance record](mir5064-maintenance.md) documents the read-only check, corrections and upgrade comparisons. All six price curves remain unchanged. The [original proposal](#5064-maintenance-proposal) records the alternatives.

**5.1 implementation.** First freeze the paid-work comparison in WP-05/06. Keep observations, arithmetic and ownership-specific writes separate. Next in WP-07/08 unify direct and continuation formatting where semantics match. Reuse the existing material and provider declarations and remove duplicate equivalent computations only after parity. Add explicit opt-in recommendations and versioned overrides. Then reuse the same constructor for an ordinary new family, another provider and the public companion in WP-11. WP-09 reports current terms. WP-10 and WP-13 measure performance and preserve independent oracles. Deprecate redundant internal fields after mapping readers, writers and rollback requirements. A future breaking default needs its own evidence and decision.

| Evidence | Smallest decisive tests |
| --- | --- |
| Formula and settings | Exact old strings, numeric types, first actual N, N+1, N+5, N+10 and both sides of every stage boundary. Check profile values, explicit default, inheritance, overrides, reset, caps, map price and ignored multiplier. Preserve unrecognized foreign formulas. Verify a ranged stage at a very high start without iterating the range. |
| Price change | Start with the [5.0.64 unchanged-price controls](mir5-completion-plan.md#first-paid-work-comparison). Retain the 5.0.62 and 5.0.63 origins and every applicable [release-tier route](../../spec/migrations.md#release-tier-upgrade-matrix). Include direct jumps that bypass any new ledger. On separate copies compare 0, 12, 899, 900, 901 and 1,008 paid against the 900 trial, active and parked on separate forces, repeated queue levels, completed effects, cancellation, merge, reset and two cold reloads after ordinary lab payments. No free completion or double charge. |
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
