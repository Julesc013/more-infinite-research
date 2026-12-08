-- Independent captured terms from fixed-provider-removal-control and the
-- upstream fixed-provider capture. Verify every relevant declaration before
-- accelerating only the four disposable lab targets; no player mutation.
local phase = require("phase")
local M = {}
local function fail(label) error("[current-fixed-provider-roundtrip] " .. label) end
local MIR_BIOFLUX = "recipe-prod-research_bioflux-1"
local MIR_BREEDING = "recipe-prod-research_breeding-1"
local BIOFLUX_SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "agricultural-science-pack"}
local BREEDING_SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "agricultural-science-pack", "cryogenic-science-pack"}
local PROVIDER_ROWS = {
  {name="bioflux-productivity", prerequisites={"bioflux", "production-science-pack"}, effects={"bioflux"},
    formula="2^L*600", seconds=60, science=BIOFLUX_SCIENCE, upgrade=true, accelerate=true},
  {name="fish-breeding-productivity", prerequisites={"fish-breeding"}, effects={"fish-breeding"},
    formula="1.5^L*1000-500", seconds=60, science={"space-science-pack", "agricultural-science-pack"}, upgrade=true, accelerate=true},
  {name="electric-circuit-productivity", prerequisites={"automation-2"}, effects={"electronic-circuit"},
    formula="1000+1000*(L-1)", seconds=30, science={"automation-science-pack", "logistic-science-pack"}},
  {name="basic-plate-productivity", prerequisites={"advanced-material-processing"}, effects={"copper-plate", "iron-plate"},
    formula="2500+2500*(L-1)", seconds=30, science={"automation-science-pack", "logistic-science-pack"}},
}

local function names(actual, expected, label)
  if type(actual) ~= "table" or #actual ~= #expected then fail(label .. " count differs") end
  for i, wanted in ipairs(expected) do if actual[i] ~= wanted then fail(label .. " differs at " .. i) end end
end

local function row(expected)
  local name = expected.name
  local value = assert(data.raw.technology[name], "captured row absent: " .. name)
  if value.type ~= "technology" or value.name ~= name or value.level ~= expected.level
      or value.max_level ~= "infinite" or value.upgrade ~= expected.upgrade
      or value.enabled ~= nil or value.visible_when_disabled ~= nil or value.hidden ~= nil then fail(name .. " identity/default differs") end
  names(value.prerequisites, expected.prerequisites, name .. " prerequisites")
  if type(value.effects) ~= "table" or #value.effects ~= #expected.effects then fail(name .. " effects differ") end
  for i, recipe in ipairs(expected.effects) do
    local effect = value.effects[i]
    if effect.type ~= "change-recipe-productivity" or effect.recipe ~= recipe or effect.change ~= .1 then fail(name .. " effect differs at " .. i) end
  end
  local unit = value.unit
  if not unit or unit.count ~= nil or unit.count_formula ~= expected.formula or unit.time ~= expected.seconds then fail(name .. " count/time differs") end
  if type(unit.ingredients) ~= "table" or #unit.ingredients ~= #expected.science then fail(name .. " science differs") end
  for i, science in ipairs(expected.science) do
    local ingredient = unit.ingredients[i]
    if type(ingredient) ~= "table" or ingredient[1] ~= science or ingredient[2] ~= 1 or ingredient[3] ~= nil then fail(name .. " science differs at " .. i) end
  end
  return value
end

function M.apply(expected_stage)
  local stage = phase.current(mods, expected_stage)
  local adoption = assert(data.raw["mod-data"]["more-infinite-research-native-adoptions"], "MIR native adoption declaration absent")
  local retirements = adoption.data.competing_retirements
  local retired = stage.providers and not stage.prefer
  if (retirements and retirements[MIR_BIOFLUX] == true or false) ~= retired then fail("bioflux retirement declaration differs") end
  if retirements and retirements[MIR_BREEDING] ~= nil then fail("partial breeding row retired") end
  local breeding_effects = {"biter-egg", "pentapod-egg"}
  if not retired then breeding_effects = {"biter-egg", "fish-breeding", "pentapod-egg"} end
  local targets = {
    row({name=MIR_BIOFLUX, prerequisites=BIOFLUX_SCIENCE, effects={"bioflux"}, formula="8000*2^(L-1)",
      seconds=60, science=BIOFLUX_SCIENCE, level=1, upgrade=true}),
    row({name=MIR_BREEDING, prerequisites=BREEDING_SCIENCE, effects=breeding_effects, formula="8000*2^(L-1)",
      seconds=60, science=BREEDING_SCIENCE, level=1, upgrade=true}),
  }
  for _, expected in ipairs(PROVIDER_ROWS) do
    if stage.providers then
      local observed = row(expected)
      if expected.accelerate then targets[#targets+1] = observed end
    elseif data.raw.technology[expected.name] ~= nil then fail("provider prototype still present: " .. expected.name) end
  end
  -- No partially accelerated input on a failed preflight. Keep the exact
  -- same accelerated terms across every stage for the surviving lab rows.
  for _, technology in ipairs(targets) do
    technology.unit.count, technology.unit.count_formula, technology.unit.time = nil, "1", 1
  end
end

return M
