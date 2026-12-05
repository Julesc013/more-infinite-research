-- Verify exact recipe quotes carried by the private preparation helper.
local mod_data = prototypes and prototypes.mod_data
local prepared_recipe_work = mod_data and mod_data["mir-prepared-recipe-work"]
local credit_contracts = prepared_recipe_work and require("research.native_credit_contracts")
local q114_source = prepared_recipe_work and prepared_recipe_work.data.q114_phase
  and require("compatibility.bob_core_selection").q114_source
local checkpoint = require("research.worker_storage_checkpoint")
local queue = require("research.native_research_queue")
local work_terms = checkpoint.work_terms
local M = {}

function M.q114_phase()
  return prepared_recipe_work and prepared_recipe_work.data.q114_phase
end

function M.plan(saved, row, force, equal, require_frame, old_q114)
  if not prepared_recipe_work then return end
  local transfers = {}
  for _, quote in ipairs(prepared_recipe_work.data.quotes) do
    if quote.force == force.index then
      local original = row.paid[quote.id]
      local name = credit_contracts.prepared_work_id(quote.id, force.index, quote.count and quote.level)
      local source = force.technologies[quote.id]
      local holder = force.technologies[name]
      require_frame(original and original.level == quote.level and equal(original.terms, quote.terms)
        and holder and not holder.researched and not holder.enabled and holder.saved_progress == 0
        and #(holder.prototype.effects or {}) == 0 and equal(original.terms, work_terms(holder)),
        "prepared recipe holder does not match the original quote on " .. force.name .. ": " .. quote.id)
      local family = quote.id:match("^recipe%-prod%-(.+)%-1$")
      local history = old_q114 and saved.q114 or saved.native_credit_source.families[family]
      require_frame(source and source.level == quote.level and history and source.prototype,
        "prepared recipe history or level changed on " .. force.name .. ": " .. quote.id)
      local queued = 0
      for _, id in ipairs(row.queue) do if id == quote.id then queued = queued + 1 end end
      local series
      if quote.count then
        series = {first=quote.level, last=quote.level + quote.count - 1,
          formula=quote.formula, ignore_price=quote.ignore_price, multiplier=quote.multiplier}
        local difficulty = game.difficulty_settings
        require_frame(queued == quote.count and queued > 1 and series.last < 4294967295
          and series.formula == history.terms.formula and series.ignore_price == history.terms.ignore_price
          and series.multiplier == original.multiplier and holder.level == series.first
          and credit_contracts.matches_prepared_series(holder, series, difficulty and difficulty.technology_price_multiplier),
          "prepared recipe sequence differs from the original queue or price on " .. force.name .. ": " .. quote.id)
      elseif old_q114 then
        require_frame(holder.level == 1 and holder.prototype.level == 1 and holder.prototype.max_level == 1,
          "prepared BobTech single-level holder is not finite on " .. force.name)
      end
      local current = work_terms(source)
      local matching_terms = equal(original.terms, current)
        and history.terms.formula == source.research_unit_count_formula
        and history.terms.ignore_price == source.prototype.ignore_tech_cost_multiplier
      local keeps_effects = credit_contracts.covers_prepared_recipe_effects(history.effects, source.prototype.effects)
      if old_q114 then
        require_frame(matching_terms and keeps_effects, "prepared BobTech old public terms or effects changed")
      end
      if old_q114 or not matching_terms or not keeps_effects then
        local parked = queued > 0 and row.queued_saved[quote.id]
          or history.detached and history.detached[force.index] and history.detached[force.index].progress or 0
        local active = row.queue[1] == quote.id and row.current_progress or 0
        require_frame((queued <= 1 or series) and (queued > 0 or parked > 0) and quote.level < 4294967295
          and source.enabled and not source.researched,
          "prepared recipe transfer requires the original terms of all outstanding levels on " .. force.name .. ": " .. quote.id)
        transfers[quote.id] = {id=quote.id, holder=name, level=quote.level, terms=original.terms,
          current_count=current[1], active=active, parked=parked, queued=queued, effects=history.effects, series=series,
          includes_current_effects=matching_terms, mode=old_q114 and "q114-old-price" or nil,
          native_effects=old_q114 and history.effects or nil}
      end
    end
  end
  if next(transfers) then return transfers end
end

-- The old-public phase is deliberately stricter than a normal historical
-- restore: nothing has changed yet, so no missing native work is admitted.
-- This is only a plan; the shared native credit mover owns all writes.
local function same_values(left, right)
  if type(left) ~= "table" or type(right) ~= "table" then return false end
  for key, value in pairs(left) do if right[key] ~= value then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

function M.require_q114_effects(prototype, expected, fail)
  local effects = {}
  for _, effect in ipairs(prototype.effects or {}) do
    if effect.type ~= "change-recipe-productivity" or type(effect.recipe) ~= "string"
        or effects[effect.recipe] ~= nil or type(effect.change) ~= "number" or not (effect.change > 0) then
      fail("prepared BobTech recipe effect is invalid")
    end
    effects[effect.recipe] = effect.change
  end
  if not next(effects) or not same_values(effects, expected) then fail("prepared BobTech recipe effects changed") end
end

function M.require_q114_earnings(force, expected, fail)
  local bonuses = {}
  for recipe in pairs(expected) do
    bonuses[recipe] = force.recipes[recipe] and force.recipes[recipe].productivity_bonus
    if type(bonuses[recipe]) ~= "number" then fail("prepared BobTech recipe bonus is unavailable") end
  end
  if not same_values(bonuses, expected) then fail("prepared BobTech earned bonuses changed on " .. force.name) end
end

function M.preflight_q114_old(event, target, fail)
  local marker = prepared_recipe_work and prepared_recipe_work.data
  if not marker or marker.q114_phase ~= "old" then return end
  local function require_frame(condition, reason) if not condition then fail(reason) end end
  local saved = checkpoint.read_q114_preparation(event, target, q114_source)
  local id = credit_contracts.q114_old_terms().public
  local history = saved.q114
  local prototype = prototypes.technology[id]
  local origin = prototypes.get_history("technology", id)
  require_frame(type(history) == "table" and history.id == id and type(history.terms) == "table"
    and type(history.completed) == "table" and type(history.detached) == "table"
    and prototype and origin and origin.created == "more-infinite-research" and prototype.level == 1
    and prototype.max_level == 4294967295 and not prototype.hidden,
    "prepared BobTech science is not the original native owner")
  local terms = credit_contracts.paid_family_terms(prototype)
  require_frame(credit_contracts.matches_q114_old_science(terms.science)
    and same_values(terms.science, history.terms.science) and terms.energy == history.terms.energy
    and terms.formula == history.terms.formula and terms.ignore_price == history.terms.ignore_price,
    "prepared BobTech old public research terms changed")
  M.require_q114_effects(prototype, history.effects, fail)
  local transfers, seen, quoted = {}, {}, {}
  for _, quote in ipairs(marker.quotes) do
    require_frame(type(quote) == "table" and quote.id == id and quote.force and not quoted[quote.force],
      "prepared BobTech force quotes are not unique")
    quoted[quote.force] = true
  end
  for _, force in pairs(game.forces) do
    local row = saved.forces[force.index]
    local actual, native = checkpoint.capture_queue_frame(force, function(_, technology) return technology.saved_progress end)
    local levels = queue.capture_levels(force.technologies, actual.queue)
    local head = force.current_research
    local source = force.technologies[id]
    local prior = row and row.q114
    require_frame(type(row) == "table" and row.name == force.name and type(prior) == "table"
      and queue.validate(row.queue, 1000) and type(row.levels) == "table" and type(row.paid) == "table"
      and same_values(levels, row.levels) and (not head or head.level == levels[head.name])
      and not queue.order_difference(native, row.queue, row.levels)
      and same_values(actual.queued_saved, row.queued_saved) and actual.current_progress == row.current_progress,
      "prepared BobTech queue or progress changed on " .. force.name)
    require_frame(source and source.prototype and source.level == prior.level and not source.researched
      and prior.researched == false and history.completed[force.index] == source.level - 1
      and source.enabled == prior.enabled and source.visible_when_disabled == prior.visible
      and source.saved_progress == prior.saved_progress and checkpoint.valid_progress(prior.saved_progress),
      "prepared BobTech level, flags or detached progress changed on " .. force.name)
    require_frame(type(prior.bonuses) == "table" and type(history.effects) == "table", "prepared BobTech bonus record is unavailable")
    for recipe in pairs(history.effects) do
      require_frame(type(prior.bonuses[recipe]) == "number", "prepared BobTech recipe bonus is unavailable")
    end
    for recipe in pairs(prior.bonuses) do require_frame(history.effects[recipe], "prepared BobTech bonus record contains another recipe") end
    M.require_q114_earnings(force, prior.bonuses, fail)
    local invested = actual.queued_saved[id] ~= nil or source.saved_progress > 0
    local detached = history.detached[force.index]
    require_frame((detached == nil and (actual.queued_saved[id] ~= nil or source.saved_progress == 0))
      or type(detached) == "table" and actual.queued_saved[id] == nil
        and detached.level == source.level and detached.progress == source.saved_progress and detached.progress > 0,
      "prepared BobTech detached record changed on " .. force.name)
    if invested then actual.paid[id] = actual.paid[id] or {level=source.level, terms=work_terms(source)} end
    for name, paid in pairs(row.paid) do
      local observed = actual.paid[name]
      require_frame(type(paid) == "table" and observed and paid.level == observed.level
        and same_values(paid.terms, observed.terms), "prepared native research terms changed on " .. force.name .. ": " .. name)
    end
    for name in pairs(actual.paid) do
      require_frame(row.paid[name] ~= nil, "prepared native research work is missing on " .. force.name .. ": " .. name)
    end
    local plan = M.plan(saved, row, force, same_values, require_frame, true)
    require_frame(invested == (plan ~= nil) and invested == (quoted[force.index] == true),
      "prepared BobTech quote does not cover the original outstanding work on " .. force.name)
    if plan then transfers[force.index] = plan end
    seen[force.index] = true
  end
  for index in pairs(saved.forces) do require_frame(seen[index], "prepared BobTech force set changed") end
  for index in pairs(history.completed) do require_frame(seen[index], "prepared BobTech completed force is unavailable") end
  for index in pairs(history.detached) do require_frame(seen[index], "prepared BobTech detached force is unavailable") end
  for index in pairs(quoted) do require_frame(seen[index], "prepared BobTech quote force is unavailable") end
  return {source=saved, transfers=transfers}
end

return M
