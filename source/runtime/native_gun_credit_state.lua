-- Detached native observations and durable electric/Tesla credit state.
-- Base needs these checks after Space Age removal even with no credit handlers.
local definitions = require("research.native_gun_credit_definitions")
local credit_work = require("runtime.native_credit_work")
local native_queue = require("research.native_research_queue")
local migration_outcome = require("runtime.migration_outcome")
local M = {}
local MAIN, ROWS = definitions.main_id, definitions.descriptors()
local KEY, MAX = "mir_native_gun_credits", 4294967295

local function refuse(message, force)
  migration_outcome.defer("gun-credit-unresolved", "MIR native gun credit: " .. message, force and force.index, MAIN)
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

function M.can_release_absent_hold()
  local technologies = prototypes and prototypes.technology
  if not technologies or not game or not game.forces then return false end
  local value = state()
  if value and next(value.forces) ~= nil then return false end
  for _, row in ipairs(ROWS) do
    if technologies[row.positive_id] or technologies[row.negative_id] then return false end
  end
  for _, force in pairs(game.forces) do
    if valid_force(force) then
      if not force.technologies then return false end
      local main = force.technologies[MAIN]
      if main and (count(main) > 0 or unfinished_work(force) > 0) then return false end
    end
  end
  return true
end

M.key, M.main, M.rows, M.maximum = KEY, MAIN, ROWS, MAX
M.refuse, M.integer, M.count, M.valid_force = refuse, integer, count, valid_force
M.read, M.unfinished_work = state, unfinished_work

return M
