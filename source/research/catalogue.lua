-- Authored MIR identities for the Library and runtime cap admission. This
-- declaration list never discovers a technology: each row names one emitted
-- technology or one exact admitted native owner.
local modern_catalogue = require("compatibility.modern_catalogue")
local target = require("platform.target")

local M = {}
local GEAR_ID = "recipe-prod-research_gears-1"
local AGRICULTURE_ID = "recipe-prod-research_agricultural_growth_speed-1"
local SPOILAGE_ID = "recipe-prod-research_spoilage_preservation-1"
local INTERNAL_CREDIT_IDS = {
  ["mir-worker-storage-preservation-4"] = true,
  ["mir-legacy-module-credit-speed-module"] = true,
  ["mir-legacy-module-credit-productivity-module"] = true,
  ["mir-legacy-module-credit-efficiency-module"] = true,
  ["mir-legacy-cannon-credit-rocket-shooting-speed"] = true,
  ["mir-k2-imersite-staged-state-1"] = true,
  ["mir-k2-imersite-continuation-state-4"] = true,
}
if target.id == "f200" or target.id == "f210" then
  INTERNAL_CREDIT_IDS["mir-worker-storage-head-4"] = true
  INTERNAL_CREDIT_IDS["mir-worker-storage-provider-credit-4"] = true
end
for name in pairs(require("research.native_gun_credit_definitions").private_ids()) do
  INTERNAL_CREDIT_IDS[name] = true
end

function M.gear_id() return GEAR_ID end

local active_mods = script and script.active_mods or mods or {}
local space_age_active = type(active_mods) == "table" and active_mods["space-age"] ~= nil
local ordinary_profile = type(active_mods) == "table" and active_mods.Krastorio2 == nil
  and active_mods["Krastorio2-spaced-out"] == nil
local k2_base_profile = modern_catalogue.is_k2_base(active_mods)
local k2so_profile = modern_catalogue.is_k2so(active_mods)
local bob_angel_f210_profile = modern_catalogue.bob_angel_f210_profile(active_mods)
local bob_tech_profile = require("compatibility.bob_tech_profile")
local bob_tech_active = bob_angel_f210_profile == nil and bob_tech_profile.applies(active_mods)
local bob_core_profile = require("compatibility.bob_core_profile")
local bob_core_active = bob_core_profile.applies(active_mods)
local bob_plates_profile = require("compatibility.bob_plates_profile").select(active_mods)

local function copy(value, seen)
  if type(value) ~= "table" then return value end
  seen = seen or {}
  if seen[value] then error("MIR catalogue declaration contains a cycle", 3) end
  seen[value] = true
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item, seen) end
  seen[value] = nil
  return out
end
local runtime_private_credit_ids = INTERNAL_CREDIT_IDS
local inactive_plates = {}

function M.inactive_plates()
  return copy(inactive_plates)
end

-- Settings use the profile and declaration tables alone. Data final fixes and
-- control share this selection, with raw recipe checks only during publication.
function M.select_modern(active, raw, withheld, build_native_candidate, values)
  local selected = modern_catalogue.select(active, raw, withheld, build_native_candidate)
  if selected.bob_angel_f210_profile or selected.bob_tech_materials then
    selected.bob_angel_f210_materials, selected.casting_withheld =
      require("compatibility.bob_angel_casting").append(selected.bob_angel_f210_materials, raw, copy, values,
        selected.bob_tech_materials)
  end
  if selected.bob_angel_f210_profile or selected.bob_tech_materials or selected.bob_core or selected.bob_plates_profile then
    selected.inactive_plates = require("compatibility.bob_angel_casting").inactive(selected, raw)
  end
  return selected
end

-- These detached historical holders preserve earned effects during one-time
-- recovery. They are not authored Library research rows or foreign catalogue
-- entries. Return a copy so callers cannot alter this identity boundary.
function M.internal_credit_ids()
  return copy(runtime_private_credit_ids)
end

local function stream_settings(family)
  return {"ips-enable-" .. family, "ips-cost-base-" .. family, "ips-cost-linear-increment-" .. family,
    "ips-cost-growth-" .. family, "ips-max-level-" .. family, "ips-research-time-" .. family,
    "ips-effect-per-level-" .. family}
end
local function continuation_settings(key)
  return {"mir-enable-" .. key, "mir-cost-base-" .. key, "mir-cost-linear-increment-" .. key,
    "mir-cost-growth-" .. key, "mir-max-level-" .. key, "mir-research-time-" .. key,
    "mir-effect-per-level-" .. key}
end

local function locale_key(value)
  if type(value) == "string" then return value end
  return type(value) == "table" and value[1] or nil
end
local function first_recipe(definition)
  local effect = definition.effects and definition.effects[1]
  return effect and effect.recipe or nil
end
local function named_productivity_recipes(routes)
  local out, seen = {}, {}
  if type(routes) ~= "table" then error("MIR catalogue material routes are invalid", 3) end
  for index, route in ipairs(routes) do
    local recipe = type(route) == "table" and route.recipe or nil
    if type(recipe) ~= "string" or recipe == "" or seen[recipe] then
      error("MIR catalogue material routes must name unique recipes", 3)
    end
    seen[recipe], out[index] = true, recipe
  end
  if #out == 0 then error("MIR catalogue material routes are empty", 3) end
  return out
end
-- The F200 4.7 controller recorded its cap ownership before the newer
-- transported finalizer existed.  Keep that predecessor identity on exactly
-- the named generated stream/base-continuation rows selected for F200; no
-- runtime scan or generic legacy-policy fallback gets this authority.
local function historical_binding(source, operation)
  if target.id == "f200" and (source == "generated-stream" or source == "base-continuation") then
    return {source=source, operation="runtime-settings-transport", target="f200",
      policy_transport="settings-derived-v3", ownership_kind="settings-derived-v3"}
  end
  return {source=source, operation=operation}
end

local function generated_row(id, family, order, locale, recipe)
  return {id=id, family=family, progression=1, native_order=order, setting="ips-enable-" .. family,
    cap_setting="ips-max-level-" .. family, settings=stream_settings(family), recipe=recipe, locale_key=locale,
    ownership_kind="authored_generated", legacy_binding=historical_binding("generated-stream", "emit")}
end

function M.generated_definition_row(definition)
  return generated_row(definition.id or ("recipe-prod-" .. definition.key .. "-1"), definition.family,
    definition.order, locale_key(definition.localised_name), first_recipe(definition))
end

local function imersite_rows()
  local contract = require("research.k2_imersite")
  local settings = stream_settings(contract.stream)
  return {
    {id=contract.early.id, family=contract.early.family, progression=contract.early.first_level,
      native_order=contract.early.order, setting="ips-enable-" .. contract.stream,
      cap_setting="ips-max-level-" .. contract.stream, settings=settings,
      recipe=contract.effect.recipe, locale_key="description.productivity-bonus", ownership_kind="authored_generated",
      legacy_binding=historical_binding("generated-stream", "emit")},
    {id=contract.continuation.id, family=contract.continuation.family, progression=contract.continuation.first_level,
      native_order=contract.continuation.order, setting="ips-enable-" .. contract.stream,
      cap_setting="ips-max-level-" .. contract.stream, settings=settings,
      recipe=contract.effect.recipe, locale_key="description.productivity-bonus", ownership_kind="authored_generated",
      legacy_binding=historical_binding("generated-stream", "emit")},
  }
end

local function bob_tech_rows()
  if not bob_tech_active then return {} end
  local rows = {}
  for _, definition in ipairs(require("research.bob_tech_materials")) do
    for _, stage in ipairs({definition.early, definition.continuation}) do
      if stage then
        local row = generated_row(stage.id, definition.key, stage.order,
          "description.productivity-bonus", definition.routes[1].recipe)
        row.progression = stage.first_level or 1
        row.productivity_ceiling = definition.productivity_ceiling
        -- Runtime cap admission receives the finite authored routes that this
        -- profile bound in data-final.  Tin has no unproven level-four row.
        row.productivity_recipes = named_productivity_recipes(definition.routes)
        rows[#rows + 1] = row
      end
    end
  end
  return rows
end

local function material_rows(definitions, guarded_unavailability)
  local rows = {}
  for _, definition in ipairs(definitions) do
    for _, stage in ipairs({definition.early, definition.continuation}) do
      local row = generated_row(stage.id, definition.key, stage.order,
        "description.productivity-bonus", definition.routes[1].recipe)
      row.progression = stage.first_level or 1
      row.productivity_ceiling = definition.productivity_ceiling
      row.productivity_recipes = named_productivity_recipes(definition.routes)
      if definition.guarded_unavailability and not definition.continuation then
        row.terminal_material_level = stage.max_level
      end
      if guarded_unavailability or definition.guarded_unavailability then
        row.retain_unavailable_cap_right = true
        -- Unsafe returning routes must stop spending science, unlike retired
        -- native-owner streams with an admitted pending-completion contract.
        row.cancel_queued_when_unavailable = true
      end
      rows[#rows + 1] = row
    end
  end
  return rows
end

local function bob_core_rows()
  if not bob_core_active then return {} end
  return material_rows(require("research.bob_core_materials"), true)
end

local function bob_plates_rows()
  if bob_plates_profile == nil then return {} end
  return material_rows(require("research.bob_plates_materials").material_definitions(bob_plates_profile), true)
end

local function py_material_rows()
  local rows = {}
  for _, definition in ipairs(require("research.py_materials")) do
    for _, stage in ipairs({definition.early, definition.continuation}) do
      local row = generated_row(stage.id, definition.key, stage.order,
        "description.productivity-bonus", definition.routes[1].recipe)
      row.progression = stage.first_level or 1
      rows[#rows + 1] = row
    end
  end
  return rows
end

local function static_rows(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage,
    worker_default_split, native_routes)
  runtime_private_credit_ids = copy(INTERNAL_CREDIT_IDS)
  local rows = {generated_row(GEAR_ID, "research_gears", "p[research_gears]",
    "technology-name.more-infinite-research.research_gears", "iron-gear-wheel")}
  for _, row in ipairs(bob_tech_rows()) do rows[#rows + 1] = row end
  for _, row in ipairs(bob_core_rows()) do rows[#rows + 1] = row end
  for _, row in ipairs(bob_plates_rows()) do rows[#rows + 1] = row end
  for _, row in ipairs(material_rows(modern_catalogue.angel_material_definitions(active_mods))) do rows[#rows + 1] = row end
  if target.id == "f210" and type(active_mods["real-industrial-chemistry"]) == "string" then
    local ric = require("integrations.ric.profile")
    if ric.is_marine(settings and settings.startup) then
      rows[#rows + 1] = generated_row(ric.id, ric.family, ric.order, nil, ric.recipe)
    end
  end
  local selected
  if ordinary_profile or k2_base_profile or k2so_profile then
    selected = M.select_modern(active_mods, nil, withheld_native_owners)
    if native_routes ~= nil then
      local retained, consumed = {}, {}
      for _, continuation in ipairs(selected.continuations) do
        local route = native_routes[continuation.family]
        if route == nil then error("MIR missing selected continuation " .. continuation.family, 2) end
        consumed[continuation.family] = true
        if type(route) == "table" and route.owned then
          local old_identity = continuation.id == route.technology and continuation.predecessor == route.predecessor
            or continuation.family == "research-speed" and finite_research_speed
            or continuation.family == "worker-robots-storage" and worker_storage ~= nil
              and worker_storage.finite[1].name == "worker-robots-storage-4"
          continuation.id, continuation.level, continuation.predecessor = route.technology, route.level, route.predecessor
          continuation.new_native_identity = not old_identity
          retained[#retained + 1] = continuation
        end
      end
      for family in pairs(native_routes) do
        if not consumed[family] then error("MIR unexpected selected continuation " .. family, 2) end
      end
      selected.continuations = retained
    elseif finite_research_speed then
      for _, continuation in ipairs(selected.continuations) do
        if continuation.id == "research-speed-7" then
          require("compatibility.modern_catalogue.finite_research_speed").use_identity(continuation)
        end
      end
    end
    if native_routes == nil and worker_storage ~= nil then
      for _, continuation in ipairs(selected.continuations) do
        if continuation.family == "worker-robots-storage" then
          require("compatibility.worker_robot_storage").use_identity(continuation, worker_storage)
        end
      end
    end
    if native_routes == nil and existing_technology_prototypes ~= nil then
      selected.continuations = modern_catalogue.omit_existing_continuations(
        selected.continuations, existing_technology_prototypes, worker_storage)
    end
  end
  if not selected then
    if space_age_active then
      rows[#rows + 1] = generated_row(AGRICULTURE_ID, "research_agricultural_growth_speed",
        "p[research_agricultural_growth_speed]", "technology-name.more-infinite-research.research_agricultural_growth_speed")
      rows[#rows + 1] = generated_row(SPOILAGE_ID, "research_spoilage_preservation",
        "p[research_spoilage_preservation]", "technology-name.more-infinite-research.research_spoilage_preservation")
    end
    return rows
  end
  inactive_plates = selected.inactive_plates or {}
  -- These normal public identities become private paid holders only in the
  -- exact selected SIF profile. Never hide their ordinary research elsewhere.
  for _, definition in ipairs(selected.sif_retained or {}) do
    runtime_private_credit_ids["recipe-prod-" .. definition.key .. "-1"] = true
  end
  for _, definition in ipairs(selected.native_paid or {}) do
    runtime_private_credit_ids["recipe-prod-" .. definition.key .. "-1"] = true
  end
  for index = 1, #selected.definitions do
    rows[#rows + 1] = M.generated_definition_row(selected.definitions[index])
  end
  if active_mods["atan-air-scrubbing"] or active_mods["atan-ash"] then
    if require("compatibility.atan_profile").select(active_mods, require("platform.target")) then
      for _, definition in ipairs(require("research.atan_productivity").runtime_rows) do
        rows[#rows + 1] = generated_row("recipe-prod-" .. definition.family .. "-1", definition.family,
          "p[" .. definition.family .. "]", nil, definition.recipe)
      end
    end
  end
  if space_age_active then
    rows[#rows + 1] = generated_row(AGRICULTURE_ID, "research_agricultural_growth_speed",
      "p[research_agricultural_growth_speed]", "technology-name.more-infinite-research.research_agricultural_growth_speed")
    rows[#rows + 1] = generated_row(SPOILAGE_ID, "research_spoilage_preservation",
      "p[research_spoilage_preservation]", "technology-name.more-infinite-research.research_spoilage_preservation")
  end
  for _, continuation in ipairs(selected.continuations) do
    local row = {id=continuation.id, family=continuation.family, progression=continuation.level,
      native_order=continuation.order or "", setting="mir-enable-" .. continuation.setting_key,
      cap_setting="mir-max-level-" .. continuation.setting_key, settings=continuation_settings(continuation.setting_key),
      locale_key=locale_key(continuation.localised_name), ownership_kind="authored_generated",
      legacy_binding=historical_binding(continuation.source, continuation.operation),
      legacy_history_excluded=continuation.new_native_identity or nil}
    rows[#rows + 1] = row
    if worker_default_split and continuation.id == "worker-robots-storage-4" and worker_storage == nil then
      row.fixed_maximum = 4
      local tail = copy(row)
      tail.id, tail.progression, tail.fixed_maximum = "mir-worker-storage-default-4", 4, nil
      rows[#rows + 1] = tail
    end
  end
  if selected.k2_imersite then
    for _, row in ipairs(imersite_rows()) do rows[#rows +1] = row end
    for _, definition in ipairs(require("research.k2_materials")) do
      for _, stage in ipairs({definition.early, definition.continuation}) do
        local row = generated_row(stage.id, definition.key, stage.order,
          "description.productivity-bonus", definition.routes[1].recipe)
        row.progression = stage.first_level or 1
        rows[#rows + 1] = row
      end
    end
  end
  if selected.bob_angel then
    for _, definition in ipairs(require("research.bob_angel_materials")) do
      for _, stage in ipairs({definition.early, definition.continuation}) do
        local row = generated_row(stage.id, definition.key, stage.order,
          "description.productivity-bonus", definition.routes[1].recipe)
        row.progression = stage.first_level or 1
        row.productivity_ceiling = definition.productivity_ceiling
        -- Runtime caps read only this finite declared route list. It names
        -- neither a foreign family nor a classifier: data-final already
        -- selected and bound these exact recipes before Factorio exposes their
        -- effective LuaRecipePrototype productivity caps.
        row.productivity_recipes = named_productivity_recipes(definition.routes)
        rows[#rows + 1] = row
      end
    end
  end
  -- Base retains copper-tungsten. Both combined F210 profiles nominate
  -- finite casting stages. Narrow BobTech can retain only a dormant zinc
  -- stage here. All three selections require final runtime ownership checks.
  if selected.bob_angel_f210_materials then
    for _, row in ipairs(material_rows(selected.bob_angel_f210_materials)) do rows[#rows + 1] = row end
  end
  if selected.py_coal then
    for _, row in ipairs(py_material_rows()) do rows[#rows + 1] = row end
  end
  if space_age_active then
    for _, owner in ipairs(modern_catalogue.native_owners(active_mods)) do
      if not withheld_native_owners or withheld_native_owners[owner.id] == nil then
        rows[#rows + 1] = {id=owner.id, family=owner.family, progression=1, native_order="", setting="ips-enable-" .. owner.family,
          cap_setting=owner.setting, settings=stream_settings(owner.family), ownership_kind="nativeowner",
          native_owner_identity=owner.id, native_admission=copy(owner.admission),
          legacy_binding={source="native-owner", operation="preserve_native_owner"}}
      end
    end
  end
  return rows
end

-- Profile imports are legal only during control parsing. These authored rows
-- have no live force/settings state; retain one compact private identity list
-- rather than rebuilding the selected profile for each Library/cap query.
-- Data-stage consumers also import this module for stable IDs only; they do
-- not need to construct runtime metadata before their own local preflights.
local runtime_rows
local runtime_rows_source
local runtime_rows_withheld
local runtime_rows_finite_research_speed
local runtime_rows_worker_storage
local runtime_rows_worker_default_split
local runtime_rows_native_routes

local function prepare_rows(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage,
    worker_default_split, native_routes)
  if worker_default_split ~= nil and type(worker_default_split) ~= "boolean" then
    error("MIR catalogue worker default split must be boolean", 3)
  end
  worker_default_split = worker_default_split == true
  if worker_default_split and target.id ~= "f200" and target.id ~= "f210" then
    error("MIR catalogue worker default split requires a modern target", 3)
  end
  finite_research_speed = finite_research_speed == true
  if runtime_rows == nil or runtime_rows_source ~= existing_technology_prototypes
      or runtime_rows_withheld ~= withheld_native_owners
      or runtime_rows_finite_research_speed ~= finite_research_speed
      or runtime_rows_worker_storage ~= worker_storage or runtime_rows_worker_default_split ~= worker_default_split
      or runtime_rows_native_routes ~= native_routes then
    runtime_rows_source = existing_technology_prototypes
    runtime_rows_withheld = withheld_native_owners
    runtime_rows_finite_research_speed = finite_research_speed
    runtime_rows_worker_storage = worker_storage
    runtime_rows_worker_default_split = worker_default_split
    runtime_rows_native_routes = native_routes
    runtime_rows = static_rows(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage,
      worker_default_split, native_routes)
  end
  return runtime_rows
end

function M.prepare(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage, worker_default_split, native_routes)
  prepare_rows(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage, worker_default_split, native_routes)
end

function M.declared(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage, worker_default_split, native_routes)
  local rows = prepare_rows(existing_technology_prototypes, withheld_native_owners, finite_research_speed, worker_storage, worker_default_split, native_routes)
  local out = {}
  for index = 1, #rows do out[index] = copy(rows[index]) end
  return out
end

return M
