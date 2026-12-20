# More Infinite Research

[![Mod downloads](https://img.shields.io/factorio-mod-portal/dt/more-infinite-research?style=flat-square&label=downloads)](https://mods.factorio.com/mod/more-infinite-research) [![Latest release](https://img.shields.io/github/v/release/julesc013/more-infinite-research?style=flat-square&label=mod%20version)](https://github.com/Julesc013/more-infinite-research/releases/latest) [![Last updated](https://img.shields.io/factorio-mod-portal/last-updated/more-infinite-research?style=flat-square)](https://mods.factorio.com/mod/more-infinite-research) [![Issues](https://img.shields.io/github/issues/Julesc013/more-infinite-research?style=flat-square)](https://github.com/Julesc013/more-infinite-research/issues) [![Validate](https://img.shields.io/github/actions/workflow/status/Julesc013/more-infinite-research/validate.yml?branch=main&style=flat-square&label=validate)](https://github.com/Julesc013/more-infinite-research/actions/workflows/validate.yml)

A Factorio mod. *Economies of scale bring productivity gains to all industries.*

Adds **customizable** repeatable late-game research for **productivity, speed, logistics, combat, player bonuses, robots, spoilage, and cargo logistics**.

It is built for players who want more *long-term scaling for late-game megabases*, long-running Space Age saves, and modded playthroughs without turning the mod into a full content overhaul.

## At a Glance

- Adds many **configurable infinite productivity researches** for vanilla, Space Age, and compatible modded production chains.
- Adds repeatable player, robot, weapon-speed, cargo-logistics, and selected vanilla technology bonuses.
- Override **engine limits on recipe productivity**, energy-use, pollution, speed, quality, and recycling, and pipeline extent.
- Startup **settings let you enable, disable, cap, or rebalance** every generated research.
- Adds recipes safely into configured vanilla Space Age productivity families instead of creating parallel research.
- Factorio 2.0+ editions include the Research Library for browsing research, its benefits, the queue, and effective settings.

MIR discovers the active technology, recipe, item, fluid, science-pack, and laboratory environment late in the prototype stage. It creates or adopts research only when ownership, target capability, progression, and safety checks permit it. Unsupported or ambiguous subjects are preserved, omitted, or reported instead of being forced into an invalid technology tree.

## Main Features

*This mod adds* ***repeatable recipe productivity*** *for many things vanilla does not fully cover, including:*

- Plates, gears, sticks, copper cable, circuits, batteries, sulfur, explosives, engines, robot frames, plastic, low density structures, and rocket fuel.
- Belts, underground belts, splitters, inserters, rails, walls, gates, landfill, artificial soil, molten metals, concrete, furnaces, mining drills, solar panels, and accumulators.
- Bullets, shotgun shells, cannon shells, artillery shells, railgun ammo, rockets, grenades, cluster grenades, and armor components.
- Modules, science packs, and compatible modded science packs found in active labs.
- Space Age materials such as tungsten, lithium, carbon, carbon fiber, ice, holmium, supercapacitors, superconductors, quantum processors, bioflux, bacteria cultivation, and breeding-related recipes.

Most simple productivity researches give `+10%` productivity per level. Larger grouped researches use smaller bonuses for stronger or higher-tier items (`+5%`, `+2%`, `+1%`, etc). Named overhaul material families normally give `+2%`: levels 1–3 first, with a separate level-4 continuation only where later science, ownership, and useful productivity headroom permit it.

Open the **Research Library** with the hideable MIR button or `/mir-research`. Search, sort, filter or personally hide research; inspect benefits, requirements, the queue, effective settings, and diagnostics. Research selection and queue changes use Factorio's native screen, not a separate Library queue editor.

### More repeatable bonuses

The mod can add infinite research for:

- Character mining speed, crafting speed, walking speed, inventory slots, logistic trash slots, and reach/build distance.
- Worker robot battery capacity and cargo storage, inserter capacity bonus, braking force, and lab research speed.
- Rocket, cannon, flamethrower, electric/laser and Space Age Tesla weapon shooting speed.
- Cargo bay unloading distance and cargo landing pad count (with Factorio 2.1 and Space Age).
- Scripted Space Age agricultural growth speed and spoilage preservation.

## Contents

[Install & upgrade](#install-and-upgrade) · [Player behavior](#player-behavior) · [Research library](#research-library) · [Technologies added](#research-catalog) · [Startup settings](#startup-settings) · [Troubleshooting](#troubleshooting) · [Save compatibility](#save-compatibility) · [How MIR works](#how-mir-works) · [Technologies model](#cost-model) · [Science packs & labs](#science-packs-and-labs) · [Prototype keynames](#generated-prototype-names) · [Compatibility](#compatibility-specification) · [Repository and branches](#repository-and-branches) · [Developer specdoc](#developer-specification) · [Validation & releases](#validation-and-release-workflow) · [Documentation map](#documentation-map)

**Contributors:** use the [development guide](docs/development.md). Detailed qualification records belong in [developer progress](docs/progress.md).

**Downloads:** [GitHub releases](https://github.com/Julesc013/more-infinite-research/releases) · [Mod Portal](https://mods.factorio.com/mod/more-infinite-research) · [Changelog](CHANGELOG.md) · [Upgrade guide](docs/support.md).

## Install and upgrade

Choose the player ZIP for the running Factorio family from the [published assets](https://github.com/Julesc013/more-infinite-research/releases) or the maintainer's [Mod Portal page](https://mods.factorio.com/mod/more-infinite-research). Normal editions use the packed mod ZIP. The separately labelled Factorio 0.6–Factorio 0.8 best-effort transport archives require extraction; follow the [edition-specific installation limits](docs/support.md#additional-best-effort-historical-builds). GitHub's automatic source archives and the repository root are not installable player packages.

Use a copy of the original save with matching archives and inherited startup settings for the first upgrade. Check earned bonuses, current/queued/suspended work and ownership/caps, then save under a new name and cold-reload that copy. Follow a documented staged route where required; removing MIR or downgrading a resaved factory is not an inferred inverse migration. The [support guide](docs/support.md#first-upgrade) distinguishes accepted observations from intended or unrun candidate routes.

For a local build from current source or an upstream contribution, use the [existing clone/build/PR workflow](docs/development.md#local-development-builds-upstream-changes-and-advanced-forks). A larger distribution number does not make another engine family's ZIP compatible. Reports should include the exact Factorio/MIR versions, mods/settings, relevant log and reproducible save where shareable through [SUPPORT.md](SUPPORT.md).

## Player behavior

- Recipe and fluid-output productivity research for admitted intermediate, logistics, combat, infrastructure, science, and Space Age chains.
- Direct-effect research for cargo logistics, weapon speed, character bonuses, inventory/trash slots, and worker robot battery.
- Manifest-backed stable prototype IDs, governed migrations, lab-aware science selection, bounded limits, and deterministic diagnostics.
- Availability explanations distinguish inactive settings, unavailable content, native ownership and unsupported inputs. Existing research requires a preservation decision rather than a silent omission.
- No blanket “supports every modpack” promise. Every public compatibility claim names an exact target, environment, proposition, and evidence in [the compatibility claims](docs/support.md).

## Research Library

Modern editions provide the MIR shortcut and `/mir-research` browser. Research supports personal search, sorting, filters and hiding; Queue shows native research work; Settings presents effective values and export; Help explains use and availability. Personal views do not change force research. Queue actions use Factorio's native behavior, while startup-profile imports take effect through the normal restart/configuration lifecycle. Use the size buttons in the title bar to enlarge or shrink your Library window; the reset button restores its default size and position without clearing your search or filters.

For reproducible reports, use **Export Settings** for the full selectable MIRSET1 string and settings file, or **Export Diagnostics** in Help for the latest bounded MIR snapshot. Attach `factorio-current.log` separately for complete startup/session failures. Exports are local and do not apply settings or change research; review usernames and paths before sharing. The [diagnostic guide](docs/support.md#safe-diagnosis) explains compact profiles, validation, file locations and the engine-log boundary.

The [MIR API and Lua SDK](docs/api.md) serve extensions and companions. Data-stage helpers publish checked declarations immediately; runtime queries return detached state. Use the documented version/capability subset and timing; do not import private implementation modules or assume every native prototype field is accepted.

## Repository and branches

Player ZIPs contain only admitted Factorio package files. MIR5 exposes the public data module `__more-infinite-research__.api.v1.data` and runtime interface `more-infinite-research.api.v1`; the [MIR API guide](docs/api.md) defines supported capabilities and maturity. The optional Lua SDK, consumer examples, conformance tests, evidence and release tooling stay outside player packages. Historical MEP, API, Inspector and ProcessIR preview assets retain their original maturity and support scope; they are not MIR5 dependencies. See [Support](SUPPORT.md) and the [release runbook](docs/development.md#github-publication-after-a-reviewed-verdict).

`dev` is the MIR 5 integration branch. The project requires review and passing checks before merging a task branch into `dev`. `main` receives the exact reviewed release tree after promotion for its declared maturity; GitHub release metadata distinguishes a community prerelease from stable qualification. Historical releases remain in their preserved Git refs, not alternate editable source roots. See the [repository contract](spec/repository.md) and [development workflow](docs/development.md).

Editable player code lives in the single package-shaped `source` tree. Authored research modules construct detached native technology tables from effective settings and approved compatibility bindings. [data-final-fixes](source/data-final-fixes.lua) composes the selected research and explicit overrides; the [Generator](source/research/generator.lua) validates and publishes the submitted technologies. Runtime effects and the Research Library remain separate. Narrow target differences use `source/platform` and `source/adapters`, presentation uses `source/presentation`, and the public API uses `source/api/v1`. Historical engines select their actual supported capabilities from that shared implementation, with no parallel Factorio 1 source tree. `targets` contains identity and composition records, not editable mod copies. The repository root is not a player package. [tools/package.py](tools/package.py) materializes a selected edition; [tools/release.py](tools/release.py) freezes the normal edition inventory and any explicitly selected best-effort cohort into a new output directory. These build operations establish package identity, not native qualification.

The primary checkout is the normal handoff location: final published ZIPs belong in `dist`, with their release notes and upload text available alongside them. External custody archives retain original evidence; they do not replace delivery into the working checkout. Temporary worktrees need an explicit completion or preservation disposition. Read [Contributing](CONTRIBUTING.md), [Governance](GOVERNANCE.md), and [Project continuity](docs/progress.md) before changing authorities or release state.

## How MIR works

MIR5 constructs authored native technologies with a small deterministic [Generator](source/research/generator.lua). Effective settings and explicit compatibility modules provide the selected data; complete local-family preflight precedes publication. Necessary bounded product collection stays outside the Generator. It does not reconstruct foreign researchability or run a discovery planner during gameplay.

Factorio applies ordinary native research effects. Separate runtime modules handle caps and migration ownership, scripted agriculture/spoilage/repair and personal Library state. The [architecture guide](docs/architecture.md) explains those boundaries and the [target guide](docs/support.md#mir5-editions) explains actual edition subsets. Relevant later data-stage mutations still require correct dependency/load order.

## Cost Model

Generated stream technologies use:

```text
(base_cost + linear_increment * (L - first_level)) * exponential_multiplier^(L - first_level)
```

The first generated level is the anchor. A zero additive increment with multiplier `1` is fixed, a positive increment with multiplier `1` is linear, a zero increment with multiplier above `1` is exponential, and positive values for both produce a hybrid curve. MIR derives that behavior from the numbers; there is no model dropdown.

**Shared stream defaults** are:

| Field | Default |
| --- | --- |
| Enabled | `true` |
| Base cost | `8000` |
| Additive cost per level | `0` |
| Exponential multiplier | `2` |
| Max level | `0` (infinite) |
| Research unit time | `60` seconds |

**Base-technology extensions** start after the existing native chain. Their positive base-cost setting is a **level-1 coefficient**. If the first continuation starts at level `N`, its initial formula value is `base_cost * exponential_multiplier^(N - 1)`. Later levels apply the additive increment and exponential multiplier from that anchor. Setting base cost, exponential multiplier, or research unit time to **`0`** inherits the corresponding native-chain behavior; a modded native chain can supply that baseline. Additive cost per level defaults to `0`.

If a positive base-extension max level is below the first generated continuation level, MIR **skips that extension** instead of creating an impossible capped technology.

## Science Packs and Labs

Factorio 2.1 changed science packs to ordinary item prototypes. MIR therefore treats **labs as the source of truth**:

- **Lab inputs:** reads `data.raw.lab[*].inputs`.
- **Item lookup:** resolves each input through generic item prototype lookup.
- **Official ordering:** orders known vanilla and Space Age packs first.
- **Modded inputs:** appends modded lab inputs alphabetically.
- **Researchability:** validates the final ingredient set against real lab input sets.

If no lab accepts the full selected science-pack set, MIR follows **`mir-lab-incompatibility-policy`**. The default **`reduce`** mode chooses the largest deterministic lab-compatible subset. The **`skip`** mode skips the technology instead. If no valid subset exists, MIR skips the generated technology and logs the reason.

Two startup settings control late-game progression and global science-pack pressure:

- **`ips-require-space-gate`** is **disabled by default**. When enabled, generated technologies require the end-game science unlock as a prerequisite, but their science-pack ingredients are not changed.
- **Science packs for generated technologies** (`mir-science-pack-ingredient-policy`) is **`configured` by default**. It can instead add fixed late-game packs, infer missing official or modded progression packs from the selected science packs, add every official base and Space Age science pack, or add every active lab science pack including compatible modded science packs. Options are ordered from conservative to broad.

For the end-game science gate, MIR uses **promethium science** in Space Age when available. Otherwise it uses **space science** when available.

## Generated Prototype Names

Generated stream technologies use **stable prototype names**:

```text
recipe-prod-<stream-key>-1
```

This naming was preserved for **v2.0.0** even for non-recipe direct-effect streams to avoid migrations. `v2.0.5` intentionally consolidates the old character logistic trash slot stream into character inventory slots and ships a tested JSON migration for that generated technology ID. `v2.1.0` intentionally splits the old stone-product productivity stream into separate landfill, artificial-soil, and molten-metal streams; the old generated stone-product technology ID migrates to the new landfill productivity technology as the closest successor.

Generated base-technology extensions use the **vanilla technology chain name** and **next level**:

```text
<vanilla-technology-name>-<next-level>
```

## Research Catalog

The authored catalogue below describes the research families, tuning and settings maintained for MIR5. Actual output depends on the selected engine capabilities, active content and settings; the [support guide](docs/support.md) records qualification limits. Saved Full and Classic values are compatibility aliases rather than different MIR5 generators. A table entry is not independent proof of a modded profile or save transition.

### Recipe Productivity Streams

These streams generate `change-recipe-productivity` effects for matching recipes. Unless stated otherwise, they use the shared cost defaults, are enabled by default, and match visible non-hidden, non-recycling recipes that output the listed items.

| Stream key | Player-facing research | Targets | Per-level productivity | Notes |
| --- | --- | --- | --- | --- |
| `research_copper` | Copper plate productivity | `copper-plate` | `+10%` | Excludes hidden and recycling recipes. |
| `research_iron` | Iron plate productivity | `iron-plate` | `+10%` | Excludes hidden and recycling recipes. |
| `research_steel` | Steel plate productivity | `steel-plate` | `+10%` | Generates a MIR owner for base-game steel smelting. With Space Age, vanilla `steel-plate-productivity` remains the sole owner for `steel-plate`, `casting-steel`, and safely adopted productivity-allowed steel recipes. |
| `research_gears` | Iron gear wheel productivity | `iron-gear-wheel` | `+10%` | Excludes recipes with scrap ingredients. |
| `research_iron_sticks` | Iron stick productivity | `iron-stick` | `+10%` | Excludes recipes with scrap ingredients. |
| `research_copper_cable` | Copper cable productivity | `copper-cable` | `+10%` | Excludes recipes with scrap ingredients. |
| `research_electronic_circuit` | Electronic circuit productivity | `electronic-circuit` | `+10%` | Adds electromagnetic science when available; excludes scrap inputs. |
| `research_advanced_circuit` | Advanced circuit productivity | `advanced-circuit` | `+10%` | Adds electromagnetic science when available; excludes scrap inputs. |
| `research_processing_unit` | Processing unit productivity | `processing-unit` | `+10%` | Generates when matching visible recipes exist, including without Space Age. Uses the processing unit unlock technology art when available. In Space Age, covered recipes stay with vanilla `processing-unit-productivity`; additional productivity-allowed family recipes are adopted into that vanilla tech when safe. |
| `research_plastic` | Plastic productivity | `plastic-bar` | `+10%` | Adds agricultural science when available. In Space Age, covered recipes stay with vanilla `plastic-bar-productivity`; additional productivity-allowed family recipes are adopted into that vanilla tech when safe. |
| `research_sulfur` | Sulfur productivity | `sulfur` | `+10%` | Adds metallurgic science when available; excludes asteroid ingredients. |
| `research_batteries` | Battery productivity | `battery` | `+10%` | Adds electromagnetic science when available; excludes scrap inputs. |
| `research_explosives` | Explosives productivity | `explosives`, `bio-explosives` | `+10%` | Adds metallurgic science when available. |
| `research_engine` | Engine unit productivity | `engine-unit` | `+10%` | Adds metallurgic science when available. |
| `research_electric_engine` | Electric engine unit productivity | `electric-engine-unit` | `+10%` | Adds electromagnetic science when available. |
| `research_flying_robot_frame` | Flying robot frame productivity | `flying-robot-frame` | `+10%` | Adds electromagnetic science when available. |
| `research_low_density_structure` | Low density structure productivity | `low-density-structure` | `+10%` | Adds metallurgic science when available. In Space Age, covered recipes stay with vanilla `low-density-structure-productivity`; additional productivity-allowed family recipes are adopted into that vanilla tech when safe. |
| `research_rocket_fuel` | Rocket fuel productivity | `rocket-fuel` | `+10%` | Uses the rocket fuel unlock technology art. Adds agricultural science when available. In Space Age, covered recipes stay with vanilla `rocket-fuel-productivity`; additional productivity-allowed family recipes are adopted into that vanilla tech when safe. |
| `research_thruster_fuel_productivity` | Thruster fuel productivity | Recipes outputting `thruster-fuel`, including Space Age basic and advanced thruster fuel | `+10%` | Requires the `thruster-fuel` fluid. Excludes barrel-emptying recipes. Adds space and agricultural science when available. |
| `research_thruster_oxidizer_productivity` | Thruster oxidizer productivity | Recipes outputting `thruster-oxidizer`, including Space Age basic and advanced thruster oxidizer | `+10%` | Requires the `thruster-oxidizer` fluid. Excludes barrel-emptying recipes. Adds space and agricultural science when available. |
| `research_oil_processing_productivity` | Oil processing productivity | `basic-oil-processing`, `advanced-oil-processing`, `coal-liquefaction`, `simple-coal-liquefaction` | `+10%` | Owns multi-output oil-processing recipes as a single process family so heavy oil, light oil, and petroleum gas are not split into competing owners. Adds cryogenic science when available. |
| `research_oil_cracking_productivity` | Oil cracking productivity | `heavy-oil-cracking`, `light-oil-cracking` | `+10%` | Separate from oil processing because cracking recipes are single conversion steps. Uses the oil processing unlock technology art. Adds agricultural science when available. |
| `research_lubricant_productivity` | Lubricant productivity | Recipes outputting `lubricant`, including Space Age `biolubricant` when present | `+10%` | Requires the `lubricant` fluid and excludes barrel-emptying recipes. Adds electromagnetic science when available. |
| `research_sulfuric_acid_productivity` | Sulfuric acid productivity | Recipes outputting `sulfuric-acid`, plus Space Age `acid-neutralisation` and compatible `acid-neutralization` recipes when present | `+10%` | Requires the `sulfuric-acid` fluid, uses sulfuric acid fluid art, and excludes barrel-emptying recipes. Adds metallurgic science when available. |
| `research_air_scrubbing_clean_filter` | Air Scrubbing clean-filter productivity | Exact `atan-pollution-filter` and `atan-spore-filter` recipes | `+5%` | Uses unlock-derived science and prerequisites. Scrubbing, cleaning, recovery, recycling, and environmental-removal recipes are not targeted. |
| `research_ash_separation` | Ash separation productivity | Exact `atan-ash-seperation` recipe | `+5%` | Uses unlock-derived science and prerequisites. Landfill, stone brick, nutrient, foundation, tile, and recovery-style ash sink recipes are not targeted. |
| `research_tungsten` | Tungsten productivity | `tungsten-plate`, `tungsten-carbide` | `+10%` | Adds metallurgic science when available. |
| `research_lithium` | Lithium productivity | `lithium-plate`; lithium from brine | `+10%`; `+5%` | Adds cryogenic science when available. |
| `research_holmium` | Holmium productivity | `holmium-plate` | `+10%` | Generates when matching visible recipes exist; adds electromagnetic science when available. |
| `research_supercapacitor` | Supercapacitor productivity | `supercapacitor` | `+10%` | Generates when matching visible recipes exist; adds electromagnetic science when available. |
| `research_superconductor` | Superconductor productivity | `superconductor` | `+10%` | Generates when matching visible recipes exist; adds electromagnetic science when available. |
| `research_quantum_processor` | Quantum processor productivity | `quantum-processor` | `+10%` | Generates when matching visible recipes exist; adds cryogenic science when available. |
| `research_carbon` | Carbon productivity | carbonic asteroid crushing, advanced carbonic asteroid crushing, and compatible carbon-output recipes; burnt spoilage; coal synthesis | `+10%`; `+5%`; `+2%` | Generates when matching visible recipes exist; adds space science when available. |
| `research_carbon_fiber` | Carbon fiber productivity | `carbon-fiber` | `+10%` | Adds agricultural science when available. |
| `research_ice` | Ice productivity | oxide asteroid crushing, advanced oxide asteroid crushing, and compatible ice-output recipes | `+10%` | Generates when matching visible recipes exist; adds space science when available. |
| `research_bioflux` | Bioflux productivity | `bioflux` | `+10%` | Generates when matching visible recipes exist; adds agricultural science when available. |
| `research_bacteria_cultivation` | Bacteria cultivation productivity | iron bacteria cultivation; copper bacteria cultivation | `+10%` | Uses bacteria cultivation technology art. Adds agricultural and cryogenic science when available. Excluded from Breeding productivity so it has a dedicated owner. |
| `research_breeding` | Breeding productivity | `raw-fish`, `biter-egg`, `pentapod-egg`; recipe names matching cultivation, culture, or breeding, except dedicated bacteria cultivation recipes | `+10%` | Adds agricultural and cryogenic science when available. Pentapod egg's seed input remains excluded from productivity by Space Age. Category-only biochamber matching is intentionally avoided. |
| `research_nutrients` | Nutrients productivity | exact `nutrients-from-yumako-mash`, `nutrients-from-bioflux`, and `nutrients-from-biter-egg` recipes | `+10%` | Default on with Space Age. Deliberately excludes spoilage recovery, fish, ash sinks, and broad third-party nutrient matches. Adds agricultural and cryogenic science when available. |
| `research_capture_robot_rockets` | Capture bot rocket productivity | exact `capture-robot-rocket` recipe | `+10%` | Default on with Space Age. Grants exact recipe productivity permission before planning and adds military and agricultural science when available. |
| `research_grenades` | Grenade productivity | `grenade`; `cluster-grenade` | `+10%`; `+5%` | Adds military and space science when available. |
| `research_walls` | Wall productivity | `stone-wall`; `gate` | `+10%`; `+5%` | Uses the gate technology art. Adds military and space science when available. |
| `research_landfill` | Landfill productivity | `landfill`; `foundation`; `ice-platform`; `space-platform-foundation` | `+10%`; `+5%`; `+2%`; `+1%` | Uses landfill technology art. Grants exact Space Age platform recipe productivity permission before planning. Adds metallurgic and space science when available; excludes scrap inputs. |
| `research_artificial_soil` | Artificial soil productivity | artificial yumako/jellynut soil and compatible artificial soil patterns; overgrowth yumako/jellynut soil and compatible overgrowth soil patterns | `+10%`; `+5%` | Uses artificial soil technology art. Adds agricultural and space science when available. |
| `research_molten_metals` | Molten metals productivity | molten iron/copper from lava; iron/copper ore melting | `+10%`; `+5%` | Uses foundry technology art. Adds metallurgic science when available; excludes scrap inputs. |
| `research_rails` | Rail productivity | `rail`; Elevated Rails `rail-support`; Elevated Rails `rail-ramp` when present | `+10%`; `+5%`; `+2%` | Rail matching is strict so rail-like unrelated outputs are not caught. Prefers Elevated Rails technology art when available, with the rail item as fallback. |
| `research_concrete` | Concrete productivity | `stone-brick`; concrete/hazard concrete; refined concrete/refined hazard concrete | `+10%`; `+5%`; `+2%` | Adds space science when available; excludes scrap inputs. |
| `research_furnace` | Furnace productivity | stone furnace; steel furnace; electric furnace; foundry | `+20%`; `+10%`; `+5%`; `+2%` | Adds metallurgic science when available. |
| `research_mining_drill` | Mining-drill manufacturing productivity | burner mining drill, electric mining drill, big mining drill, Space Exploration area mining drill and core miner, Omega-style and broader modded `*-mining-drill` / `*-drill` outputs | `+20%`, `+10%`, `+5%` | Improves crafting drill items. Resource extraction uses native mining productivity and the upstream miner's rules. Adds metallurgic science when available. Modded drill outputs fall into the high-tier `+5%` bucket unless matched by an earlier exact tier. |
| `research_electric_energy` | Electric energy productivity | solar panel/accumulator; Advanced Solar HR advanced, elite, and ultimate tiers | `+10%`; `+5%`; `+2%`; `+1%` | Adds electromagnetic science when available. |
| `research_bullets` | Bullet productivity | firearm magazine/shotgun shell; piercing ammo; uranium ammo; plutonium/tungsten patterns | `+10%`; `+5%`; `+2%`; `+1%` | Adds military and space science when available. |
| `research_heavy_ammo` | Cannon shell productivity | cannon shell; explosive cannon shell; uranium shells; artillery shell, railgun ammo, and modded shell/ammo patterns | `+10%`; `+5%`; `+2%`; `+1%` | Adds military, metallurgic, and space science when available. Covers ammo recipes only; artillery turrets, artillery wagons, railgun turrets, and other machines are intentionally left for a separate future systems/productivity decision. |
| `research_rockets` | Rocket productivity | rocket; explosive rocket; atomic bomb; plutonium bomb patterns | `+10%`; `+5%`; `+2%`; `+1%` | Adds agricultural and military science when available. |
| `research_armor_components` | Armor component productivity | armor/armour plating and plate patterns | `+5%`; `+2%` | Adds military, metallurgic, and space science when available. |
| `research_modules` | Module productivity | tier 1 modules; tier 2 modules; tier 3 modules, including quality modules when present | `+10%`; `+5%`; `+2%` | Adds cryogenic science when available. |
| `research_belts` | Transport belt productivity | yellow, red, blue, turbo, and hyper belt/underground/splitter/loader families, including AAI-style loader recipe IDs when visible | `+10%`; `+5%`; `+2%`; `+1%`; `+0.5%` | Adds space science when available. Loader recipes are treated as logistics crafting productivity, not loader behavior or operating-mode changes. |
| `research_inserters` | Inserter productivity | basic/burner; fast/long-handed; bulk; stack inserters | `+10%`; `+5%`; `+2%`; `+1%` | Adds space science when available. |
| `research_science_pack_productivity` | Science pack productivity | vanilla and Space Age science packs, plus active modded lab inputs such as ATAN-style Nuclear Science packs | `+10%` | Recipe productivity for producing science packs. Dynamic modded targets use active lab inputs and unlock-derived prerequisites. Krastorio 2 `2.1.4` with Space Exploration `0.7.63` uses named recipes. Its Matter Tech Card recipe is eligible, and upstream excludes Advanced and Singularity card recipes from productivity. Uses vanilla `research-productivity` art when present and the white space-science technology art as the base-game fallback. Research unit time default is `120` seconds. |

### Direct-Effect And Scripted Streams

These streams generate infinite technologies with direct Factorio technology modifiers or visible scripted-effect placeholders. Scripted effects are handled in `control.lua` and remain event-driven.

Spoilage preservation and agricultural growth speed are enabled by default. Spoilage preservation remains a factory-disruptive risky technology because its global effect can alter factory timing while existing spoilable stacks may retain current deadlines. Its risk classification, first-bucket settings order, and automatic tooltip warning are independent of its enable default. Agricultural growth speed's bounded first slice applies only to newly planted agricultural tower crops. Stronger existing-save, reversal, disabling, and multi-force claims still require the named manual save matrix.

| Stream key | Research | Effect | Default | Gates and notes |
| --- | --- | --- | --- | --- |
| `research_spoilage_preservation` | Spoilage preservation | Scripted global spoil time modifier through a `nothing` technology effect | `+1%` spoil time per completed level, capped by Factorio's global spoil-time range | Enabled by default but classified as factory-disruptive and automatically warned. Requires Space Age and spoilage; its research cost includes space, agricultural, and cryogenic science. Uses the highest completed level across non-enemy/non-neutral forces. No inventory or item-stack scan. |
| `research_agricultural_growth_speed` | Agricultural growth speed | Scripted `on_tower_planted_seed` adjustment of plant `tick_grown` through a `nothing` technology effect | `+1%` growth speed per completed level, capped at `10x` | Enabled by default as a special Space Age technology. Requires Space Age and agricultural science; its research cost also includes electromagnetic and cryogenic science when available. Applies to newly planted agricultural tower plants in this first slice; existing farms are not globally rescanned. |
| `research_lab_productivity` | Research productivity | `laboratory-productivity` | `+10%` lab research productivity per level | Base-game equivalent of Space Age's native `research-productivity` chain. Generates only when no effect-proven infinite `research-productivity` or `laboratory-productivity-4` lab-productivity owner is present, so existing native lab-productivity owners keep their chain. Uses Military science pack technology art as the base-game icon. |
| `research_cargo_bay_unloading_distance` | Cargo bay unloading distance | `max-cargo-bay-unloading-distance` | `+10` tiles per level | Requires Space Age plus the `landing-pad-unloading-bay` item and technology. Uses the unloading bay unlock technology art. Uses all official base and Space Age science packs, not modded science packs. Base cost `100000`, growth `3`, time `120`. |
| `research_cargo_landing_pad_count` | Cargo landing pad count | `cargo-landing-pad-count` | `+1` landing pad per surface per level | Requires Space Age plus the `cargo-landing-pad` item and `rocket-silo` technology. Enabled by default as a deliberately expensive late-game sink; disable it if the extra landing-pad capacity is not wanted. Uses Space platform technology art. Uses all official base and Space Age science packs, not modded science packs. Base cost `1000000`, growth `10`, time `240`. |
| `research_rocket_shooting_speed` | Rocket shooting speed | `gun-speed` for `rocket` ammo category | `+10%` speed per level | Base cost `60`, growth `1.5`. Uses a base-game rocketry icon and electromagnetic science when available. |
| `research_cannon_shooting_speed` | Cannon shooting speed | `gun-speed` for `cannon-shell` ammo category | `+10%` speed per level | Base cost `60`, growth `1.5`. Uses the cannon shell item icon and electromagnetic science when available. |
| `research_flamethrower_shooting_speed` | Flamethrower shooting speed | `gun-speed` for `flamethrower` | `+10%` speed per level | Base cost `60`, growth `1.5`. |
| `research_electric_shooting_speed` | Electric shooting speed | `gun-speed` for `electric` and, when Space Age is active, `tesla` | `+10%` speed per level | Uses the Space Age electric-weapons-damage texture when available and falls back to discharge defense in vanilla so it has a valid icon and description without Space Age. The generator filters unavailable ammo categories, so vanilla keeps discharge-defense-style `electric` coverage and Space Age also covers Tesla guns and Tesla turrets through `tesla`. Base cost `60`, growth `1.5`. |
| `research_character_mining_speed` | Character mining speed | `character-mining-speed` | `+5%` per level | Uses utility, military, agricultural, and electromagnetic science when available. |
| `research_character_crafting_speed` | Character crafting speed | `character-crafting-speed` | `+5%` per level | Uses utility, military, agricultural, and electromagnetic science when available. |
| `research_character_walking_speed` | Character walking speed | `character-running-speed` | `+5%` per level | Uses utility, military, agricultural, and electromagnetic science when available. |
| `research_character_reach` | Character reach bonus | reach, build distance, resource reach, and item drop distance | `+10` each per level | Enabled by default. Uses the character mining speed pickaxe icon and available late-game science packs. |
| `research_inventory_capacity` | Character inventory slots | `character-inventory-slots-bonus`; `character-logistic-trash-slots` | `+1` inventory slot and `+1` logistic trash slot per level | Growth factor default `1.10`. |
| `research_robot_battery` | Worker robot battery | `worker-robot-battery` | `+10%` per level | Growth factor default `1.2`. Skips when Better Bot Battery-style `worker-robots-battery-6` exists as an infinite native `worker-robot-battery` owner with its expected value. |

### Vanilla Base-Technology Extensions

From 5.0.60 on Factorio 1.0, 1.1, 2.0 and 2.1, MIR extends selected native research chains from the first connected level after the finite research. A mod that validly extends the chain can move MIR's starting level without changing its settings. When another mod already provides a compatible infinite owner, that mod controls the research and MIR's continuation settings do not apply. Early historical editions have the reduced behavior described in the [edition guide](docs/support.md#mir5-editions).

| Base technology | Enabled by default | Base cost | Growth | Time | Science behavior | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| `braking-force` | Yes | `115` | `1.333` | `60` | Inherit vanilla chain and add space science when available. | Copies vanilla braking effects. |
| `research-speed` | Yes | `60` | `1.5` | `120` | Inherit vanilla chain and add all active lab science packs. | Extends lab research speed. |
| `worker-robots-storage` | Yes | `200` | `1.5` | `60` | Inherit vanilla chain and add electromagnetic science when available. | Skips if an equivalent infinite extension already exists. |
| `inserter-capacity-bonus` | Yes | `200` | `3.333` | `60` | Inherit vanilla chain and add agricultural science when available. | Uses `+2` non-bulk and `+4` bulk/stack increments by default. Extra capacity can change hand-stack counts expected by circuits and blueprints. |
| `weapon-shooting-speed` | Yes | `60` | `1.5` | `120` | Inherit vanilla chain and add military and space science when available. | MIR can omit rocket and cannon-shell effects from its own infinite continuation when eligible dedicated research supplies them. Finite native rows keep their effects. |
| `laser-shooting-speed` | Yes | `60` | `1.5` | `120` | Inherit vanilla chain and add military and space science when available. | Copies vanilla laser speed effects. |

On stock Factorio 2.1, inserter capacity level 8 costs 914,488 research units by default. For a new world, [inherit the preceding prices](docs/support.md#inserter-capacity-prices) to start at about 900 units. Finish any paid inserter research before lowering the price on an existing save.

If exact inserter hand counts matter, turn off the **Infinite inserter capacity** enable switch in startup settings (`mir-enable-inserter-capacity-bonus`) before opening a copy of your save. Check any existing bonus and affected designs on that copy. Factorio 0.13 and 0.14 provide fixed finite research rows without this switch.

## Startup Settings

MIR5 resolves effective native startup values and imported profiles before construction. Each admitted research family keeps its stable setting IDs, defaults and zero/inherit meanings. Compatibility bindings, native ownership, prototype overrides and scripted effects consume those effective values through their own bounded paths; no hidden compiler mode selects a second research product.

Historical editions retain their actual reduced capabilities. The deprecated **Compiler profile** setting remains hidden where its published identity must be preserved; old Full/Classic values do not select separate generators. Earlier incomplete definitions cannot reconstruct levels or bonuses already erased by resaving a factory. Preserve an untouched backup and follow the named upgrade route.

All settings are **startup settings**. Changing them requires a restart and affects all players in multiplayer. Profile export does not silently change the current game configuration. Exact setting availability depends on the selected edition.

### Settings Guide

Recommended default:

- Use the shipped enable defaults. Availability depends on the selected edition and content.
- Spoilage preservation and agricultural growth speed are enabled by default; spoilage remains risk-classified and both settings and technology tooltips warn about its existing-save behavior.
- Diagnostics stay disabled unless you are troubleshooting a report.

Conservative setup:

- Generated productivity streams stay enabled where their recipes and labs are valid.
- Disable MIR vanilla-chain continuations you do not want to extend.
- Disable Cargo landing pad count if you do not want its deliberately expensive extra Space Age logistics capacity.
- Keep Spoilage preservation disabled; disable Agricultural growth speed if you do not want its newly planted crop adjustment.
- Use science pack policy `configured`.

Megabase setup:

- Keep most generated streams enabled.
- Keep max level at `0` for infinite progression.
- Consider **Science packs for generated technologies** values `space-age-progression`, `official-progression`, `mod-progression`, or `all-official` if you want higher-end science sinks without forcing every active modded pack into every technology.
- Use **Lab compatibility for generated technologies** value `reduce` for broad modpack compatibility.

Modpack compatibility setup:

- Start with **Science packs for generated technologies** value `configured`.
- Use **Lab compatibility for generated technologies** value `reduce`.
- Enable `Log generated and skipped technologies` only while troubleshooting.
- Enable `Log recipes matched by productivity technologies` only when reporting missing or duplicate productivity chains.

Debug/reporting setup:

- Enable `Log generated and skipped technologies`, load once, then attach the Factorio log.
- Enable `Log recipes matched by productivity technologies` for recipe-productivity matching issues.
- Enable `Log scripted spoilage and agriculture effects` only for scripted spoilage/agriculture issues.

### Technology Enablement

Each generated stream or base-game continuation has one enable checkbox. That checkbox is the source of truth for both data-stage technology generation and control-stage scripted effects. Use the supported profile import and export workflow to share startup configuration.

### What `0` Means

Generated research lines:

- Max level `0` means infinite.
- Research unit time `0` means use MIR's default for that generated technology.
- First-level cost and cost multiplier must be positive.

Vanilla continuations:

- First-level cost `0` means inherit from the vanilla chain when possible.
- Cost multiplier `0` means inherit from the vanilla chain when possible.
- Research unit time `0` means inherit from the vanilla chain when possible.
- Max level `0` means infinite. Use the enable switch to turn off new research, since the effect-per-level setting takes a positive value.

`Research unit time` is Factorio's seconds-per-research-unit value. It is not total completion time; total time also depends on research units, labs, lab speed, and modules.

### Global Settings

| Setting | Type | Default | Description |
| --- | --- | --- | --- |
| `ips-require-space-gate` | bool | `false` | Adds the end-game science unlock as a prerequisite without changing science-pack ingredients. Uses promethium science in Space Age when available, otherwise space science. |
| `mir-science-pack-ingredient-policy` | string | `configured` | Chooses how MIR adds science packs to generated technologies. Options are ordered from conservative to broad: `configured`, `space`, `space-and-promethium`, `space-age-progression`, `official-progression`, `mod-progression`, `all-official`, `all`. |
| `mir-prefer-this-mod-for-competing-techs` | bool | `true` | For admitted Factorio 2.0 providers, prefer MIR's complete replacement coverage; only untouched, unearned initial competing rows may be suppressed reversibly. Earned/current/queued/partial work and foreign identities are retained. Disable to release only suppression recorded as MIR's own. |
| `mir-adjust-vanilla-weapon-speed-techs` | string | `only-when-dedicated-tech-enabled` | Removes rocket and cannon-shell bonuses from MIR's generated general continuation only when an enabled, reachable infinite technology provides the exact replacement effect. Finite vanilla technologies are never stripped. Existing saved startup choices are not rewritten. Allowed values: `off`, `only-when-dedicated-tech-enabled`, `always`. |
| `mir-pipeline-extent-multiplier` | string/dropdown | `100%` | Strictly opt-in startup-only multiplier for recognized fluid box pipeline extent fields across prototypes, not only pipe entities. When a box omits its own extent, scaling uses the current native utility default. At `100%`, MIR does not load the pipeline pass, scan fluid boxes, or change prototypes. Allowed values: `25%`, `50%`, `75%`, `100%`, `125%`, `150%`, `200%`, `250%`, `300%`, `400%`, `500%`, `750%`, `1000%`. The [smallest connected fluid-box extent](https://lua-api.factorio.com/latest/types/FluidBox.html#max_pipeline_extent) limits the network. Non-`100%` values are experimental and can affect machines, tanks, thrusters, and modded prototypes that define fluid boxes. |
| `mir-enable-passive-repair` | bool | `false` | Optional free wall/gate regeneration on Factorio 2.0/Factorio 2.1 after 10 seconds without damage. Tracks newly damaged entities owned by the player force or its mutual allies: up to 256 pending, 8 service visits each second, at most 1 health per visit. Large queues repair more slowly. Uses no repair packs, does not change maximum health, and never revives destroyed entities. Restart after changing this setting. |
| `mir-debug-generation-report` | bool | `false` | Writes per-technology availability/reason, science amounts, prerequisites, effect count, lab/science outcome and icon source for MIR's local science pass. These diagnostics do not establish final publication or later-mod behavior. |
| `mir-debug-recipe-matches` | bool | `false` | Writes matched recipe names for each generated productivity stream. Useful for mod compatibility reports, but noisy in large mod packs. |
| `mir-debug-scripted-effects` | bool | `false` | Writes runtime log entries when scripted technologies recompute global or event-driven effects. |
| `mir-lab-incompatibility-policy` | string | `reduce` | When no active lab accepts the selected packs, `reduce` can use a researchable subset. `skip` and `engine-default` leave the technology unavailable when no lab can research the exact set. |

### Per-Stream Settings

Every generated stream receives:

| Setting pattern | Type | Default source | Meaning |
| --- | --- | --- | --- |
| `ips-enable-<stream-key>` | bool | stream/defaults/shared | Enables or disables generation for the stream. Scripted streams use the same checkbox for their runtime effect. |
| `ips-cost-base-<stream-key>` | int, min `1` | stream/defaults/shared | First-level research unit base cost. |
| `ips-cost-linear-increment-<stream-key>` | int, min `0` | stream/defaults/shared | Research units added per level before exponential multiplication. `0` preserves existing curves by default. |
| `ips-cost-growth-<stream-key>` | double, `1..1000` in MIR5 | stream/defaults/shared | Exponential multiplier between levels. `1` selects fixed or linear behavior. The stable ID is unchanged. |
| `ips-max-level-<stream-key>` | int, min `0` | stream/defaults/shared | `0` means infinite; positive values cap the stream. |
| `ips-research-time-<stream-key>` | int, min `0` | stream/defaults/shared | Seconds per research unit. `0` uses the configured default for that stream. |
| `ips-effect-per-level-<stream-key>` | number | stream/defaults/shared | Sets the base-tier per-level effect. Percentage effects use percentage points. Counts and distances use native units. Related tiers scale proportionally. |

MIR5 exposes the existing cost-construction ceiling of `1000` in both `ips-cost-growth-*` and native `mir-cost-growth-*` setting bounds. Native `mir-*` growth retains `0` for inheritance. This deliberately tightens the earlier unbounded setting prototypes so they cannot offer a value that the cost builder rejects; names and defaults remain unchanged.

Per-stream effective defaults and exceptions:

The following generated table and its generator command are retained MIR4 baseline documentation. MIR5 effective settings are authored in [research/settings.lua](source/research/settings.lua) and [historical settings](source/research/historical_settings.lua); the retired README-generation script is not a current command.

<!-- BEGIN GENERATED MIR STREAM DEFAULTS -->
This package-excluded effective-default table is generated from `source/prototypes/mir/settings/defaults.lua`; run `./scripts/Update-MIRREADMEStreamDefaults.ps1` after changing stream defaults. It includes every stream with an explicit user-facing default override or a top-priority settings row.

| Stream | Enabled | Base cost | Growth | Time | Max |
| --- | --- | ---: | ---: | ---: | --- |
| Shared stream default | Yes | `8000` | `2` | `60` | Infinite |
| `research_spoilage_preservation` | Yes | `50000` | `1.5` | `120` | Infinite |
| `research_agricultural_growth_speed` | Yes | `40000` | `1.5` | `90` | Infinite |
| `research_inventory_capacity` | Yes | `8000` | `1.10` | `60` | Infinite |
| `research_robot_battery` | Yes | `8000` | `1.2` | `60` | Infinite |
| `research_breeding` | Yes | `8000` | `2` | `60` | Infinite |
| `research_cargo_bay_unloading_distance` | Yes | `100000` | `3` | `120` | Infinite |
| `research_cargo_landing_pad_count` | Yes | `1000000` | `10` | `240` | Infinite |
| `research_lab_productivity` | Yes | `1000` | `1.2` | `120` | Infinite |
| `research_ash_separation` | Yes | `8000` | `2` | `90` | Infinite |
| `research_science_pack_productivity` | Yes | `8000` | `2` | `120` | Infinite |
| `research_character_reach` | Yes | `8000` | `2` | `60` | Infinite |
| `research_rocket_shooting_speed` | Yes | `60` | `1.5` | `60` | Infinite |
| `research_cannon_shooting_speed` | Yes | `60` | `1.5` | `60` | Infinite |
| `research_flamethrower_shooting_speed` | Yes | `60` | `1.5` | `60` | Infinite |
| `research_electric_shooting_speed` | Yes | `60` | `1.5` | `60` | Infinite |
<!-- END GENERATED MIR STREAM DEFAULTS -->

### Base-Extension Settings

Configurable native continuations use the following settings.

| Setting pattern | Type | Meaning |
| --- | --- | --- |
| `mir-enable-<technology>` | bool | Enables or disables the infinite continuation. |
| `mir-cost-base-<technology>` | int, min `0` | Level-1 cost coefficient. `0` inherits it from the native chain; a positive value is multiplied by growth raised to `first_continuation_level - 1` to obtain the first continuation's formula value. |
| `mir-cost-linear-increment-<technology>` | int, min `0` | Research units added per continuation level before exponential multiplication. `0` means no additive growth. |
| `mir-cost-growth-<technology>` | double, min `0` | `0` derives the exponential multiplier from the vanilla chain; positive values override it. The stable ID is unchanged. |
| `mir-max-level-<technology>` | int, min `0` | `0` means infinite; positive values cap the generated continuation. |
| `mir-research-time-<technology>` | int, min `0` | `0` reuses vanilla research unit time; positive values override seconds per unit. |
| `mir-effect-per-level-<technology>` | number | Sets the per-level effect of MIR's continuation. Percentage effects use percentage points. Counts and distances use native units. Related effects scale from the native baseline. |

## Compatibility Specification

MIR5 uses explicit bindings for known Base/Space Age and modded semantics, with bounded product collection for declared families. It validates consumed native fields and accepting labs rather than recursively certifying every foreign technology or factory. Admitted engine/mod/settings combinations and their observed startup, effect, save and client results are distinct; see [tested mod combinations and recovery](docs/support.md#tested-mod-combinations) and [the compatibility contract](spec/compatibility.md).

An absent optional integration stays inactive. Unknown unowned content is left alone. Equivalent native defaults and unrelated fields must not cause unnecessary rejection, while an unsafe write or disappearing historical research needs an explicit preservation decision before publication. No universal arbitrary-mod or fork-coexistence guarantee follows from this design.

## Developer Specification

Edit the single `source/` tree: `research/` owns construction and settings, `compatibility/` owns known bindings, `overrides/` owns opt-in prototype changes, and `runtime/` owns lifecycle, scripted effects and Library behavior. `api/v1` is the public API boundary. `targets/` selects metadata and capability adapters; it is not another editable mod tree. See [source responsibilities](source/README.md), [development](docs/development.md) and the [API guide](docs/api.md).

## Validation and Release Workflow

For current MIR5 work, inspect the ordered verification plan and run the narrowest affected controls. The complete host driver needs an explicit pinned Lua5.2 runtime; native scenarios use their exact engine, direct archive library and exclusive ownership as described in the [development guide](docs/development.md).

```powershell
.\tests\Test-MIR5HostControls.ps1 -Plan
python -B tools/check_repository.py
.\tests\Test-MIR5HostControls.ps1 -LuaRuntimeDir <pinned-Lua-runtime-directory>
$mirBuildRevision = '<full-commit>'
$mirBuildVersion = (git show "${mirBuildRevision}:source/info.json" | ConvertFrom-Json).version
python -B tools/package.py --source source --target f210 --revision $mirBuildRevision --output "build/packages/more-infinite-research_$mirBuildVersion.zip"
```

Host checks and package construction do not publish or qualify gameplay. Follow the [release procedure](docs/development.md#github-publication-after-a-reviewed-verdict) after the acceptance gates for the declared release maturity pass. A prerelease can disclose unfinished qualification; stable releases require complete applicable feature, preservation, performance and delivery acceptance.

## Documentation Map

| Topic | Guide |
| --- | --- |
| Player help and edition limits | [Support and upgrade guide](docs/support.md) · [Report a problem](SUPPORT.md) |
| Documentation and architecture | [Documentation index](docs/README.md) · [Architecture](docs/architecture.md) |
| Companion mods and developers | [MIR API](docs/api.md) · [Development workflow](docs/development.md) · [Specifications](spec/README.md) |
| Releases and qualification | [Changelog](CHANGELOG.md) · [Progress](docs/progress.md) · [Roadmap](docs/roadmap.md) · [Next work](docs/todo.md) |

## Troubleshooting

For missing or unresearchable research, first check its enable setting, edition/content prerequisites and whether one active lab accepts its full science vector. On modern editions the Library can explain availability without changing research state. Enable `mir-debug-generation-report` for a controlled load and retain the complete Factorio log, including MIR's technology/availability/reason diagnostics; wording and fields differ between releases.

For unexpected recipe productivity, enable `mir-debug-recipe-matches`, inspect the selected recipe list and check output identities, hidden/recycling exclusions and data-stage load order. Another mod may change the recipe after MIR runs. Use `mir-debug-scripted-effects` for the supported scripted-effect diagnostics. Include the selected edition, exact archives, settings, reproduction steps and protected save through [SUPPORT.md](SUPPORT.md); do not repeatedly risk the only copy of a factory.

For a researched planet that remains locked, MIR preserves ambiguous mod intent. The [one-time recovery guidance](docs/support.md#researched-planet-still-locked) provides an explicit selected-force/location repair; unknown old histories remain unverified rather than automatically rewritten.

## Save Compatibility

- Back up your save and matching mods/settings before upgrading. The [upgrade guide](docs/support.md#first-upgrade) lists supported paths and precautions; the [migration contract](spec/migrations.md) contains developer requirements.
- After upgrading a copy, check earned bonuses, current and queued research, then save and reload it. A successful load alone does not establish that all progress was retained.

The following named historical transitions keep their original scope.

MIR 4.1 was qualified against each target’s exact 4.0 predecessor, including load, save, and two reloads with retained research and runtime state. Keep the package matched to the running Factorio line and review the target README before upgrading. The following older stable-ID transitions remain part of save continuity.

No generated prototype IDs were renamed for **`v3.0.5`**. The convergence work preserves existing generated IDs and persisted-state schemas and does not require a new migration.

No generated prototype IDs were renamed for **`v2.0.0`**. **No migration is required** from `v1.2.9`.

`v2.0.5` includes a JSON migration from `recipe-prod-research_character_trash_slots-1` to `recipe-prod-research_inventory_capacity-1` so old trash-slot progress moves into the *combined inventory/trash research*.

`v2.1.0` includes a JSON migration from `recipe-prod-research_stone_products-1` to `recipe-prod-research_landfill-1` so old stone-product progress moves to the closest successor after landfill, artificial soil, and molten metals become *separate research lines*.

## Contributing and License

For current MIR5 documentation, edit the source page/front matter and run the repository checker described in [Development](docs/development.md); historical generated MIR4 indexes are preserved by their original Git refs.

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [AGENTS.md](AGENTS.md) before changing source or generated references. Preserve the README’s badges, research catalog, settings explanations, and troubleshooting detail when updating it. Documentation uses front matter and one logical line per paragraph. Use existing owners for generated files; do not hand-edit the native changelog projection or recreate retired indexes.

For support, include your MIR distribution, Factorio version, mod list, reproduction steps, and relevant diagnostics through [SUPPORT.md](SUPPORT.md). Use [SECURITY.md](SECURITY.md) for private vulnerability reports.

Jules Carboni, 2026.

More Infinite Research is licensed under the [Mozilla Public License 2.0](LICENSE).
