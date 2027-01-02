# Narrow BobTech and Angel gameplay fixture

This fixture checks the exact narrow Space Age selection in [the Factorio 2.1.28 profile](../../profiles/bob-tech-f210-2128-5067.json). It requires the 5.0.21067 MIR archive and fixture version 0.2.0. Use the earlier Git revision and fixture 0.1.0 for [the historic 2.1.23 campaign](../../profiles/bob-tech-f210-2123.json). The historical captured route facts remain the basis for the six current data-stage checks.

The observer checks both Tin recipes and the Gunmetal and Invar recipes against the named yields and unlocks. It also checks the authored costs, time, science, effects and six technology identities. The active Tin continuation uses `recipe-prod-research_material_tin-bobtech-4`. The original direct Bob continuation remains a hidden identity without a bonus in this profile.

The fixture grants only seven named external prerequisites in a new map. One real lab completes levels 1–5 for each material at the default costs of 200, 400, 800, 1,600 and 1,800 units. A temporary laboratory speed modifier shortens execution without changing the native bill. The fixture verifies payment after each level, including science durability already stored by the lab, and restores the original speed before saving.

The combined bill is 14,400 automation, 9,600 logistic and 10,200 space science packs. All four recipes reach +10% native productivity. The repeatable stages reach level 6 at 2,000 units. The runtime API preserves the infinite maximum and literal names. Both cold loads repeat the same observations against the unchanged completed save.

Pass the committed fixture and observer source directories, the admitted profile and the candidate ZIP digest to `tools/Invoke-NativeFixture.ps1`. Use `-CaseName bob-tech-gameplay` and `-ActiveModsObserver mir-fixture-mir5-active-mods-observer`. The normal runner creates the fresh map, reads `mir5-native-complete.zip` and makes two independent cold loads. Require the initial and two reload markers with identical paid levels and totals.

This covers the default narrow-profile research and native force recipe bonuses. It does not measure physical recipe output, reconstruct changes from an earlier save or qualify other startup profiles.
