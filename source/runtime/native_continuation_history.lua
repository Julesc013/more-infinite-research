-- Durable, no-tick custody for the shared numbered native continuations.
--
-- Data stage has already admitted the present route.  That says nothing
-- about an invested predecessor from a previous mod selection, so this
-- module retains a small observation made while that selection is live.
-- It never sets a research level, writes a queue, or changes an effect.  A
-- changed route without historical evidence records the destination alone.
--
-- Worker robot storage deliberately stays with runtime.worker_robot_storage:
-- it has paid-work and native-bonus obligations this identity guard must not
-- duplicate.
local queue = require("research.native_research_queue")
local chain = require("compatibility.native_continuation_chain")
local historical_contracts = require("compatibility.historical_continuations")
local stock_base_21059_contract = require("compatibility.stock_base_21059_contract")
local configuration_context = require("runtime.configuration_change_context")
local outcome = require("runtime.migration_outcome")
local target = require("platform.target")

local M = {key="mir_native_continuation_history"}
local MIR, MAX = "more-infinite-research", 4294967295
local EXCLUDED = { ["worker-robots-storage"] = true }
-- The historical worker engine readers are modern-target-only.  Bootstrap
-- supplies their exact classification predicate after it has selected the
-- modern target, keeping this common reader free of a reduced-edition
-- dependency on the worker checkpoint implementation.
local established_worker_bridge_predicate

local function fail(reason)
  error("MIR cannot safely change native continuation ownership on this existing save: " .. reason
    .. "; keep the protected original COPY", 3)
end

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

local function integer(value)
  return finite(value) and value >= 1 and value <= MAX and value == math.floor(value)
end

local function tick(value)
  return finite(value) and value >= 0 and value == math.floor(value)
end

local function progress(value)
  return finite(value) and value >= 0 and value < 1
end

local function plain_string(value, label)
  if type(value) ~= "string" or value == "" or #value > 256 then fail("invalid " .. label) end
  return value
end

local function copy(value)
  if type(value) ~= "table" then return value end
  local out = {}
  for key, item in pairs(value) do out[key] = copy(item) end
  return out
end

local function equal(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) ~= "table" then return left == right end
  for key, item in pairs(left) do if not equal(item, right[key]) then return false end end
  for key, item in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function field(value, name, label)
  local ok, item = pcall(function() return value[name] end)
  if not ok then fail(label .. " is unavailable") end
  return item
end

local function dense(values, label, limit)
  if type(values) ~= "table" then fail("invalid " .. label) end
  local size, count = #values, 0
  if limit ~= nil and size > limit then fail("too many " .. label) end
  for index in pairs(values) do
    if type(index) ~= "number" or index < 1 or index > size or index ~= math.floor(index) then
      fail("incomplete " .. label)
    end
    count = count + 1
  end
  if count ~= size then fail("incomplete " .. label) end
  return size
end

local function scalar_effects(value, name)
  local size = dense(value or {}, name .. " effects")
  local out = {}
  for index = 1, size do
    local effect = value[index]
    if type(effect) ~= "table" then fail("invalid " .. name .. " effect") end
    local item, fields = {}, 0
    for key, scalar in pairs(effect) do
      if type(key) ~= "string" or key == "" or #key > 96 then fail("invalid " .. name .. " effect field") end
      if type(scalar) ~= "string" and type(scalar) ~= "boolean" and not finite(scalar) then
        fail("unsupported " .. name .. " effect field")
      end
      fields = fields + 1
      item[key] = scalar
    end
    if type(item.type) ~= "string" or item.type == "" then fail("invalid " .. name .. " effect type") end
    out[index] = item
  end
  return out
end

local function ingredients(value, name)
  local size = dense(value, name .. " science")
  if size == 0 then fail("missing " .. name .. " science") end
  local out, seen = {}, {}
  for index = 1, size do
    local input = value[index]
    local science = type(input) == "table" and (input.name or input[1])
    local amount = type(input) == "table" and (input.amount or input[2])
    if type(science) ~= "string" or science == "" or seen[science]
        or not finite(amount) or amount <= 0 or amount ~= math.floor(amount) then
      fail("invalid " .. name .. " science")
    end
    seen[science], out[index] = true, {name=science, amount=amount}
  end
  return out
end

local function prerequisites(value, name)
  if value == nil then return {} end
  if type(value) ~= "table" and type(value) ~= "userdata" then fail("invalid " .. name .. " prerequisites") end
  local out, count = {}, 0
  for key, row in pairs(value) do
    local prerequisite = type(row) == "string" and row or type(row) == "table" and row.name
    if type(prerequisite) ~= "string" or prerequisite == "" then
      prerequisite = type(key) == "string" and key or nil
    end
    if type(prerequisite) ~= "string" or prerequisite == "" or out[prerequisite] then
      fail("invalid " .. name .. " prerequisite")
    end
    count = count + 1
    out[prerequisite] = true
  end
  return out
end

local function creator_for(creators, name, modern, saved_name)
  if not modern then return nil end
  local creator = type(creators) == "table" and creators[name] or nil
  if creator == nil and saved_name then
    -- The current compact route export deliberately contains only its active
    -- terminal terms.  A persisted predecessor is nevertheless one exact
    -- known name, so query only that history record; never enumerate a
    -- prototype map to reconstruct an old namespace.
    local read = prototypes and prototypes.get_history
    if type(read) == "function" then
      local history = read("technology", name)
      creator = type(history) == "table" and history.created or nil
    end
  end
  if type(creator) ~= "string" or creator == "" or #creator > 256 then
    fail("missing native creator for " .. name)
  end
  return creator
end

local function live_technologies()
  if prototypes and prototypes.technology then return prototypes.technology end
  if game and game.technology_prototypes then return game.technology_prototypes end
  fail("native technology prototypes are unavailable")
end

-- Older target engines do not expose every current technology flag.  Keep an
-- explicit availability bit: absence is a valid old capability, whereas a
-- later appearance/disappearance or a readable value change is a route-term
-- change and cannot be mistaken for identical economics.
local function optional_flag(prototype, key, name)
  local readable, value = pcall(function() return prototype[key] end)
  if not readable or value == nil then return {available=false} end
  if type(value) ~= "boolean" then fail("invalid native " .. key .. " for " .. name) end
  return {available=true, value=value}
end

local function term(name, creators, modern, saved_name)
  local prototype = live_technologies()[name]
  if prototype == nil then fail("native technology is unavailable: " .. name) end
  local level, maximum = field(prototype, "level", name), field(prototype, "max_level", name)
  if not integer(level) or not integer(maximum) or maximum < level then fail("invalid native bounds for " .. name) end
  local count, formula = field(prototype, "research_unit_count", name), field(prototype, "research_unit_count_formula", name)
  -- Runtime prototypes can expose an evaluated number alongside the authored
  -- formula.  The formula is the durable payable term; never reject it or
  -- snapshot a level-dependent evaluation as though it were a fixed price.
  if formula ~= nil then
    if type(formula) ~= "string" or formula == "" or #formula > 1024 then
      fail("invalid native research formula for " .. name)
    end
    count = nil
  elseif not integer(count) then
    fail("missing native research count for " .. name)
  end
  local energy = field(prototype, "research_unit_energy", name)
  if not finite(energy) or energy <= 0 then fail("invalid native research energy for " .. name) end
  local flags = {enabled=optional_flag(prototype, "enabled", name),
    visible_when_disabled=optional_flag(prototype, "visible_when_disabled", name),
    hidden=optional_flag(prototype, "hidden", name)}
  if modern then flags.ignore_tech_cost_multiplier = optional_flag(prototype, "ignore_tech_cost_multiplier", name) end
  return {name=name, level=level, max_level=maximum, creator=creator_for(creators, name, modern, saved_name),
    count=count, formula=formula, energy=energy,
    effects=scalar_effects(field(prototype, "effects", name), name),
    ingredients=ingredients(field(prototype, "research_unit_ingredients", name), name),
    prerequisites=prerequisites(field(prototype, "prerequisites", name), name), flags=flags}
end

local function endpoint(route, family, reject)
  reject = reject or fail
  if type(route) ~= "table" or type(route.owned) ~= "boolean" or not integer(route.level)
      or type(route.technology) ~= "string" or route.technology ~= family .. "-" .. route.level
      or type(route.finite) ~= "table" then reject("invalid current route for " .. family) end
  return route
end

local function selected_routes(routes, include_worker)
  if routes == nil then return {}, 0 end
  if type(routes) ~= "table" then fail("invalid current routes") end
  local selected, count = {}, 0
  for family, route in pairs(routes) do
    if type(family) ~= "string" or family == "" then fail("invalid native family") end
    if include_worker or not EXCLUDED[family] then
      selected[family], count = endpoint(route, family), count + 1
      if count > 6 then fail("too many native continuation families") end
    end
  end
  return selected, count
end

local function route_snapshot(routes, creators, modern, include_worker, reduced_bounds)
  local selected, count = selected_routes(routes, include_worker)
  local snapshot = {schema=1, routes={}, terms={}}
  for family, route in pairs(selected) do
    local finite_rows, size = {}, dense(route.finite, family .. " finite chain")
    local previous, next_level
    for index = 1, size do
      local stage = route.finite[index]
      if type(stage) ~= "table" or type(stage.name) ~= "string" or not integer(stage.max_level) then
        fail("invalid finite route for " .. family)
      end
      local observed = term(stage.name, creators, modern)
      if observed.max_level ~= stage.max_level or observed.creator == MIR then
        fail("finite native terms changed for " .. stage.name)
      end
      if next_level ~= nil and observed.level ~= next_level or observed.max_level < observed.level then
        fail("disconnected finite route for " .. family)
      end
      snapshot.terms[stage.name], finite_rows[index] = observed, {name=stage.name, max_level=stage.max_level}
      previous, next_level = stage.name, stage.max_level + 1
    end
    if route.predecessor ~= previous or next_level ~= nil and route.level ~= next_level
        or route.owned and previous == nil then fail("disconnected current route for " .. family) end
    local observed = term(route.technology, creators, modern)
    if observed.level ~= route.level or not reduced_bounds and observed.max_level ~= MAX
        or modern and (observed.creator == MIR) ~= route.owned then
      fail("native endpoint terms changed for " .. family)
    end
    if route.predecessor ~= nil and observed.prerequisites[route.predecessor] ~= true then
      fail("native endpoint lost its predecessor for " .. family)
    end
    snapshot.terms[route.technology] = observed
    snapshot.routes[family] = {technology=route.technology, level=route.level, predecessor=route.predecessor,
      owned=route.owned, finite=finite_rows}
  end
  return snapshot, count
end

local function current_snapshot(routes, creators)
  return route_snapshot(routes, creators, true, false, false)
end

-- F100/F110 have no prototype creation history or ModData route transport.
-- At their lifecycle boundaries alone, inspect the six explicit numbered
-- namespaces in the live prototype table.  A foreign finite stage can move
-- MIR's output above its old nominal identity, and a configured cap can make
-- MIR's endpoint finite, so the historical contract is only the bounded set
-- of prefixes -- never an assertion that its nominal endpoint is live.
-- Earlier reduced editions have no such shared-route runtime and deliberately
-- do not import this reader.  The projection below is purposefully tiny: it
-- translates the runtime numeric infinity sentinel, then delegates all
-- connected-interval, gap, overlap, and post-infinite decisions to the same
-- reader that admitted these six families at data stage.
local function reduced_inventory(contract)
  local prefixes, anchors, count = {}, {}, 0
  for _, row in ipairs(contract.rows) do
    local prefix = assert(row.id:match("^(.*%-)%d+$"), "MIR reduced continuation requires a numbered identity")
    local family = prefix:sub(1, -2)
    if anchors[prefix] ~= nil then fail("duplicate reduced native family") end
    prefixes[prefix], anchors[prefix], count = true, {family=family, nominal=row.level}, count + 1
  end
  if count ~= 6 then fail("incomplete reduced native continuation scope") end
  -- This is the only whole-prototype enumeration in this module and only runs
  -- from init/configuration, never from load or a tick callback.
  local projected = {}
  for name, prototype in pairs(live_technologies()) do
    if type(name) == "string" then
      for prefix in pairs(prefixes) do
        if name:sub(1, #prefix) == prefix then
        local actual, maximum = field(prototype, "level", name), field(prototype, "max_level", name)
        if not integer(actual) or not integer(maximum) or maximum < actual then
          fail("invalid reduced native bounds for " .. name)
        end
          projected[name] = {type="technology", name=name, level=actual,
            max_level=maximum == MAX and "infinite" or maximum}
        end
      end
    end
  end
  return chain.collect(projected, prefixes), anchors
end

local function reduced_snapshot(target_id)
  if target_id ~= "f100" and target_id ~= "f110" then fail("unsupported reduced continuation target") end
  local contract = historical_contracts.for_target(target_id)
  local indexes, anchors = reduced_inventory(contract)
  local routes = {}
  for prefix, anchor in pairs(anchors) do
    local observed = chain.resolve(indexes[prefix], prefix, 1, anchor.nominal, {finite_terminal=true})
    if observed == nil then fail("missing reduced native chain: " .. prefix .. "1") end
    local endpoint, finite = observed.infinite or observed.finite_terminal, {}
    for number = 1, #observed.stages - 1 do
      local stage = observed.stages[number]
      finite[number] = {name=stage.name, max_level=stage.max}
    end
    local previous = observed.stages[#observed.stages - 1]
    -- Reduced engines expose no creation-history API. The observed endpoint
    -- conveys its interval and terms, not a positive MIR ownership right.
    routes[anchor.family] = {technology=endpoint.name, level=endpoint.start,
      predecessor=previous and previous.name or nil, owned=false, finite=finite}
  end
  local snapshot, count = route_snapshot(routes, nil, false, true, true)
  if count ~= 6 then fail("incomplete reduced native continuation scope") end
  snapshot.target = target_id
  return snapshot, count
end

local function checked_snapshot(value, reject)
  reject = reject or fail
  if type(value) ~= "table" or value.schema ~= 1 or type(value.routes) ~= "table" or type(value.terms) ~= "table" then
    reject("invalid saved native continuation history")
  end
  -- Stored observations are always made by this module.  Re-run the compact
  -- structural checks against the plain saved form before trusting a marker.
  for family, route in pairs(value.routes) do
    if type(family) ~= "string" then reject("invalid saved native continuation family") end
    endpoint(route, family, reject)
    if type(value.terms[route.technology]) ~= "table" then reject("saved native endpoint terms are absent") end
    for _, stage in ipairs(route.finite) do
      if type(stage) ~= "table" or type(stage.name) ~= "string" or type(value.terms[stage.name]) ~= "table" then
        reject("saved finite terms are absent")
      end
    end
  end
  return value
end

-- Factorio 2.x exposes durable mod state as `storage`; the historical
-- reduced targets expose the same state through `global`.  Pick exactly one
-- existing binding and never manufacture a transient fallback table: a lost
-- binding would turn an unverified destination into apparent first install.
local function durable_state()
  local value = rawget(_G, "storage")
  if value == nil then value = rawget(_G, "global") end
  if type(value) ~= "table" then fail("native continuation storage is unavailable") end
  return value
end

local function state(reject)
  reject = reject or fail
  local value = durable_state()[M.key]
  if value == nil then return nil end
  if type(value) ~= "table" or value.schema ~= 1 then reject("unsupported native continuation history") end
  if value.kind == "current" then
    if value.prepared ~= nil or value.snapshot == nil then reject("invalid saved native continuation history") end
  elseif value.kind == "prepared" then
    if value.snapshot == nil or type(value.families) ~= "table" or not tick(value.tick)
        or type(value.was_paused) ~= "boolean" or type(value.sources) ~= "table" or type(value.forces) ~= "table" then
      reject("invalid native continuation preparation")
    end
    for index, frame in pairs(value.forces) do
      if not integer(index) or type(frame) ~= "table" or type(frame.name) ~= "string" or type(frame.rows) ~= "table" then
        reject("invalid saved native force observation")
      end
      for name, row in pairs(frame.rows) do
        if type(name) ~= "string" or type(row) ~= "table" then reject("invalid saved native technology observation") end
      end
    end
  else
    reject("invalid saved native continuation history")
  end
  checked_snapshot(value.snapshot, reject)
  return value
end

local function active_mods()
  local current = script and script.active_mods
  if type(current) ~= "table" then fail("active mod selection is unavailable") end
  return current
end

local function relevant_sources(snapshot)
  local active, values, count = active_mods(), {}, 0
  for _, observed in pairs(snapshot.terms) do
    local creator = observed.creator
    if creator ~= nil and values[creator] == nil then
      local version = active[creator]
      if type(version) ~= "string" or version == "" then fail("native creator version is unavailable: " .. creator) end
      values[creator], count = version, count + 1
    end
  end
  return values
end

local function force_rows()
  -- Factorio's force and technology collections are LuaCustomTable
  -- userdata. Their documented pairs/index operations, not type(table),
  -- are the observation boundary (as in the existing native credit owner).
  if not game or not game.forces then fail("native forces are unavailable") end
  local rows = {}
  for _, force in pairs(game.forces) do
    if force and field(force, "valid", "native force") ~= false then
      if not integer(field(force, "index", "native force")) then fail("invalid native force") end
      rows[#rows + 1] = force
    end
  end
  table.sort(rows, function(left, right) return left.index < right.index end)
  if #rows == 0 then fail("no native forces are available") end
  return rows
end

local function read_saved_progress(force, technology, name)
  local selection = script and script.active_mods
  local base = type(selection) == "table" and selection.base
  local legacy = type(base) == "string" and base:match("^1%.[01]%.") ~= nil
  local readable, saved
  if legacy then
    -- F100/F110 expose progress through LuaForce.  Probe only that documented
    -- surface: an absent modern property on an old LuaObject is not evidence
    -- of unavailable work.
    readable, saved = pcall(function()
      local reader = force.get_saved_technology_progress
      if type(reader) ~= "function" then error("reader unavailable") end
      return reader(technology)
    end)
  else
    -- Modern engines expose the durable row field directly.  `nil` is the
    -- documented no-saved-work value on either supported API.
    readable, saved = pcall(function() return technology.saved_progress end)
  end
  if not readable then fail("saved native progress is unavailable: " .. name) end
  if saved == nil then saved = 0 end
  if not progress(saved) then fail("invalid native force technology: " .. name) end
  return saved
end

-- A local inspection must not read the migration ledger or create a marker.
-- The active and durable fields may describe the same work. Never add them.
function M.observe_progress(force, technology)
  local current = force.current_research
  if current ~= nil then
    if current.valid == false or type(current.name) ~= "string" or current.name == "" then return nil end
    if current.name == technology.name then
      if current.level ~= technology.level then return nil end
      local value = force.research_progress
      if progress(value) then return value, true end
      return nil
    end
  end
  return read_saved_progress(force, technology, technology.name), false
end

local function queue_frame(force)
  local native, reason = queue.validate(field(force, "research_queue", "native queue"), 1000)
  if not native then fail(reason) end
  local current = field(force, "current_research", "native research")
  local research_progress = field(force, "research_progress", "native research progress")
  if not progress(research_progress) then fail("native research progress is invalid") end
  local frame = {queue={}, current=current and {name=current.name, level=current.level} or false, progress=research_progress}
  if current ~= nil and (type(current.name) ~= "string" or not integer(current.level)) then fail("native current research is invalid") end
  if (#native == 0) ~= (current == nil) or current and (native[1] == nil or native[1].name ~= current.name) then
    fail("native current research disagrees with the queue")
  end
  for index, technology in ipairs(native) do
    local name, level = technology and technology.name, technology and technology.level
    if type(name) ~= "string" or not integer(level) then fail("invalid native queued research") end
    local saved = read_saved_progress(force, technology, name)
    frame.queue[index] = {name=name, level=level, saved=saved}
  end
  return frame
end

local function selected_names(snapshot, families)
  local names = {}
  for family in pairs(families) do
    local route = snapshot.routes[family]
    if route == nil then fail("prepared family is unavailable: " .. family) end
    names[route.technology] = true
    for _, stage in ipairs(route.finite) do names[stage.name] = true end
  end
  return names
end

local function technology_row(force, technologies, name, queue_observation, foreign)
  local technology = technologies[name]
  if technology == nil then return nil end
  local queued = 0
  for _, item in ipairs(queue_observation.queue) do if item.name == name then queued = queued + 1 end end
  local level, researched = field(technology, "level", name), field(technology, "researched", name)
  local saved = read_saved_progress(force, technology, name)
  if not integer(level) or type(researched) ~= "boolean" then fail("invalid native force technology: " .. name) end
  local row = {level=level, researched=researched, saved=saved,
    enabled=field(technology, "enabled", name), visible=field(technology, "visible_when_disabled", name),
    queued=queued, current=queue_observation.current and queue_observation.current.name == name or false,
    foreign=foreign == true}
  if type(row.enabled) ~= "boolean" or type(row.visible) ~= "boolean" then fail("invalid native force flags: " .. name) end
  return row
end

local function force_frame(force, snapshot, families)
  local technologies = field(force, "technologies", "native force technologies")
  if technologies == nil then fail("native force technologies are unavailable") end
  local names, rows = selected_names(snapshot, families), {}
  local queue_observation = queue_frame(force)
  for name in pairs(names) do
    local observed = snapshot.terms[name]
    local row = technology_row(force, technologies, name, queue_observation, observed.creator ~= nil and observed.creator ~= MIR)
    if row == nil then fail("native force technology is unavailable: " .. name) end
    rows[name] = row
  end
  return {index=field(force, "index", "native force"), name=field(force, "name", "native force"),
    queue=queue_observation.queue, current=queue_observation.current, progress=queue_observation.progress, rows=rows}
end

local function capture_forces(snapshot, families)
  local out = {}
  for _, force in ipairs(force_rows()) do
    local frame = force_frame(force, snapshot, families)
    if not integer(frame.index) or type(frame.name) ~= "string" or frame.name == "" then fail("invalid native force") end
    out[frame.index] = frame
  end
  return out
end

local function families(value, snapshot)
  local selected, count = {}, 0
  if value == nil then
    for family in pairs(snapshot.routes) do selected[family], count = true, count + 1 end
  else
  local size = dense(value, "prepared native families", 6)
    for index = 1, size do
      local family = value[index]
      if type(family) ~= "string" or selected[family] or snapshot.routes[family] == nil then
        fail("invalid prepared native family")
      end
      selected[family], count = true, count + 1
    end
  end
  if count == 0 then fail("no native continuation route is available") end
  return selected
end

local function same_sources(saved, event, reject)
  local active = active_mods()
  local changes = type(event) == "table" and event.mod_changes
  if type(changes) ~= "table" then reject("prepared native configuration event is unavailable") end
  for name, version in pairs(saved) do
    local current = active[name]
    local change = changes[name]
    if change == nil then
      if current ~= version then reject("prepared native creator selection changed: " .. tostring(name)) end
    elseif type(change) ~= "table" or change.old_version ~= version or change.new_version ~= current then
      reject("prepared native creator selection changed: " .. tostring(name))
    end
  end
end

local function same_prepared_queues(saved, snapshot, selected, reject)
  local present = capture_forces(snapshot, selected)
  for index, frame in pairs(saved) do
    local actual = present[index]
    if actual == nil or actual.name ~= frame.name or not equal(actual.queue, frame.queue)
        or not equal(actual.current, frame.current) or actual.progress ~= frame.progress then
      reject("prepared native queue or progress changed")
    end
  end
  return present
end

local function force_by_identity(index, name)
  for _, force in ipairs(force_rows()) do
    if force.index == index and force.name == name then return force end
  end
  return nil
end

local function uninvested_row(row, term, label, reject)
  if term == nil or row == nil or row.level ~= term.level or row.researched or row.saved ~= 0 or row.queued ~= 0 or row.current then
    reject("prepared native continuation has research or queued work: " .. label)
  end
end

local function empty_row(row, term, label, reject)
  uninvested_row(row, term, label, reject)
  -- Empty research is not proof of empty ownership. A force-specific
  -- disablement/visibility right must not disappear with an old identity.
  local flags = term.flags or {}
  local enabled, visible = flags.enabled, flags.visible_when_disabled
  if not enabled or enabled.available ~= true or not visible or visible.available ~= true
      or row.enabled ~= enabled.value or row.visible ~= visible.value then
    reject("prepared native continuation has non-default or unknown force flags: " .. label)
  end
end

local function bound_only_change(before, after)
  if before.max_level == after.max_level then return false end
  for key, value in pairs(before) do
    if key ~= "max_level" and not equal(value, after[key]) then return false end
  end
  for key in pairs(after) do
    if key ~= "max_level" and before[key] == nil then return false end
  end
  return true
end

local function selected_current_families(previous, current)
  local result = {}
  for family in pairs(previous.families) do
    if current.routes[family] ~= nil then result[family] = true end
  end
  return result
end

-- A paused original retains a complete old-force observation.  At the
-- destination, unchanged rows must still be precisely the old rows; only a
-- row whose old observation was genuinely empty may be removed, replaced, or
-- joined by a new identity.  No queue setter is needed or permitted here.
local function verify_prepared_transition(previous, current, creators, reject)
  local current_families = selected_current_families(previous, current)
  local present = same_prepared_queues(previous.forces, current, current_families, reject)
  for index, saved_force in pairs(previous.forces) do
    local actual = present[index]
    local force = force_by_identity(index, saved_force.name)
    if force == nil then reject("native force changed after preparation") end
    local technologies = field(force, "technologies", "native force technologies")
    local live_queue = {queue=actual.queue, current=actual.current}
    for name, old_row in pairs(saved_force.rows) do
      local old_term, new_term = previous.snapshot.terms[name], current.terms[name]
      if type(old_term) ~= "table" then reject("prepared native terms are missing for " .. name) end
      if technologies[name] == nil then
        empty_row(old_row, old_term, name, reject)
      else
        local observed = new_term or term(name, creators, old_term.creator ~= nil, true)
        local foreign = observed.creator ~= nil and observed.creator ~= MIR
        local new_row = technology_row(force, technologies, name, live_queue, foreign)
        if new_term ~= nil and not equal(old_term, new_term) then
          -- A same-identity cap change does not replace paid research when
          -- its entire native economics/effect contract is unchanged and
          -- the prepared original proves the retained row itself is exact.
          -- A clamped or otherwise changed native row still refuses.
          if not (bound_only_change(old_term, new_term) and equal(old_row, new_row)
              and new_row.level <= new_term.max_level) then
            empty_row(old_row, old_term, name, reject)
            empty_row(new_row, new_term, name, reject)
          end
        elseif not equal(old_term, observed) then
          empty_row(old_row, old_term, name, reject)
          empty_row(new_row, observed, name, reject)
        elseif not equal(old_row, new_row) then
          reject("retained native continuation state changed: " .. name)
        end
      end
    end
    for name, new_row in pairs(actual.rows) do
      if saved_force.rows[name] == nil then empty_row(new_row, current.terms[name], name, reject) end
    end
  end
  -- A provider can create a new force during the paused configuration
  -- callback (Factorio+ creates its abandonment force). All preceding
  -- force identities and queues are still required above. A genuinely new
  -- force has no previous flags to restore, but it may not stand in for
  -- unobserved invested continuation work; admit only its uninvested rows.
  local new_forces = {}
  for index, actual in pairs(present) do
    if previous.forces[index] == nil then
      for name, row in pairs(actual.rows) do uninvested_row(row, current.terms[name], actual.name .. "/" .. name, reject) end
      new_forces[index] = actual.name
    end
  end
  return new_forces
end

local function changed_families(previous, current)
  local changed = {}
  for family, route in pairs(previous.routes) do
    if not equal(route, current.routes[family]) then changed[family] = true end
  end
  for family in pairs(current.routes) do if previous.routes[family] == nil then changed[family] = true end end
  -- Terms are keyed by identity, so a source mutation on a retained name is
  -- also a family transition even if the route's endpoint string survived.
  for family, route in pairs(current.routes) do
    local old = previous.routes[family]
    if old and equal(old, route) then
      local names = {route.technology}
      for _, stage in ipairs(route.finite) do names[#names + 1] = stage.name end
      for _, name in ipairs(names) do if not equal(previous.terms[name], current.terms[name]) then changed[family] = true end end
    end
  end
  return changed
end

local function contains(all, wanted)
  for key in pairs(wanted) do if all[key] ~= true then return false end end
  return true
end

local function non_mir_selection_changed(event)
  local changes = type(event) == "table" and event.mod_changes
  if type(changes) ~= "table" then return false end
  for name, change in pairs(changes) do
    if name ~= MIR and (type(change) ~= "table" or change.old_version ~= change.new_version) then return true end
  end
  return false
end

local function selection_change_reason(event)
  local names = {}
  for name, change in pairs(event.mod_changes) do
    if type(name) == "string" and name ~= MIR
        and (type(change) ~= "table" or change.old_version ~= change.new_version) then
      names[#names + 1] = name
    end
  end
  table.sort(names)
  local changes = {}
  for index = 1, math.min(#names, 4) do
    local name = names[index]
    local change = event.mod_changes[name]
    changes[#changes + 1] = configuration_context.value(name) .. " "
      .. configuration_context.row_value(change, "old_version")
      .. " -> " .. configuration_context.row_value(change, "new_version")
  end
  if #names > 4 then changes[#changes + 1] = tostring(#names - 4) .. " more" end
  local detail = #changes > 0 and " (" .. table.concat(changes, ", ") .. ")" or ""
  return "the mod selection changed before MIR recorded native research history" .. detail
    .. ". Open a copy using the original Factorio and mod versions and startup settings. Upgrade only MIR first"
    .. ". See https://github.com/Julesc013/more-infinite-research/blob/main/docs/support.md#changing-mod-extended-native-research"
end

-- MIR's ordinary settings/cap policy remains owned by the established
-- lifecycle controller.  This guard may refresh its *MIR-owned endpoint*
-- observation after that controller has admitted the configuration, but it
-- must never hide a finite foreign/provider change behind a startup-setting
-- event.  Identity, route and all foreign terms therefore stay exact.
local function mir_only_tuning(event, previous, current)
  if type(event) ~= "table" or event.mod_startup_settings_changed ~= true
      or non_mir_selection_changed(event) or not equal(previous.routes, current.routes) then return false end
  local endpoints = {}
  for _, route in pairs(current.routes) do endpoints[route.technology] = true end
  for name, observed in pairs(current.terms) do
    local before = previous.terms[name]
    if before == nil then return false end
    if not (endpoints[name] and before.creator == MIR and observed.creator == MIR) and not equal(before, observed) then
      return false
    end
  end
  for name in pairs(previous.terms) do if current.terms[name] == nil then return false end end
  return true
end

-- Historical editions implement their limit in the native prototype rather
-- than the modern runtime cap owner. Increasing a same-identity boundary
-- cannot remove any former level. A lower bound (or changed economics or
-- effects) needs an original paused observation instead of trusting a
-- potentially clamped destination. Neither case infers foreign ownership.
local function reduced_limit_extension(event, previous, current)
  if type(event) ~= "table" or event.mod_startup_settings_changed ~= true
      or non_mir_selection_changed(event) or previous.target ~= current.target
      or not equal(previous.routes, current.routes) then return false end
  local endpoints = {}
  for _, route in pairs(current.routes) do endpoints[route.technology] = true end
  for name, observed in pairs(current.terms) do
    local before = previous.terms[name]
    if before == nil then return false end
    if not equal(before, observed) and not (endpoints[name]
        and observed.max_level > before.max_level and bound_only_change(before, observed)) then return false end
  end
  for name in pairs(previous.terms) do if current.terms[name] == nil then return false end end
  return true
end

local function unchanged_non_mir_selection(event)
  if type(event) ~= "table" or event.mod_startup_settings_changed ~= false or type(event.mod_changes) ~= "table" then
    return false
  end
  local active, changes = active_mods(), event.mod_changes
  local mir = changes[MIR]
  if type(mir) ~= "table" or type(mir.old_version) ~= "string"
      or mir.new_version ~= active[MIR] then return false end
  -- A no-marker save has no durable record of a provider that has just been
  -- removed.  A current Base/MIR-looking endpoint cannot prove that it was
  -- not invested under that removed provider, so initial adoption requires
  -- the complete non-MIR selection to be unchanged, not just current owners.
  for name, change in pairs(changes) do
    if name ~= MIR and (type(change) ~= "table" or change.old_version ~= change.new_version
        or change.new_version ~= active[name]) then
      return false
    end
  end
  return true
end

local NOMINAL_59_START = {["braking-force"]=8, ["inserter-capacity-bonus"]=8,
  ["laser-shooting-speed"]=8, ["research-speed"]=7, ["weapon-shooting-speed"]=7}

local function nominal_59_route(family, route)
  local level = NOMINAL_59_START[family]
  return level ~= nil and route.technology == family .. "-" .. level and route.level == level
    and route.predecessor == family .. "-" .. (level - 1)
end

local function known_59_route(family, route)
  if nominal_59_route(family, route) then return true end
  -- The retained 5.0.59 finite research-speed-7 provider and the two
  -- already-supported named compatibility tails are the only non-nominal
  -- existing scopes.  A new shifted namespace is intentionally not adopted.
  if family == "research-speed" and route.technology == "research-speed-8" and route.level == 8
      and route.predecessor == "research-speed-7" then return true end
  local active = active_mods()
  if family == "braking-force" and active.Electronic_Locomotives ~= nil
      and route.technology == "braking-force-12" and route.level == 12
      and route.predecessor and route.predecessor:match("^braking%-force%-%d+$") then return true end
  if family == "weapon-shooting-speed" and active.Muria ~= nil
      and route.technology == "weapon-shooting-speed-9" and route.level == 9
      and route.predecessor and route.predecessor:match("^weapon%-shooting%-speed%-%d+$") then return true end
  return false
end

local function known_published_routes(snapshot)
  for family, route in pairs(snapshot.routes) do
    -- A nominal external infinite was already a supported 5.0.59 endpoint.
    -- It carries no MIR ownership right, but the unchanged creator/terms are
    -- still useful history.  Only non-nominal newly shifted identities need
    -- the staged unchanged-route preparation described above.
    if not known_59_route(family, route) then return false end
  end
  return next(snapshot.routes) ~= nil
end

local function reduced_nominal_route(snapshot, target_id)
  if target_id ~= "f100" and target_id ~= "f110" then return false end
  local contract = historical_contracts.for_target(target_id)
  for _, row in ipairs(contract.rows) do
    local prefix = assert(row.id:match("^(.*)%-%d+$"))
    local route = snapshot.routes[prefix]
    if route == nil or route.technology ~= row.id or route.level ~= row.level
        or route.predecessor ~= row.predecessor then return false end
  end
  return true
end

local function predates_generic_history(version)
  if type(version) ~= "string" then return false end
  if version:match("^[1-4]%.%d+%.%d+$") then return true end
  local edition, patch = version:match("^5%.0%.(%d%d%d)(%d%d)$")
  return edition ~= nil and tonumber(patch) < 60
end

local function published_f210_patch_from_62(version)
  local patch = type(version) == "string" and version:match("^5%.0%.210(%d%d)$")
  return patch ~= nil and tonumber(patch) >= 62
end

local function matches_stock_59_terms(snapshot)
  local expected = copy(stock_base_21059_contract.snapshot())
  for name, term in pairs(expected.terms) do
    local observed = snapshot.terms[name]
    if observed == nil or #observed.ingredients ~= #term.ingredients then return false end
    -- The old witness sorted science by name. Compare pack identities and
    -- amounts in the live order while keeping the saved snapshot intact.
    local by_name, ordered = {}, {}
    for _, ingredient in ipairs(term.ingredients) do by_name[ingredient.name] = ingredient end
    for index, ingredient in ipairs(observed.ingredients) do
      local recorded = by_name[ingredient.name]
      if recorded == nil then return false end
      ordered[index] = recorded
    end
    term.ingredients = ordered
  end
  return equal(snapshot, expected)
end

-- This Base-only source has no saved marker. It can be adopted only when the
-- whole live continuation surface still equals the sealed 5.0.59 observation.
-- The version range avoids tying that proof to one destination patch while
-- keeping a future minor or another edition out of this historic exception.
local function stock_59_base_patch(event, snapshot)
  local changes, active = event.mod_changes, active_mods()
  local mir, base = changes[MIR], changes.base
  if target.id ~= "f210" or event.mod_startup_settings_changed ~= false
      or mir.old_version ~= "5.0.21059" or not published_f210_patch_from_62(mir.new_version)
      or target.distribution_version ~= mir.new_version or active[MIR] ~= mir.new_version
      or type(base) ~= "table" or base.old_version ~= "2.1.23" or base.new_version ~= "2.1.25"
      or active.base ~= base.new_version then return false end
  for name in pairs(active) do if name ~= MIR and name ~= "base" then return false end end
  for name in pairs(changes) do if name ~= MIR and name ~= "base" then return false end end
  if event.migrations ~= nil and type(event.migrations) ~= "table" then return false end
  local technology_migrations = event.migrations and event.migrations.technology
  if technology_migrations ~= nil
      and (type(technology_migrations) ~= "table" or next(technology_migrations) ~= nil) then return false end
  return matches_stock_59_terms(snapshot)
end

local function admit_known_historical_route(event, snapshot)
  local mir = type(event) == "table" and type(event.mod_changes) == "table" and event.mod_changes[MIR]
  return type(mir) == "table" and predates_generic_history(mir.old_version)
    and (unchanged_non_mir_selection(event) and known_published_routes(snapshot) or stock_59_base_patch(event, snapshot))
end

local function missing_history_reason(event, mir, snapshot)
  local active = active_mods()
  local old = mir.old_version
  local startup_changed = event.mod_startup_settings_changed
  local family
  for name, route in pairs(snapshot.routes) do
    if not known_59_route(name, route) and (family == nil or name < family) then family = name end
  end
  local predicate = family and "unrecognized-route/" .. family
    or startup_changed ~= false and "startup-terms-unverified" or "predecessor-terms-unverified"
  local reason = "previous native continuation route is unknown or the startup settings changed; first upgrade using the original selection and settings"
    .. " (mir=" .. configuration_context.row_value(mir, "old_version")
    .. "->" .. configuration_context.row_value(mir, "new_version")
    .. ", startup_changed=" .. configuration_context.rejected_value(startup_changed)
    .. ", marker=absent, predicate=" .. predicate .. ")"
  if target.id == "f200" and active.base == "2.0.77" and active["space-exploration"] == "0.7.57"
      and (old == "4.7.20002" or old == "5.0.20051" and active["mir-worker-storage-preparation"] == "0.1.0") then
    reason = reason .. ". Recover a separate copy with the local preparation command. Open the original only with its saved mods and settings"
      .. ". See https://github.com/Julesc013/more-infinite-research/blob/main/docs/support.md#updating-a-space-exploration-save-using-local-preparation"
  end
  return reason
end

local function first_install(event)
  local active = active_mods()
  local changes = type(event) == "table" and event.mod_changes
  local mir = type(changes) == "table" and changes[MIR]
  if type(mir) ~= "table" or mir.old_version ~= nil or mir.new_version ~= active[MIR] then return false end
  -- First installation into an unchanged provider save is safe. A simultaneous
  -- addition can change already-paid Base/foreign terms just as a removal or
  -- update can; no MIR marker exists to authenticate the previous definitions.
  for name, change in pairs(changes) do
    if name ~= MIR and (type(change) ~= "table" or change.old_version ~= change.new_version
        or change.new_version ~= active[name]) then return false end
  end
  return true
end

-- These are not new migration readers.  They name only the two existing
-- worker-reader boundaries whose own preflight authenticates the predecessor
-- before any state writer runs.  The history marker is written later, after
-- that reader has applied, as a present-only current observation.
local function established_worker_bridge(event)
  if established_worker_bridge_predicate == nil then return nil end
  local ok, bridge = pcall(established_worker_bridge_predicate, event)
  if not ok then fail("established worker bridge classification is unavailable") end
  if bridge ~= nil and bridge ~= "f110-prepared" and bridge ~= "published473-f200"
      and bridge ~= "published473-f210" then
    fail("established worker bridge classification is invalid")
  end
  return bridge
end

function M.set_established_worker_bridge(predicate)
  if predicate ~= nil and type(predicate) ~= "function" then
    error("MIR native continuation worker bridge predicate must be callable", 2)
  end
  established_worker_bridge_predicate = predicate
end

function M.capture(routes, creators)
  return current_snapshot(routes, creators)
end

function M.on_init(routes, creators)
  if state() ~= nil then fail("unexpected native continuation history on initialization") end
  local snapshot, count = current_snapshot(routes, creators)
  if count > 0 then durable_state()[M.key] = {schema=1, kind="current", snapshot=snapshot} end
end

-- Read-only: a configuration callback decides whether a changed current
-- prototype is an authenticated transition.  Loading a paused original must
-- not be rejected merely because its next configuration event has not run.
function M.on_load()
end

function M.prepare(routes, creators, selected)
  local previous = state()
  if previous == nil or previous.kind ~= "current" then
    fail("native continuation preparation requires an initialized unchanged route")
  end
  local snapshot, count = current_snapshot(routes, creators)
  if not equal(previous.snapshot, snapshot) then fail("native continuation route changed before preparation") end
  if count == 0 then fail("no native continuation route is available") end
  if not game or not tick(game.tick) or type(game.tick_paused) ~= "boolean" then
    fail("native preparation requires a readable paused-game state")
  end
  local wanted = families(selected, snapshot)
  local frames = capture_forces(snapshot, wanted)
  local checkpoint = {schema=1, kind="prepared", tick=game.tick, was_paused=game.tick_paused,
    snapshot=snapshot, families=copy(wanted), sources=relevant_sources(snapshot), forces=frames,
    historical_unknown=previous.historical_unknown, retained_history=previous.retained_history}
  game.tick_paused = true
  durable_state()[M.key] = checkpoint
  return {kind="prepared", state=checkpoint, prepared_families=copy(wanted)}
end

function M.reduced_prepare(target_id, selected)
  local previous = state()
  if previous == nil or previous.kind ~= "current" then
    fail("native continuation preparation requires an initialized unchanged route")
  end
  local snapshot = reduced_snapshot(target_id)
  if not equal(previous.snapshot, snapshot) then fail("native continuation route changed before preparation") end
  if not game or not tick(game.tick) or type(game.tick_paused) ~= "boolean" then
    fail("native preparation requires a readable paused-game state")
  end
  local wanted = families(selected, snapshot)
  local frames = capture_forces(snapshot, wanted)
  local checkpoint = {schema=1, kind="prepared", tick=game.tick, was_paused=game.tick_paused,
    snapshot=snapshot, families=copy(wanted), sources={}, forces=frames,
    historical_unknown=previous.historical_unknown, retained_history=previous.retained_history}
  game.tick_paused = true
  durable_state()[M.key] = checkpoint
  return {kind="prepared", state=checkpoint, prepared_families=copy(wanted)}
end

local function current_only(current, previous, code, reason, changed, retained)
  return {kind="current-only", snapshot=current, historical_unknown=changed or current.routes,
    retained_history=retained, prior_state=previous and previous.kind == "prepared" and previous or nil,
    notice={code=code, message="MIR kept the current native research. Earlier ownership, prices or effects could not be confirmed.",
      detail=reason, disposition="observed"}}
end

local function saved_history_rejection(reason)
  outcome.defer("continuation-history-invalid", reason)
end

local function prepared_rejection(reason)
  outcome.defer("continuation-preparation-unverified", reason)
end

local function prepared_preflight(previous, current, creators, event, reject)
  if game.tick ~= previous.tick or game.tick_paused ~= true
      or game.ticks_to_run ~= nil and game.ticks_to_run ~= 0 then
    reject("prepared native continuation copy was stepped before configuration")
  end
  same_sources(previous.sources, event, reject)
  local changed = changed_families(previous.snapshot, current)
  if not contains(previous.families, changed) then
    reject("a changed native continuation family was not prepared in the original copy")
  end
  local new_forces = verify_prepared_transition(previous, current, creators, reject)
  if next(changed) == nil then
    return {kind="held", state=previous, prepared_families={}, configuration_new_forces=new_forces}
  end
  return {kind="prepared", prior_state=previous, snapshot=current, prepared_families=copy(changed),
    configuration_new_forces=new_forces}
end

local function read_preparation(previous, current, creators, event, playable)
  if not playable then return prepared_preflight(previous, current, creators, event, fail) end
  local plan = outcome.read(prepared_preflight, previous, current, creators, event, prepared_rejection)
  if not outcome.is_deferred(plan) then return plan end
  local changed = changed_families(previous.snapshot, current)
  for family in pairs(previous.families) do changed[family] = true end
  return current_only(current, previous, plan.code, plan.message, changed, previous)
end

local function missing_result(playable, current, code, reason)
  if not playable then fail(reason) end
  return current_only(current, nil, code, reason)
end

function M.preflight(event, routes, creators, playable)
  local current, count = current_snapshot(routes, creators)
  local previous
  if playable then
    previous = outcome.read(state, saved_history_rejection)
    if outcome.is_deferred(previous) then
      return current_only(current, nil, previous.code, previous.message, nil, durable_state()[M.key])
    end
  else
    previous = state()
  end
  local bridge = established_worker_bridge(event)
  -- An established worker reader is the authority for its own old source,
  -- but it cannot make a newly shifted generic continuation route historical
  -- evidence.  Defer only a present route that was already in the published
  -- compact scope.
  if bridge ~= nil and not known_published_routes(current) then bridge = nil end
  -- A reduced .60 marker describes F100/F110's historical namespace, not a
  -- modern route.  Hand its exact engine bridge to the established worker
  -- reader instead of comparing unlike schemas or treating it as old terms.
  if bridge ~= nil and previous ~= nil and previous.kind == "current" and previous.snapshot.target ~= nil then
    if not reduced_nominal_route(previous.snapshot, previous.snapshot.target) then
      return missing_result(playable, current, "continuation-bridge-unverified",
        "reduced native continuation marker is not a nominal published route")
    end
    return {kind="deferred-worker-bridge", bridge=bridge, snapshot=current, known_route=true}
  end
  if previous == nil then
    if count == 0 then return nil end
    if first_install(event) then return {kind="fresh", snapshot=current} end
    if bridge ~= nil then return {kind="deferred-worker-bridge", bridge=bridge, snapshot=current, known_route=true} end
    -- Older supported origins retain their own exact migration readers, but a
    -- marker is seeded only after this same known route has survived an
    -- unchanged non-MIR selection.  A shifted current route cannot be used
    -- as proof that the prior provider/terms were uninvested.
    if admit_known_historical_route(event, current) then return {kind="adopt", snapshot=current} end
    local mir = type(event) == "table" and type(event.mod_changes) == "table"
      and event.mod_changes[MIR]
    if non_mir_selection_changed(event) then
      return missing_result(playable, current, "continuation-provider-history-missing", selection_change_reason(event))
    end
    if type(mir) == "table" and type(mir.old_version) == "string" then
      local code = event.mod_startup_settings_changed and "continuation-startup-terms-unverified"
        or "continuation-history-missing"
      return missing_result(playable, current, code, missing_history_reason(event, mir, current))
    end
    return nil
  end
  if previous.kind == "current" then
    if equal(previous.snapshot, current) then return nil end
    if mir_only_tuning(event, previous.snapshot, current) then return {kind="refresh", snapshot=current} end
    local reason = "native route, creator, effect, science, or research cost changed without an authenticated empty preparation"
    if not playable then fail(reason) end
    return current_only(current, previous, "continuation-terms-changed", reason, changed_families(previous.snapshot, current))
  end
  return read_preparation(previous, current, creators, event, playable)
end

-- Bootstrap invokes this only after the existing worker preflight has
-- accepted its own exact historical source.  The returned plan writes no
-- predecessor terms: `apply` records only the destination observation after
-- every established reader has applied successfully.
function M.authorize_deferred(plan, worker_plan, playable)
  if plan == nil or plan.kind ~= "deferred-worker-bridge" then return plan end
  if plan.known_route ~= true then fail("deferred native continuation route is not a known published scope") end
  if type(worker_plan) ~= "table" or type(worker_plan.record) ~= "table"
      or type(worker_plan.record.producer) ~= "table" then
    if playable then
      return current_only(plan.snapshot, nil, "continuation-bridge-unverified",
        "The worker storage bridge could not authenticate the original research.")
    end
    fail("established worker bridge did not authenticate the historical source")
  end
  local producer = worker_plan.record.producer
  if plan.bridge == "f110-prepared" then
    if type(worker_plan.checkpoint) ~= "table" or producer.kind ~= "f110-prepared-default" then
      fail("prepared F110 worker bridge was not accepted by its established reader")
    end
  elseif plan.bridge == "published473-f200" or plan.bridge == "published473-f210" then
    local checkpoint = worker_plan.checkpoint
    local prepared_space_age = plan.bridge == "published473-f210"
      and producer.kind == "published473-prepared-space-age"
      and worker_plan.kind == "default-native-owner-transfer" and worker_plan.from_preparation_mod == true
      and type(checkpoint) == "table" and checkpoint.purpose == "published473-space-age"
      and checkpoint.mir == "4.7.21003" and producer.old_version == checkpoint.mir
      and producer.new_version == target.distribution_version
    if not prepared_space_age and producer.kind ~= "published473-default" and producer.kind ~= "published473-idle-default" then
      fail("published 4.7 worker bridge was not accepted by its established reader")
    end
  else
    fail("unknown deferred native continuation bridge")
  end
  return {kind="adopt", snapshot=plan.snapshot}
end

local function observed_state(snapshot, previous, plan)
  previous = type(previous) == "table" and previous or {}
  local unknown = {}
  if type(previous.historical_unknown) == "table" then
    for family, value in pairs(previous.historical_unknown) do
      if type(family) == "string" and value == true then unknown[family] = true end
    end
  end
  for family in pairs(plan and plan.historical_unknown or {}) do unknown[family] = true end
  return {schema=1, kind="current", snapshot=copy(snapshot), historical_unknown=next(unknown) and unknown,
    retained_history=previous.retained_history or plan and plan.retained_history}
end

function M.apply(plan)
  if plan == nil then return end
  if plan.kind == "held" then
    if plan.state == nil or durable_state()[M.key] ~= plan.state then fail("stale native continuation preparation") end
    durable_state()[M.key] = observed_state(plan.state.snapshot, plan.state)
    if not game or type(game.tick_paused) ~= "boolean" then fail("native preparation pause is unavailable") end
    game.tick_paused = plan.state.was_paused
    return
  end
  if plan.kind ~= "fresh" and plan.kind ~= "adopt" and plan.kind ~= "prepared" and plan.kind ~= "refresh" and plan.kind ~= "current-only"
      and plan.kind ~= "reduced-canonical-laser" and plan.kind ~= "reduced-historical-adopt" then
    fail("invalid native continuation plan")
  end
  if plan.prior_state ~= nil and durable_state()[M.key] ~= plan.prior_state then fail("stale native continuation preparation") end
  checked_snapshot(plan.snapshot)
  local previous = durable_state()[M.key]
  durable_state()[M.key] = observed_state(plan.snapshot, previous, plan)
  if plan.prior_state ~= nil and (plan.kind ~= "current-only" or game.tick == plan.prior_state.tick) then
    if not game or type(game.tick_paused) ~= "boolean" then fail("native preparation pause is unavailable") end
    game.tick_paused = plan.prior_state.was_paused
  end
end

function M.unknown_families(plan)
  return plan and plan.historical_unknown or nil
end

function M.historical_unknown_families()
  local value = durable_state()[M.key]
  return type(value) == "table" and type(value.historical_unknown) == "table" and value.historical_unknown or nil
end

function M.prepared_families(plan)
  return plan and plan.kind == "prepared" and copy(plan.prepared_families) or {}
end

-- Current native force identities observed against the paused prior roster.
-- Other history owners still authenticate their own pristine new-force terms.
function M.prepared_new_forces(plan)
  return plan and (plan.kind == "prepared" or plan.kind == "held") and copy(plan.configuration_new_forces) or {}
end

-- A loader may only defer an established per-family guard while an explicit
-- paused preparation still exists.  It never claims that the family changed.
function M.is_prepared_family(family)
  if type(family) ~= "string" or family == "" then return false end
  local previous = durable_state()[M.key]
  return type(previous) == "table" and previous.schema == 1 and previous.kind == "prepared"
    and type(previous.families) == "table" and previous.families[family] == true
end

function M.cancel()
  local previous = state()
  if previous == nil or previous.kind ~= "prepared" then fail("no native continuation preparation is active") end
  if not game or game.tick ~= previous.tick or type(game.tick_paused) ~= "boolean" then
    fail("native continuation preparation cannot be cancelled after the source was stepped")
  end
  durable_state()[M.key] = observed_state(previous.snapshot, previous)
  game.tick_paused = previous.was_paused
end

M.command_help = "Administrator or server. Usage: /mir-native-continuation-recovery <prepare [family[,family...]]|cancel>."
M.modern_command_help = M.command_help .. " Restore one eligible MIR weapon option with /mir-native-continuation-recovery restore-dedicated <technology-id> <force-name>."

local function command_message(command, message)
  local current_game = rawget(_G, "game")
  local index = command and command.player_index
  local player = current_game and type(current_game.get_player) == "function" and index and current_game.get_player(index)
  if player and type(player.print) == "function" then player.print(message)
  elseif type(log) == "function" then log("[MIR native continuation recovery] " .. message)
  elseif current_game and type(current_game.print) == "function" then current_game.print(message) end
end

local function command_administrator(command)
  if command == nil or command.player_index == nil then return true end
  local current_game = rawget(_G, "game")
  local player = current_game and type(current_game.get_player) == "function" and current_game.get_player(command.player_index)
  return player ~= nil and player.valid ~= false and player.admin == true
end

local function command_families(value)
  if value == "" then return nil end
  if value:find("[^%w%-,%s]") then return nil, "family names may contain only letters, digits, hyphens, commas, and spaces" end
  local out, count = {}, 0
  for family in value:gmatch("[^,%s]+") do out[#out + 1], count = family, count + 1 end
  if count == 0 then return nil, "no family was supplied" end
  return out
end

-- Command wrappers supply their target-specific native callbacks.
-- Authentication, parsing and reporting stay shared with historical editions.
function M.command(command, prepare_callback, restore_dedicated_callback)
  if type(prepare_callback) ~= "function" then error("MIR native continuation recovery needs a preparation callback", 2) end
  if not command_administrator(command) then
    command_message(command, "MIR native-continuation recovery requires an administrator.")
    return false
  end
  local parameter = type(command and command.parameter) == "string"
    and command.parameter:match("^%s*(.-)%s*$") or ""
  local operation, rest = parameter:match("^(%S+)%s*(.-)%s*$")
  if operation == "prepare" then
    local selected, reason = command_families(rest)
    if reason ~= nil then
      command_message(command, "MIR native-continuation preparation refused: " .. reason .. ".")
      return false
    end
    local ok, result = pcall(prepare_callback, selected)
    if not ok then
      command_message(command, "MIR native-continuation preparation refused: " .. tostring(result))
      return false
    end
    command_message(command, "MIR native-continuation preparation recorded; the game is paused. Keep this original copy, change mods, then load it once.")
    return result ~= false
  end
  if operation == "cancel" and rest == "" then
    local ok, result = pcall(M.cancel)
    if not ok then
      command_message(command, "MIR native-continuation cancellation refused: " .. tostring(result))
      return false
    end
    command_message(command, "MIR native-continuation preparation cancelled; the original pause state was restored.")
    return result ~= false
  end
  if operation == "restore-dedicated" and type(restore_dedicated_callback) == "function" then
    local name, force_name = rest:match("^(%S+)%s+(.+)$")
    if not name then
      command_message(command, M.modern_command_help)
      return false
    end
    local ok, changed = pcall(function()
      local previous = state()
      if previous and previous.kind == "prepared" then fail("native continuation preparation is active") end
      return restore_dedicated_callback(name, force_name)
    end)
    if not ok then
      command_message(command, "MIR dedicated research restoration refused: " .. tostring(changed))
      return false
    end
    command_message(command, (changed and "MIR restored " or "MIR confirmed availability of ")
      .. name .. " for force " .. force_name .. ".")
    return true
  end
  command_message(command, restore_dedicated_callback and M.modern_command_help or M.command_help)
  return false
end

local function substitute(value, old_prefix, new_prefix)
  if type(value) == "string" then
    local replaced = value:gsub(old_prefix, new_prefix)
    if replaced == "laser-turret" then return "laser" end
    return replaced
  end
  if type(value) ~= "table" then return value end
  local out = {}
  for key, item in pairs(value) do out[substitute(key, old_prefix, new_prefix)] = substitute(item, old_prefix, new_prefix) end
  return out
end

local function f100_f110_version_change(event)
  if target.id ~= "f110" or type(event) ~= "table" or event.mod_startup_settings_changed ~= false
      or type(event.mod_changes) ~= "table" then return nil end
  local active, change = active_mods(), event.mod_changes[MIR]
  if type(change) ~= "table" or type(change.old_version) ~= "string" or type(change.new_version) ~= "string"
      or change.new_version ~= active[MIR] or change.new_version ~= target.distribution_version then return nil end
  local from_minor, from_patch = change.old_version:match("^5%.([01])%.100(%d%d)$")
  local to_minor, to_patch = change.new_version:match("^5%.([01])%.110(%d%d)$")
  -- Edition digits increase during the game upgrade even if the MIR source
  -- release goes backwards. Compare the source minor and patch separately.
  if from_minor == nil or to_minor == nil or from_minor > to_minor
      or (from_minor == to_minor and from_patch > to_patch) then return nil end
  return change, active
end

local function canonical_f100_f110(previous, current, event)
  if previous.target ~= "f100" or current.target ~= "f110" then return false end
  local change, active = f100_f110_version_change(event)
  if change == nil then return false end
  -- The published migration renames the old laser identity.  This is the one
  -- qualified reduced transition that can preserve an invested row without a
  -- new empty-state preparation; normalize only that exact nomenclature and
  -- its Base ammo-category rename, then demand every other observed term.
  local normalized = substitute(previous, "laser%-turret%-speed", "laser-shooting-speed")
  normalized.target = "f110"
  local base = event.mod_changes.base
  if type(base) == "table" and base.old_version == "1.0.0"
      and base.new_version == "1.1.110" and active.base == base.new_version then
    -- Base replaced the finite first level's unlock and added a science
    -- prerequisite. The research bill and all other terms must still match.
    local old = normalized.terms["laser-shooting-speed-1"]
    local new = current.terms["laser-shooting-speed-1"]
    local expected = {laser=true, ["military-science-pack"]=true}
    if old and new and equal(old.prerequisites, {["laser-turrets"]=true})
        and equal(new.prerequisites, expected) then
      old.prerequisites = expected
    end
  end
  return equal(normalized, current)
end

function M.reduced_on_init(target_id)
  if state() ~= nil then fail("unexpected native continuation history on initialization") end
  local snapshot = reduced_snapshot(target_id)
  durable_state()[M.key] = {schema=1, kind="current", snapshot=snapshot}
end

local function published_f100_f110_bridge(event, current)
  local change, active = f100_f110_version_change(event)
  if change == nil or not predates_generic_history(change.old_version)
      or not reduced_nominal_route(current, "f110") then return false end
  -- F100's published upgrade crosses the exact Base 1.0.0 -> 1.1.110
  -- boundary.  Every other observed selection must be unchanged; a removed
  -- or newly added provider is not evidence for a no-marker adoption.
  local base = event.mod_changes.base
  if type(base) ~= "table" or base.old_version ~= "1.0.0" or base.new_version ~= active.base
      or active.base ~= "1.1.110" then return false end
  for name, item in pairs(event.mod_changes) do
    if name ~= MIR and name ~= "base" and (type(item) ~= "table"
        or item.old_version ~= item.new_version or item.new_version ~= active[name]) then return false end
  end
  return true
end

function M.reduced_preflight(event, target_id, playable)
  local current = reduced_snapshot(target_id)
  local previous
  if playable then
    previous = outcome.read(state, saved_history_rejection)
    if outcome.is_deferred(previous) then
      return current_only(current, nil, previous.code, previous.message, nil, durable_state()[M.key])
    end
  else
    previous = state()
  end
  if previous == nil then
    -- Published historical packages did not contain this marker.  Their
    -- existing migration readers remain authoritative; destination absence
    -- is not reclassified as proof of an empty predecessor here.
    if first_install(event) then return {kind="fresh", snapshot=current} end
    if target_id == "f110" and published_f100_f110_bridge(event, current) then
      -- Factorio's published migration has already renamed the technology
      -- before this callback. Record only this post-migration F110 surface.
      return {kind="reduced-historical-adopt", snapshot=current}
    end
    -- Do not turn a provider removal into a false nominal history merely
    -- because the destination now contains the old-looking Base/MIR names.
    -- Existing historical migration readers remain in charge of their known
    -- routes; this marker is added only once that route is still nominal and
    -- every non-MIR selection is unchanged.
    local mir = type(event) == "table" and type(event.mod_changes) == "table" and event.mod_changes[MIR]
    if type(mir) == "table" and predates_generic_history(mir.old_version)
        and reduced_nominal_route(current, target_id) and unchanged_non_mir_selection(event) then
      return {kind="adopt", snapshot=current}
    end
    if non_mir_selection_changed(event) then
      return missing_result(playable, current, "continuation-provider-history-missing", selection_change_reason(event))
    end
    if type(mir) == "table" and type(mir.old_version) == "string" then
      return missing_result(playable, current, "continuation-history-missing",
        "previous reduced native route is unknown or the startup settings changed")
    end
    return nil
  end
  if previous.kind == "current" then
    if equal(previous.snapshot, current) then return nil end
    if canonical_f100_f110(previous.snapshot, current, event) then
      return {kind="reduced-canonical-laser", snapshot=current}
    end
    if reduced_limit_extension(event, previous.snapshot, current) then
      return {kind="refresh", snapshot=current}
    end
    local reason = "reduced native route, effect, science, or research cost changed without an authenticated empty preparation"
    if not playable then fail(reason) end
    return current_only(current, previous, "continuation-terms-changed", reason, changed_families(previous.snapshot, current))
  end
  return read_preparation(previous, current, nil, event, playable)
end

return M
