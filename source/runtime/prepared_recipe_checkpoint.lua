-- Verify the recipe quotes carried by the private Factorio 2.0 preparation helper.
local mod_data = prototypes and prototypes.mod_data
local prepared_recipe_work = mod_data and mod_data["mir-prepared-recipe-work"]
local credit_contracts = prepared_recipe_work and require("research.native_credit_contracts")
local work_terms = require("research.worker_storage_checkpoint").work_terms
local M = {}

function M.plan(saved, row, force, equal, require_frame)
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
      local history = saved.native_credit_source.families[family]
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
      end
      local current = work_terms(source)
      local matching_terms = equal(original.terms, current)
        and history.terms.formula == source.research_unit_count_formula
        and history.terms.ignore_price == source.prototype.ignore_tech_cost_multiplier
      local keeps_effects = credit_contracts.covers_prepared_recipe_effects(history.effects, source.prototype.effects)
      if not matching_terms or not keeps_effects then
        local parked = queued > 0 and row.queued_saved[quote.id]
          or history.detached and history.detached[force.index] and history.detached[force.index].progress or 0
        local active = row.queue[1] == quote.id and row.current_progress or 0
        require_frame((queued <= 1 or series) and (queued > 0 or parked > 0) and quote.level < 4294967295
          and source.enabled and not source.researched,
          "prepared recipe transfer requires the original terms of all outstanding levels on " .. force.name .. ": " .. quote.id)
        transfers[quote.id] = {id=quote.id, holder=name, level=quote.level, terms=original.terms,
          current_count=current[1], active=active, parked=parked, queued=queued, effects=history.effects, series=series,
          includes_current_effects=matching_terms}
      end
    end
  end
  if next(transfers) then return transfers end
end

return M
