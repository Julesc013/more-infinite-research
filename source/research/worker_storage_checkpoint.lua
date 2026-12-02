-- Validate native worker queue observations and retain research terms while
-- the source copy is available. Factorio can discard work during conversion.
local native_queue = require("research.native_research_queue")
local worker_contract = require("research.worker_storage_contract")
local mod_data = prototypes and prototypes.mod_data
local prepared_recipe_work = mod_data and mod_data["mir-prepared-recipe-work"]
local credit_contracts = prepared_recipe_work and require("research.native_credit_contracts")
local M = {key="mir_worker_storage_engine_checkpoint", source_base="1.1.110",
  legacy_mir="4.7.20002", canonical_worker="worker-robots-storage-4", ordinary_worker="mir-worker-storage-default-4"}
local MIR, WORKER, ORDINARY = "more-infinite-research", M.canonical_worker, M.ordinary_worker
M.preparation_mod, M.preparation_version = "mir-worker-storage-preparation", "0.1.0"
local LEGACY_BASE, LEGACY_SE = "2.0.77", "0.7.57"
local SPACE_AGE_ENGINE_MODS = {base=true, ["elevated-rails"]=true, quality=true, recycler=true, ["space-age"]=true}
M.published_space_age = "published473-space-age"
M.published_space_age_mir = "4.7.21003"

local function require_frame(condition, reason)
  if not condition then error("MIR worker engine upgrade: " .. reason .. ". Keep the original save.", 0) end
end

-- The edition code identifies the engine. Only the minor and patch order MIR releases.
function M.decode_worker_version(version)
  if type(version) ~= "string" or #version > 13 then return nil end -- 5.65535.21099
  local minor_text, edition, patch = version:match("^5%.(%d+)%.(%d%d%d)(%d%d)$")
  if edition ~= "110" and edition ~= "200" and edition ~= "210" then return nil end
  local minor = tonumber(minor_text)
  if minor == nil or minor > 65535 or tostring(minor) ~= minor_text then return nil end
  return "f" .. edition, minor * 100 + tonumber(patch)
end

function M.matches_engine_upgrade_versions(old_version, new_version)
  local old_edition, old_order = M.decode_worker_version(old_version)
  local new_edition, new_order = M.decode_worker_version(new_version)
  -- The 5.0 reader admitted the original checkpoint across patch numbers.
  return old_edition == "f110" and new_edition == "f200" and (old_order < 100 or old_order <= new_order)
end

function M.valid_progress(value)
  return type(value) == "number" and value >= 0 and value < 1
end

function M.native_queue(force)
  return native_queue.validate(force.research_queue, 1000)
end

function M.work_terms(technology)
  local terms = {technology.research_unit_count, technology.research_unit_energy}
  require_frame(type(terms[1]) == "number" and terms[1] > 0 and type(terms[2]) == "number" and terms[2] > 0,
    "native research price or time is unavailable on " .. technology.name)
  local ingredients = technology.research_unit_ingredients
  require_frame(type(ingredients) == "table" and #ingredients > 0 and #ingredients <= 32,
    "native science is unavailable on " .. technology.name)
  for _, ingredient in ipairs(ingredients) do
    require_frame(type(ingredient.name) == "string" and type(ingredient.amount) == "number" and ingredient.amount > 0,
      "invalid native science on " .. technology.name)
    terms[#terms + 1] = ingredient.name
    terms[#terms + 1] = ingredient.amount
  end
  return terms
end

local function prepared_recipe_transfers(saved, row, force, equal)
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
        and #(holder.prototype.effects or {}) == 0 and equal(original.terms, M.work_terms(holder)),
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
      local current = M.work_terms(source)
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

-- Loading a changed price can scale a fraction while retaining paid units.
-- The paused original owns both the quote and the fraction used for transfer.
local function expected_progress(original, observed, transfer)
  return original == observed or transfer and credit_contracts.matches_prepared_progress(original, observed, transfer)
end

local function worker_terms(technology)
  local prototype = technology and technology.prototype
  local effects = prototype and prototype.effects
  local effect = type(effects) == "table" and #effects == 1 and effects[1]
  require_frame(effect and effect.type == "worker-robot-storage" and type(effect.modifier) == "number"
    and prototype.max_level == 4294967295 and technology.level >= 4 and not technology.researched,
    "the public worker is not an infinite native worker4")
  local terms = M.work_terms(technology)
  terms[#terms + 1] = effect.modifier
  return terms
end

function M.capture(read_saved_progress, identity, preserve_flags)
  identity = identity or WORKER
  local saved = {schema=1, tick=game.tick, was_paused=game.tick_paused, mir=script.active_mods[MIR], forces={}}
  for _, force in pairs(game.forces) do
    local worker = force.technologies[identity]
    local terms = worker_terms(worker)
    local queue, parked, paid = {}, {}, {}
    local current = force.current_research
    local fraction = force.research_progress
    local native, reason = M.native_queue(force)
    require_frame(native, reason)
    for index, technology in ipairs(native) do
      local name = technology.name
      local prior = read_saved_progress(force, technology) or 0
      require_frame(M.valid_progress(prior), "invalid native queued progress")
      queue[index], parked[name] = name, prior
      if name ~= identity and (prior > 0 or current and current.name == name and fraction > 0) then
        paid[name] = {level=technology.level, terms=M.work_terms(technology)}
      end
    end
    local worker_progress = read_saved_progress(force, worker) or 0
    require_frame(queue[1] == (current and current.name) and M.valid_progress(fraction) and M.valid_progress(worker_progress),
      "current native research or progress differs from the queue")
    saved.forces[force.index] = {name=force.name, bonus=force.worker_robots_storage_bonus,
      level=worker.level, terms=terms, saved_progress=worker_progress,
      queue=queue, queued_saved=parked, current_progress=fraction, paid=paid}
    if identity == ORDINARY or preserve_flags then
      saved.forces[force.index].enabled = worker.enabled
      saved.forces[force.index].visible = worker.visible_when_disabled
    end
  end
  require_frame(next(saved.forces) ~= nil, "no force research was observed")
  return saved
end

local SPACE_AGE_WORKER_SETTINGS = {
  enabled="enable", base_cost="cost-base", linear_increment="cost-linear-increment",
  growth_factor="cost-growth", max_level="max-level", research_time="research-time",
  effect_percent="effect-per-level",
}

function M.capture_published_space_age(read_saved_progress)
  local saved = M.capture(read_saved_progress, WORKER, true)
  saved.purpose = M.published_space_age
  saved.fingerprint = worker_contract.fingerprint(prototypes.technology[WORKER])
  saved.settings = {}
  for key, suffix in pairs(SPACE_AGE_WORKER_SETTINGS) do
    local setting = settings.startup["mir-" .. suffix .. "-worker-robots-storage"]
    local value = setting and setting.value
    require_frame(key == "enabled" and type(value) == "boolean"
      or key ~= "enabled" and worker_contract.finite(value), "the old worker setting is unavailable: " .. suffix)
    saved.settings[key] = value
  end
  return saved
end

local function prepare()
  local active = script.active_mods
  local edition = M.decode_worker_version(active[MIR])
  require_frame(active.base == M.source_base and edition == "f110", "prepare in the Factorio 1.1 edition")
  return M.capture(function(force, technology) return force.get_saved_technology_progress(technology) end)
end

local function watch_prepared_copy()
  script.on_event(defines.events.on_tick, global[M.key] and function()
    global[M.key] = nil
    script.on_event(defines.events.on_tick, nil)
  end or nil)
end

function M.register_source()
  script.on_load(watch_prepared_copy)
  local help = {"mir-command.worker-engine-upgrade"}
  commands.add_command("mir-worker-storage-recovery", help, function(command)
    local player = command.player_index and game.get_player(command.player_index)
    local function say(message)
      if player then player.print(message) else log(type(message) == "string" and "[MIR worker recovery] " .. message or message) end
    end
    if command.player_index and not (player and player.admin) then say(help); return end
    if command.parameter == "cancel" then
      local saved = global[M.key]
      if not saved then say("There is no worker engine upgrade preparation to cancel."); return end
      global[M.key] = nil
      watch_prepared_copy()
      game.tick_paused = saved.was_paused
      say("Cancelled the worker engine upgrade preparation.")
    elseif command.parameter == "prepare" then
      if not global[M.key] then
        local ok, saved = pcall(prepare)
        if not ok then say(saved); return end
        game.tick_paused = true
        global[M.key] = saved
        watch_prepared_copy()
      end
      say("Worker research recorded. Save this paused copy under a new name before opening it in Factorio 2.0.")
    else
      say(help)
    end
  end)
end

function M.legacy_preparation_profile(original)
  if type(original) ~= "table" or getmetatable(original) ~= nil or original[M.preparation_mod] ~= nil then return nil end
  if original[MIR] == M.legacy_mir and original.base == LEGACY_BASE and original["space-exploration"] == LEGACY_SE then
    return "published472-space-exploration"
  end
  if original[MIR] ~= M.published_space_age_mir or (original.base ~= "2.1.24" and original.base ~= "2.1.25")
      or original["space-exploration"] ~= nil then return nil end
  for name in pairs(SPACE_AGE_ENGINE_MODS) do
    if original[name] ~= original.base then return nil end
  end
  return M.published_space_age
end

local function advances_space_age_patch(active, original)
  return type(original) == "table" and original.base == "2.1.24" and active.base == "2.1.25"
end

local function matches_preparation_selection(active, original, patch_upgrade)
  if M.legacy_preparation_profile(original) == nil then return false end
  for name, version in pairs(original) do
    local expected = patch_upgrade and SPACE_AGE_ENGINE_MODS[name] and active.base or version
    if name ~= MIR and active[name] ~= expected then return false end
  end
  for name in pairs(active) do
    if name ~= MIR and name ~= M.preparation_mod and original[name] == nil then return false end
  end
  return true
end

function M.matches_preparation_selection(active, original)
  return matches_preparation_selection(active, original, false)
end

local function preparation_snapshot(active)
  require_frame(active[M.preparation_mod] == M.preparation_version and remote.interfaces[M.preparation_mod]
    and remote.interfaces[M.preparation_mod].checkpoint, "the worker preparation mod is incompatible")
  return remote.call(M.preparation_mod, "checkpoint")
end

function M.read_legacy_preparation(event, target)
  local changes = type(event) == "table" and event.mod_changes
  local change = type(changes) == "table" and changes[MIR]
  if type(change) ~= "table" then return nil end
  local space_age = target.id == "f210" and change.old_version == M.published_space_age_mir
  if not space_age and (target.id ~= "f200" or change.old_version ~= M.legacy_mir) then return nil end
  local active = script.active_mods
  if active[M.preparation_mod] == nil then return nil end
  local saved = preparation_snapshot(active)
  local prepared = type(saved) == "table" and (space_age and saved.purpose == M.published_space_age
    or not space_age and saved.formula ~= nil and saved.purpose ~= M.published_space_age)
  require_frame(prepared and matches_preparation_selection(active, saved.source_mods,
      space_age and advances_space_age_patch(active, saved.source_mods)),
    "the worker preparation is missing or its mod selection changed")
  return saved
end

local function require_fresh(saved)
  require_frame(saved.schema == 1 and type(saved.tick) == "number" and game.tick >= saved.tick
    and game.tick - saved.tick <= 1 and type(saved.was_paused) == "boolean"
    and type(saved.forces) == "table", "the preparation expired")
end

function M.read_addon_change_preparation(event, target)
  local active = script.active_mods
  if target.id ~= "f200" or active[M.preparation_mod] == nil or active.base ~= LEGACY_BASE
      or active["space-exploration"] ~= LEGACY_SE then return nil end
  local saved = preparation_snapshot(active)
  if type(saved) ~= "table" or saved.purpose ~= "addon-change" then return nil end
  require_fresh(saved)
  local previous, changes = saved.source_mods, type(event) == "table" and event.mod_changes
  require_frame(saved.mir == active[MIR] and active[MIR] == target.distribution_version
    and type(previous) == "table" and type(changes) == "table" and event.mod_startup_settings_changed == false
    and type(saved.formula) == "string" and #saved.formula > 0 and #saved.formula <= 1024,
    "the prepared add-on change does not match this game")
  for _, retained in ipairs{"base", MIR, "space-exploration", M.preparation_mod} do
    require_frame(previous[retained] == active[retained], "the worker preparation requires its retained engine and providers")
  end
  local function reported(name)
    if previous[name] == active[name] then return true end
    local row = changes[name]
    return type(row) == "table" and row.old_version == previous[name] and row.new_version == active[name]
  end
  for name in pairs(previous) do require_frame(reported(name), "the previous mod selection differs from the preparation") end
  for name in pairs(active) do require_frame(reported(name), "the current mod selection differs from the preparation") end
  for name, row in pairs(changes) do
    require_frame(type(row) == "table" and row.old_version == previous[name] and row.new_version == active[name],
      "the reported mod change differs from the preparation")
  end
  return saved
end

function M.claim(saved, event, target)
  require_frame(type(saved) == "table" and getmetatable(saved) == nil, "invalid preparation")
  local active = script.active_mods
  local changes = type(event) == "table" and event.mod_changes
  local base = type(changes) == "table" and changes.base
  local mir = type(changes) == "table" and changes[MIR]
  local matching_mir = type(mir) == "table" and mir.old_version == saved.mir and mir.new_version == active[MIR]
    and active[MIR] == target.distribution_version
  if saved.purpose == M.published_space_age then
    local original = saved.source_mods
    local patch_upgrade = advances_space_age_patch(active, original)
    require_frame(target.id == "f210" and matching_mir and saved.mir == M.published_space_age_mir
      and getmetatable(event) == nil and getmetatable(changes) == nil
      and type(event.mod_startup_settings_changed) == "boolean"
      and M.legacy_preparation_profile(original) == M.published_space_age
      and matches_preparation_selection(active, original, patch_upgrade)
      and saved.formula == nil and saved.native_credit_source == nil,
      "open the prepared Space Age copy with its matching engine and mod selection")
    if patch_upgrade then
      for name in pairs(SPACE_AGE_ENGINE_MODS) do
        require_frame(changes[name] ~= nil, "the prepared Space Age copy has a different mod-change event")
      end
    end
    for name, change in pairs(changes) do
      local previous = patch_upgrade and SPACE_AGE_ENGINE_MODS[name] and original[name] or active[name]
      require_frame(type(change) == "table" and getmetatable(change) == nil and (name == MIR
        or active[name] ~= nil and change.old_version == previous and change.new_version == active[name]),
        "the prepared Space Age copy has a different mod-change event")
    end
    require_fresh(saved)
    return nil
  end
  local matching_package = target.id == "f200" and active.base == target.minimum_base and matching_mir
  if saved.formula ~= nil then
    require_frame(matching_package and saved.mir == M.legacy_mir and active["space-exploration"] == LEGACY_SE
      and event.mod_startup_settings_changed == false and type(saved.formula) == "string"
      and #saved.formula > 0 and #saved.formula <= 1024,
      "open the prepared Space Exploration copy with its previous mod selection and settings")
  else
    require_frame(matching_package and type(base) == "table" and base.old_version == M.source_base
      and base.new_version == active.base and M.matches_engine_upgrade_versions(saved.mir, active[MIR]),
      "open the prepared copy with its matching Factorio 2.0 edition")
  end
  require_fresh(saved)
  return saved.formula
end

local function observed_bonus(saved, force, planned_bonus)
  local bonus = force.worker_robots_storage_bonus
  if saved.formula and planned_bonus and planned_bonus.force_index == force.index
      and planned_bonus.before == bonus then
    bonus = planned_bonus.after
  end
  return bonus
end

-- Only zero or absent work may be supplied by the paused source. Any surviving
-- nonzero progress, force state or queue order has to corroborate that source.
function M.restore_frame(saved, force, native, equal, planned_bonus)
  local row = saved.forces[force.index]
  require_frame(type(row) == "table" and row.name == force.name
    and row.level == native.next_level and not native.researched,
    "worker force or level changed on " .. force.name)
  require_frame(row.bonus == observed_bonus(saved, force, planned_bonus), "worker cargo changed on " .. force.name)
  require_frame(equal(row.terms, worker_terms(native.technology)), "worker price or science changed on " .. force.name)
  require_frame(type(row.queue) == "table" and type(row.queued_saved) == "table"
    and type(row.paid) == "table" and #row.queue <= 1000
    and M.valid_progress(row.current_progress) and M.valid_progress(row.saved_progress),
    "invalid prepared queue or progress on " .. force.name)
  local space_age = saved.purpose == M.published_space_age
  if space_age then
    require_frame(type(row.enabled) == "boolean" and type(row.visible) == "boolean"
      and row.enabled == native.enabled and row.visible == native.visible,
      "prepared worker enablement or visibility changed on " .. force.name)
  end
  local same_engine = space_age or saved.formula ~= nil
  local transfers
  if same_engine then
    -- The same engine can corroborate the entire checkpoint. Missing work
    -- does not get the restoration allowance used across the 1.1 boundary.
    if saved.mir == M.legacy_mir and saved.native_credit_source ~= nil then
      transfers = prepared_recipe_transfers(saved, row, force, equal)
      -- An unchanged fraction, including zero for queued research, does not
      -- establish that the original force's native quote survived.
      for name, paid in pairs(row.paid) do
        local technology = force.technologies[name]
        local count = type(paid) == "table" and type(paid.terms) == "table" and paid.terms[1]
        require_frame(type(count) == "number" and count > 0 and count % 1 == 0
          and technology and paid.level == technology.level
          and (count == technology.research_unit_count or transfers and transfers[name]),
          "prepared research price changed on " .. force.name .. ": " .. name)
      end
    end
    local head = transfers and transfers[row.queue[1]]
    local observed_saved = native.queued_saved
    if transfers then
      observed_saved = {}
      for name, value in pairs(native.queued_saved) do
        local transfer = transfers[name]
        observed_saved[name] = transfer and expected_progress(row.queued_saved[name], value, transfer)
          and row.queued_saved[name] or value
      end
    end
    require_frame(native.saved_progress == row.saved_progress
      and expected_progress(row.current_progress, native.current_progress, head)
      and equal(row.queue, native.queue) and equal(row.queued_saved, observed_saved),
      "same-engine checkpoint progress or queue changed on " .. force.name)
  end
  require_frame(native.saved_progress == 0 or native.saved_progress == row.saved_progress,
    "surviving worker progress changed on " .. force.name)
  local index, occurrences = 1, 0
  local queue_changed = not equal(row.queue, native.queue)
  local worker_queued = row.queued_saved[WORKER] ~= nil
  for _, name in ipairs(row.queue) do
    local technology = force.technologies[name]
    local parked = row.queued_saved[name]
    require_frame(technology and M.valid_progress(parked), "prepared queued technology is unavailable on " .. force.name)
    if name == native.queue[index] then index = index + 1 end
    if name == WORKER then occurrences = occurrences + 1 end
    local active = name == row.queue[1] and row.current_progress or parked
    local native_parked = technology.saved_progress
    local transfer = transfers and transfers[name]
    require_frame(native_parked == 0 or expected_progress(parked, native_parked, transfer)
      or expected_progress(active, native_parked, transfer),
      "surviving queued research changed on " .. force.name)
    if native.current == name then
      require_frame(native.current_progress == 0 or expected_progress(active, native.current_progress, transfer),
        "surviving active research changed on " .. force.name)
    end
    if name ~= WORKER and not transfer and (parked > 0 or active > 0) and (worker_queued or space_age) then
      local paid = row.paid[name]
      require_frame(type(paid) == "table" and paid.level == technology.level
        and equal(paid.terms, M.work_terms(technology)), "queued research price changed on " .. force.name .. ": " .. name)
    end
  end
  require_frame(index == #native.queue + 1, "surviving queue order changed on " .. force.name)
  if occurrences == 0 and not transfers then
    require_frame(not queue_changed and native.current_progress == row.current_progress
      and equal(native.queued_saved, row.queued_saved), "unrelated native research changed on " .. force.name)
  end
  if same_engine then
    if transfers then native.prepared_recipe_transfers = transfers end
    return native
  end
  local restored = {}
  for key, value in pairs(native) do restored[key] = value end
  restored.saved_progress, restored.occurrences = row.saved_progress, occurrences
  restored.queue, restored.queued_saved = row.queue, row.queued_saved
  restored.current, restored.current_progress = row.queue[1], row.current_progress
  restored.allowance = math.max(occurrences, row.saved_progress > 0 and 1 or 0)
  return restored
end

function M.restore_addon_change_frame(saved, force, native, holder, equal, planned_bonus)
  local row = saved.forces[force.index]
  require_frame(type(row) == "table" and row.name == force.name and not native.researched
    and row.level == native.next_level and row.bonus == observed_bonus(saved, force, planned_bonus),
    "the prepared worker force, level or cargo changed on " .. force.name)
  require_frame(type(row.terms) == "table" and type(row.terms[1]) == "number"
    and row.terms[1] > 0 and row.terms[1] < math.huge and type(row.queue) == "table"
    and type(row.paid) == "table" and type(row.queued_saved) == "table"
    and type(row.enabled) == "boolean" and type(row.visible) == "boolean"
    and M.valid_progress(row.saved_progress) and M.valid_progress(row.current_progress),
    "the prepared worker work is invalid on " .. force.name)
  local terms = worker_terms(holder)
  local previous_count = row.terms[1]
  terms[1] = previous_count -- Read the level-specific count after native transfer.
  require_frame(equal(row.terms, terms), "the retained worker science or effect differs on " .. force.name)
  require_frame(equal(row.queue, native.queue) and native.current == row.queue[1],
    "the prepared worker queue changed on " .. force.name)
  local function same_paid(current, previous)
    return M.valid_progress(current) and M.valid_progress(previous)
      and math.abs(current * native.count - previous * previous_count) <= 1e-6
  end
  require_frame(native.saved_progress == row.saved_progress or same_paid(native.saved_progress, row.saved_progress),
    "the prepared parked worker work changed on " .. force.name)
  require_frame((native.current == ORDINARY and same_paid(native.current_progress, row.current_progress))
    or (native.current ~= ORDINARY and native.current_progress == row.current_progress),
    "the prepared active research changed on " .. force.name)
  for name, parked in pairs(native.queued_saved) do
    local before = row.queued_saved[name]
    require_frame(parked == before or name == ORDINARY and same_paid(parked, before),
      "prepared queue progress changed on " .. force.name)
    local paid = row.paid[name]
    if name ~= ORDINARY and (parked > 0 or native.current == name and native.current_progress > 0) then
      local technology = force.technologies[name]
      require_frame(type(paid) == "table" and technology and technology.level == paid.level
        and equal(paid.terms, M.work_terms(technology)),
        "prepared queued research terms changed on " .. force.name .. ": " .. name)
    end
  end
  local restored = {}
  for key, value in pairs(native) do restored[key] = value end
  restored.count, restored.saved_progress, restored.current_progress = previous_count, row.saved_progress, row.current_progress
  restored.queued_saved = row.queued_saved
  restored.enabled, restored.visible = row.enabled, row.visible
  restored.allowance = math.max(native.occurrences, row.saved_progress > 0 and 1 or 0)
  return restored
end

return M
