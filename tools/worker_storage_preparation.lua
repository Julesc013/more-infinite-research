-- Control entry point for the private preparation mod built by build_worker_storage_preparation.py.
local checkpoint = require("research.worker_storage_checkpoint")
local credit_contracts = require("research.native_credit_contracts")
local original = require("profile")
local MIR = "more-infinite-research"

remote.add_interface(checkpoint.preparation_mod, {checkpoint=function() return storage[checkpoint.key] end})
local version = script.active_mods[MIR]
local profile = checkpoint.legacy_preparation_profile(original)
local source_edition, source_order = checkpoint.decode_worker_version(original[MIR])
local q114 = source_edition == "f210" and source_order <= 45
  and original[checkpoint.preparation_mod] == nil
  and require("compatibility.bob_core_selection").q114_source(original, source_edition, source_order)
local legacy = (profile or q114) and version == original[MIR]
local space_age = profile == "published473-space-age"
if q114 and not legacy then return end
if not legacy and (profile ~= "published472-space-exploration" or checkpoint.decode_worker_version(version) ~= "f200") then return end
local native_queue = q114 and require("research.native_research_queue")
local function watch_addon_preparation()
  local saved = storage[checkpoint.key]
  script.on_event(defines.events.on_tick, saved and saved.purpose == "addon-change" and function(event)
    if event.tick - saved.tick <= 1 then return end
    storage[checkpoint.key] = nil
    script.on_event(defines.events.on_tick, nil)
  end or nil)
end
if legacy then
  script.on_configuration_changed(function(event)
    if event.mod_startup_settings_changed then storage.mir_preparation_configuration_changed = true end
    for name, change in pairs(event.mod_changes) do
      if name ~= checkpoint.preparation_mod and change.old_version ~= change.new_version then
        storage.mir_preparation_configuration_changed = true
      end
    end
  end)
else
  script.on_load(watch_addon_preparation)
  script.on_configuration_changed(watch_addon_preparation)
end
local operation, identity = legacy and "prepare" or "prepare-addon-change", legacy and checkpoint.canonical_worker or checkpoint.ordinary_worker

local function capture_recipe_work(forces, prototype, id, quotes)
  local invested, completed, detached = false, {}, {}
  for index, frame in pairs(forces) do
    local current = game.forces[index].technologies[id]
    assert(current, "MIR cannot read the original force recipe research " .. id)
    local progress, queued = current.saved_progress or 0, frame.queued_saved[id] ~= nil
    assert(type(current.level) == "number" and current.level >= 1 and current.level % 1 == 0
      and type(current.researched) == "boolean" and checkpoint.valid_progress(progress),
      "MIR cannot record the original recipe progress on " .. id)
    completed[index] = current.level - 1 + (current.researched and 1 or 0)
    if progress > 0 and not queued then detached[index] = {level=current.level, progress=progress} end
    if progress > 0 or queued then
      local quote = frame.paid[id] or {level=current.level, terms=checkpoint.work_terms(current)}
      frame.paid[id] = quote
      local exported = {force=index, id=id, level=quote.level, terms=quote.terms}
      if queued then
        local count = 0
        for _, name in ipairs(frame.queue) do if name == id then count = count + 1 end end
        if count > 1 then
          exported.count, exported.formula = count, prototype.research_unit_count_formula
          exported.ignore_price = prototype.ignore_tech_cost_multiplier
          quote.multiplier = exported.ignore_price and 1 or game.difficulty_settings.technology_price_multiplier
          exported.multiplier = quote.multiplier
        end
      end
      quotes[#quotes + 1] = exported
    end
    invested = invested or completed[index] > 0 or progress > 0 or queued
  end
  return invested, completed, detached
end

local function capture_recipe_effects(prototype, id)
  local history = prototypes.get_history("technology", id)
  assert(history and history.created == MIR and prototype.level == 1
    and prototype.max_level == 4294967295 and not prototype.hidden,
    "MIR cannot verify the original published recipe research " .. id)
  local effects = {}
  for _, effect in ipairs(prototype.effects or {}) do
    local recipe, change = effect.recipe, effect.change
    assert(effect.type == "change-recipe-productivity" and type(recipe) == "string" and recipe ~= ""
      and effects[recipe] == nil and type(change) == "number" and change > 0 and change < math.huge,
      "MIR cannot record the original recipe effect on " .. id)
    effects[recipe] = change
  end
  return effects
end

local function capture_recipe_credits(checkpoint_state)
  local families, quotes = {}, {}
  for family, id in pairs(credit_contracts.paid_family_ids()) do
    local prototype = prototypes.technology[id]
    families[family] = false
    local invested, completed, detached
    if prototype then invested, completed, detached = capture_recipe_work(checkpoint_state.forces, prototype, id, quotes) end
    -- A family with no investment on any force has no old effects or terms to transfer.
    if invested then
      local effects = capture_recipe_effects(prototype, id)
      families[family] = {effects=effects, terms=credit_contracts.paid_family_terms(prototype), invested=true,
        completed=completed, detached=detached}
    end
  end
  table.sort(quotes, function(left, right)
    if left.force == right.force then return left.id < right.id end
    return left.force < right.force
  end)
  return {schema=1, families=families}, quotes
end

-- Capture the actual old public q114 contract while it is still observable.
-- The existing quote builder records the exact per-force paid/queued levels.
local function capture_q114()
  local descriptor = credit_contracts.q114_old_terms()
  local id = descriptor.public
  local prototype = assert(prototypes.technology[id], "MIR cannot observe old BobTech science research")
  local terms = credit_contracts.paid_family_terms(prototype)
  assert(credit_contracts.matches_q114_old_science(terms.science),
    "MIR old BobTech research does not have the twelve-pack contract")
  local effects = capture_recipe_effects(prototype, id)
  assert(next(effects) ~= nil, "MIR old BobTech research has no observed effects")
  local state = {schema=1, purpose="q114-science-terms", tick=game.tick, was_paused=game.tick_paused,
    mir=version, forces={}}
  for _, force in pairs(game.forces) do
    local frame, native = checkpoint.capture_queue_frame(force, function(_, technology) return technology.saved_progress end)
    local levels, missing = native_queue.capture_levels(force.technologies, frame.queue)
    assert(levels, "MIR cannot observe original queued level " .. tostring(missing))
    assert(not native_queue.order_difference(native, frame.queue, levels), "MIR original BobTech queued levels disagree")
    local research = assert(force.technologies[id], "MIR old BobTech force research is unavailable")
    assert(type(research.enabled) == "boolean" and type(research.visible_when_disabled) == "boolean",
      "MIR cannot observe old BobTech research flags")
    frame.name, frame.levels = force.name, levels
    frame.q114 = {level=research.level, researched=research.researched,
      saved_progress=research.saved_progress or 0, enabled=research.enabled,
      visible=research.visible_when_disabled, bonuses={}}
    for recipe in pairs(effects) do
      local bonus = force.recipes[recipe] and force.recipes[recipe].productivity_bonus
      assert(type(bonus) == "number" and bonus > -math.huge and bonus < math.huge,
        "MIR cannot observe original BobTech recipe bonus " .. recipe)
      frame.q114.bonuses[recipe] = bonus
    end
    state.forces[force.index] = frame
  end
  assert(next(state.forces) ~= nil, "MIR cannot observe original BobTech force research")
  local quotes = {}
  local _, completed, detached = capture_recipe_work(state.forces, prototype, id, quotes)
  table.sort(quotes, function(left, right) return left.force < right.force end)
  state.q114 = {id=id, terms=terms, effects=effects, completed=completed, detached=detached}
  return state, quotes
end

local help = "Administrator or server. Usage: /mir-prepare-legacy-worker <" .. operation .. "|cancel>."
commands.add_command("mir-prepare-legacy-worker", help, function(command)
  local player = command.player_index and game.get_player(command.player_index)
  local function say(message)
    if player then player.print(message) else log("[MIR worker preparation] " .. message) end
  end
  if command.player_index and not (player and player.admin) then say(help); return end
  local saved = storage[checkpoint.key]
  if command.parameter == "cancel" and saved and saved.mir == version then
    game.tick_paused, storage[checkpoint.key] = saved.was_paused, nil
    if not legacy then watch_addon_preparation() end
    say("Cancelled the worker preparation.")
  elseif command.parameter == operation then
    local matches = q114 and checkpoint.matches_source_selection(script.active_mods, original)
      or not q114 and checkpoint.matches_preparation_selection(script.active_mods, original)
    if storage.mir_preparation_configuration_changed or not matches then
      say("The old mod selection or startup settings changed. Return to the verified original copy.")
      return
    end
    local capture = space_age and checkpoint.capture_published_space_age or checkpoint.capture
    local ok, state, q114_quotes
    if q114 then ok, state, q114_quotes = pcall(capture_q114)
    else ok, state = pcall(capture, function(_, technology) return technology.saved_progress end, identity) end
    if not ok then say("Research preparation refused: " .. tostring(state)); return end
    state.source_mods = original
    if q114 then
      local export = #q114_quotes == 0 and "[]" or helpers.table_to_json(q114_quotes)
      helpers.write_file("mir-prepared-recipe-work.json", export, false, command.player_index or 0)
    elseif not space_age then
      local formula = prototypes.technology[identity].research_unit_count_formula
      if type(formula) ~= "string" or formula == "" or #formula > 1024 then
        say("The original infinite worker research formula is unavailable.")
        return
      end
      state.formula = formula
      if legacy then
        local captured, source, quotes = pcall(capture_recipe_credits, state)
        if not captured then
          say("Recipe productivity preparation unavailable. " .. tostring(source))
          return
        end
        state.native_credit_source = source
        local export = #quotes == 0 and "[]" or helpers.table_to_json(quotes)
        helpers.write_file("mir-prepared-recipe-work.json", export, false, command.player_index or 0)
      else
        local holder = prototypes.technology["mir-worker-storage-prepared-paid-4"]
        if not holder or holder.research_unit_count_formula ~= formula then
          say("The worker preparation archive must include the previous research price.")
          return
        end
        state.purpose, state.source_mods = "addon-change", {}
        for name, active_version in pairs(script.active_mods) do state.source_mods[name] = active_version end
      end
    end
    if saved and saved.mir == version then state.was_paused = saved.was_paused end
    game.tick_paused, storage[checkpoint.key] = true, state
    if not legacy then watch_addon_preparation() end
    say(q114 and "BobTech science terms recorded. Save this paused copy under a new name and exit."
      or "Worker research recorded. Save this paused copy under a new name and exit.")
  else
    say(help)
  end
end)
