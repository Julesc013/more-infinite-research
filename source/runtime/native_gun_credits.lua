-- Only the authored electric/tesla stream has a mixed native-owner boundary.
-- Native holders carry paid counts; no aggregate gun modifier is read or set.
local definitions = require("research.native_gun_credit_definitions")
local science_ingredients = require("research.science_ingredients")
local target = require("platform.target")
local credit_work = require("runtime.native_credit_work")
local native_queue = require("research.native_research_queue")
local migration_outcome = require("runtime.migration_outcome")
local M = {}
local MAIN, ROWS = definitions.main_id, definitions.descriptors()
local KEY, MAX, MIR = "mir_native_gun_credits", 4294967295, "more-infinite-research"
local pending_active = false
local retirement_policy
local mutating = {}

local function refuse(message, force)
  migration_outcome.defer("gun-credit-unresolved", "MIR native gun credit: " .. message, force and force.index, MAIN)
end

function M.set_retirement_policy(policy)
  retirement_policy = policy
end

local function update(force, write, ...)
  -- Native holder and queue setters can synchronously report their own
  -- effects or removed excess entries. Publish only the outer transition.
  mutating[force.index] = true
  local ok, reason = pcall(write, ...)
  mutating[force.index] = nil
  if not ok then error(reason, 0) end
end

local function reconcile_retired_work(force, record)
  if not retirement_policy or record.included.electric or record.included.tesla then return end
  local limit = record.pending > 0 and record.completed + record.pending or nil
  retirement_policy(force, MAIN, limit)
end

local function integer(value)
  return type(value) == "number" and value >= 0 and value < MAX and value == math.floor(value)
end

local function count(technology)
  if not technology or technology.valid == false or type(technology.researched) ~= "boolean"
      or type(technology.level) ~= "number" or not integer(technology.level - 1) then refuse("invalid native level") end
  local value = technology.level - 1 + (technology.researched and 1 or 0)
  if not integer(value) then refuse("native count exceeds holder range") end
  return value
end

local function valid_force(force)
  return force and force.valid ~= false and integer(force.index) and force.index > 0
end

local function mask(value)
  if type(value) ~= "table" or type(value.electric) ~= "boolean" or type(value.tesla) ~= "boolean" then
    refuse("invalid saved category mask")
  end
end

local function validate_record(record)
  if type(record) ~= "table" or not integer(record.pending) or not integer(record.completed)
      or type(record.positive) ~= "table" or type(record.negative) ~= "table" then refuse("invalid saved counts") end
  mask(record.included); mask(record.payable)
  for _, row in ipairs(ROWS) do
    if not integer(record.positive[row.category]) or not integer(record.negative[row.category]) then
      refuse("invalid saved holder counts")
    end
  end
end

local function state()
  local value = storage and storage[KEY]
  if value ~= nil then
    if type(value) ~= "table" or value.schema ~= 1 or type(value.forces) ~= "table" then
      refuse("unsupported saved schema")
    end
    -- Even an inactive force bucket can affect subscription reconstruction.
    -- Validate the entire finite saved force ledger before any holder writes.
    for index, record in pairs(value.forces) do
      if not integer(index) or index < 1 then refuse("invalid saved force index") end
      validate_record(record)
    end
  end
  return value
end

local function record_for(force)
  local value = state()
  return value and value.forces[force.index]
end

function M.has_retired_work(force, name)
  if name ~= MAIN or not pending_active then return false end
  local record = record_for(force)
  return record ~= nil and record.pending > 0 and not record.included.electric and not record.included.tesla
end

local function refresh_pending()
  local value, found = state(), false
  for _, record in pairs(value and value.forces or {}) do
    if type(record) ~= "table" or not integer(record.pending) then refuse("invalid pending work") end
    if record.pending > 0 then found = true end
  end
  local changed = found ~= pending_active
  pending_active = found
  return changed
end

local function owned(technology, name)
  local prototype = technology and technology.prototype
  if not technology or technology.valid == false or technology.name ~= name or not prototype
      or prototype.name ~= name or prototype.level ~= 1 or prototype.max_level ~= MAX
      or prototype.upgrade ~= true then refuse("non-current named technology " .. name) end
  if not prototypes or type(prototypes.get_history) ~= "function" then refuse("creation history unavailable") end
  local history = prototypes.get_history("technology", name)
  if type(history) ~= "table" or history.created ~= MIR then refuse("foreign creation of " .. name) end
  return prototype
end

local function observe(force)
  if not valid_force(force) then refuse("invalid force") end
  local technologies = force.technologies
  if not technologies then refuse("missing force technologies") end
  local main = technologies[MAIN]
  local present = 0
  for _, row in ipairs(ROWS) do
    if technologies[row.positive_id] then present = present + 1 end
    if technologies[row.negative_id] then present = present + 1 end
  end
  -- Inactive/earlier targets and Space Age-free profiles have no such holders.
  if present == 0 then return nil end
  if present ~= 4 then refuse("incomplete authored holder set") end
  local prototype = owned(main, MAIN)
  if prototype.hidden == true or type(prototype.enabled) ~= "boolean"
      or type(main.enabled) ~= "boolean" then refuse("invalid public technology") end
  local included, scalars = {electric=false, tesla=false}, {}
  for _, effect in ipairs(prototype.effects or {}) do
    local category = effect.ammo_category
    if effect.type ~= "gun-speed" or included[category] == nil or included[category] then
      refuse("invalid public effect vector")
    end
    included[category], scalars[category] = true, effect.modifier
  end
  local science, public_packs = science_ingredients.observe(main.research_unit_ingredients, true)
  if not science then refuse("invalid or missing public science") end
  local holder_pack
  local observation = {force=force, completed=count(main), included=included,
    private=not included.electric and not included.tesla, positive={}, negative={}}
  for _, row in ipairs(ROWS) do
    local category, scalar = row.category
    for _, direction in ipairs({"positive", "negative"}) do
      local name = row[direction .. "_id"]
      local holder = technologies[name]
      local shape = owned(holder, name)
      local effects, ingredients = shape.effects, holder.research_unit_ingredients
      local pack = science_ingredients.private_pack(ingredients)
      -- Old packages used the first authored pack. Native display order can
      -- change that position; all four owned holders still use the same pack.
      if shape.hidden ~= true or shape.enabled ~= false or shape.visible_when_disabled ~= false
          or type(holder.enabled) ~= "boolean" or type(holder.visible_when_disabled) ~= "boolean"
          or shape.ignore_tech_cost_multiplier ~= true or holder.research_unit_count ~= 1
          or holder.research_unit_energy ~= 60
          or not pack or not public_packs[pack] or holder_pack and pack ~= holder_pack
          or type(effects) ~= "table" or #effects ~= 1 or type(effects[1]) ~= "table"
          or effects[1].type ~= "gun-speed" or effects[1].ammo_category ~= category then
        local ingredient = type(ingredients) == "table" and ingredients[1]
        local effect = type(effects) == "table" and effects[1]
        local difficulty = game and game.difficulty_settings
        refuse("invalid holder shape " .. name .. " (force=" .. tostring(force.index)
          .. "; research_unit_count=" .. tostring(holder.research_unit_count) .. ", expected=1"
          .. "; cost_multiplier=" .. tostring(difficulty and difficulty.technology_price_multiplier)
          .. "; ignore_cost_multiplier=" .. tostring(shape.ignore_tech_cost_multiplier)
          .. "; research_unit_energy=" .. tostring(holder.research_unit_energy) .. ", expected=60"
          .. "; prototype_flags=" .. tostring(shape.hidden) .. "/" .. tostring(shape.enabled)
          .. "/" .. tostring(shape.visible_when_disabled) .. ", expected=true/false/false"
          .. "; runtime_flags=" .. type(holder.enabled) .. "/" .. type(holder.visible_when_disabled)
          .. "; ingredients=" .. tostring(type(ingredients) == "table" and #ingredients)
          .. "/" .. tostring(type(ingredient) == "table" and ingredient.name)
          .. "/" .. tostring(type(ingredient) == "table" and ingredient.amount)
          .. ", expected=1/" .. (holder_pack or "public-science") .. "/1"
          .. "; effects=" .. tostring(type(effects) == "table" and #effects)
          .. "/" .. tostring(type(effect) == "table" and effect.type)
          .. "/" .. tostring(type(effect) == "table" and effect.ammo_category)
          .. ", expected=1/gun-speed/" .. category .. ")", force)
      end
      holder_pack = pack
      local modifier = effects[1].modifier
      if direction == "positive" then
        if type(modifier) ~= "number" or modifier ~= modifier or modifier < 0 or modifier >= math.huge then
          refuse("invalid authored scalar")
        end
        scalar = modifier
        if included[category] and scalars[category] ~= scalar then refuse("public/holder scalar mismatch") end
      elseif modifier ~= (included[category] and -scalar or 0) then refuse("invalid conditional negative effect") end
      observation[direction][category] = count(holder)
    end
  end
  return observation
end

local function queued(force)
  local queue, reason = native_queue.validate(force.research_queue)
  if not queue then refuse(reason .. "; reload the original save") end
  local value, current_seen = 0, false
  for _, technology in ipairs(queue) do
    if technology.name == MAIN then value = value + 1 end
    if technology == force.current_research then current_seen = true end
  end
  if force.current_research and force.current_research.name == MAIN and not current_seen then value = value + 1 end
  if not integer(value) then refuse("invalid native queue length") end
  return value
end

local function unfinished_work(force)
  local main = force.technologies and force.technologies[MAIN]
  if not main or main.valid == false then refuse("unfinished research is unavailable; reload the original save") end
  return credit_work.invested_count(queued(force), main.saved_progress)
end

local function published_pair(event)
  if type(event) ~= "table" or event.mod_startup_settings_changed ~= false then return false end
  local changes, active = event.mod_changes, script and script.active_mods or {}
  local change = type(changes) == "table" and changes[MIR]
  if type(change) ~= "table" or change.new_version ~= active[MIR]
      or active[MIR] ~= target.distribution_version then return false end
  local old, engine = change.old_version, active.base
  local known = type(engine) == "string" and (
    target.id == "f200" and engine:match("^2%.0%.%d+$") and type(old) == "string" and old:match("^5%.0%.2000[0-3]$")
    or target.id == "f210" and engine:match("^2%.1%.%d+$") and type(old) == "string" and old:match("^5%.0%.2100[0-3]$"))
  if not known or active["space-age"] == nil then return false end
  for name, item in pairs(changes) do
    if name ~= MIR and (type(item) ~= "table" or item.old_version ~= item.new_version) then return false end
  end
  return true
end

local function plan_force(force, event, fresh, held)
  local observation = observe(force)
  if observation == nil then return nil end
  local prior = not fresh and record_for(force) or nil
  local previous, payable, pending = prior and prior.included, prior and prior.payable, 0
  local work = unfinished_work(force)
  if prior then
    if held and (previous.electric ~= observation.included.electric or previous.tesla ~= observation.included.tesla)
        and (prior.completed > 0 or observation.completed > 0 or work > 0) then
      refuse("cannot verify which provider owned research while adjustments were held", force)
    end
    for _, row in ipairs(ROWS) do
      local category = row.category
      if prior.positive[category] ~= observation.positive[category]
          or prior.negative[category] ~= observation.negative[category] then refuse("saved/native holder mismatch") end
    end
    if not previous.electric and not previous.tesla and prior.pending > 0
        and prior.completed ~= observation.completed then refuse("unfinished work missed its native event", force) end
    pending = math.min(prior.pending, work)
  else
    for _, row in ipairs(ROWS) do
      if observation.positive[row.category] ~= 0 or observation.negative[row.category] ~= 0 then
        refuse("unproven first holder counts")
      end
    end
    local invested = observation.completed > 0 or work > 0
    if fresh or not invested then previous = observation.included
    elseif published_pair(event) then previous = {electric=true, tesla=true}
    elseif observation.included.electric and observation.included.tesla then
      -- An unchanged full public vector needs no reconstruction or credit.
      -- This observes current rights; it is no proof of an older hidden mask.
      previous = observation.included
    else refuse("unknown first paid mask; restore the original save and unchanged inputs") end
    payable = previous
  end
  if observation.private then
    if not prior or previous.electric or previous.tesla then pending, payable = work, previous end
  else pending, payable = 0, observation.included end
  if not integer(observation.completed + pending) then refuse("unfinished work exceeds native range") end
  if pending == 0 then payable = observation.included end
  local next_record = {included=observation.included, completed=observation.completed,
    pending=pending, payable=payable, positive={}, negative={}}
  for _, row in ipairs(ROWS) do
    local category = row.category
    local earned = (previous[category] and observation.completed or 0)
      + observation.positive[category] - (previous[category] and observation.negative[category] or 0)
    if not integer(earned) then refuse("invalid earned category count") end
    local positive = observation.included[category] and 0 or earned
    local negative = observation.included[category] and observation.completed - earned or 0
    if not integer(positive) or not integer(negative) then refuse("unrepresentable native credit") end
    next_record.positive[category], next_record.negative[category] = positive, negative
  end
  return {observation=observation, work=work, record=next_record}
end

function M.preflight(event, fresh, selected_force, held)
  local plans = {}
  state()
  if not game or not game.forces then refuse("force collection unavailable") end
  for _, force in pairs(selected_force and {selected_force} or game.forces) do
    if valid_force(force) then
      local plan = plan_force(force, event, fresh, held)
      if plan then plans[#plans + 1] = plan end
    end
  end
  table.sort(plans, function(left, right) return left.observation.force.index < right.observation.force.index end)
  return plans
end

local function suppress(observation)
  for _, row in ipairs(ROWS) do
    for _, direction in ipairs({"positive", "negative"}) do
      local holder = observation.force.technologies[row[direction .. "_id"]]
      holder.enabled, holder.visible_when_disabled = false, false
      if holder.enabled ~= false or holder.visible_when_disabled ~= false then
        error("MIR native gun credit: native holder suppression did not persist for " .. holder.name, 2)
      end
    end
  end
  -- The existing lifecycle owner alone disables/restores public research,
  -- including its saved proof distinguishing MIR from foreign disablement.
end

local function apply_counts(observation, record)
  -- Remove positive credit before enabling an offset on a restored public
  -- category; disable offsets before adding positive retired credit. No
  -- intermediate assignment needs an aggregate read/repair or negative total.
  for _, direction in ipairs({"negative", "positive"}) do
    for _, row in ipairs(ROWS) do
      local category, holder = row.category, observation.force.technologies[row[direction .. "_id"]]
      if record[direction][category] < observation[direction][category] then holder.level = record[direction][category] + 1 end
    end
  end
  for _, direction in ipairs({"positive", "negative"}) do
    for _, row in ipairs(ROWS) do
      local category, holder = row.category, observation.force.technologies[row[direction .. "_id"]]
      if record[direction][category] > observation[direction][category] then holder.level = record[direction][category] + 1 end
    end
  end
  suppress(observation)
  local force = observation.force
  local technologies = force.technologies
  if count(technologies[MAIN]) ~= observation.completed then
    refuse("native credit write verification failed for public research on force " .. force.index .. ". Reload the original save")
  end
  for _, row in ipairs(ROWS) do
    for _, direction in ipairs({"positive", "negative"}) do
      local name = row[direction .. "_id"]
      local holder = technologies[name]
      if count(holder) ~= record[direction][row.category] or holder.enabled ~= false or holder.visible_when_disabled ~= false then
        refuse("native credit write verification failed for " .. name .. " on force " .. force.index .. ". Reload the original save")
      end
    end
  end
end

local function require_current_work(plan)
  if unfinished_work(plan.observation.force) ~= plan.work then
    refuse("stale unfinished work; reload the original save")
  end
end

local function require_current_plan(plan)
  local old, current = plan.observation, observe(plan.observation.force)
  if current == nil or old.completed ~= current.completed then refuse("stale native plan") end
  for _, row in ipairs(ROWS) do
    local category = row.category
    if old.included[category] ~= current.included[category]
        or old.positive[category] ~= current.positive[category]
        or old.negative[category] ~= current.negative[category] then refuse("stale native holders") end
  end
  require_current_work(plan)
end

local function revalidate(plans)
  -- Recheck every force before the first write, including plans prepared
  -- before other configuration reconcilers.
  for _, plan in ipairs(plans) do require_current_plan(plan) end
  return state()
end

local function write_counts(force, plan, value)
  apply_counts(plan.observation, plan.record)
  require_current_work(plan)
  value.forces[force.index] = plan.record
end

local function apply(plans, value, retired_force)
  if #plans > 0 then
    value = value or {schema=1, forces={}}
    storage[KEY] = value
    for index, plan in ipairs(plans) do
      -- An earlier force's setters can run callbacks before these writes.
      if index > 1 then require_current_plan(plan) end
      local force = plan.observation.force
      update(force, write_counts, force, plan, value)
    end
    for _, plan in ipairs(plans) do
      if plan.record.pending > 0 then
        require_current_work(plan)
        local force = plan.observation.force
        update(force, reconcile_retired_work, force, plan.record)
      end
    end
  end
  -- Single-force resets replace their own bucket only after native readback.
  -- A merge retires the other bucket only after its destination is verified.
  if value and retired_force and (#plans == 0 or plans[1].observation.force.index ~= retired_force) then
    value.forces[retired_force] = nil
  end
  return refresh_pending()
end

function M.apply(plans) return apply(plans, revalidate(plans)) end

local function apply_observed(plans, retired_force)
  local value = migration_outcome.read(revalidate, plans)
  if migration_outcome.is_deferred(value) then return false, value end
  return apply(plans, value, retired_force)
end

function M.on_init(plans)
  if plans then return apply_observed(plans) end
  return M.apply(M.preflight(nil, true))
end

function M.on_configuration_changed(event, plans)
  if plans then return apply_observed(plans) end
  return M.apply(M.preflight(event))
end
function M.on_load()
  local observed = migration_outcome.read(refresh_pending)
  if migration_outcome.is_deferred(observed) then
    pending_active = false
    return observed
  end
end
function M.needs_research_events() return pending_active end

local function research_force(event)
  local research = event and event.research
  if not pending_active or not research or research.valid == false or research.name ~= MAIN then return nil end
  local force = research.force
  if valid_force(force) and not mutating[force.index] then return force end
end

local function completion_plan(force)
  local observation, record = observe(force), record_for(force)
  if not observation or not record or record.pending == 0 then return nil end
  if not observation.private or observation.completed ~= record.completed + 1 then refuse("unexpected unfinished completion", force) end
  local positive = {}
  for _, row in ipairs(ROWS) do
    local category = row.category
    if observation.positive[category] ~= record.positive[category]
        or observation.negative[category] ~= record.negative[category] then refuse("changed unfinished holders", force) end
    local wanted = record.positive[category] + (record.payable[category] and 1 or 0)
    if not integer(wanted) then refuse("unfinished credit exceeds native range", force) end
    positive[category] = wanted
  end
  return observation, record, positive
end

local function apply_completion(observation, record, positive)
  apply_counts(observation, {positive=positive, negative=record.negative})
  record.positive = positive
  record.completed, record.pending = observation.completed, record.pending - 1
  if record.pending == 0 then record.payable = record.included end
  reconcile_retired_work(observation.force, record)
end

function M.on_research_finished(event)
  local force = research_force(event)
  if not force then return false end
  local observation, record, positive = migration_outcome.read(completion_plan, force)
  if migration_outcome.is_deferred(observation) then return false, observation end
  if not observation then return false end
  update(force, apply_completion, observation, record, positive)
  return refresh_pending()
end

function M.on_research_queue_event(event)
  local force = research_force(event)
  if not force then return end
  local record = migration_outcome.read(record_for, force)
  if migration_outcome.is_deferred(record) then return false, record end
  if record and record.pending > 0 then update(force, reconcile_retired_work, force, record) end
end

local function cancellation_plan(force, cancelled)
  if not integer(cancelled) then refuse("invalid cancellation count", force) end
  local record = record_for(force)
  if record and record.pending > 0 then
    local main = force.technologies[MAIN]
    return record, credit_work.remaining_after_cancellation(record.pending, cancelled, main and main.saved_progress)
  end
end

local function apply_cancellation(force, record, pending)
  record.pending = pending
  if pending == 0 then record.payable = record.included end
  reconcile_retired_work(force, record)
end

function M.on_research_cancelled(event)
  if not pending_active or not event or not valid_force(event.force) or type(event.research) ~= "table" then return false end
  local force = event.force
  if mutating[force.index] then return false end
  local cancelled = event.research[MAIN]
  if cancelled == nil then return false end
  local record, pending = migration_outcome.read(cancellation_plan, force, cancelled)
  if migration_outcome.is_deferred(record) then return false, record end
  if record then update(force, apply_cancellation, force, record, pending) end
  return refresh_pending()
end

local function reconcile_force(force, fresh, retired_force)
  if not valid_force(force) or mutating[force.index] then return end
  local plans = migration_outcome.read(M.preflight, nil, fresh, force)
  if migration_outcome.is_deferred(plans) then return false, plans end
  return apply_observed(plans, retired_force)
end

function M.on_force_created(event)
  local force = event and event.force
  if force then return reconcile_force(force, true, force.index) end
end
M.on_force_reset = M.on_force_created

function M.on_forces_merged(event)
  if event then return reconcile_force(event.destination, false, event.source_index) end
end

local function reset_observation(force)
  local observation = observe(force)
  return observation, pending_active and observation and observation.private and record_for(force)
end

local function apply_reset(force, observation, record)
  if observation then suppress(observation) end
  if record and record.pending > 0 then reconcile_retired_work(force, record) end
end

function M.on_technology_effects_reset(event)
  local force = event and event.force
  if not valid_force(force) or mutating[force.index] then return end
  local observation, record = migration_outcome.read(reset_observation, force)
  if migration_outcome.is_deferred(observation) then return false, observation end
  if observation or record then update(force, apply_reset, force, observation, record) end
end

return M
