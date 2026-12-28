-- Data-stage admission for the authored native numbered families. The
-- interval reader sees only their selected namespaces; construction consumes
-- the actual terminal and preceding native terms.
local chain = require("compatibility.native_continuation_chain")
local effects = require("compatibility.native_continuation_effects")
local M = {}
local withheld = {}

local function reject(row, name, reason)
  error("MIR " .. row.family .. " continuation: " .. name .. ": " .. reason, 3)
end

function M.prefix(row)
  return assert(row.id:match("^(.*%-)%d+$"), "MIR continuation needs a numbered authored identity")
end

function M.collect(rows, raw, allow_padded_braking)
  local prefixes = {}
  for _, row in ipairs(rows) do prefixes[M.prefix(row)] = true end
  return chain.collect(raw.technology, prefixes, allow_padded_braking)
end

function M.observe(row, inventory, decline)
  local prefix = M.prefix(row)
  -- All ordinary authored native chains on these four targets begin at 1.
  -- Named providers with a different proven root can declare it explicitly.
  local observed = chain.resolve(inventory[prefix], prefix, row.native_root or 1, row.level,
    decline and {fail=decline})
  local fail = decline or function(name, reason) reject(row, name, reason) end
  if not observed then fail(row.id, "missing native chain") end
  if observed.next and observed.next.level < row.level then
    fail(observed.next.id, "native chain ends before the authored continuation tier")
  end
  return observed
end

function M.route(row, observed)
  local owner = observed.infinite
  local endpoint = owner and {id=owner.name, level=owner.start, predecessor=observed.predecessor} or observed.next
  local route = {technology=endpoint.id, level=endpoint.level, predecessor=endpoint.predecessor,
    owned=owner == nil, finite={}}
  for _, stage in ipairs(observed.stages) do
    if stage.max ~= "infinite" then
      -- Saved-route admission must see earlier occupied paid stages too:
      -- a provider can change one while retaining the same terminal name.
      route.finite[#route.finite + 1] = {name=stage.name, max_level=stage.max}
    end
  end
  return route
end

local function positive(value)
  return type(value) == "number" and value == value and value > 0 and value < math.huge
end

function M.admit_infinite(row, route, technology, decline)
  local fail = decline or function(name, reason) reject(row, name, reason) end
  local name = route.technology
  local prerequisites, anchored, seen = technology.prerequisites or {}, route.predecessor == nil, {}
  chain.array(prerequisites, name .. " prerequisites", fail)
  local prefix = M.prefix(row)
  for _, prerequisite in ipairs(prerequisites) do
    if type(prerequisite) ~= "string" or prerequisite == "" or seen[prerequisite] then
      fail(name, "invalid infinite prerequisite")
    end
    local level = prerequisite:sub(1, #prefix) == prefix and tonumber(prerequisite:sub(#prefix + 1))
    if level and level >= route.level then fail(name, "forward prerequisite " .. prerequisite) end
    seen[prerequisite] = true
    if prerequisite == route.predecessor then anchored = true end
  end
  if not anchored then fail(name, "missing predecessor " .. route.predecessor) end
  local unit = technology.unit
  if type(unit) ~= "table" or not positive(unit.time) then fail(name, "invalid infinite research time") end
  if unit.count ~= nil then
    if not positive(unit.count) or unit.count ~= math.floor(unit.count) or unit.count_formula ~= nil then
      fail(name, "invalid infinite research count")
    end
  elseif type(unit.count_formula) ~= "string" or unit.count_formula == "" then
    fail(name, "missing infinite research formula")
  end
  if chain.array(unit.ingredients, name .. " science", fail) == 0 then fail(name, "missing research science") end
  seen = {}
  for _, ingredient in ipairs(unit.ingredients) do
    if type(ingredient) ~= "table" or type(ingredient[1]) ~= "string" or ingredient[1] == ""
        or seen[ingredient[1]] or not positive(ingredient[2]) or ingredient[2] ~= math.floor(ingredient[2])
        or ingredient[2] > 65535 then fail(name, "invalid infinite research science") end
    seen[ingredient[1]] = true
  end
  chain.array(technology.effects, name .. " effects", fail)
  for _, expected in ipairs(row.effects) do
    local found = false
    for _, effect in ipairs(technology.effects) do
      if type(effect) == "table" and effect.type == expected.type and effect.ammo_category == expected.ammo_category
          and (positive(effect.modifier) or effect.modifier == 0) then found = true; break end
    end
    if not found then fail(name, "incompatible infinite research effects") end
  end
end

function M.boundary(row, observed, raw, evaluate, decline)
  local fail = decline or function(name, reason) reject(row, name, reason) end
  local terminal = observed.terminal
  if not terminal or not observed.next then fail(row.id, "missing finite terminal") end
  local prefix = M.prefix(row)
  local predecessor
  for _, stage in ipairs(observed.stages) do
    if stage.max ~= "infinite" and (stage == terminal or stage.max >= row.level) then
      chain.validate_finite_stage(stage.technology, stage.name, stage.start, predecessor, fail)
      if stage.technology.enabled == false then fail(stage.name, "disabled finite stage") end
      chain.validate_direct_gates(stage.technology, stage.start, prefix, raw, fail, true)
    end
    predecessor = stage.name
  end
  local last = terminal.technology
  local count = chain.count_at(last, terminal.max, evaluate, fail, decline ~= nil)
  local previous_count
  if terminal.start < terminal.max then
    previous_count = chain.count_at(last, terminal.max - 1, evaluate, fail, decline ~= nil)
  else
    local previous = observed.penultimate
    if not previous then fail(terminal.name, "missing preceding research cost") end
    -- The established finite research-speed route uses growth1 if its
    -- immediately preceding single level has formula-only economics.
    if not row.live_native_terms and row.family == "research-speed" and terminal.start == 7 and previous.start == 6
        and previous.technology.unit and previous.technology.unit.count == nil
        and type(previous.technology.unit.count_formula) == "string" then
      previous_count = count
    else
      previous_count = chain.count_at(previous.technology, terminal.max - 1, evaluate, fail, decline ~= nil)
    end
  end
  return {last_count=count, previous_count=previous_count, research_time=last.unit.time}
end

function M.adapt(row, observed, raw, evaluate, default_percent, selected_ingredients, decline, worker_facts)
  local inherited = worker_facts or M.boundary(row, observed, raw, evaluate, decline)
  local terminal = observed.terminal
  local last = terminal.technology
  local fail = decline or function(name, reason) reject(row, name, reason) end
  local function effect_failure(reason) fail(terminal.name, reason) end
  if row.live_native_terms and (row.family == "research-speed" or row.family == "worker-robots-storage") then
    last = effects.declared_terminal(row, last, effect_failure)
  end
  local shifted = row.id ~= observed.next.id or row.predecessor ~= observed.next.predecessor
  row.id, row.level, row.predecessor = observed.next.id, observed.next.level, observed.next.predecessor
  row.prerequisites, row.exact_prerequisites = {}, true
  for index, name in ipairs(last.prerequisites or {}) do row.prerequisites[index] = name end
  row.prerequisites[#row.prerequisites + 1] = terminal.name
  row.ingredients = {}
  for index, ingredient in ipairs(last.unit.ingredients) do
    row.ingredients[index] = {ingredient[1], ingredient[2]}
  end
  row.inheritance = {last_count=inherited.last_count, previous_count=inherited.previous_count,
    research_time=inherited.research_time}
  row.adaptive_native = shifted or not row.live_native_terms
  -- Named profiles keep the native quantities and their explicit additional
  -- science policy. Generic shifted routes still use their existing builder.
  local additions = not row.live_native_terms and selected_ingredients or nil
  if row.family == "weapon-shooting-speed" or row.family == "laser-shooting-speed" then
    effects.gun_speed(row, last.effects, default_percent, decline and effect_failure)
  elseif row.family == "braking-force" then
    effects.braking(row, last.effects, default_percent, decline and effect_failure)
  elseif row.family == "inserter-capacity-bonus" then
    effects.inserter(row, last.effects, decline and effect_failure)
  elseif row.family == "research-speed" then
    require("compatibility.modern_catalogue.finite_research_speed").build(row, last, additions, raw.technology, decline)
  elseif row.family == "worker-robots-storage" then
    require("compatibility.worker_robot_storage").apply_facts(row, {
      technology=row.id, level=row.level, predecessor=row.predecessor, terminal=last,
      last_count=inherited.last_count, previous_count=inherited.previous_count, research_time=inherited.research_time,
    }, additions, decline)
  else
    reject(row, terminal.name, "unknown native family")
  end
  if row.live_native_terms then
    if type(last.order) == "string" and last.order ~= "" then row.order = last.order end
    if row.family == "research-speed" and last.icons ~= nil then row.icon_size = last.icon_size end
    local packs, gates = {}, {}
    for _, ingredient in ipairs(row.ingredients) do packs[ingredient[1]] = true end
    for _, name in ipairs(row.prerequisites) do gates[name] = true end
    for _, ingredient in ipairs(selected_ingredients) do
      local name = ingredient[1]
      local gate = raw.technology[name]
      if name == row.additional_native_science and not packs[name] then
        if gate == nil or gate.enabled == false then fail(terminal.name, "unavailable science " .. name) end
        row.ingredients[#row.ingredients + 1], packs[name] = {name, ingredient[2]}, true
      end
      if packs[name] and not gates[name] and gate ~= nil and gate.enabled ~= false then
        row.prerequisites[#row.prerequisites + 1], gates[name] = name, true
      end
    end
  end
end

-- Only caller-supplied checks in the read-only optional continuation planner
-- can decline one family. An unexpected Lua fault keeps its original value.
function M.read_optional(read)
  local function decline(name, reason)
    error(setmetatable({message=(name .. ": " .. reason):sub(1, 512)}, withheld), 0)
  end
  local ok, route, worker_route = pcall(read, decline)
  if ok then return route, worker_route end
  if type(route) == "table" and getmetatable(route) == withheld then return nil, nil, route.message end
  error(route, 0)
end

return M
