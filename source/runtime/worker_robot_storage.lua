-- History for an admitted foreign finite worker-storage chain. This records
-- identities and creators only. Changed same-name finite prototypes can discard
-- levels/work before Lua; recovery therefore requires explicit pre-change custody.
local M = {}
local KEY, MIR, PREFIX = "mir_worker_storage_route", "more-infinite-research", "worker-robots-storage-"
local DEFERRED_KEY = "mir_worker_storage_deferred"
local engine_checkpoint = require("research.worker_storage_checkpoint")
local native_queue = require("research.native_research_queue")
local target = require("platform.target")
local recipe_checkpoint = target.id == "f200" and require("runtime.prepared_recipe_checkpoint")
local migration_outcome = require("runtime.migration_outcome")
local science_ingredients = require("research.science_ingredients")

local function refuse(reason, route)
  migration_outcome.defer("worker-storage-history",
    "MIR worker storage history: " .. reason .. "; restore the previous mod selection and original save"
      .. " [MIR-WORKER-HISTORY technology=" .. tostring(route and route.technology or "unobserved") .. "]",
    nil, "worker-robots-storage")
end

local function integer(value)
  return type(value) == "number" and value > 0 and value < 4294967295 and value == math.floor(value)
end

local function tick(value)
  -- MapTick is uint64 in the exact pinned 2.0.77 runtime API. Lua can only
  -- preserve its own finite integral number domain; do not import the
  -- technology-level uint32 bound into an event timestamp.
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
    and value >= 0 and value == math.floor(value)
end

local function completion_tick(value)
  if not tick(value) then return false end
  local following = value + 1
  -- A saved completion marker schedules exactly one later observation. Do
  -- not accept a representable MapTick whose unit successor rounds back to
  -- the same Lua number or overflows to infinity.
  return following > value and following < math.huge and following - value == 1
end

local function provider(value)
  return type(value) == "string" and value ~= "" and value ~= MIR
end

local function admission_field(value)
  if type(value) == "string" and #value <= 128 and value:match("^[%w_.%-]+$") then return value end
  return "unobserved"
end

-- The transport has verified the entire interval against live prototypes.
-- An external infinite beginning by level 4 grants MIR no debit or transfer.
-- A finite interval reaching level 4 uses the dedicated worker route.
function M.generic_external(route, creators)
  if route == nil then return nil end
  local observed = type(route) == "table" and route or {}
  local technology, level = observed.technology, observed.level
  local creator = type(creators) == "table" and type(technology) == "string" and creators[technology] or nil
  local reason
  if type(route) ~= "table" or observed.owned ~= false or not integer(level)
      or technology ~= PREFIX .. level or type(observed.finite) ~= "table" then
    reason = "invalid external route identity or interval"
  elseif level > 4 then
    reason = "the chain has a finite level 4 and requires its dedicated route"
  elseif not provider(creator) then
    reason = "the creator is unavailable or belongs to MIR"
  end
  if reason then
    error("MIR worker storage control: invalid generic external continuation (" .. reason .. ")"
      .. " [MIR-WORKER-ADMISSION technology=" .. admission_field(technology)
      .. " level=" .. (integer(level) and tostring(level) or "unobserved")
      .. " creator=" .. admission_field(creator) .. "]", 2)
  end
  return {technology=technology, level=level, provider=creator}
end

local function checked(value, saved)
  if value == nil then return nil end
  if type(value) ~= "table" or getmetatable(value) ~= nil or value.schema ~= 1
      or type(value.route) ~= "table" or saved and getmetatable(value.route) ~= nil then
    refuse("invalid saved route")
  end
  for key in pairs(value) do
    if key ~= "schema" and key ~= "route" then refuse("unknown saved route field") end
  end
  local route = value.route
  if not integer(route.level) or route.level <= 4
      or route.technology ~= "worker-robots-storage-" .. route.level
      or type(route.owned) ~= "boolean" or type(route.finite) ~= "table"
      or saved and getmetatable(route.finite) ~= nil or #route.finite == 0
      or route.owned and route.provider ~= nil or not route.owned and not provider(route.provider) then
    refuse("invalid saved continuation", route)
  end
  for key in pairs(route) do
    if key ~= "technology" and key ~= "level" and key ~= "predecessor" and key ~= "owned"
        and key ~= "provider" and key ~= "finite" and key ~= "legacy_compatible" and key ~= "prior_boundary" then
      refuse("unknown saved continuation field", route)
    end
  end
  if route.prior_boundary ~= nil and (not integer(route.prior_boundary) or route.prior_boundary >= 4) then
    refuse("invalid saved prior finite boundary", route)
  end
  if route.legacy_compatible ~= nil and type(route.legacy_compatible) ~= "boolean" then
    refuse("invalid legacy compatibility fact", route)
  end
  local count = 0
  for key in pairs(route.finite) do
    if not integer(key) or key > #route.finite then refuse("invalid finite chain array", route) end
    count = count + 1
  end
  if count ~= #route.finite then refuse("sparse finite chain", route) end
  local next_level, predecessor = route.prior_boundary or 4, nil
  for _, stage in ipairs(route.finite) do
    if type(stage) ~= "table" or saved and getmetatable(stage) ~= nil or stage.name ~= "worker-robots-storage-" .. next_level
        or not integer(stage.max_level) or stage.max_level < next_level or not provider(stage.provider) then
      refuse("invalid saved finite chain", route)
    end
    for key in pairs(stage) do
      if key ~= "name" and key ~= "max_level" and key ~= "provider" then
        refuse("unknown finite chain field", route)
      end
    end
    next_level, predecessor = stage.max_level + 1, stage.name
  end
  if route.prior_boundary ~= nil and route.finite[1].max_level < 4 then
    refuse("saved prior finite boundary does not cross worker level4", route)
  end
  if route.prior_boundary ~= nil and route.legacy_compatible == true then
    refuse("saved prior finite boundary has no legacy compatibility proof", route)
  end
  if next_level ~= route.level or predecessor ~= route.predecessor then refuse("invalid saved endpoint", route) end
  return route
end

local function copy(route)
  local out = {technology=route.technology, level=route.level, predecessor=route.predecessor,
    owned=route.owned, provider=route.provider, prior_boundary=route.prior_boundary, finite={}}
  for index, stage in ipairs(route.finite) do
    out.finite[index] = {name=stage.name, max_level=stage.max_level, provider=stage.provider}
  end
  return out
end

local function same(left, right)
  if left == nil or right == nil then return left == right end
  for _, key in ipairs({"technology", "level", "predecessor", "owned", "provider", "prior_boundary"}) do
    if left[key] ~= right[key] then return false end
  end
  if #left.finite ~= #right.finite then return false end
  for index, stage in ipairs(left.finite) do
    local other = right.finite[index]
    if stage.name ~= other.name or stage.max_level ~= other.max_level or stage.provider ~= other.provider then return false end
  end
  return true
end

local function current_mir_destination(change, active)
  local version = target.distribution_version
  return type(version) == "string" and change.new_version == version and active[MIR] == version
end

-- Published F2104.7.3's transported-V3 emission record can prove the old
-- continuation. A current prototype, settings-derived row or version alone
-- cannot. Keep the upstream selection and startup settings unchanged here.
local function legacy_emission(event, route)
  if not route.owned or route.legacy_compatible ~= true or type(event) ~= "table"
      or event.mod_startup_settings_changed ~= false then return false end
  local changes = event.mod_changes
  local change = type(changes) == "table" and changes[MIR]
  local active = script and script.active_mods or {}
  if type(change) ~= "table" or change.old_version ~= "4.7.21003"
      or target.id ~= "f210" or not current_mir_destination(change, active) then return false end
  for name, item in pairs(changes) do
    if name ~= MIR and type(item) == "table" and item.old_version ~= item.new_version then return false end
  end
  local mir = storage.mir
  local bucket = type(mir) == "table" and mir.maximum_level_control
  local managed = type(bucket) == "table" and bucket.managed_technologies
  local row = type(managed) == "table" and managed[route.technology]
  return type(bucket) == "table" and bucket.policy_version == 3 and type(row) == "table"
    and row.technology == route.technology and row.setting == "mir-max-level-worker-robots-storage"
    and row.source == "base-continuation" and row.operation == "emit_base_extension"
    and row.policy_transport == "transported-v3" and row.ownership_kind == "transported-v3"
    and row.legacy == false and row.blocked_reason == nil and row.native_finite_stage == false
    and type(row.binding_fingerprint) == "string" and #row.binding_fingerprint == 14
    and row.binding_fingerprint:match("^mir32%-[0-9a-f]+$") ~= nil
    and (row.selected == "infinite" or integer(row.selected))
end

local function legacy_apply(plan)
  if plan ~= nil then storage[KEY] = plan end
end

local function legacy_init(route)
  if storage[KEY] ~= nil then refuse("unexpected initial history", route) end
  if route ~= nil then
    checked({schema=1, route=route})
    legacy_apply({schema=1, route=copy(route)})
  end
end

local recovery = require("research.worker_storage_recovery")
local producer_history = require("runtime.worker_storage_producer")
local caps = require("runtime.caps")
local effective_values = require("runtime.configuration")
local configuration_context = require("runtime.configuration_change_context")
local provider_queue = require("runtime.worker_storage_provider_queue")
local pending = false
local queue_settlement_pending = false
local default_head_pending = false
local default_mutating_force
local default_owner_merge_plans = {}
local owned_queue_force
local deferred, route_deferred, public_baseline = false, false, false
local OWNER_KEY = "mir_worker_storage_native_owner"
local REMOVAL_KEY = "mir_worker_storage_provider_removal"
local delegated_provider_preflight, delegated_provider_apply
local selected_cap, selected_enabled = 0, true

local function clone(value)
  if type(value) ~= "table" then return value end
  local out = {}
  for key, item in pairs(value) do out[key] = clone(item) end
  return out
end

-- Only the selected modern engine family and synchronized official patch
-- versions can accompany an otherwise unchanged producer/mod selection.
local ENGINE_MODS = {base=true, ["space-age"]=true, quality=true, ["elevated-rails"]=true, recycler=true}
local function same_family_engine_patch(event)
  local active = script and script.active_mods or {}
  local changes = type(event) == "table" and event.mod_changes
  local floor = engine_checkpoint.engine_patch(target.id, recovery.minimum_source_base[target.id])
  local minimum = engine_checkpoint.engine_patch(target.id, target.minimum_base)
  local current = engine_checkpoint.engine_patch(target.id, active.base)
  if not floor or not minimum or not current or current < floor or current < minimum
      or type(changes) ~= "table" then return false end
  local base = changes.base
  local previous = type(base) == "table" and engine_checkpoint.engine_patch(target.id, base.old_version)
  if base ~= nil and (not previous or base.new_version ~= active.base or previous < floor
      or previous > current) then return false end
  for name in pairs(ENGINE_MODS) do
    if active[name] ~= nil and active[name] ~= active.base then return false end
    local change = changes[name]
    if name ~= "base" and active[name] ~= nil and base and base.old_version ~= base.new_version
        and change == nil then return false end
    if change ~= nil then
      if type(change) ~= "table" or type(change.old_version) ~= "string" or change.new_version ~= active[name]
          or type(change.new_version) ~= "string" then return false end
      if change.old_version ~= change.new_version and (not base or change.old_version ~= base.old_version
          or change.new_version ~= base.new_version) then return false end
    end
  end
  return true
end

local function history_context(event, route, state, current, rejected)
  local details = type(event) == "table" and event or {}
  local changes = details.mod_changes
  local mir = type(changes) == "table" and changes[MIR]
  local base = type(changes) == "table" and changes.base
  local previous = type(mir) == "table" and (mir.old_version or "absent")
    or type(changes) == "table" and "unchanged" or "unknown"
  local active = script and script.active_mods or {}
  local saved = state == nil and "absent" or state.schema == 1 and "finite"
    or state.kind == "prepared" and "prepared-" .. state.phase or state.current.kind
  local parts = {"previous_mir=" .. configuration_context.value(previous),
    "new_mir=" .. configuration_context.value(type(mir) == "table" and mir.new_version or active[MIR]),
    "startup_changed=" .. configuration_context.value(details.mod_startup_settings_changed),
    "saved_route=" .. configuration_context.value(saved),
    "current_route=" .. configuration_context.value(current and current.kind or route and "finite" or "unobserved"),
    "active_base=" .. configuration_context.value(active.base),
    "qualified_minimum_base=" .. configuration_context.value(target.minimum_base),
    "base_event=" .. (type(base) == "table" and configuration_context.row_pair("base", base)
      or configuration_context.rejected_value(base))}
  for _, name in ipairs({"secretas", "planet-ferrum", "WorkerRobotCargoSizeResearch"}) do
    local change = type(changes) == "table" and changes[name]
    if type(change) == "table" then
      parts[#parts + 1] = configuration_context.row_pair(name, change)
    end
  end
  if rejected ~= nil then
    for _, field in ipairs(configuration_context.rejected_fields(rejected)) do parts[#parts + 1] = field end
  end
  return " [" .. table.concat(parts, " ") .. "]"
end

local function recover_error(reason, route, event, state, current, rejected, advice)
  if event ~= nil or state ~= nil or current ~= nil then
    reason = reason .. history_context(event, route, state, current, rejected)
  end
  if advice ~= nil then reason = reason .. advice end
  refuse(reason .. "; keep the protected original COPY", route)
end

local function has_configuration_new_forces(value)
  if value == nil then return false end
  -- The generic history reader may carry a new-force map while this family
  -- has no ordinary owner at all. It is deliberately inert in that case;
  -- validate its shape only at the one owner-transfer consumer below.
  if type(value) ~= "table" or getmetatable(value) ~= nil then return true end
  return next(value) ~= nil
end

-- The configuration event tells us only that some startup setting changed.
-- Persist this narrow resolved vector with new native-owner records so a
-- later contract difference can distinguish an actual worker choice from an
-- unrelated startup change. It is evidence of the observed current work
-- contract, not a reconstruction of an older setting table.
local WORKER_CONFIGURATION_FIELDS = {
  enabled="boolean", base_cost="number", linear_increment="number", growth_factor="number",
  max_level="number", research_time="number", effect_percent="number",
}

local function require_worker_setting(key, value, source)
  local kind = WORKER_CONFIGURATION_FIELDS[key]
  if type(value) == kind and (kind == "boolean" or value > -math.huge and value < math.huge) then return end
  local contract = key == "enabled" and "enable" or "startup"
  recover_error(source .. " worker " .. contract .. " configuration is invalid")
end

local function relevant_worker_configuration()
  local stream = effective_values.streams and effective_values.streams["worker-robots-storage"]
  if type(stream) ~= "table" then recover_error("current worker startup configuration is unavailable") end
  local result = {}
  for key in pairs(WORKER_CONFIGURATION_FIELDS) do
    local value = stream[key]
    require_worker_setting(key, value, "current")
    result[key] = value
  end
  return result
end

local function checked_worker_configuration(value)
  if type(value) ~= "table" or getmetatable(value) ~= nil then
    recover_error("saved worker startup configuration is invalid")
  end
  for key, item in pairs(value) do
    if type(key) ~= "string" then recover_error("saved worker startup configuration has an invalid key") end
    require_worker_setting(key, item, "saved")
  end
  for key in pairs(WORKER_CONFIGURATION_FIELDS) do
    if value[key] == nil then recover_error("saved worker startup configuration is incomplete") end
  end
  return value
end

local function same_worker_configuration(left, right)
  for key in pairs(WORKER_CONFIGURATION_FIELDS) do
    if left[key] ~= right[key] then return false end
  end
  return true
end

local function legacy_preflight(event, route)
  local prior = checked(storage[KEY], true)
  if prior ~= nil then
    if not same(prior, route) then refuse("finite endpoint or creator changed", route) end
    return nil
  end
  if route == nil then return nil end
  checked({schema=1, route=route})
  local changes = type(event) == "table" and event.mod_changes
  local mir = type(changes) == "table" and changes[MIR]
  local first_install = type(mir) == "table" and mir.old_version == nil
    and script and script.active_mods and mir.new_version == script.active_mods[MIR]
  if not first_install and not legacy_emission(event, route) then
    -- Enrich the actual refusal here; unexpected lookup errors keep their
    -- original identity and must never be classified from their prose.
    recover_error("previous continuation ownership is unknown", route, event)
  end
  return {schema=1, route=copy(route)}
end

local function fields(value, allowed)
  if type(value) ~= "table" or getmetatable(value) ~= nil then recover_error("invalid recovery record") end
  for key in pairs(value) do if not allowed[key] then recover_error("unknown recovery record field") end end
end

local function creator(name)
  if not prototypes or type(prototypes.get_history) ~= "function" then recover_error("modern prototype creation history is unavailable") end
  local history = prototypes.get_history("technology", name)
  return type(history) == "table" and history.created or nil
end

local function native_prototype(name)
  if not prototypes or prototypes.technology == nil then recover_error("modern technology prototypes are unavailable") end
  return prototypes.technology[name]
end

local function fact(route, external)
  if external ~= nil then
    if route ~= nil or type(external) ~= "table" or not integer(external.level)
        or external.technology ~= PREFIX .. external.level or not provider(external.provider) then
      recover_error("invalid generic external worker continuation")
    end
    return {kind="external", technology=external.technology, level=external.level, provider=external.provider}
  end
  if route ~= nil then checked({schema=1, route=route}); return {kind="finite", route=copy(route)} end
  local technology = native_prototype(recovery.canonical)
  if technology == nil then return {kind="absent"} end
  if technology.level == 4 and technology.max_level == 4294967295 then
    local owner = creator(recovery.canonical)
    if owner == MIR then return {kind="default"} end
    if provider(owner) then return {kind="external", technology=recovery.canonical, level=4, provider=owner} end
  end
  return nil
end

local function checked_fact(value)
  if type(value) ~= "table" then recover_error("missing explicit current route") end
  fields(value, {kind=true, route=true, provider=true, technology=true, level=true})
  if value.kind == "finite" then
    if value.provider ~= nil then recover_error("invalid finite route fields") end
    checked({schema=1, route=value.route}, true)
  elseif value.kind == "external" then
    if not provider(value.provider) or value.route ~= nil
        or value.technology == nil and value.level ~= nil
        or value.technology ~= nil and (type(value.technology) ~= "string" or not integer(value.level)
          or value.technology ~= PREFIX .. value.level) then recover_error("invalid external route") end
  elseif value.kind ~= "default" and value.kind ~= "absent" then recover_error("invalid explicit route kind")
  elseif value.provider ~= nil or value.route ~= nil or value.technology ~= nil or value.level ~= nil then
    recover_error("invalid default/absent route fields")
  end
  return value
end

local function same_fact(left, right)
  if not left or not right or left.kind ~= right.kind then return false end
  if left.kind == "finite" then return same(left.route, right.route) end
  return left.provider == right.provider and (left.technology == nil or right.technology == nil
    or left.technology == right.technology and left.level == right.level)
end

local function checked_state()
  local state = storage[KEY]
  if state ~= nil and (type(state) ~= "table" or getmetatable(state) ~= nil) then recover_error("invalid worker history") end
  if state == nil or state.schema == 1 then checked(state, true); return state end
  fields(state, {schema=true, kind=true, current=true, phase=true, contract=true, forces=true, cap=true, family_enabled=true})
  if state.schema ~= 2 then recover_error("unsupported recovery schema") end
  if state.kind ~= "prepared" then
    if state.kind ~= "route" then recover_error("invalid recovery state kind") end
    checked_fact(state.current)
    if state.phase ~= nil or state.contract ~= nil or state.forces ~= nil or state.cap ~= nil
        or state.family_enabled ~= nil then recover_error("invalid ordinary route record") end
    return state
  end
  checked_fact(state.current)
  if state.phase ~= "default" and state.phase ~= "provider" then recover_error("invalid prepared phase") end
  if state.phase == "default" and state.current.kind ~= "default"
      or state.phase == "provider" and state.current.kind ~= "finite" then recover_error("invalid prepared route phase") end
  if (state.cap ~= 0 and not integer(state.cap)) or type(state.family_enabled) ~= "boolean" then
    recover_error("invalid prepared cap/settings contract")
  end
  if type(state.contract) ~= "string" or #state.contract < 20 or #state.contract > 8192
      or state.contract:sub(1, 16) ~= "worker-storage-1" then recover_error("invalid preserved contract") end
  if type(state.forces) ~= "table" or getmetatable(state.forces) ~= nil then recover_error("invalid prepared force records") end
  for index, row in pairs(state.forces) do
    if not integer(index) then recover_error("invalid prepared force index") end
    fields(row, {next_level=true, limit=true, pending=true, enabled=true, visible=true, queue_tick=true})
    if not integer(row.next_level) or row.next_level < 4 or not integer(row.limit) or row.limit < 3
        or row.limit < row.next_level - 1 or row.limit - row.next_level >= 1000 or type(row.pending) ~= "boolean"
        or row.pending ~= (row.limit >= row.next_level)
        or type(row.enabled) ~= "boolean" or type(row.visible) ~= "boolean"
        or row.queue_tick ~= nil and not tick(row.queue_tick) then
      recover_error("invalid prepared force history")
    end
  end
  return state
end

local function reconnect(state)
  pending, queue_settlement_pending = false, false
  if state and state.schema == 2 and state.kind == "prepared" then
    for _, row in pairs(state.forces) do
      pending = pending or row.pending
      queue_settlement_pending = queue_settlement_pending or row.queue_tick ~= nil
      if pending and queue_settlement_pending then break end
    end
  end
end

local function forces()
  if not game or game.forces == nil then recover_error("native force state is unavailable") end
  local out = {}
  for _, force in pairs(game.forces) do out[#out + 1] = force end
  table.sort(out, function(a, b) return a.index < b.index end)
  return out
end

local progress = engine_checkpoint.valid_progress

local function observed_queue(force)
  local queue, reason = engine_checkpoint.native_queue(force)
  if not queue then recover_error(reason) end
  return queue
end

-- A completed observation can serve other identities on the same force
-- until the next native write.
local function snapshot_queue(force, id, queue_frame)
  if queue_frame then
    local occurrences = 0
    if queue_frame.queued_saved[id] ~= nil then
      for _, name in ipairs(queue_frame.queue) do
        if name == id then occurrences = occurrences + 1 end
      end
    end
    return queue_frame.queue, queue_frame.queued_saved, occurrences, queue_frame.current, queue_frame.current_progress
  end
  local native = observed_queue(force)
  local queue, saved, occurrences = {}, {}, 0
  for index, entry in ipairs(native) do
    local name = entry and entry.name
    if type(name) ~= "string" then recover_error("unsupported native queue") end
    local work = entry.saved_progress
    if not progress(work) then recover_error("invalid queued saved work") end
    queue[index], saved[name] = name, work
    if name == id then occurrences = occurrences + 1 end
  end
  local current = force.current_research
  return queue, saved, occurrences, current and current.name, force.research_progress
end

local function observe_worker(force, id, queue_frame)
  local technology = force.technologies[id]
  if not technology or not integer(technology.level) or technology.level < 4
      or type(technology.researched) ~= "boolean" or type(technology.enabled) ~= "boolean"
      or type(technology.visible_when_disabled) ~= "boolean" or not progress(technology.saved_progress) then
    recover_error("invalid native worker frame for " .. tostring(force.name))
  end
  local queue, saved, occurrences, current, current_progress = snapshot_queue(force, id, queue_frame)
  local next_level = technology.level + (technology.researched and 1 or 0)
  if next_level >= 4294967295 then recover_error("worker level has no preservable continuation") end
  return {technology=technology, next_level=next_level, researched=technology.researched,
    enabled=technology.enabled, visible=technology.visible_when_disabled,
    saved_progress=technology.saved_progress, count=technology.research_unit_count,
    queue=queue, queued_saved=saved, current=current, current_progress=current_progress, occurrences=occurrences}
end

local function snapshot(force, id, queue_frame, finished_context, queued_observation)
  local frame = observe_worker(force, id, queue_frame)
  local current, head, value = frame.current, frame.queue[1], frame.current_progress
  -- A finished callback can follow removal of its head but precede starting
  -- the queued remainder. Keep that observed nil current and zero progress;
  -- do not promote queued saved work into current research inside the event.
  local default_finished = finished_context == "default-head-finished"
  local waiting_after_finish = (finished_context == true or default_finished) and current == nil and head ~= nil and value == 0
  if (current ~= head and not waiting_after_finish and not queued_observation) or not progress(value) then
    recover_error("inconsistent native current/queue frame")
  end
  if frame.researched and (frame.occurrences > 0 or frame.saved_progress > 0)
      and not (default_finished and waiting_after_finish and frame.saved_progress == 0) then
    recover_error("completed worker row has ambiguous unfinished work")
  end
  frame.allowance = math.max(frame.occurrences, (frame.saved_progress > 0 or current == id and value > 0) and 1 or 0)
  return frame
end

local function requeueable(force, frame, moved, infinite_first)
  for _, name in ipairs(frame.queue) do
    local technology = force.technologies[name]
    if technology.enabled ~= true then recover_error("queued disabled research cannot be safely reassigned: " .. name) end
    for _, prerequisite in pairs(technology.prerequisites or {}) do
      local prototype = infinite_first and prerequisite.prototype
      local earned_infinite_first = prototype and prototype.max_level == 4294967295
        and integer(prototype.level) and integer(prerequisite.level) and prerequisite.level > prototype.level
        and prerequisite.researched == false
      if prerequisite.researched ~= true and not earned_infinite_first then
        recover_error("queued research has an unmet prerequisite: " .. name)
      end
    end
  end
  if moved and frame.occurrences > 0 and not frame.enabled then recover_error("disabled worker queue cannot be transferred") end
end

local function empty_private(include_all)
  local prototype = native_prototype(recovery.id)
  if not prototype then recover_error("MIR preservation prototype is missing from this package") end
  if creator(recovery.id) ~= MIR then recover_error("private worker creation custody changed") end
  recovery.fingerprint(prototype)
  local out = {}
  for _, force in ipairs(forces()) do
    local value = force.technologies and force.technologies[recovery.id]
    if not value or value.level ~= 4 or value.researched ~= false or value.saved_progress ~= 0
        or type(value.enabled) ~= "boolean" or type(value.visible_when_disabled) ~= "boolean" then
      recover_error("unrecorded private worker investment")
    end
    if force.current_research and force.current_research.name == recovery.id then recover_error("unrecorded private worker current work") end
    for _, technology in ipairs(observed_queue(force)) do
      if technology.name == recovery.id then recover_error("unrecorded private worker queued work") end
    end
    if include_all or value.enabled or value.visible_when_disabled then out[#out + 1] = {force=force, technology=value} end
  end
  return out
end

local function private_contract()
  if creator(recovery.id) ~= MIR then recover_error("private worker creation custody changed") end
  return recovery.fingerprint(native_prototype(recovery.id))
end

local function retired_holder_reenabled(record, frame)
  return not record.pending and not record.enabled and frame.enabled and frame.allowance == 0
    and native_prototype(recovery.id).enabled == false
end

local function prepared_frames(state, configuration)
  if not recovery.same_terms(private_contract(), state.contract) then recover_error("preserved worker effect/cost/science contract changed") end
  local out, seen = {}, {}
  for _, force in ipairs(forces()) do
    local record = state.forces[force.index]
    if not record then recover_error("prepared force history is missing") end
    local frame = snapshot(force, recovery.id)
    -- Factorio can re-enable an earned prerequisite on configuration. An
    -- empty retired MIR holder still has no authority for another level.
    local retire = configuration and state.phase == "provider" and retired_holder_reenabled(record, frame)
    if frame.next_level ~= record.next_level or (frame.enabled ~= record.enabled and not retire)
        or frame.visible ~= record.visible then recover_error("private worker history or flags changed") end
    seen[force.index] = true
    out[#out + 1] = {force=force, frame=frame, record=record, retire=retire == true}
  end
  for index in pairs(state.forces) do if not seen[index] then recover_error("stale prepared force history") end end
  return out
end

local function canonical_empty()
  for _, force in ipairs(forces()) do
    local frame = snapshot(force, recovery.canonical)
    if frame.next_level ~= 4 or frame.researched or frame.saved_progress ~= 0 or frame.occurrences ~= 0 then
      recover_error("canonical worker4 gained work after preparation")
    end
  end
end

local function prepared_current(state, current, configuration)
  local frames = prepared_frames(state, configuration)
  local closed = state.phase == "provider"
  for _, item in ipairs(frames) do
    if item.record.pending or item.frame.allowance > 0 or (item.frame.enabled and not item.retire) then
      closed = false; break
    end
  end
  -- Matching policy protects the preparation and its unfinished work. Once
  -- the admitted provider is active and every private row is retired, public
  -- worker settings resume their ordinary lifecycle without touching credits.
  if not closed and (state.cap ~= selected_cap or state.family_enabled ~= selected_enabled) then
    recover_error("worker cap or enable setting changed; use the exact prepared MIR settings")
  end
  if state.phase == "default" then
    canonical_empty()
    if not current or current.kind ~= "default" and current.kind ~= "finite" then
      recover_error("prepared default requires its unchanged default or admitted finite provider")
    end
  elseif not same_fact(state.current, current) then
    recover_error("prepared provider removal or changed continuation remains unqualified")
  end
  return frames
end

-- Published9/10 constructed the named Secretas9 route without its history.
-- Published11 accepted unchanged10, but failed to persist that accepted fact.
-- Only a proven unchanged route can be adopted; this recovers no clamped work.
local function unchanged_unrecorded_secretas(event, route)
  if not route or route.technology ~= "worker-robots-storage-9" or #route.finite ~= 5
      or not script.active_mods.secretas then return false end
  local changes = event.mod_changes or {}
  local mir = changes[MIR]
  if not mir then return false end
  local old = mir.old_version
  if not same_family_engine_patch(event) then return false end
  local official_patch = event.mod_startup_settings_changed == false
  local published10 = old == "5.0.21010" or old == "5.0.20010"
  if not published10 then
    local active = script.active_mods
    local f200 = old == "5.0.20009" or old == "5.0.20011"
    local f210 = old == "5.0.21009" or old == "5.0.21011"
    if not (f200 or f210) or route.owned ~= true or event.mod_startup_settings_changed ~= false
        or not current_mir_destination(mir, active) or type(active.base) ~= "string"
        or not (f200 and target.id == "f200" and active.base:match("^2%.0%.%d+$")
          or f210 and target.id == "f210" and active.base:match("^2%.1%.%d+$")) then
      return false
    end
    for name, change in pairs(changes) do
      if name ~= MIR and not (official_patch and ENGINE_MODS[name]) and (type(change) ~= "table" or change.old_version == nil
          or change.old_version ~= change.new_version or change.new_version ~= active[name]) then return false end
    end
  end
  for name, change in pairs(changes) do
    if name ~= MIR and not (official_patch and ENGINE_MODS[name]) and change.old_version ~= change.new_version then return false end
  end
  return true
end

function M.preflight(event, route, owner_plan, external)
  if storage[DEFERRED_KEY] ~= nil then recover_error("historical worker ownership remains unresolved") end
  if owner_plan ~= nil then return delegated_provider_preflight(event, route, owner_plan) end
  local state = checked_state()
  if state and state.schema == 2 then
    local current = fact(route, external)
    if state.kind == "prepared" then
      local configuration = type(event) == "table" and type(event.mod_startup_settings_changed) == "boolean"
        and type(event.mod_changes) == "table"
      local retired
      for _, item in ipairs(prepared_current(state, current, configuration)) do
        if item.retire then
          retired = retired or {}
          retired[item.force.index] = item.frame.technology
        end
      end
      local next_state = clone(state)
      next_state.current = clone(current)
      next_state.cap, next_state.family_enabled = selected_cap, selected_enabled
      if current.kind == "finite" then next_state.phase = "provider" end
      return {recovery=true, state=next_state, retired=retired, prior_state=state}
    end
    if not same_fact(state.current, current) then
      recover_error("unprepared worker route changed", route, event, state, current)
    end
    return {recovery=true, state=state, empty=empty_private()}
  end
  if state == nil and external ~= nil then
    return {recovery=true, state={schema=2, kind="route", current=fact(nil, external)}, empty=empty_private()}
  end
  local plan
  if state == nil and unchanged_unrecorded_secretas(event or {}, route) then
    checked({schema=1, route=route})
    plan = {schema=1, route=copy(route)}
  else
    plan = legacy_preflight(event, route)
  end
  local empty = empty_private()
  if #empty > 0 then return {recovery=true, legacy=plan, empty=empty} end
  return plan
end

function M.apply(plan)
  if plan and plan.delegated_handover ~= nil then return delegated_provider_apply(plan) end
  if plan and plan.recovery then
    -- A completed ordinary-owner conversion retired this old quota. A stale
    -- bootstrap plan must never put it back over the transferred native work.
    if plan.state and plan.state.kind == "prepared" and plan.state.phase == "default"
        and storage[OWNER_KEY] ~= nil then recover_error("retired prepared default quota cannot be reinstalled") end
    if plan.retired then
      if storage[KEY] ~= plan.prior_state then recover_error("stale prepared worker retirement plan") end
      local retirement = {}
      for _, item in ipairs(prepared_frames(plan.prior_state, true)) do
        if item.retire then
          if plan.retired[item.force.index] ~= item.frame.technology then recover_error("stale prepared worker retirement force") end
          retirement[#retirement + 1] = item.frame.technology
        end
      end
      local count = #retirement
      for _ in pairs(plan.retired) do count = count - 1 end
      if count ~= 0 then recover_error("stale prepared worker retirement plan") end
      for _, technology in ipairs(retirement) do technology.enabled = false end
    end
    if plan.state then storage[KEY] = plan.state else legacy_apply(plan.legacy) end
    for _, item in ipairs(plan.empty or {}) do
      item.technology.enabled, item.technology.visible_when_disabled = false, false
    end
    reconnect(storage[KEY])
  else legacy_apply(plan); reconnect(storage[KEY]) end
end

function M.on_init(route, external)
  if storage[KEY] ~= nil then recover_error("unexpected initial worker history") end
  local empty = empty_private()
  local current = fact(route, external)
  if route then legacy_init(route)
  elseif current then storage[KEY] = {schema=2, kind="route", current=current} end
  for _, item in ipairs(empty) do item.technology.enabled, item.technology.visible_when_disabled = false, false end
  reconnect(storage[KEY])
end

function M.on_load()
  -- Reconnect subscriptions using saved structure only. Ownership decisions
  -- and permanent isolation belong to writable callbacks.
  local state = migration_outcome.read(checked_state)
  local saved = storage[DEFERRED_KEY]
  route_deferred = saved ~= nil or migration_outcome.is_deferred(state)
  public_baseline = type(saved) == "table" and getmetatable(saved) == nil and saved.schema == 1 and saved.public == true
  deferred = route_deferred
  reconnect(not deferred and state or nil)
  if migration_outcome.is_deferred(state) then return state end
end

function M.plan_prepared(plan) return plan and plan.recovery and plan.state and plan.state.kind == "prepared" or false end
function M.needs_research_events() return pending or default_head_pending end
function M.force_events()
  if deferred then
    local saved = storage[DEFERRED_KEY]
    return public_baseline or type(saved) == "table" and getmetatable(saved) == nil
      and saved.schema == 1 and saved.public == false
      and (saved.external_default ~= nil or saved.external_default_pause ~= nil)
  end
  if not native_prototype(recovery.id) then recover_error("MIR preservation prototype is missing from this package") end
  return true -- New/reset native forces must receive the empty disabled holder.
end
function M.configure(maximum, enabled)
  if maximum ~= nil and maximum ~= 0 and not integer(maximum) then recover_error("invalid current worker cap") end
  selected_cap, selected_enabled = maximum or 0, enabled ~= false
end

local function planned_queue_levels(force, queue, resumed)
  local levels, name = native_queue.capture_levels(force.technologies, queue)
  if not levels then recover_error("cannot observe " .. (resumed and "resumed" or "queued") .. " research level: " .. name) end
  return levels
end

local function assign_queue(force, frame, queue, source_id, destination, preserved_levels, level_failure)
  if queue == nil then
    queue = {}
    for index, name in ipairs(frame.queue) do queue[index] = name == source_id and destination or name end
  end
  local levels = preserved_levels or planned_queue_levels(force, queue)
  local previous_owner = owned_queue_force
  owned_queue_force = force.index
  local ok, message = pcall(function()
    local function require_queue_readback(expected_levels)
      local difference, name = native_queue.order_difference(observed_queue(force), queue, expected_levels)
      if difference == "level" then
        recover_error((level_failure or "native queue changed prepared research level") .. ": " .. name .. "; reload the original copy")
      elseif difference then
        recover_error(difference == "length" and "native queue dropped a prepared entry; reload the original copy"
          or "native queue changed prepared order; reload the original copy")
      end
    end
    force.research_queue = queue
    require_queue_readback()
    for name, saved in pairs(frame.queued_saved) do
      local id = name == source_id and destination or name
      if force.technologies[id].saved_progress ~= saved then
        force.technologies[id].saved_progress = saved
      end
    end
    local current = frame.current == source_id and destination or frame.current
    if current then
      if not force.current_research or force.current_research.name ~= current then recover_error("native current research changed") end
      force.research_progress = frame.current_progress
    end
    -- All queue/progress setters have run. No retained or newly mapped row
    -- may advance its level merely because its name and fraction survived.
    require_queue_readback(levels)
    local active = force.current_research
    if current and (not active or active.name ~= current or active.level ~= levels[current]) then
      recover_error((level_failure or "native current research changed") .. ": " .. current .. "; reload the original copy")
    end
  end)
  owned_queue_force = previous_owner
  if not ok then error(message, 0) end
end

-- Explicit default-only native ownership; event wiring and caps have separate owners.
-- Native research remains authoritative after this one-time identity transfer.
-- The older route/preparation key and legacy private holder keep their meanings.
local UNINVESTED_DEFAULT_PRODUCERS = {
  ["published511-empty-default"]="published11 empty default source has invested or queued worker work",
  ["published503-sif-empty-default"]="Space Is Fake removal requires every native worker4 to be uninvested",
  ["archived-uninvested-default"]="archived default source has earned, queued or unfinished worker work",
}
local function exact_base_hop(event, old_version, owned)
  local active = script and script.active_mods or {}
  local changes = event and event.mod_changes
  local base = type(changes) == "table" and changes.base
  local old_edition, old_order = producer_history.decode_version(old_version)
  local new_edition, new_order = producer_history.decode_version(target.distribution_version)
  local known = old_version == producer_history.published473.f200 or producer_history.direct_default_hops[old_version]
    or owned and old_edition == "f200" and new_edition == "f210" and old_order <= new_order
  if not known or target.id ~= "f210"
      or not engine_checkpoint.f200_f210_engine_hop(active.base, base, target.minimum_base) then return false end
  for name in pairs(active) do if name ~= "base" and name ~= MIR then return false end end
  for name in pairs(changes) do if name ~= "base" and name ~= MIR then return false end end
  return true
end

local function equal_plain(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not equal_plain(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function checked_default_force(record, retired, legacy)
  fields(record, {phase=true, retired_flags=true, completion_tick=true, former_owner_flags=true})
  local valid_phase = retired and record.phase == "retired"
    or not retired and (record.phase == "owned" or legacy and (record.phase == "legacy"
      or record.phase == "legacy-completion-pending"))
  if not valid_phase then recover_error("invalid full default owner phase") end
  if record.phase == "legacy-completion-pending" then
    if not legacy or not completion_tick(record.completion_tick) then recover_error("invalid pending legacy completion") end
  elseif record.completion_tick ~= nil then
    recover_error("settled default owner has an unexpected completion tick")
  end
  if record.former_owner_flags ~= nil then
    fields(record.former_owner_flags, {enabled=true, visible=true})
    if not retired or type(record.former_owner_flags.enabled) ~= "boolean"
        or type(record.former_owner_flags.visible) ~= "boolean" then
      recover_error("invalid former default owner flags")
    end
  end
  fields(record.retired_flags, {enabled=true, visible=true, disabled_by_mir=true, visibility_hidden_by_mir=true})
  local flags = record.retired_flags
  if type(flags.enabled) ~= "boolean" or type(flags.visible) ~= "boolean"
      or flags.disabled_by_mir ~= flags.enabled or flags.visibility_hidden_by_mir ~= false then
    recover_error("invalid full default retirement rights")
  end
  return record
end

local function reconnect_default(state)
  -- Native H, not a cached level/progress field, proves the paid first level.
  default_head_pending = state ~= nil and state.kind == "full-default"
end

local function owner_record()
  local value = storage[OWNER_KEY]
  if value == nil then return nil end
  fields(value, {schema=true, kind=true, owner=true, source=true, gate=true, contract=true, producer=true, forces=true, current=true,
    legacy=true, settings=true})
  local retired = value.kind == "provider-retired"
  local legacy = value.schema == 4
  if value.schema ~= 3 and value.schema ~= 4 or value.kind ~= "full-default" and not retired or value.owner ~= recovery.ordinary_default_id
      or value.source ~= recovery.canonical or value.gate ~= recovery.head_id
      or type(value.contract) ~= "string" or #value.contract > 8192
      or value.contract:sub(1, 16) ~= "worker-storage-1" then
    recover_error("invalid full default native-owner record")
  end
  if legacy then
    if retired then recover_error("retired default owner cannot carry a legacy paid contract") end
    fields(value.legacy, {kind=true, owner=true, contract=true})
    local id = value.legacy.kind == "published517-se-paid" and recovery.published517_se_id
      or value.legacy.kind == "prepared-addon-paid" and recovery.prepared_paid_id
    if not id or value.legacy.owner ~= id
        or type(value.legacy.contract) ~= "string" or #value.legacy.contract > 8192
        or value.legacy.contract:sub(1, 16) ~= "worker-storage-1" then
      recover_error("invalid published517 SE paid-worker record")
    end
  elseif value.legacy ~= nil then recover_error("ordinary default owner has unexpected legacy work") end
  if value.settings ~= nil then checked_worker_configuration(value.settings) end
  if retired then
    checked_fact(value.current)
    if value.current.kind ~= "finite" then recover_error("retired default owner has no admitted finite route") end
  elseif value.current ~= nil then recover_error("ordinary default owner has a provider route") end
  fields(value.producer, {kind=true, old_version=true, new_version=true})
  local problem = producer_history.producer_error(value.producer, target, legacy and value.legacy.kind or nil)
  if problem then recover_error(problem) end
  if type(value.forces) ~= "table" or getmetatable(value.forces) ~= nil then
    recover_error("invalid default native-owner forces")
  end
  for index, record in pairs(value.forces) do
    if not integer(index) then recover_error("invalid default owner force index") end
    checked_default_force(record, retired, legacy)
  end
  return value
end

-- These older Base transitions have separate, narrower native predicates.
-- MIR501 with a new selection remains empty-only; unchanged-selection MIR501
-- uses the common default contract. Observer additions never stand for old mods.
local function default_origin_error(reason, event, state, current, rejected, advice)
  recover_error(reason, nil, event, state, current, rejected, advice)
end

local archived_default_work = recovery.archived_default_work

local function matches_archived_worker_settings(values, cap)
  if type(values) ~= "table" or values.max_level ~= cap or selected_cap ~= cap
      or selected_enabled ~= archived_default_work.settings.enabled then return false end
  for key, expected in pairs(archived_default_work.settings) do
    if values[key] ~= expected then return false end
  end
  return true
end

local function require_archived_default_contract(event, state, current, science, label, formula, cap)
  local profile = archived_default_work.profiles[science]
  local values = effective_values.streams and effective_values.streams["worker-robots-storage"]
  if not matches_archived_worker_settings(values, cap or profile.cap) then
    default_origin_error(label .. " source worker settings differ", event, state, current)
  end
  local prototype = native_prototype(recovery.canonical)
  local effect = prototype.effects and #prototype.effects == 1 and prototype.effects[1]
  if prototype.level ~= 4 or prototype.max_level ~= 4294967295
      or prototype.research_unit_count_formula ~= (formula or archived_default_work.formula)
      or prototype.research_unit_energy ~= archived_default_work.energy
      or prototype.ignore_tech_cost_multiplier ~= archived_default_work.ignore_map_price
      or not effect or effect.type ~= "worker-robot-storage" or effect.modifier ~= archived_default_work.modifier
      or profile.visible_effect and effect.hidden == true then
    default_origin_error(label .. " source worker work contract differs", event, state, current)
  end
  if not recovery.matches_archived_science(prototype.research_unit_ingredients, science) then
    default_origin_error(label .. " source worker science differs", event, state, current)
  end
  if profile.prerequisites and not recovery.matches_native_prerequisites(prototype.prerequisites, profile.prerequisites) then
    default_origin_error(label .. " source worker prerequisites differ", event, state, current)
  end
end

local PUBLISHED473_F210_WORKER_ADDONS = {
  ["alien-biomes-graphics"] = "0.8.0", -- This archive contains graphics and metadata only.
  CleanedConcrete = "2.1.0",
  ["even-distribution-fork"] = "2.1.2",
  pump = "2.2.6",
  ["Return-Inserter"] = "1.0.0",
  ["spider-launcher"] = "2.9.87",
}

local function worker_has_known_editors()
  if not prototypes or type(prototypes.get_history) ~= "function" then
    return false, "worker editor history API is unavailable"
  end
  local observed = prototypes.get_history("technology", recovery.canonical)
  if type(observed) ~= "table" then return false, "worker editor history is unavailable: " .. type(observed) end
  if type(observed.changed) ~= "table" then
    return false, "worker editor history is unavailable: changed=" .. configuration_context.rejected_value(observed.changed)
  end
  if observed.created ~= MIR and not ENGINE_MODS[observed.created] then
    return false, "worker creator is unverified: " .. configuration_context.rejected_value(observed.created)
  end
  for _, editor in pairs(observed.changed) do
    if editor ~= MIR and not ENGINE_MODS[editor] then
      return false, "worker editor is unverified: " .. configuration_context.rejected_value(editor)
    end
  end
  return true
end

local function matches_official_space_age(active, edition, base)
  for name in pairs(ENGINE_MODS) do
    local expected = (name ~= "recycler" or edition == "f210") and base or nil
    if active[name] ~= expected then
      return false, "official selection differs: " .. configuration_context.value(name) .. "="
        .. configuration_context.rejected_value(active[name]) .. " expected=" .. configuration_context.rejected_value(expected)
    end
  end
  return true
end

local function published473_space_age_selection(event, change, active)
  -- The configured official set must have remained installed across an
  -- admitted engine patch. The caller verifies synchronized official rows.
  local base = active.base
  local base_change = event.mod_changes.base
  local source_base = base_change and base_change.old_version or base
  local f200 = target.id == "f200" and change.old_version == "4.7.20003" and base == "2.0.77"
  local f210 = target.id == "f210" and change.old_version == "4.7.21003"
    and engine_checkpoint.published_space_age_direct_patch(source_base, base)
  if not (f200 or f210) then return false, "predecessor and engine are outside the qualified Space Age route" end
  local official, reason = matches_official_space_age(active, target.id, base)
  if not official then return false, reason end
  if getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil
      or getmetatable(change) ~= nil then return false, "configuration event is not a plain table" end
  local has_other_mods = false
  for name, version in pairs(active) do
    if name ~= MIR and not ENGINE_MODS[name] then
      -- Current editor history cannot establish the predecessor's price. The
      -- witnessed 2.1.26 source is official-only; add-ons need preparation.
      if not f210 or source_base == "2.1.26" or PUBLISHED473_F210_WORKER_ADDONS[name] ~= version then
        return false, "addon predecessor is unverified: " .. configuration_context.value(name) .. "="
          .. configuration_context.rejected_value(version)
      end
      has_other_mods = true
    end
  end
  for name, item in pairs(event.mod_changes) do
    if name ~= MIR then
      if type(item) ~= "table" or getmetatable(item) ~= nil
          or type(item.new_version) ~= "string" or item.new_version ~= active[name] then
        return false, "mod change is inconsistent: " .. configuration_context.row_pair(name, item)
          .. " active=" .. configuration_context.rejected_value(active[name])
      end
      if ENGINE_MODS[name] then
        if active[name] ~= base then return false, "official mod change differs: " .. configuration_context.row_pair(name, item) end
      elseif not f210 or item.old_version ~= item.new_version then
        return false, "addon selection changed: " .. configuration_context.row_pair(name, item)
      end
    end
  end
  -- Verify the current prototype too. The caller checks the archived price,
  -- science and native work before any transfer.
  if not has_other_mods then return true end
  return worker_has_known_editors()
end

local function unchanged_worker_addon_selection(event, change, active, required_addon, standalone_rails)
  if getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil
      or getmetatable(change) ~= nil then return false end
  local has_addon = false
  for name, version in pairs(active) do
    if name ~= "base" and name ~= MIR and not (standalone_rails and name == "elevated-rails") then
      if ENGINE_MODS[name] or type(version) ~= "string" or version == ""
          or required_addon and name ~= required_addon then return false end
      has_addon = true
    end
  end
  for name, item in pairs(event.mod_changes) do
    if name ~= MIR and (type(active[name]) ~= "string" or type(item) ~= "table" or getmetatable(item) ~= nil
        or item.old_version ~= active[name] or item.new_version ~= active[name]) then return false end
  end
  return has_addon and worker_has_known_editors()
end

local function published473_f200_productivity_selection(event, change, active)
  -- Only this exact predecessor selection has an observed paid worker contract.
  return target.id == "f200" and change.old_version == producer_history.published473.f200
    and active.base == "2.0.77" and active.Productivity == "2.0.5"
    and unchanged_worker_addon_selection(event, change, active, "Productivity")
end

local function published319_empty_origin(event, change, active, current)
  local archive = recovery.archived_default_profiles[change.old_version]
  if target.id ~= archive.edition or active.base ~= archive.base or active["elevated-rails"] ~= archive.base
      or not unchanged_worker_addon_selection(event, change, active, nil, true) then
    default_origin_error("published 3.1.9 worker source requires its unchanged Elevated Rails profile", event, nil, current)
  end
  for name, version in pairs(archive.mods) do
    if active[name] ~= version then
      default_origin_error("published 3.1.9 worker source requires " .. name .. " " .. version, event, nil, current)
    end
  end
  local name = archive.preserved_technology
  local restored = prototypes and prototypes.technology and prototypes.technology[name]
  local effect = restored and restored.effects and #restored.effects == 1 and restored.effects[1]
  if not (restored and creator(name) == MIR and restored.level == 1 and restored.max_level == 4294967295
      and restored.research_unit_count_formula == "8000*2^(L-1)" and restored.research_unit_energy == 3600
      and effect and effect.type == "change-recipe-productivity" and effect.recipe == "assembling-machine-1"
      and type(effect.change) == "number" and math.abs(effect.change - .02) <= 1e-8) then
    default_origin_error("published 3.1.9 requires its restored assembler research and price", event, nil, current)
  end
  -- Factorio reports a startup change across these packages even for identical
  -- file inputs. Admit only the current Base worker contract; the all-force
  -- transfer preflight separately refuses any earned or unfinished old work.
  require_archived_default_contract(event, nil, current, "base", "published 3.1.9")
  return {kind="archived-uninvested-default", old_version=change.old_version, new_version=active[MIR]}
end

local function older_default_origin(event, change, active, base_hop, state, current, empty_source, standalone_rails)
  local source_edition = change.old_version == producer_history.published473.f210 and "f210" or "f200"
  local same_edition = target.id == source_edition and same_family_engine_patch(event)
  if not base_hop and (not same_edition or event.mod_startup_settings_changed ~= false and not empty_source) then
    default_origin_error("older default source requires its qualified Base engine and unchanged settings", event, state, current)
  end
  local space_age = active["space-age"] ~= nil
  if space_age then
    local admitted, reason = published473_space_age_selection(event, change, active)
    if not admitted then
      local advice = reason:find("addon predecessor is unverified:", 1, true) == 1
        and ". Prepare the untouched original under its original engine and mod selection using MIR's worker preparation guide" or nil
      if reason == "predecessor and engine are outside the qualified Space Age route" then
        advice = ". If the original engine is an admitted predecessor, upgrade MIR on a copy there first with unchanged mods and settings; save before updating Factorio. Otherwise retain the original and use the worker preparation guide"
      end
      default_origin_error("published473 Space Age worker origin or prototype history is unverified: " .. reason,
        event, state, current, nil, advice)
    end
  elseif empty_source or not published473_f200_productivity_selection(event, change, active) then
    for _, name in ipairs({"quality", "elevated-rails", "recycler"}) do
      if active[name] ~= nil and not (standalone_rails and name == "elevated-rails") then
        default_origin_error("older default source requires its Base-only profile", event, state, current)
      end
    end
    if not empty_source then
      for name, version in pairs(active) do
        if name ~= "base" and name ~= MIR then
          local addition = event.mod_changes[name]
          if type(version) ~= "string" or type(addition) ~= "table" or addition.old_version ~= nil
              or addition.new_version ~= version then
            default_origin_error("older default prior mod selection is not Base+MIR", event, state, current)
          end
        end
      end
    end
    if empty_source and (getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil
        or getmetatable(change) ~= nil) then
      default_origin_error("published473 empty worker source requires a plain configuration event", event, state, current)
    end
    for name, item in pairs(event.mod_changes) do
      if name ~= MIR then
        -- Same-edition Base changes already passed the supported-patch check.
        -- The separately qualified cross-edition hop keeps its exact source.
        if type(item) ~= "table" or empty_source and getmetatable(item) ~= nil
            or item.new_version ~= active[name] or type(item.new_version) ~= "string"
            or name == "base" and base_hop and item.old_version ~= "2.0.77"
            or name ~= "base" and item.old_version ~= nil
              and (not empty_source or type(item.old_version) ~= "string" or item.old_version == "") then
          default_origin_error("older default source changed a previous mod or engine", event, state, current)
        end
      end
    end
  end
  if change.old_version == "5.0.20001" then
    return {kind="older-mir501-empty-default", old_version=change.old_version, new_version=active[MIR]}
  end
  require_archived_default_contract(event, state, current, space_age and "space_age" or "base", "published473")
  -- The exact default tuple has the same native earning/work contract. Keep
  -- pending work in the ordinary transfer path, not the older empty-only path.
  return {kind=empty_source and "published473-idle-default" or "published473-default",
    old_version=change.old_version, new_version=active[MIR]}
end

local function published503_sif_removal_origin(event, change, active, current)
  -- The exact predecessor selection kept MIR's canonical worker continuation.
  -- Reconstruct that selection from the two removals and unchanged official
  -- mods; the all-force plan still requires a wholly uninvested worker source.
  local edition, current_order = producer_history.decode_version(active[MIR])
  if target.id ~= "f200"
      or type(change) ~= "table" or getmetatable(change) ~= nil or change.old_version ~= "5.0.20003"
      or edition ~= "f200" or current_order <= 3
      or getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil then return nil end
  if not matches_official_space_age(active, "f200", "2.0.77") then return nil end
  for name in pairs(active) do
    if name ~= MIR and not ENGINE_MODS[name] then return nil end
  end
  local removed = {["space-is-fake"]="1.0.60", ["cr-commons"]="1.0.27"}
  for name, version in pairs(removed) do
    local item = event.mod_changes[name]
    if type(item) ~= "table" or getmetatable(item) ~= nil or item.old_version ~= version
        or item.new_version ~= nil then return nil end
  end
  for name, item in pairs(event.mod_changes) do
    if name ~= MIR and not removed[name] and (not ENGINE_MODS[name] or active[name] ~= "2.0.77" or type(item) ~= "table"
        or getmetatable(item) ~= nil or item.old_version ~= "2.0.77" or item.new_version ~= "2.0.77") then return nil end
  end
  require_archived_default_contract(event, nil, current, "space_age", "published503 Space Is Fake")
  return {kind="published503-sif-empty-default", old_version=change.old_version, new_version=active[MIR]}
end

local function published11_empty_origin(event, change, active)
  -- Published11 Base+MIR always authored infinite C4, even when disabled or
  -- capped. It could leave an inherited save without a route record. Rebuild
  -- that exact prior selection; an unchanged foreign mod is not an addition.
  -- Settings need not be reconstructed only because every force must still
  -- prove zero worker investment before this producer can be committed.
  local edition, current_order = producer_history.decode_version(active[MIR])
  local _, published_order = producer_history.decode_version(producer_history.published511[target.id])
  if type(change) ~= "table" or getmetatable(change) ~= nil
      or change.old_version ~= producer_history.published511[target.id]
      or published_order == nil or edition ~= target.id or published_order > current_order
      or getmetatable(event.mod_changes) ~= nil then return nil end
  for name, item in pairs(event.mod_changes) do
    if type(name) ~= "string" or name == "" or type(item) ~= "table" or getmetatable(item) ~= nil then return nil end
    local old, new = item.old_version, item.new_version
    if type(new) ~= "string" or new == "" or new ~= active[name]
        or old ~= nil and (type(old) ~= "string" or old == "")
        or name ~= "base" and name ~= MIR and old ~= nil then return nil end
  end
  for name, version in pairs(active) do
    if name ~= "base" and name ~= MIR then
      if ENGINE_MODS[name] or type(version) ~= "string" or version == "" then return nil end
      local addition = event.mod_changes[name]
      if type(addition) ~= "table" or addition.old_version ~= nil or addition.new_version ~= version then return nil end
    end
  end
  if not same_family_engine_patch(event) then return nil end
  return {kind="published511-empty-default", old_version=change.old_version, new_version=active[MIR]}
end

local function published472_se_origin(event, change, active, state, current, prepared_formula)
  -- F394/151772B0 native data captured this SE-seven contract under the seven
  -- typed 149E settings. It is not the Base-five contract of published517.
  if getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil or getmetatable(change) ~= nil then
    default_origin_error("published472 SE source requires a plain package event", event, state, current)
  end
  if target.id ~= "f200" or active.base ~= "2.0.77"
      or active["space-exploration"] ~= "0.7.57" or active.Krastorio2 ~= nil
      or active["Krastorio2-spaced-out"] ~= nil then
    default_origin_error("published472 SE source requires its observed engine and provider", event, state, current)
  end
  for _, name in ipairs{"space-age", "quality", "recycler"} do
    if active[name] ~= nil then
      default_origin_error("published472 SE source has an unqualified official-mod selection", event, state, current)
    end
  end
  local rails = active["elevated-rails"]
  if rails ~= nil and rails ~= active.base then
    default_origin_error("published472 SE source requires Elevated Rails at its engine version", event, state, current)
  end
  for name, row in pairs(event.mod_changes) do
    if type(name) ~= "string" or type(row) ~= "table" or getmetatable(row) ~= nil
        or type(row.new_version) ~= "string" or row.new_version ~= active[name]
        or name ~= MIR and row.old_version ~= row.new_version then
      default_origin_error("published472 SE source requires the unchanged mod selection", event, state, current)
    end
  end
  -- Both packages retain the same uncapped native contract. Admit it only
  -- with the authenticated legacy checkpoint that supplies actual paid work.
  local prepared_cap = prepared_formula ~= nil and selected_cap == 0 and 0 or nil
  require_archived_default_contract(event, state, current, "f200_se", "published472 SE", prepared_formula, prepared_cap)
  return {kind="published472-se-default", old_version=change.old_version, new_version=active[MIR]}
end

local function default_origin(event, initializing, state, current, prepared_formula)
  local active = script and script.active_mods or {}
  if type(target.distribution_version) ~= "string" or active[MIR] ~= target.distribution_version then
    default_origin_error("default transfer requires the declared MIR package version", event, state, current)
  end
  if initializing then
    if event ~= nil or state ~= nil and (state.schema ~= 2 or state.kind ~= "route"
        or state.current.kind ~= "default") then
      default_origin_error("initial default transfer has prior history", event, state, current)
    end
    return {kind="initial-empty", new_version=active[MIR]}
  end
  if type(event) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean"
      or type(event.mod_changes) ~= "table" then
    default_origin_error("default transfer requires unchanged startup settings", event, state, current)
  end
  local change = event.mod_changes[MIR]
  if change ~= nil and (type(change) ~= "table" or change.new_version ~= active[MIR]) then
    default_origin_error("default transfer package-change event is inconsistent", event, state, current)
  end
  local base_change = event.mod_changes.base
  if target.id == "f200" and type(base_change) == "table" and base_change.old_version == engine_checkpoint.source_base then
    default_origin_error("this engine upgrade requires a paused worker checkpoint from the Factorio 1.1 MIR edition. "
      .. "Open a copy in 1.1, update MIR there, run /mir-worker-storage-recovery prepare and save it under a new name",
      event, state, current)
  end
  local base_hop = change and exact_base_hop(event, change.old_version)
  local new_selection = false
  for name, item in pairs(event.mod_changes) do
    -- Refuse malformed event rows below without invoking their metamethods.
    if name ~= MIR and type(item) == "table" and getmetatable(item) == nil and rawget(item, "old_version") == nil then
      new_selection = true
    end
  end
  if state == nil and (event.mod_startup_settings_changed == true or new_selection) then
    local empty = published11_empty_origin(event, change, active)
    if empty then return empty end
  end
  -- The settings flag covers every mod. The all-force plan requires
  -- the predecessor's worker levels, queued work and paid progress to be empty.
  if state == nil and change and event.mod_startup_settings_changed == true
      and (target.id == "f200" and active.base == "2.0.77" or target.id == "f210")
      and change.old_version == producer_history.published473[target.id] then
    return older_default_origin(event, change, active, false, state, current, true)
  end
  if state == nil and change and change.old_version == "5.0.20003" then
    local empty = published503_sif_removal_origin(event, change, active, current)
    if empty then return empty end
  end
  if state == nil and change and change.old_version == "3.1.9" then
    return published319_empty_origin(event, change, active, current)
  end
  if state == nil and event.mod_startup_settings_changed ~= false
      and not (base_hop and change.old_version == "4.7.20003") then
    default_origin_error("unrecorded default source requires unchanged startup settings", event, state, current)
  end
  if state == nil and change and change.old_version == "4.7.20002"
      and active["space-exploration"] ~= nil then
    return published472_se_origin(event, change, active, state, current, prepared_formula)
  end
  if state == nil and change and (change.old_version == producer_history.published473.f200
      or change.old_version == producer_history.published473.f210 or change.old_version == "5.0.20001" and new_selection) then
    -- Unchanged addons and current editor history cannot authenticate paid
    -- predecessor work. Reuse the all-force empty-worker preflight.
    local idle_candidate = target.id == "f210" and change.old_version == producer_history.published473.f210
      and not new_selection
    -- Published 4.7.21003 with standalone Elevated Rails on 2.1.24
    -- emitted the Base worker contract. Only the empty route can use it.
    local standalone_rails = idle_candidate and active.base == "2.1.24" and active["elevated-rails"] == active.base
    local idle_addons = idle_candidate
      and unchanged_worker_addon_selection(event, change, active, nil, standalone_rails)
    return older_default_origin(event, change, active, base_hop, state, current, idle_addons, idle_addons and standalone_rails)
  end
  local engine_patch_valid = same_family_engine_patch(event)
  if not base_hop and not engine_patch_valid then
    default_origin_error("default transfer requires a supported same-family engine patch", event, state, current)
  end
  if state ~= nil then
    local prepared = state.kind == "prepared" and state.phase == "default"
    if state.schema ~= 2 or state.kind ~= "route" and not prepared or state.current.kind ~= "default" then
      default_origin_error("legacy prepared/finite conversion is not a default-owner transfer", event, state, current)
    end
    if prepared and base_hop then
      default_origin_error("prepared default engine hop remains unqualified", event, state, current)
    end
    if prepared and (not change or change.old_version ~= producer_history.published511[target.id]) then
      default_origin_error("prepared default requires its published11 producer package event", event, state, current)
    end
    -- This saved fact authenticates the old MIR default. The caller also
    -- checks the surviving full native contract and every force's work.
    -- Other mods may change without invalidating those independent facts.
    for name, item in pairs(event.mod_changes) do
      if type(name) ~= "string" or name == "" or type(item) ~= "table" or getmetatable(item) ~= nil then
        default_origin_error("recorded default has an invalid mod-change entry", event, state, current)
      end
      local old, new = item.old_version, item.new_version
      if old ~= nil and (type(old) ~= "string" or old == "")
          or new ~= nil and (type(new) ~= "string" or new == "")
          or old == nil and new == nil or new ~= active[name] then
        default_origin_error("recorded default mod-change entry disagrees with active mods", event, state, current)
      end
      if base_hop and name ~= MIR and name ~= "base" and old ~= new then
        default_origin_error("recorded default engine hop requires the unchanged Base-only selection", event, state, current)
      end
    end
    if change and type(change.old_version) ~= "string" then
      default_origin_error("recorded default source cannot be a first-install event", event, state, current)
    end
    local old = change and change.old_version or active[MIR]
    if producer_history.decode_version(old) ~= (base_hop and "f200" or target.id)
        or not producer_history.recorded_default_versions_match(old, active[MIR]) then
      default_origin_error("recorded default source has an inconsistent producer event", event, state, current)
    end
    return {kind=prepared and "prepared-default" or "recorded-default", old_version=old, new_version=active[MIR]}
  end
  for name, item in pairs(event.mod_changes) do
    local plain = type(item) == "table" and getmetatable(item) == nil
    local old = plain and rawget(item, "old_version")
    local new = plain and rawget(item, "new_version")
    if name ~= MIR and not (base_hop and name == "base") and not (engine_patch_valid and ENGINE_MODS[name]) then
      local active_version = active[name]
      if not plain or old == nil or old ~= new or new ~= active_version then
        default_origin_error("default transfer requires the unchanged mod selection", event, state, current,
          {name=name, row=item, active_version=active_version},
          "; this unrecorded changed selection cannot be repaired by /mir-worker-storage-recovery prepare."
          .. " On a separate copy under its prior mod selection and matching MIR settings, a supported upgrade may"
          .. " establish native ownership automatically; save and exit before changing selection")
      end
    end
  end
  local archive = change and recovery.archived_default_profiles[change.old_version]
  if archive then
    if not engine_patch_valid or target.id ~= archive.edition or active.base ~= archive.base
        or getmetatable(event) ~= nil or getmetatable(event.mod_changes) ~= nil or getmetatable(change) ~= nil then
      default_origin_error("archived uninvested default source requires its qualified engine", event, state, current)
    end
    local official, selection_reason = matches_official_space_age(active, archive.edition, archive.base)
    if not official then
      default_origin_error("archived uninvested default source requires its official mod selection: " .. selection_reason,
        event, state, current)
    end
    for name, version in pairs(archive.mods) do
      if active[name] ~= version then
        default_origin_error("archived uninvested default source requires its qualified dependency versions", event, state, current)
      end
    end
    local known_editors, editor_reason = worker_has_known_editors()
    if not known_editors then
      default_origin_error("archived uninvested default source has unverified prototype history: " .. editor_reason,
        event, state, current)
    end
    require_archived_default_contract(event, state, current, "space_age", "archived uninvested default")
    local kind = archive.paid and "archived-default" or "archived-uninvested-default"
    for name in pairs(active) do
      if name ~= MIR and not ENGINE_MODS[name] and not archive.mods[name] then
        kind = "archived-uninvested-default"
        break
      end
    end
    return {kind=kind, old_version=change.old_version, new_version=active[MIR]}
  end
  if not change or not producer_history.known_default_origin(change.old_version, target.id) or not engine_patch_valid then
    default_origin_error("unrecorded default source has no qualified MIR5 producer", event, state, current)
  end
  for name, version in pairs(active) do
    -- The unchanged-selection check above covers added, removed and updated
    -- mods. Unrelated unchanged names do not invalidate surviving native work.
    if ENGINE_MODS[name] and version ~= active.base then
      default_origin_error("unrecorded default source requires matching official engine versions", event, state, current)
    end
  end
  return {kind="unchanged-mir5-default", old_version=change.old_version, new_version=active[MIR]}
end

local function technology_values(frame)
  return {next_level=frame.next_level, researched=frame.researched, enabled=frame.enabled, visible=frame.visible,
    saved_progress=frame.saved_progress, count=frame.count}
end

local function same_queue_work(expected, observed)
  return expected.current == observed.current and expected.current_progress == observed.current_progress
    and equal_plain(expected.queue, observed.queue) and equal_plain(expected.queued_saved, observed.queued_saved)
end

local function frame_values(frame, queue_frame)
  local values = technology_values(frame)
  queue_frame = queue_frame or frame
  values.current, values.current_progress = queue_frame.current, queue_frame.current_progress
  values.queue, values.queued_saved = clone(queue_frame.queue), clone(queue_frame.queued_saved)
  return values
end

local function replace_queue_identity(frame, source, destination)
  if frame.current == source then frame.current = destination end
  for index, name in ipairs(frame.queue) do
    if name == source then frame.queue[index] = destination end
  end
  local parked = frame.queued_saved[source]
  if parked ~= nil then frame.queued_saved[destination], frame.queued_saved[source] = parked, nil end
end

local function head_gate_contract(source)
  local prototype = native_prototype(recovery.head_id)
  if not prototype or prototype.name ~= recovery.head_id or creator(recovery.head_id) ~= MIR
      or prototype.level ~= 4 or prototype.max_level ~= 4294967295 or prototype.hidden ~= true
      or prototype.enabled ~= false or prototype.visible_when_disabled ~= false
      or prototype.research_unit_count_formula ~= nil or prototype.research_unit_count ~= 1
      or prototype.research_unit_energy ~= 60 or next(prototype.prerequisites or {}) ~= nil
      or prototype.ignore_tech_cost_multiplier ~= true then
    recover_error("default head debit contract is invalid")
  end
  local effects, ingredients = prototype.effects, prototype.research_unit_ingredients
  local effect = type(effects) == "table" and #effects == 1 and effects[1]
  local hidden = effect and effect.hidden
  if hidden == nil and target.id == "f200" then hidden = false end
  local scalar = source.effects[1].modifier
  local _, public_packs = science_ingredients.observe(source.research_unit_ingredients, true)
  local pack = science_ingredients.private_pack(ingredients)
  if not effect or effect.type ~= "worker-robot-storage" or effect.modifier ~= (scalar == 0 and 0 or -scalar)
      or hidden ~= false or not public_packs or not pack or not public_packs[pack] then
    recover_error("default head debit science/effect contract is invalid")
  end
end

local function gate_frame(force, queue_frame, allow_enabled_gate)
  local id = recovery.head_id
  local gate = force.technologies[id]
  -- Native level writes can re-enable the paid bookkeeping debit. A caller
  -- with an admitted owned frame may restore that flag, never its paid level.
  local settleable = gate and allow_enabled_gate == true and gate.level == 5 and gate.enabled == true
  if not gate or (gate.level ~= 4 and gate.level ~= 5) or gate.researched ~= false
      or gate.enabled ~= false and not settleable
      or gate.visible_when_disabled ~= false or gate.saved_progress ~= 0 then
    local value = configuration_context.rejected_value
    recover_error("default head debit native state is invalid [MIR-WORKER-DEBIT force=" .. value(force.index)
      .. " level=" .. value(gate and gate.level) .. " researched=" .. value(gate and gate.researched)
      .. " enabled=" .. value(gate and gate.enabled) .. " visible=" .. value(gate and gate.visible_when_disabled)
      .. " saved=" .. value(gate and gate.saved_progress) .. " allow_enabled=" .. value(allow_enabled_gate) .. "]")
  end
  if queue_frame.current == id then recover_error("head debit cannot be current research") end
  if queue_frame.queued_saved[id] ~= nil then recover_error("head debit cannot be queued research") end
  return gate
end

local function gate_paid(gate)
  return gate.level == 5
end

local function set_gate_paid(gate, paid)
  local level = paid and 5 or 4
  if gate.level ~= level then gate.level = level end
  -- A native level write enables the technology. This debit is never an
  -- ordinary research route, including inside the guarded finish callback.
  gate.enabled, gate.visible_when_disabled = false, false
end

-- Failure-only observation of this pair, never an admission rule or saved
-- fingerprint replacement. Every native read retains unavailable separately
-- from absent, and the fixed projections keep startup diagnostics bounded.
local function default_contract_failure(predicate, source, owner, current, owner_creator, comparison, cause)
  local details = {"predicate=" .. predicate,
    "route=" .. configuration_context.rejected_value(current and current.kind or "unclassified"),
    "owner_creator=" .. (predicate == "public-route" and "unobserved" or configuration_context.rejected_value(owner_creator))}
  if comparison then details[#details + 1] = "comparison=" .. comparison end
  if cause ~= nil then details[#details + 1] = "cause=" .. configuration_context.rejected_value(cause) end
  local function observed(read)
    local ok, value = pcall(read)
    if not ok then return "unavailable:" .. configuration_context.rejected_value(value) end
    return configuration_context.rejected_value(value)
  end
  local function pair(label, read, always)
    local left = observed(function() return read(source) end)
    local right = observed(function() return read(owner) end)
    if always or left ~= right then
      details[#details + 1] = label .. ".canonical=" .. left
      details[#details + 1] = label .. ".owner=" .. right
    end
  end
  for _, field in ipairs({"name", "level", "max_level", "hidden", "enabled", "visible_when_disabled",
      "ignore_tech_cost_multiplier", "research_unit_count_formula", "research_unit_count", "research_unit_energy"}) do
    pair(field, function(row) return row and row[field] end,
      field == "name" or field == "level" or field == "max_level" or predicate == "owner-flags")
  end
  pair("effects.count", function(row) return row and row.effects and #row.effects end)
  for _, field in ipairs({"type", "modifier", "hidden"}) do
    pair("effect." .. field, function(row) return row and row.effects and row.effects[1] and row.effects[1][field] end)
  end
  pair("science.count", function(row) return row and row.research_unit_ingredients and #row.research_unit_ingredients end)
  -- At most four differing ingredient rows; the fingerprint independently
  -- retains the complete equality/validation rule for up to 32 ingredients.
  local differences = 0
  for index = 1, 32 do
    local before = #details
    for _, field in ipairs({"name", "amount"}) do
      pair("science[" .. index .. "]." .. field, function(row)
        local items = row and row.research_unit_ingredients
        return items and items[index] and items[index][field]
      end)
    end
    if #details > before then differences = differences + 1 end
    if differences == 4 then details[#details + 1] = "science_differences=first-four"; break end
  end
  local function prerequisites(row)
    local names = {}
    for key, item in pairs(row and row.prerequisites or {}) do
      if #names == 32 then return "over-limit" end
      names[#names + 1] = configuration_context.rejected_value(type(key) == "string" and key or item and item.name)
    end
    table.sort(names)
    return table.concat(names, ",")
  end
  pair("prerequisites", prerequisites)
  recover_error("canonical4/full default4 contract or custody differs [" .. table.concat(details, " ") .. "]")
end

local function default_prototypes()
  local id = recovery.ordinary_default_id
  if id ~= "mir-worker-storage-default-4" or id == recovery.canonical or id == recovery.id then
    recover_error("ordinary default identity is unavailable")
  end
  local source, owner = native_prototype(recovery.canonical), native_prototype(id)
  local current = fact(nil)
  if not same_fact(current, {kind="default"}) then
    default_contract_failure("public-route", source, owner, current)
  end
  local owner_creator = creator(id)
  if owner_creator ~= MIR then
    default_contract_failure("owner-creator", source, owner, current, owner_creator)
  end
  local matches, comparison, cause = recovery.matches_default_owner(source, owner)
  if not matches then
    default_contract_failure("work-contract", source, owner, current, owner_creator, comparison, cause)
  end
  local flags_read, valid_flags = pcall(function()
    return owner.hidden == false and type(owner.enabled) == "boolean" and type(owner.visible_when_disabled) == "boolean"
  end)
  if not flags_read or not valid_flags then
    default_contract_failure("owner-flags", source, owner, current, owner_creator,
      not flags_read and "unavailable-flags" or nil, not flags_read and valid_flags or nil)
  end
  local contract = recovery.fingerprint(source)
  head_gate_contract(source)
  for level = 5, 9 do
    if native_prototype("worker-robots-storage-" .. level) ~= nil then recover_error("default transfer has a foreign worker tail") end
  end
  return source, owner, contract, current
end

local function default_contract(prepared, departing_provider)
  local source, owner, contract, current = default_prototypes()
  if prepared then
    if not recovery.same_terms(prepared.contract, contract) then recover_error("prepared/default owner work contracts differ") end
    -- Authenticate every force and the complete native holder before allowing
    -- any invested private row past the ordinary pristine-private guard.
    local frames = departing_provider and prepared_frames(prepared, target.id == "f210")
      or prepared_current(prepared, {kind="default"})
    for _, item in ipairs(frames) do
      if item.frame.allowance > item.record.limit - item.frame.next_level + 1 then
        recover_error("prepared work exceeds its authenticated quota")
      end
    end
  else empty_private() end
  return source, owner, contract, current
end

local function pristine_default_frame(frame, id)
  return frame.next_level == 4 and not frame.researched and frame.saved_progress == 0
    and frame.occurrences == 0 and frame.current ~= id and not frame.enabled
end

local function published517_se_contract(source)
  local active = script and script.active_mods or {}
  local id = recovery.published517_se_id
  local owner = native_prototype(id)
  if target.id ~= "f200" or active.base ~= "2.0.77"
      or active["space-exploration"] ~= "0.7.57" or active["space-age"] ~= nil
      or active.Krastorio2 ~= nil or active["Krastorio2-spaced-out"] ~= nil
      or not owner or creator(id) ~= MIR or owner.hidden ~= true or owner.enabled ~= false
      or owner.visible_when_disabled ~= false or not recovery.matches_published517_se_owner(source, owner) then
    recover_error("published517 SE paid-worker holder or current contract differs")
  end
  return owner, recovery.published517_se_contract(source)
end

local function published517_se_configuration()
  local current = relevant_worker_configuration()
  -- A cap limits future admission; it does not change the historical paid
  -- unit contract. Preserve its native work at unlimited and finite caps.
  return matches_archived_worker_settings(current, current.max_level)
end

local function published517_se_event(event, owned)
  local active = script and script.active_mods or {}
  if type(event) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean"
      or type(event.mod_changes) ~= "table" or active[MIR] ~= target.distribution_version
      or owned.schema ~= 3 or owned.kind ~= "full-default" or owned.producer.kind ~= "initial-empty"
      or owned.producer.old_version ~= nil or owned.producer.new_version ~= "5.0.20017"
      or not published517_se_configuration() then return false end
  local mir = event.mod_changes[MIR]
  if type(mir) ~= "table" or mir.old_version ~= "5.0.20017" or mir.new_version ~= active[MIR] then return false end
  for name, row in pairs(event.mod_changes) do
    if type(name) ~= "string" or type(row) ~= "table" or row.new_version ~= active[name]
        or name ~= MIR and row.old_version ~= row.new_version then return false end
  end
  return true
end

-- A full-owner finish never transfers work. Its native queue/current may
-- still be in the callback representation, including progress1. Capture it
-- exactly for readback, without applying transfer/settled-queue assumptions.
local function default_frame(force, id, finished, queue_frame)
  if not finished then return snapshot(force, id, queue_frame) end
  local frame = observe_worker(force, id, queue_frame)
  local value = frame.current_progress
  if type(value) ~= "number" or value ~= value or value < 0 or value > 1 then
    recover_error("invalid full default completion progress")
  end
  return frame
end

local function public_work_empty(source)
  return source.saved_progress == 0 and source.occurrences == 0 and source.current ~= recovery.canonical
end

local function full_pair(source, owner, gate, settle_source)
  local paid = owner.next_level >= 5
  return source.next_level == (paid and 5 or 4) and not source.researched
    and public_work_empty(source) and (not source.enabled or settle_source == true)
    and gate_paid(gate) == paid
end

-- A configuration callback can represent either an explicit startup-setting
-- choice or an ordinary package update.  The former may validate the new
-- configured pair; the latter cannot replace a recorded paid-work contract.
-- Read every force before changing storage or a native frame so a later force
-- with zero visible reward still keeps its earned/current/queued work safe.
local function default_owner_frame_has_invested_work(frame, id)
  return frame.next_level > 4
    or frame.saved_progress > 0
    or frame.current == id
    or frame.occurrences > 0
end

local function default_owner_frame_has_unsettled_work(frame, id)
  return frame.saved_progress > 0 or frame.current == id or frame.occurrences > 0
end

local function automatic_owner_contract_has_invested_work(owned)
  local id = recovery.ordinary_default_id
  local legacy_id = owned and owned.schema == 4 and owned.legacy.owner
  for _, force in ipairs(forces()) do
    local frame = snapshot(force, id)
    if default_owner_frame_has_invested_work(frame, id) then
      return true
    end
    if legacy_id then
      local legacy = snapshot(force, legacy_id, frame)
      if default_owner_frame_has_invested_work(legacy, legacy_id) then return true end
    end
  end
  return false
end

local function native_bonus(force)
  local value = force.worker_robots_storage_bonus
  if type(value) ~= "number" or value ~= value or value == math.huge or value == -math.huge then
    recover_error("default native contribution is unavailable")
  end
  return value -- postcondition only; never used to infer earned levels.
end

local function same_saved_force_scope(current, expected, force_index)
  if not force_index then return equal_plain(current, expected) end
  -- Before a force's setters, check the shared fields and the row they use.
  -- Compare the complete record before retiring it.
  if type(current) ~= "table" or type(current.forces) ~= "table"
      or not equal_plain(current.forces[force_index], expected.forces[force_index]) then
    return false
  end
  for field, value in pairs(expected) do
    if field ~= "forces" and not equal_plain(current[field], value) then return false end
  end
  for field in pairs(current) do
    if expected[field] == nil then return false end
  end
  return true
end

local function require_current_transfer(plan, item, finished, allow_enabled_gate, source, ...)
  -- A previous force's setters can run callbacks before the next force's first write.
  local force = item.force
  local observed = default_frame(force, source.technology.name, finished)
  local gate = gate_frame(force, observed, allow_enabled_gate)
  local message = "native worker work changed during another force's transfer; reload the original copy"
  if storage[OWNER_KEY] ~= plan.prior_owner or storage[KEY] ~= plan.prior_state
      or gate_paid(gate) ~= item.gate_paid or gate.enabled ~= item.gate_enabled
      or native_bonus(force) ~= (item.initial_bonus or item.bonus)
      or not equal_plain(frame_values(source), frame_values(observed)) then
    recover_error(message)
  end
  for index = 1, select("#", ...) do
    local expected = select(index, ...)
    if expected then
      local current = default_frame(force, expected.technology.name, finished, observed)
      if not equal_plain(frame_values(expected), frame_values(current)) then recover_error(message) end
    end
  end
end

local function legacy_paid_pair(source, owner, gate, legacy)
  local paid = legacy.next_level >= 5
  return source.next_level == (paid and 5 or 4) and not source.researched
    and source.saved_progress == 0 and source.occurrences == 0 and source.current ~= recovery.canonical and not source.enabled
    and pristine_default_frame(owner, recovery.ordinary_default_id) and not owner.visible
    and gate_paid(gate) == paid
end

local function retained_prepared_worker(contract)
  local id = recovery.prepared_paid_id
  local holder = native_prototype(id)
  if not holder or creator(id) ~= MIR or holder.hidden ~= true or holder.enabled ~= false
      or holder.visible_when_disabled ~= false or not recovery.same_terms(recovery.fingerprint(holder), contract) then
    recover_error("the prepared native worker holder does not retain the previous research contract")
  end
  return holder
end

local function plan_legacy_paid_bridge(event, state, owned, source_prototype, current_contract, context)
  if not context.configuration then return nil end
  local saved, id, legacy_kind, legacy_contract
  if not recovery.same_terms(current_contract, owned.contract) and published517_se_event(event, owned) then
    id, legacy_kind = recovery.published517_se_id, "published517-se-paid"
    local _
    _, legacy_contract = published517_se_contract(source_prototype)
  elseif owned.schema == 3 and owned.producer.kind == "published472-se-default" then
    saved = engine_checkpoint.read_addon_change_preparation(event, target)
    if not saved then return nil end
    id, legacy_kind, legacy_contract = recovery.prepared_paid_id, "prepared-addon-paid", owned.contract
    local holder = retained_prepared_worker(legacy_contract)
    if holder.research_unit_count_formula ~= saved.formula or owned.settings == nil
        or not same_worker_configuration(owned.settings, relevant_worker_configuration())
        or source_prototype.effects[1].modifier ~= holder.effects[1].modifier then
      recover_error("the prepared add-on change does not match the old worker terms")
    end
  else return nil end
  local label = saved and "prepared add-on paid-worker" or "published517 SE paid-worker"
  if state == nil and saved == nil
      or state ~= nil and (state.schema ~= 2 or state.kind ~= "route" or not same_fact(state.current, {kind="default"})) then
    recover_error(label .. " source route differs", nil, event, state, {kind="default"})
  end
  if not recovery.same_terms(owned.contract, legacy_contract) then
    recover_error("published517 SE paid-worker contract differs", nil, event, state, {kind="default"})
  end
  local record = clone(owned)
  local items, seen, moved = {}, {}, false
  for _, force in ipairs(forces()) do
    seen[force.index] = true
    local prior = owned.forces[force.index]
    if not prior or prior.phase ~= "owned" then recover_error(label .. " force history differs") end
    local source = default_frame(force, recovery.canonical)
    local owner = default_frame(force, recovery.ordinary_default_id, false, source)
    local legacy = default_frame(force, id, false, source)
    local gate = gate_frame(force, source, true)
    -- Configuration can re-enable both native halves of an already-paid
    -- shelf. Settle only this observed frame with MIR's own recorded right.
    local settle_source = source.enabled and gate_paid(gate) and prior.retired_flags.disabled_by_mir
      and (saved ~= nil or source.visible and gate.enabled)
    if not full_pair(source, owner, gate, settle_source) or not pristine_default_frame(legacy, id)
        or legacy.visible then recover_error(label .. " frame differs") end
    local work = saved and engine_checkpoint.restore_addon_change_frame(saved, force, owner, legacy.technology,
      equal_plain, context.worker_checkpoint_bonus) or owner
    local action = "validate"
    if recovery.same_terms(current_contract, owned.contract) then
      if not equal_plain(frame_values(work), frame_values(owner)) then
        recover_error("the unchanged prepared worker frame differs")
      end
    elseif default_owner_frame_has_unsettled_work(work, recovery.ordinary_default_id) then
      if work.occurrences > 0 then requeueable(force, work, true, true) end
      action, moved = "legacy-transfer", true
      record.forces[force.index] = {phase="legacy", retired_flags=clone(prior.retired_flags)}
    end
    items[#items + 1] = {force=force, source=source, owner=owner, work=work, legacy=legacy, gate=gate,
      gate_paid=gate_paid(gate), gate_enabled=gate.enabled, settle_source=settle_source,
      bonus=native_bonus(force), action=action}
  end
  if #items == 0 then recover_error(label .. " requires native force frames") end
  for index in pairs(owned.forces) do if not seen[index] then recover_error("stale " .. label .. " force history") end end
  if saved then
    for index in pairs(saved.forces) do if not seen[index] then recover_error("stale prepared worker force history") end end
  end
  if moved then
    record.schema, record.contract = 4, current_contract
    record.legacy = {kind=legacy_kind, owner=id, contract=legacy_contract}
  else
    record.contract = current_contract
  end
  record.settings = relevant_worker_configuration()
  return {kind=saved and "prepared-addon-paid-bridge" or "published517-se-paid-bridge",
    event=clone(event), context=clone(context), prior_state=state,
    prior_owner=owned, contract=current_contract, legacy_contract=legacy_contract, cap=selected_cap, enabled=selected_enabled,
    items=items, moved=moved, record=record, legacy_id=id, label=label, addon_preparation=clone(saved)}
end

local function require_current_addon_checkpoint(plan, force_index)
  local current = engine_checkpoint.read_addon_change_preparation(plan.event, target)
  if not same_saved_force_scope(current, plan.addon_preparation, force_index) then
    recover_error("the prepared add-on checkpoint changed during native transfer")
  end
end

local function apply_legacy_paid_bridge(plan)
  if type(plan) ~= "table" or plan.kind ~= "published517-se-paid-bridge" and plan.kind ~= "prepared-addon-paid-bridge" then
    recover_error("invalid legacy paid-worker plan")
  end
  local source_prototype, _, current_contract = default_contract()
  local fresh = plan_legacy_paid_bridge(plan.event, checked_state(), owner_record(), source_prototype, current_contract, plan.context)
  if not fresh or plan.kind ~= fresh.kind or plan.prior_state ~= fresh.prior_state or plan.prior_owner ~= fresh.prior_owner
      or plan.contract ~= fresh.contract or plan.legacy_contract ~= fresh.legacy_contract or plan.cap ~= fresh.cap
      or plan.enabled ~= fresh.enabled or plan.moved ~= fresh.moved or #plan.items ~= #fresh.items
      or plan.legacy_id ~= fresh.legacy_id or not equal_plain(plan.addon_preparation, fresh.addon_preparation)
      or not equal_plain(plan.record, fresh.record) then recover_error("stale historical paid-worker plan") end
  for index, item in ipairs(fresh.items) do
    local old = plan.items[index]
    if not old or old.force.index ~= item.force.index or old.action ~= item.action or old.gate_paid ~= item.gate_paid
        or old.gate_enabled ~= item.gate_enabled or old.settle_source ~= item.settle_source
        or old.bonus ~= item.bonus or not equal_plain(frame_values(old.source), frame_values(item.source))
        or not equal_plain(frame_values(old.owner), frame_values(item.owner))
        or not equal_plain(frame_values(old.work), frame_values(item.work))
        or not equal_plain(frame_values(old.legacy), frame_values(item.legacy)) then
      recover_error(fresh.label .. " work changed after preflight")
    end
  end
  local applied = false
  for _, item in ipairs(fresh.items) do
    if item.action == "legacy-transfer" or item.settle_source or item.gate_enabled then
      if applied then
        if fresh.addon_preparation then require_current_addon_checkpoint(fresh, item.force.index) end
        require_current_transfer(fresh, item, false, true, item.source, item.owner, item.legacy)
      end
      local previous = default_mutating_force
      default_mutating_force = item.force.index
      local ok, message = pcall(function()
        if item.settle_source then item.source.technology.enabled = false end
        if item.gate_enabled then item.gate.enabled = false end
        if item.action ~= "legacy-transfer" then return end
        local frame, holder, retired = item.work, item.legacy.technology, item.owner.technology
        if holder.level ~= frame.next_level or holder.researched then holder.level = frame.next_level end
        holder.enabled, holder.visible_when_disabled = frame.enabled, frame.visible
        if retired.level ~= 4 or retired.researched then retired.level = 4 end
        if frame.occurrences > 0 then
          assign_queue(item.force, frame, nil, recovery.ordinary_default_id, fresh.legacy_id)
        end
        -- Replacing a current queue entry may cache its in-flight progress on
        -- the retired row. Clear that post-setter residue only after the
        -- exact queue/current mapping has succeeded.
        retired.saved_progress, retired.enabled, retired.visible_when_disabled = 0, false, false
        holder.saved_progress = frame.saved_progress
        if frame.current == recovery.ordinary_default_id then item.force.research_progress = frame.current_progress end
        if not frame.researched and holder.research_unit_count ~= frame.count then
          recover_error(fresh.label .. " price differs")
        end
      end)
      default_mutating_force = previous
      if not ok then error(message, 0) end
      applied = true
    end
  end
  for _, item in ipairs(fresh.items) do
    local actual_source = default_frame(item.force, recovery.canonical)
    local actual_owner = default_frame(item.force, recovery.ordinary_default_id, false, actual_source)
    local actual_legacy = default_frame(item.force, fresh.legacy_id, false, actual_source)
    local actual_gate = gate_frame(item.force, actual_source)
    if native_bonus(item.force) ~= item.bonus then recover_error(fresh.label .. " contribution changed") end
    if item.action == "legacy-transfer" then
      local expected = frame_values(item.work)
      expected.researched = false
      replace_queue_identity(expected, recovery.ordinary_default_id, fresh.legacy_id)
      if item.owner.researched then expected.count = actual_legacy.count end
      if not equal_plain(expected, frame_values(actual_legacy))
          or not pristine_default_frame(actual_owner, recovery.ordinary_default_id) or actual_owner.visible
          or not legacy_paid_pair(actual_source, actual_owner, actual_gate, actual_legacy) then
        recover_error(fresh.label .. " work was not preserved")
      end
    elseif not full_pair(actual_source, actual_owner, actual_gate)
        or not equal_plain(frame_values(item.legacy), frame_values(actual_legacy)) then
      recover_error(fresh.label .. " unchanged force frame differs")
    end
  end
  if storage[OWNER_KEY] ~= fresh.prior_owner or storage[KEY] ~= fresh.prior_state then
    recover_error(fresh.label .. " ownership changed during native mutation")
  end
  if fresh.addon_preparation then
    require_current_addon_checkpoint(fresh)
    game.tick_paused = fresh.addon_preparation.was_paused
  end
  storage[OWNER_KEY] = fresh.record
  reconnect_default(fresh.record)
  return true
end

local function provider_checkpoint_scope(route)
  local names, providers, max_levels = {}, {}, {}
  for _, stage in ipairs(route.finite) do
    names[#names+1] = stage.name
    providers[stage.provider] = true
    max_levels[stage.name] = stage.max_level
  end
  names[#names+1] = route.technology
  max_levels[route.technology] = 4294967295
  if not route.owned then providers[route.provider] = true end
  return names, providers, max_levels
end

-- The checkpoint owns only work observed while its provider was active. A
-- configuration event must corroborate the exact removal, and surviving
-- native work is compared before any ownership setter runs.
local function provider_removal_checkpoint(event, state, owned)
  local saved = storage[REMOVAL_KEY]
  if type(saved) ~= "table" or saved.schema ~= 1 or saved.detached ~= nil
      or not owned or owned.kind ~= "provider-retired" or not state or state.kind ~= "prepared"
      or state.phase ~= "provider" or not same_fact(owned.current, state.current)
      or not equal_plain(owned.current.route, saved.route) or saved.contract ~= owned.contract
      or saved.contract ~= state.contract then
    recover_error("finite provider removal requires its prepared research record")
  end
  local active = script.active_mods
  local changes = type(event) == "table" and event.mod_changes
  -- Saving after a tick command can serialize the next tick even though the
  -- entity update is paused. Larger gaps cannot prove a frozen preparation.
  if type(changes) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean"
      or not tick(saved.tick) or not tick(game.tick) or game.tick < saved.tick or game.tick - saved.tick > 1
      or type(saved.was_paused) ~= "boolean" or saved.base ~= active.base
      or saved.mir ~= active[MIR] or active[MIR] ~= target.distribution_version
      or not same_worker_configuration(checked_worker_configuration(saved.settings), relevant_worker_configuration()) then
    recover_error("finite provider removal changed the prepared tick, worker settings, engine or package")
  end
  local _, required, max_levels = provider_checkpoint_scope(owned.current.route)
  if type(saved.providers) ~= "table" then recover_error("prepared provider versions are unavailable") end
  for name, version in pairs(saved.providers) do
    local removed = changes[name]
    if not required[name] or type(version) ~= "string" or version == "" or active[name] ~= nil
        or type(removed) ~= "table" or removed.old_version ~= version or removed.new_version ~= nil then
      recover_error("provider removal does not match its recorded version: " .. name)
    end
    required[name] = nil
  end
  if next(required) then recover_error("prepared provider identities are incomplete") end
  if type(saved.forces) ~= "table" or type(saved.technologies) ~= "table" then
    recover_error("prepared provider forces or contracts are unavailable")
  end
  for name, terms in pairs(saved.technologies) do
    local maximum = max_levels[name]
    if not maximum or type(terms) ~= "table" or terms.first_level ~= tonumber(name:match("%-(%d+)$"))
        or terms.max_level ~= maximum or type(terms.effects) ~= "table" then
      recover_error("prepared provider research contract differs: " .. name)
    end
    max_levels[name] = nil
  end
  if next(max_levels) then recover_error("prepared provider research contracts are incomplete") end
  return saved
end

local function provider_credit_frame(force, queue_frame)
  local id = recovery.provider_credit_id
  local prototype = native_prototype(id)
  local effect = prototype and prototype.effects and prototype.effects[1]
  if not effect or #prototype.effects ~= 1 or effect.type ~= "worker-robot-storage"
      or effect.modifier ~= 1 or creator(id) ~= MIR or prototype.level ~= 4 or prototype.max_level ~= 4294967295
      or prototype.hidden ~= true or prototype.enabled ~= false or prototype.visible_when_disabled ~= false
      or prototype.ignore_tech_cost_multiplier ~= true or prototype.research_unit_count ~= 1
      or next(prototype.prerequisites or {}) ~= nil then
    recover_error("provider credit prototype changed")
  end
  local frame = snapshot(force, id, queue_frame)
  if frame.researched or frame.saved_progress ~= 0 or frame.occurrences ~= 0
      or frame.enabled and frame.next_level == 4 or frame.visible then
    recover_error("provider credit holder gained unrelated work")
  end
  return frame
end

local function detached_provider_archive_for_force(index, name)
  local archive = storage[REMOVAL_KEY]
  if type(archive) ~= "table" or archive.schema ~= 1 or archive.detached == nil then return nil end
  if type(archive.forces) ~= "table" or type(archive.detached) ~= "table" then
    recover_error("detached provider archive has invalid force records")
  end
  local record, credit = archive.forces[index], archive.detached[index]
  if record == nil and credit == nil then return nil end
  if type(record) ~= "table" or type(name) ~= "string" or name == "" or record.name ~= name or type(credit) ~= "table" then
    recover_error("detached provider archive does not match the affected force identity")
  end
  return archive
end

local function retire_detached_provider_force(archive, index)
  if archive == nil then return end
  if storage[REMOVAL_KEY] ~= archive then recover_error("detached provider archive changed during force retirement") end
  archive.forces[index], archive.detached[index] = nil, nil
end

local function provider_removal_force(saved, force, prior, prepared, source, public, destination, gate, source_prototype)
  local old = saved.forces[force.index]
  local observed_holder = technology_values(source)
  -- Factorio 2.1 can re-enable the completed, retired holder during removal.
  -- Compare its work and remaining flags with the checkpoint as before.
  if target.id == "f210" and retired_holder_reenabled(prepared, source) then observed_holder.enabled = false end
  if type(old) ~= "table" or old.name ~= force.name
      or not equal_plain(old.preserved_holder, observed_holder) or old.gate_paid ~= gate_paid(gate)
      or not pristine_default_frame(destination, recovery.ordinary_default_id) or destination.visible then
    recover_error("surviving MIR holder, force or debit changed after provider removal")
  end
  local canonical = recovery.canonical
  local old_head = old.technologies[canonical]
  if public.next_level ~= old_head.next_level or public.researched
      or public.saved_progress ~= old_head.saved_progress
      or old_head.next_level == 4 and public.count ~= old_head.count
      or old.gate_paid and not old_head.researched then
    recover_error("finite provider first-level state changed during removal")
  end
  if old_head.researched and not equal_plain(saved.technologies[canonical].effects, source_prototype.effects) then
    recover_error("finite provider first-level effect changed during removal")
  end

  local survived, result_queue, results_saved = {}, {}, {}
  for _, name in ipairs(old.queue) do
    if name == canonical or saved.technologies[name] == nil then
      survived[#survived+1] = name
      if name ~= canonical then
        result_queue[#result_queue+1] = name
        results_saved[name] = old.queued_saved[name]
      end
    end
  end
  if not equal_plain(survived, source.queue) then recover_error("provider removal changed the surviving queue") end
  local observed_progress = source.current == old.current and old.current_progress
    or (source.current and old.queued_saved[source.current] or 0)
  if source.current_progress ~= observed_progress then
    recover_error("provider removal changed surviving current research progress")
  end
  for _, name in ipairs(survived) do
    local actual = source.queued_saved[name]
    if actual ~= old.queued_saved[name] and (name ~= source.current or actual ~= 0) then
      recover_error("provider removal changed surviving queued progress: " .. name)
    end
  end

  -- Count each completed level from its own technology and effect vector.
  -- The aggregate force bonus is only a postcondition on those native writes.
  local credits, lost_units, added_units = {}, 0, 0
  for name, terms in pairs(saved.technologies) do
    local old_tech = old.technologies[name]
    local completed = old_tech.next_level - terms.first_level
    if not tick(completed) or completed > terms.max_level - terms.first_level + 1 then
      recover_error("prepared provider completed level is invalid: " .. name)
    end
    if name == canonical and old.gate_paid then completed = completed - 1 end
    if completed > 0 then
      local effect = terms.effects[1]
      if #terms.effects ~= 1 or type(effect) ~= "table"
          or effect.type ~= "worker-robot-storage" or not tick(effect.modifier) then
        recover_error("completed provider effects have no matching native holder: " .. name)
      end
      local units = completed * effect.modifier
      credits[name] = {levels=completed, units=units}
      added_units = added_units + units
      if name ~= canonical then lost_units = lost_units + units end
    end
  end
  local existing = provider_credit_frame(force, source)
  local initial = native_bonus(force)
  if existing.next_level ~= 4 or initial + lost_units ~= old.bonus or not integer(existing.next_level + added_units) then
    recover_error("provider removal changed native cargo outside the recorded levels")
  end
  local current = result_queue[1]
  local queued = {queue=result_queue, queued_saved=results_saved, current=current,
    current_progress=current == source.current and source.current_progress or (current and results_saved[current] or 0)}
  local flags = prior.former_owner_flags
  local enabled = flags and flags.enabled or false
  if flags == nil or source.allowance > 0 then enabled = observed_holder.enabled end
  if source.occurrences > 0 and not enabled then recover_error("prepared MIR work retains a disabled owner") end
  if source.occurrences > 0 or public.occurrences > 0 then
    requeueable(force, {queue=result_queue, occurrences=source.occurrences, enabled=source.enabled}, true, true)
  end
  return {credits=credits, level=existing.next_level+added_units, credit_frame=existing,
    queue=queued, initial_bonus=initial, restored_bonus=old.bonus, enabled=enabled, visible=source.visible}
end

function M.plan_default_owner_transfer(event, route, initializing, context)
  context = context or {}
  if type(initializing) ~= "boolean" or route ~= nil then recover_error("default-only transfer context required") end
  local configuration_new_forces = context.configuration_new_forces
  local has_configuration_new_forces = false
  if configuration_new_forces ~= nil then
    if type(configuration_new_forces) ~= "table" or getmetatable(configuration_new_forces) ~= nil then
      recover_error("configuration-created default force roster is invalid")
    end
    for index, name in pairs(configuration_new_forces) do
      if not integer(index) or type(name) ~= "string" or name == "" then
        recover_error("configuration-created default force roster is invalid")
      end
      has_configuration_new_forces = true
    end
    if has_configuration_new_forces and (context.configuration ~= true or initializing or context.provider_removal
        or context.created_force ~= nil or context.reset_force ~= nil or context.finished_force ~= nil) then
      recover_error("configuration-created default force roster is unavailable for this worker transition")
    end
  end
  local id, state, owned = recovery.ordinary_default_id, checked_state(), owner_record()
  local removal = context.provider_removal and provider_removal_checkpoint(event, state, owned) or nil
  local checkpoint = storage[engine_checkpoint.key]
  local from_preparation_mod = false
  if checkpoint == nil then
    checkpoint = engine_checkpoint.read_legacy_preparation(event, target)
    from_preparation_mod = checkpoint ~= nil
  end
  local prepared_space_age = checkpoint ~= nil and checkpoint.purpose == engine_checkpoint.published_space_age
  local prepared_formula
  if checkpoint ~= nil then
    if initializing or owned or state or removal then recover_error("worker engine checkpoint conflicts with recorded ownership") end
    if prepared_space_age and not from_preparation_mod then
      recover_error("Space Age preparation requires the verified predecessor helper")
    end
    prepared_formula = engine_checkpoint.claim(checkpoint, event, target)
  end
  local prepared = removal ~= nil or not owned and state and state.schema == 2 and state.kind == "prepared"
    and state.phase == "default" and state.current.kind == "default" or false
  if has_configuration_new_forces and (removal ~= nil or checkpoint ~= nil or prepared or owned == nil or owned.schema ~= 3
      or owned and owned.kind ~= "full-default") then
    recover_error("configuration-created default force roster has no historical worker authority")
  end
  if prepared and initializing then recover_error("initial default owner cannot consume prepared history") end
  local source_prototype, prototype, contract, current = default_contract(prepared and state or nil, removal)
  local contract_changed = owned and not recovery.same_terms(owned.contract, contract)
  if owned and owned.schema == 3 and context.configuration
      and (contract_changed or script.active_mods[engine_checkpoint.preparation_mod] ~= nil) then
    local bridge = plan_legacy_paid_bridge(event, state, owned, source_prototype, contract, context)
    if bridge then return bridge end
  end
  local producer = owned and owned.producer
    or prepared_space_age
      and {kind="published473-prepared-space-age", old_version=checkpoint.mir, new_version=script.active_mods[MIR]}
    or checkpoint and not prepared_formula
      and {kind="f110-prepared-default", old_version=checkpoint.mir, new_version=script.active_mods[MIR]}
    or default_origin(event, initializing, state, current, prepared_formula)
  if state and not prepared and (state.schema ~= 2 or state.kind ~= "route" or state.current.kind ~= "default") then
    recover_error("legacy prepared/finite conversion is not implemented")
  end
  if context.configuration and (type(event) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean"
      or type(event.mod_changes) ~= "table" or script.active_mods[MIR] ~= target.distribution_version) then
    recover_error("current default configuration event is unavailable")
  end
  local current_settings = relevant_worker_configuration()
  if prepared_space_age and (not recovery.same_terms(checkpoint.fingerprint, contract)
      or not same_worker_configuration(checked_worker_configuration(checkpoint.settings), current_settings)) then
    recover_error("the prepared Space Age worker terms or startup settings changed")
  end
  if contract_changed then
    if not context.configuration then
      recover_error("default native-owner contract changed")
    elseif automatic_owner_contract_has_invested_work(owned) then
      if owned.settings == nil then
        recover_error("default native-owner has paid work but no recorded relevant startup settings")
      elseif same_worker_configuration(owned.settings, current_settings) then
        recover_error("unrelated startup setting change cannot authorize changing paid worker research")
      elseif event.mod_startup_settings_changed ~= true then
        recover_error("paid worker startup settings differ without a configuration-change authority")
      end
    end
  end
  local owned_edition, owned_order = producer_history.decode_version(owned and owned.producer.new_version)
  if context.configuration and owned_edition == "f200" and target.id == "f210"
      and event.mod_changes.base ~= nil then
    local base, mir = event.mod_changes.base, event.mod_changes[MIR]
    if type(base) ~= "table" or type(base.old_version) ~= "string" or type(base.new_version) ~= "string"
        or base.new_version ~= script.active_mods.base then
      recover_error("owned default has an unsupported engine transition")
    end
    local same_family = base.old_version:match("^2%.1%.%d+$") and base.new_version:match("^2%.1%.%d+$")
    if base.old_version ~= base.new_version and not same_family then
      local _, previous_order = producer_history.decode_version(type(mir) == "table" and mir.old_version)
      if type(mir) ~= "table" or mir.new_version ~= script.active_mods[MIR]
          or not exact_base_hop(event, mir.old_version, true)
          or previous_order == nil or previous_order < owned_order then
        recover_error("owned default has an unsupported engine transition")
      end
    end
  end
  local record = owned and clone(owned) or {schema=3, kind="full-default", owner=id, source=recovery.canonical,
    gate=recovery.head_id, contract=contract, producer=producer, forces={}}
  if contract_changed then record.contract = contract end
  record.settings = current_settings
  if removal then record.kind, record.current = "full-default", nil end
  local legacy_active, legacy_contract = owned and owned.schema == 4, nil
  local legacy_id = legacy_active and owned.legacy.owner
  local legacy_retuned = legacy_active and contract_changed
  if legacy_active then
    local legacy_prototype
    if owned.legacy.kind == "prepared-addon-paid" then
      legacy_contract = owned.legacy.contract
      legacy_prototype = retained_prepared_worker(legacy_contract)
    else
      legacy_prototype, legacy_contract = published517_se_contract(source_prototype)
    end
    if not recovery.same_terms(owned.legacy.contract, legacy_contract) then
      recover_error("published517 SE paid-worker contract changed")
    end
    -- Old work keeps its fixed native holder. Only future price/time may
    -- change here: settlement must still preserve the old earned scalar.
    if legacy_retuned and source_prototype.effects[1].modifier ~= legacy_prototype.effects[1].modifier then
      recover_error("published517 SE paid-worker settlement requires its earned effect")
    end
  end
  local items, seen, seen_configuration_new, moved = {}, {}, {}, false
  local local_force
  if not context.configuration and not initializing then
    for _, key in ipairs{"created_force", "reset_force", "finished_force"} do
      if context[key] ~= nil then
        if local_force or not integer(context[key]) then recover_error("default local event context is invalid") end
        local_force = context[key]
      end
    end
  end
  for _, force in ipairs(forces()) do
    seen[force.index] = true
    local finished = context.finished_force == force.index
    local prior = owned and owned.forces[force.index]
    local configuration_new = configuration_new_forces and configuration_new_forces[force.index]
    if configuration_new ~= nil then
      if configuration_new ~= force.name then
        recover_error("configuration-created default force identity changed")
      end
      seen_configuration_new[force.index] = true
    end
    if legacy_active and prior and prior.phase == "legacy-completion-pending" then
      -- A local event on another force cannot settle or rewrite this native
      -- callback frame. Retain its exact authenticated debt/rights until the
      -- completion observer; affected-force and configuration work still wait.
      if not integer(local_force) or local_force == force.index then
        recover_error("published517 SE paid-worker completion is awaiting its bounded native observation")
      end
      items[#items + 1] = {force=force, phase=prior.phase, action="pending-unchanged", pending_record=clone(prior)}
    else
      local source = default_frame(force, prepared and recovery.id or recovery.canonical, finished)
      local restored = checkpoint and engine_checkpoint.restore_frame(checkpoint, force, source, equal_plain,
        context.worker_checkpoint_bonus, recipe_checkpoint and recipe_checkpoint.plan)
      local public = prepared and default_frame(force, recovery.canonical, finished, source) or source
      local destination = default_frame(force, id, finished, source)
      local settle_gate = owned ~= nil and context.configuration == true
        or finished and context.ordinary_completion == true and prior and prior.phase == "owned"
          and destination.next_level > 5
      local gate = gate_frame(force, source, settle_gate)
      -- A configuration-created force did not emit MIR's ordinary creation
      -- callback.  It still has no saved owner row, but only the generic
      -- prepared-roster reader may nominate its exact live identity. Reuse
      -- the established pristine new-force path; a force which already has
      -- an event-created owner row remains an ordinary validation, never a
      -- reset of its earned or queued work.
      local refresh = context.created_force == force.index or context.reset_force == force.index
        or configuration_new ~= nil and prior == nil
      -- A scenario can grant both authored aliases before MIR initializes.
      -- on_init also runs on first install in an existing game. Require the
      -- observed map-start tick for an automatic debit of the mirrored level.
      local mirrored_first = initializing and not owned and not refresh and game.tick == 0
        and source.next_level == 5 and destination.next_level == 5 and source.count == destination.count
        and not source.researched and not destination.researched and not gate_paid(gate)
        and source.enabled and source_prototype.enabled and destination.enabled and prototype.enabled
        and source.visible == source_prototype.visible_when_disabled and destination.visible == prototype.visible_when_disabled
        and not default_owner_frame_has_unsettled_work(source, recovery.canonical)
        and not default_owner_frame_has_unsettled_work(destination, id)
      if context.created_force == force.index and prior then recover_error("new default force already has history") end
      local action, next_force = "validate", prior and clone(prior) or nil
      -- Stock research-all also grants the retired, prototype-enabled public
      -- alias, even after our nested first-credit writes. Only a scripted
      -- one-level surplus over the authenticated owner/debit pair is ours to
      -- retire. This also tolerates the public alias being awarded first.
      local paid = destination.next_level >= 5
      local duplicate_public = context.scripted_public_grant == true and finished and prior
        and prior.phase == "owned" and prior.retired_flags.disabled_by_mir
        and source.next_level == (paid and 6 or 5) and public_work_empty(source)
        and gate_paid(gate) == paid
      -- Configuration can re-enable a retired public row before or after the
      -- first level is paid. Require MIR's saved retirement right. The pair
      -- check below still verifies the debit and absence of public work.
      local settle_source = context.configuration == true and prior and prior.phase == "owned"
        and prior.retired_flags.disabled_by_mir and source.enabled or false
      local legacy = legacy_active and default_frame(force, legacy_id, finished, source) or nil
      if legacy_retuned and (not prior or prior.phase ~= "legacy")
          and default_owner_frame_has_invested_work(destination, id) then
        recover_error("published517 SE future contract cannot replace invested current worker work")
      end
      if legacy_active and prior and prior.phase == "legacy" then
        if refresh then
          -- A force reset intentionally discards that force's native progress.
          -- It may therefore resume ordinary current-contract ownership only
          -- after the old holder itself proves empty.  Do not call an observed
          -- reset permission to erase historical paid work that survived it.
          if not pristine_default_frame(legacy, legacy_id) or legacy.visible then
            recover_error("published517 SE paid-worker reset retained historical work")
          end
        elseif not legacy_paid_pair(source, destination, gate, legacy) then
          recover_error("published517 SE paid-worker active frame differs")
        else
          action = "legacy-validate"
        end
      end
      local departure
      if removal then
        if not prior then recover_error("retired default force has no preparation authority") end
        departure = provider_removal_force(removal, force, prior, state.forces[force.index], source, public,
          destination, gate, source_prototype)
        action, moved = "transfer", true
        next_force = {phase="owned", retired_flags={enabled=public.enabled, visible=public.visible,
          disabled_by_mir=public.enabled, visibility_hidden_by_mir=false}}
      elseif action == "legacy-validate" then
        -- The historical holder, rather than the current full pair, carries
        -- this force's authenticated paid work until its ordinary completion.
      elseif not prior or refresh then
        if owned and not refresh then recover_error("default force history is missing") end
        -- Another configuration hook can disable both aliases before the
        -- new owner is recorded. The transfer retains that restriction.
        local preserve_disabled = context.configuration == true and not initializing and not refresh
          and not public.enabled and not destination.enabled
        if not mirrored_first and (destination.next_level ~= 4 or destination.researched or destination.saved_progress ~= 0
            or destination.occurrences ~= 0 or (destination.enabled ~= prototype.enabled and not preserve_disabled)
            or destination.visible ~= prototype.visible_when_disabled or gate_paid(gate)) then
          recover_error("full default owner/debit is not pristine")
        end
        if not mirrored_first and (initializing or refresh) and (source.next_level ~= 4 or source.researched
            or source.saved_progress ~= 0 or source.occurrences ~= 0) then
          recover_error("first initialization/new force cannot adopt existing default work")
        end
        local uninvested_required = UNINVESTED_DEFAULT_PRODUCERS[producer.kind]
        if not owned and uninvested_required
            and (source.next_level ~= 4 or source.researched or source.saved_progress ~= 0
              or source.occurrences ~= 0 or source.current == recovery.canonical) then
          recover_error(uninvested_required)
        end
        if not owned and (producer.kind == "older-mir501-empty-default" or producer.kind == "published473-idle-default") then
          if source.saved_progress ~= 0 or source.occurrences ~= 0 or source.current == recovery.canonical then
            recover_error("older default source has unfinished native worker work")
          end
          if source.next_level ~= 4 or source.researched then
            recover_error(producer.kind == "published473-idle-default"
              and "published473 empty-worker source has earned worker levels"
              or "older MIR501 source requires every native worker4 to be empty")
          end
        end
        local work = restored or source
        if work.occurrences > 0 then requeueable(force, work, true, true) end
        if work.occurrences > 0 and not public.enabled then recover_error("disabled prepared public owner cannot accept queued work") end
        action = mirrored_first and "reconcile-public" or "transfer"
        moved = moved or action == "transfer"
        next_force = {phase="owned", retired_flags={enabled=public.enabled, visible=public.visible,
          disabled_by_mir=public.enabled, visibility_hidden_by_mir=false}}
      elseif not full_pair(source, destination, gate, settle_source) then
        if duplicate_public then
          action = "reconcile-public"
        elseif finished and not context.scripted_public_grant and source.next_level == 4 and not source.researched and not source.enabled
            and public_work_empty(source) and not gate_paid(gate)
            and destination.next_level >= 5 then
          action = "reconcile-public"
        else recover_error("full default native owner/first-level debit changed") end
      end
      if action == "validate" and (gate.enabled or settle_source) then action = "settle-flags" end
      record.forces[force.index] = next_force
      local initial_bonus = departure and departure.initial_bonus or native_bonus(force)
      local target_enabled, target_visible = public.enabled, public.visible
      if departure then target_enabled, target_visible = departure.enabled, departure.visible end
      -- The saved retirement right describes the original public provider,
      -- not the current presentation after cap/lifecycle policy. The live
      -- ordinary owner is the current family's visibility authority.
      if duplicate_public then target_visible = destination.visible end
      items[#items + 1] = {force=force, source=source, public=public, destination=destination, gate=gate, gate_paid=gate_paid(gate),
        gate_enabled=gate.enabled, settle_source=settle_source, initial_bonus=initial_bonus,
        bonus=departure and departure.restored_bonus or initial_bonus - ((mirrored_first or duplicate_public) and source_prototype.effects[1].modifier or 0),
        phase=next_force and next_force.phase or "owned", legacy=legacy, departure=departure, restored=restored,
        moved=action == "transfer", action=action, target_enabled=target_enabled, target_visible=target_visible}
    end
  end
  if local_force and not seen[local_force] then recover_error("default local event force is unavailable") end
  if configuration_new_forces then
    for index in pairs(configuration_new_forces) do
      if not seen_configuration_new[index] then
        recover_error("configuration-created default force is unavailable")
      end
    end
  end
  if #items == 0 then recover_error("default transfer requires native force frames") end
  if owned then
    for index in pairs(owned.forces) do
      if not seen[index] then
        if not removal then recover_error("stale default owner force record") end
        -- The removal checkpoint covers the live roster. A destroyed force
        -- can leave retired flags behind, but has no native work to restore.
        record.forces[index] = nil
      end
    end
  end
  if removal then
    for index in pairs(removal.forces) do if not seen[index] then recover_error("prepared removal has a stale force") end end
  end
  if checkpoint then
    for index in pairs(checkpoint.forces) do if not seen[index] then recover_error("worker engine checkpoint has a stale force") end end
  end
  local changed = not owned or not equal_plain(record, owned)
  for _, item in ipairs(items) do
    if item.action ~= "validate" and item.action ~= "legacy-validate" and item.action ~= "pending-unchanged" then changed = true end
  end
  return {kind="default-native-owner-transfer", event=clone(event), context=clone(context), initializing=initializing,
    prior_state=state, prior_owner=owned, contract=contract, cap=selected_cap, enabled=selected_enabled, items=items,
    prepared_default=prepared, prepared_snapshot=prepared and clone(state) or nil,
    removal=removal, removal_snapshot=removal and clone(removal) or nil,
    checkpoint=checkpoint, from_preparation_mod=from_preparation_mod,
    checkpoint_snapshot=checkpoint and clone(checkpoint) or nil,
    already_owned=owned ~= nil and not moved, changed=changed, record=record}
end

local function require_current_engine_checkpoint(plan, force_index)
  local message = "worker engine checkpoint changed during native transfer"
  local current = storage[engine_checkpoint.key]
  if plan.from_preparation_mod then
    if current ~= nil then recover_error("worker preparation conflicts with a saved engine checkpoint") end
    current = engine_checkpoint.read_legacy_preparation(plan.event, target)
  elseif current ~= plan.checkpoint then
    recover_error(message)
  end
  if not same_saved_force_scope(current, plan.checkpoint_snapshot, force_index) then recover_error(message) end
end

local function require_current_prepared_quota(plan, force_index)
  local current = storage[KEY]
  if current ~= plan.prior_state or not same_saved_force_scope(current, plan.prepared_snapshot, force_index) then
    recover_error("prepared quota changed during native transfer; reload the original copy")
  end
end

function M.apply_default_owner_transfer(plan)
  if type(plan) ~= "table" or plan.kind ~= "default-native-owner-transfer" then recover_error("invalid default transfer plan") end
  local fresh = M.plan_default_owner_transfer(plan.event, nil, plan.initializing, plan.context)
  -- Seal the raw config flag even when the new read would otherwise be a
  -- no-op. A changed true/false sample must never bypass stale-plan checks.
  for index, item in ipairs(fresh.items) do
    local old = plan.items[index]
    if not old or old.gate_enabled ~= item.gate_enabled then recover_error("head debit flag changed after default preflight") end
    if old.action == "settle-flags" and old.source.enabled ~= item.source.enabled then
      recover_error("retired public worker flag changed after default preflight")
    end
  end
  if not fresh.changed then reconnect_default(fresh.record); return false end
  if plan.prior_state ~= fresh.prior_state or plan.prior_owner ~= fresh.prior_owner or plan.contract ~= fresh.contract
      or plan.prepared_default ~= fresh.prepared_default or plan.removal ~= fresh.removal
      or not equal_plain(plan.removal_snapshot, fresh.removal_snapshot)
      or plan.from_preparation_mod ~= fresh.from_preparation_mod
      or not fresh.from_preparation_mod and plan.checkpoint ~= fresh.checkpoint
      or not equal_plain(plan.checkpoint_snapshot, fresh.checkpoint_snapshot)
      or not equal_plain(plan.prepared_snapshot, fresh.prepared_snapshot)
      or plan.cap ~= fresh.cap or plan.enabled ~= fresh.enabled or #plan.items ~= #fresh.items
      or not equal_plain(plan.record, fresh.record) then recover_error("stale default transfer plan") end
  for index, item in ipairs(fresh.items) do
    local old = plan.items[index]
    if item.action == "pending-unchanged" then
      if old.force ~= item.force or old.action ~= item.action or not equal_plain(old.pending_record, item.pending_record) then
        recover_error("pending completion changed after default preflight")
      end
    elseif old.force.index ~= item.force.index or old.action ~= item.action or old.gate_paid ~= item.gate_paid
        or old.gate_enabled ~= item.gate_enabled
        or old.settle_source ~= item.settle_source
        or old.bonus ~= item.bonus or not equal_plain(frame_values(old.source), frame_values(item.source))
        or not equal_plain(frame_values(old.public), frame_values(item.public))
        or not equal_plain(frame_values(old.destination), frame_values(item.destination))
        or not equal_plain(old.restored and frame_values(old.restored), item.restored and frame_values(item.restored))
        or old.phase ~= item.phase or not equal_plain(old.legacy and frame_values(old.legacy), item.legacy and frame_values(item.legacy)) then
      recover_error("native work changed after default preflight")
    end
    if item.departure then
      local prior = old.departure
      if not prior or prior.level ~= item.departure.level or prior.enabled ~= item.departure.enabled
          or prior.visible ~= item.departure.visible or not equal_plain(prior.queue, item.departure.queue)
          or not equal_plain(prior.credits, item.departure.credits)
          or not equal_plain(frame_values(prior.credit_frame), frame_values(item.departure.credit_frame)) then
        recover_error("provider departure plan changed after preflight")
      end
    end
  end
  local id = recovery.ordinary_default_id
  local applied = false
  for _, item in ipairs(fresh.items) do
    if item.action == "transfer" or item.action == "reconcile-public" or item.action == "settle-flags" then
      if applied then
        if fresh.checkpoint then require_current_engine_checkpoint(fresh, item.force.index) end
        if fresh.prepared_default then require_current_prepared_quota(fresh, item.force.index) end
        require_current_transfer(fresh, item, fresh.context.finished_force == item.force.index,
          item.gate_enabled or fresh.prior_owner ~= nil and fresh.context.configuration == true,
          item.source, item.destination, item.public ~= item.source and item.public, item.legacy)
      end
      local departure = item.departure
      if departure and (storage[REMOVAL_KEY] ~= fresh.removal or not equal_plain(fresh.removal, fresh.removal_snapshot)
          or not equal_plain(frame_values(provider_credit_frame(item.force)), frame_values(departure.credit_frame))) then
        recover_error("provider credit changed before native transfer")
      end
      local previous = default_mutating_force
      default_mutating_force = item.force.index
      local ok, message = pcall(function()
        local frame, holder, canonical, gate = item.restored or item.source, item.destination.technology, item.public.technology, item.gate
        if item.action == "transfer" then
          if holder.level ~= frame.next_level or holder.researched then holder.level = frame.next_level end
          holder.enabled, holder.visible_when_disabled = item.target_enabled, item.target_visible
          local public_level = frame.next_level >= 5 and 5 or 4
          if canonical.level ~= public_level or canonical.researched then canonical.level = public_level end
          canonical.enabled, canonical.visible_when_disabled = false, item.target_visible
          set_gate_paid(gate, frame.next_level >= 5)
          if fresh.prepared_default then
            frame.technology.level = 4
            frame.technology.enabled, frame.technology.visible_when_disabled = false, false
            frame.technology.saved_progress = 0
          end
          canonical.saved_progress, holder.saved_progress = 0, frame.saved_progress
          if frame.occurrences > 0 or departure and item.public.occurrences > 0 then
            local source_id = fresh.prepared_default and recovery.id or recovery.canonical
            assign_queue(item.force, departure and departure.queue or frame, nil, source_id, id)
          end
          if departure then
            local credit = departure.credit_frame.technology
            if credit.level ~= departure.level then credit.level = departure.level end
            credit.enabled, credit.visible_when_disabled = false, false
          end
          canonical.saved_progress, holder.saved_progress = 0, frame.saved_progress
          if fresh.prepared_default then frame.technology.saved_progress = 0 end
          if frame.current == (fresh.prepared_default and recovery.id or recovery.canonical) then item.force.research_progress = frame.current_progress end
          if not frame.researched and holder.research_unit_count ~= frame.count then recover_error("native full default work price differs") end
        elseif item.action == "reconcile-public" then
          -- The ordinary owner alone earns this credit. Mirror its first
          -- level (or retire an extra scripted alias award) without changing
          -- its queue or progress, including a nil-current/queued remainder.
          local paid = item.destination.next_level >= 5
          local level = paid and 5 or 4
          if canonical.level ~= level or canonical.researched then canonical.level = level end
          canonical.enabled, canonical.visible_when_disabled = false, item.target_visible
          set_gate_paid(gate, paid)
        elseif item.action == "settle-flags" then
          if item.settle_source then canonical.enabled = false end
          if item.gate_enabled then gate.enabled = false end
        end
      end)
      default_mutating_force = previous
      if not ok then error(message, 0) end
      applied = true
    end
  end
  for _, item in ipairs(fresh.items) do
    if item.action == "pending-unchanged" then
      if storage[OWNER_KEY] ~= fresh.prior_owner
          or not equal_plain(item.pending_record, fresh.prior_owner.forces[item.force.index]) then
        recover_error("pending completion changed during default mutation; reload the original copy")
      end
    else
      local finished = fresh.context.finished_force == item.force.index
      local actual_source = default_frame(item.force, recovery.canonical, finished)
      local actual_owner, gate = default_frame(item.force, id, finished, actual_source), gate_frame(item.force, actual_source)
      if (item.action ~= "legacy-validate" and not full_pair(actual_source, actual_owner, gate))
          or native_bonus(item.force) ~= item.bonus
          or actual_source.visible ~= item.target_visible then
        recover_error("native full default contribution/first-level state was not preserved; reload the original copy")
      end
      if item.action == "transfer" then
        local expected = frame_values(item.restored or item.source, item.departure and item.departure.queue)
        if item.departure then
          local credit = provider_credit_frame(item.force, actual_source)
          if credit.next_level ~= item.departure.level or credit.enabled then
            recover_error("provider removal did not retain the native credit carrier")
          end
        end
        local source_id = fresh.prepared_default and recovery.id or recovery.canonical
        expected.researched = false
        expected.enabled, expected.visible = item.target_enabled, item.target_visible
        replace_queue_identity(expected, source_id, id)
        if item.source.researched then expected.count = actual_owner.count end
        if not equal_plain(expected, frame_values(actual_owner)) or actual_source.visible ~= item.target_visible then
          recover_error("native full default transfer did not preserve the exact frame; reload the original copy")
        end
      elseif item.action == "legacy-validate" then
        local actual_legacy = default_frame(item.force, fresh.record.legacy.owner, finished, actual_source)
        if not legacy_paid_pair(actual_source, actual_owner, gate, actual_legacy)
            or not equal_plain(frame_values(item.legacy), frame_values(actual_legacy)) then
          recover_error("validated published517 SE paid worker changed")
        end
      elseif not equal_plain(frame_values(item.destination), frame_values(actual_owner)) then
        recover_error("native full default owner work changed during first-level credit")
      elseif item.action == "validate" or item.action == "settle-flags" then
        local expected = frame_values(item.source)
        if item.settle_source then expected.enabled = false end
        if not equal_plain(expected, frame_values(actual_source)) then
          recover_error("validated native public first-level state changed")
        end
      end
    end
  end
  if fresh.prepared_default then
    require_current_prepared_quota(fresh)
    empty_private()
  end
  if storage[OWNER_KEY] ~= fresh.prior_owner or storage[KEY] ~= fresh.prior_state then
    recover_error("default ownership changed during native mutation; reload the original copy")
  end
  if fresh.removal then
    if storage[REMOVAL_KEY] ~= fresh.removal or not equal_plain(fresh.removal, fresh.removal_snapshot) then
      recover_error("provider research record changed during native transfer")
    end
    local archived = clone(fresh.removal)
    local credits = {}
    for _, item in ipairs(fresh.items) do credits[item.force.index] = item.departure.credits end
    archived.detached = credits
    storage[REMOVAL_KEY] = archived
    game.tick_paused = archived.was_paused
  end
  if fresh.checkpoint then
    require_current_engine_checkpoint(fresh)
    if not fresh.from_preparation_mod then storage[engine_checkpoint.key] = nil end
    game.tick_paused = fresh.checkpoint.was_paused
  end
  storage[OWNER_KEY] = fresh.record
  if fresh.prepared_default then storage[KEY] = nil; reconnect(nil) end
  reconnect_default(fresh.record)
  return true
end

-- One native transfer delegates to the existing prepared quota engine.
-- These are ephemeral issued-plan identities, not saved work or a second ledger.
local provider_plans = setmetatable({}, {__mode="k"})

local function finite_provider_contract(route)
  local current = fact(route)
  if not current or current.kind ~= "finite" or route.finite[1].max_level ~= 4 then
    recover_error("full default handover requires an admitted finite public4", route)
  end
  for _, stage in ipairs(route.finite) do
    local prototype = native_prototype(stage.name)
    local first = tonumber(stage.name:match("%-(%d+)$"))
    if not prototype or prototype.level ~= first or prototype.max_level ~= stage.max_level
        or creator(stage.name) ~= stage.provider then recover_error("finite provider prototype custody changed", route) end
  end
  local endpoint = native_prototype(route.technology)
  if not endpoint or endpoint.level ~= route.level or endpoint.max_level ~= 4294967295
      or creator(route.technology) ~= (route.owned and MIR or route.provider) then
    recover_error("finite continuation prototype custody changed", route)
  end
  local public, owner = native_prototype(recovery.canonical), native_prototype(recovery.ordinary_default_id)
  if not owner or creator(recovery.ordinary_default_id) ~= MIR then recover_error("full default owner custody changed", route) end
  local contract = recovery.fingerprint(owner)
  local private = native_prototype(recovery.id)
  if not recovery.same_terms(private_contract(), contract) or private.hidden ~= true or private.enabled ~= false
      or private.visible_when_disabled ~= false then recover_error("full default/private contracts or private flags differ", route) end
  -- Validate the complete new public contract without treating it as the old
  -- cost basis. Only its single worker scalar sets the cancelling head debit.
  local public_view = {level=4, max_level=4294967295, effects=public.effects, prerequisites=public.prerequisites,
    research_unit_count_formula=public.research_unit_count_formula, research_unit_count=public.research_unit_count,
    research_unit_energy=public.research_unit_energy, research_unit_ingredients=public.research_unit_ingredients,
    ignore_tech_cost_multiplier=public.ignore_tech_cost_multiplier}
  recovery.fingerprint(public_view)
  head_gate_contract({effects=public.effects, research_unit_ingredients=owner.research_unit_ingredients,
    ignore_tech_cost_multiplier=owner.ignore_tech_cost_multiplier})
  return current, contract, public
end

local function provider_addition(event, route, owned)
  if type(event) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean" or type(event.mod_changes) ~= "table"
      or script.active_mods[MIR] ~= target.distribution_version then
    local details = type(event) == "table" and event or {}
    recover_error("full default handover requires a boolean startup event and exact package; startup_type="
      .. type(details.mod_startup_settings_changed) .. " expected_mir=" .. target.distribution_version,
      route, details, checked_state(), fact(route))
  end
  local mir = event.mod_changes[MIR]
  local previous_edition, previous_order = producer_history.decode_version(type(mir) == "table" and mir.old_version)
  local _, producer_order = producer_history.decode_version(owned.producer.new_version)
  local _, current_order = producer_history.decode_version(target.distribution_version)
  -- The producer is immutable origin evidence, including across the admitted
  -- engine hop. The event names the immediately preceding installed package.
  -- Current native ownership survives intervening updates; the event must still
  -- stay in this edition and cannot predate its origin or downgrade a later patch.
  if mir ~= nil and (previous_edition ~= target.id or previous_order < producer_order
      or previous_order > current_order
      or mir.new_version ~= script.active_mods[MIR]) then
    recover_error("full default handover package event is inconsistent", route)
  end
  for _, stage in ipairs(route.finite) do
    local change = event.mod_changes[stage.provider]
    if type(change) ~= "table" or change.old_version ~= nil or change.new_version ~= script.active_mods[stage.provider]
        or type(change.new_version) ~= "string" then recover_error("finite provider must be a proved new addition", route) end
  end
  for name, change in pairs(event.mod_changes) do
    if name ~= MIR and (type(change) ~= "table" or type(change.new_version) ~= "string"
        or change.new_version ~= script.active_mods[name] or change.old_version ~= nil and change.old_version ~= change.new_version) then
      recover_error("provider handover cannot combine removal or existing-mod updates", route)
    end
  end
end

-- A finite provider cannot take over a holder which still carries the exact
-- published Base-five obligation: the provider/private holder has the current
-- contract, not that historical price. Once every force has completed or
-- deliberately cleared that old work, validate the still-emitted historical
-- row is pristine and retire only the legacy record schema before handover.
local function require_settled_legacy_owner(owned)
  if owned.schema ~= 4 then return end
  local id = owned.legacy.owner
  local holder = native_prototype(id)
  if not holder or creator(id) ~= MIR or holder.name ~= id
      or holder.hidden ~= true or holder.enabled ~= false or holder.visible_when_disabled ~= false
      or not recovery.same_terms(recovery.fingerprint(holder), owned.legacy.contract) then
    recover_error("published517 SE historical holder changed before provider handover")
  end
  for _, force in ipairs(forces()) do
    local prior = owned.forces[force.index]
    if not prior or prior.phase ~= "owned" then
      recover_error("published517 SE paid work must settle before provider handover")
    end
    local frame = snapshot(force, id)
    if not pristine_default_frame(frame, id) or frame.visible then
      recover_error("published517 SE historical holder has outstanding work before provider handover")
    end
  end
end

local function provider_research_contract(name)
  local prototype = native_prototype(name)
  if type(prototype.effects) ~= "table" or type(prototype.research_unit_ingredients) ~= "table"
      or type(prototype.research_unit_energy) ~= "number" or prototype.research_unit_energy <= 0 then
    recover_error("provider research contract is unavailable: " .. name)
  end
  local prerequisites = {}
  for key, value in pairs(prototype.prerequisites or {}) do
    prerequisites[#prerequisites+1] = type(key) == "string" and key or value.name
  end
  table.sort(prerequisites)
  return {first_level=prototype.level, max_level=prototype.max_level, effects=clone(prototype.effects),
    inputs=clone(prototype.research_unit_ingredients), unit_energy=prototype.research_unit_energy,
    count=prototype.research_unit_count, formula=prototype.research_unit_count_formula,
    ignore_tech_cost_multiplier=prototype.ignore_tech_cost_multiplier, prerequisites=prerequisites}
end

local function provider_research_matches(name, saved)
  local current = provider_research_contract(name)
  if equal_plain(current, saved) then return true end
  if type(saved) ~= "table" or not science_ingredients.observe(saved.inputs, true)
      or not science_ingredients.observe(current.inputs, true) or #saved.inputs ~= #current.inputs then return false end
  local by_name = {}
  for _, row in ipairs(saved.inputs) do by_name[row.name] = row end
  for _, row in ipairs(current.inputs) do
    if not equal_plain(row, by_name[row.name]) then return false end
  end
  current.inputs = saved.inputs
  return equal_plain(current, saved)
end

local function provider_return_checkpoint(event, route, contract)
  local saved = storage[REMOVAL_KEY]
  if saved == nil then return nil end
  if type(saved) ~= "table" or saved.schema ~= 1 or type(saved.detached) ~= "table"
      or type(saved.forces) ~= "table" or type(saved.technologies) ~= "table"
      or type(saved.providers) ~= "table" or not equal_plain(saved.route, copy(route))
      or not recovery.same_terms(saved.contract, contract)
      or not same_worker_configuration(checked_worker_configuration(saved.settings), relevant_worker_configuration()) then
    recover_error("returning provider does not match the archived worker route and settings", route)
  end
  local names, providers, max_levels = provider_checkpoint_scope(route)
  for name, version in pairs(saved.providers) do
    local change = event.mod_changes[name]
    if not providers[name] or type(version) ~= "string" or script.active_mods[name] ~= version
        or type(change) ~= "table" or change.old_version ~= nil or change.new_version ~= version then
      recover_error("returning provider version differs from the archive: " .. name, route)
    end
    providers[name] = nil
  end
  if next(providers) then recover_error("returning provider archive is incomplete", route) end
  for _, name in ipairs(names) do
    if not provider_research_matches(name, saved.technologies[name]) then
      recover_error("returning provider research contract changed: " .. name, route)
    end
  end
  for name in pairs(saved.technologies) do
    if not max_levels[name] then recover_error("returning provider archive contains an unknown technology: " .. name) end
  end
  return saved, names
end

local function provider_return_force(saved, names, force, frame, public)
  local old = saved.forces[force.index]
  local credit = provider_credit_frame(force, frame)
  if old == nil then
    if credit.next_level ~= 4 or saved.detached[force.index] ~= nil then
      recover_error("native provider credit has no archived force")
    end
    return nil
  end
  local credits = saved.detached[force.index]
  if type(old) ~= "table" or old.name ~= force.name or type(credits) ~= "table"
      or type(old.technologies) ~= "table" or type(old.gate_paid) ~= "boolean"
      or type(old.preserved_holder) ~= "table" or frame.next_level < old.preserved_holder.next_level then
    recover_error("returning provider force or ordinary worker history changed")
  end
  local level, incoming = 4, {}
  for _, name in ipairs(names) do
    local terms, row = saved.technologies[name], old.technologies[name]
    local current = name == recovery.canonical and public or snapshot(force, name, frame)
    incoming[name] = technology_values(current)
    if type(row) ~= "table" or not integer(row.next_level) or row.next_level < terms.first_level
        or row.next_level > terms.max_level + 1 or type(row.researched) ~= "boolean" or type(row.enabled) ~= "boolean"
        or type(row.visible) ~= "boolean" or not progress(row.saved_progress) then
      recover_error("archived provider research state is invalid: " .. name)
    end
    if name ~= recovery.canonical then
      local prototype = native_prototype(name)
      if current.next_level ~= terms.first_level or current.researched or current.occurrences ~= 0 or current.saved_progress ~= 0
          or current.enabled ~= prototype.enabled or current.visible ~= prototype.visible_when_disabled then
        recover_error("returning provider native research already has work or changed flags: " .. name)
      end
    end
    local earned = row.next_level - terms.first_level
    if name == recovery.canonical and old.gate_paid then
      if not row.researched or frame.next_level < 5 then recover_error("archived first-level debit lost its ordinary credit") end
      earned = earned - 1
    end
    local issued = credits[name]
    if earned > 0 then
      local effect = terms.effects[1]
      if not issued or issued.levels ~= earned or #terms.effects ~= 1 or effect.type ~= "worker-robot-storage"
          or not tick(effect.modifier) or issued.units ~= earned * effect.modifier then
        recover_error("archived provider credit does not match completed native levels: " .. name)
      end
      level = level + issued.units
    elseif issued ~= nil then recover_error("archived provider credit has no completed native level: " .. name) end
  end
  if credit.next_level ~= level then recover_error("native provider credit differs from the archived levels") end

  local queue, progress_by_name = provider_queue.merge(
    frame, old, recovery.id, recovery.ordinary_default_id)
  local rows = {}
  for _, name in ipairs(names) do
    local row = clone(old.technologies[name])
    row.saved_progress = progress_by_name[name]
    rows[name] = row
  end
  local deferred, problem = provider_queue.return_deferrals(force.technologies, queue, rows)
  if not deferred then recover_error(problem) end
  local pending
  if next(deferred) then
    pending = {name=force.name, queue={}, technologies={}}
    for index, name in ipairs(queue.queue) do
      pending.queue[index] = name == recovery.ordinary_default_id and recovery.id or name
    end
    for name in pairs(deferred) do
      local row = rows[name]
      if queue.current == name then row.saved_progress = queue.current_progress end
      pending.technologies[name] = clone(row)
      row.enabled = false
    end
    queue = provider_queue.without_waiting(queue, frame, deferred)
  end
  -- A restored provider promoted to the head has only active progress.
  if rows[queue.current] then
    rows[queue.current].saved_progress, queue.queued_saved[queue.current] = 0, 0
  end
  local holder_saved = frame.saved_progress
  if frame.current == recovery.ordinary_default_id and queue.current ~= frame.current then
    holder_saved = frame.current_progress
  end
  return {rows=rows, incoming=incoming, queue=queue, pending=pending, credit=technology_values(credit),
    gate_paid=old.gate_paid, holder_saved=holder_saved}
end

local function plan_provider_handover(event, route)
  local owned, state = owner_record(), checked_state()
  if not owned or owned.kind ~= "full-default" or state ~= nil and (state.schema ~= 2 or state.kind ~= "route"
      or state.current.kind ~= "default") then recover_error("finite handover has no full default authority", route) end
  local current, contract, public_prototype = finite_provider_contract(route)
  if not recovery.same_terms(contract, owned.contract) then recover_error("native full default contract changed before provider handover", route) end
  provider_addition(event, route, owned)
  local archive, returning_names = provider_return_checkpoint(event, route, contract)
  empty_private()
  require_settled_legacy_owner(owned)
  local record = clone(owned)
  if record.schema == 4 then record.schema, record.legacy = 3, nil end
  record.kind, record.current = "provider-retired", clone(current)
  local prepared = {schema=2, kind="prepared", phase="provider", current=clone(current), contract=contract,
    cap=selected_cap, family_enabled=selected_enabled, forces={}}
  local items, seen = {}, {}
  for _, force in ipairs(forces()) do
    local prior = owned.forces[force.index]
    if not prior then recover_error("provider handover force authority is missing", route) end
    seen[force.index] = true
    local frame = snapshot(force, recovery.ordinary_default_id)
    local destination = snapshot(force, recovery.id, frame)
    local public, gate = snapshot(force, recovery.canonical, frame), gate_frame(force, frame, true)
    local paid = frame.next_level >= 5
    if public.next_level ~= (paid and 5 or 4) or public.researched ~= paid or public.saved_progress ~= 0
        or public.occurrences ~= 0 or public.current == recovery.canonical or gate_paid(gate) ~= paid then
      recover_error("finite public first/debit does not match proved owner first level", route)
    end
    if destination.next_level ~= 4 or destination.researched or destination.saved_progress ~= 0
        or destination.occurrences ~= 0 or destination.enabled or destination.visible then
      recover_error("legacy private destination is not pristine", route)
    end
    if frame.occurrences > 0 then requeueable(force, frame, true, true) end
    local allowance = frame.allowance
    -- New provider settings may set the event flag without changing T4's saved
    -- contract. Admit only actual pending work allowed by the current policy.
    local limit = frame.next_level + allowance - 1
    if allowance > 0 and (not selected_enabled or selected_cap > 0 and limit > selected_cap) then
      recover_error("pending default worker work exceeds the current enabled/cap policy; force=" .. force.index
        .. " enabled=" .. tostring(selected_enabled) .. " cap=" .. selected_cap .. " limit=" .. limit,
        route, event, state, current)
    end
    local flags = prior.retired_flags
    local release = flags.disabled_by_mir and not public.enabled and public_prototype.enabled == true
    prepared.forces[force.index] = {next_level=frame.next_level, limit=limit,
      pending=allowance>0, enabled=allowance>0 and frame.enabled or false, visible=frame.visible}
    local authority = record.forces[force.index]
    authority.phase = "retired"
    authority.former_owner_flags = {enabled=frame.enabled, visible=frame.visible}
    local returning = archive and provider_return_force(archive, returning_names, force, frame, public) or nil
    items[#items+1] = {force=force, source=frame, destination=destination, public=public, gate_paid=gate_paid(gate), gate_enabled=gate.enabled,
      release_public=release, bonus=native_bonus(force), phase="retired", moved=true, returning=returning}
  end
  for index in pairs(owned.forces) do if not seen[index] then recover_error("stale provider handover force history", route) end end
  if #items == 0 then recover_error("provider handover requires native forces", route) end
  if archive then
    -- Earlier merges removed the source from the native owner roster and
    -- left its provider archive behind. The complete live roster above must
    -- corroborate the owner roster. Retire only paired, unique identities
    -- absent by both index and name, with no work moved to another force.
    local destroyed_names = {}
    for index, old in pairs(archive.forces) do
      if not seen[index] then
        local name = type(old) == "table" and old.name
        if not integer(index) or type(name) ~= "string" or name == "" or game.forces[name]
            or destroyed_names[name] or type(archive.detached[index]) ~= "table" then
          recover_error("archived provider force is unavailable or has ambiguous ownership")
        end
        destroyed_names[name] = true
      end
    end
    for index in pairs(archive.detached) do if archive.forces[index] == nil then recover_error("archived provider force credit is unmatched") end end
  end
  return {kind="default-native-provider-handover", event=clone(event), route=copy(route), current=current,
    prior_owner=owned, prior_state=state, record=record, prepared=prepared, items=items, contract=contract,
    archive=archive, archive_snapshot=archive and clone(archive) or nil, returning_names=returning_names,
    cap=selected_cap, enabled=selected_enabled, already_owned=true, changed=true}
end

local function verify_provider_plan(plan, fresh)
  local authorization = provider_plans[plan]
  if not authorization or not equal_plain(plan.event, authorization.event) then
    recover_error("issued provider handover event changed")
  end
  if plan.prior_owner ~= fresh.prior_owner or plan.prior_state ~= fresh.prior_state
      or plan.contract ~= fresh.contract or plan.cap ~= fresh.cap or plan.enabled ~= fresh.enabled
      or plan.archive ~= fresh.archive or not equal_plain(plan.archive_snapshot, fresh.archive_snapshot)
      or not equal_plain(plan.returning_names, fresh.returning_names)
      or not equal_plain(plan.event, fresh.event) or not equal_plain(plan.current, fresh.current)
      or not equal_plain(plan.record, fresh.record) or not equal_plain(plan.prepared, fresh.prepared)
      or #plan.items ~= #fresh.items then recover_error("stale full default provider handover") end
  for index, item in ipairs(fresh.items) do
    local old = plan.items[index]
    if old.force.index ~= item.force.index or old.gate_paid ~= item.gate_paid or old.gate_enabled ~= item.gate_enabled or old.bonus ~= item.bonus
        or old.release_public ~= item.release_public or not equal_plain(old.returning, item.returning)
        or not equal_plain(frame_values(old.source), frame_values(item.source))
        or not equal_plain(frame_values(old.destination), frame_values(item.destination))
        or not equal_plain(frame_values(old.public), frame_values(item.public)) then
      recover_error("native work changed after provider preflight")
    end
  end
end

function M.default_owner_delegated(plan)
  return type(plan) == "table" and plan.kind == "default-native-provider-handover" and provider_plans[plan] ~= nil
end

delegated_provider_preflight = function(event, route, plan)
  if not M.default_owner_delegated(plan) or not equal_plain(event, plan.event) or not same(route, plan.route) then
    recover_error("unissued or mismatched provider delegation", route)
  end
  local authorization = provider_plans[plan]
  if authorization.applied then recover_error("provider delegation was already applied", route) end
  verify_provider_plan(plan, plan_provider_handover(event, route))
  if not authorization.legacy then
    authorization.legacy = {recovery=true, state=clone(plan.prepared), delegated_handover=plan}
  end
  if not equal_plain(authorization.legacy.state, plan.prepared) then recover_error("provider quota delegation changed") end
  return authorization.legacy
end

local function verify_returned_provider(force, returning, gate, queue_frame)
  if not returning then return end
  local credit = provider_credit_frame(force, queue_frame)
  for name, row in pairs(returning.rows) do
    if not equal_plain(row, technology_values(snapshot(force, name, credit))) then
      recover_error("returned provider work or price changed: " .. name)
    end
  end
  if credit.next_level ~= 4 or credit.enabled or gate_paid(gate) ~= returning.gate_paid then
    recover_error("returned native provider credit was not settled")
  end
end

local function provider_archive_unchanged(plan)
  return storage[REMOVAL_KEY] == plan.archive and equal_plain(plan.archive, plan.archive_snapshot)
end

local function require_current_provider_return(plan, item)
  -- A missing archive or force entry is part of the admitted state too.
  if not provider_archive_unchanged(plan)
      or plan.archive and not equal_plain(item.returning,
        provider_return_force(plan.archive, plan.returning_names, item.force, item.source, item.public)) then
    recover_error("archived provider work changed during another force's transfer")
  end
end

delegated_provider_apply = function(legacy)
  local plan, authorization = legacy.delegated_handover, provider_plans[legacy.delegated_handover]
  if not M.default_owner_delegated(plan) or not authorization.applied or authorization.legacy ~= legacy
      or storage[OWNER_KEY] ~= authorization.record then recover_error("native provider handover must precede legacy quota commit") end
  if authorization.committed and storage[KEY] == legacy.state then return end
  if storage[KEY] ~= plan.prior_state or not equal_plain(legacy.state, plan.prepared) then recover_error("provider quota state changed before commit") end
  if not provider_archive_unchanged(plan) then
    recover_error("provider archive changed before quota commit")
  end
  prepared_frames(legacy.state)
  for _, item in ipairs(authorization.settled) do
    local private = snapshot(item.force, recovery.id)
    local gate = gate_frame(item.force, private)
    if not equal_plain(item.private, frame_values(private))
        or not equal_plain(item.public, frame_values(snapshot(item.force, recovery.canonical, private)))
        or not equal_plain(item.owner, frame_values(snapshot(item.force, recovery.ordinary_default_id, private)))
        or gate_paid(gate) ~= item.gate_paid or native_bonus(item.force) ~= item.bonus then
      recover_error("native provider frame changed before quota commit")
    end
    verify_returned_provider(item.force, item.returning, gate, private)
  end
  storage[KEY] = legacy.state
  if plan.archive then
    local forces_waiting = {}
    for _, item in ipairs(authorization.settled) do
      if item.returning and item.returning.pending then forces_waiting[item.force.index] = item.returning.pending end
    end
    storage[REMOVAL_KEY] = next(forces_waiting) and {schema=2, route=clone(plan.archive.route),
      providers=clone(plan.archive.providers), technologies=clone(plan.archive.technologies),
      settings=clone(plan.archive.settings), forces=forces_waiting} or nil
    if next(forces_waiting) and log then
      log("[MIR worker recovery] Provider research is parked until its prerequisite is available. Then run /mir-worker-storage-recovery resume for the affected force.")
    end
  end
  reconnect(legacy.state)
  authorization.committed = true
end

local function apply_returned_provider(force, names, returning)
  local queue = returning.queue
  for _, name in ipairs(names) do
    local technology, row = force.technologies[name], returning.rows[name]
    local level = row.next_level - (row.researched and 1 or 0)
    if technology.level ~= level then technology.level = level end
    if technology.researched ~= row.researched then technology.researched = row.researched end
    technology.enabled, technology.visible_when_disabled = row.enabled, row.visible
    technology.saved_progress = name == queue.current and queue.current_progress or row.saved_progress
  end
  set_gate_paid(force.technologies[recovery.head_id], returning.gate_paid)
  local credit = force.technologies[recovery.provider_credit_id]
  if credit.level ~= 4 then credit.level = 4 end
  credit.enabled, credit.visible_when_disabled = false, false
end

local function apply_provider_handover(plan)
  if not M.default_owner_delegated(plan) then recover_error("unissued provider native handover") end
  local authorization = provider_plans[plan]
  if authorization.applied then
    if storage[OWNER_KEY] ~= authorization.record then recover_error("applied provider authority changed") end
    return false
  end
  if not authorization.legacy then recover_error("provider legacy quota must be preflighted before native writes") end
  local fresh = plan_provider_handover(plan.event, plan.route)
  verify_provider_plan(plan, fresh)
  if authorization.legacy.delegated_handover ~= plan or not equal_plain(authorization.legacy.state, fresh.prepared) then
    recover_error("provider quota delegation changed before native writes")
  end
  for index, item in ipairs(fresh.items) do
    if index > 1 then
      require_current_transfer(fresh, item, false, true, item.source, item.destination, item.public)
      require_current_provider_return(fresh, item)
    end
    local returning = item.returning
    local previous = default_mutating_force
    default_mutating_force = item.force.index
    local ok, message = pcall(function()
      local frame, holder = item.source, item.destination.technology
      local queue_frame = returning and returning.queue or frame
      local holder_saved = returning and returning.holder_saved or frame.saved_progress
      holder.level = frame.next_level
      holder.enabled = fresh.prepared.forces[item.force.index].enabled
      holder.visible_when_disabled, holder.saved_progress = frame.visible, frame.saved_progress
      frame.technology.level = 4
      frame.technology.enabled, frame.technology.visible_when_disabled = false, false
      frame.technology.saved_progress = 0
      if returning then
        apply_returned_provider(item.force, fresh.returning_names, returning)
      else
        if item.release_public then item.public.technology.enabled = true end
        if item.gate_enabled then item.force.technologies[recovery.head_id].enabled = false end
      end
      if returning or frame.occurrences > 0 then
        assign_queue(item.force, queue_frame, nil, recovery.ordinary_default_id, recovery.id)
      end
      frame.technology.saved_progress, holder.saved_progress = 0, holder_saved
      if queue_frame.current == recovery.ordinary_default_id then item.force.research_progress = queue_frame.current_progress end
      if not frame.researched and holder.research_unit_count ~= frame.count then recover_error("provider transferred work price differs") end
    end)
    default_mutating_force = previous
    if not ok then error(message, 0) end
  end
  local settled = {}
  for _, item in ipairs(fresh.items) do
    local owner = snapshot(item.force, recovery.ordinary_default_id)
    local private = snapshot(item.force, recovery.id, owner)
    local public, gate = snapshot(item.force, recovery.canonical, owner), gate_frame(item.force, owner)
    local returning = item.returning
    local expected = frame_values(item.source, returning and returning.queue)
    if returning then
      expected.saved_progress = returning.holder_saved
      verify_returned_provider(item.force, returning, gate, owner)
    end
    expected.researched = false
    expected.enabled = fresh.prepared.forces[item.force.index].enabled
    replace_queue_identity(expected, recovery.ordinary_default_id, recovery.id)
    if item.source.researched then expected.count = private.count end
    local public_expected = returning and clone(returning.rows[recovery.canonical]) or frame_values(item.public)
    if not returning then public_expected.enabled = item.release_public or public_expected.enabled end
    public_expected.current, public_expected.current_progress = expected.current, expected.current_progress
    public_expected.queue, public_expected.queued_saved = clone(expected.queue), clone(expected.queued_saved)
    if not equal_plain(expected, frame_values(private)) or not equal_plain(public_expected, frame_values(public))
        or owner.next_level ~= 4 or owner.researched or owner.saved_progress ~= 0 or owner.occurrences ~= 0
        or owner.enabled or owner.visible or not returning and gate_paid(gate) ~= item.gate_paid
        or native_bonus(item.force) ~= item.bonus then
      recover_error("provider handover did not preserve exact native work/contribution; reload the original copy")
    end
    settled[#settled+1] = {force=item.force, private=frame_values(private), public=frame_values(public),
      owner=frame_values(owner), gate_paid=gate_paid(gate), bonus=item.bonus, returning=returning}
  end
  if storage[OWNER_KEY] ~= fresh.prior_owner or storage[KEY] ~= fresh.prior_state
      or not provider_archive_unchanged(fresh) then
    recover_error("provider history changed during native mutation")
  end
  storage[OWNER_KEY] = fresh.record
  authorization.record, authorization.applied, authorization.settled = fresh.record, true, settled
  reconnect_default(fresh.record)
  return true
end

local function retired_provider_current(event, route)
  local state = owner_record()
  local current, contract = finite_provider_contract(route)
  if not state or state.kind ~= "provider-retired" or not same_fact(state.current, current)
      or not recovery.same_terms(state.contract, contract) then
    recover_error("retired default provider removal/changed continuation remains unqualified", route)
  end
  for _, stage in ipairs(route.finite) do
    local change = type(event) == "table" and type(event.mod_changes) == "table" and event.mod_changes[stage.provider]
    if change and (type(change) ~= "table" or type(change.old_version) ~= "string" or change.old_version == ""
        or type(change.new_version) ~= "string" or change.new_version ~= script.active_mods[stage.provider]) then
      recover_error("retired provider update event is inconsistent", route)
    end
  end
  local items, changed = {}, false
  for _, force in ipairs(forces()) do
    local frame = snapshot(force, recovery.ordinary_default_id)
    if frame.next_level ~= 4 or frame.researched or frame.saved_progress ~= 0 or frame.occurrences ~= 0 or frame.enabled or frame.visible then
      recover_error("retired default owner gained unrecorded work", route)
    end
    local gate = gate_frame(force, frame, true)
    if gate.enabled and not state.forces[force.index] then recover_error("retired head has no recorded force authority", route) end
    changed = changed or gate.enabled
    items[#items+1] = {force=force, owner=frame, public=snapshot(force, recovery.canonical, frame),
      private=snapshot(force, recovery.id, frame), gate_paid=gate_paid(gate), gate_enabled=gate.enabled, bonus=native_bonus(force)}
  end
  if changed then
    if type(event) ~= "table" or type(event.mod_startup_settings_changed) ~= "boolean"
        or type(event.mod_changes) ~= "table" or script.active_mods[MIR] ~= target.distribution_version then
      recover_error("retired head flag settlement requires a current configuration event", route)
    end
    return {kind="default-native-provider-gate-settle", event=clone(event), route=copy(route),
      prior_owner=state, current=current, contract=contract, items=items, changed=true}
  end
  return nil, state, items
end

local function apply_retired_gate_settlement(plan)
  local authorization = provider_plans[plan]
  if not authorization or not equal_plain(plan.event, authorization.event) then recover_error("unissued retired head flag settlement") end
  if authorization.applied then return false end
  local fresh = retired_provider_current(plan.event, plan.route)
  if not fresh or plan.prior_owner ~= fresh.prior_owner
      or plan.contract ~= fresh.contract or not equal_plain(plan.current, fresh.current)
      or #plan.items ~= #fresh.items then recover_error("stale retired head flag settlement") end
  for index, item in ipairs(fresh.items) do
    local old = plan.items[index]
    if old.force.index ~= item.force.index or old.gate_paid ~= item.gate_paid or old.gate_enabled ~= item.gate_enabled
        or old.bonus ~= item.bonus or not equal_plain(frame_values(old.owner), frame_values(item.owner))
        or not equal_plain(frame_values(old.public), frame_values(item.public))
        or not equal_plain(frame_values(old.private), frame_values(item.private)) then
      recover_error("native frame changed after retired head preflight")
    end
  end
  -- Legacy prepared quota commit legitimately replaces its schema2 table
  -- before this operation. This plan owns no quota field; retain the current
  -- table exactly while settling only the sealed native H flag.
  local authority = {prior_owner=fresh.prior_owner, prior_state=storage[KEY]}
  for index, item in ipairs(fresh.items) do
    if item.gate_enabled then
      if index > 1 then
        require_current_transfer(authority, item, false, true, item.owner, item.public, item.private)
      end
      local previous = default_mutating_force
      default_mutating_force = item.force.index
      local ok, message = pcall(function() item.force.technologies[recovery.head_id].enabled = false end)
      default_mutating_force = previous
      if not ok then error(message, 0) end
    end
  end
  for _, item in ipairs(fresh.items) do
    local owner = snapshot(item.force, recovery.ordinary_default_id)
    if gate_paid(gate_frame(item.force, owner)) ~= item.gate_paid or native_bonus(item.force) ~= item.bonus
        or not equal_plain(frame_values(item.owner), frame_values(owner))
        or not equal_plain(frame_values(item.public), frame_values(snapshot(item.force, recovery.canonical, owner)))
        or not equal_plain(frame_values(item.private), frame_values(snapshot(item.force, recovery.id, owner))) then
      recover_error("retired head flag settlement changed native work/contribution")
    end
  end
  if storage[OWNER_KEY] ~= authority.prior_owner or storage[KEY] ~= authority.prior_state then
    recover_error("retired head authority changed during settlement")
  end
  authorization.applied = true
  return true
end

local function default_active(route, split_current, external)
  local state = owner_record()
  if external ~= nil then
    if state ~= nil then recover_error("generic external worker continuation cannot replace the native default owner") end
    return false
  end
  if not state and (split_current ~= true or route ~= nil) then return false end
  if split_current ~= true or route ~= nil then recover_error("native default owner provider/unavailable transition is not implemented") end
  return true
end

-- In a first import, Factorio offers two ordinary aliases for the same
-- worker contract. Keep the public row as loaded. Only the provably empty
-- MIR alias can be retired without deciding anything about old paid work.
do
  local baseline_contract

  local function public_baseline_frames(force, restore, finished)
    local source = snapshot(force, recovery.canonical, nil, finished)
    if not source.enabled and not restore then return nil end
    local alias = snapshot(force, recovery.ordinary_default_id, source, finished)
    if alias.next_level ~= 4 or alias.researched or alias.allowance ~= 0
        or alias.current == recovery.ordinary_default_id or gate_paid(gate_frame(force, source)) then return nil end
    return source, alias
  end

  local function public_baseline_item(force)
    local source, alias = public_baseline_frames(force)
    if not source then return nil end
    return {force=force, source=frame_values(source), alias=frame_values(alias), bonus=native_bonus(force),
      technology=alias.technology}
  end

  local function retire_alias(item)
    local current = migration_outcome.read(public_baseline_item, item.force)
    if not current or migration_outcome.is_deferred(current) or current.technology ~= item.technology
        or current.bonus ~= item.bonus or not equal_plain(current.source, item.source)
        or not equal_plain(current.alias, item.alias) then return false end
    item.technology.enabled, item.technology.visible_when_disabled = false, false
    local after = public_baseline_item(item.force)
    item.alias.enabled, item.alias.visible = false, false
    if not after or after.bonus ~= item.bonus or not equal_plain(after.source, item.source)
        or not equal_plain(after.alias, item.alias) then
      error("MIR worker alias retirement changed native research unexpectedly", 2)
    end
    return true
  end

  function M.preflight_deferred(route, split_current, external)
    if route ~= nil or split_current ~= true or external ~= nil or storage[OWNER_KEY] ~= nil
        or storage[KEY] ~= nil or storage[engine_checkpoint.key] ~= nil or storage[REMOVAL_KEY] ~= nil then return nil end
    local contract = migration_outcome.read(default_contract)
    if migration_outcome.is_deferred(contract) then return nil end
    baseline_contract = true
    local plan = {}
    for _, force in ipairs(forces()) do
      local item = migration_outcome.read(public_baseline_item, force)
      if item and not migration_outcome.is_deferred(item) and (item.alias.enabled or item.alias.visible) then
        plan[#plan + 1] = item
      end
    end
    return plan
  end

  function M.defer_configuration(plan)
    local changed = 0
    if plan then
      for _, item in ipairs(plan) do
        if retire_alias(item) then changed = changed + 1 end
      end
    end
    -- This choice describes the current owner. Historical settlement stays held.
    public_baseline = plan ~= nil
    storage[DEFERRED_KEY] = {schema=1, public=public_baseline}
    deferred, route_deferred = true, true
    reconnect(nil)
    reconnect_default(nil)
    default_owner_merge_plans = {}
    return changed
  end

  function M.reconcile_deferred_force(force)
    if not public_baseline or not force then return false end
    local item = migration_outcome.read(public_baseline_item, force)
    return item ~= nil and not migration_outcome.is_deferred(item) and (item.alias.enabled or item.alias.visible)
      and retire_alias(item) or false
  end

  local function public_cap(force, restore)
    local source, alias = public_baseline_frames(force, restore, true)
    if not source or alias.enabled or alias.visible then return nil end
    local private = observe_worker(force, recovery.id, source)
    if not pristine_default_frame(private, recovery.id) or private.visible then return nil end
    -- If a lowered cap falls below the already paid public level, let that
    -- exact level finish. Later occurrences still use the normal cap queue.
    if selected_cap > 0 and source.next_level > selected_cap and (source.saved_progress > 0
        or source.current == recovery.canonical and source.current_progress > 0) then
      return source.next_level
    end
    return selected_cap
  end

  function M.deferred_public_cap(force, restore)
    if not public_baseline or not selected_enabled or not force then return nil end
    if storage[OWNER_KEY] ~= nil or storage[KEY] ~= nil or storage[engine_checkpoint.key] ~= nil
        or storage[REMOVAL_KEY] ~= nil then return nil end
    if baseline_contract == nil then
      baseline_contract = not migration_outcome.is_deferred(migration_outcome.read(default_prototypes))
    end
    if not baseline_contract then return nil end
    local limit = migration_outcome.read(public_cap, force, restore)
    if type(limit) == "number" then return limit end
  end
end

do
  local resume_plans = setmetatable({}, {__mode="k"})

  local function external_default_origin()
    local owned, state = owner_record(), checked_state()
    if not owned or owned.schema ~= 3 or owned.kind ~= "full-default" or owned.settings == nil
        or not same_worker_configuration(owned.settings, relevant_worker_configuration())
        or state and (state.schema ~= 2 or state.kind ~= "route" or state.current.kind ~= "default")
        or storage[engine_checkpoint.key] ~= nil or storage[REMOVAL_KEY] ~= nil then
      recover_error("external level four has no matching ordinary worker history")
    end
    return owned
  end

  local function external_default_mir_versions(mir, owned, active)
    if type(mir) ~= "table" or mir.new_version ~= active[MIR] then return end
    local edition, previous = producer_history.decode_version(mir.old_version)
    local _, origin = producer_history.decode_version(owned.producer.new_version)
    local _, current = producer_history.decode_version(active[MIR])
    if edition == target.id and previous and origin and current and origin <= previous and previous <= current then
      return previous, current
    end
  end

  local function external_default_change(event, owned, name, removed_version)
    local active = script.active_mods
    if type(event) ~= "table" or type(event.mod_changes) ~= "table"
        or event.mod_startup_settings_changed ~= false or active[MIR] ~= target.distribution_version then return end
    local change, mir = event.mod_changes[name], event.mod_changes[MIR]
    if type(change) ~= "table" then return end
    if removed_version ~= nil then
      if change.old_version ~= removed_version or change.new_version ~= nil or active[name] ~= nil then return end
    elseif change.old_version ~= nil or type(change.new_version) ~= "string" or change.new_version ~= active[name] then
      return
    end
    if mir ~= nil and not external_default_mir_versions(mir, owned, active) then return end
    for mod, delta in pairs(event.mod_changes) do
      if mod ~= name and mod ~= MIR and (type(delta) ~= "table" or type(delta.old_version) ~= "string"
          or delta.old_version ~= delta.new_version or delta.new_version ~= active[mod]) then return end
    end
    return removed_version or change.new_version
  end

  local function external_default_prototypes(external, owned)
    local public, owner = native_prototype(recovery.canonical), native_prototype(recovery.ordinary_default_id)
    if not public or public.level ~= 4 or public.max_level ~= 4294967295 or creator(recovery.canonical) ~= external.provider
        or not owner or creator(recovery.ordinary_default_id) ~= MIR or owner.hidden ~= true or owner.enabled ~= false
        or owner.visible_when_disabled ~= false then
      recover_error("external level four does not retain the ordinary worker contract")
    end
    local owner_ok, terms = pcall(recovery.fingerprint, owner)
    local public_ok, public_terms = pcall(recovery.fingerprint, public)
    if not owner_ok or not recovery.same_terms(terms, owned.contract) or not public_ok then
      recover_error("external level four does not retain verifiable worker research terms")
    end
    head_gate_contract({effects=public.effects, research_unit_ingredients=owner.research_unit_ingredients})
    return public_terms
  end

  function M.preflight_external_default_hold(event, external)
    if external.technology ~= recovery.canonical or storage[DEFERRED_KEY] ~= nil then return end
    local owned = external_default_origin()
    local version = external_default_change(event, owned, external.provider)
    if not version then return end
    local contract = external_default_prototypes(external, owned)
    empty_private()
    local items, recorded = {}, {}
    for _, force in ipairs(forces()) do
      local prior = owned.forces[force.index]
      local worker = snapshot(force, recovery.ordinary_default_id)
      local source = snapshot(force, recovery.canonical, worker)
      local gate = gate_frame(force, worker, true)
      if not prior or not full_pair(source, worker, gate, prior.retired_flags.disabled_by_mir) then
        recover_error("external level four changed the ordinary worker pair")
      end
      recorded[force.index] = {name=force.name, level=source.next_level}
      items[#items+1] = {force=force, worker=worker, source=source, gate=gate, gate_enabled=gate.enabled,
        bonus=native_bonus(force)}
    end
    for index in pairs(owned.forces) do
      if not recorded[index] then recover_error("external level four changed the ordinary worker force roster") end
    end
    return {kind="external-default-hold", event=event, external=external, owned=owned, items=items,
      record={provider=external.provider, version=version, contract=contract, forces=recorded}}
  end

  function M.apply_external_default_hold(plan)
    local fresh = M.preflight_external_default_hold(plan.event, plan.external)
    if not fresh or fresh.owned ~= plan.owned or not equal_plain(fresh.record, plan.record) then
      recover_error("ordinary worker hold changed after preflight")
    end
    for index, item in ipairs(fresh.items) do
      local previous = plan.items[index]
      if previous.force ~= item.force or previous.gate_enabled ~= item.gate_enabled or previous.bonus ~= item.bonus
          or not equal_plain(frame_values(previous.worker), frame_values(item.worker))
          or not equal_plain(technology_values(previous.source), technology_values(item.source)) then
        recover_error("ordinary worker hold changed after preflight")
      end
    end
    for _, item in ipairs(fresh.items) do
      if item.source.enabled then item.source.technology.enabled = false end
      if item.gate_enabled then item.gate.enabled = false end
      local worker = snapshot(item.force, recovery.ordinary_default_id)
      local source = snapshot(item.force, recovery.canonical, worker)
      local gate = gate_frame(item.force, worker)
      if not equal_plain(frame_values(item.worker), frame_values(worker))
          or not full_pair(source, worker, gate) or native_bonus(item.force) ~= item.bonus then
        recover_error("ordinary worker hold changed native research")
      end
    end
    M.defer_configuration(nil)
    storage[DEFERRED_KEY].external_default = fresh.record
  end

  local function external_default_hold()
    local held = storage[DEFERRED_KEY]
    if type(held) == "table" and getmetatable(held) == nil and held.schema == 1 and held.public == false then
      return held.external_default, held
    end
  end

  local function external_default_pause_record(external, ordinary_default)
    if not deferred then return end
    local authority, held = external_default_hold()
    local record = authority or held and held.external_default_pause
    if type(record) ~= "table" or getmetatable(record) ~= nil or not provider(record.provider)
        or type(record.version) ~= "string" or type(record.forces) ~= "table" or getmetatable(record.forces) ~= nil
        or script.active_mods[MIR] ~= target.distribution_version then return end
    local active_version = script.active_mods[record.provider]
    if external then
      if external.level == 4 and external.technology == recovery.canonical
          and external.provider == record.provider and active_version == record.version then return record end
    elseif authority == nil and ordinary_default and active_version == nil then
      return record
    end
  end

  function M.needs_external_default_effects_reset(external, ordinary_default)
    return external_default_pause_record(external, ordinary_default) ~= nil
  end

  local function external_default_pause_origin(record, external)
    fields(record, {provider=true, version=true, contract=true, forces=true})
    local owned = external_default_origin()
    if external then
      if not recovery.same_terms(external_default_prototypes(external, owned), record.contract) then return end
    else
      local _, _, terms = default_prototypes()
      if not recovery.same_terms(terms, owned.contract) then return end
    end
    return owned
  end

  local function external_default_pause_frame(force, record, external, owned)
    if not force.technologies then return end
    local prior = record.forces[force.index]
    if type(prior) ~= "table" then return end
    fields(prior, {name=true, level=true})
    if prior.name ~= force.name then return end
    owned = owned or external_default_pause_origin(record, external)
    local owned_force = owned and owned.forces[force.index]
    if not owned_force then return end
    local worker = snapshot(force, recovery.ordinary_default_id)
    local source = snapshot(force, recovery.canonical, worker)
    local gate = gate_frame(force, worker, true)
    if source.next_level ~= prior.level or not full_pair(source, worker, gate, owned_force.retired_flags.disabled_by_mir) then return end
    local preserved = observe_worker(force, recovery.id, worker)
    if creator(recovery.id) ~= MIR or not pristine_default_frame(preserved, recovery.id) or preserved.visible then return end
    return {worker=worker, source=source, gate=gate, paid=gate_paid(gate), bonus=native_bonus(force)}
  end

  local function restore_external_default_pause(force, record, external, owned)
    local technologies = force.technologies
    if not technologies then return end
    local public, debit = technologies[recovery.canonical], technologies[recovery.head_id]
    if not (public and public.enabled or debit and debit.enabled) then return end
    local frame = migration_outcome.read(external_default_pause_frame, force, record, external, owned)
    if not frame or migration_outcome.is_deferred(frame) then return end

    -- Factorio can re-enable competing rows at a configuration boundary or
    -- effects reset. The ordinary holder retains the native work.
    local expected = technology_values(frame.source)
    expected.enabled = false
    local previous = default_mutating_force
    default_mutating_force = force.index
    local ok, message = pcall(function()
      if frame.source.enabled then frame.source.technology.enabled = false end
      if frame.gate.enabled then frame.gate.enabled = false end
    end)
    default_mutating_force = previous
    if not ok then error(message, 0) end

    local worker = snapshot(force, recovery.ordinary_default_id)
    local public = snapshot(force, recovery.canonical, worker)
    if not equal_plain(frame_values(frame.worker), frame_values(worker))
        or not equal_plain(expected, technology_values(public)) or gate_paid(gate_frame(force, worker)) ~= frame.paid
        or native_bonus(force) ~= frame.bonus then
      recover_error("restoring ordinary worker pause changed native research")
    end
  end

  local function preserves_external_default_resume(event, external, new_forces)
    local record = external_default_hold()
    if not external or record == nil or record ~= external_default_pause_record(external)
        or type(event) ~= "table" or type(event.mod_changes) ~= "table"
        or event.mod_startup_settings_changed ~= false or event.old_version ~= event.new_version
        or has_configuration_new_forces(new_forces) then return false end
    local migrations = event.migrations
    if migrations ~= nil and type(migrations) ~= "table" then return false end
    local technologies = migrations and migrations.technology
    if technologies ~= nil and (type(technologies) ~= "table" or next(technologies) ~= nil) then return false end
    local active, changes = script.active_mods, event.mod_changes
    for mod, change in pairs(changes) do
      if mod ~= MIR and (type(change) ~= "table" or type(change.old_version) ~= "string"
          or change.old_version ~= change.new_version or change.new_version ~= active[mod]) then return false end
    end
    local owned = external_default_pause_origin(record, external)
    if not owned then return false end
    local previous, current = external_default_mir_versions(changes[MIR], owned, active)
    if previous == nil or previous == current then return false end

    -- Keep the original pause and its existing authority only after seeing
    -- the same owner, terms and retired pair on every recorded force.
    local seen = {}
    for _, force in ipairs(forces()) do
      if not external_default_pause_frame(force, record, external, owned) then return false end
      seen[force.index] = true
    end
    for index in pairs(record.forces) do if not seen[index] then return false end end
    for index in pairs(owned.forces) do if not seen[index] then return false end end
    return next(seen) ~= nil
  end

  function M.reconcile_external_default_pause(event, external, ordinary_default, new_forces)
    if migration_outcome.read(preserves_external_default_resume, event, external, new_forces) ~= true then
      M.invalidate_external_default_resume()
    end
    local record = external_default_pause_record(external, ordinary_default)
    if not record then return end
    local owned = migration_outcome.read(external_default_pause_origin, record, external)
    if not owned or migration_outcome.is_deferred(owned) then return end
    for _, force in ipairs(forces()) do restore_external_default_pause(force, record, external, owned) end
  end

  function M.reconcile_external_default_effects_reset(event, external, ordinary_default)
    local force = event and event.force
    if not force or force.valid == false or not integer(force.index) or M.default_owner_mutating(event) then return end
    local record = external_default_pause_record(external, ordinary_default)
    if not record then return end
    restore_external_default_pause(force, record, external)
  end

  function M.preflight_external_default_resume(event, route, split_current, external, new_forces)
    local record, held = external_default_hold()
    if type(record) ~= "table" or route ~= nil or split_current ~= true or external ~= nil
        or has_configuration_new_forces(new_forces) then return end
    fields(record, {provider=true, version=true, contract=true, forces=true})
    if not provider(record.provider) or type(record.version) ~= "string" or type(record.forces) ~= "table" then return end
    local owned = external_default_origin()
    if not external_default_change(event, owned, record.provider, record.version) then return end
    local plan = M.plan_default_owner_transfer(event, nil, false, {configuration=true})
    for _, item in ipairs(plan.items) do
      local prior = record.forces[item.force.index]
      if type(prior) ~= "table" or prior.name ~= item.force.name or prior.level ~= item.source.next_level
          or item.action ~= "validate" and item.action ~= "settle-flags" then
        recover_error("returning ordinary worker pair differs from its recorded hold")
      end
    end
    for index in pairs(record.forces) do
      if not owned.forces[index] then recover_error("returning ordinary worker force roster changed") end
    end
    resume_plans[plan] = {hold=held, record=record, snapshot=clone(record)}
    return plan
  end

  function M.apply_external_default_resume(plan)
    local authority = resume_plans[plan]
    if not authority or authority.hold ~= storage[DEFERRED_KEY] or authority.hold.external_default ~= authority.record
        or not equal_plain(authority.snapshot, authority.record) then recover_error("stale ordinary worker hold release") end
    local current = M.preflight_external_default_resume(plan.event, nil, true)
    if not current or current.prior_owner ~= plan.prior_owner then recover_error("stale ordinary worker hold release") end
    for index, item in ipairs(current.items) do
      local prior = plan.items[index]
      if not prior or prior.force ~= item.force or prior.action ~= item.action or prior.bonus ~= item.bonus
          or prior.gate_enabled ~= item.gate_enabled or not equal_plain(frame_values(prior.source), frame_values(item.source))
          or not equal_plain(technology_values(prior.destination), technology_values(item.destination)) then
        recover_error("ordinary worker return changed after preflight")
      end
    end
    M.apply_default_owner_transfer(plan)
    storage[DEFERRED_KEY] = nil
    deferred, route_deferred, public_baseline = false, false, false
    reconnect(checked_state())
  end

  function M.invalidate_external_default_resume(retired_force_index)
    local record, held = external_default_hold()
    if not held then return end
    if record ~= nil then
      -- Keep the proof for disablement after losing authority to resume.
      held.external_default_pause = record
      held.external_default = nil
    end
    local pause = held.external_default_pause
    if integer(retired_force_index) and type(pause) == "table" and getmetatable(pause) == nil
        and type(pause.forces) == "table" and getmetatable(pause.forces) == nil then
      pause.forces[retired_force_index] = nil
      if next(pause.forces) == nil then held.external_default_pause = nil end
    end
  end
end

function M.is_deferred() return deferred end

function M.default_owner_on_init(route, split_current, external)
  if not default_active(route, split_current, external) then return false end
  return M.apply_default_owner_transfer(M.plan_default_owner_transfer(nil, route, true))
end

local function plan_py_recipe_preparation(saved, event)
  engine_checkpoint.claim(saved, event, target)
  local seen, transfers = {}, {}
  for _, force in ipairs(forces()) do
    local queue, parked, _, current, fraction = snapshot_queue(force, recovery.canonical)
    if current ~= queue[1] or not progress(fraction) then recover_error("inconsistent native current/queue frame") end
    local worker = force.technologies[recovery.canonical]
    transfers[force.index] = engine_checkpoint.verify_recipe_frame(saved, force, {
      queue=queue, queued_saved=parked, current_progress=fraction, saved_progress=worker and worker.saved_progress or 0,
    }, equal_plain, recipe_checkpoint.plan)
    seen[force.index] = true
  end
  for index in pairs(saved.forces) do
    if not seen[index] then recover_error("the prepared recipe force set changed") end
  end
  return {source=saved.native_credit_source, transfers=transfers, was_paused=saved.was_paused}
end

function M.default_owner_preflight(event, route, split_current, planned_bonus, external, configuration_new_forces)
  if storage[DEFERRED_KEY] ~= nil then recover_error("historical worker ownership remains unresolved") end
  local owned = owner_record()
  local has_new_forces = has_configuration_new_forces(configuration_new_forces)
  local engine_saved = storage[engine_checkpoint.key]
  if external ~= nil then
    if owned ~= nil then
      local hold = not has_new_forces and M.preflight_external_default_hold(event, external)
      if hold then return hold end
      recover_error("generic external worker continuation cannot replace the native default owner")
    end
    if engine_saved ~= nil or engine_checkpoint.legacy_preparation_requested(event, target) then
      recover_error("worker engine checkpoint requires the ordinary worker owner")
    end
    return nil
  end
  local prepared = not engine_saved and engine_checkpoint.read_legacy_preparation(event, target)
  if has_new_forces and (engine_saved or prepared) then
    recover_error("configuration-created default force roster has no worker checkpoint authority")
  end
  if (engine_saved or prepared) and not default_active(route, split_current, external) then
    if prepared and not owned and storage[KEY] == nil and storage[REMOVAL_KEY] == nil
        and type(prepared.native_credit_source) == "table"
        and engine_checkpoint.legacy_preparation_profile(prepared.source_mods) == "published472-py-coal" then
      return nil, plan_py_recipe_preparation(prepared, event)
    end
    recover_error("worker engine checkpoint requires the ordinary worker owner")
  end
  if owned and owned.kind == "provider-retired" then
    if has_new_forces then recover_error("configuration-created default force roster has no retired-provider authority") end
    if route == nil and split_current == true and storage[REMOVAL_KEY] ~= nil then
      return M.plan_default_owner_transfer(event, nil, false, {configuration=true, provider_removal=true})
    end
    local plan = retired_provider_current(event, route)
    if plan then provider_plans[plan] = {event=clone(plan.event)} end
    return plan
  end
  if owned and route ~= nil then
    if has_new_forces then recover_error("configuration-created default force roster has no provider-handover authority") end
    if split_current ~= true then recover_error("provider handover has no admitted owner data") end
    local plan = plan_provider_handover(event, route)
    provider_plans[plan] = {event=clone(plan.event)}
    return plan
  end
  -- This roster is only a bridge for an already authenticated ordinary
  -- owner whose per-force row is absent because Factorio created the force
  -- before MIR's event callback. It never establishes first-install or old
  -- migration authority.
  if owned == nil then
    configuration_new_forces, has_new_forces = nil, false
  end
  if not default_active(route, split_current, external) then
    return nil
  end
  return M.plan_default_owner_transfer(event, route, false,
    {configuration=true, worker_checkpoint_bonus=planned_bonus, configuration_new_forces=configuration_new_forces})
end

function M.default_owner_apply(plan)
  if plan == nil then return false end
  if type(plan) == "table" and (plan.kind == "published517-se-paid-bridge" or plan.kind == "prepared-addon-paid-bridge") then
    return apply_legacy_paid_bridge(plan)
  end
  if type(plan) == "table" and plan.kind == "default-native-provider-handover" then return apply_provider_handover(plan) end
  if type(plan) == "table" and plan.kind == "default-native-provider-gate-settle" then return apply_retired_gate_settlement(plan) end
  return M.apply_default_owner_transfer(plan)
end

function M.default_owner_on_load()
  -- Storage-only structural validation; no native snapshot or replay on load.
  local state = migration_outcome.read(owner_record)
  deferred = route_deferred or storage[DEFERRED_KEY] ~= nil or migration_outcome.is_deferred(state)
  if deferred then reconnect(nil) end
  reconnect_default(not deferred and state or nil)
  if migration_outcome.is_deferred(state) then return state end
end

function M.default_owner_mutating(event)
  local force = event and (event.force or event.research and event.research.force)
  return default_mutating_force ~= nil and force ~= nil and force.index == default_mutating_force
end

local function legacy_completion_frame(force, id, finished)
  local source = default_frame(force, recovery.canonical, finished)
  local owner = default_frame(force, recovery.ordinary_default_id, finished, source)
  local legacy = default_frame(force, id, finished, source)
  local gate = gate_frame(force, source)
  if not legacy_paid_pair(source, owner, gate, legacy) then
    recover_error("published517 SE paid completion frame differs")
  end
  return {force=force, source=source, owner=owner, legacy=legacy, gate_paid=gate_paid(gate), bonus=native_bonus(force)}
end

local function engine_owned_legacy_completion(frame)
  local legacy = frame.legacy
  local id = legacy.technology.name
  -- Factorio can advance the holder before it starts the queued remainder.
  -- Its normal unresearched next-level row is still inside that callback.
  return (legacy.current == nil and legacy.current_progress == 0 and legacy.queue[1] ~= nil)
    or (legacy.researched and legacy.current == id and legacy.current_progress == 1 and legacy.queue[1] == id)
end

local function same_published517_completion_frame(expected, actual)
  return expected.bonus == actual.bonus
    and equal_plain(frame_values(expected.source), frame_values(actual.source))
    and equal_plain(frame_values(expected.owner), frame_values(actual.owner))
    and equal_plain(frame_values(expected.legacy), frame_values(actual.legacy))
    and expected.gate_paid == actual.gate_paid
end

local function revalidate_published517_completion_item(state, item)
  if storage[OWNER_KEY] ~= state then recover_error("published517 SE paid completion ownership changed before native mutation") end
  local record = state.forces[item.force.index]
  if not record or record.phase ~= item.prior_phase then recover_error("published517 SE paid completion plan changed") end
  local actual = legacy_completion_frame(item.force, state.legacy.owner, false)
  if not same_published517_completion_frame(item, actual) then
    recover_error("published517 SE paid completion native frame changed before mutation")
  end
end

-- The only writer for schema-4 completion phase changes. A deferred marker
-- records that Factorio has reported completion but still owns its row; it
-- deliberately carries no copied native level, progress, queue, or cost.
local function apply_published517_completion_transition(state, items, record_completed_worker_cap)
  local next_state = clone(state)
  for _, item in ipairs(items) do
    local prior, next_force = state.forces[item.force.index], next_state.forces[item.force.index]
    if not prior or not next_force or prior.phase ~= item.prior_phase then
      recover_error("published517 SE paid completion plan changed")
    end
    if item.action == "defer" then
      next_force.phase, next_force.completion_tick = "legacy-completion-pending", item.completion_tick
    elseif item.action == "resume-legacy" then
      next_force.phase, next_force.completion_tick = "legacy", nil
    elseif item.action == "settle" then
      next_force.phase, next_force.completion_tick = "owned", nil
    else
      recover_error("published517 SE paid completion action is invalid")
    end
  end
  if storage[OWNER_KEY] ~= state then recover_error("published517 SE paid completion ownership changed before application") end
  for _, item in ipairs(items) do
    if item.action == "settle" then
      -- A previous force's setter can synchronously invoke another callback.
      -- Re-read this exact force immediately before its first dependent write;
      -- the one preflight pass below never authorizes a stale later frame.
      revalidate_published517_completion_item(state, item)
      local previous = default_mutating_force
      default_mutating_force = item.force.index
      local ok, message = pcall(function()
        local current, old, legacy = item.owner.technology, item.legacy.technology, item.legacy
        if current.level ~= legacy.next_level or current.researched then current.level = legacy.next_level end
        current.saved_progress = 0
        -- The historical holder is the only live evidence of a foreign
        -- enablement override made after the completion callback.  Carry that
        -- flag to its successor; configuration changes are separately refused
        -- while this bounded historical debt is pending.
        current.enabled = legacy.enabled and selected_enabled
          and (selected_cap == 0 or legacy.next_level <= selected_cap)
        current.visible_when_disabled = legacy.visible
        if old.level ~= 4 or old.researched then old.level = 4 end
        old.saved_progress, old.enabled, old.visible_when_disabled = 0, false, false
      end)
      default_mutating_force = previous
      if not ok then error(message, 0) end
    end
  end
  for _, item in ipairs(items) do
    if item.action == "resume-legacy" then
      -- This disposition has no native setter of its own, but another ready
      -- force can synchronously finish while a preceding settlement writes.
      -- Never clear its sole durable marker from the stale pre-write frame.
      revalidate_published517_completion_item(state, item)
    end
  end
  for _, item in ipairs(items) do
    if item.action == "settle" then
      local actual_source = default_frame(item.force, recovery.canonical)
      local actual_owner = default_frame(item.force, recovery.ordinary_default_id, false, actual_source)
      local actual_legacy = default_frame(item.force, state.legacy.owner, false, actual_source)
      local actual_gate = gate_frame(item.force, actual_source)
      if not full_pair(actual_source, actual_owner, actual_gate)
          or not pristine_default_frame(actual_legacy, state.legacy.owner) or actual_legacy.visible
          or native_bonus(item.force) ~= item.bonus then
        recover_error("published517 SE paid completion did not preserve native work")
      end
    end
  end
  if storage[OWNER_KEY] ~= state then recover_error("published517 SE paid completion ownership changed during application") end
  if record_completed_worker_cap and selected_enabled and selected_cap > 0 then
    for _, item in ipairs(items) do
      if item.action == "settle" and item.legacy.next_level > selected_cap then
        -- The old holder's observed eligibility survives its retirement. The
        -- successor is already capped, so reading its live false flag loses
        -- the distinction between our cap and a foreign disablement.
        record_completed_worker_cap(item.force, item.legacy.enabled)
      end
    end
  end
  if next_state.legacy.kind == "prepared-addon-paid" then
    local settled = true
    for _, record in pairs(next_state.forces) do
      if record.phase ~= "owned" then settled = false; break end
    end
    if settled then
      require_settled_legacy_owner(next_state)
      next_state.schema, next_state.legacy = 3, nil
    end
  end
  storage[OWNER_KEY] = next_state
  reconnect_default(next_state)
  return true
end

local function settle_published517_se_paid_completion(state, force, event, record_completed_worker_cap)
  local prior = state.forces[force.index]
  if not prior then recover_error("published517 SE paid completion has unknown force history") end
  if event.by_script ~= false then recover_error("published517 SE paid completion must be ordinary native research") end
  local item = legacy_completion_frame(force, state.legacy.owner, true)
  if prior.phase == "legacy-completion-pending" then
    -- Several authentic old-holder completions can occur before the first
    -- later observation, including in the same tick.  They grant no second
    -- writer: retain the original marker and validate each event-shaped row.
    if not engine_owned_legacy_completion(item) or not tick(event.tick)
        or event.tick < prior.completion_tick then
      recover_error("published517 SE pending completion does not retain an ordinary native completion frame")
    end
    return false, false
  end
  if prior.phase ~= "legacy" then recover_error("published517 SE paid completion has no pending old contract") end
  item.prior_phase = "legacy"
  if engine_owned_legacy_completion(item) then
    if not completion_tick(event.tick) then recover_error("published517 SE paid completion has no native event tick") end
    item.action, item.completion_tick = "defer", event.tick
    return apply_published517_completion_transition(state, {item}), false
  end
  -- More old-contract work is still native current/queued/saved work. Leave
  -- it wholly on the historical holder; its later ordinary completion will
  -- re-enter this same checked boundary.
  if default_owner_frame_has_unsettled_work(item.legacy, state.legacy.owner) then return false, false end
  item.action = "settle"
  return apply_published517_completion_transition(state, {item}, record_completed_worker_cap), true
end

function M.default_owner_completion_pending_tick()
  if deferred then return nil end
  local state = owner_record()
  if not state or state.schema ~= 4 then return nil end
  local earliest
  for _, record in pairs(state.forces) do
    if record.phase == "legacy-completion-pending" then
      local due = record.completion_tick + 1
      if earliest == nil or due < earliest then earliest = due end
    end
  end
  return earliest
end

function M.default_owner_on_completion_tick(event, record_completed_worker_cap)
  if deferred then return false end
  local state = owner_record()
  if not state or state.schema ~= 4 then return false end
  if not event or not tick(event.tick) then recover_error("published517 SE pending completion has no native tick") end
  local pending, force_by_index = {}, {}
  for _, force in ipairs(forces()) do force_by_index[force.index] = force end
  for index, record in pairs(state.forces) do
    if record.phase == "legacy-completion-pending" and event.tick >= record.completion_tick + 1 then
      local force = force_by_index[index]
      if not force then recover_error("published517 SE pending completion force is unavailable") end
      pending[#pending + 1] = {force=force, prior_phase="legacy-completion-pending"}
    end
  end
  table.sort(pending, function(left, right) return left.force.index < right.force.index end)
  if #pending == 0 then return false, nil end
  -- Read every ready force before changing a technology. A normal post-event
  -- legacy frame with remaining old work clears only its marker; a completed
  -- row with no remaining old work can now transfer without touching a row
  -- still owned by Factorio's completion representation.
  for _, item in ipairs(pending) do
    local frame = legacy_completion_frame(item.force, state.legacy.owner, false)
    for key, value in pairs(frame) do item[key] = value end
    item.action = default_owner_frame_has_unsettled_work(item.legacy, state.legacy.owner)
      and "resume-legacy" or "settle"
  end
  local settled = {}
  for _, item in ipairs(pending) do
    if item.action == "settle" then settled[#settled + 1] = item.force end
  end
  return apply_published517_completion_transition(state, pending, record_completed_worker_cap), settled
end

function M.default_owner_on_research_finished(event, record_completed_worker_cap)
  local force, research = event and event.research and event.research.force, event and event.research
  if not default_head_pending or not force or M.default_owner_mutating(event) then return false, false end
  local name = research.name
  local scripted_public = name == recovery.canonical and event.by_script == true
  if not scripted_public and name ~= recovery.ordinary_default_id and name ~= recovery.published517_se_id and name ~= recovery.prepared_paid_id then
    return false, false
  end
  local state = owner_record()
  if state and state.schema == 4 and name == state.legacy.owner then
    return settle_published517_se_paid_completion(state, force, event, record_completed_worker_cap)
  end
  if name ~= recovery.ordinary_default_id and not scripted_public then return false, false end
  if not state or not state.forces[force.index] then recover_error("default completion has unknown force history") end
  -- The current owner holds the native award whether granted by a lab or a
  -- script (including Sandbox). Unlike a historical paid holder, this first
  -- credit does not prove payment; it only mirrors an actual earned level.
  if type(event.by_script) ~= "boolean" then recover_error("full default completion provenance is unavailable") end
  local owner = force.technologies[recovery.ordinary_default_id]
  if not owner or not integer(owner.level) or type(owner.researched) ~= "boolean"
      or not scripted_public and owner.level + (owner.researched and 1 or 0) < 5 then
    recover_error("full default completion has no native earned first level")
  end
  local first = owner.level + (owner.researched and 1 or 0) == 5
  local plan = M.plan_default_owner_transfer(nil, nil, false,
    {finished_force=force.index, scripted_public_grant=scripted_public, ordinary_completion=event.by_script == false})
  local changed = M.apply_default_owner_transfer(plan)
  return changed, changed and not scripted_public and first
end

function M.default_owner_on_force_created(event)
  if deferred then return false end
  local state = owner_record()
  if not state or state.kind == "provider-retired" or not event or not event.force then return false end
  return M.apply_default_owner_transfer(M.plan_default_owner_transfer(nil, nil, false, {created_force=event.force.index}))
end

local function clear_parked_provider_force(saved, index)
  saved.forces[index] = nil
  if next(saved.forces) == nil then storage[REMOVAL_KEY] = nil end
end

local function retire_parked_provider_force(index, name, reset_force)
  local saved = storage[REMOVAL_KEY]
  local pending = type(saved) == "table" and saved.schema == 2 and type(saved.forces) == "table" and saved.forces[index]
  if not pending then return false end
  if type(pending) ~= "table" or type(name) ~= "string" or name == "" or pending.name ~= name then
    recover_error("parked provider research does not match the affected force identity")
  end
  if reset_force then
    if type(pending.technologies) ~= "table" then recover_error("parked provider research has no work record") end
    local queue = snapshot(reset_force, recovery.id)
    for id in pairs(pending.technologies) do
      local prototype = native_prototype(id)
      local frame = snapshot(reset_force, id, queue)
      if not prototype or frame.next_level ~= prototype.level or frame.researched or frame.allowance ~= 0 then
        recover_error("force reset retained parked provider work: " .. id)
      end
    end
  end
  if storage[REMOVAL_KEY] ~= saved or saved.forces[index] ~= pending then
    recover_error("parked provider research changed during force retirement")
  end
  clear_parked_provider_force(saved, index)
  return true
end

function M.default_owner_on_force_reset(event)
  if deferred then return false end
  local state = owner_record()
  local force = event and event.force
  if not state or not force then return false end
  if state.kind == "provider-retired" then return retire_parked_provider_force(force.index, force.name, force) end
  local archive = detached_provider_archive_for_force(force.index, force.name)
  -- The reset event follows the native reset. Retire the archived research
  -- only when the reset also cleared its native provider credit.
  if archive and provider_credit_frame(force).next_level ~= 4 then
    recover_error("force reset retained native provider credit")
  end
  local changed = M.apply_default_owner_transfer(M.plan_default_owner_transfer(nil, nil, false, {reset_force=force.index}))
  if changed then retire_detached_provider_force(archive, force.index) end
  return changed
end

local function default_owner_merge_frame(state, force)
  local prior = state.forces[force.index]
  if not prior then recover_error("default native merge has unknown force identity") end
  local source = snapshot(force, recovery.canonical)
  local owner, gate = snapshot(force, recovery.ordinary_default_id, source), gate_frame(force, source)
  if state.schema == 4 and prior.phase == "legacy" then
    local legacy = snapshot(force, state.legacy.owner, source)
    if not legacy_paid_pair(source, owner, gate, legacy) then
      recover_error("published517 SE paid merge frame differs")
    end
    return {phase="legacy", source=frame_values(source), owner=frame_values(owner), legacy=frame_values(legacy),
      gate_paid=gate_paid(gate), bonus=native_bonus(force)}
  end
  if prior.phase ~= "owned" or not full_pair(source, owner, gate) then
    recover_error("default native merge frame differs")
  end
  return {phase="owned", source=frame_values(source), owner=frame_values(owner),
    gate_paid=gate_paid(gate), bonus=native_bonus(force)}
end

-- Factorio exposes the source force before merge and invalidates it before
-- on_forces_merged. Capture only a source with no remaining historical debt
-- and this single in-flight schema-4 pair; it is neither a persistent history
-- mirror nor an attempt to invent summed-force research. The post event
-- independently checks the engine's destination contract before deleting the
-- now-invalid source metadata.
function M.default_owner_on_forces_merging(event)
  if deferred then return false end
  local state = owner_record()
  if not state or state.kind == "provider-retired" or state.schema ~= 4 then return false end
  local source, destination = event and event.source, event and event.destination
  if not source or not destination or not integer(source.index) or not integer(destination.index)
      or source.index == destination.index then recover_error("default native pre-merge has invalid force identity") end
  if default_owner_merge_plans[source.index] ~= nil then recover_error("default native pre-merge is already pending") end
  -- A schema-4 legacy or bounded-pending row is a debt to its historical
  -- contract. Factorio invalidates the source force after this event and
  -- provides no authenticated destination mapping for that debt. A pending
  -- frame may still be engine-owned, so refuse it before attempting a normal
  -- snapshot rather than treating an unreadable settled frame as absence.
  local source_record = state.forces[source.index]
  if not source_record then recover_error("default native pre-merge has unknown source history") end
  if source_record.phase ~= "owned" then
    if source_record.phase == "legacy" then default_owner_merge_frame(state, source) end
    recover_error("published517 SE paid source has unsettled historical work before force merge")
  end
  local source_frame = default_owner_merge_frame(state, source)
  local destination_frame = default_owner_merge_frame(state, destination)
  default_owner_merge_plans[source.index] = {state=state, source_index=source.index, destination_index=destination.index,
    source=source_frame, destination=destination_frame}
  return true
end

function M.default_owner_on_forces_merged(event)
  if deferred then return false, "unqualified-native-merge-frame" end
  local state = owner_record()
  if not state or not event or not event.destination then return false end
  local destination, source_index = event.destination, event.source_index
  if state.kind == "provider-retired" then
    if not integer(source_index) or source_index == destination.index
        or type(event.source_name) ~= "string" or event.source_name == "" then return false end
    -- Factorio destroyed the source and kept the destination's research.
    local retired_owner = state.forces[source_index] ~= nil
    local retired_work = retire_parked_provider_force(source_index, event.source_name)
    state.forces[source_index] = nil
    return retired_owner or retired_work
  end
  if not integer(source_index) or source_index == destination.index or not state.forces[source_index]
      or not state.forces[destination.index] then recover_error("default native merge has unknown force identity") end
  local archive = detached_provider_archive_for_force(source_index, event.source_name)
  local next_state
  if state.schema == 4 then
    local plan = default_owner_merge_plans[source_index]
    if plan == nil then return false, "unqualified-native-merge-frame" end
    default_owner_merge_plans[source_index] = nil
    if plan.state ~= state or plan.source_index ~= source_index or plan.destination_index ~= destination.index then
      recover_error("default native merge preflight changed")
    end
    -- Factorio's native merge retains destination technologies/bonuses rather
    -- than adding the source. Check that observed behavior explicitly instead
    -- of manufacturing an aggregate level or fractional historical price.
    local actual = default_owner_merge_frame(state, destination)
    if not equal_plain(plan.destination, actual) then recover_error("default native merge changed destination work") end
    next_state = clone(state)
    next_state.forces[source_index] = nil
  else
    local _, _, contract = default_contract()
    if not recovery.same_terms(contract, state.contract) then recover_error("default merge contract changed") end
    local seen = {}
    next_state = clone(state)
    next_state.forces[source_index] = nil
    for _, force in ipairs(forces()) do
      if force.index == source_index or not next_state.forces[force.index] then return false, "unqualified-native-merge-frame" end
      seen[force.index] = true
      local head = snapshot(force, recovery.canonical)
      if not full_pair(head, snapshot(force, recovery.ordinary_default_id, head), gate_frame(force, head)) then return false, "unqualified-native-merge-frame" end
    end
    for index in pairs(next_state.forces) do if not seen[index] then return false, "unqualified-native-merge-frame" end end
  end
  if storage[OWNER_KEY] ~= state then recover_error("default native merge ownership changed") end
  -- The native merge destroys the source's research ownership. Keep the
  -- destination's separate archive and apply no research or effects here.
  retire_detached_provider_force(archive, source_index)
  -- Preserve existing destination rights. Merged native levels/work alone do
  -- not create enablement rights for a previously external-disabled public row.
  storage[OWNER_KEY] = next_state
  reconnect_default(next_state)
  return true, "native-merge-metadata-only"
end

local function plan_preparation(route)
  if storage[DEFERRED_KEY] ~= nil then recover_error("recovery needs the original save before the uncertain worker import") end
  if storage[OWNER_KEY] ~= nil then recover_error("ordinary native default ownership cannot use legacy preparation") end
  local state = checked_state()
  if state and state.schema == 2 and state.kind == "prepared" then
    prepared_current(state, fact(route))
    return nil, "Already prepared; keep its protected copy and do not repeat the transfer."
  end
  if state and (state.schema ~= 2 or state.kind ~= "route" or state.current.kind ~= "default") then
    recover_error("saved worker route does not establish an unchanged default source")
  end
  if not same_fact(fact(route), {kind="default"}) then recover_error("preparation requires live MIR-owned default infinite4") end
  if creator(recovery.canonical) ~= MIR then recover_error("canonical worker4 creation custody is not MIR") end
  local contract = private_contract()
  if not recovery.same_terms(recovery.fingerprint(native_prototype(recovery.canonical)), contract) then
    recover_error("canonical/private worker contracts differ")
  end
  for level = 5, 9 do
    if native_prototype("worker-robots-storage-" .. level) ~= nil then recover_error("preparation requires the default4 source without a foreign worker tail") end
  end
  local empty = empty_private(true)
  local plans, next_state = {}, {schema=2, kind="prepared", phase="default", current={kind="default"},
    contract=contract, cap=selected_cap, family_enabled=selected_enabled, forces={}}
  for _, item in ipairs(empty) do
    local force = item.force
    local frame = snapshot(force, recovery.canonical)
    if frame.allowance > 0 and (not selected_enabled or selected_cap > 0
        and frame.next_level + frame.allowance - 1 > selected_cap) then
      recover_error("unfinished default worker work exceeds the current enabled/cap policy")
    end
    requeueable(force, frame, true)
    local private = snapshot(force, recovery.id, frame)
    plans[#plans + 1] = {force=force, source=frame, private=private, bonus=native_bonus(force)}
    next_state.forces[force.index] = {next_level=frame.next_level, limit=frame.next_level + frame.allowance - 1,
      pending=frame.allowance > 0, enabled=frame.allowance > 0 and frame.enabled or false, visible=frame.visible}
  end
  if #plans == 0 then recover_error("native force/private frames are unavailable") end
  return {prior_state=state, record=next_state, forces=plans}
end

local function apply_preparation(preparation, before_apply)
  -- All forces/contracts/work were checked before the first native setter.
  if before_apply then before_apply() end
  for index, plan in ipairs(preparation.forces) do
    local force, frame, holder = plan.force, plan.source, plan.private.technology
    if index > 1 then
      -- Queue setters on the previous force can run callbacks before this write.
      local current = snapshot(force, recovery.canonical)
      local private = snapshot(force, recovery.id, current)
      if storage[KEY] ~= preparation.prior_state or storage[OWNER_KEY] ~= nil
          or native_bonus(force) ~= plan.bonus or not same_queue_work(frame, current)
          or not equal_plain(technology_values(current), technology_values(frame))
          or not equal_plain(technology_values(private), technology_values(plan.private)) then
        recover_error("native worker work changed after preparation preflight; reload the original copy")
      end
      requeueable(force, current, true)
    end
    holder.level = frame.next_level -- sole native materialization; clears researched=true.
    holder.enabled, holder.visible_when_disabled = preparation.record.forces[force.index].enabled, frame.visible
    frame.technology.level = 4
    frame.technology.enabled, frame.technology.visible_when_disabled = frame.enabled, frame.visible
    frame.technology.saved_progress = 0
    assign_queue(force, frame, nil, recovery.canonical, recovery.id)
    -- Cancelling the old current through the final queue setter can cache its
    -- progress on canonical4 again. Only the transferred private row owns it.
    frame.technology.saved_progress = 0
    if holder.saved_progress ~= frame.saved_progress then holder.saved_progress = frame.saved_progress end
    if frame.current == recovery.canonical then force.research_progress = frame.current_progress end
    if not frame.researched and holder.research_unit_count ~= frame.count then recover_error("native transferred work price differs") end
  end
  -- Read all settled forces before publishing the record. A later callback can
  -- change a force that was already transferred.
  for index, item in ipairs(prepared_frames(preparation.record)) do
    local plan = preparation.forces[index]
    local actual = item.frame
    local source = snapshot(item.force, recovery.canonical, actual)
    local expected = frame_values(plan.source)
    expected.enabled, expected.researched = item.record.enabled, false
    replace_queue_identity(expected, recovery.canonical, recovery.id)
    -- A researched row's observed cost was for the previous level.
    if plan.source.researched then expected.count = actual.count end
    if item.force ~= plan.force or native_bonus(item.force) ~= plan.bonus
        or not same_queue_work(expected, actual)
        or not equal_plain(technology_values(expected), technology_values(actual))
        or source.next_level ~= 4 or source.researched or source.saved_progress ~= 0 or source.occurrences ~= 0
        or source.enabled ~= plan.source.enabled or source.visible ~= plan.source.visible then
      recover_error("preparation did not preserve native work; reload the original copy")
    end
  end
  if storage[KEY] ~= preparation.prior_state or storage[OWNER_KEY] ~= nil then
    recover_error("worker history changed during preparation; reload the original copy")
  end
  storage[KEY] = preparation.record
  reconnect(preparation.record)
end

local function prepare(route, before_apply)
  local preparation, message = plan_preparation(route)
  if not preparation then return false, message end
  apply_preparation(preparation, before_apply)
  return true, "Prepared " .. #preparation.forces .. " forces. Save this COPY under a new name, exit immediately, then add the provider without changing MIR settings."
end

function M.prepare(route) return prepare(route) end

local function resume(force, route, before_apply)
  local state = checked_state()
  if not state or state.schema ~= 2 or state.kind ~= "prepared" then recover_error("no prepared work exists") end
  local all = prepared_current(state, fact(route))
  local selected, position
  for index, item in ipairs(all) do if item.force == force then selected, position = item, index; break end end
  if not selected then recover_error("requested prepared force is unavailable") end
  local frame, record = selected.frame, selected.record
  if frame.occurrences > 0 then return false, "Preserved worker work is already queued."
  elseif not record.pending or frame.saved_progress <= 0 then recover_error("no detached partial worker work remains")
  elseif not frame.enabled then recover_error("preserved worker work retains its original disabled flag") end
  requeueable(force, frame)
  for _, prerequisite in pairs(frame.technology.prerequisites or {}) do
    if not prerequisite.researched then recover_error("preserved worker prerequisite is unavailable") end
  end
  local expected = frame_values(frame)
  expected.queue[#expected.queue + 1] = recovery.id
  if not expected.current then
    -- An empty queue starts the parked level as active research.
    expected.current, expected.current_progress = recovery.id, expected.saved_progress
    expected.saved_progress = 0
  end
  expected.queued_saved[recovery.id] = expected.saved_progress
  local levels = planned_queue_levels(force, expected.queue, true)
  local bonus = native_bonus(force)
  if before_apply then before_apply() end
  assign_queue(force, expected, expected.queue, nil, nil, levels, "resumed worker queue changed native work")
  local settled = prepared_current(state, fact(route))[position]
  if storage[KEY] ~= state or not settled or settled.force ~= force or settled.record ~= record
      or not same_queue_work(expected, settled.frame) or native_bonus(force) ~= bonus
      or not equal_plain(technology_values(expected), technology_values(settled.frame)) then
    recover_error("resumed worker queue changed native work; reload the original copy")
  end
  return true, "Queued the preserved worker partial work for force " .. force.name .. "."
end

function M.resume(force, route) return resume(force, route) end

local function parked_provider_route_settings(saved, route)
  if not equal_plain(saved.route, copy(route))
      or not same_worker_configuration(checked_worker_configuration(saved.settings), relevant_worker_configuration()) then
    recover_error("parked provider research no longer matches its route or settings")
  end
end

local function parked_provider_checkpoint(route)
  local saved = storage[REMOVAL_KEY]
  if type(saved) ~= "table" or saved.schema ~= 2 or getmetatable(saved) ~= nil then
    recover_error("invalid parked provider research")
  end
  fields(saved, {schema=true, route=true, providers=true, technologies=true, settings=true, forces=true})
  if type(saved.route) ~= "table" or getmetatable(saved.route) ~= nil
      or type(saved.providers) ~= "table" or getmetatable(saved.providers) ~= nil
      or type(saved.technologies) ~= "table" or getmetatable(saved.technologies) ~= nil
      or type(saved.forces) ~= "table" or getmetatable(saved.forces) ~= nil then
    recover_error("invalid parked provider research")
  end
  checked({schema=1, route=saved.route}, true)
  parked_provider_route_settings(saved, route)

  local names, providers, max_levels = provider_checkpoint_scope(route)
  for name, version in pairs(saved.providers) do
    if not providers[name] or type(version) ~= "string" or version == "" or script.active_mods[name] ~= version then
      recover_error("parked provider version changed: " .. tostring(name))
    end
    providers[name] = nil
  end
  if next(providers) then recover_error("parked provider version is unavailable") end
  for _, name in ipairs(names) do
    if not provider_research_matches(name, saved.technologies[name]) then
      recover_error("parked provider research contract changed: " .. name)
    end
  end
  for name in pairs(saved.technologies) do
    if not max_levels[name] then recover_error("parked provider research has an unknown technology: " .. tostring(name)) end
  end
  return saved, max_levels
end

local function parked_provider_force(saved, max_levels, index)
  local pending = saved.forces[index]
  if type(pending) ~= "table" or getmetatable(pending) ~= nil then
    recover_error("parked provider research has an invalid force record")
  end
  fields(pending, {name=true, queue=true, technologies=true})
  if type(pending.name) ~= "string" or pending.name == "" or type(pending.queue) ~= "table"
      or getmetatable(pending.queue) ~= nil or type(pending.technologies) ~= "table"
      or getmetatable(pending.technologies) ~= nil then recover_error("parked provider research has an invalid force record") end
  local queue_names = {}
  for key in pairs(pending.queue) do
    if not integer(key) or key > #pending.queue then recover_error("parked provider research has an invalid queue") end
  end
  for _, name in ipairs(pending.queue) do
    if type(name) ~= "string" or name == "" then recover_error("parked provider research has an invalid queue") end
    queue_names[name] = true
  end
  local parked = 0
  for name, row in pairs(pending.technologies) do
    local terms = saved.technologies[name]
    fields(row, {next_level=true, researched=true, enabled=true, visible=true, saved_progress=true, count=true})
    if not max_levels[name] or not terms or not integer(row.next_level) or row.next_level < terms.first_level
        or row.next_level > terms.max_level + 1 or type(row.researched) ~= "boolean"
        or type(row.enabled) ~= "boolean" or type(row.visible) ~= "boolean"
        or not progress(row.saved_progress) or not integer(row.count) or not queue_names[name] then
      recover_error("parked provider research has an invalid technology record: " .. tostring(name))
    end
    parked = parked + 1
  end
  if parked == 0 then recover_error("parked provider research has no provider work") end
  return pending
end

-- A published pre-5.0.35 merge could leave a parked-provider record after
-- the source force was destroyed. It is safe to supersede that record only
-- when every row still refers to a force that no longer exists by either
-- saved identity. The same reader protects ordinary provider resumption.
local function stale_parked_provider_removal(route)
  local saved, max_levels = parked_provider_checkpoint(route)
  local names, rows = {}, 0
  for index in pairs(saved.forces) do
    if not integer(index) then recover_error("parked provider research has an invalid force index") end
    local pending = parked_provider_force(saved, max_levels, index)
    if names[pending.name] then recover_error("parked provider research has duplicate force identities") end
    names[pending.name], rows = true, rows + 1
    if game.forces[index] ~= nil or game.forces[pending.name] ~= nil then
      recover_error("resume pending provider research before preparing another removal")
    end
  end
  if rows == 0 then recover_error("parked provider research has no force records") end
  return saved
end

local function prepare_provider_removal(route, before_apply)
  if storage[DEFERRED_KEY] ~= nil then recover_error("recovery needs the original save before the uncertain worker import") end
  if not route then recover_error("provider removal preparation requires the provider to be installed") end
  local pending = storage[REMOVAL_KEY]
  local stale = type(pending) == "table" and pending.schema == 2 and stale_parked_provider_removal(route) or nil
  if storage[REMOVAL_KEY] ~= nil and pending ~= stale then
    recover_error("cancel the existing removal preparation before recording another")
  end
  local _, owned, items = retired_provider_current(nil, route)
  local prior = checked_state()
  if not prior or prior.kind ~= "prepared" or prior.phase ~= "provider"
      or not same_fact(prior.current, owned.current) or prior.contract ~= owned.contract then
    recover_error("provider work has no matching native owner and preserved-work record")
  end
  prepared_current(prior, owned.current)
  local active = script.active_mods
  if active[MIR] ~= target.distribution_version or not engine_checkpoint.engine_patch(target.id, active.base) or not tick(game.tick)
      or type(game.tick_paused) ~= "boolean" or game.tick_paused and game.ticks_to_run ~= 0 then
    recover_error("cannot record provider work during an unverified package, engine or stepping state")
  end

  local names, providers = provider_checkpoint_scope(route)
  for name in pairs(providers) do
    local version = active[name]
    if type(version) ~= "string" or version == "" then recover_error("provider version is unavailable: " .. name) end
    providers[name] = version
  end
  local contracts = {}
  for _, name in ipairs(names) do contracts[name] = provider_research_contract(name) end

  local checkpoint = {schema=1, tick=game.tick, was_paused=game.tick_paused, mir=active[MIR], base=active.base,
    providers=providers, route=copy(route), contract=owned.contract, settings=relevant_worker_configuration(),
    technologies=contracts, forces={}}
  for _, item in ipairs(items) do
    local force, rows = item.force, {}
    for _, name in ipairs(names) do
      local frame = name == recovery.canonical and item.public or snapshot(force, name, item.public)
      local count = frame.count
      if type(count) ~= "number" or count <= 0 or count > 4294967295 or count ~= math.floor(count) then
        recover_error("provider research price is unavailable: " .. name)
      end
      rows[name] = technology_values(frame)
    end
    checkpoint.forces[force.index] = {name=force.name, technologies=rows, bonus=item.bonus,
      gate_paid=item.gate_paid, native_holder=technology_values(item.owner), preserved_holder=technology_values(item.private),
      current=item.public.current, current_progress=item.public.current_progress,
      queue=clone(item.public.queue), queued_saved=clone(item.public.queued_saved)}
  end
  if not next(checkpoint.forces) then recover_error("no native forces are available for provider preparation") end

  -- The live native frame remains the authority until the save is put aside.
  -- Stop movement between recording the frame and saving this prepared copy.
  before_apply()
  if storage[REMOVAL_KEY] ~= pending then recover_error("parked provider research changed during removal preparation") end
  game.tick_paused = true
  storage[REMOVAL_KEY] = checkpoint
  return true, "Recorded provider research in this paused copy. Save it under a new name and keep the original."
end

local function cancel_provider_removal(before_apply)
  local checkpoint = storage[REMOVAL_KEY]
  if checkpoint == nil then return false, "There is no provider removal preparation to cancel." end
  if type(checkpoint) ~= "table" or checkpoint.schema ~= 1 or not tick(checkpoint.tick)
      or type(checkpoint.was_paused) ~= "boolean" then recover_error("invalid provider removal preparation") end
  if checkpoint.detached ~= nil then recover_error("the checkpoint retains archived research after provider removal") end
  before_apply()
  storage[REMOVAL_KEY] = nil
  if game.tick == checkpoint.tick and game.tick_paused and game.ticks_to_run == 0 and not checkpoint.was_paused then
    game.tick_paused = false
  end
  return true, "Cancelled the provider removal preparation."
end

local function resume_provider_queue(force, route, before_apply)
  retired_provider_current(nil, route)
  local saved, max_levels = parked_provider_checkpoint(route)
  local pending = parked_provider_force(saved, max_levels, force.index)
  if pending.name ~= force.name then
    recover_error("parked provider research no longer matches its force or settings")
  end
  local live = snapshot(force, recovery.id)
  local frames = {}
  for name, previous in pairs(pending.technologies) do
    local frame = snapshot(force, name, live)
    local observed = technology_values(frame)
    observed.enabled = previous.enabled
    if frame.occurrences ~= 0 or not equal_plain(observed, previous) then
      recover_error("parked provider research changed: " .. name)
    end
    frames[name] = frame
  end
  local plan, problem = provider_queue.plan_resume(force.technologies, live, pending, frames)
  if not plan then recover_error(problem) end
  if plan.waiting then return false, plan.waiting end
  local levels = planned_queue_levels(force, plan.queue.queue, true)
  local bonus = native_bonus(force)
  -- Queue setters can run callbacks. Keep the admitted archive separate from
  -- the live row we will retire after observing the complete native result.
  local admitted = clone(pending)
  before_apply()
  for name, frame in pairs(frames) do frame.technology.enabled = admitted.technologies[name].enabled end
  assign_queue(force, plan.queue, plan.queue.queue, nil, nil, levels, "resumed provider queue changed native work")
  local settled = snapshot(force, recovery.id)
  if not same_queue_work(plan.queue, settled) or native_bonus(force) ~= bonus then
    recover_error("resumed provider queue changed native work; reload the original copy")
  end
  for name, previous in pairs(admitted.technologies) do
    local actual = snapshot(force, name, settled)
    local observed = technology_values(actual)
    if actual.current == name then observed.saved_progress = actual.current_progress end
    if not equal_plain(observed, previous) or actual.occurrences ~= plan.occurrences[name] then
      recover_error("resumed provider technology changed: " .. name)
    end
  end
  if storage[REMOVAL_KEY] ~= saved or saved.forces[force.index] ~= pending or not equal_plain(pending, admitted) then
    recover_error("parked provider research history changed during resumption; reload the original copy")
  end
  clear_parked_provider_force(saved, force.index)
  return true, "Restored the parked provider research queue."
end

M.command_help = {"mir-command.worker-storage-recovery"}

function M.command(command, route)
  command = command or {}
  local player = command.player_index and game.get_player(command.player_index)
  local function reply(text)
    if player then player.print(text)
    elseif log then log(type(text) == "string" and "[MIR worker recovery] " .. text or text) end
  end
  if command.player_index and (not player or player.admin ~= true) then reply("Only an administrator or server may change worker research."); return end
  local operation, name = tostring(command.parameter or ""):match("^%s*(%S+)%s*(.-)%s*$")
  local ok, result, message
  -- A refusal before application is a normal command reply. Native setters
  -- cannot be rolled back here: a later failure must stop the script rather
  -- than return to a running game with a partially transferred frame.
  local applying = false
  local function before_apply() applying = true end
  if operation == "prepare" and name == "" then ok, result, message = pcall(prepare, route, before_apply)
  elseif operation == "prepare-removal" and name == "" then ok, result, message = pcall(prepare_provider_removal, route, before_apply)
  elseif operation == "cancel-removal" and name == "" then ok, result, message = pcall(cancel_provider_removal, before_apply)
  elseif operation == "resume" then
    local force_name = name ~= "" and name or player and player.force.name
    if not force_name then reply("Use /mir-worker-storage-recovery resume <force-name> on the server."); return end
    local force = game.forces[force_name]
    if not force then reply("Unknown force: " .. force_name); return end
    local saved = storage[REMOVAL_KEY]
    local pending = type(saved) == "table" and saved.schema == 2 and type(saved.forces) == "table" and saved.forces[force.index]
    ok, result, message = pcall(pending and resume_provider_queue or resume, force, route, before_apply)
  else reply(M.command_help); return end
  if not ok and applying then
    error("MIR worker recovery failed after native changes began; reload the original protected save COPY"
      .. " before trying recovery again: " .. tostring(result), 0)
  end
  reply(ok and message or tostring(result))
  return applying
end

local function actual_record(force)
  local frame = snapshot(force, recovery.id)
  return {next_level=frame.next_level, limit=frame.next_level + frame.allowance - 1,
    pending=frame.allowance > 0, enabled=frame.enabled, visible=frame.visible}
end

function M.on_force_created(event)
  local force = event and event.force
  if not force then return end
  if deferred then
    M.invalidate_external_default_resume(force.index)
    M.reconcile_deferred_force(force)
    return
  end
  private_contract()
  local state = checked_state()
  local technology = force.technologies and force.technologies[recovery.id]
  if not technology or technology.level ~= 4 or technology.researched ~= false or technology.saved_progress ~= 0
      or type(technology.enabled) ~= "boolean" or type(technology.visible_when_disabled) ~= "boolean" then
    recover_error("new force has unknown private worker investment")
  end
  if force.current_research and force.current_research.name == recovery.id then recover_error("new force has private current work") end
  for _, queued in ipairs(observed_queue(force)) do
    if queued.name == recovery.id then recover_error("new force has private queued work") end
  end
  technology.enabled, technology.visible_when_disabled = false, false
  if state and state.schema == 2 and state.kind == "prepared" then state.forces[force.index] = actual_record(force); reconnect(state) end
end

function M.on_force_reset(event)
  M.on_force_created(event)
end

function M.on_forces_merged(event)
  if deferred then
    M.invalidate_external_default_resume(event and event.source_index)
    return
  end
  local state = checked_state()
  local destination = event and event.destination
  if not state or state.schema ~= 2 or state.kind ~= "prepared" or not destination then return end
  local index = destination.index
  local record = state.forces[index]
  -- The next-tick check owns an unsettled queue. Keep its original paid limit
  -- until it can inspect the surviving force's completed native queue.
  if not record or record.queue_tick == nil then
    record = actual_record(destination)
  end
  state.forces[event.source_index] = nil
  state.forces[index] = record
  reconnect(state)
end

local function prepared_work_frame(force, record, finished_context, advanced, queued_observation)
  local frame = snapshot(force, recovery.id, nil, finished_context, queued_observation)
  if frame.next_level ~= record.next_level + (advanced and 1 or 0)
      or frame.next_level > record.limit + 1 or frame.enabled ~= record.enabled or frame.visible ~= record.visible then
    recover_error("private worker completion/history changed unexpectedly")
  end
  return frame
end

local function settle_prepared_work(state, force, record, frame, finished_context)
  local remaining = math.min(frame.allowance, math.max(0, record.limit - frame.next_level + 1))
  local limit = frame.next_level + remaining - 1
  local has_work = remaining > 0
  local enabled, visible = has_work and record.enabled, record.visible
  local force_index = force.index
  local previous_owner = owned_queue_force
  owned_queue_force = force_index
  local queue_changed = false
  local ok, message = pcall(function()
    if not has_work then
      queue_changed = caps.remove_unavailable_from_queue(force, {[recovery.id]=true}).queue_changed
      frame.technology.enabled = false
    else
      local _, result = caps.reconcile(force, {[recovery.id]=limit}, {})
      queue_changed = result.queue_changed
    end
    frame.technology.visible_when_disabled = visible
  end)
  owned_queue_force = previous_owner
  if not ok then error(message, 0) end
  if storage[KEY] ~= state or state.forces[force_index] ~= record then
    recover_error("private worker history changed during owned queue mutation")
  end
  local settled = snapshot(force, recovery.id, nil, finished_context and not queue_changed)
  if settled.technology ~= frame.technology or settled.next_level ~= frame.next_level
      or settled.enabled ~= enabled or settled.visible ~= visible then
    recover_error("private worker frame changed during owned queue mutation")
  end
  record.next_level, record.limit, record.pending, record.enabled = frame.next_level, limit, has_work, enabled
  record.queue_tick = nil
  reconnect(state)
  return true
end

function M.prepared_queue_pending()
  return queue_settlement_pending
end

function M.on_prepared_queue_tick(event)
  if not queue_settlement_pending then return end
  if not event or not tick(event.tick) then recover_error("private worker queue settlement has no native tick") end
  local state = checked_state()
  local items, live = {}, {}
  for _, force in ipairs(forces()) do
    local record = state.forces[force.index]
    live[force.index] = true
    if record and record.queue_tick and record.queue_tick < event.tick then
      items[#items + 1] = {force=force, record=record, frame=prepared_work_frame(force, record)}
    end
  end
  for index, record in pairs(state.forces) do
    if record.queue_tick and not live[index] then recover_error("private worker queue settlement force is missing") end
  end
  for index, item in ipairs(items) do
    if storage[KEY] ~= state or state.forces[item.force.index] ~= item.record then
      recover_error("private worker history changed before queue settlement")
    end
    if item.record.queue_tick and item.record.queue_tick < event.tick then
      local frame = index == 1 and item.frame or prepared_work_frame(item.force, item.record)
      settle_prepared_work(state, item.force, item.record, frame)
    end
  end
end

function M.on_research_event(event, finished)
  if not pending then return false end
  local force = event and (event.force or event.research and event.research.force)
  if not force or owned_queue_force == force.index or M.default_owner_mutating(event) then return false end
  local state = checked_state()
  if not state or state.kind ~= "prepared" then return false end
  local record = state.forces[force.index]
  if not record then recover_error("research force has no prepared private history") end
  local private = event.research and event.research.name == recovery.id
  if not record.pending and not private then return false end
  if finished and not private and record.queue_tick ~= nil then return false end
  local events = defines and defines.events
  local queued_observation = not finished and events and event.name ~= nil
    and event.name == events.on_research_queued and event.research and event.research.force == force
  local finished_context = finished == true and event.research and event.research.force
    and event.research.force.index == force.index
  local frame = prepared_work_frame(force, record, finished_context, finished and private, queued_observation)
  if queued_observation then return false end
  if not finished and event.name ~= nil and events
      and (event.name == events.on_research_started or event.name == events.on_research_cancelled) then
    -- Factorio starts the first new entry before appending the remaining
    -- entries of a replaced queue. Retiring a missing holder then prevents
    -- Factorio from appending it. Read that queue after the native update.
    if record.queue_tick or frame.allowance == record.limit - record.next_level + 1 then return false end
    if not tick(event.tick) then recover_error("private worker queue event has no native tick") end
    record.queue_tick, queue_settlement_pending = event.tick, true
    return true
  end
  return settle_prepared_work(state, force, record, frame, finished_context)
end

return M
