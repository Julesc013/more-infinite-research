-- Stable F210 setting identity and tuning, recorded as compact authored intent.
-- Field bounds come from research.settings; this file carries only family
-- defaults, display order, target visibility, and exact descriptions.
local M = {streams = {}, options = {
  {
    name = "ips-require-space-gate",
    type = "bool-setting",
    default_value = false,
    order = "a-0-010",
    localised_name = {"mod-setting-name.ips-require-space-gate"},
    localised_description = {"mod-setting-description.ips-require-space-gate"},
  },
  {
    name = "mir-adjust-vanilla-weapon-speed-techs",
    type = "string-setting",
    default_value = "only-when-dedicated-tech-enabled",
    allowed_values = {"off", "only-when-dedicated-tech-enabled", "always"},
    order = "a-1-010",
    localised_name = {"mod-setting-name.mir-adjust-vanilla-weapon-speed-techs"},
    localised_description = {"mod-setting-description.mir-adjust-vanilla-weapon-speed-techs"},
  },
  {
    name = "mir-automatic-compiler-mode",
    type = "string-setting",
    default_value = "safe-attach",
    allowed_values = {"off", "report", "safe-attach", "exact-pack", "safe-generate"},
    hidden = true,
    order = "a-0-038",
    localised_name = {"mod-setting-name.mir-automatic-compiler-mode"},
    localised_description = {"mod-setting-description.mir-automatic-compiler-mode"},
  },
  {
    name = "mir-automatic-create-research",
    type = "bool-setting",
    default_value = false,
    order = "a-0-034",
    localised_name = {"mod-setting-name.mir-automatic-create-research"},
    localised_description = {"mod-setting-description.mir-automatic-create-research"},
  },
  {
    name = "mir-automatic-productivity-action",
    type = "string-setting",
    default_value = "apply",
    allowed_values = {"disabled", "preview", "apply"},
    order = "a-0-032",
    localised_name = {"mod-setting-name.mir-automatic-productivity-action"},
    localised_description = {"mod-setting-description.mir-automatic-productivity-action"},
  },
  {
    name = "mir-automatic-require-reviewed-data",
    type = "bool-setting",
    default_value = true,
    order = "a-0-036",
    localised_name = {"mod-setting-name.mir-automatic-require-reviewed-data"},
    localised_description = {"mod-setting-description.mir-automatic-require-reviewed-data"},
  },
  {
    name = "mir-compiler-profile",
    type = "string-setting",
    default_value = "full",
    allowed_values = {"full", "classic"},
    hidden = true,
    order = "a-000-compiler-profile",
    localised_name = {"mod-setting-name.mir-compiler-profile"},
    localised_description = {"mod-setting-description.mir-compiler-profile"},
  },
  {
    name = "mir-debug-generation-report",
    type = "bool-setting",
    default_value = false,
    order = "a-8-010",
    localised_name = {"mod-setting-name.mir-debug-generation-report"},
    localised_description = {"mod-setting-description.mir-debug-generation-report"},
  },
  {
    name = "mir-debug-recipe-matches",
    type = "bool-setting",
    default_value = false,
    order = "a-8-020",
    localised_name = {"mod-setting-name.mir-debug-recipe-matches"},
    localised_description = {"mod-setting-description.mir-debug-recipe-matches"},
  },
  {
    name = "mir-debug-scripted-effects",
    type = "bool-setting",
    default_value = false,
    order = "a-8-030",
    localised_name = {"mod-setting-name.mir-debug-scripted-effects"},
    localised_description = {"mod-setting-description.mir-debug-scripted-effects"},
  },
  {
    name = "mir-enable-passive-repair",
    type = "bool-setting",
    default_value = false,
    order = "a-7-020",
    localised_name = {"mod-setting-name.mir-enable-passive-repair"},
    localised_description = {"mod-setting-description.mir-enable-passive-repair"},
  },
  {
    name = "mir-lab-incompatibility-policy",
    type = "string-setting",
    default_value = "reduce",
    allowed_values = {"reduce", "skip", "engine-default"},
    order = "a-0-030",
    localised_name = {"mod-setting-name.mir-lab-incompatibility-policy"},
    localised_description = {"mod-setting-description.mir-lab-incompatibility-policy"},
  },
  {
    name = "mir-max-level-worker-robots-speed",
    type = "int-setting",
    default_value = 0,
    minimum_value = 0,
    maximum_value = 2147483647,
    order = "b-050-worker-robot-speed-base-worker-robots-speed-4",
    localised_name = {"mod-setting-name.mir-max-level-worker-robots-speed"},
    localised_description = {"mod-setting-description.mir-max-level-worker-robots-speed"},
  },
  {
    name = "mir-pipeline-extent-multiplier",
    type = "string-setting",
    default_value = "100",
    allowed_values = {"1000", "750", "500", "400", "300", "250", "200", "150", "125", "100", "75", "50", "25"},
    order = "a-1-030",
    localised_name = {"mod-setting-name.mir-pipeline-extent-multiplier"},
    localised_description = {"mod-setting-description.mir-pipeline-extent-multiplier"},
  },
  {
    name = "mir-prefer-this-mod-for-competing-techs",
    type = "bool-setting",
    default_value = true,
    order = "a-0-040",
    localised_name = {"mod-setting-name.mir-prefer-this-mod-for-competing-techs"},
    localised_description = {"mod-setting-description.mir-prefer-this-mod-for-competing-techs"},
  },
  {
    name = "mir-productivity-cap-self-recycling-only",
    type = "bool-setting",
    default_value = false,
    order = "a-2-017",
    localised_name = {"mod-setting-name.mir-productivity-cap-self-recycling-only"},
    localised_description = {"mod-setting-description.mir-productivity-cap-self-recycling-only"},
  },
  {
    name = "mir-prototype-efficiency-cap",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"saving-9999", "saving-999", "saving-99", "saving-95", "saving-90", "engine-default", "saving-75", "saving-50", "saving-25"},
    order = "a-2-020",
    localised_name = {"mod-setting-name.mir-prototype-efficiency-cap"},
    localised_description = {"mod-setting-description.mir-prototype-efficiency-cap"},
  },
  {
    name = "mir-prototype-pollution-cap",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"saving-9999", "saving-999", "saving-99", "saving-95", "saving-90", "engine-default", "saving-75", "saving-50", "saving-25"},
    order = "a-2-030",
    localised_name = {"mod-setting-name.mir-prototype-pollution-cap"},
    localised_description = {"mod-setting-description.mir-prototype-pollution-cap"},
  },
  {
    name = "mir-prototype-positive-power-floor",
    type = "bool-setting",
    default_value = false,
    order = "a-1-040",
    localised_name = {"mod-setting-name.mir-prototype-positive-power-floor"},
    localised_description = {"mod-setting-description.mir-prototype-positive-power-floor"},
  },
  {
    name = "mir-prototype-productivity-cap",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"percent-100000", "percent-25000", "percent-10000", "percent-5000", "percent-2500", "percent-1000", "percent-750", "percent-500", "percent-400", "engine-default", "percent-250", "percent-200", "percent-150", "percent-125", "percent-100", "percent-75", "percent-50", "percent-25"},
    order = "a-2-010",
    localised_name = {"mod-setting-name.mir-prototype-productivity-cap"},
    localised_description = {"mod-setting-description.mir-prototype-productivity-cap"},
  },
  {
    name = "mir-prototype-quality-cap",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"engine-default", "bonus-25000", "bonus-10000", "bonus-5000", "bonus-2500", "bonus-1000", "bonus-750", "bonus-500", "bonus-400", "bonus-300", "bonus-250", "bonus-200", "bonus-150", "bonus-125", "bonus-100", "bonus-75", "bonus-50", "bonus-25"},
    order = "a-2-050",
    localised_name = {"mod-setting-name.mir-prototype-quality-cap"},
    localised_description = {"mod-setting-description.mir-prototype-quality-cap"},
  },
  {
    name = "mir-prototype-speed-cap",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"engine-default", "bonus-25000", "bonus-10000", "bonus-5000", "bonus-2500", "bonus-1000", "bonus-750", "bonus-500", "bonus-400", "bonus-300", "bonus-250", "bonus-200", "bonus-150", "bonus-125", "bonus-100", "bonus-75", "bonus-50", "bonus-25"},
    order = "a-2-040",
    localised_name = {"mod-setting-name.mir-prototype-speed-cap"},
    localised_description = {"mod-setting-description.mir-prototype-speed-cap"},
  },
  {
    name = "mir-prototype-speed-floor",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"saving-9999", "saving-999", "saving-99", "saving-95", "saving-90", "engine-default", "saving-75", "saving-50", "saving-25"},
    order = "a-2-035",
    localised_name = {"mod-setting-name.mir-prototype-speed-floor"},
    localised_description = {"mod-setting-description.mir-prototype-speed-floor"},
  },
  {
    name = "mir-recycling-return-chance",
    type = "string-setting",
    default_value = "engine-default",
    allowed_values = {"engine-default", "match-productivity-cap", "percent-20", "percent-15", "percent-12-5", "percent-10", "percent-7-5", "percent-5", "percent-2-5", "percent-1", "percent-0-5", "percent-0-1"},
    order = "a-2-015",
    localised_name = {"mod-setting-name.mir-recycling-return-chance"},
    localised_description = {"mod-setting-description.mir-recycling-return-chance"},
  },
  {
    name = "mir-science-pack-ingredient-policy",
    type = "string-setting",
    default_value = "configured",
    allowed_values = {"configured", "space", "space-and-promethium", "space-age-progression", "official-progression", "mod-progression", "all-official", "all"},
    order = "a-0-020",
    localised_name = {"mod-setting-name.mir-science-pack-ingredient-policy"},
    localised_description = {"mod-setting-description.mir-science-pack-ingredient-policy"},
  },
  {
    name = "mir-unrestricted-modules",
    type = "bool-setting",
    default_value = false,
    order = "a-1-035",
    localised_name = {"mod-setting-name.mir-unrestricted-modules"},
    localised_description = {"mod-setting-description.mir-unrestricted-modules"},
  },
  {
    name = "mir-use-installed-space-age-icons",
    type = "bool-setting",
    default_value = false,
    order = "a-1-020",
    localised_name = {"mod-setting-name.mir-use-installed-space-age-icons"},
    localised_description = {"mod-setting-description.mir-use-installed-space-age-icons"},
  },
}}

local FIELD_SETS = {
  hidden = {
    enabled = {hidden = true}, base_cost = {hidden = true}, linear_increment = {hidden = true},
    growth_factor = {hidden = true}, max_level = {hidden = true}, research_time = {hidden = true},
    effect_percent = {hidden = true}
  },
  ["hidden-int-effect"] = {
    enabled = {hidden = true}, base_cost = {hidden = true}, linear_increment = {hidden = true},
    growth_factor = {hidden = true}, max_level = {hidden = true}, research_time = {hidden = true},
    effect_percent = {hidden = true, type = "int-setting", minimum_value = 1}
  },
  ["int-effect"] = {effect_percent = {type = "int-setting", minimum_value = 1}}
}

local function add(key, locale, order_prefix, defaults, field_set, description_note, enabled_note, space_age_visible, space_age_field_set)
  M.streams[#M.streams + 1] = {
    key = key, locale = locale, order_prefix = order_prefix, defaults = defaults,
    field_overrides = FIELD_SETS[field_set] or {},
    description_note = description_note, enabled_note = enabled_note,
    space_age_visible = space_age_visible,
    space_age_field_overrides = FIELD_SETS[space_age_field_set]
  }
end

add(
  "research_advanced_circuit",
  {"technology-name.more-infinite-research.research_advanced_circuit"},
  "b-100-advanced-circuit-productivity-stream-research_advanced_circuit-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_agricultural_growth_speed",
  {"technology-name.more-infinite-research.research_agricultural_growth_speed"},
  "b-050-agricultural-growth-speed-stream-research_agricultural_growth_speed-",
  {research_time = 90, growth_factor = 1.5, base_cost = 40000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 1},
  "hidden",
  {"mod-setting-description.mir-note-agriculture-growth"},
  nil,
  true,
  nil)
add(
  "research_air_scrubbing_clean_filter",
  {"", "Air Scrubbing clean-filter productivity"},
  "b-100-air-scrubbing-clean-filter-productivity-stream-research_air_scrubbing_clean_filter-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  "hidden",
  {"", "Targets only exact clean filter crafting recipes. Scrubbing, cleaning, recovery, recycling, and environmental-removal recipes stay diagnostic-only."},
  nil,
  false,
  nil)
add(
  "research_armor_components",
  {"technology-name.more-infinite-research.research_armor_components"},
  "b-100-armor-component-productivity-stream-research_armor_components-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_artificial_soil",
  {"technology-name.more-infinite-research.research_artificial_soil"},
  "b-100-artificial-soil-productivity-stream-research_artificial_soil-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_ash_separation",
  {"", "Ash separation productivity"},
  "b-100-ash-separation-productivity-stream-research_ash_separation-",
  {research_time = 90, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  "hidden",
  {"", "Targets only the exact ATAN Ash separation recipe. Landfill, brick, nutrient, foundation, tile, and recovery-style ash sinks stay outside this stream."},
  nil,
  false,
  nil)
add(
  "research_auto_assembling_machine",
  {"", "Assembling machine manufacturing productivity"},
  "b-100-assembling-machine-manufacturing-productivity-stream-research_auto_assembling_machine-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_auto_lab",
  {"", "Lab manufacturing productivity"},
  "b-100-lab-manufacturing-productivity-stream-research_auto_lab-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_bacteria_cultivation",
  {"technology-name.more-infinite-research.research_bacteria_cultivation"},
  "b-100-bacteria-cultivation-productivity-stream-research_bacteria_cultivation-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_batteries",
  {"technology-name.more-infinite-research.research_batteries"},
  "b-100-battery-productivity-stream-research_batteries-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_belts",
  {"technology-name.more-infinite-research.research_belts"},
  "b-100-transport-belt-productivity-stream-research_belts-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_bioflux",
  {"technology-name.more-infinite-research.research_bioflux"},
  "b-100-bioflux-productivity-stream-research_bioflux-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_breeding",
  {"technology-name.more-infinite-research.research_breeding"},
  "b-050-breeding-productivity-stream-research_breeding-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_bullets",
  {"technology-name.more-infinite-research.research_bullets"},
  "b-100-bullet-productivity-stream-research_bullets-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_cannon_shooting_speed",
  {"technology-name.more-infinite-research.research_cannon_shooting_speed"},
  "b-100-cannon-shooting-speed-stream-research_cannon_shooting_speed-",
  {research_time = 60, growth_factor = 1.5, base_cost = 60, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_capture_robot_rockets",
  {"technology-name.more-infinite-research.research_capture_robot_rockets"},
  "b-100-capture-bot-rocket-productivity-stream-research_capture_robot_rockets-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_carbon",
  {"technology-name.more-infinite-research.research_carbon"},
  "b-100-carbon-productivity-stream-research_carbon-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_carbon_fiber",
  {"technology-name.more-infinite-research.research_carbon_fiber"},
  "b-100-carbon-fiber-productivity-stream-research_carbon_fiber-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_cargo_bay_unloading_distance",
  {"technology-name.more-infinite-research.research_cargo_bay_unloading_distance"},
  "b-050-cargo-bay-unloading-distance-stream-research_cargo_bay_unloading_distance-",
  {research_time = 120, growth_factor = 3, base_cost = 100000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden-int-effect",
  nil,
  nil,
  true,
  "int-effect")
add(
  "research_cargo_landing_pad_count",
  {"technology-name.more-infinite-research.research_cargo_landing_pad_count"},
  "b-050-cargo-landing-pad-count-stream-research_cargo_landing_pad_count-",
  {research_time = 240, growth_factor = 10, base_cost = 1000000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 1},
  "hidden-int-effect",
  {"mod-setting-description.mir-note-cargo-pad-count"},
  nil,
  true,
  "int-effect")
add(
  "research_character_crafting_speed",
  {"technology-name.more-infinite-research.research_character_crafting_speed"},
  "b-100-character-crafting-speed-stream-research_character_crafting_speed-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_character_mining_speed",
  {"technology-name.more-infinite-research.research_character_mining_speed"},
  "b-100-character-mining-speed-stream-research_character_mining_speed-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_character_reach",
  {"technology-name.more-infinite-research.research_character_reach"},
  "b-050-character-reach-bonus-stream-research_character_reach-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "int-effect",
  nil,
  nil,
  false,
  nil)
add(
  "research_character_walking_speed",
  {"technology-name.more-infinite-research.research_character_walking_speed"},
  "b-100-character-walking-speed-stream-research_character_walking_speed-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 5},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_concrete",
  {"technology-name.more-infinite-research.research_concrete"},
  "b-100-concrete-productivity-stream-research_concrete-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_copper",
  {"technology-name.more-infinite-research.research_copper"},
  "b-100-copper-plate-productivity-stream-research_copper-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_copper_cable",
  {"technology-name.more-infinite-research.research_copper_cable"},
  "b-100-copper-cable-productivity-stream-research_copper_cable-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_electric_energy",
  {"technology-name.more-infinite-research.research_electric_energy"},
  "b-100-electric-energy-productivity-stream-research_electric_energy-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_electric_engine",
  {"technology-name.more-infinite-research.research_electric_engine"},
  "b-100-electric-engine-unit-productivity-stream-research_electric_engine-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_electric_shooting_speed",
  {"technology-name.more-infinite-research.research_electric_shooting_speed"},
  "b-100-electric-shooting-speed-stream-research_electric_shooting_speed-",
  {research_time = 60, growth_factor = 1.5, base_cost = 60, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_electronic_circuit",
  {"technology-name.more-infinite-research.research_electronic_circuit"},
  "b-100-electronic-circuit-productivity-stream-research_electronic_circuit-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_engine",
  {"technology-name.more-infinite-research.research_engine"},
  "b-100-engine-unit-productivity-stream-research_engine-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_explosives",
  {"technology-name.more-infinite-research.research_explosives"},
  "b-100-explosives-productivity-stream-research_explosives-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_flamethrower_shooting_speed",
  {"technology-name.more-infinite-research.research_flamethrower_shooting_speed"},
  "b-100-flamethrower-shooting-speed-stream-research_flamethrower_shooting_speed-",
  {research_time = 60, growth_factor = 1.5, base_cost = 60, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_flying_robot_frame",
  {"technology-name.more-infinite-research.research_flying_robot_frame"},
  "b-100-flying-robot-frame-productivity-stream-research_flying_robot_frame-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_furnace",
  {"technology-name.more-infinite-research.research_furnace"},
  "b-100-furnace-productivity-stream-research_furnace-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 20},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_gears",
  {"technology-name.more-infinite-research.research_gears"},
  "b-100-iron-gear-wheel-productivity-stream-research_gears-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_grenades",
  {"technology-name.more-infinite-research.research_grenades"},
  "b-100-grenade-productivity-stream-research_grenades-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_heavy_ammo",
  {"technology-name.more-infinite-research.research_heavy_ammo"},
  "b-100-cannon-shell-productivity-stream-research_heavy_ammo-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_holmium",
  {"technology-name.more-infinite-research.research_holmium"},
  "b-100-holmium-productivity-stream-research_holmium-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_ice",
  {"technology-name.more-infinite-research.research_ice"},
  "b-100-ice-productivity-stream-research_ice-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_inserters",
  {"technology-name.more-infinite-research.research_inserters"},
  "b-100-inserter-productivity-stream-research_inserters-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_inventory_capacity",
  {"technology-name.more-infinite-research.research_inventory_capacity"},
  "b-100-character-inventory-slots-stream-research_inventory_capacity-",
  {research_time = 60, growth_factor = 1.1, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 1},
  "int-effect",
  nil,
  nil,
  false,
  nil)
add(
  "research_iron",
  {"technology-name.more-infinite-research.research_iron"},
  "b-100-iron-plate-productivity-stream-research_iron-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_iron_sticks",
  {"technology-name.more-infinite-research.research_iron_sticks"},
  "b-100-iron-stick-productivity-stream-research_iron_sticks-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_lab_productivity",
  {"technology-name.more-infinite-research.research_lab_productivity"},
  "b-050-research-productivity-stream-research_lab_productivity-",
  {research_time = 120, growth_factor = 1.2, base_cost = 1000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_landfill",
  {"technology-name.more-infinite-research.research_landfill"},
  "b-100-landfill-productivity-stream-research_landfill-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_lithium",
  {"technology-name.more-infinite-research.research_lithium"},
  "b-100-lithium-productivity-stream-research_lithium-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_low_density_structure",
  {"technology-name.more-infinite-research.research_low_density_structure"},
  "b-100-low-density-structure-productivity-stream-research_low_density_structure-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  {"mod-setting-description.mir-note-native-owner-managed-stream"},
  nil,
  false,
  nil)
add(
  "research_lubricant_productivity",
  {"technology-name.more-infinite-research.research_lubricant_productivity"},
  "b-100-lubricant-productivity-stream-research_lubricant_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_material_aluminium",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-aluminium-plate"}},
  "b-100-material-aluminium-stream-research_material_aluminium-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_black_paving",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-black-reinforced-plate"}},
  "b-100-material-black-paving-stream-research_material_black_paving-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_brass",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-brass-alloy"}},
  "b-100-material-brass-stream-research_material_brass-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_bronze",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-bronze-alloy"}},
  "b-100-material-bronze-stream-research_material_bronze-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_cobalt_steel",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-cobalt-steel-alloy"}},
  "b-100-material-cobalt-steel-stream-research_material_cobalt_steel-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_copper_tungsten",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-copper-tungsten-alloy"}},
  "b-100-material-copper-tungsten-stream-research_material_copper_tungsten-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_glass",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-glass"}},
  "b-100-material-glass-stream-research_material_glass-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_glycerol",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.angels-liquid-glycerol"}},
  "b-100-material-glycerol-stream-research_material_glycerol-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_gold",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-gold-plate"}},
  "b-100-material-gold-stream-research_material_gold-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_gunmetal",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-gunmetal-alloy"}},
  "b-100-material-gunmetal-stream-research_material_gunmetal-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_hydrochloric_acid",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.angels-liquid-hydrochloric-acid"}},
  "b-100-material-hydrochloric-acid-stream-research_material_hydrochloric_acid-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_hydrofluoric_acid",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.angels-liquid-hydrofluoric-acid"}},
  "b-100-material-hydrofluoric-acid-stream-research_material_hydrofluoric_acid-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_imersite",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-imersite-powder"}},
  "b-100-material-imersite-stream-research_material_imersite-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 3, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_invar",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-invar-alloy"}},
  "b-100-material-invar-stream-research_material_invar-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_lead",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-lead-plate"}},
  "b-100-material-lead-stream-research_material_lead-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_nickel",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-nickel-plate"}},
  "b-100-material-nickel-stream-research_material_nickel-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_nitinol",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-nitinol-alloy"}},
  "b-100-material-nitinol-stream-research_material_nitinol-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_nitric_acid",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.angels-liquid-nitric-acid"}},
  "b-100-material-nitric-acid-stream-research_material_nitric_acid-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_platinum",
  {"?", {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-platinum-plate"}},
    {"technology-name.more-infinite-research.research_material_platinum"}},
  "b-100-material-platinum-stream-research_material_platinum-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_acid_gas",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.acidgas"}},
  "b-100-material-py-acid-gas-stream-research_material_py_acid_gas-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_flower_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-flower-sample"}},
  "b-100-material-py-earth-flower-sample-stream-research_material_py_earth_flower_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_generic_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-generic-sample"}},
  "b-100-material-py-earth-generic-sample-stream-research_material_py_earth_generic_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_jute_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-jute-sample"}},
  "b-100-material-py-earth-jute-sample-stream-research_material_py_earth_jute_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_palmtree_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-palmtree-sample"}},
  "b-100-material-py-earth-palmtree-sample-stream-research_material_py_earth_palmtree_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_potato_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-potato-sample"}},
  "b-100-material-py-earth-potato-sample-stream-research_material_py_earth_potato_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_shroom_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-shroom-sample"}},
  "b-100-material-py-earth-shroom-sample-stream-research_material_py_earth_shroom_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_sunflower_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-sunflower-sample"}},
  "b-100-material-py-earth-sunflower-sample-stream-research_material_py_earth_sunflower_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_tropical_tree_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-tropical-tree-sample"}},
  "b-100-material-py-earth-tropical-tree-sample-stream-research_material_py_earth_tropical_tree_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_earth_venus_fly_sample",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.earth-venus-fly-sample"}},
  "b-100-material-py-earth-venus-fly-sample-stream-research_material_py_earth_venus_fly_sample-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_glycerol",
  {"", {"description.productivity-bonus"}, ": ", {"fluid-name.glycerol"}},
  "b-100-material-py-glycerol-stream-research_material_py_glycerol-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_log",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.log"}},
  "b-100-material-py-log-stream-research_material_py_log-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_treated_wood",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.treated-wood"}},
  "b-100-material-py-treated-wood-stream-research_material_py_treated_wood-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_py_wood",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.wood"}},
  "b-100-material-py-wood-stream-research_material_py_wood-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_rare_metals",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-rare-metals"}},
  "b-100-material-rare-metals-stream-research_material_rare_metals-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_ric_coke",
  {"", {"description.productivity-bonus"}, ": ", {"recipe-name.ric-carbonise-marine-biomass"}},
  "b-100-material-ric-coke-stream-research_material_ric_coke-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 3, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_silicon",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-silicon"}},
  "b-100-material-silicon-stream-research_material_silicon-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_silver",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-silver-plate"}},
  "b-100-material-silver-stream-research_material_silver-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_tin",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-tin-plate"}},
  "b-100-material-tin-stream-research_material_tin-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_titanium",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-titanium-plate"}},
  "b-100-material-titanium-stream-research_material_titanium-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_white_paving",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.kr-white-reinforced-plate"}},
  "b-100-material-white-paving-stream-research_material_white_paving-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_material_zinc",
  {"", {"description.productivity-bonus"}, ": ", {"item-name.bob-zinc-plate"}},
  "b-100-material-zinc-stream-research_material_zinc-",
  {research_time = 30, growth_factor = 2, base_cost = 200, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 2},
  "hidden",
  nil,
  nil,
  false,
  nil)
add(
  "research_mining_drill",
  {"technology-name.more-infinite-research.research_mining_drill"},
  "b-100-mining-drill-productivity-stream-research_mining_drill-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 20},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_modules",
  {"technology-name.more-infinite-research.research_modules"},
  "b-100-module-productivity-stream-research_modules-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_molten_metals",
  {"technology-name.more-infinite-research.research_molten_metals"},
  "b-100-molten-metals-productivity-stream-research_molten_metals-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_nutrients",
  {"technology-name.more-infinite-research.research_nutrients"},
  "b-100-nutrients-productivity-stream-research_nutrients-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_oil_cracking_productivity",
  {"technology-name.more-infinite-research.research_oil_cracking_productivity"},
  "b-100-oil-cracking-productivity-stream-research_oil_cracking_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_oil_processing_productivity",
  {"technology-name.more-infinite-research.research_oil_processing_productivity"},
  "b-100-oil-processing-productivity-stream-research_oil_processing_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_plastic",
  {"technology-name.more-infinite-research.research_plastic"},
  "b-100-plastic-productivity-stream-research_plastic-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  {"mod-setting-description.mir-note-native-owner-managed-stream"},
  nil,
  false,
  nil)
add(
  "research_platform",
  {"technology-name.more-infinite-research.research_platform"},
  "b-100-platform-productivity-stream-research_platform-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_processing_unit",
  {"technology-name.more-infinite-research.research_processing_unit"},
  "b-100-processing-unit-productivity-stream-research_processing_unit-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  {"mod-setting-description.mir-note-native-owner-managed-stream"},
  nil,
  false,
  nil)
add(
  "research_quantum_processor",
  {"technology-name.more-infinite-research.research_quantum_processor"},
  "b-100-quantum-processor-productivity-stream-research_quantum_processor-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_rails",
  {"technology-name.more-infinite-research.research_rails"},
  "b-100-rail-productivity-stream-research_rails-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_robot_battery",
  {"technology-name.more-infinite-research.research_robot_battery"},
  "b-100-worker-robot-battery-stream-research_robot_battery-",
  {research_time = 60, growth_factor = 1.2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_rocket_fuel",
  {"technology-name.more-infinite-research.research_rocket_fuel"},
  "b-100-rocket-fuel-productivity-stream-research_rocket_fuel-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  {"mod-setting-description.mir-note-native-owner-managed-stream"},
  nil,
  false,
  nil)
add(
  "research_rocket_shooting_speed",
  {"technology-name.more-infinite-research.research_rocket_shooting_speed"},
  "b-100-rocket-shooting-speed-stream-research_rocket_shooting_speed-",
  {research_time = 60, growth_factor = 1.5, base_cost = 60, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_rockets",
  {"technology-name.more-infinite-research.research_rockets"},
  "b-100-rocket-productivity-stream-research_rockets-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_science_pack_productivity",
  {"technology-name.more-infinite-research.research_science_pack_productivity"},
  "b-100-science-pack-productivity-stream-research_science_pack_productivity-",
  {research_time = 120, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_spoilage_preservation",
  {"technology-name.more-infinite-research.research_spoilage_preservation"},
  "b-000-spoilage-preservation-stream-research_spoilage_preservation-",
  {research_time = 120, growth_factor = 1.5, base_cost = 50000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 1},
  "hidden",
  nil,
  {"mod-setting-description.mir-note-experimental-spoilage"},
  true,
  nil)
add(
  "research_steel",
  {"technology-name.more-infinite-research.research_steel"},
  "b-100-steel-plate-productivity-stream-research_steel-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  {"mod-setting-description.mir-note-native-owner-managed-stream"},
  nil,
  false,
  nil)
add(
  "research_sulfur",
  {"technology-name.more-infinite-research.research_sulfur"},
  "b-100-sulfur-productivity-stream-research_sulfur-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_sulfuric_acid_productivity",
  {"technology-name.more-infinite-research.research_sulfuric_acid_productivity"},
  "b-100-sulfuric-acid-productivity-stream-research_sulfuric_acid_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)
add(
  "research_supercapacitor",
  {"technology-name.more-infinite-research.research_supercapacitor"},
  "b-100-supercapacitor-productivity-stream-research_supercapacitor-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_superconductor",
  {"technology-name.more-infinite-research.research_superconductor"},
  "b-100-superconductor-productivity-stream-research_superconductor-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_thruster_fuel_productivity",
  {"technology-name.more-infinite-research.research_thruster_fuel_productivity"},
  "b-100-thruster-fuel-productivity-stream-research_thruster_fuel_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_thruster_oxidizer_productivity",
  {"technology-name.more-infinite-research.research_thruster_oxidizer_productivity"},
  "b-100-thruster-oxidizer-productivity-stream-research_thruster_oxidizer_productivity-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_tungsten",
  {"technology-name.more-infinite-research.research_tungsten"},
  "b-100-tungsten-productivity-stream-research_tungsten-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  "hidden",
  nil,
  nil,
  true,
  nil)
add(
  "research_walls",
  {"technology-name.more-infinite-research.research_walls"},
  "b-100-wall-productivity-stream-research_walls-",
  {research_time = 60, growth_factor = 2, base_cost = 8000, linear_increment = 0, enabled = true, max_level = 0, effect_percent = 10},
  nil,
  nil,
  nil,
  false,
  nil)

-- K2SO historically exposed these six material settings. This table controls
-- their visibility. The named material declarations select the emitted research.
local K2SO_VISIBLE = {
  research_material_black_paving = true,
  research_material_glass = true,
  research_material_imersite = true,
  research_material_rare_metals = true,
  research_material_silicon = true,
  research_material_white_paving = true,
}
for _, stream in ipairs(M.streams) do
  if K2SO_VISIBLE[stream.key] then
    stream.k2so_visible = true
    if stream.key == "research_material_imersite" then stream.k2so_defaults = {max_level = 0} end
  end
end

return M
