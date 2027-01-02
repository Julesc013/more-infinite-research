-- Bounded, authored availability explanations for the Research Library.
--
-- These describe only current, player-useful terminal dispositions.  They are
-- not catalogue rows, do not create technologies, and deliberately do not
-- reproduce the historical compiler's broad skip ledger.
local M = {}
local bob_core_selection = require("compatibility.bob_core_selection")
local bob_angel_profile = require("compatibility.bob_angel_profile")
local bob_angel_f210_profile = require("compatibility.bob_angel_f210_profile")

local SPACE_AGE = "space-age"
local NATIVE_RESEARCH_PRODUCTIVITY = "research-productivity"
local LABORATORY_PRODUCTIVITY = "laboratory-productivity"
local LABORATORY_PRODUCTIVITY_CHANGE = 0.1
local EFFECT_TOLERANCE = 0.000001

-- These are terminal explanations for the two captured Bob material closures.
-- They are deliberately finite: the Library does not infer another material
-- family from a recipe, item, owner, setting, or installed mod.
local F200_BOB_ANGEL_REQUIRED = {
  "base", "angelsbioprocessing", "angelsbioprocessinggraphics", "angelspetrochem", "angelspetrochemgraphics",
  "angelsrefining", "angelsrefininggraphics", "angelssmelting", "angelssmeltinggraphics",
  "bobelectronics", "boblibrary", "bobores", "bobplates", "bobrevamp",
}

local F210_BOBTECH_ANGEL_REQUIRED = {
  "base", "space-age", "boblibrary", "bobores", "bobplates", "bobelectronics", "bobtech",
  "angelsrefining", "angelsrefininggraphics", "angelspetrochem", "angelspetrochemgraphics",
  "angelssmelting", "angelssmeltinggraphics",
}

local function withheld_material(family, reason)
  return {
    family = family,
    status = "not-added",
    reason = reason,
    emitted_id = "recipe-prod-" .. family .. "-1",
  }
end

local F200_BOB_ANGEL_WITHHELD = {
  withheld_material("research_material_lead", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_nickel", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_platinum", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_silver", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_zinc", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_bronze", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_brass", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_gunmetal", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_invar", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_cobalt_steel", "not-available-in-bob-angel-profile"),
  withheld_material("research_material_nitinol", "not-available-in-bob-angel-profile"),
}

local F210_BOBTECH_ANGEL_WITHHELD = {
  withheld_material("research_material_aluminium", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_brass", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_bronze", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_cobalt_steel", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_copper_tungsten", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_gold", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_lead", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_nickel", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_nitinol", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_silver", "not-available-in-bobtech-angel-profile"),
  withheld_material("research_material_titanium", "not-available-in-bobtech-angel-profile"),
}

local F210_RETAINED_ZINC = withheld_material("research_material_zinc", "not-available-in-bobtech-angel-profile")
F210_RETAINED_ZINC.emitted_id = bob_angel_f210_profile.casting_ids.research_material_zinc
local F210_COMBINED_WITHHELD = {}
for index, family in bob_angel_profile.material_families() do
  local row = withheld_material(family, "not-available-in-bob-angel-profile")
  row.emitted_id = bob_angel_f210_profile.casting_ids[family] or row.emitted_id
  row.continuation_id = row.emitted_id:gsub("%-1$", "-4")
  F210_COMBINED_WITHHELD[index] = row
end

-- These four families use Angel's fluid captions in their startup settings,
-- and have no MIR technology-name captions.
local BOB_ANGEL_FLUID_NAMES = {
  research_material_glycerol = "angels-liquid-glycerol",
  research_material_hydrochloric_acid = "angels-liquid-hydrochloric-acid",
  research_material_hydrofluoric_acid = "angels-liquid-hydrofluoric-acid",
  research_material_nitric_acid = "angels-liquid-nitric-acid",
}

local F210_BOB_CORE_WITHHELD = {
  withheld_material("research_material_aluminium", "not-available-in-bob-core-profile"),
  withheld_material("research_material_brass", "not-available-in-bob-core-profile"),
  withheld_material("research_material_cobalt_steel", "not-available-in-bob-core-profile"),
  withheld_material("research_material_gold", "not-available-in-bob-core-profile"),
  withheld_material("research_material_nickel", "not-available-in-bob-core-profile"),
  withheld_material("research_material_platinum", "not-available-in-bob-core-profile"),
  withheld_material("research_material_silver", "not-available-in-bob-core-profile"),
  withheld_material("research_material_titanium", "not-available-in-bob-core-profile"),
  withheld_material("research_material_zinc", "not-available-in-bob-core-profile"),
}

local BASE_WITHOUT_SPACE_AGE = {
  {
    family = "research_agricultural_growth_speed",
    status = "not-added",
    reason = "requires-space-age",
    required_mod = SPACE_AGE,
    emitted_id = "recipe-prod-research_agricultural_growth_speed-1",
  },
  {
    family = "research_spoilage_preservation",
    status = "not-added",
    reason = "requires-space-age",
    required_mod = SPACE_AGE,
    emitted_id = "recipe-prod-research_spoilage_preservation-1",
  },
}

local NATIVE_LAB_PRODUCTIVITY = {
  family = "research_lab_productivity",
  status = "not-added",
  reason = "native-research-productivity",
  native_owner = NATIVE_RESEARCH_PRODUCTIVITY,
  emitted_id = "recipe-prod-research_lab_productivity-1",
}

local function index_by_family(rows)
  local index = {}
  for _, row in ipairs(rows) do index[row.family] = row end
  return index
end

local base_by_family = index_by_family(BASE_WITHOUT_SPACE_AGE)
local materials_by_profile = {
  [F200_BOB_ANGEL_WITHHELD] = index_by_family(F200_BOB_ANGEL_WITHHELD),
  [F210_BOBTECH_ANGEL_WITHHELD] = index_by_family(F210_BOBTECH_ANGEL_WITHHELD),
  [F210_COMBINED_WITHHELD] = index_by_family(F210_COMBINED_WITHHELD),
  [F210_BOB_CORE_WITHHELD] = index_by_family(F210_BOB_CORE_WITHHELD),
}

local function copy(row)
  return {
    family = row.family,
    status = row.status,
    reason = row.reason,
    required_mod = row.required_mod,
    native_owner = row.native_owner,
  }
end

local function has_every(active_mods, names)
  if type(active_mods) ~= "table" then return false end
  for _, name in ipairs(names) do
    if active_mods[name] == nil then return false end
  end
  return true
end

local function is_f200_bob_angel(active_mods, target)
  if type(target) ~= "table" or target.id ~= "f200" or target.factorio_version ~= "2.0"
      or not has_every(active_mods, F200_BOB_ANGEL_REQUIRED) then
    return false
  end
  return active_mods[SPACE_AGE] == nil and active_mods.bobtech == nil
    and active_mods.Krastorio2 == nil and active_mods["Krastorio2-spaced-out"] == nil
end

local function is_f210_bobtech_angel(active_mods, target)
  if type(target) ~= "table" or target.id ~= "f210" or target.factorio_version ~= "2.1"
      or not has_every(active_mods, F210_BOBTECH_ANGEL_REQUIRED) then
    return false
  end
  return active_mods.Krastorio2 == nil and active_mods["Krastorio2-spaced-out"] == nil
end

local function is_f210_bob_core(active_mods, target)
  return bob_core_selection.status(active_mods, target) == "selected"
end

-- Look up only the exact named stage. An unavailable technology collection
-- cannot establish absence. Legacy pure calls may still project without a force.
local function emitted_technology_state(force, name)
  if force == nil then return false end
  local ok, technology, observed = pcall(function()
    local technologies = force.technologies
    if force.valid == false or technologies == nil then return nil, false end
    return technologies[name], true
  end)
  if not ok or not observed then return nil end
  if technology == nil then return false end
  local ok_valid, valid = pcall(function() return technology.valid end)
  if not ok_valid then return nil end
  return valid ~= false, technology
end

-- Profile decoding belongs to the parse-time configuration boundary. The
-- optional input is that already-resolved stream map, so opening or searching
-- Availability never parses a profile or reads startup settings itself.
local function is_explicitly_disabled(row, effective_streams)
  local stream = type(effective_streams) == "table" and effective_streams[row.family] or nil
  return type(stream) == "table" and stream.enabled == false
end

local function normalized(value)
  if type(value) ~= "string" then return "" end
  return value:lower():gsub("[-_]", " ")
end

function M.localised_name(family, observed)
  for _, row in ipairs(observed or {}) do
    if row.family == family then return row.localised_name end
  end
  local fluid = BOB_ANGEL_FLUID_NAMES[family]
  if fluid then return {"", {"description.productivity-bonus"}, ": ", {"fluid-name." .. fluid}} end
  return {"technology-name.more-infinite-research." .. family}
end

function M.localised_reason(row)
  return {"mir-browser.availability-" .. row.reason}
end

local function matches(row, needle)
  local haystack = table.concat({
    normalized(row.family),
    normalized(row.status),
    normalized(row.reason),
    normalized(row.required_mod),
    normalized(row.native_owner),
  }, " ")
  return haystack:find(needle, 1, true) ~= nil
end

function M.filter(rows, query, matches_label)
  local needle = normalized(query)
  if needle == "" then return rows end
  local found = {}
  for _, row in ipairs(rows) do
    if matches(row, needle) or (matches_label and matches_label(row.family)) then
      found[#found + 1] = row
    end
  end
  return found
end

local function missing_technology(row, force, effective_streams)
  -- A failed native read is not proof of absence. A present or intentionally
  -- disabled technology is not an omission.
  if not is_explicitly_disabled(row, effective_streams)
      and emitted_technology_state(force, row.emitted_id) == false then
    return copy(row)
  end
end

-- A name alone cannot classify an existing stage. A positively identified
-- hidden, disabled MIR stage has no public research here. This observation
-- neither claims it contains earned work nor grants any rights to write it.
local function combined_stage_disposition(force, name, casting_withheld)
  local present, technology = emitted_technology_state(force, name)
  if present == false and technology == nil then return "absent" end
  if present ~= true then return nil end
  local ok, withheld = pcall(function()
    if technology.valid ~= true or technology.enabled ~= false then return false end
    local prototype = technology.prototype
    if prototype == nil or prototype.valid ~= true then return false end
    if prototype.hidden ~= true or prototype.enabled ~= false then
      -- A later finalizer can change the cap of a public recipe after data
      -- admission. Only an authenticated refusal can explain a force flag.
      return prototype.enabled == true and casting_withheld and casting_withheld(name)
    end
    local history = prototypes and prototypes.get_history("technology", name)
    return type(history) == "table" and history.created == "more-infinite-research"
  end)
  if ok and withheld then return "withheld" end
end

local function combined_omission(row, force, effective_streams, casting_withheld)
  if force == nil or is_explicitly_disabled(row, effective_streams) then return end
  local early = combined_stage_disposition(force, row.emitted_id, casting_withheld)
  local late = early and combined_stage_disposition(force, row.continuation_id, casting_withheld)
  -- Omission describes the whole family only when its casting and published
  -- direct stages are absent or authenticated inactive MIR technologies.
  local legacy_id = bob_angel_f210_profile.casting_ids[row.family] and
    "recipe-prod-" .. row.family .. "-1"
  if early and late and (not legacy_id
      or combined_stage_disposition(force, legacy_id, casting_withheld)
      and combined_stage_disposition(force, legacy_id:gsub("%-1$", "-4"), casting_withheld)) then
    local entry = copy(row)
    if early == "withheld" or late == "withheld" then entry.status = "withheld" end
    return entry
  end
end

local function retained_zinc_omission(force, effective_streams, casting_withheld)
  -- No zinc switch is offered here. Explain only the authenticated dormant
  -- stage, never an absent family or an unrelated owner.
  local zinc = F210_RETAINED_ZINC
  if casting_withheld and casting_withheld(zinc.emitted_id) and not is_explicitly_disabled(zinc, effective_streams)
      and combined_stage_disposition(force, zinc.emitted_id, casting_withheld) == "withheld"
      and combined_stage_disposition(force, zinc.emitted_id:gsub("%-1$", "-4"), casting_withheld) then
    local entry = copy(zinc)
    entry.status = "withheld"
    return entry
  end
end

local function material_profile(active_mods, target)
  if is_f200_bob_angel(active_mods, target) then
    return F200_BOB_ANGEL_WITHHELD, missing_technology
  elseif bob_angel_f210_profile.select(active_mods, target) then
    return F210_COMBINED_WITHHELD, combined_omission
  elseif is_f210_bobtech_angel(active_mods, target) then
    return F210_BOBTECH_ANGEL_WITHHELD, missing_technology
  elseif is_f210_bob_core(active_mods, target) then
    return F210_BOB_CORE_WITHHELD, missing_technology
  end
end

local function has_space_age(active_mods)
  return type(active_mods) == "table" and active_mods[SPACE_AGE] ~= nil
end

local function supports_recipe_productivity(target)
  return type(target) == "table" and target.recipe_productivity == true
end

-- This is one direct named native read, not a catalogue traversal.  The
-- historical skip was justified only by the exact Space Age owner: one
-- laboratory-productivity effect at +10%.
local function has_native_lab_productivity(force)
  local ok, technology = pcall(function()
    local technologies = force and force.technologies
    return technologies and technologies[NATIVE_RESEARCH_PRODUCTIVITY] or nil
  end)
  if not ok or technology == nil then return false end
  local ok_valid, is_valid = pcall(function() return technology.valid end)
  if not ok_valid or is_valid == false then return false end

  local ok_prototype, prototype = pcall(function() return technology.prototype end)
  if not ok_prototype or prototype == nil then return false end
  local ok_effects, effects = pcall(function() return prototype.effects end)
  if not ok_effects or effects == nil then return false end

  local ok_effect, effect = pcall(function() return effects[1] end)
  if not ok_effect or effect == nil then return false end
  local ok_extra, extra = pcall(function() return effects[2] end)
  if not ok_extra or extra ~= nil then return false end
  local ok_fields, matches_contract = pcall(function()
    return effect.type == LABORATORY_PRODUCTIVITY
      and type(effect.modifier) == "number"
      and math.abs(effect.modifier - LABORATORY_PRODUCTIVITY_CHANGE) <= EFFECT_TOLERANCE
  end)
  return ok_fields and matches_contract
end

local function native_lab_omission(force, effective_streams)
  local row = missing_technology(NATIVE_LAB_PRODUCTIVITY, force, effective_streams)
  if row and has_native_lab_productivity(force) then return row end
end

local function electronics_omission(row, effective_streams)
  if row and not is_explicitly_disabled(row, effective_streams) then return copy(row) end
end

-- A Settings detail observes only the named family's known identities. Use
-- the same classifiers as the complete Availability projection.
function M.for_family(family, active_mods, target, force, effective_streams, casting_withheld)
  if not supports_recipe_productivity(target) then return end
  local base = base_by_family[family]
  if base and not has_space_age(active_mods) then
    return missing_technology(base, force, effective_streams)
  end
  if family == NATIVE_LAB_PRODUCTIVITY.family and has_space_age(active_mods) then
    return native_lab_omission(force, effective_streams)
  end
  if bob_angel_profile.setting_visible(family) then
    local definitions, classify = material_profile(active_mods, target)
    local row = definitions and materials_by_profile[definitions][family]
    if row then return classify(row, force, effective_streams, casting_withheld) end
    if definitions == F210_BOBTECH_ANGEL_WITHHELD and family == F210_RETAINED_ZINC.family then
      return retained_zinc_omission(force, effective_streams, casting_withheld)
    end
  end
end

-- Returns detached descriptors for the Library's third visibility mode.  The
-- fields intentionally have no technology id: these are terminal explanations
-- for non-admitted families, not synthetic research identities.
function M.rows(active_mods, target, force, query, effective_streams, casting_withheld, observed_electronics)
  local rows = {}
  if not supports_recipe_productivity(target) then return rows end
  if not has_space_age(active_mods) then
    for _, definition in ipairs(BASE_WITHOUT_SPACE_AGE) do
      local row = missing_technology(definition, force, effective_streams)
      if row then rows[#rows + 1] = row end
    end
  else
    -- The named native owner is insufficient to claim omission if MIR's exact
    -- historical technology identity is also present in the force.
    local row = native_lab_omission(force, effective_streams)
    if row then rows[#rows + 1] = row end
  end
  local definitions, classify = material_profile(active_mods, target)
  if definitions then
    for _, definition in ipairs(definitions) do
      local row = classify(definition, force, effective_streams, casting_withheld)
      if row then rows[#rows + 1] = row end
    end
    if definitions == F210_BOBTECH_ANGEL_WITHHELD then
      local row = retained_zinc_omission(force, effective_streams, casting_withheld)
      if row then rows[#rows + 1] = row end
    end
  end
  for _, observation in ipairs(observed_electronics or {}) do
    local row = electronics_omission(observation, effective_streams)
    if row then rows[#rows + 1] = row end
  end
  return M.filter(rows, query)
end

return M
