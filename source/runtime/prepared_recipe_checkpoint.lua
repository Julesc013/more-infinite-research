-- Verify exact recipe quotes carried by the private preparation helper.
local mod_data = prototypes and prototypes.mod_data
local prepared_recipe_work = mod_data and mod_data["mir-prepared-recipe-work"]
local active_mods = script and script.active_mods
local bob_scope = prepared_recipe_work and prepared_recipe_work.data.q114_phase
  or type(active_mods) == "table" and active_mods.bobtech and active_mods["space-age"]
local bob_selection = bob_scope and require("compatibility.bob_core_selection")
local credit_contracts = (prepared_recipe_work or bob_selection) and require("research.native_credit_contracts")
local q114_source = bob_selection and bob_selection.q114_source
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

function M.observe_q114_earnings(force, recipes, fail)
  local bonuses = {}
  for recipe in pairs(recipes) do
    bonuses[recipe] = force.recipes[recipe] and force.recipes[recipe].productivity_bonus
    if type(bonuses[recipe]) ~= "number" or not (bonuses[recipe] > -math.huge and bonuses[recipe] < math.huge) then
      fail("prepared BobTech recipe bonus is unavailable")
    end
  end
  return bonuses
end

function M.require_q114_earnings(force, expected, fail)
  local bonuses = M.observe_q114_earnings(force, expected, fail)
  if not same_values(bonuses, expected) then fail("prepared BobTech earned bonuses changed on " .. force.name) end
end

function M.matches_q114_held(held, transfer)
  return type(held) == "table" and type(transfer) == "table" and held.mode == "q114-old-price"
    and held.holder == transfer.holder and held.level == transfer.level and held.family == nil
    and same_values(held.terms, transfer.terms) and same_values(held.native_effects, transfer.native_effects)
    and (held.series == nil and transfer.series == nil or same_values(held.series, transfer.series))
end

local function require_q114_science(prototype, phase, require_frame)
  local terms = credit_contracts.paid_family_terms(prototype)
  if phase == "current" then
    local advanced = credit_contracts.q114_old_terms().advanced
    require_frame(terms.science[advanced] == 1, "prepared BobTech current science is missing the advanced pack")
    terms.science[advanced] = nil
  end
  require_frame(credit_contracts.matches_q114_old_science(terms.science), "prepared BobTech " .. phase .. " public science changed")
  return terms
end

local function require_q114_public(saved, phase, require_frame, fail)
  local descriptor = credit_contracts.q114_old_terms()
  local id = descriptor.public
  local history = saved.q114
  local prototype = prototypes.technology[id]
  local origin = prototypes.get_history("technology", id)
  require_frame(type(history) == "table" and history.id == id and type(history.terms) == "table"
    and type(history.completed) == "table" and type(history.detached) == "table"
    and prototype and origin and origin.created == "more-infinite-research" and prototype.level == 1
    and prototype.max_level == 4294967295 and not prototype.hidden,
    "prepared BobTech science is not the original native owner")
  local terms = require_q114_science(prototype, phase, require_frame)
  require_frame(same_values(terms.science, history.terms.science) and terms.energy == history.terms.energy
    and terms.formula == history.terms.formula and terms.ignore_price == history.terms.ignore_price,
    "prepared BobTech " .. phase .. " public research terms changed")
  M.require_q114_effects(prototype, history.effects, fail)
  return id
end

local function q114_quotes(id, require_frame)
  local quoted = {}
  for _, quote in ipairs(prepared_recipe_work.data.quotes) do
    require_frame(type(quote) == "table" and quote.id == id and quote.force and not quoted[quote.force],
      "prepared BobTech force quotes are not unique")
    quoted[quote.force] = quote
  end
  return quoted
end

-- Derive the expected post-move frame from the authenticated source.  The
-- same comparison covers the original public queue and both holder phases.
local function q114_transferred_frame(row, id, holder, level)
  local result = {queue={}, levels={}, queued_saved={}, paid={}, current_progress=row.current_progress}
  for index, name in ipairs(row.queue) do result.queue[index] = name == id and holder or name end
  for name, value in pairs(row.levels) do
    result.levels[name == id and holder or name] = name == id and level or value
  end
  for name, value in pairs(row.queued_saved) do result.queued_saved[name == id and holder or name] = value end
  for name, value in pairs(row.paid) do
    result.paid[name == id and holder or name] = name == id and {level=level, terms=value.terms} or value
  end
  return result
end

local function verify_q114_force(saved, force, id, transfer, require_frame, fail)
  local row, history = saved.forces[force.index], saved.q114
  local prior, source = row and row.q114, force.technologies[id]
  require_frame(type(row) == "table" and row.name == force.name and type(prior) == "table"
    and queue.validate(row.queue, 1000) and type(row.levels) == "table" and type(row.paid) == "table"
    and type(row.queued_saved) == "table" and checkpoint.valid_progress(prior.saved_progress),
    "prepared BobTech source frame is unavailable on " .. force.name)
  local queued = 0
  for _, name in ipairs(row.queue) do if name == id then queued = queued + 1 end end
  require_frame((queued > 0) == (row.queued_saved[id] ~= nil)
    and (queued == 0 or row.queued_saved[id] == prior.saved_progress), "prepared BobTech source queue is incomplete")
  local invested = queued > 0 or prior.saved_progress > 0
  local detached = history.detached[force.index]
  require_frame((detached == nil and (queued > 0 or prior.saved_progress == 0))
    or type(detached) == "table" and queued == 0 and detached.level == prior.level
      and detached.progress == prior.saved_progress and detached.progress > 0,
    "prepared BobTech detached record changed on " .. force.name)
  local expected, paid_owner, enabled = row, source, prior.enabled
  if transfer then
    local paid, series = row.paid[id], transfer.series
    require_frame(invested and transfer.id == id and transfer.mode == "q114-old-price" and paid
      and transfer.level == prior.level and paid.level == prior.level and same_values(transfer.terms, paid.terms)
      and transfer.queued == queued and transfer.active == (row.queue[1] == id and row.current_progress or 0)
      and transfer.parked == prior.saved_progress and (series ~= nil) == (queued > 1)
      and same_values(transfer.native_effects, history.effects)
      and transfer.holder == credit_contracts.prepared_work_id(id, force.index, series and series.first),
      "prepared BobTech stored transfer changed on " .. force.name)
    local level = series and series.first or 1
    local holder = force.technologies[transfer.holder]
    require_frame(holder and holder.level == level and holder.enabled and not holder.researched
      and holder.saved_progress == transfer.parked and #(holder.prototype.effects or {}) == 0,
      "prepared BobTech holder state changed on " .. force.name)
    if series then
      local difficulty = game.difficulty_settings
      require_frame(series.first == prior.level and series.last == prior.level + queued - 1
        and series.formula == history.terms.formula and series.ignore_price == history.terms.ignore_price
        and series.multiplier == paid.multiplier
        and credit_contracts.matches_prepared_series(holder, series, difficulty and difficulty.technology_price_multiplier),
        "prepared BobTech holder sequence changed on " .. force.name)
    else
      require_frame(holder.prototype.level == 1 and holder.prototype.max_level == 1,
        "prepared BobTech single-level holder is not finite on " .. force.name)
    end
    expected, paid_owner, enabled = q114_transferred_frame(row, id, holder.name, level), holder, false
  end
  local actual, native = checkpoint.capture_queue_frame(force, function(_, technology) return technology.saved_progress end)
  local levels = queue.capture_levels(force.technologies, actual.queue)
  local head = force.current_research
  require_frame(same_values(levels, expected.levels) and (not head or head.level == levels[head.name])
    and not queue.order_difference(native, expected.queue, expected.levels)
    and same_values(actual.queued_saved, expected.queued_saved) and actual.current_progress == expected.current_progress,
    "prepared BobTech queue or progress changed on " .. force.name)
  require_frame(source and source.prototype and source.level == prior.level and not source.researched
    and prior.researched == false and history.completed[force.index] == source.level - 1
    and source.enabled == enabled and source.visible_when_disabled == prior.visible
    and source.saved_progress == (transfer and 0 or prior.saved_progress),
    "prepared BobTech level, flags or detached progress changed on " .. force.name)
  require_frame(type(prior.bonuses) == "table" and type(history.effects) == "table", "prepared BobTech bonus record is unavailable")
  for recipe in pairs(history.effects) do
    require_frame(type(prior.bonuses[recipe]) == "number", "prepared BobTech recipe bonus is unavailable")
  end
  for recipe in pairs(prior.bonuses) do require_frame(history.effects[recipe], "prepared BobTech bonus record contains another recipe") end
  M.require_q114_earnings(force, prior.bonuses, fail)
  if invested then
    actual.paid[paid_owner.name] = actual.paid[paid_owner.name] or {level=paid_owner.level, terms=work_terms(paid_owner)}
  end
  for name, paid in pairs(expected.paid) do
    local observed = actual.paid[name]
    require_frame(type(paid) == "table" and observed and paid.level == observed.level
      and same_values(paid.terms, observed.terms), "prepared native research terms changed on " .. force.name .. ": " .. name)
  end
  for name in pairs(actual.paid) do
    require_frame(expected.paid[name] ~= nil, "prepared native research work is missing on " .. force.name .. ": " .. name)
  end
  return invested
end

local function require_q114_forces(saved, seen, quoted, require_frame)
  for index in pairs(saved.forces) do require_frame(seen[index], "prepared BobTech force set changed") end
  for index in pairs(saved.q114.completed) do require_frame(seen[index], "prepared BobTech completed force is unavailable") end
  for index in pairs(saved.q114.detached) do require_frame(seen[index], "prepared BobTech detached force is unavailable") end
  for index in pairs(quoted) do require_frame(seen[index], "prepared BobTech quote force is unavailable") end
end

function M.preflight_q114_old(event, target, fail)
  if M.q114_phase() ~= "old" then return end
  local function require_frame(condition, reason) if not condition then fail(reason) end end
  local saved = checkpoint.read_q114_preparation(event, target, q114_source)
  local id = require_q114_public(saved, "old", require_frame, fail)
  local transfers, seen, quoted = {}, {}, q114_quotes(id, require_frame)
  for _, force in pairs(game.forces) do
    local invested = verify_q114_force(saved, force, id, nil, require_frame, fail)
    local plan = M.plan(saved, saved.forces[force.index], force, same_values, require_frame, true)
    require_frame(invested == (plan ~= nil) and invested == (quoted[force.index] ~= nil),
      "prepared BobTech quote does not cover the original outstanding work on " .. force.name)
    if plan then transfers[force.index] = plan end
    seen[force.index] = true
  end
  require_q114_forces(saved, seen, quoted, require_frame)
  return {source=saved, transfers=transfers, destination=target.distribution_version}
end

function M.verify_q114_handoff(handoff, phase, fail)
  local function require_frame(condition, reason) if not condition then fail(reason) end end
  local saved = handoff.source
  require_frame(M.q114_phase() == phase and type(saved) == "table" and type(saved.forces) == "table"
    and type(handoff.transfers) == "table", "prepared BobTech handoff or phase is unavailable")
  local id = require_q114_public(saved, phase, require_frame, fail)
  local seen, quoted = {}, q114_quotes(id, require_frame)
  for _, force in pairs(game.forces) do
    local transfers, quote = handoff.transfers[force.index], quoted[force.index]
    local transfer = transfers and transfers[id]
    if transfers then
      require_frame(type(transfer) == "table", "prepared BobTech force transfer is unavailable")
      for name in pairs(transfers) do require_frame(name == id, "prepared BobTech transfer contains another technology") end
    end
    local invested = verify_q114_force(saved, force, id, transfer, require_frame, fail)
    require_frame(invested == (transfer ~= nil) and invested == (quote ~= nil), "prepared BobTech handoff coverage changed")
    if transfer then
      local series = transfer.series
      require_frame(quote.level == transfer.level and same_values(quote.terms, transfer.terms)
        and (series and quote.count == transfer.queued and quote.formula == series.formula
          and quote.ignore_price == series.ignore_price and quote.multiplier == series.multiplier
          or not series and quote.count == nil), "prepared BobTech phase quote changed")
    end
    seen[force.index] = true
  end
  require_q114_forces(saved, seen, quoted, require_frame)
  for index in pairs(handoff.transfers) do require_frame(seen[index], "prepared BobTech transfer force is unavailable") end
end

function M.preflight_q114_current(event, target, handoff, fail)
  local saved = handoff.source
  local active = script.active_mods
  local changes = type(event) == "table" and event.mod_changes
  local change = type(changes) == "table" and changes[checkpoint.preparation_mod]
  local edition, order = checkpoint.decode_worker_version(type(saved) == "table" and saved.mir)
  if M.q114_phase() ~= "current" or type(change) ~= "table"
      or change.old_version ~= credit_contracts.q114_preparation_version("old")
      or change.new_version ~= credit_contracts.q114_preparation_version("current")
      or active[checkpoint.preparation_mod] ~= change.new_version or event.mod_startup_settings_changed ~= false
      or target.id ~= "f210" or active["more-infinite-research"] ~= handoff.destination
      or handoff.destination ~= target.distribution_version or edition ~= "f210" or order > 45
      or saved.schema ~= 1 or saved.purpose ~= "q114-science-terms" or type(saved.source_mods) ~= "table"
      or saved.source_mods["more-infinite-research"] ~= saved.mir or not q114_source(saved.source_mods, edition, order)
      or not checkpoint.matches_source_selection(active, saved.source_mods)
      or type(saved.tick) ~= "number" or game.tick < saved.tick or game.tick - saved.tick > 1
      or type(saved.was_paused) ~= "boolean" then
    fail("prepared BobTech current-contract phase does not match the frozen source handoff")
  end
  for name, row in pairs(changes) do
    if name ~= checkpoint.preparation_mod and row.old_version ~= row.new_version then
      fail("prepared BobTech current-contract phase changed another mod: " .. name)
    end
  end
  M.verify_q114_handoff(handoff, "current", fail)
  return handoff
end

-- Factorio constructs the changed public terms before this callback.  A
-- direct old12→current13 load is safe only where absence of old work is
-- observable and the new prerequisite cannot explain a missing old queue.
-- Otherwise the existing preparation path captures that evidence on the
-- original save, including a witnessed empty quote set when appropriate.
function M.preflight_q114_direct(event, target, fail)
  if not bob_selection or not bob_selection.q114_profile(script.active_mods, target.id) then return end
  local active, mir = script.active_mods, "more-infinite-research"
  local changes = type(event) == "table" and event.mod_changes
  local change = type(changes) == "table" and changes[mir]
  if type(change) ~= "table" then return end
  local old_edition, old_order = checkpoint.decode_worker_version(change.old_version)
  local new_edition, new_order = checkpoint.decode_worker_version(change.new_version)
  if old_edition ~= "f210" or old_order > 45 or new_edition ~= "f210" or new_order <= 45
      or change.new_version ~= active[mir] or active[mir] ~= target.distribution_version then return end
  local function require_frame(condition, reason)
    if not condition then
      fail("BobTech science research requires its original save preparation before upgrading: " .. reason
        .. ". Restore the original save and inputs; see the MIR support guide [MIR-Q114-PREPARE]")
    end
  end
  local previous = {}
  for name, version in pairs(active) do previous[name] = version end
  for name, row in pairs(changes) do
    require_frame(type(row) == "table" and row.new_version == active[name], "the previous mod selection is unverified")
    previous[name] = row.old_version
  end
  if not q114_source(previous, old_edition, old_order) then return end
  require_frame(event.mod_startup_settings_changed == false, "startup settings changed")
  for name, row in pairs(changes) do
    require_frame(name == mir or row.old_version == row.new_version, "another mod or engine changed: " .. name)
  end
  local descriptor = credit_contracts.q114_old_terms()
  local id, advanced = descriptor.public, descriptor.advanced
  local prototype = prototypes.technology[id]
  local origin = prototype and prototypes.get_history("technology", id)
  local prerequisite = prototype and prototype.prerequisites and prototype.prerequisites[advanced]
  require_frame(prototype and origin and origin.created == mir and prototype.level == 1
    and prototype.max_level == 4294967295 and not prototype.hidden and prerequisite and prerequisite.name == advanced,
    "the corrected public owner or prerequisite is unavailable")
  require_q114_science(prototype, "current", require_frame)
  for _, force in pairs(game.forces) do
    local source, gate = force.technologies[id], force.technologies[advanced]
    local native, reason = queue.validate(force.research_queue, 1000)
    require_frame(native, reason or "the native queue is unavailable on " .. force.name)
    local head = force.current_research
    require_frame((not head and #native == 0 or head and native[1] and native[1].name == head.name)
      and source and type(source.level) == "number" and source.level >= 1 and source.level % 1 == 0 and not source.researched
      and checkpoint.valid_progress(source.saved_progress), "the native research observation is incomplete on " .. force.name)
    for _, technology in ipairs(native) do
      require_frame(type(technology.name) == "string" and technology.name ~= id,
        "old-price research is queued on " .. force.name)
    end
    require_frame(source.saved_progress == 0, "old-price research is parked on " .. force.name)
    -- A currently disabled force is not historical proof that its research
    -- was always disabled. Do not exempt a force name from the old-work gate.
    require_frame(gate and gate.researched == true,
      "the new advanced prerequisite is not researched and prior work is unproven on " .. force.name)
  end
end

return M
