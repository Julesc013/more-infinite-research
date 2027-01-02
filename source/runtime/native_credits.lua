-- Bounded reconciliation for the explicit native-credit carrier pairs.
--
-- The five-family and descriptor declarations own the rows this module reads or
-- writes.  It intentionally does not inspect recipe bonuses, reset technology
-- effects. Native levels carry signed credit. Only invested private
-- manufacturing work needs a temporary completion/cancellation subscription.
local definitions = require("research.native_credit_definitions")
local catalogue = require("runtime.catalogue")
local target = require("platform.target")
local vectors = require("runtime.native_credit_vectors")
local credit_work = require("runtime.native_credit_work")
local native_queue = require("research.native_research_queue")
local CREDIT_CONTRACTS = require("research.native_credit_contracts")
local checkpoint = require("research.worker_storage_checkpoint")
local migration_outcome = require("runtime.migration_outcome")
local q114_reader = target.id == "f210" and require("runtime.prepared_recipe_checkpoint")
local Q114_PUBLIC = q114_reader and CREDIT_CONTRACTS.q114_old_terms().public

local M = {}

local STORAGE_KEY = "mir_native_credits"
local SCHEMA = 1
local UINT32_MAX = 4294967295
local PRODUCTIVITY_EFFECT = "change-recipe-productivity"
local MIR_MOD = "more-infinite-research"
local PUBLISHED_F200_M4_VERSIONS = {
  ["4.7.20000"] = true,
  ["4.7.20001"] = true,
  ["4.7.20002"] = true,
  ["4.7.20003"] = true,
}
local function require_catalogue_export(name)
  local exported = catalogue[name]
  if type(exported) ~= "function" then
    error("MIR native credits require runtime catalogue export " .. name, 2)
  end
  return exported
end

local groups = require_catalogue_export("native_credit_groups")()
local fixed_credit_scalar_export = require_catalogue_export("native_credit_scalars")
local DESCRIPTORS = definitions.descriptors(groups)
local GALORE_DESCRIPTOR
local FIXED_BY_RECIPE = {}
for _, row in ipairs(DESCRIPTORS) do
  if row.family == "research_sulfur" and row.recipe == "vgal-coal-crushing" then GALORE_DESCRIPTOR = row end
  if not row.collected then
    if FIXED_BY_RECIPE[row.recipe] ~= nil then error("MIR native credit duplicate fixed descriptor", 2) end
    FIXED_BY_RECIPE[row.recipe] = row
  end
end
local COLLECTED_BY_KEY, COLLECTED_BY_MAIN, history_seen = {}, {}, {}
local FAMILY_IDS = CREDIT_CONTRACTS.paid_family_ids()
local function require_creation_history(name)
  if history_seen[name] then return end
  if not prototypes or type(prototypes.get_history) ~= "function" then
    error("MIR native family credit requires prototype creation history", 2)
  end
  local history = prototypes.get_history("technology", name)
  if type(history) ~= "table" or history.created ~= MIR_MOD then
    error("MIR native family credit requires MIR creation custody for " .. name, 2)
  end
  history_seen[name] = true
end
for family in pairs(groups or {}) do
  local name = FAMILY_IDS[family]
  COLLECTED_BY_MAIN[name] = {}
  require_creation_history(name)
end
for _, row in ipairs(DESCRIPTORS) do
  if row.collected then
    COLLECTED_BY_KEY[row.key] = row
    COLLECTED_BY_MAIN[row.main_id] = COLLECTED_BY_MAIN[row.main_id] or {}
    COLLECTED_BY_MAIN[row.main_id][#COLLECTED_BY_MAIN[row.main_id] + 1] = row
    for _, name in ipairs({row.main_id, row.positive_id, row.negative_id}) do
      require_creation_history(name)
    end
  end
end
local SIF_RECIPES = next(COLLECTED_BY_MAIN) ~= nil
  and definitions.published_sif_paid_recipe_sets() or nil
-- The exact published MIR4 Base origins below share this five-recipe vector
-- with the published Base betas (independent modern-f200/f210-470 captures).
local PUBLISHED_BASE_RECIPES = next(COLLECTED_BY_MAIN) ~= nil
  and CREDIT_CONTRACTS.published_beta_base_paid_recipe_sets() or nil
local pending_active = false
local q114_handoff_active = false
local q114_pending_holders = {}
local deferred_forces

local close = CREDIT_CONTRACTS.close_effect

local effect_value = require("platform.effect_value")
local binary32 = effect_value.binary32

-- Compare only the observed target representation of the positive collected
-- scalar. These conversions were measured on2.0.77 and2.1.23; an interval can
-- admit a different native quantum. No contribution or saved mask is inferred.
local function native_effect_change_matches(actual, expected)
  if type(actual) ~= "number" or type(expected) ~= "number"
      or actual ~= actual or expected ~= expected or expected <= 0 then return false end
  if target.id == "f200" then
    -- EffectValue's signed16-bit hundredths wrap outside this authored range.
    -- Refuse those descriptors rather than adopting a wrapped contribution.
    if expected > 327.67 then return false end
    local units = effect_value.f200_units(expected)
    return actual == binary32(units / 100)
  elseif target.id == "f210" then
    if expected > 1000 then return false end
    return actual == effect_value.f210_change(expected)
  end
  return false
end

-- The private data-stage map states exactly which static carrier pairs the
-- current package emitted and their raw authored positive deltas.  It does not
-- grant a historical baseline; it only makes a present pair inspectable at the
-- target's established native representation.
local function fixed_credit_scalars()
  local value = fixed_credit_scalar_export()
  if type(value) ~= "table" or getmetatable(value) ~= nil then
    error("MIR native credits require plain fixed-credit construction data", 2)
  end
  local out = {}
  for recipe, change in pairs(value) do
    if FIXED_BY_RECIPE[recipe] == nil or type(change) ~= "number" or change ~= change
        or change <= 0 or change == math.huge or change == -math.huge then
      error("MIR native credits have invalid fixed-credit construction data", 2)
    end
    out[recipe] = change
  end
  return out
end

local function integer(value)
  return type(value) == "number" and value == value
    and value ~= math.huge and value ~= -math.huge and value == math.floor(value)
end

-- A signed completed-level credit uses two one-based uint32 carriers, so
-- either sign may reach UINT32_MAX - 1, but neither carrier can encode more.
local function valid_carrier_offset(value)
  return integer(value) and value > -UINT32_MAX and value < UINT32_MAX
end

local function valid_force(force)
  return force and force.valid ~= false and integer(force.index)
end

local function existing_state()
  local value = storage[STORAGE_KEY]
  if value == nil then return nil end
  if type(value) ~= "table" or value.schema ~= SCHEMA or type(value.forces) ~= "table" then
    migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit storage")
  end
  if value.prepared ~= nil and type(value.prepared) ~= "table" then
    migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported prepared recipe work")
  end
  if value.q114_handoff ~= nil and type(value.q114_handoff) ~= "table" then
    migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported BobTech science handoff")
  end
  if value.deferred ~= nil and type(value.deferred) ~= "table" then
    migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit hold")
  end
  return value
end

local function ensure_state()
  local value = existing_state()
  if value then return value end
  value = {schema = SCHEMA, forces = {}}
  storage[STORAGE_KEY] = value
  return value
end

local function validate_records(records)
  if records == nil then return end
  if type(records) ~= "table" then
    migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit force storage")
  end
  for recipe, record in pairs(records) do
    if type(recipe) ~= "string" or type(record) ~= "table"
        or type(record.included) ~= "boolean" or not integer(record.offset) then
      migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit record")
    end
    if recipe:find("\0", 1, true) then
      local family, name = recipe:match("^(.-)%z(.+)$")
      if FAMILY_IDS[family] == nil or not name or name:find("\0", 1, true)
          or type(record.private) ~= "boolean" or type(record.payable) ~= "boolean"
          or not integer(record.pending) or record.pending < 0
          or not integer(record.completed) or record.completed < 0 then
        migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native family credit record", nil, family)
      end
      if record.basis ~= nil then
        if type(record.basis) ~= "table" or getmetatable(record.basis) ~= nil or record.basis[name] ~= 1 then
          migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit vector basis", nil, family)
        end
        for member, weight in pairs(record.basis) do
          if type(member) ~= "string" or member == "" or member:find("\0",1,true)
              or type(weight) ~= "number" or weight ~= weight or weight <= 0 or weight == math.huge then
            migration_outcome.defer("recipe-credit-unresolved", "MIR unsupported native credit vector basis", nil, family)
          end
        end
      end
    end
  end
end

local function records_for(force, create)
  local current = create and ensure_state() or existing_state()
  if not current then return nil end
  local records = current.forces[force.index]
  validate_records(records)
  if records == nil and create then
    records = {}
    current.forces[force.index] = records
  end
  return records
end

local function clear_force(index)
  if not integer(index) then return end
  local current = existing_state()
  if not current then return end
  current.forces[index] = nil
  if type(current.families) == "table" then current.families[index] = nil end
  if current.prepared then current.prepared[index] = nil end
  if current.deferred then current.deferred[index] = nil end
  if next(current.forces) == nil and (not current.deferred or next(current.deferred) == nil) then
    storage[STORAGE_KEY] = nil
  end
end

local function force_deferred(index)
  return deferred_forces and deferred_forces[index] == true
end

M.is_deferred_force = force_deferred

local function named_main_effect(prototype, recipe)
  local effects = prototype and prototype.effects
  if type(effects) ~= "table" then return nil, false end
  local found = nil
  for index = 1, #effects do
    local effect = effects[index]
    if type(effect) == "table" and effect.recipe == recipe then
      if effect.type ~= PRODUCTIVITY_EFFECT or found ~= nil
          or type(effect.change) ~= "number" then
        return nil, false
      end
      found = effect.change
    end
  end
  return found, true
end

local function carrier_effects(technology, descriptor, direction)
  local name = direction == "positive" and descriptor.positive_id or descriptor.negative_id
  local prototype = technology and technology.prototype
  local effects = prototype and prototype.effects
  if technology == nil or technology.valid == false or technology.name ~= name
      or prototype == nil or prototype.name ~= name
      or prototype.level ~= 1 or prototype.max_level ~= UINT32_MAX
      or prototype.hidden ~= true or prototype.enabled ~= false
      or prototype.visible_when_disabled ~= false
      or type(effects) ~= "table" or #effects == 0 then
    return nil
  end
  return effects
end

local function carrier_scalar(technology, descriptor, direction)
  local effects = carrier_effects(technology, descriptor, direction)
  if effects == nil or #effects ~= 1 or next(effects) ~= 1 or next(effects,1) ~= nil then return nil end
  local effect = effects[1]
  if type(effect) ~= "table" or effect.type ~= PRODUCTIVITY_EFFECT
      or effect.recipe ~= descriptor.recipe or type(effect.change) ~= "number"
      or effect.change ~= effect.change or effect.change == math.huge
      or effect.change == -math.huge then
    return nil
  end
  return effect.change
end

local function carrier_vector(positive, negative, descriptor)
  if not descriptor.collected then return nil end
  local p = carrier_effects(positive, descriptor, "positive")
  local n = carrier_effects(negative, descriptor, "negative")
  local history, history_observed
  local function with_reference(rejection)
    if rejection and history_observed then
      rejection.reference_history_observed = true
      rejection.reference_created = type(history)=="table" and history.created or nil
    end
    return rejection
  end
  local function reject(reason,role) return nil,nil,with_reference({reason=reason,role=role}) end
  if not p then return reject("carrier-shape","positive") end
  if not n then return reject("carrier-shape","negative") end
  if #p < 2 then return reject("vector-not-expanded","positive") end
  local name = definitions.vector_reference(descriptor.family, descriptor.recipe)
  local reference = prototypes and prototypes.technology and prototypes.technology[name]
  history = reference and prototypes.get_history("technology", name)
  history_observed = reference ~= nil
  if not reference then return reject("reference-missing","reference") end
  if reference.valid == false then return reject("reference-invalid","reference") end
  if reference.name ~= name then return reject("reference-identity","reference") end
  if reference.hidden == true then return reject("reference-hidden","reference") end
  if reference.level ~= 1 then return reject("reference-start-level","reference") end
  if reference.max_level ~= UINT32_MAX then return reject("reference-max-level","reference") end
  if type(history) ~= "table" or type(history.created) ~= "string" or history.created == ""
      or history.created == MIR_MOD then return reject("reference-creation-history","reference") end
  local vector, basis, rejection = vectors.pair(p, n, descriptor.recipe, reference.effects, descriptor.change,
    native_effect_change_matches, close)
  return vector, basis, with_reference(rejection)
end

local function completed_infinite(technology)
  if technology == nil or technology.valid == false or not integer(technology.level)
      or technology.level < 1 or type(technology.researched) ~= "boolean" then
    return nil
  end
  return technology.level - 1 + (technology.researched and 1 or 0)
end

local function paid_levels_match(force, observation, positive_count, negative_count, positive_written, negative_written)
  local technologies, descriptor = force.technologies, observation.descriptor
  local positive, negative = technologies[descriptor.positive_id], technologies[descriptor.negative_id]
  return completed_infinite(technologies[descriptor.main_id]) == observation.completed
    and positive == observation.positive and negative == observation.negative
    and completed_infinite(positive) == positive_count and completed_infinite(negative) == negative_count
    and (not positive_written or positive.enabled == false)
    and (not negative_written or negative.enabled == false)
end

local function inspect_with_mask(force, descriptor, scope)
  local technologies = force and force.technologies
  if technologies == nil then return nil end
  local main = technologies[descriptor.main_id]
  local positive = technologies[descriptor.positive_id]
  local negative = technologies[descriptor.negative_id]
  local positive_scalar = carrier_scalar(positive, descriptor, "positive")
  local negative_scalar = carrier_scalar(negative, descriptor, "negative")
  local vector, basis, rejection
  if positive_scalar == nil or negative_scalar == nil then
    vector, basis, rejection = carrier_vector(positive, negative, descriptor)
    if vector then positive_scalar, negative_scalar = vector[descriptor.recipe], -vector[descriptor.recipe] end
  end
  if type(positive_scalar) ~= "number" or positive_scalar < 0 or negative_scalar == nil then
    return nil,rejection or {reason="carrier-scalar"}
  end
  if descriptor.collected and not native_effect_change_matches(positive_scalar, descriptor.change) then
    return nil,{reason="carrier-native-scalar"}
  end
  if positive_scalar == 0 then
    -- Only a valid collected descriptor normalized to zero can reach here.
    -- Its paired effect must also be exactly zero; counts still prove history.
    if not descriptor.collected or negative_scalar ~= 0 then return nil,{reason="carrier-zero-pair"} end
  elseif not close(negative_scalar, -positive_scalar) then return nil,{reason="carrier-scalar-pair"} end
  local positive_completed = completed_infinite(positive)
  local negative_completed = completed_infinite(negative)
  if positive_completed == nil or negative_completed == nil then return nil,{reason="carrier-completed-count"} end
  local prototype = main and main.prototype
  if main == nil or main.valid == false or main.name ~= descriptor.main_id
      or prototype == nil or prototype.name ~= descriptor.main_id
      or prototype.level ~= 1 or prototype.max_level ~= UINT32_MAX then
    return nil,{reason="main-shape"}
  end
  local main_completed = completed_infinite(main)
  if main_completed == nil then return nil,{reason="main-completed-count"} end
  local effect, effects_valid
  if scope then
    effect = scope.values[descriptor.recipe]
    effects_valid = scope.valid and (scope.expanded or effect ~= false)
  else effect, effects_valid = named_main_effect(prototype, descriptor.recipe) end
  if not effects_valid or (not (scope and scope.expanded) and effect ~= nil and (positive_scalar == 0 and effect ~= 0
      or not close(effect, positive_scalar))) then return nil,{reason="main-effect"} end
  return {
    descriptor = descriptor,
    included = effect ~= nil,
    completed = main_completed,
    offset = positive_completed - negative_completed,
    positive = positive,
    negative = negative,
    positive_completed = positive_completed,
    negative_completed = negative_completed,
    private = prototype.hidden == true,
    vector = vector,
    scalar = positive_scalar,
    basis = basis or {[descriptor.recipe]=1},
  }
end

-- Static carrier pairs are never inferred from their current public main
-- effect.  Their current construction declaration supplies the raw authored
-- scalar; the existing target adapter checks each observed signed effect.
-- A missing declaration is optional only when both signed holders are absent,
-- the generic main carries no effect for this recipe, and no saved record can
-- represent paid work.
local function inspect_fixed_credit(force, descriptor, expected, record, witnessed_empty)
  local technologies = force and force.technologies
  local main = technologies and technologies[descriptor.main_id]
  local positive = technologies and technologies[descriptor.positive_id]
  local negative = technologies and technologies[descriptor.negative_id]
  local prototype = main and main.prototype
  local valid_main = main ~= nil and main.valid ~= false and main.name == descriptor.main_id
    and prototype ~= nil and prototype.name == descriptor.main_id
    and prototype.level == 1 and prototype.max_level == UINT32_MAX
  if expected == nil then
    -- An authenticated predecessor can establish complete empty ownership
    -- before the engine drops the optional recipe and all three identities.
    -- Neither an offset of zero nor a missing scalar alone establishes that.
    if witnessed_empty and record and record.offset == 0 and technologies ~= nil
        and positive == nil and negative == nil and main == nil
        and prototypes and prototypes.recipe and prototypes.recipe[descriptor.recipe] == nil then
      return nil, nil, true
    end
    -- A fixed row can be optional because its recipe was not present when
    -- this package was constructed.  The unrelated authored main may still
    -- exist, but it must not carry this recipe's effect and neither signed
    -- carrier may exist.  A record can make that formerly optional absence
    -- paid state, so only the explicit unearned zero form remains harmless.
    if positive == nil and negative == nil then
      local effect, effects_valid = nil, true
      if main ~= nil then effect, effects_valid = named_main_effect(prototype, descriptor.recipe) end
      if effects_valid ~= false and effect == nil then
        if record == nil or record.included == false and record.offset == 0 then return nil end
        return nil, {reason="required-fixed-credit-absent",
          completely_absent=technologies ~= nil and (main == nil or valid_main)
            and prototypes and prototypes.recipe and prototypes.recipe[descriptor.recipe] == nil}
      end
    end
    return nil, {reason="undeclared-fixed-credit-present"}
  end
  if not valid_main then
    return nil, {reason="main-shape"}
  end
  local positive_scalar = carrier_scalar(positive, descriptor, "positive")
  local negative_scalar = carrier_scalar(negative, descriptor, "negative")
  if not native_effect_change_matches(positive_scalar, expected)
      or not native_effect_change_matches(type(negative_scalar) == "number" and -negative_scalar or nil, expected) then
    return nil, {reason="carrier-native-scalar", expected=expected,
      positive=positive_scalar, negative=negative_scalar}
  end
  local positive_completed = completed_infinite(positive)
  local negative_completed = completed_infinite(negative)
  local main_completed = completed_infinite(main)
  if positive_completed == nil or negative_completed == nil or main_completed == nil then
    return nil, {reason="carrier-or-main-completed-count"}
  end
  local effect, effects_valid = named_main_effect(prototype, descriptor.recipe)
  if not effects_valid or effect ~= nil and not native_effect_change_matches(effect, expected) then
    return nil, {reason="main-native-scalar", expected=expected, main=effect}
  end
  return {
    descriptor=descriptor, included=effect ~= nil, completed=main_completed,
    offset=positive_completed-negative_completed, positive=positive, negative=negative,
    positive_completed=positive_completed, negative_completed=negative_completed,
    private=prototype.hidden == true, scalar=positive_scalar, basis={[descriptor.recipe]=1},
  }
end

local function fixed_failure_detail(force, descriptor, expected, rejection)
  local function value(item)
    if type(item) == "number" or type(item) == "boolean" or type(item) == "string" or item == nil then return tostring(item) end
    return "<" .. type(item) .. ">"
  end
  local function scalar(item)
    -- A rejection can occur before a later scalar is read. Do not imply that
    -- its holder/effect was established absent merely because this diagnostic
    -- path did not observe a value.
    if item == nil then return "unavailable" end
    if type(item) ~= "number" or item ~= item or item == math.huge or item == -math.huge then return "invalid" end
    return tostring(item)
  end
  return "MIR native fixed credit has invalid construction or paid-state evidence [MIR-FIXED-CREDIT"
    .. " force=" .. value(force and force.index) .. " recipe=" .. descriptor.recipe
    .. " expected_raw_change=" .. scalar(expected) .. " reason=" .. value(rejection and rejection.reason)
    .. " observed_positive=" .. scalar(rejection and rejection.positive)
    .. " observed_negative=" .. scalar(rejection and rejection.negative)
    .. " observed_main=" .. scalar(rejection and rejection.main) .. "]"
end

local function fixed_observations(force, witnessed_empty, effects_reset)
  local scalars = fixed_credit_scalars()
  local records = records_for(force, false)
  validate_records(records)
  local out, retire, absent_credit = {}, {}, nil
  for _, descriptor in ipairs(DESCRIPTORS) do
    if not descriptor.collected then
      local expected = scalars[descriptor.recipe]
      local record = records and records[descriptor.recipe]
      local observation, rejection, retirement = inspect_fixed_credit(force, descriptor, expected, record,
        witnessed_empty and witnessed_empty[descriptor.recipe] == true)
      if rejection then
        local detail = fixed_failure_detail(force, descriptor, expected, rejection)
        if effects_reset and rejection.completely_absent then
          absent_credit = absent_credit or detail
        else
          migration_outcome.defer("recipe-credit-unresolved", detail, force.index, descriptor.family)
        end
      end
      if observation then out[#out + 1] = observation end
      if retirement then retire[#retire + 1] = {recipe=descriptor.recipe, record=record, included=record.included} end
    end
  end
  return out, retire, absent_credit
end

-- A native infinite carrier has a uint32 level and represents zero at level
-- one. Calculate the exact level adjustment before reconciliation so a later
-- force cannot discover an unrepresentable offset after an earlier force was
-- already changed. Galore's recorded baseline is part of the same fixed-row
-- plan, rather than a special post-write adjustment.
local function projected_fixed_offset(force, observation, record, galore_baselines)
  local offset
  if record == nil then
    offset = observation.offset
    local prior = galore_baselines and galore_baselines[force.index]
    if observation.descriptor == GALORE_DESCRIPTOR and prior ~= nil then
      offset = offset + ((prior and 1 or 0) - (observation.included and 1 or 0)) * observation.completed
    end
  else
    local old_included = record.included and 1 or 0
    local new_included = observation.included and 1 or 0
    offset = record.offset + (old_included - new_included) * observation.completed
  end
  if not valid_carrier_offset(offset) then
    migration_outcome.defer("recipe-credit-unresolved",
      "MIR native fixed credit projected carrier level exceeds the uint32 setter range"
      .. " [MIR-FIXED-CREDIT force=" .. tostring(force.index)
      .. " recipe=" .. observation.descriptor.recipe .. "]", force.index, observation.descriptor.family)
  end
  return offset
end

local function preflight_fixed_offsets(fixed_plans, galore_baselines, discard_existing)
  for _, plan in pairs(fixed_plans or {}) do
    local records = records_for(plan.force, false)
    validate_records(records)
    for _, observation in ipairs(plan.observations) do
      -- Force-created/reset clears this force's ledger before reconciliation.
      -- It still validates any stale indexed record above, but its new carrier
      -- plan must use the same fresh baseline the writer will see afterwards.
      local record = not discard_existing and records and records[observation.descriptor.recipe] or nil
      projected_fixed_offset(plan.force, observation, record, galore_baselines)
    end
  end
end

-- Error-path-only observation; no state/level writes or broad scans.
local function family_failure_detail(force, descriptor, scope, rejection)
  local function text(value)
    local kind = type(value)
    if kind == "string" then
      local escaped = value:gsub("[%z\1-\31\127-\255]", function(c)
        return string.format("\\x%02X", string.byte(c))
      end)
      if #escaped > 180 then escaped = escaped:sub(1, 177) .. "..." end
      return string.format("%q", escaped)
    end
    if kind == "number" or kind == "boolean" or value == nil then return tostring(value) end
    return "<" .. kind .. ">"
  end
  local fields = {}
  local function add(name, value) fields[#fields + 1] = name .. "=" .. text(value) end
  add("family", descriptor.family)
  add("recipe", descriptor.recipe)
  add("force", force and force.index)
  add("expected_change", descriptor.change)
  add("scope_valid", scope and scope.valid)
  if scope and scope.values then add("main_recipe_change", scope.values[descriptor.recipe]) end
  if rejection then
    for _,name in ipairs({"reason","role","recipe","component","positive","negative","reference","expected",
        "component_type","effect_type","change"}) do
      if rejection[name] ~= nil then add("rejection." .. name,rejection[name]) end
    end
  end
  local reference_id = definitions.vector_reference(descriptor.family, descriptor.recipe)
  local reference = prototypes and prototypes.technology and prototypes.technology[reference_id]
  add("reference.id",reference_id)
  add("reference.present",reference ~= nil)
  if reference then
    add("reference.valid",reference.valid)
    if reference.valid ~= false then
      add("reference.name",reference.name)
      add("reference.first",reference.level)
      add("reference.max",reference.max_level)
      add("reference.hidden",reference.hidden)
      if rejection and rejection.reference_history_observed then
        add("reference.created",rejection.reference_created)
      end
      add("reference.effects_type",type(reference.effects))
      if type(reference.effects)=="table" then add("reference.effects_count",#reference.effects) end
    end
  end
  local technologies = force and force.technologies
  for _, part in ipairs({{"main", descriptor.main_id}, {"positive", descriptor.positive_id},
      {"negative", descriptor.negative_id}}) do
    local label, id = part[1], part[2]
    local technology = technologies and technologies[id]
    add(label .. ".id", id)
    if technology == nil then
      add(label .. ".present", false)
    elseif technology.valid == false then
      add(label .. ".valid", false)
    else
      add(label .. ".name", technology.name)
      add(label .. ".level", technology.level)
      add(label .. ".researched", technology.researched)
      local prototype = technology.prototype
      if prototype == nil then
        add(label .. ".prototype", "missing")
      elseif prototype.valid == false then
        add(label .. ".prototype_valid", false)
      else
        add(label .. ".prototype_name", prototype.name)
        add(label .. ".first", prototype.level)
        add(label .. ".max", prototype.max_level)
        add(label .. ".hidden", prototype.hidden)
        add(label .. ".enabled", prototype.enabled)
        add(label .. ".visible_disabled", prototype.visible_when_disabled)
        local effects = prototype.effects
        add(label .. ".effects_type", type(effects))
        if type(effects) == "table" then
          add(label .. ".effects_count", #effects)
          if label ~= "main" then
            local effect = effects[1]
            if type(effect) == "table" then
              add(label .. ".effect_type", effect.type)
              add(label .. ".recipe", effect.recipe)
              add(label .. ".change", effect.change)
            end
          end
        end
      end
    end
  end
  return "MIR native family credit has invalid main or carrier [MIR-FAMILY-CREDIT "
    .. table.concat(fields, "; ") .. "]"
end

local function family_observations(force, selected)
  local out, scopes, by_main = {}, {}, {}
  for _, descriptor in ipairs(selected or DESCRIPTORS) do
    if descriptor.collected then
      local scope = scopes[descriptor.main_id]
      if scope == nil then
        local main = force.technologies[descriptor.main_id]
        local effects = main and main.prototype and main.prototype.effects
        scope = {valid=type(effects) == "table", values={}}
        for _, row in ipairs(COLLECTED_BY_MAIN[descriptor.main_id]) do
          for _, id in ipairs({row.positive_id,row.negative_id}) do
            local holder=force.technologies[id]
            local value=holder and holder.prototype and holder.prototype.effects
            if type(value)=="table" and #value>1 then scope.expanded=true end
          end
        end
        for _, effect in ipairs(scope.valid and effects or {}) do
          if type(effect) == "table" and type(effect.recipe) == "string" then
            if scope.values[effect.recipe] ~= nil or effect.type ~= PRODUCTIVITY_EFFECT
                or type(effect.change) ~= "number" or effect.change ~= effect.change
                or effect.change == math.huge or effect.change == -math.huge then
              scope.values[effect.recipe] = false
            else scope.values[effect.recipe] = effect.change end
          end
        end
        scopes[descriptor.main_id] = scope
      end
      local observation, rejection = inspect_with_mask(force, descriptor, scope)
      if observation == nil then
        migration_outcome.defer("recipe-credit-unresolved", family_failure_detail(force, descriptor, scope, rejection),
          force.index, descriptor.family)
      end
      by_main[descriptor.main_id]=by_main[descriptor.main_id] or {}
      by_main[descriptor.main_id][#by_main[descriptor.main_id]+1]=observation
      out[#out + 1] = observation
    end
  end
  for id, rows in pairs(by_main) do
    if scopes[id].expanded then
      local included=vectors.inclusions(force.technologies[id].prototype.effects,rows,close)
      if included == nil then
        migration_outcome.defer("recipe-credit-unresolved",
          "MIR native family credit has inconsistent expanded main vector: " .. id, force.index, rows[1].descriptor.family)
      end
      for index, observation in ipairs(rows) do observation.included=included[index] end
    end
  end
  return out
end

local function set_level_and_disable(technology, wanted)
  -- A level-one infinite carrier can also report one completed level through
  -- researched=true. Assign its level in that case too, so the native level
  -- setter is the sole materialization operation and clears that completion.
  if technology.level == wanted and technology.researched ~= true then return false end
  technology.level = wanted
  -- F200's native setter enables a hidden carrier.  Re-disable only after our
  -- own named-carrier write; this changes neither native units nor effects.
  technology.enabled = false
  return true
end

local function signed_counts(offset)
  return math.max(0, offset), math.max(0, -offset)
end

local function apply_offset(observation, offset)
  if not valid_carrier_offset(offset) then
    error("MIR native credit offset exceeds the uint32 carrier setter range", 3)
  end
  local positive, negative = signed_counts(offset)
  local positive_written = set_level_and_disable(observation.positive, 1 + positive)
  local negative_written = set_level_and_disable(observation.negative, 1 + negative)
  return positive_written, negative_written
end

local function fixed_settlement_failure(force, observation, reason)
  error("MIR " .. reason .. " for " .. observation.descriptor.recipe
    .. " on force " .. force.index .. "; restore original save and inputs", 3)
end

local function reconcile_force(force, galore_baselines, prepared_observations)
  if not valid_force(force) then return end
  local existing = records_for(force, false)
  -- Validate all stored values before any native write.  It is legitimate for
  -- a force to have no ledger yet: the first successful observation below is
  -- a baseline, not a guessed historic preference.
  validate_records(existing)

  local observations = prepared_observations or fixed_observations(force)
  if #observations == 0 then return end

  local plans = {}
  for index = 1, #observations do
    local observation = observations[index]
    local record = existing and existing[observation.descriptor.recipe]
    local offset = projected_fixed_offset(force, observation, record, galore_baselines)
    plans[index] = {observation=observation, record=record, offset=offset}
  end

  -- Recheck the observed levels immediately before applying each offset.
  for _, plan in ipairs(plans) do
    local observation = plan.observation
    plan.positive_count, plan.negative_count = observation.positive_completed, observation.negative_completed
    if not paid_levels_match(force, observation, plan.positive_count, plan.negative_count) then
      fixed_settlement_failure(force, observation, "stale native fixed credit levels")
    end
    -- A first observation with no adjustment preserves the observed signed
    -- pair, including an older baseline with credit on both holders.
    if plan.record or plan.offset ~= observation.offset then
      plan.positive_written, plan.negative_written = apply_offset(observation, plan.offset)
      plan.positive_count, plan.negative_count = signed_counts(plan.offset)
    end
  end
  for _, plan in ipairs(plans) do
    local observation = plan.observation
    if not paid_levels_match(force, observation, plan.positive_count, plan.negative_count,
        plan.positive_written, plan.negative_written) then
      fixed_settlement_failure(force, observation, "unverified native fixed credit write")
    end
  end
  local records = existing or records_for(force, true)
  for _, plan in ipairs(plans) do
    local record = plan.record or {}
    record.included, record.offset = plan.observation.included, plan.offset
    records[plan.observation.descriptor.recipe] = record
  end
end

local function family_failure(message)
  error("MIR native family credit: " .. message, 3)
end

local function unresolved_family(message, force_index, family)
  migration_outcome.defer("recipe-credit-unresolved", "MIR native family credit: " .. message, force_index, family)
end

local function same_basis(left, right)
  if left == nil then return false end
  for recipe, weight in pairs(left) do if right[recipe] ~= weight then return false end end
  for recipe in pairs(right) do if left[recipe] == nil then return false end end
  return true
end

local function previous_basis(record, observation)
  if record and record.basis then return record.basis end
  -- The old writer accepted exactly one effect. It supplies no authority for
  -- newly expanded recipes, even if today's public reference also expanded.
  if not observation.vector then return {[observation.descriptor.recipe]=1} end
end

local function preflight_basis(record, observation, force, queued)
  if same_basis(previous_basis(record,observation),observation.basis) then return end
  local main=force.technologies[observation.descriptor.main_id]
  local uninvested=observation.completed==0 and observation.offset==0
    and (queued[observation.descriptor.main_id] or 0)==0
    and (main.saved_progress==nil or main.saved_progress==0)
    and (not record or record.completed==0 and record.offset==0 and record.pending==0)
  if not uninvested then
    unresolved_family("paid or unfinished recipe-vector basis is unknown or changed for "
      .. observation.descriptor.family .. ":" .. observation.descriptor.recipe .. "; restore original save and inputs",
      force.index, observation.descriptor.family)
  end
end

-- Report the observed earning identity and transition without guessing the
-- old mask. Exact conversion still needs the historical evidence.
local function unknown_paid_mask(event, force, observation, queued, current, can_prepare)
  local function value(item)
    if type(item) == "string" then
      -- Escape bounded raw bytes so control characters and a split UTF8
      -- sequence cannot make the copied, single-line context unprintable.
      return (item:sub(1, 96):gsub("[%z\1-\31\127-\255]", function(byte)
        return string.format("\\x%02X", string.byte(byte))
      end))
    end
    if type(item) == "number" or type(item) == "boolean" then return tostring(item) end
    return "unknown"
  end
  local active = script and script.active_mods or {}
  local changes = type(event) == "table" and event.mod_changes
  local change = type(changes) == "table" and changes[MIR_MOD]
  local source
  if type(change) == "table" then source = change.old_version or "absent"
  elseif type(event) == "table" then source = active[MIR_MOD] end
  local startup_changed
  if type(event) == "table" then startup_changed = event.mod_startup_settings_changed end
  local descriptor = observation.descriptor
  local main = force.technologies[descriptor.main_id]
  local active_research = force.current_research
  local active_name = active_research and active_research.name or "none"
  local active_progress = active_name == descriptor.main_id and value(force.research_progress) or "not-current"
  local fields = {
    "MIR-CREDIT-HISTORY", "family=" .. value(descriptor.family), "recipe=" .. value(descriptor.recipe),
    "technology=" .. value(descriptor.main_id), "force=" .. value(force.index),
    "completed=" .. value(observation.completed), "included=" .. value(observation.included),
    "private=" .. value(observation.private), "queued=" .. value(queued[descriptor.main_id] or 0),
    "current_research=" .. value(active_name), "active_progress=" .. active_progress,
    "saved_progress=" .. value(main and main.saved_progress), "offset=" .. value(observation.offset),
    "source=" .. value(source), "destination=" .. value(active[MIR_MOD]), "base=" .. value(active.base),
    "startup_changed=" .. value(startup_changed),
    "ledger=" .. (current and "present" or "absent"), "family_history=absent",
  }
  local py_coal = checkpoint.legacy_recipe_profile(active) == "published472-py-coal"
  local guide = py_coal and "Preparing a Py Coal save" or "Preparing a Space Exploration save"
  local anchor = py_coal and "preparing-a-py-coal-save" or "preparing-a-space-exploration-save"
  local recovery = can_prepare
    and ("Keep the original save. Follow " .. guide .. " at https://github.com/Julesc013/more-infinite-research/blob/main/docs/support.md#"
      .. anchor .. " to capture recipe research on a copy with the original mods and startup settings before upgrading."
      .. " This runs locally; no save upload or GitHub account is required.")
    or "Restore the original save and inputs. An independently known historical mask is required."
  unresolved_family("unknown first paid mask. " .. recovery .. " [" .. table.concat(fields, " ") .. "]",
    force.index, descriptor.family)
end

local function observe_family_work(force, extra_id)
  local queue, reason = native_queue.validate(force.research_queue)
  if not queue then unresolved_family(reason .. "; reload the original save and inputs", force.index) end
  local queued = {}
  for _, technology in ipairs(queue) do
    local name = technology.name
    if COLLECTED_BY_MAIN[name] ~= nil or name == extra_id then queued[name] = (queued[name] or 0) + 1 end
  end
  local current = force.current_research
  if current and (COLLECTED_BY_MAIN[current.name] ~= nil or current.name == extra_id)
      and queued[current.name] == nil then queued[current.name] = 1 end
  local work = {}
  local function observe(name)
    local main = force.technologies[name]
    local saved = main and main.saved_progress or 0
    local active = current and current.name == name and force.research_progress or 0
    work[name] = {count=credit_work.invested_count(queued[name] or 0, saved), active=active, saved=saved}
  end
  for name in pairs(COLLECTED_BY_MAIN) do observe(name) end
  if extra_id and work[extra_id] == nil then observe(extra_id) end
  return queued, work
end

local function family_histories(current, index)
  local all = current and current.families
  if all == nil then return {} end
  if type(all) ~= "table" then unresolved_family("invalid saved family histories", index) end
  local histories = all[index]
  if histories == nil then return {} end
  if type(histories) ~= "table" then unresolved_family("invalid saved force histories", index) end
  for family, history in pairs(histories) do
    if FAMILY_IDS[family] == nil or type(history) ~= "table" or history.schema ~= 1
        or type(history.recipes) ~= "table" then unresolved_family("invalid complete family history", index) end
    for key in pairs(history) do
      if key ~= "schema" and key ~= "recipes" and key ~= "current_only" then
        unresolved_family("unknown family history field", index, family)
      end
    end
    if history.current_only ~= nil and history.current_only ~= true then
      unresolved_family("invalid family provenance", index, family)
    end
    for recipe, present in pairs(history.recipes) do
      if type(recipe) ~= "string" or recipe == "" or recipe:find("\0", 1, true) or present ~= true then
        unresolved_family("invalid history recipe", index, family)
      end
    end
  end
  return histories
end

-- A new selection does not erase a known old Base mask. The event must prove
-- that every extra mod is newly added, with no old provider updated/removed.
-- Engine version and producer qualification remain the caller's decision.
local function added_to_previous_base(changes, active)
  for name, version in pairs(active) do
    if name ~= "base" and name ~= MIR_MOD then
      local change = changes[name]
      if type(change) ~= "table" or getmetatable(change) ~= nil
          or rawget(change, "old_version") ~= nil or rawget(change, "new_version") ~= version then return false end
    end
  end
  for name, change in pairs(changes) do
    if name ~= "base" and name ~= MIR_MOD then
      if type(name) ~= "string" or type(change) ~= "table" or getmetatable(change) ~= nil
          or rawget(change, "old_version") ~= nil or type(rawget(change, "new_version")) ~= "string"
          or rawget(change, "new_version") == "" or rawget(change, "new_version") ~= active[name] then return false end
    end
  end
  return true
end

local function legacy_family_context(event)
  local changes = type(event) == "table" and event.mod_changes
  local mir = type(changes) == "table" and changes[MIR_MOD]
  local active = script and script.active_mods or {}
  local valid = type(mir) == "table" and type(mir.old_version) == "string"
    and type(mir.new_version) == "string" and mir.new_version == active[MIR_MOD]
  local old = valid and mir.old_version or nil
  local sif_change = type(changes) == "table" and changes["space-is-fake"]
  local previous_sif = type(sif_change) == "table" and sif_change.old_version == "1.0.60"
    or sif_change == nil and active["space-is-fake"] == "1.0.60"
  local same_inputs = valid and event.mod_startup_settings_changed == false
  if same_inputs then
    for name, change in pairs(changes) do
      if name ~= MIR_MOD and type(change) == "table" and change.old_version ~= change.new_version then same_inputs = false end
    end
  end
  local unchanged = same_inputs
    and (old == "4.7.20002" or old == "4.7.20003" or old == "4.7.21002" or old == "4.7.21003")
  local plain_base = true
  for name in pairs(active) do if name ~= "base" and name ~= MIR_MOD then plain_base = false end end
  local current_destination = type(target.distribution_version) == "string" and active[MIR_MOD] == target.distribution_version
  local f200_destination = current_destination and target.id == "f200"
  local f210_destination = current_destination and target.id == "f210"
  local m4_base, data_only_base = false, nil
  local m4_mask = CREDIT_CONTRACTS.published_m4_base_paid_recipe_sets(old)
  local data_only_mask = CREDIT_CONTRACTS.published_data_only_base_paid_recipe_sets(old)
  local m4_added_base = valid and m4_mask ~= nil and not plain_base
    and (old == "4.7.20003" and f200_destination or old == "4.7.21003" and f210_destination)
    and event.mod_startup_settings_changed == false and added_to_previous_base(changes, active)
  -- These data-only producers have fixed recipe masks. Known startup
  -- changes (including modules=false) do not make that old mask unknowable.
  -- The separate exact MIR4 engine hop below also has a known old mask.
  local data_only_startup_known = data_only_mask ~= nil
    and type(event.mod_startup_settings_changed) == "boolean"
  if (plain_base or m4_added_base) and (old == "4.7.20003" or old == "4.7.21003" or data_only_mask ~= nil) then
    -- These published Base origins have independently known source masks,
    -- not today's collected output. Admit their exact source and engine route.
    local f200_origin = old == "4.7.20003" or data_only_mask ~= nil
    local base_change = changes.base
    local same_f200 = f200_origin and f200_destination and active.base == "2.0.77"
      and (same_inputs or m4_added_base or data_only_startup_known) and (base_change == nil or type(base_change) == "table"
        and base_change.old_version == "2.0.77" and base_change.new_version == "2.0.77")
    -- The published 4.7.3 F200 Base paid mask remains independently known on
    -- a canonical supported F210 patch. The older data-only hop stays pinned.
    local exact_hop = f200_origin and (old == "4.7.20003" or active.base == "2.1.23")
      and checkpoint.f200_f210_engine_hop(active.base, base_change, target.minimum_base)
    -- An engine hop can report changed startup settings for newly introduced
    -- settings. Do not infer unchanged values: the exact old Base producer's
    -- fixed mask proves retained earning rights even if old tuning changed.
    local m4_hop_mask_known = old == "4.7.20003" and m4_mask ~= nil and exact_hop
      and type(event.mod_startup_settings_changed) == "boolean"
    local same_engine = old == "4.7.21003" and (same_inputs or m4_added_base) and (base_change == nil
      or type(base_change) == "table" and base_change.old_version == "2.1.23" and base_change.new_version == "2.1.23")
    -- This is one observed published Base migration, not a patch-family rule:
    -- 4.7.21003/Base2.1.23 may enter a current F210 successor on Base2.1.24
    -- only with unchanged startup settings and a proven old Base-only closure.
    -- Current extras must be fully witnessed additions, never prior providers.
    local exact_f210_patch24 = old == "4.7.21003" and f210_destination and active.base == "2.1.24"
      and type(base_change) == "table" and base_change.old_version == "2.1.23"
      and base_change.new_version == "2.1.24" and event.mod_startup_settings_changed == false
    local admitted = valid and (same_f200 or f210_destination
      and (active.base == "2.1.23" and same_engine or exact_hop) or exact_f210_patch24)
      and (event.mod_startup_settings_changed == false or data_only_startup_known or m4_hop_mask_known)
    for name in pairs(changes) do
      if name ~= MIR_MOD and name ~= "base" and not m4_added_base then admitted = false end
    end
    m4_base = admitted and data_only_mask == nil
    data_only_base = admitted and data_only_mask or nil
  end
  local beta_origin = type(active.base) == "string" and (
    active.base:match("^2%.0%.%d+$") and (old == "5.0.20000" or old == "5.0.20001" or old == "5.0.20002")
    or active.base:match("^2%.1%.%d+$") and (old == "5.0.21000" or old == "5.0.21001" or old == "5.0.21002"))
  -- The frozen pre-correction5.0.3 also has the broad sulfur binding. Valid
  -- corrected saves already have the named record and never use this reader.
  local beta_unchanged = same_inputs and (beta_origin or type(active.base) == "string" and (
    active.base:match("^2%.0%.%d+$") and old == "5.0.20003"
    or active.base:match("^2%.1%.%d+$") and old == "5.0.21003"))
  -- The event can also prove that the OLD closure was plain Base: every
  -- extra active mod must be newly added, with no removed/updated provider.
  -- This uses the published old mask even if a new provider makes today's
  -- main private; today's effects never establish its previous paid rights.
  local beta_added_base = valid and beta_origin and event.mod_startup_settings_changed == false and not plain_base
    and (f200_destination and active.base:match("^2%.0%.") or f210_destination and active.base:match("^2%.1%."))
  if beta_added_base then
    local base_change = changes.base
    beta_added_base = added_to_previous_base(changes, active) and (base_change == nil
      or type(base_change) == "table" and base_change.old_version == active.base and base_change.new_version == active.base)
  end
  -- The observed 5.0.21000 Base-only checkpoint also admits precisely the
  -- 2.1.23 -> 2.1.24 engine update, with no provider or startup changes.
  -- This grants only its published Base recipe mask, not sulfur history.
  local beta_patch24 = valid and old == "5.0.21000" and f210_destination
    and active.base == "2.1.24" and plain_base and event.mod_startup_settings_changed == false
    and type(changes.base) == "table" and changes.base.old_version == "2.1.23"
    and changes.base.new_version == "2.1.24"
  if beta_patch24 then
    for name in pairs(changes) do
      if name ~= MIR_MOD and name ~= "base" then beta_patch24 = false end
    end
  end
  local beta_base = beta_origin and (same_inputs and plain_base or beta_added_base or beta_patch24)
  local legacy_recipe = f200_destination and old == checkpoint.legacy_mir
    and checkpoint.legacy_recipe_profile(active, changes) ~= nil
  return {beta_base=beta_base, beta_unchanged=beta_unchanged, m4_base=m4_base,
    beta_added_base=beta_added_base,
    data_only_base=data_only_base, base_paid_recipes=data_only_base or m4_base and m4_mask
      or beta_base and PUBLISHED_BASE_RECIPES,
    legacy_recipe=legacy_recipe, prepared_legacy=legacy_recipe and unchanged,
    sif502=old == "5.0.20002" and previous_sif,
    sif473=unchanged and previous_sif and (old == "4.7.20002" or old == "4.7.20003")}
end

local function prepared_families(source, context)
  if source == nil then return nil end
  if not context.prepared_legacy or type(source) ~= "table" or source.schema ~= 1
      or type(source.families) ~= "table" then family_failure("invalid prepared predecessor recipe history") end
  for family in pairs(FAMILY_IDS) do
    local previous = source.families[family]
    local terms = type(previous) == "table" and previous.terms
    if previous ~= false and (type(previous) ~= "table" or type(previous.effects) ~= "table"
        or type(previous.invested) ~= "boolean" or type(terms) ~= "table" or type(terms.formula) ~= "string" or terms.formula == ""
        or type(terms.energy) ~= "number" or not (terms.energy > 0 and terms.energy < math.huge)
        or type(terms.ignore_price) ~= "boolean" or type(terms.science) ~= "table"
        or previous.completed ~= nil and type(previous.completed) ~= "table"
        or previous.detached ~= nil and (type(previous.detached) ~= "table"
          or next(previous.detached) ~= nil and not previous.invested)) then
      family_failure("incomplete prepared predecessor recipe history for " .. family)
    end
    if previous and previous.invested and (not groups or not groups[family] or #groups[family] == 0) then
      family_failure("prepared paid recipe family has no current carrier for " .. family)
    end
  end
  for family in pairs(source.families) do
    if FAMILY_IDS[family] == nil then family_failure("unknown family in prepared predecessor recipe history") end
  end
  return source.families
end

-- The worker checkpoint already compares the queue and its active work.
-- Verify witnessed completed levels and parked work outside that queue.
local function check_prepared_work(prepared, force, queued, transfers)
  for family, previous in pairs(prepared) do
    local id = FAMILY_IDS[family]
    local technology = force.technologies[id]
    -- Earlier preparation archives recorded effects and detached work only.
    if previous and previous.completed then
      local expected = previous.completed[force.index]
      local actual = technology == nil and 0 or completed_infinite(technology)
      if not integer(expected) or expected < 0 or actual ~= expected then
        family_failure("prepared completed recipe levels changed on force " .. force.index .. ": " .. family)
      end
    end
    local detached = previous and previous.detached or nil
    if detached then
      local work = detached[force.index]
      local progress = technology and queued[id] == nil and technology.saved_progress or 0
      if (work ~= nil or progress ~= 0) and (type(work) ~= "table" or type(work.progress) ~= "number"
          or not (work.progress > 0 and work.progress < 1) or type(work.level) ~= "number"
          or not native_queue.matches_paid_progress(work.progress, progress, transfers and transfers[id])
          or not technology or technology.level ~= work.level) then
        family_failure("prepared detached recipe research changed on force " .. force.index .. ": " .. family)
      end
    end
  end
end

local function check_prepared_family(previous, family, prototype, invested, transfer)
  if previous == false or prototype.hidden then
    family_failure("prepared public recipe research is unavailable for " .. family)
  end
  for recipe, amount in pairs(previous.effects) do
    if type(recipe) ~= "string" or recipe == "" then family_failure("invalid prepared recipe name for " .. family) end
    local row = COLLECTED_BY_KEY[family .. "\0" .. recipe]
    if not row or not native_effect_change_matches(amount, row.change) then
      family_failure("prepared recipe contribution has no matching carrier for " .. family .. ":" .. recipe)
    end
  end
  if transfer then
    for _, effect in ipairs(prototype.effects or {}) do
      local row = type(effect.recipe) == "string" and COLLECTED_BY_KEY[family .. "\0" .. effect.recipe]
      if effect.type ~= PRODUCTIVITY_EFFECT or not row or not native_effect_change_matches(effect.change, row.change) then
        family_failure("prepared recipe transition has an unsupported successor effect for " .. family)
      end
    end
  elseif invested then
    local current = CREDIT_CONTRACTS.paid_family_terms(prototype)
    local old = previous.terms
    if old.formula ~= current.formula or old.energy ~= current.energy or old.ignore_price ~= current.ignore_price
        or not same_basis(old.science, current.science) then
      family_failure("prepared unfinished recipe research terms differ for " .. family)
    end
    if not CREDIT_CONTRACTS.covers_prepared_recipe_effects(previous.effects, prototype.effects) then
      family_failure("prepared unfinished recipe research lost an effect. Prepare the original again to supply its holder")
    end
  end
end

-- The published betas' unchanged literal product binding included sulfur
-- before this named retirement. A data-stage retirement fact records that
-- exact removal; it is not a baseline for MIR4 or changed provider/settings.
local function preflight_galore(context, fresh, selected_force)
  if not GALORE_DESCRIPTOR then return nil end
  local baselines
  local forces = selected_force and {[selected_force.index]=selected_force} or game and game.forces or {}
  for _, force in pairs(forces) do
    if valid_force(force) then
      local observation = inspect_with_mask(force, GALORE_DESCRIPTOR)
      if observation then
        local records = not fresh and records_for(force, false) or nil
        validate_records(records)
        local record = records and records[GALORE_DESCRIPTOR.recipe]
        if record then
          if record.offset ~= observation.offset then
            unresolved_family("Galore saved offset differs from native carriers", force.index, GALORE_DESCRIPTOR.family)
          end
        else
          if observation.offset ~= 0 then
            unresolved_family("Galore first baseline has unproven native credit", force.index, GALORE_DESCRIPTOR.family)
          end
          local prior = observation.included
          if not fresh and observation.completed > 0 then
            if not context.beta_unchanged then
              unresolved_family("unknown first paid Galore mask; restore original save and inputs; a known source mask is required",
                force.index, GALORE_DESCRIPTOR.family)
            end
            local retired = require_catalogue_export("galore_sulfur_retired")()
            prior = observation.included or retired == true
          end
          local wanted = ((prior and 1 or 0) - (observation.included and 1 or 0)) * observation.completed
          if not valid_carrier_offset(wanted) then
            unresolved_family("Galore credit exceeds native levels", force.index, GALORE_DESCRIPTOR.family)
          end
          baselines = baselines or {}
          baselines[force.index] = prior
        end
      end
    end
  end
  return baselines
end

local function refresh_pending()
  local was_pending = pending_active
  local current = storage and storage[STORAGE_KEY]
  deferred_forces = type(current) == "table" and type(current.deferred) == "table" and current.deferred or nil
  q114_handoff_active = type(current) == "table" and current.schema == SCHEMA and current.q114_handoff ~= nil
  q114_pending_holders = {}
  if type(current) == "table" and current.schema == SCHEMA and type(current.forces) == "table" then
    local held_active = false
    if type(current.prepared) == "table" then
      for index, held in pairs(current.prepared) do
        if not force_deferred(index) and type(held) == "table" and next(held) then
          held_active = true
          local pending = Q114_PUBLIC and held[Q114_PUBLIC]
          if type(pending) == "table" and pending.mode == "q114-old-price" then
            q114_pending_holders[index] = pending.holder
          end
        end
      end
    end
    if held_active or q114_handoff_active then
      pending_active = true
      return not was_pending
    end
    for index, records in pairs(current.forces) do
      if not force_deferred(index) and type(records) == "table" then
        for key in pairs(COLLECTED_BY_KEY) do
          local record = records[key]
          if type(record) == "table" and record.private == true and type(record.pending) == "number"
              and record.pending > 0 and record.payable ~= record.included then
            pending_active = true
            return not was_pending
          end
        end
      end
    end
  end
  pending_active = false
  return was_pending
end

function M.needs_research_events() return pending_active end

-- Observe every fixed carrier before a lifecycle caller changes a force, its
-- storage or a carrier flag.  The returned observations are passed unchanged
-- to the later bounded reconciliation; this is a preflight, not a rollback.
function M.preflight_fixed_credits(selected_force, removal)
  local plans, forces = {}, selected_force and {[selected_force.index]=selected_force} or game and game.forces or {}
  for _, force in pairs(forces) do
    if valid_force(force) then
      local empty = removal and removal.forces[force.index]
      if removal then
        if type(empty) ~= "table" or getmetatable(empty) ~= nil then family_failure("fixed-credit preparation force set differs") end
        for recipe, value in pairs(empty) do
          if FIXED_BY_RECIPE[recipe] == nil or value ~= true then family_failure("invalid fixed-credit preparation row") end
        end
      end
      local observations, retire = fixed_observations(force, empty)
      plans[force.index] = {force=force, observations=observations, retire=retire}
    end
  end
  if removal then
    for index in pairs(removal.forces) do
      if plans[index] == nil then family_failure("fixed-credit preparation force set differs") end
    end
  end
  return plans
end

-- Preflight every affected force before any core or family level/state write.
-- A complete previous recipe set proves a new recipe was not previously paid;
-- an isolated schema-shaped record is not that proof.
local function require_held_recipe(force, name, held, finished, fail)
  fail = fail or family_failure
  if type(held) ~= "table" or type(held.terms) ~= "table" or type(held.holder) ~= "string"
      or not integer(held.level) or held.series ~= nil and (type(held.series) ~= "table" or not integer(held.series.last)) then
    fail("invalid prepared recipe work record")
  end
  local series = held.series
  local continuing = series ~= nil and held.level < series.last
  local main, holder = force.technologies[name], force.technologies[held.holder]
  if not main or main.enabled or main.researched or main.level ~= held.level or main.saved_progress ~= 0
      or not holder or not holder.enabled or holder.researched ~= (finished and not continuing)
      or held.holder ~= CREDIT_CONTRACTS.prepared_work_id(name, force.index, series and series.first)
      or #(holder.prototype.effects or {}) ~= 0 then
    fail("prepared recipe holder or owner changed. Keep the preparation mod installed until the paid work finishes")
  end
  if series then
    local difficulty = game.difficulty_settings
    local expected = finished and continuing and held.level + 1 or held.level
    if holder.level ~= expected or not CREDIT_CONTRACTS.matches_prepared_series(holder, series,
        difficulty and difficulty.technology_price_multiplier) then fail("prepared recipe sequence or pricing changed") end
  end
  if held.mode == "q114-old-price" then
    if not q114_reader or name ~= Q114_PUBLIC
        or not series and (holder.level ~= 1 or holder.prototype.level ~= 1 or holder.prototype.max_level ~= 1) then
      fail("prepared BobTech old-price holder is not finite")
    end
    q114_reader.require_q114_effects(main.prototype, held.native_effects, fail)
  elseif held.mode ~= nil then fail("unsupported prepared recipe settlement mode") end
  local terms = checkpoint.work_terms(holder)
  if #terms ~= #held.terms then fail("prepared recipe science changed") end
  for index, value in ipairs(held.terms) do
    if (index ~= 1 or not series or holder.level == series.first) and terms[index] ~= value then
      fail("prepared recipe holder quote changed")
    end
  end
  return main, holder, continuing
end

function M.preflight_family_transition(event, fresh, selected_force, prepared_source, recipe_transfers, playable)
  local current = existing_state()
  local removal = not fresh and not selected_force and checkpoint.read_fixed_credit_removal(event, target) or nil
  local context, plans = legacy_family_context(event), {fixed_removal=removal}
  local phase = q114_reader and q114_reader.q114_phase()
  playable = playable == true and not fresh and not prepared_source and not recipe_transfers
    and not removal and not phase and not (current and current.q114_handoff)
  if not playable then plans.fixed_credits = M.preflight_fixed_credits(selected_force, removal) end
  if current and current.q114_handoff then
    if phase ~= "current" or fresh or selected_force or recipe_transfers or prepared_source then
      unresolved_family("prepared BobTech science requires its current-contract phase before continuing")
    end
    plans.q114_current = q114_reader.preflight_q114_current(event, target, current.q114_handoff, family_failure)
    plans.q114_event = event
  elseif phase == "old" then
    if fresh or selected_force or recipe_transfers or prepared_source then
      family_failure("prepared BobTech old-contract phase requires its original protected upgrade")
    end
    plans.q114_old = q114_reader.preflight_q114_old(event, target, family_failure)
    plans.q114_event = event
    recipe_transfers = plans.q114_old.transfers
  elseif phase == "current" then
    local changes = type(event) == "table" and event.mod_changes
    local helper = type(changes) == "table" and changes[checkpoint.preparation_mod]
    if fresh and not selected_force or helper and helper.old_version ~= helper.new_version then
      family_failure("prepared BobTech current-contract phase requires its frozen handoff")
    end
  end
  if q114_reader and not fresh and not selected_force and not plans.q114_old and not plans.q114_current then
    q114_reader.preflight_q114_direct(event, target, unresolved_family)
  end
  local prepared = prepared_families(prepared_source, context)
  local notices = playable and {} or nil
  local have_families = next(COLLECTED_BY_MAIN) ~= nil or groups and next(groups) ~= nil
    or current and (current.families ~= nil or current.prepared ~= nil) or plans.q114_old or plans.q114_current
  if playable then
    plans.fixed_credits, plans.galore_baselines, plans.deferred = {}, {}, {}
  else
    plans.galore_baselines = preflight_galore(context, fresh, selected_force)
    preflight_fixed_offsets(plans.fixed_credits, plans.galore_baselines, fresh == true)
    if not have_families then return plans end
  end
  local forces = selected_force and {[selected_force.index]=selected_force} or game and game.forces or {}
  local function preflight_force(force, force_notices)
    if have_families then
      local records = not fresh and current and current.forces[force.index] or {}
      -- Creation and full reset use the native fresh state, just like the credit ledger below.
      local held
      if not fresh and current and current.prepared then held = current.prepared[force.index] end
      if held ~= nil and type(held) ~= "table" then unresolved_family("invalid force held recipe work", force.index) end
      local transfers = recipe_transfers and recipe_transfers[force.index]
      local q114_id = Q114_PUBLIC and held and held[Q114_PUBLIC] and Q114_PUBLIC
      if plans.q114_current then
        local expected = plans.q114_current.transfers[force.index]
        local pending = held and held[Q114_PUBLIC]
        if expected and not q114_reader.matches_q114_held(pending, expected[Q114_PUBLIC]) or not expected and pending then
          family_failure("prepared BobTech held work differs from its frozen handoff")
        end
      end
      validate_records(records)
      local histories = family_histories(not fresh and current or nil, force.index)
      local queued, work = observe_family_work(force, q114_id)
      if prepared then check_prepared_work(prepared, force, queued, transfers) end
      if transfers then credit_work.prepare_move(force, transfers, family_failure) end
      if held then
        if transfers then family_failure("prepared recipe work conflicts with another transfer") end
        for name, pending in pairs(held) do
          local function fail(message) unresolved_family(message, force.index, type(pending) == "table" and pending.family) end
          require_held_recipe(force, name, pending, false, fail)
          if work[name] == nil or work[name].count ~= 0 then fail("held recipe still has an ordinary queue entry") end
          if pending.mode ~= "q114-old-price" then
            -- Earlier held records mixed native predecessor and authored successor values.
            local matches = pending.native_effects and native_effect_change_matches or close
            local effects = pending.native_effects or pending.effects
            if type(effects) ~= "table" or type(pending.family) ~= "string" then
              fail("invalid prepared recipe effect history")
            end
            for recipe, amount in pairs(effects) do
              local descriptor = COLLECTED_BY_KEY[pending.family .. "\0" .. recipe]
              if not descriptor or not matches(amount, descriptor.change) then fail("held recipe lost an earned effect carrier") end
            end
          end
        end
      end
      for family, recipes in pairs(groups or {}) do
        if #recipes == 0 then
          local id = FAMILY_IDS[family]
          local main = force.technologies and force.technologies[id]
          local prototype = main and main.prototype
          local completed = completed_infinite(main)
          if main == nil or main.name ~= id or prototype == nil or prototype.name ~= id
              or prototype.level ~= 1 or prototype.max_level ~= UINT32_MAX or completed == nil then
            unresolved_family("empty family has an absent or invalid named main", force.index, family)
          end
          if not fresh and histories[family] == nil and (completed > 0 or (queued[id] or 0) > 0
              or type(main.saved_progress) == "number" and main.saved_progress > 0) then
            unresolved_family("empty first family has unproven paid or invested work; restore previous inputs and original save",
              force.index, family)
          end
        end
      end
      local plan = {force=force, work=work, q114_id=q114_id, rows={}, retire={}, histories={},
        prepared_recipe_work=prepared, transfers=transfers, held=held}
      for family in pairs(groups or {}) do plan.histories[family] = {schema=1, recipes={}} end
      for family, history in pairs(histories) do
        if prepared and history.current_only then family_failure("prepared conversion requires earlier exact recipe history") end
        plan.histories[family] = {schema=1, recipes={}, current_only=history.current_only}
        for recipe in pairs(history.recipes) do
          local key = family .. "\0" .. recipe
          local record = records and records[key]
          if type(record) ~= "table" then unresolved_family("incomplete previous paid mask", force.index, family) end
          if COLLECTED_BY_KEY[key] == nil then
            local main = force.technologies[FAMILY_IDS[family]]
            local completed = completed_infinite(main)
            if completed == nil or record.offset ~= 0 or record.included and completed > 0
                or record.pending > 0 or type(main.saved_progress) == "number" and main.saved_progress > 0 then
              unresolved_family("a paid recipe or invested identity disappeared; restore previous inputs and original save",
                force.index, family)
            end
            plan.retire[#plan.retire + 1] = key
          end
        end
      end
      for key in pairs(records or {}) do
        local family, recipe = key:match("^(.-)%z(.+)$")
        if family and (histories[family] == nil or histories[family].recipes[recipe] ~= true) then
          unresolved_family("record has no complete previous family history", force.index, family)
        end
      end
      local observations = family_observations(force)
      local complete_sif_checked, complete_base_checked = false, false
      local checked_prepared = {}
      for _, observation in ipairs(observations) do
        local descriptor = observation.descriptor
        local key, family = descriptor.key, descriptor.family
        local record, history = records and records[key], histories[family]
        local invested_count = work[descriptor.main_id].count
        local transfer = transfers and transfers[descriptor.main_id]
        local needs_history = invested_count > 0 and (observation.private or context.legacy_recipe)
        -- Prospective accounting starts from today's coherent native terms.
        -- A known source mask still takes precedence over that fallback.
        local adopt_current = playable and not record and not history and not observation.private
          and not context.base_paid_recipes and not (held and next(held))
          and (observation.completed > 0 or invested_count > 0 or observation.offset ~= 0)
        if not adopt_current then preflight_basis(record,observation,force,queued) end
        if prepared and not record and not history and not checked_prepared[family]
            and (observation.completed > 0 or invested_count > 0) then
          check_prepared_family(prepared[family], family, force.technologies[descriptor.main_id].prototype,
            invested_count > 0, transfer)
          if transfer then
            transfer.family, transfer.owed = family, {}
          end
          checked_prepared[family] = true
        end
        -- Keep only the verified native quantum for each outstanding effect.
        if transfer and transfer.owed and (transfer.effects[descriptor.recipe] ~= nil
            or transfer.includes_current_effects and observation.included) then
          transfer.owed[descriptor.recipe] = observation.scalar
        end
        local prior_included, payable, pending
        if record then
          if record.offset ~= observation.offset then
            unresolved_family("saved offset differs from its native carriers", force.index, family)
          end
          if record.private and record.pending > 0 and record.payable ~= record.included
              and record.completed ~= observation.completed then
            unresolved_family("unfinished work changed without its native event", force.index, family)
          end
          if observation.completed < record.completed then
            unresolved_family("completed private work moved backwards", force.index, family)
          end
          prior_included = record.included
          payable = record.included
          if record.private and record.pending > 0 then payable = record.payable end
          pending = record.private and math.min(record.pending, invested_count) or invested_count
        elseif history then
          if history.recipes[descriptor.recipe] then
            unresolved_family("missing record in complete previous mask", force.index, family)
          end
          if observation.offset ~= 0 then unresolved_family("new recipe has unproven native credit", force.index, family) end
          prior_included, payable, pending = false, false, 0
        else
          if not fresh and not adopt_current and observation.offset ~= 0 then
            unresolved_family("first baseline has unproven native credit", force.index, family)
          end
          if context.data_only_base and context.data_only_base[family] == nil
              and (observation.completed > 0 or invested_count > 0) then
            unresolved_family("unproven investment in a family absent from the published data-only source", force.index, family)
          end
          -- The legacy recipe checkpoint verifies the price of
          -- unfinished public work, including research at the first level.
          if adopt_current then
            local observed_work = work[descriptor.main_id]
            if type(observed_work.active) ~= "number" or not (observed_work.active >= 0 and observed_work.active < 1)
                or type(observed_work.saved) ~= "number" or not (observed_work.saved >= 0 and observed_work.saved < 1) then
              unresolved_family("current public recipe progress is unavailable", force.index, family)
            end
            local history_plan = plan.histories[family]
            if not history_plan.current_only then
              history_plan.current_only = true
              force_notices[#force_notices + 1] = {code="recipe-current-baseline", force_index=force.index, family=family,
                message="Current recipe research and bonuses were retained. Earlier effects or prices could not be verified."}
            end
            prior_included = observation.included
          elseif fresh or observation.completed == 0 and not needs_history then prior_included = observation.included
          elseif context.sif502 or context.sif473 and observation.private then
            if not complete_sif_checked then
              for old_family, recipes in pairs(SIF_RECIPES) do
                if force.technologies[FAMILY_IDS[old_family]] == nil then
                  unresolved_family("missing published SIF paid identity", force.index, old_family)
                end
                for recipe in pairs(recipes) do
                  if COLLECTED_BY_KEY[old_family .. "\0" .. recipe] == nil then
                    unresolved_family("missing published SIF credit route", force.index, old_family)
                  end
                end
              end
              complete_sif_checked = true
            end
            prior_included = SIF_RECIPES[family][descriptor.recipe] == true
          elseif context.base_paid_recipes and (not observation.private or context.beta_added_base) then
            if not complete_base_checked then
              for old_family, recipes in pairs(context.base_paid_recipes) do
                if force.technologies[FAMILY_IDS[old_family]] == nil then
                  unresolved_family("missing published Base paid identity", force.index, old_family)
                end
                for recipe in pairs(recipes) do
                  if COLLECTED_BY_KEY[old_family .. "\0" .. recipe] == nil then
                    unresolved_family("missing published Base credit route", force.index, old_family)
                  end
                end
              end
              complete_base_checked = true
            end
            prior_included = context.base_paid_recipes[family]
              and context.base_paid_recipes[family][descriptor.recipe] == true or false
          elseif prepared and not observation.private then
            prior_included = prepared[family].effects[descriptor.recipe] ~= nil
          -- Unchanged engine/mod/settings inputs do not prove that a new MIR
          -- version emitted the old recipe mask. Only the known source masks
          -- above or a complete saved ledger can establish prior paid rights.
          else
            unknown_paid_mask(event, force, observation, queued, current, context.prepared_legacy and not observation.private)
          end
          payable, pending = prior_included, invested_count
        end
        local offset = observation.offset + ((prior_included and 1 or 0) - (observation.included and 1 or 0)) * observation.completed
        if not valid_carrier_offset(offset) then unresolved_family("credit exceeds native level range", force.index, family) end
        if not observation.private then pending, payable = 0, observation.included end
        if pending == 0 then payable = observation.included end
        plan.rows[#plan.rows + 1] = {observation=observation, record={included=observation.included,
          offset=offset, private=observation.private, payable=payable, pending=pending, completed=observation.completed,
          basis=observation.basis}}
        plan.histories[family] = plan.histories[family] or {schema=1, recipes={}}
        plan.histories[family].recipes[descriptor.recipe] = true
      end
      for name, transfer in pairs(transfers or {}) do
        if not transfer.family and not (plans.q114_old and transfer.mode == "q114-old-price"
            and name == Q114_PUBLIC) then
          family_failure("prepared recipe work has no family credit route for " .. name)
        end
      end
      return plan
    end
  end
  local function preflight_playable_force(force, force_notices)
    local fixed = M.preflight_fixed_credits(force)
    local galore = preflight_galore(context, false, force)
    preflight_fixed_offsets(fixed, galore, false)
    local plan = preflight_force(force, force_notices)
    return plan, fixed[force.index], galore and galore[force.index]
  end
  for _, force in pairs(forces) do
    if valid_force(force) then
      if playable then
        local force_notices = {}
        local plan, fixed, galore = migration_outcome.read(preflight_playable_force, force, force_notices)
        if migration_outcome.is_deferred(plan) then
          -- Do not apply a credit plan piecemeal on a force whose ledger
          -- or queue could not be verified.
          plans.deferred[force.index] = true
          notices[#notices + 1] = {code=plan.code, force_index=force.index, family=plan.family,
            disposition="held", message=plan.message}
        else
          plans.fixed_credits[force.index] = fixed
          plans.galore_baselines[force.index] = galore
          if plan then plans[#plans + 1] = plan end
          for _, notice in ipairs(force_notices) do notices[#notices + 1] = notice end
        end
      else
        plans[#plans + 1] = preflight_force(force)
      end
    end
  end
  return plans, notices
end

local function require_family_credit_state(force, observation, offset, positive_written, negative_written)
  local positive_count, negative_count = observation.positive_completed, observation.negative_completed
  if offset ~= observation.offset then positive_count, negative_count = signed_counts(offset) end
  if not paid_levels_match(force, observation, positive_count, negative_count, positive_written, negative_written) then
    local descriptor = observation.descriptor
    family_failure("paid levels changed during transition or a rewritten carrier stayed enabled for "
      .. descriptor.family .. ":" .. descriptor.recipe .. " on force " .. force.index
      .. "; restore original save and inputs")
  end
end

local function write_family_offset(force, observation, offset)
  require_family_credit_state(force, observation, observation.offset)
  return apply_offset(observation, offset)
end

local function require_current_family_plan(plan, carriers_applied)
  if next(plan.work) == nil then return end
  local force = plan.force
  if not valid_force(force) then family_failure("force disappeared before application; restore original save and inputs") end
  local queued, work = observe_family_work(force, plan.q114_id)
  if plan.prepared_recipe_work then check_prepared_work(plan.prepared_recipe_work, force, queued, plan.transfers) end
  for name, expected in pairs(plan.work) do
    local observed = work[name]
    local same_progress = observed.active == expected.active and observed.saved == expected.saved
    -- Native queue changes can park or resume the same unfinished level.
    local moved_progress = (expected.active == 0 or expected.saved == 0)
      and observed.active == expected.saved and observed.saved == expected.active
    if observed.count ~= expected.count or not (same_progress or moved_progress) then
      family_failure("unfinished work changed during transition for " .. name .. " on force " .. force.index
        .. "; restore original save and inputs")
    end
  end
  for _, row in ipairs(plan.rows) do
    local observation = row.observation
    local offset = carriers_applied and row.record.offset or observation.offset
    require_family_credit_state(force, observation, offset,
      carriers_applied and row.positive_written, carriers_applied and row.negative_written)
  end
end

local function require_current_family_plans(plans)
  for _, plan in ipairs(plans) do require_current_family_plan(plan) end
end

local function revalidate_q114_transition(plans)
  if plans.q114_current then
    local current = existing_state()
    if not current or not current.q114_handoff then family_failure("prepared BobTech current-contract handoff disappeared") end
    plans.q114_current = q114_reader.preflight_q114_current(plans.q114_event, target, current.q114_handoff, family_failure)
    for _, plan in ipairs(plans) do
      local expected = plans.q114_current.transfers[plan.force.index]
      local actual = current.prepared and current.prepared[plan.force.index]
      local pending = actual and actual[Q114_PUBLIC]
      if expected and not q114_reader.matches_q114_held(pending, expected[Q114_PUBLIC]) or not expected and pending then
        family_failure("prepared BobTech held work differs from its frozen handoff")
      end
      plan.held = actual
    end
    return
  end
  if not plans.q114_old then return end
  local fresh = q114_reader.preflight_q114_old(plans.q114_event, target, family_failure)
  if not fresh then family_failure("prepared BobTech old-contract phase disappeared") end
  -- The same complete source observation must still authorize every force.
  -- Replace the derived transfer with the fresh plan, not stale caller data.
  for _, plan in ipairs(plans) do
    local transfer = fresh.transfers[plan.force.index]
    if transfer then credit_work.prepare_move(plan.force, transfer, family_failure) end
    plan.transfers = transfer
  end
  plans.q114_old = fresh
end

local function apply_family_plans(plans)
  revalidate_q114_transition(plans)
  local current
  for _, plan in ipairs(plans) do
    -- Fixed credits and earlier forces can write native carriers after preflight.
    require_current_family_plan(plan)
    if current == nil then
      current = ensure_state()
      current.families = current.families or {}
    end
    local old = current.forces[plan.force.index] or {}
    local records = {}
    for key, record in pairs(old) do records[key] = record end
    for _, key in ipairs(plan.retire) do records[key] = nil end
    local wrote_carriers = false
    for _, row in ipairs(plan.rows) do
      if row.record.offset ~= row.observation.offset then
        row.positive_written, row.negative_written = write_family_offset(plan.force, row.observation, row.record.offset)
        wrote_carriers = true
      end
      records[row.observation.descriptor.key] = row.record
    end
    -- Verify both signed counts and unfinished work before recording any rights.
    if wrote_carriers then require_current_family_plan(plan, true) end
    for name, pending in pairs(plan.held or {}) do require_held_recipe(plan.force, name, pending, false) end
    if plan.transfers then
      credit_work.move_prepared(plan.force, plan.transfers, family_failure)
      plan.held = {}
      for name, transfer in pairs(plan.transfers) do
        require_held_recipe(plan.force, name, transfer, false)
        plan.held[name] = {holder=transfer.holder, level=transfer.level,
          terms=transfer.terms, family=transfer.family, native_effects=transfer.owed or transfer.native_effects,
          series=transfer.series, mode=transfer.mode}
      end
    end
    if plan.held then
      current.prepared = current.prepared or {}
      current.prepared[plan.force.index] = plan.held
    end
    current.forces[plan.force.index], current.families[plan.force.index] = records, plan.histories
  end
  if plans.q114_old then
    q114_reader.verify_q114_handoff(plans.q114_old, "old", family_failure)
    current.q114_handoff = plans.q114_old
    log("[MIR BobTech preparation] Old-contract handoff verified and frozen.")
  elseif plans.q114_current then
    q114_reader.verify_q114_handoff(plans.q114_current, "current", family_failure)
    current.q114_handoff = nil
    game.tick_paused = plans.q114_current.source.was_paused
    log("[MIR BobTech preparation] Current-contract handoff verified.")
  end
  if current or plans.deferred then refresh_pending() end
end

local settling_prepared
local function finish_prepared_recipe(event, force, held, name, pending)
  if event.by_script ~= false then family_failure("prepared recipe level must finish through native research") end
  local main, holder, continuing = require_held_recipe(force, name, pending, true)
  local q114 = pending.mode == "q114-old-price"
  local selected, records, frame, bonuses
  local offsets = {}
  if q114 then
    if q114_reader.q114_phase() ~= "current" then
      family_failure("prepared BobTech science requires its current-contract phase before ordinary payment")
    end
    frame = credit_work.observe_retained_frame(force, family_failure)
    if frame.levels[name] or not continuing and frame.levels[holder.name] then
      family_failure("prepared BobTech completed research retained an invalid ordinary or finished holder queue entry")
    end
    bonuses = q114_reader.observe_q114_earnings(force, pending.native_effects, family_failure)
  else
    selected, records = COLLECTED_BY_MAIN[name], records_for(force, false)
    if not selected or not records then family_failure("prepared recipe completion is missing its credit ledger") end
    for _, observation in ipairs(family_observations(force, selected)) do
      local descriptor = observation.descriptor
      local record = records[descriptor.key]
      if not record or observation.completed ~= pending.level - 1 or record.completed ~= observation.completed
          or record.offset ~= observation.offset or record.included ~= observation.included
          or not same_basis(previous_basis(record, observation), observation.basis) then
        family_failure("ordinary recipe credit changed before prepared completion")
      end
      local owed = (pending.native_effects or pending.effects)[descriptor.recipe] ~= nil and 1 or 0
      local offset = record.offset + owed - (observation.included and 1 or 0)
      if not valid_carrier_offset(offset) then family_failure("prepared recipe credit exceeds native levels") end
      offsets[descriptor.key] = offset
    end
  end
  settling_prepared = true
  local ok, message = pcall(function()
    main.level = pending.level + 1
    if q114 then
      if main.level ~= pending.level + 1 or main.researched then family_failure("prepared BobTech level did not advance exactly once") end
    else
      local completed = family_observations(force, selected)
      for _, observation in ipairs(completed) do
        if observation.completed ~= pending.level then family_failure("prepared recipe level did not advance exactly once") end
        local offset = offsets[observation.descriptor.key]
        if offset ~= observation.offset then
          observation.positive_written, observation.negative_written = write_family_offset(force, observation, offset)
        end
      end
      for _, observation in ipairs(completed) do
        local key = observation.descriptor.key
        require_family_credit_state(force, observation, offsets[key], observation.positive_written, observation.negative_written)
      end
    end
    if continuing then
      main.enabled = false
      if main.enabled then family_failure("ordinary recipe reopened before its prepared work finished") end
    else
      holder.enabled = false
      if holder.enabled then family_failure("settled recipe holder did not retire") end
      if q114 then
        main.enabled = true
        if not main.enabled then family_failure("settled BobTech ordinary research did not reopen") end
      end
    end
    if q114 then
      credit_work.require_retained_frame(force, frame, family_failure)
      q114_reader.require_q114_effects(main.prototype, pending.native_effects, family_failure)
      local after = q114_reader.observe_q114_earnings(force, pending.native_effects, family_failure)
      for recipe, effect in pairs(pending.native_effects) do
        if not close(after[recipe], bonuses[recipe] + effect) then
          family_failure("prepared BobTech ordinary payment did not award exactly one native effect: " .. recipe)
        end
      end
    else
      for key, offset in pairs(offsets) do records[key].offset, records[key].completed = offset, pending.level end
    end
  end)
  settling_prepared = nil
  if not ok then error(message, 0) end
  if continuing then pending.level = pending.level + 1
  else
    held[name] = nil
    if not next(held) then existing_state().prepared[force.index] = nil end
  end
  return refresh_pending(), (not q114 or not continuing) and main or nil
end

function M.on_research_finished(event)
  local research = event and event.research
  local selected = research and COLLECTED_BY_MAIN[research.name]
  local force = research and research.force
  if force and force_deferred(force.index) then return false end
  if pending_active and not settling_prepared and valid_force(force) then
    if q114_handoff_active then
      family_failure("prepared BobTech science requires its current-contract phase before ordinary payment")
    end
    local current = existing_state()
    local held = current and current.prepared and current.prepared[force.index]
    for name, pending in pairs(held or {}) do
      if research.name == pending.holder then return finish_prepared_recipe(event, force, held, name, pending) end
      if research.name == name then family_failure("ordinary research finished while its prepared level is outstanding") end
    end
  end
  if not pending_active or selected == nil or not valid_force(force) then return false end
  local records = records_for(force, false)
  if records == nil then return false end
  local pending = false
  for _, descriptor in ipairs(selected) do
    local record = records[descriptor.key]
    if record and record.private and record.pending > 0 then pending = true; break end
  end
  if not pending then return false end

  local plans = {}
  for _, observation in ipairs(family_observations(force, selected)) do
    local record = records[observation.descriptor.key]
    if record and record.private and record.pending > 0 then
      if not same_basis(previous_basis(record,observation),observation.basis) then
        family_failure("unfinished recipe-vector basis changed")
      end
      if record.offset ~= observation.offset then family_failure("unfinished carrier state was changed") end
      local delta = observation.completed - record.completed
      if delta < 0 or delta > 1 then family_failure("unfinished native completion differs from one level") end
      if delta == 1 then
        local offset = record.offset + (record.payable and 1 or 0) - (observation.included and 1 or 0)
        if not valid_carrier_offset(offset) then family_failure("unfinished credit exceeds native levels") end
        plans[#plans + 1] = {observation=observation, record=record, offset=offset}
      end
    end
  end
  for _, plan in ipairs(plans) do
    if plan.offset ~= plan.observation.offset then
      plan.positive_written, plan.negative_written = write_family_offset(force, plan.observation, plan.offset)
    end
  end
  -- A later carrier write can invalidate an earlier observation. Settle the
  -- event's saved rights only after the complete native result is verified.
  for _, plan in ipairs(plans) do
    require_family_credit_state(force, plan.observation, plan.offset, plan.positive_written, plan.negative_written)
  end
  for _, plan in ipairs(plans) do
    local record = plan.record
    record.offset, record.completed, record.pending = plan.offset, plan.observation.completed, record.pending - 1
    if record.pending == 0 then record.payable = record.included end
  end
  return refresh_pending()
end

local function plan_q114_cancellation(force, count)
  local current = existing_state()
  local held = current and current.prepared and current.prepared[force.index]
  local pending = held and held[Q114_PUBLIC]
  if not pending or pending.mode ~= "q114-old-price" or not integer(count) or count < 0 then
    family_failure("invalid prepared BobTech cancellation")
  end
  local main, holder = require_held_recipe(force, Q114_PUBLIC, pending, false)
  local remaining = pending.series and pending.series.last - pending.level + 1 or 1
  if count > remaining then family_failure("prepared BobTech cancellation exceeds the finite quote") end
  local frame = credit_work.observe_retained_frame(force, family_failure)
  if frame.levels[Q114_PUBLIC] or not checkpoint.valid_progress(holder.saved_progress) then
    family_failure("prepared BobTech cancellation has invalid outstanding work")
  end
  -- A cancelled entry with native paid progress remains payable. A player may
  -- requeue the initially authorized finite levels, but never acquire more.
  -- Only an explicit cancellation leaving no paid or queued work abandons the
  -- remaining old-price obligation and reopens the public owner without credit.
  if count == 0 or frame.levels[holder.name] or holder.saved_progress > 0 then return end
  return {current=current, held=held, pending=pending, main=main, holder=holder, frame=frame,
    bonuses=q114_reader.observe_q114_earnings(force, pending.native_effects, family_failure)}
end

local function apply_q114_cancellation(force, plan)
  local main, holder = require_held_recipe(force, Q114_PUBLIC, plan.pending, false)
  credit_work.require_retained_frame(force, plan.frame, family_failure)
  if main ~= plan.main or holder ~= plan.holder or holder.saved_progress ~= 0 then
    family_failure("prepared BobTech cancellation changed before retirement")
  end
  holder.enabled, main.enabled = false, true
  if holder.enabled or not main.enabled or main.level ~= plan.pending.level or main.researched
      or main.saved_progress ~= 0 then family_failure("prepared BobTech cancellation did not reopen the ordinary owner") end
  credit_work.require_retained_frame(force, plan.frame, family_failure)
  q114_reader.require_q114_earnings(force, plan.bonuses, family_failure)
  plan.held[Q114_PUBLIC] = nil
  if not next(plan.held) then plan.current.prepared[force.index] = nil end
end

function M.on_research_cancelled(event)
  local force, cancelled = event and event.force, event and event.research
  if not pending_active or not valid_force(force) or type(cancelled) ~= "table" then return false end
  if force_deferred(force.index) then return false end
  if q114_handoff_active then
    family_failure("prepared BobTech science requires its current-contract phase before changing research queues")
  end
  local holder = q114_pending_holders[force.index]
  local q114_plan = holder and cancelled[holder] ~= nil and plan_q114_cancellation(force, cancelled[holder])
  local records
  local plans = {}
  for name, count in pairs(cancelled) do
    local selected = COLLECTED_BY_MAIN[name]
    if selected then
      if not integer(count) or count < 0 then family_failure("invalid native cancellation count") end
      records = records or records_for(force, false) or {}
      local main = force.technologies[name]
      local progress = main and main.saved_progress
      for _, descriptor in ipairs(selected) do
        local record = records[descriptor.key]
        if record then
          plans[#plans + 1] = {record=record,
            pending=credit_work.remaining_after_cancellation(record.pending, count, progress)}
        end
      end
    end
  end
  if #plans == 0 and not q114_plan then return false end
  if q114_plan then apply_q114_cancellation(force, q114_plan) end
  for _, plan in ipairs(plans) do
    plan.record.pending = plan.pending
    if plan.pending == 0 then plan.record.payable = plan.record.included end
  end
  return refresh_pending(), q114_plan and q114_plan.main
end

-- A technology-effects reset does not need to recalculate migration credit.
-- It may re-enable native hidden carriers, so inspect exact owned shapes and
-- restore only the carrier flags.  No level, force effect, or ledger changes.
local function disable_exact_carriers(force, prepared)
  if not valid_force(force) then return end
  local observations = family_observations(force)
  local fixed = prepared or fixed_observations(force)
  for _, observation in ipairs(fixed) do observations[#observations + 1] = observation end
  for _, observation in ipairs(observations) do
    if observation then
      observation.positive.enabled = false
      observation.negative.enabled = false
    end
  end
end

local function reconcile_all(galore_baselines, fixed_plans, deferred)
  -- Factorio exposes this collection as LuaCustomTable userdata, not a plain
  -- Lua table. Its supported pairs iterator is the force lifecycle boundary.
  if not game or not game.forces then return end
  -- This iterates only Factorio's force lifecycle collection.  Technology and
  -- prototype access stays direct and descriptor-named in inspect_with_mask.
  for _, force in pairs(game.forces) do
    if valid_force(force) and not (deferred and deferred[force.index]) then
      reconcile_force(force, galore_baselines, fixed_plans[force.index].observations)
    end
  end
end

local function published_m4_startup_change(event)
  if type(event) ~= "table" or event.mod_startup_settings_changed ~= true then return false end
  local changes = event.mod_changes
  local change = type(changes) == "table" and changes[MIR_MOD] or nil
  return type(change) == "table" and PUBLISHED_F200_M4_VERSIONS[change.old_version] == true
    and type(change.new_version) == "string" and change.new_version ~= ""
end

local function valid_record_for_observation(records, observation)
  local record = records and records[observation.descriptor.recipe] or nil
  -- A schema-shaped bucket is not proof that this exact force/recipe observed
  -- an earlier MIR5 setting. The recorded carrier delta must still agree with
  -- the direct named native holders before it can establish that baseline.
  return type(record) == "table" and type(record.included) == "boolean"
    and record.included == observation.included and integer(record.offset)
    and record.offset == observation.offset
end

-- Published F200 MIR4.7 recorded no competing-preference history. Factorio reports
-- only that *some* startup setting changed, not the old/new setting values.
-- Block an earned partial overlap at that exact first transition rather than
-- baseline it from the new data-stage preference and fabricate or lose credit.
-- This has no writes: bootstrap calls it before every configuration reconciler.
function M.preflight_legacy_preference_transition(event, competing_provider_relevant)
  if competing_provider_relevant ~= true or not published_m4_startup_change(event)
      or not game or not game.forces then return end
  local current = existing_state()
  for _, force in pairs(game.forces) do
    if valid_force(force) then
      local records = current and current.forces[force.index] or nil
      validate_records(records)
      for index = 1, #DESCRIPTORS do
        local observation = not DESCRIPTORS[index].collected and inspect_with_mask(force, DESCRIPTORS[index])
        if observation and observation.completed > 0
            and not valid_record_for_observation(records, observation) then
          migration_outcome.defer("competing-preference-unknown",
            "MIR cannot safely migrate published 4.7 competing productivity while startup settings changed. "
            .. "Upgrade once with startup settings unchanged and save, then change "
            .. "mir-prefer-this-mod-for-competing-techs in a later MIR5 configuration.", force.index)
        end
      end
    end
  end
end

function M.on_init(plans)
  plans = plans or M.preflight_family_transition(nil, true)
  require_current_family_plans(plans)
  reconcile_all(plans.galore_baselines, plans.fixed_credits)
  apply_family_plans(plans)
end

-- Re-observe the exact absence and ledger identity after other lifecycle
-- operations. Validate every retirement before deleting any record.
local function verify_fixed_removals(plans, event)
  if not plans.fixed_removal then return end
  local saved = checkpoint.read_fixed_credit_removal(event, target)
  if not saved or saved.tick ~= plans.fixed_removal.tick or saved.mir ~= plans.fixed_removal.mir
      or saved.was_paused ~= plans.fixed_removal.was_paused then family_failure("stale fixed-credit removal preparation") end
  local current = M.preflight_fixed_credits(nil, saved)
  for index, plan in pairs(plans.fixed_credits) do
    local observed = current[index]
    if not observed or observed.force ~= plan.force or #observed.retire ~= #plan.retire then
      family_failure("fixed-credit retirement changed during configuration")
    end
    for i, row in ipairs(plan.retire) do
      local actual = observed.retire[i]
      if actual.recipe ~= row.recipe or actual.record ~= row.record or actual.included ~= row.included then
        family_failure("fixed-credit retirement record changed during configuration")
      end
    end
  end
  for index in pairs(current) do
    if not plans.fixed_credits[index] then family_failure("fixed-credit retirement force set changed") end
  end
end

function M.on_configuration_changed(event, plans)
  plans = plans or M.preflight_family_transition(event)
  require_current_family_plans(plans)
  revalidate_q114_transition(plans)
  verify_fixed_removals(plans, event)
  if plans.deferred then
    local current = existing_state()
    if not current and next(plans.deferred) then current = ensure_state() end
    if current then
      for index in pairs(plans.fixed_credits) do
        if current.deferred then current.deferred[index] = nil end
      end
      for index in pairs(plans.deferred) do
        current.deferred = current.deferred or {}
        current.deferred[index] = true
      end
    end
  end
  reconcile_all(plans.galore_baselines, plans.fixed_credits, plans.deferred)
  apply_family_plans(plans)
  if plans.fixed_removal then
    verify_fixed_removals(plans, event)
    for _, plan in pairs(plans.fixed_credits) do
      local records = records_for(plan.force, false)
      for _, row in ipairs(plan.retire) do records[row.recipe] = nil end
    end
  end
end

function M.preflight_force_created(event)
  local force = event and event.force
  if not valid_force(force) then return nil end
  return M.preflight_family_transition(nil, true, force)
end

function M.on_force_created(event, plans)
  local force = event and event.force
  if not valid_force(force) then return end
  plans = plans or M.preflight_force_created(event)
  require_current_family_plans(plans)
  clear_force(force.index)
  reconcile_force(force, plans.galore_baselines, plans.fixed_credits[force.index].observations)
  apply_family_plans(plans)
  disable_exact_carriers(force, plans.fixed_credits[force.index].observations)
end

function M.preflight_force_reset(event)
  local force = event and event.force
  if not valid_force(force) then return nil end
  if force_deferred(force.index) then return {deferred={[force.index]=true}} end
  return M.preflight_family_transition(nil, true, force)
end

function M.on_force_reset(event, plans)
  local force = event and event.force
  if not valid_force(force) then return end
  plans = plans or M.preflight_force_reset(event)
  if plans.deferred and plans.deferred[force.index] then return end
  require_current_family_plans(plans)
  clear_force(force.index)
  reconcile_force(force, plans.galore_baselines, plans.fixed_credits[force.index].observations)
  apply_family_plans(plans)
  disable_exact_carriers(force, plans.fixed_credits[force.index].observations)
end

function M.preflight_forces_merged(event)
  local destination = event and event.destination
  if not valid_force(destination) then return nil end
  if force_deferred(destination.index) then return {deferred={[destination.index]=true}} end
  -- Native merging retains destination research and bonuses, discarding the
  -- source's. Validate its existing family history before either ledger is
  -- cleared; pending private work keeps its original payable decision.
  return M.preflight_family_transition(nil, false, destination)
end

function M.on_forces_merged(event, plans)
  local destination = event and event.destination
  if not valid_force(destination) then return end
  plans = plans or M.preflight_forces_merged(event)
  if plans.deferred and plans.deferred[destination.index] then
    clear_force(event.source_index)
    refresh_pending()
    return
  end
  require_current_family_plans(plans)
  clear_force(event and event.source_index)
  clear_force(destination.index)
  reconcile_force(destination, plans.galore_baselines, plans.fixed_credits[destination.index].observations)
  apply_family_plans(plans)
  disable_exact_carriers(destination, plans.fixed_credits[destination.index].observations)
end

function M.preflight_technology_effects_reset(event)
  local force = event and event.force
  if not valid_force(force) then return nil end
  if force_deferred(force.index) then return {deferred=true} end
  -- Another mod can reset effects before our configuration callback even
  -- though the outgoing prototypes are already gone. The reset cannot prove
  -- their earlier paid state. Observe other rows, but wait for normal
  -- configuration recovery before attempting any writes on this force.
  local fixed, _, absent_credit = fixed_observations(force, nil, true)
  return {force=force, fixed=fixed, deferred=absent_credit ~= nil, absent_credit=absent_credit}
end

function M.on_technology_effects_reset(event, plan)
  plan = plan or M.preflight_technology_effects_reset(event)
  if plan and not plan.deferred then disable_exact_carriers(plan.force, plan.fixed) end
end

-- Rebuild local subscriptions from saved state without writing it or
-- accessing game during a host reload or client join.
function M.on_load()
  local observed = migration_outcome.read(existing_state)
  if migration_outcome.is_deferred(observed) then
    pending_active, deferred_forces, q114_handoff_active, q114_pending_holders = false, nil, false, {}
    return observed
  end
  refresh_pending()
end

return M
