-- Local family preflight. Definitions are exclusively owned native tables.
-- This checks MIR's write boundary; Factorio still validates its full schema.
local M = {}

local item_types = {
  "tool", "item", "ammo", "capsule", "gun", "armor", "module", "repair-tool",
  "mining-tool", "item-with-entity-data", "item-with-inventory", "item-with-label",
  "item-with-tags", "selection-tool", "copy-paste-tool", "blueprint", "blueprint-book",
  "deconstruction-item", "upgrade-item", "spidertron-remote", "rail-planner",
  "space-platform-starter-pack"
}

local function finite(value)
  return type(value) == "number" and value == value and value > -math.huge and value < math.huge
end

local function sequence(value, label, reject)
  if type(value) ~= "table" or getmetatable(value) ~= nil then reject(label .. " must be a plain array") end
  local count = 0
  for key in pairs(value) do
    if type(key) ~= "number" or key < 1 or key ~= math.floor(key) then reject(label .. " has an invalid index") end
    count = count + 1
  end
  for index = 1, count do
    if value[index] == nil then reject(label .. " has a missing entry") end
  end
  return count
end

local function item_exists(raw, name)
  for _, kind in ipairs(item_types) do
    if raw[kind] and raw[kind][name] then return true end
  end
  return false
end

-- The caller supplies a fresh native body, including detached presentation,
-- pricing, science and effects. Every upgrade stage states its own range.
-- Public declarations must pass their own field admission first.
function M.construct_native_technology(name, body)
  local first, last = body.level, body.max_level
  assert(finite(first) and first >= 1 and first < 4294967295 and first % 1 == 0
      and (last == "infinite" or finite(last) and last >= first and last < 4294967295 and last % 1 == 0),
    "MIR invalid native research level range for " .. name)
  body.type, body.name, body.upgrade = "technology", name, true
  if body.disabled == true then body.enabled = false end
  body.disabled = nil
  return body
end

-- The optional fresh output table retains an authored rejection category for
-- internal callers. Human error text and unexpected native exceptions remain
-- unchanged; no category is inferred from their wording.  Construction
-- callers can use this boundary before assembling their one shared data-stage
-- publication.  It makes no writes and retains the supplied authored rows.
function M.preflight(prototypes, data_stage, rejection)
  local function reject(message, reason)
    if rejection then rejection.reason = reason or "invalid_definition" end
    error("MIR technology preflight: " .. message, 3)
  end
  local count = sequence(prototypes, "technologies", reject)
  if count == 0 then reject("technologies must not be empty") end
  local raw = data_stage.raw
  local names, indegree, followers = {}, {}, {}

  -- Resolve the complete local namespace before checking any references.
  for index = 1, count do
    local prototype = prototypes[index]
    if type(prototype) ~= "table" or getmetatable(prototype) ~= nil
      or prototype.type ~= "technology" or type(prototype.name) ~= "string" or prototype.name == "" then
      reject("entry " .. index .. " must name a technology")
    end
    local name = prototype.name
    if names[name] then reject("duplicate technology " .. name .. " within MIR emission", "duplicate_identity") end
    local existing = raw.technology and raw.technology[name]
    if existing then
      local maximum = type(existing) == "table" and existing.max_level
      reject("duplicate technology " .. name .. " already exists in data.raw.technology (max_level="
        .. tostring(maximum == nil and "single" or maximum) .. ")", "duplicate_identity")
    end
    names[name], indegree[name], followers[name] = prototype, 0, {}
  end

  for index = 1, count do
    local prototype = prototypes[index]
    local name = prototype.name
    local unit = prototype.unit
    if type(unit) ~= "table" or not finite(unit.time) or unit.time <= 0 then reject(name .. " has invalid research time") end
    if unit.count ~= nil then
      if not finite(unit.count) or unit.count <= 0 or unit.count ~= math.floor(unit.count) or unit.count_formula ~= nil then
        reject(name .. " has invalid research count")
      end
    elseif type(unit.count_formula) ~= "string" or unit.count_formula == "" then
      reject(name .. " needs a research count or formula")
    end
    local ingredient_count = sequence(unit.ingredients, name .. " ingredients", reject)
    if ingredient_count == 0 then reject(name .. " has no research ingredients") end
    for _, ingredient in ipairs(unit.ingredients) do
      if type(ingredient) ~= "table" or type(ingredient[1]) ~= "string"
        or not finite(ingredient[2]) or ingredient[2] < 1 or ingredient[2] > 65535
        or ingredient[2] ~= math.floor(ingredient[2]) then
        reject(name .. " has an invalid or missing research ingredient")
      end
      if not item_exists(raw, ingredient[1]) then
        reject(name .. " has an invalid or missing research ingredient", "missing_target")
      end
    end
    local seen = {}
    local prerequisites = prototype.prerequisites or {}
    sequence(prerequisites, name .. " prerequisites", reject)
    for _, prerequisite in ipairs(prerequisites) do
      if type(prerequisite) ~= "string" or seen[prerequisite] then reject(name .. " has invalid prerequisites") end
      seen[prerequisite] = true
      if names[prerequisite] then
        indegree[name] = indegree[name] + 1
        local next_nodes = followers[prerequisite]
        next_nodes[#next_nodes + 1] = name
      elseif not (raw.technology and raw.technology[prerequisite]) then
        reject(name .. " has missing prerequisite " .. prerequisite, "missing_target")
      end
    end
    local effects = prototype.effects or {}
    sequence(effects, name .. " effects", reject)
    for _, effect in ipairs(effects) do
      if type(effect) ~= "table" or type(effect.type) ~= "string" then reject(name .. " has an invalid effect") end
      if effect.modifier ~= nil and not finite(effect.modifier) then reject(name .. " has a nonfinite modifier") end
      if effect.type == "change-recipe-productivity" or effect.type == "unlock-recipe" then
        if type(effect.recipe) ~= "string" then
          reject(name .. " has a missing recipe effect target")
        end
        if not (raw.recipe and raw.recipe[effect.recipe]) then
          reject(name .. " has a missing recipe effect target", "missing_target")
        end
        if effect.type == "change-recipe-productivity" and not finite(effect.change) then
          reject(name .. " has invalid recipe productivity")
        end
      end
    end
  end

  -- Kahn's local check permits forward references without recursive stack growth.
  local queue = {}
  for index = 1, count do
    local name = prototypes[index].name
    if indegree[name] == 0 then queue[#queue + 1] = name end
  end
  local cursor = 1
  while cursor <= #queue do
    for _, name in ipairs(followers[queue[cursor]]) do
      indegree[name] = indegree[name] - 1
      if indegree[name] == 0 then queue[#queue + 1] = name end
    end
    cursor = cursor + 1
  end
  if #queue ~= count then reject("local prerequisite cycle") end
  return prototypes
end

-- Keep the established entry point as the only publisher.  Other admitted
-- declaration callers can reuse `preflight` before joining this one write.
function M.install(prototypes, data_stage, rejection)
  local checked = M.preflight(prototypes, data_stage, rejection)
  data_stage:extend(checked)
  return checked
end

return M
