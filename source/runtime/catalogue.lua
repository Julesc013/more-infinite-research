-- Control-stage adapter for the pure authored research catalogue.
-- The catalogue accepts pre-existing foreign continuations as data and never
-- reads Factorio globals itself. Native creation history distinguishes those
-- rows from the continuations MIR emitted during the same prototype stage.
local catalogue = require("research.catalogue")
local target = require("platform.target")
local modern = require("compatibility.modern_catalogue")
-- Pure transport/identity helpers are bound while control is parsed, including
-- worlds with no native mod-data export. Callbacks must never import them.
local modern_target = target.id == "f200" or target.id == "f210"
local native_adoption = modern_target and require("research.native_adoption")
local native_credit_definitions = modern_target and require("research.native_credit_definitions")

local foreign_technology_prototypes
local native_adoptions
local native_owner_definitions
local withheld_native_owners
local native_credit_groups
local native_credit_scalars
local finite_research_speed_provider
local worker_storage
local native_routes
local continuation_admissions
local native_route_creators = {}
local native_continuation_withheld = {}
local manufacturing_definitions = {}
local electronics_rows, electronics_cap_only, electronics_unavailable = {}, {}, {}
local casting_admission
local admission_facts = {}
if modern_target then
  local native_data = prototypes and prototypes.mod_data
  local adopted = native_data and native_data["more-infinite-research-native-adoptions"]
  if adopted ~= nil then
    native_owner_definitions = modern.native_owners(script and script.active_mods)
    native_adoptions, withheld_native_owners, native_credit_groups, native_credit_scalars = native_adoption.read(adopted.data,
      native_owner_definitions, admission_facts)
    worker_storage = admission_facts.worker_storage
    continuation_admissions = admission_facts.continuations
    if continuation_admissions ~= nil then
      native_routes = {}
      for family, route in pairs(continuation_admissions) do
        if type(route) == "string" then native_continuation_withheld[family] = route
        else native_routes[family] = route end
      end
    end
    if admission_facts.competing_retirements then
      require("compatibility.competing_productivity").validate_retirements(admission_facts.competing_retirements,
        script and script.active_mods, target)
    end
  end
  local live_technologies
  if prototypes ~= nil and prototypes.technology ~= nil then
    live_technologies = prototypes.technology
  elseif game ~= nil then
    live_technologies = game.technology_prototypes
  end
  local active = script and script.active_mods
  local combined = modern.bob_angel_f210_profile(active)
  local holder_only = not combined and active and active.bobtech and require("compatibility.bob_tech_profile").applies(active)
  if combined or holder_only then
    casting_admission = require("compatibility.bob_angel_casting").runtime_admission(live_technologies,
      prototypes and prototypes.get_history, require("runtime.configuration").streams, prototypes and prototypes.recipe,
      holder_only)
  end
  if active and active.bobelectronics then
    local electronics = require("compatibility.bob_electronics_productivity")
    local definitions = electronics.definitions(active, target)
    if #definitions > 0 then
      local admission = electronics.runtime_admission(definitions, live_technologies, prototypes and prototypes.recipe,
        prototypes and prototypes.get_history, require("runtime.configuration").streams, log)
      for _, definition in ipairs(definitions) do
        local status = admission[definition.id]
        if status then
          local row = catalogue.generated_definition_row(definition)
          row.legacy_history_excluded = true
          row.retain_unavailable_cap_right = true
          if status == "unobserved" then
            row.authored_prototype_unobserved = true
            electronics_cap_only[#electronics_cap_only + 1] = row
          elseif status == "dormant" then
            row.cancel_queued_when_unavailable = true
            row.productivity_recipe_unavailable = true
            electronics_cap_only[#electronics_cap_only + 1] = row
          else
            row.material_stage_max_level = 4294967295
            row.productivity_ceiling, row.productivity_recipes = 3, {definition.recipe}
            row.productivity_recipe_unavailable = status == "unavailable"
            electronics_rows[#electronics_rows + 1] = row
          end
        end
        if definition.available and status ~= "available" then
          electronics_unavailable[#electronics_unavailable + 1] = {
            family = definition.family, status = "withheld", reason = "not-available-in-bob-angel-profile",
            localised_name = electronics.localised_name(definition.family),
          }
        end
      end
    end
  end
  if live_technologies ~= nil then
    foreign_technology_prototypes = {}
    local creators = {}
    local names = {}
    if native_routes ~= nil then
      for _, route in pairs(native_routes) do
        for _, stage in ipairs(route.finite) do names[#names + 1] = stage.name end
        names[#names + 1] = route.technology
      end
      table.sort(names)
    else
      names = modern.continuation_names(script and script.active_mods)
    end
    local manufacturing = require("compatibility.automatic_productivity").manufacturing_routes(target.id)
    for _, route in ipairs(manufacturing) do
      if live_technologies[route.id] ~= nil then names[#names + 1] = route.id end
    end
    if admission_facts.worker_default_split then
      names[#names + 1] = "mir-worker-storage-default-4"
      names[#names + 1] = "mir-worker-storage-head-4"
    end
    if worker_storage ~= nil then
      local named = {}
      for _, name in ipairs(names) do named[name] = true end
      for _, stage in ipairs(worker_storage.finite) do
        if not named[stage.name] then names[#names + 1], named[stage.name] = stage.name, true end
      end
      if not named[worker_storage.technology] then names[#names + 1] = worker_storage.technology end
    end
    for _, name in ipairs(names) do
      local existing = live_technologies[name]
      if existing ~= nil then
        local get_history = prototypes and prototypes.get_history
        if type(get_history) ~= "function" then
          error("MIR runtime catalogue requires prototype creation history for " .. name, 2)
        end
        local history = get_history("technology", name)
        if type(history) ~= "table" or type(history.created) ~= "string" or history.created == "" then
          error("MIR runtime catalogue requires prototype creation history for " .. name, 2)
        end
        creators[name] = history.created
        if history.created ~= "more-infinite-research" then
          -- The exact Muria adapter's ninth level is not one of the six
          -- yieldable shared tails. Unexpected final custody must refuse,
          -- rather than admitting an unowned row to MIR's cap catalogue.
          if native_routes == nil and name == "weapon-shooting-speed-9" then
            error("MIR runtime catalogue requires MIR creation custody for weapon-shooting-speed-9", 2)
          end
          foreign_technology_prototypes[name] = existing
        end
      end
    end
    if native_routes ~= nil then
      for family, route in pairs(native_routes) do
        for _, stage in ipairs(route.finite) do
          local technology, creator = live_technologies[stage.name], creators[stage.name]
          if technology == nil or technology.level ~= tonumber(stage.name:match("%-(%d+)$"))
              or technology.max_level ~= stage.max_level or creator == nil or creator == "more-infinite-research" then
            error("MIR native continuation finite custody changed for " .. stage.name, 2)
          end
          native_route_creators[stage.name] = creator
        end
        local technology, creator = live_technologies[route.technology], creators[route.technology]
        if technology == nil or technology.level ~= route.level or technology.max_level ~= 4294967295
            or creator == nil or (creator == "more-infinite-research") ~= route.owned then
          error("MIR native continuation ownership changed for " .. family .. " (" .. route.technology .. ")", 2)
        end
        if route.predecessor ~= nil and (technology.prerequisites == nil or technology.prerequisites[route.predecessor] == nil) then
          error("MIR native continuation predecessor changed for " .. route.technology, 2)
        end
        native_route_creators[route.technology] = creator
      end
    end
    for _, route in ipairs(manufacturing) do
      if creators[route.id] == "more-infinite-research" then
        local definition = require("compatibility.modern_catalogue.manufacturing").definition(route)
        manufacturing_definitions[#manufacturing_definitions + 1] = definition
      end
    end
    if admission_facts.worker_default_split then
      local tail, head = live_technologies["mir-worker-storage-default-4"], live_technologies["mir-worker-storage-head-4"]
      if tail == nil or head == nil or tail.level ~= 4 or tail.max_level ~= 4294967295
          or head.level ~= 4 or head.max_level ~= 4294967295
          or creators["mir-worker-storage-default-4"] ~= "more-infinite-research"
          or creators["mir-worker-storage-head-4"] ~= "more-infinite-research" then
        error("MIR worker default requires its authored native owner and first-level debit", 2)
      end
      if worker_storage == nil then
        local canonical = live_technologies["worker-robots-storage-4"]
        if canonical == nil or canonical.level ~= 4 or canonical.max_level ~= 4294967295
            or creators["worker-robots-storage-4"] ~= "more-infinite-research" then
          error("MIR worker default split requires its MIR-owned default head", 2)
        end
      end
    end
    if worker_storage ~= nil then
      for _, stage in ipairs(worker_storage.finite) do
        local technology, provider = live_technologies[stage.name], creators[stage.name]
        if technology == nil or technology.max_level ~= stage.max_level or provider == nil
            or provider == "more-infinite-research" then
          error("MIR worker robot storage: finite creation custody changed for " .. stage.name, 2)
        end
        stage.provider = provider
      end
      local technology, provider = live_technologies[worker_storage.technology], creators[worker_storage.technology]
      if technology == nil or technology.max_level ~= 4294967295 or provider == nil
          or technology.level ~= nil and technology.level ~= worker_storage.level
          or (provider == "more-infinite-research") ~= worker_storage.owned then
        error("MIR worker robot storage: infinite creation custody changed for " .. worker_storage.technology, 2)
      end
      if not worker_storage.owned then worker_storage.provider = provider end
    end
    local seven = live_technologies["research-speed-7"]
    local eight = live_technologies["research-speed-8"]
    if native_routes == nil and foreign_technology_prototypes["research-speed-7"] ~= nil and seven.max_level == 7
        and (eight == nil or eight.max_level ~= 4294967295) then
      error("MIR finite research-speed route requires its infinite eighth continuation", 2)
    end
    if creators["research-speed-8"] == "more-infinite-research"
        and (native_routes == nil or native_routes["research-speed"]
          and native_routes["research-speed"].predecessor == "research-speed-7") then
      local provider = creators["research-speed-7"]
      if seven == nil or seven.max_level ~= 7 or eight.max_level ~= 4294967295
          or provider == nil or provider == "more-infinite-research" then
        error("MIR finite research-speed continuation requires foreign finite7 and MIR infinite8 custody", 2)
      end
      finite_research_speed_provider = provider
    end
    if native_routes == nil and modern.has_secretas(script and script.active_mods)
        and live_technologies["worker-robots-storage-9"] == nil then
      -- Data-stage admission may yield to a qualified earlier infinite stage.
      -- Record the delegated setting identity only when MIR9 is absent: a
      -- later foreign edit must never remove custody of an existing MIR9.
      for level = 4, 8 do
        local foreign = foreign_technology_prototypes["worker-robots-storage-" .. level]
        if foreign ~= nil and foreign.max_level == 4294967295 then
          foreign_technology_prototypes["worker-robots-storage-9"] = true
        end
      end
    end
    if native_routes == nil and modern.has_electronic_locomotives(script and script.active_mods) then
      local id = "braking-force-12"
      local twelve = live_technologies[id]
      if twelve == nil then
        for level = 8, 11 do
          local foreign = foreign_technology_prototypes["braking-force-" .. level]
          if foreign ~= nil and foreign.max_level == 4294967295 then
            foreign_technology_prototypes[id] = true
            break
          end
        end
        if not foreign_technology_prototypes[id] then
          error("MIR Electronic_Locomotives continuation requires a native infinite braking-force owner", 2)
        end
      elseif twelve.max_level ~= 4294967295 or (twelve.level ~= nil and twelve.level ~= 12) then
        error("MIR Electronic_Locomotives continuation requires an infinite braking-force-12", 2)
      end
    end
  end
  if worker_storage ~= nil and live_technologies == nil then
    error("MIR worker robot storage: missing admitted technology prototypes", 2)
  end
  if native_routes ~= nil and live_technologies == nil then
    error("MIR native continuation requires admitted technology prototypes", 2)
  end
  if admission_facts.worker_default_split and live_technologies == nil then
    error("MIR worker default split requires native technology prototypes", 2)
  end
end

local M = {}

function M.native_credit_groups()
  if not modern_target then return {} end -- Older engines have no native transport.
  return native_adoption.credit_groups(native_credit_groups)
end

-- Exact fixed-carrier rows that this current data stage emitted.  This remains
-- immutable construction provenance, not an observation of a force or save.
function M.native_credit_scalars()
  if not modern_target then return {} end
  return native_adoption.fixed_credit_scalars(native_credit_scalars)
end

function M.competing_retirements()
  return admission_facts.competing_retirements
end

function M.galore_sulfur_retired()
  return admission_facts.galore_sulfur_retired == true
end

function M.worker_default_split()
  return admission_facts.worker_default_split == true
end

-- Select and retain the bounded authored rows during control parsing, before
-- Factorio freezes imports for callbacks. Later callers receive detached rows
-- from the pure catalogue's cache.
catalogue.prepare(foreign_technology_prototypes, withheld_native_owners, finite_research_speed_provider ~= nil, worker_storage,
  admission_facts.worker_default_split, continuation_admissions)

-- Offer an inactive plate to the queue/cap lifecycle only after checking
-- the final prototype. A matching name alone grants no write authority.
local inactive_plates = {}
local inactive_plate_ids = {}
local unauthenticated_plate_ids = {}
local function mir_created_plate(name)
  local history = prototypes.get_history("technology", name)
  return type(history) == "table" and history.created == "more-infinite-research"
end

local function owned_plate(stage)
  local technology = prototypes.technology[stage.id]
  if not technology or not technology.valid or technology.name ~= stage.id
      or technology.hidden ~= true or type(technology.enabled) ~= "boolean"
      or technology.level ~= (stage.first_level or 1)
      or technology.max_level ~= (stage.first_level and 4294967295 or stage.max_level)
      or (technology.effects and next(technology.effects) ~= nil) then return false end
  return mir_created_plate(stage.id)
end
if target.id == "f210" then
  local holds = catalogue.inactive_plates()
  for _, hold in ipairs(holds) do
    local ok, owned = pcall(owned_plate, hold.stage)
    if ok and owned then
      inactive_plates[#inactive_plates + 1] = hold
      inactive_plate_ids[hold.stage.id] = true
    end
  end
  if #holds > 0 then
    -- A force flag recorded while the direct recipe was dormant is valid
    -- for MIR's own returning stage. A different creator cannot inherit it.
    for family in pairs(require("compatibility.bob_angel_f210_profile").casting_ids) do
      for _, level in ipairs({1, 4}) do
        local name = "recipe-prod-" .. family .. "-" .. level
        if not inactive_plate_ids[name] and not (casting_admission and casting_admission[name]) then
          local ok, owned = pcall(mir_created_plate, name)
          if not ok or not owned then unauthenticated_plate_ids[name] = true end
        end
      end
    end
  end
end

function M.casting_withheld(id)
  return inactive_plate_ids[id] == true or casting_admission ~= nil and casting_admission[id] == "unavailable"
end

local function copy_label(parts)
  local out = {}
  for index, part in ipairs(parts) do out[index] = type(part) == "table" and copy_label(part) or part end
  return out
end

-- These are bounded observations from control parsing. Consumers do not
-- select a profile or observe a recipe when a player opens the Library.
function M.electronics_availability()
  local rows = {}
  for index, row in ipairs(electronics_unavailable) do
    rows[index] = {family = row.family, status = row.status, reason = row.reason,
      localised_name = copy_label(row.localised_name)}
  end
  return rows
end

function M.declared(for_caps)
  local rows = catalogue.declared(foreign_technology_prototypes, withheld_native_owners, finite_research_speed_provider ~= nil, worker_storage,
    admission_facts.worker_default_split, continuation_admissions)
  if casting_admission or next(unauthenticated_plate_ids) then
    for index = #rows, 1, -1 do
      local row = rows[index]
      local status = casting_admission and casting_admission[row.id]
      if status == "unowned" or unauthenticated_plate_ids[row.id] or (status == "unobserved" and not for_caps) then
        table.remove(rows, index)
      elseif status == "unobserved" then
        row.authored_prototype_unobserved = true
        row.legacy_history_excluded = true
      elseif status == "unavailable" then
        row.casting_unavailable = true
      elseif for_caps and status == "available" then
        row.casting_admitted = true
      end
    end
  end
  if for_caps then
    for _, hold in ipairs(inactive_plates) do
      local row = catalogue.generated_definition_row({id=hold.stage.id, family=hold.key, order=hold.stage.order})
      row.legacy_history_excluded = true
      row.retain_unavailable_cap_right = true
      row.cancel_queued_when_unavailable = true
      row.casting_unavailable = true
      rows[#rows + 1] = row
    end
  end
  for _, row in ipairs(electronics_rows) do rows[#rows + 1] = row end
  if for_caps then
    for _, row in ipairs(electronics_cap_only) do rows[#rows + 1] = row end
  end
  for _, definition in ipairs(manufacturing_definitions) do
    rows[#rows + 1] = catalogue.generated_definition_row(definition)
  end
  if native_adoptions == nil or next(native_adoptions) == nil then return rows end
  for _, row in ipairs(rows) do
    local adoption = native_adoptions and native_adoptions[row.id]
    if adoption and row.ownership_kind == "nativeowner" then
      local recipes = {}
      for index, name in ipairs(adoption.recipes) do recipes[index] = name end
      row.native_adoption = {recipes=recipes, effect_change=adoption.effect_change,
        configured_change=adoption.configured_change}
    end
  end
  return rows
end

-- Withholding new settings authority does not erase a proven earlier cap.
-- These at-most-five exact declarations are solely for releasing existing
-- ownership; they never enter the Library or the new-control catalogue.
function M.restoration_only()
  local rows = {}
  if withheld_native_owners == nil or next(withheld_native_owners) == nil then return rows end
  for _, owner in ipairs(native_owner_definitions) do
    if withheld_native_owners[owner.id] ~= nil then
      local recipes = {}
      for index, recipe in ipairs(owner.admission.recipes) do recipes[index] = recipe end
      rows[#rows + 1] = {id=owner.id, family=owner.family, cap_setting=owner.setting,
        ownership_kind="nativeowner", native_owner_identity=owner.id,
        native_admission={effect_type=owner.admission.effect_type, recipes=recipes},
        legacy_binding={source="native-owner", operation="preserve_native_owner"}}
    end
  end
  return rows
end

function M.internal_credit_ids()
  local ids = catalogue.internal_credit_ids()
  for _, hold in ipairs(inactive_plates) do ids[hold.stage.id] = true end
  if native_credit_groups ~= nil then
    for _, row in ipairs(native_credit_definitions.collected_descriptors(native_credit_groups)) do
      ids[row.positive_id], ids[row.negative_id] = true, true
    end
  end
  return ids
end

function M.externally_supplied_continuation(name)
  local family = type(name) == "string" and name:match("^(.*)%-%d+$")
  local route = family and native_routes and native_routes[family]
  if route then return not route.owned end
  if name == "research-speed-7" and finite_research_speed_provider ~= nil then return false end
  if name == "worker-robots-storage-4" and worker_storage ~= nil then return not worker_storage.owned end
  return foreign_technology_prototypes ~= nil and foreign_technology_prototypes[name] ~= nil
end

function M.native_continuation_routes()
  return native_routes, native_route_creators
end

function M.native_continuation_withheld()
  return native_continuation_withheld
end

function M.finite_research_speed_provider()
  return finite_research_speed_provider
end

function M.worker_storage_route()
  if worker_storage == nil then return nil end
  local route = {technology=worker_storage.technology, level=worker_storage.level,
    predecessor=worker_storage.predecessor, owned=worker_storage.owned, provider=worker_storage.provider,
    legacy_compatible=worker_storage.legacy_compatible, prior_boundary=worker_storage.prior_boundary, finite={}}
  for index, stage in ipairs(worker_storage.finite) do
    route.finite[index] = {name=stage.name, max_level=stage.max_level, provider=stage.provider}
  end
  return route
end

return M
