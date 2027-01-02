-- Explicit control-stage composition for the private MIR5 Library slice.
--
-- Modules are loaded at control parse time. This is deliberately a small,
-- named set of bindings rather than a generic event dispatcher: lifecycle
-- remains the sole cap-policy owner and the Library owns only its own view
-- callbacks.
local lifecycle = require("runtime.lifecycle")
local competing_retirements_active = lifecycle.competing_retirements_active or function() return false end
local library = require("runtime.library")
local catalogue = require("runtime.catalogue")
local runtime_api = require("api.v1.runtime")
local settings_profile = require("runtime.settings_profile")
local settings_commands = require("runtime.settings_commands")
local diagnostics = helpers and type(helpers.write_file) == "function" and require("runtime.diagnostics")
local passive_repair = require("runtime.passive_repair")
local effective = require("runtime.configuration")
local migration_outcome = require("runtime.migration_outcome")
local migration_report = require("runtime.migration_report")
local target = require("platform.target")
local function required_runtime_export(module, component, name)
  local value = module[name]
  if type(value) ~= "function" then
    error("MIR runtime " .. component .. " requires callable " .. name, 2)
  end
  return value
end
required_runtime_export(lifecycle, "caps", "preflight")
local worker_storage_route_export
local worker_default_split_export
local finite_research_speed_provider_export
local native_continuation_routes, native_continuation_creators, continuation_history
local finite_research_speed, worker_robot_storage = false, false
if target.id == "f200" or target.id == "f210" then
  worker_storage_route_export = required_runtime_export(catalogue, "catalogue", "worker_storage_route")
  worker_default_split_export = required_runtime_export(catalogue, "catalogue", "worker_default_split")
  finite_research_speed_provider_export = required_runtime_export(catalogue, "catalogue", "finite_research_speed_provider")
  native_continuation_routes, native_continuation_creators =
    required_runtime_export(catalogue, "catalogue", "native_continuation_routes")()
  -- Load even when this destination has no selected native route.  A prior
  -- saved marker must compare that empty selection during configuration;
  -- otherwise a provider that removed every family could bypass the guard.
  continuation_history = require("runtime.native_continuation_history")
  -- History has no authority to authenticate an older worker source.  Keep
  -- its small bridge classifier beside the established modern checkpoint
  -- reader, so reduced targets do not acquire that dependency merely by
  -- sharing the compact history module.
  local worker_checkpoint = require("research.worker_storage_checkpoint")
  local engine_mods = {base=true, ["space-age"]=true, ["elevated-rails"]=true, quality=true, recycler=true}
  continuation_history.set_established_worker_bridge(function(event)
    local changes = type(event) == "table" and event.mod_changes
    local mir = type(changes) == "table" and changes["more-infinite-research"]
    local active = script and script.active_mods
    if type(mir) ~= "table" or type(mir.old_version) ~= "string"
        or type(active) ~= "table" or mir.new_version ~= active["more-infinite-research"] then return nil end
    for name, change in pairs(changes) do
      if name ~= "more-infinite-research" and not engine_mods[name]
          and (type(change) ~= "table" or change.old_version ~= change.new_version) then return nil end
    end
    local base = changes.base
    if worker_checkpoint.matches_engine_upgrade_versions(mir.old_version, active["more-infinite-research"])
        and type(base) == "table" and base.old_version == worker_checkpoint.source_base
        and base.new_version == active.base then
      return "f110-prepared"
    end
    if target.id == "f200" and mir.old_version == "4.7.20003" then return "published473-f200" end
    if target.id == "f210" and mir.old_version == "4.7.20003"
        and worker_checkpoint.f200_f210_engine_hop(active.base, base, target.minimum_base) then
      return "published473-f200"
    end
    if target.id == "f210" and mir.old_version == "4.7.21003" then return "published473-f210" end
    return nil
  end)
  finite_research_speed = require("runtime.finite_research_speed")
  worker_robot_storage = require("runtime.worker_robot_storage")
  for _, name in ipairs({"default_owner_completion_pending_tick", "default_owner_on_completion_tick",
      "prepared_queue_pending", "on_prepared_queue_tick", "needs_external_default_effects_reset",
      "reconcile_external_default_effects_reset", "reconcile_external_default_pause"}) do
    required_runtime_export(worker_robot_storage, "worker storage", name)
  end
  local worker_values = effective.streams and effective.streams["worker-robots-storage"]
  worker_robot_storage.configure(worker_values and worker_values.max_level, worker_values and worker_values.enabled)
end
local function worker_storage_route()
  if worker_storage_route_export == nil then return nil end
  return worker_storage_route_export()
end
local WORKER_DEFAULT_SPLIT = worker_robot_storage and worker_default_split_export() or false
local configured_worker_route = worker_storage_route()
local WORKER_ORDINARY_DEFAULT = WORKER_DEFAULT_SPLIT and configured_worker_route == nil
local WORKER_EXTERNAL
if worker_robot_storage and configured_worker_route == nil and native_continuation_routes then
  local route = native_continuation_routes["worker-robots-storage"]
  if route and not route.owned then
    WORKER_EXTERNAL = worker_robot_storage.generic_external(route, native_continuation_creators)
  end
end
local function worker_storage_mutating(event)
  return worker_robot_storage and worker_robot_storage.default_owner_mutating(event) or false
end
local function finite_research_speed_provider()
  if finite_research_speed_provider_export == nil then return nil end
  return finite_research_speed_provider_export()
end
local DISCOVERY_TREE = script and script.active_mods and script.active_mods.discovery_tree ~= nil
local native_credits, legacy_module_credits, legacy_cannon_credits
if target.recipe_productivity == true then
  native_credits = require("runtime.native_credits")
  -- Absence of this optional subsystem is decided above. Its history and
  -- paid-work callbacks are mandatory once it is active; a broken interface
  -- must not skip admission or silently drop continuation events.
  for _, name in ipairs({"preflight_family_transition", "preflight_force_created",
      "preflight_force_reset", "preflight_forces_merged", "preflight_technology_effects_reset",
      "needs_research_events", "on_research_finished", "on_research_cancelled"}) do
    required_runtime_export(native_credits, "native credits", name)
  end
  legacy_module_credits = require("runtime.legacy_module_credits")
  legacy_cannon_credits = require("runtime.legacy_cannon_credits")
end
local spoilage_contribution = require("runtime.spoilage_contribution")
local repair_config = {enabled = effective.passive_repair_enabled == true}
-- The Space Age lifecycle body is absent from base-only control stages.
local scripted_effects, native_gun_credits
local active_mods = script and script.active_mods or mods or {}
local gun_credit_state = target.recipe_productivity and require("runtime.native_gun_credit_state")
local se_system_force = target.id == "f200" and active_mods["space-exploration"] == "0.7.57"
  and require("runtime.space_exploration_system_force")
if type(active_mods) == "table" and active_mods["space-age"] ~= nil then
  scripted_effects = require("runtime.scripted_effects")
  if target.recipe_productivity == true then
    native_gun_credits = require("runtime.native_gun_credits")
    native_gun_credits.set_retirement_policy(lifecycle.reconcile_retired_paid_work)
    lifecycle.set_retired_work_observer(native_gun_credits.has_retired_work)
  end
end
-- A removed provider is absent from script.active_mods by the time the
-- configuration callback runs. Keep this finite list aligned with the exact
-- F200 runtime adapters; it also recognizes a current F210 provider without
-- importing the F200 adapter.
local COMPETING_PROVIDER_IDS = {
  "ExpandedProductivityResearch",
  "plates-n-circuit-productivity",
  "Science_packs_productivity",
  "bioflux-productivity",
  "fish-productivity",
  "crafting-efficiency-2",
  "ProductivityResearch",
}

local function has_competing_provider(values)
  if type(values) ~= "table" then return false end
  for index = 1, #COMPETING_PROVIDER_IDS do
    if values[COMPETING_PROVIDER_IDS[index]] ~= nil then return true end
  end
  return false
end

-- A bounded foreign-owner adapter is needed only while its named provider is
-- present. It owns no module discovery and is imported before callbacks.
local competing_productivity
if target.id == "f200" and has_competing_provider(active_mods) then
  competing_productivity = require("runtime.competing_productivity")
end

local function relevant_competing_provider_transition(event)
  if competing_productivity ~= nil then return true end
  if has_competing_provider(active_mods) then return true end
  local changes = event and event.mod_changes
  if type(changes) ~= "table" then return false end
  for index = 1, #COMPETING_PROVIDER_IDS do
    local change = changes[COMPETING_PROVIDER_IDS[index]]
    if type(change) == "table" and type(change.old_version) == "string" then return true end
  end
  return false
end

-- Historical JSON carrier recovery is independent of caps and scripted
-- contributions. No K2 body or migration state exists on an inactive profile.
local imersite, imersite_contract, imersite_change
if active_mods.Krastorio2 and active_mods["Krastorio2-spaced-out"]
    and active_mods.Krastorio2Assets and active_mods["k2so-assets"] and active_mods["space-age"]
    and type(active_mods.base) == "string" and active_mods.base:match("^2%.1%.") then
  imersite_contract = require("research.k2_imersite")
  imersite = require("runtime.k2_imersite_migration")
  imersite_change = effective.streams[imersite_contract.stream].effect_percent / 100
end

local function imersite_state()
  local value = storage[imersite_contract.storage_key]
  if value ~= nil and (type(value) ~= "table" or value.schema ~= 1 or type(value.forces) ~= "table") then
    migration_outcome.defer("imersite-handoff-unverified", "MIR unsupported Imersite migration storage", nil, imersite_contract.stream)
  end
  return value
end

local function imersite_inputs()
  local state = imersite_state() or {schema=1,forces={}}
  local namespace = storage.mir
  local adoption = type(namespace) == "table" and namespace.productivity_family_adoption
  local legacy = type(adoption) == "table" and adoption.k2_imersite_staged_migration
  if type(legacy) ~= "table" then legacy = nil end
  return state, legacy
end

local function preflight_imersite(held_queues)
  local state, legacy = imersite_inputs()
  return imersite.preflight_forces(game.forces, imersite_change, state.forces, legacy, held_queues)
end

local function reconcile_imersite(selected_force, checked)
  if not imersite then return end
  local state, legacy = imersite_inputs()
  if selected_force then
    imersite.reconcile_force(selected_force,imersite_change,state.forces,legacy and legacy[selected_force.index] or nil)
  else
    imersite.reconcile_forces(game.forces,imersite_change,state.forces,legacy,checked)
  end
  if next(state.forces) ~= nil then storage[imersite_contract.storage_key] = state end
end

local function initialize_imersite(force)
  if not imersite then return end
  if force then
    local state = imersite_state()
    if state then state.forces[force.index] = nil end
    imersite.initialize_force(force,imersite_change)
  else
    for _, candidate in pairs(game.forces) do imersite.initialize_force(candidate,imersite_change) end
  end
end

local M = {}

local API_INTERFACE = "more-infinite-research.api.v1"
local BROWSER_INTERFACE = "more-infinite-research-browser"
local SETTINGS_INTERFACE = "more-infinite-research-settings"
local repair_scheduled
local on_repair_tick
local translation_scheduled
local translation_maintenance_callback
local reconcile_translations
local bind_runtime_events, on_library_native_refresh
local library_events_scheduled
local report_events_scheduled
local credit_events_scheduled
local gun_credit_events_scheduled
local worker_events_scheduled
local worker_effects_reset_scheduled
local worker_held_force_events_scheduled
local worker_completion_tick_scheduled
local library_refresh_scheduled
local browser_families = {all = true, external = true, mir = true}
for _, declaration in ipairs(catalogue.declared()) do
  browser_families[declaration.family] = true
end

-- Keep the shipped unversioned bucket in place, including saved LuaEntity
-- references. Neither a closed Library nor a disabled fresh feature allocates
-- this namespace; unrelated historical MIR fields stay with their owner.
local function repair_state(read_only)
  local namespace = storage.mir
  if namespace ~= nil and type(namespace) ~= "table" then
    if read_only then return nil end
    error("MIR invalid saved namespace")
  end
  local value = namespace and namespace.passive_repair
  if value ~= nil and type(value) ~= "table" then
    if read_only then return nil end
    error("MIR invalid passive repair state")
  end
  return value
end

local function save_repair_state(value)
  if value == nil then return end
  if storage.mir == nil then storage.mir = {} end
  storage.mir.passive_repair = value
end

local function schedule_repair(needed)
  needed = needed == true
  if repair_scheduled == needed then return end
  script.on_nth_tick(passive_repair.repair_interval_ticks, needed and on_repair_tick or nil)
  repair_scheduled = needed
end

local function reconcile_repair()
  local value, facts = passive_repair.reconcile(repair_config, repair_state())
  save_repair_state(value)
  schedule_repair(facts.needs_schedule)
end

local function on_entity_damaged(event)
  local value, facts = passive_repair.on_entity_damaged(game, repair_config, repair_state(), event)
  save_repair_state(value)
  schedule_repair(facts.needs_schedule)
end

on_repair_tick = function(event)
  local value, facts = passive_repair.on_nth_tick(game, repair_config, repair_state(), event)
  save_repair_state(value)
  schedule_repair(facts.needs_schedule)
end

-- The Library exposes a read-only answer based on its bounded durable
-- request ledger. It keeps translation cleanup independent from the shipped
-- repair cadence: no queue means no 61-tick callback is installed.
local function schedule_translations(needed)
  needed = needed == true
  if translation_scheduled == needed then return end
  script.on_nth_tick(library.translation_maintenance_ticks, needed and translation_maintenance_callback or nil)
  translation_scheduled = needed
end

reconcile_translations = function(open, pending)
  schedule_translations(library.subscription_needs() == true)
  if open == nil then open, pending = library.native_subscription_needs() end
  bind_runtime_events(open == true)
  pending = pending == true
  if library_refresh_scheduled ~= pending then
    script.on_nth_tick(library.native_refresh_ticks, pending and on_library_native_refresh or nil)
    library_refresh_scheduled = pending
  end
end

translation_maintenance_callback = function(event)
  library.on_translation_maintenance(event)
  reconcile_translations()
end

local function valid(value)
  return value ~= nil and value.valid ~= false
end

local function player_for(index)
  if type(index) ~= "number" or not game or type(game.get_player) ~= "function" then return nil end
  local ok, player = pcall(function() return game.get_player(index) end)
  if not ok or not valid(player) then return nil end
  return player
end

local function browser_options(player, options)
  if type(options) ~= "table" then return nil end
  local result = {}
  if type(options.search) == "string" then result.search = options.search end
  if options.tab == "research" or options.tab == "settings" or options.tab == "queue"
      or options.tab == "availability" or options.tab == "help" then
    result.tab = options.tab
  end
  if options.settings_scope == "research" or options.settings_scope == "options" then
    result.settings_scope = options.settings_scope
  end
  if type(options.settings_search) == "string" then result.settings_search = options.settings_search end
  if type(options.family) == "string" and browser_families[options.family] == true then
    result.family = options.family
  end
  if options.mode == 1 or options.mode == 2 or options.mode == 3 then result.mode = options.mode end
  if type(options.status) == "number" and options.status == math.floor(options.status)
      and options.status >= 1 and options.status <= 4 then
    result.status = options.status
  end
  if type(options.visibility) == "number" and options.visibility == math.floor(options.visibility)
      and (options.visibility == 1 or options.visibility == 2) then
    result.visibility = options.visibility
  end
  if options.sort == "progression" or options.sort == "native"
      or options.sort == "name-asc" or options.sort == "name-desc" then
    result.sort = options.sort
  end
  if type(options.page) == "number" and options.page == math.floor(options.page)
      and options.page >= 1 and options.page <= 30000 then
    result.page = options.page
  end
  -- Library validates density, duplicate names, and actual force membership
  -- before persisting this remote list.  Keep this bridge shallow so it does
  -- not duplicate the bounded native lookups or mutate caller-owned input.
  if type(options.hidden) == "table" then result.hidden = options.hidden end

  -- The legacy interface admitted only technologies known to the caller's
  -- native force. Keep that boundary without asking the Library model to
  -- index an arbitrary LuaCustomTable key.
  if type(options.selected) == "string" and options.selected ~= "" and #options.selected <= 160 then
    local ok, technology = pcall(function()
      local force = player.force
      local technologies = force and force.technologies
      return technologies and technologies[options.selected] or nil
    end)
    if ok and valid(technology) then result.selected = options.selected end
  end
  return result
end

local function open_browser(player_index, options)
  local player = player_for(player_index)
  if not player then return false end
  local opened = library.open(player, browser_options(player, options)) ~= nil
  reconcile_translations()
  return opened
end

local function register_interface(name, members, label)
  if not remote or type(remote.add_interface) ~= "function" then
    error("MIR runtime remote interface support is unavailable: " .. name)
  end
  if remote.interfaces and remote.interfaces[name] ~= nil then
    error("MIR " .. label .. " interface collision: " .. name)
  end
  remote.add_interface(name, members)
end

local function add_command()
  -- The guard only accommodates the pure-Lua host controls. Factorio always
  -- supplies commands.add_command to a control-stage mod.
  if not commands or type(commands.add_command) ~= "function" then return end
  commands.add_command("mir-research", {"mir-browser.command"}, function(event)
    local player = player_for(event and event.player_index)
    if player then library.open(player) end
    reconcile_translations()
  end)
  commands.add_command("mir-settings-export", {"mir-command.settings-export"}, settings_commands.export)
  commands.add_command("mir-settings-import-check", {"mir-command.settings-import-check"}, settings_commands.validate)
  if diagnostics then
    commands.add_command("mir-diagnostics-export", {"mir-command.diagnostics-export"},
      function(command) diagnostics.export(command and command.player_index) end)
  end
  if continuation_history then
    commands.add_command("mir-native-continuation-recovery", continuation_history.modern_command_help, function(command)
      local changed_force
      local result = continuation_history.command(command, function(selected)
        return continuation_history.prepare(native_continuation_routes, native_continuation_creators, selected)
      end, function(name, force_name)
        local force = game and game.forces and game.forces[force_name]
        local changed = lifecycle.restore_dedicated_weapon_research(force, name)
        if changed then changed_force = force end
        return changed
      end)
      if changed_force and library_events_scheduled then
        reconcile_translations(library.on_native_state_changed({force=changed_force}))
      end
      return result
    end)
  end
  if worker_robot_storage then
    commands.add_command("mir-worker-storage-recovery", worker_robot_storage.command_help, function(command)
      if worker_robot_storage.command(command, worker_storage_route()) then
        bind_runtime_events(library_events_scheduled)
      end
    end)
  end
end

-- The provider can be removed between saves. No native EPR technology can be
-- trusted after that change, so discard only this exact private schema rather
-- than carrying an old disablement right into a later provider re-addition.
-- This deliberately performs no force or technology write.
local function discard_absent_competing_productivity_state()
  if competing_productivity or storage == nil then return end
  local value = storage.mir_competing_productivity
  if value == nil then return end
  if type(value) ~= "table" or value.schema ~= 1 or type(value.owned_disabled) ~= "table" then
    error("MIR unsupported competing productivity storage", 2)
  end
  storage.mir_competing_productivity = nil
end

local configuration_migration
local load_holds = {}
local load_notices = {}
-- A foreign reset can arrive before normal configuration has built its plan.
local reset_credit_holds = {}
local GUN_FAMILY = "research_electric_shooting_speed"

local function migration_held(scope)
  local held = configuration_migration and configuration_migration.holds[scope]
  if held ~= nil then return held end
  return load_holds[scope] or migration_report.is_held(scope)
end

local function recipe_queue_held(index)
  return migration_held("recipes") or (not configuration_migration and reset_credit_holds[index]) or
    (configuration_migration and configuration_migration.queues and index and configuration_migration.queues[index]) or
    (native_credits and native_credits.is_deferred_force and native_credits.is_deferred_force(index))
end

local function cap_migration_protection(force)
  if migration_held("caps") or recipe_queue_held(force and force.index) then return true end
  local unknown = continuation_history and continuation_history.historical_unknown_families
    and continuation_history.historical_unknown_families()
  local worker = migration_held("worker") or (worker_robot_storage and worker_robot_storage.is_deferred())
  local speed = migration_held("finite-speed") or (finite_research_speed and finite_research_speed.is_deferred())
  local weapon = migration_held("caps-weapons")
  local braking = migration_held("caps-braking")
  local gun = migration_held("guns")
  local held_imersite = imersite and migration_held("imersite")
  local applying = configuration_migration and configuration_migration.families
  if not (worker or speed or weapon or braking or gun or held_imersite or applying) then return unknown or nil end
  local excluded = {}
  for family, value in pairs(unknown or {}) do if value == true then excluded[family] = true end end
  for family in pairs(applying or {}) do excluded[family] = true end
  if worker then excluded["worker-robots-storage"] = true end
  if speed then excluded["research-speed"] = true end
  if weapon then excluded["weapon-shooting-speed"] = true end
  if braking then excluded["braking-force"] = true end
  if gun then excluded[GUN_FAMILY] = true end
  if held_imersite then excluded[imersite_contract.stream] = true end
  return excluded
end

local function add_migration_notice(entries, issue, family, disposition)
  entries[#entries + 1] = {code=issue.code, message=issue.message, detail=issue.detail,
    family=issue.family or family, force_index=issue.force_index, disposition=issue.disposition or disposition,
    scope=issue.scope}
end

local function report_withheld_continuations(entries)
  local withheld = catalogue.native_continuation_withheld and catalogue.native_continuation_withheld()
  if not withheld then return end
  local families = {}
  for family in pairs(withheld) do families[#families + 1] = family end
  table.sort(families)
  for _, family in ipairs(families) do
    add_migration_notice(entries, {code="native-continuation-withheld", detail=withheld[family],
      message="MIR skipped an additional continuation and retained the existing native research. If a previously offered continuation disappeared, saved work can differ."},
      family, "observed")
  end
end

local function gun_hold(entries, holds, issue, event)
  add_migration_notice(entries, issue, GUN_FAMILY, "held")
  local entry = entries[#entries]
  local force = event and (event.force or event.destination or event.research and event.research.force)
  entry.scope, entry.force_index = "guns", entry.force_index or force and force.index
  holds.guns = true
end

local function gun_event(callback, event)
  if not native_gun_credits or configuration_migration or migration_held("guns") then return end
  local changed, issue = native_gun_credits[callback](event)
  if issue then
    local entries, holds = {}, {}
    gun_hold(entries, holds, issue, event)
    migration_report.record(entries, holds)
  end
  if changed or issue then bind_runtime_events(library_events_scheduled) end
end

local function on_init()
  local entries, holds = {}, {}
  report_withheld_continuations(entries)
  local native_credit_plan = native_credits and native_credits.preflight_family_transition(nil, true)
  local gun_plan = native_gun_credits and migration_outcome.read(native_gun_credits.preflight, nil, true)
  if migration_outcome.is_deferred(gun_plan) then gun_hold(entries, holds, gun_plan); gun_plan = nil end
  configuration_migration = {holds=holds}
  local cap_plan = lifecycle.preflight(false)
  if continuation_history then continuation_history.on_init(native_continuation_routes, native_continuation_creators) end
  if worker_robot_storage then
    local route = worker_storage_route()
    worker_robot_storage.on_init(route, WORKER_EXTERNAL)
    worker_robot_storage.default_owner_on_init(route, WORKER_DEFAULT_SPLIT, WORKER_EXTERNAL)
  end
  if finite_research_speed then finite_research_speed.on_init(finite_research_speed_provider()) end
  initialize_imersite()
  if gun_plan then
    local _, issue = native_gun_credits.on_init(gun_plan)
    if issue then
      gun_hold(entries, holds, issue)
      cap_plan = lifecycle.preflight(false)
    end
  end
  lifecycle.on_init(cap_plan)
  if native_credits then native_credits.on_init(native_credit_plan) end
  if competing_productivity then competing_productivity.on_init() end
  if scripted_effects then scripted_effects.on_init() end
  library.on_init()
  reconcile_repair()
  reconcile_translations()
  if se_system_force then se_system_force.observe() end
  if diagnostics then diagnostics.startup("MIR initialization") end
  migration_report.record(entries, holds)
  configuration_migration = nil
  if native_gun_credits or #entries > 0 then bind_runtime_events(library_events_scheduled) end
end

local function provider_added_or_removed(change)
  return type(change) == "table" and (change.old_version ~= nil) ~= (change.new_version ~= nil)
end

local function on_configuration_changed(event)
  local entries, holds, excluded = load_notices, {}, {}
  report_withheld_continuations(entries)
  local function hold(scope, issue, family)
    holds[scope] = true
    if family then excluded[family] = true end
    add_migration_notice(entries, issue, family, "held")
    entries[#entries].scope = scope
  end
  local function preflight(scope, family, reader, ...)
    if migration_held(scope) then
      holds[scope] = true
      if family then excluded[family] = true end
      return nil
    end
    local first, second = migration_outcome.read(reader, ...)
    if not migration_outcome.is_deferred(first) then return first, second end
    hold(scope, first, family)
    return nil
  end

  local continuation_plan = continuation_history
    and continuation_history.preflight(event, native_continuation_routes, native_continuation_creators, true)
  local continuation_prepared = continuation_history and continuation_history.prepared_families(continuation_plan) or {}
  local configuration_new_forces = continuation_history and continuation_history.prepared_new_forces(continuation_plan)
  if configuration_new_forces and next(configuration_new_forces) == nil then configuration_new_forces = nil end
  local se_system_force_plan = se_system_force and se_system_force.preflight(event)
  local changes = event and event.mod_changes
  local muria = type(changes) == "table" and changes.Muria
  local electronic_locomotives = type(changes) == "table" and changes.Electronic_Locomotives
  local mir = type(changes) == "table" and changes["more-infinite-research"]
  local secretas = type(changes) == "table" and changes.secretas
  local existing_mir = type(mir) ~= "table" or mir.old_version ~= nil
  local worker_route = worker_storage_route()
  local worker_default_plan, prepared_recipes, worker_external_hold, worker_external_resume
  if worker_robot_storage then
    if migration_report.is_held("worker") and not load_holds.worker then
      local observed = migration_outcome.read(worker_robot_storage.preflight_external_default_resume,
        event, worker_route, WORKER_DEFAULT_SPLIT, WORKER_EXTERNAL, configuration_new_forces)
      if observed and not migration_outcome.is_deferred(observed) then
        worker_default_plan, worker_external_resume = observed, true
        holds.worker = false
      end
    end
    if not worker_external_resume then
      worker_default_plan, prepared_recipes = preflight("worker", "worker-robots-storage",
        worker_robot_storage.default_owner_preflight, event, worker_route, WORKER_DEFAULT_SPLIT,
        se_system_force_plan and se_system_force_plan.worker_storage_bonus, WORKER_EXTERNAL, configuration_new_forces)
      if worker_default_plan and worker_default_plan.kind == "external-default-hold" then
        worker_external_hold, worker_default_plan = worker_default_plan, nil
        hold("worker", {code="worker-ordinary-research-retained",
          message="MIR kept existing worker cargo research and its paid progress. Automatic cargo research changes are on hold until ownership can be verified."},
          "worker-robots-storage")
      end
    end
  end
  if continuation_history then
    continuation_plan = continuation_history.authorize_deferred(continuation_plan, worker_default_plan, true)
    if continuation_plan and continuation_plan.notice then
      local families = {}
      for family in pairs(continuation_history.unknown_families(continuation_plan)) do
        excluded[family] = true
        families[#families + 1] = family
      end
      table.sort(families)
      for _, family in ipairs(families) do add_migration_notice(entries, continuation_plan.notice, family) end
      if #families == 0 then add_migration_notice(entries, continuation_plan.notice) end
    end
  end
  local worker_provider_handover = worker_robot_storage and not holds.worker
    and worker_robot_storage.default_owner_delegated(worker_default_plan)
  local worker_prepared_default = worker_default_plan and worker_default_plan.prepared_default == true
  local worker_storage_plan
  if worker_robot_storage and not worker_prepared_default and not worker_external_resume and not holds.worker then
    worker_storage_plan = preflight("worker", "worker-robots-storage", worker_robot_storage.preflight, event,
      worker_route, worker_provider_handover and worker_default_plan or nil, WORKER_EXTERNAL)
  end
  if worker_robot_storage and not holds.worker and provider_added_or_removed(secretas) and existing_mir
      and not worker_prepared_default and not worker_robot_storage.plan_prepared(worker_storage_plan) then
    hold("worker", {code="secretas-worker-history-unknown",
      message="Worker cargo research loaded with the current provider. MIR left the earlier cargo levels and paid work unreconciled."},
      "worker-robots-storage")
  end
  if target.id == "f210" and existing_mir then
    if provider_added_or_removed(muria) and not continuation_prepared["weapon-shooting-speed"] then
      hold("caps-weapons", {code="muria-weapon-history-unknown",
        message="MIR left weapon shooting speed as loaded because the Muria change has no verified research history."},
        "weapon-shooting-speed")
    end
    if provider_added_or_removed(electronic_locomotives) and not continuation_prepared["braking-force"] then
      hold("caps-braking", {code="locomotive-braking-history-unknown",
        message="MIR left braking force as loaded because the Electronic Locomotives change has no verified research history."},
        "braking-force")
    end
  end
  local worker_default_caps, worker_baseline
  if worker_robot_storage and not holds.worker and not worker_external_resume then
    worker_default_caps = preflight("worker", "worker-robots-storage",
      lifecycle.preflight_worker_storage_split_caps, worker_default_plan)
  end
  local finite_speed_plan
  if finite_research_speed then
    if continuation_prepared["research-speed"] then
      finite_speed_plan = preflight("finite-speed", "research-speed",
        finite_research_speed.preflight_prepared, finite_research_speed_provider())
    else
      finite_speed_plan = preflight("finite-speed", "research-speed",
        finite_research_speed.preflight, event, finite_research_speed_provider())
    end
  end
  local family_credit_plan
  if native_credits then
    preflight("competing", nil, native_credits.preflight_legacy_preference_transition,
      event, relevant_competing_provider_transition(event))
    local prepared_source, recipe_transfers
    if not holds.worker and prepared_recipes then
      prepared_source, recipe_transfers = prepared_recipes.source, prepared_recipes.transfers
    elseif not holds.worker and worker_default_plan and worker_default_plan.from_preparation_mod then
      prepared_source = worker_default_plan.checkpoint.native_credit_source
      recipe_transfers = {}
      for _, item in ipairs(worker_default_plan.items or {}) do
        if item.restored and item.restored.prepared_recipe_transfers then
          recipe_transfers[item.force.index] = item.restored.prepared_recipe_transfers
        end
      end
    end
    local credit_notices
    family_credit_plan, credit_notices = preflight("recipes", nil, native_credits.preflight_family_transition,
      event, nil, nil, prepared_source, recipe_transfers, true)
    for _, notice in ipairs(credit_notices or {}) do add_migration_notice(entries, notice, nil, "observed") end
  end
  local held_queues = family_credit_plan and family_credit_plan.deferred
  local worker_queue_unverified = holds.recipes and worker_default_plan ~= nil
  if held_queues and worker_default_plan then
    for _, item in ipairs(worker_default_plan.items or {}) do
      if held_queues[item.force.index] then worker_queue_unverified = true; break end
    end
  end
  if worker_queue_unverified and not holds.worker then
    hold("worker", {code="worker-shared-queue-unverified",
      message="MIR kept worker cargo work as loaded because its queue also contains research that could not be verified."},
      "worker-robots-storage")
  end
  if holds.worker and not worker_robot_storage.is_deferred() then
    worker_baseline = worker_robot_storage.preflight_deferred(worker_route, WORKER_DEFAULT_SPLIT, WORKER_EXTERNAL)
  end
  local module_credit_plan = legacy_module_credits and preflight("modules", nil, legacy_module_credits.preflight, event)
  local cannon_credit_plan = legacy_cannon_credits and preflight("cannons", nil, legacy_cannon_credits.preflight, event)
  local gun_was_held = migration_held("guns")
  local gun_credit_plan = native_gun_credits and migration_outcome.read(native_gun_credits.preflight,
    event, false, nil, gun_was_held)
  if migration_outcome.is_deferred(gun_credit_plan) then
    gun_hold(entries, holds, gun_credit_plan)
    gun_credit_plan = nil
  elseif gun_was_held and gun_credit_plan and #gun_credit_plan > 0 then
    -- Re-admit current operation only when the bounded credit plan established
    -- all its historical allowances. Missing holders alone prove no repair.
    holds.guns = false
  end
  local competing_plan
  if competing_productivity and competing_productivity.preflight and not holds.competing then
    competing_plan = preflight("competing", nil, competing_productivity.preflight,
      held_queues)
  end
  local imersite_plan
  if imersite and not holds.recipes then
    imersite_plan = preflight("imersite", imersite_contract.stream, preflight_imersite, held_queues)
  end
  if holds.guns then excluded[GUN_FAMILY] = true end
  configuration_migration = {holds=holds, families=excluded, queues=held_queues}
  local cap_plan = preflight("caps", nil, lifecycle.preflight, true, excluded, held_queues)
  if holds.worker then
    if worker_external_hold then
      worker_robot_storage.apply_external_default_hold(worker_external_hold)
    elseif worker_robot_storage.is_deferred() then
      worker_robot_storage.reconcile_external_default_pause(event, WORKER_EXTERNAL, WORKER_ORDINARY_DEFAULT, configuration_new_forces)
    else
      local aliases = worker_robot_storage.defer_configuration(worker_baseline)
      if worker_baseline and not holds.caps then
        cap_plan = preflight("caps", nil, lifecycle.preflight, true, excluded, held_queues)
      end
      if aliases > 0 then
        add_migration_notice(entries, {code="worker-unused-alias-retired",
          message="MIR removed an unused duplicate cargo research option. The public cargo research remains available."},
          "worker-robots-storage", "applied")
      end
    end
  elseif worker_robot_storage then
    if worker_external_resume then
      worker_robot_storage.apply_external_default_resume(worker_default_plan)
      add_migration_notice(entries, {code="worker-ordinary-research-resumed",
        message="MIR restored its worker cargo controls. Earned levels, paid progress and queues remain on their original research."},
        "worker-robots-storage", "applied")
      if not holds.caps then cap_plan = preflight("caps", nil, lifecycle.preflight, true, excluded, held_queues) end
    elseif worker_prepared_default then
      worker_robot_storage.default_owner_apply(worker_default_plan)
    elseif worker_provider_handover then
      -- Native setters can raise scripted callbacks. Keep the old route until
      -- its work is completely on the private holder, then install its quota.
      worker_robot_storage.default_owner_apply(worker_default_plan)
      worker_robot_storage.apply(worker_storage_plan)
    elseif worker_storage_plan and worker_storage_plan.retired and worker_default_plan
        and worker_default_plan.kind == "default-native-provider-gate-settle" then
      worker_robot_storage.default_owner_apply(worker_default_plan)
      worker_robot_storage.apply(worker_storage_plan)
    else
      worker_robot_storage.apply(worker_storage_plan)
      worker_robot_storage.default_owner_apply(worker_default_plan)
    end
    lifecycle.apply_worker_storage_split_caps(worker_default_caps)
  end
  if holds["finite-speed"] then finite_research_speed.defer_configuration()
  elseif finite_research_speed then finite_research_speed.apply(finite_speed_plan) end
  if not holds.imersite and not holds.recipes then reconcile_imersite(nil, imersite_plan) end
  if gun_credit_plan and not migration_held("guns") then
    local _, issue = native_gun_credits.on_configuration_changed(event, gun_credit_plan)
    if issue then
      gun_hold(entries, holds, issue)
      excluded[GUN_FAMILY] = true
      if not holds.caps then cap_plan = preflight("caps", nil, lifecycle.preflight, true, excluded, held_queues) end
    end
  end
  if gun_was_held and holds.guns == nil and gun_credit_state then
    -- Removing Space Age can leave the ordinary public technology with no
    -- holder set. Re-admit current caps only when there are no credit rights.
    if migration_outcome.read(gun_credit_state.can_release_absent_hold) == true then
      holds.guns = false
      if not holds.caps then cap_plan = preflight("caps", nil, lifecycle.preflight, true, excluded, held_queues) end
    end
  end
  if holds.guns == false then
    load_holds.guns = nil
    for index = #entries, 1, -1 do
      if entries[index].scope == "guns" then table.remove(entries, index) end
    end
  end
  if not holds.caps then lifecycle.on_configuration_changed(event, cap_plan) end
  if native_credits and not holds.recipes then native_credits.on_configuration_changed(event, family_credit_plan) end
  if not holds.competing and competing_productivity then
    competing_productivity.on_configuration_changed(event, competing_plan)
  elseif not holds.competing then
    discard_absent_competing_productivity_state()
  end
  if scripted_effects then
    scripted_effects.on_configuration_changed(event)
  else
    -- The active Space Age body is deliberately unavailable in a base-only
    -- stage.  Retire an existing global contribution only when its native
    -- property can still be read and restored safely; this branch never
    -- allocates storage or runs on load.
    local namespace = storage.mir
    if type(namespace) == "table" and namespace.spoilage_preservation ~= nil then
      local next_state, facts = spoilage_contribution.try_retire(game,
        namespace.spoilage_preservation, "space-age-removed")
      if not facts.unavailable_native_property then
        namespace.spoilage_preservation = next_state
      end
    end
  end
  if legacy_module_credits and not holds.modules then legacy_module_credits.apply(module_credit_plan) end
  if legacy_cannon_credits and not holds.cannons then legacy_cannon_credits.apply(cannon_credit_plan) end
  library.on_configuration_changed(event)
  reconcile_repair()
  reconcile_translations()
  -- Restore only the separately admitted SE scripted NPC policy, after all
  -- native plans have verified their original zero-contribution frames.
  if se_system_force then
    local worker_checkpoint_bonus = not holds.worker and worker_default_plan and (worker_default_plan.checkpoint or worker_default_plan.addon_preparation)
      and worker_default_plan.context
      and worker_default_plan.context.worker_checkpoint_bonus
    if not se_system_force.apply(se_system_force_plan, worker_checkpoint_bonus ~= nil) then se_system_force.observe() end
  elseif target.id == "f200" then
    storage.mir_se_conquest_policy_force = nil
  end
  if legacy_module_credits and not holds.modules then legacy_module_credits.reconcile_configuration() end
  if diagnostics then diagnostics.startup("MIR configuration change") end
  if prepared_recipes and not holds.worker then game.tick_paused = prepared_recipes.was_paused end
  if family_credit_plan and family_credit_plan.fixed_removal then game.tick_paused = family_credit_plan.fixed_removal.was_paused end
  if continuation_history then continuation_history.apply(continuation_plan) end
  migration_report.record(entries, holds)
  load_notices, reset_credit_holds = {}, {}
  configuration_migration = nil
  if native_gun_credits or #entries > 0 then bind_runtime_events(library_events_scheduled) end
end

local function on_load()
  load_holds, load_notices, reset_credit_holds = {}, {}, {}
  local function remember(scope, issue, family)
    if not migration_outcome.is_deferred(issue) then return end
    load_holds[scope] = true
    add_migration_notice(load_notices, issue, family, "held")
    load_notices[#load_notices].scope = scope
  end
  if continuation_history then continuation_history.on_load() end
  if worker_robot_storage then
    remember("worker", worker_robot_storage.on_load(worker_storage_route(), WORKER_EXTERNAL), "worker-robots-storage")
    remember("worker", worker_robot_storage.default_owner_on_load(WORKER_DEFAULT_SPLIT), "worker-robots-storage")
  end
  if finite_research_speed and not (continuation_history
      and continuation_history.is_prepared_family("research-speed")) then
    remember("finite-speed", finite_research_speed.on_load(finite_research_speed_provider()), "research-speed")
  end
  if not migration_held("caps") then remember("caps", lifecycle.on_load()) end
  if native_credits and not migration_held("recipes") then remember("recipes", native_credits.on_load()) end
  if native_gun_credits and not migration_held("guns") then remember("guns", native_gun_credits.on_load()) end
  if competing_productivity and not migration_held("competing") then remember("competing", competing_productivity.on_load()) end
  if imersite and not migration_held("imersite") then remember("imersite", migration_outcome.read(imersite_state)) end
  if scripted_effects then scripted_effects.on_load() end
  library.on_load()
  -- No save writes or game access on load. Each joining client reconstructs
  -- the same conditional subscription from the retained queue.
  -- The shipped unversioned reader treated malformed legacy buckets as
  -- absent. Retain them unchanged here; writable boundaries still reject them.
  schedule_repair(passive_repair.on_load(repair_config, repair_state(true)).needs_schedule)
  reconcile_translations()
end

local function on_library_shortcut(event)
  if library.on_lua_shortcut(event) then reconcile_translations() end
end

local function on_library_display_changed(event)
  if library.on_player_display_changed(event) then reconcile_translations() end
end

local function on_library_player_removed(event)
  migration_report.on_player_removed(event)
  library.on_player_removed(event)
  reconcile_translations()
end

local function on_library_player_pre_removed(event)
  library.on_pre_player_removed(event)
  reconcile_translations()
end

local function on_library_string_translated(event)
  library.on_string_translated(event)
  reconcile_translations()
end

local function on_library_locale_changed(event)
  library.on_player_locale_changed(event)
  reconcile_translations()
end

local function on_library_force_changed(event)
  library.on_player_changed_force(event)
  reconcile_translations()
end

local function report_pending_load()
  if #load_notices > 0 then
    migration_report.record(load_notices, load_holds)
    load_notices = {}
    bind_runtime_events(library_events_scheduled)
  end
end

local function on_library_player_joined(event)
  report_pending_load()
  migration_report.on_player_joined(event)
  library.on_player_joined_game(event)
  reconcile_translations()
end

local function on_library_player_left(event)
  library.on_player_left_game(event)
  reconcile_translations()
end

local function request_library_refresh(event)
  report_pending_load()
  if library_events_scheduled then
    reconcile_translations(library.on_native_state_changed(event))
  end
end

local function on_research_finished(event)
  if not (event and event.research) or event.research.valid == false then return end
  gun_event("on_research_finished", event)
  local worker_default_changed, worker_default_settled = false, false
  if worker_robot_storage then
    worker_default_changed, worker_default_settled =
      worker_robot_storage.default_owner_on_research_finished(event, lifecycle.record_completed_worker_cap)
    if worker_robot_storage.on_research_event(event, true) or worker_default_changed then bind_runtime_events(library_events_scheduled) end
  end
  local restored_recipe
  if native_credits and not migration_held("recipes") then
    local rebind, restored = native_credits.on_research_finished(event)
    if rebind then bind_runtime_events(library_events_scheduled) end
    restored_recipe = restored
  end
  if (lifecycle.caps_active() or competing_retirements_active(event.research.name)) and not worker_storage_mutating(event) then
    lifecycle.on_research_finished(event)
    if restored_recipe then lifecycle.on_research_finished({research=restored_recipe}) end
    if worker_default_settled then
      -- Its first native completion also fulfils the public prerequisite.
      -- Reconcile only that changed head's presentation, never the work queue.
      lifecycle.on_research_finished({research=event.research.force.technologies["worker-robots-storage-4"]})
    end
  end
  if competing_productivity and not migration_held("competing") then competing_productivity.on_research_finished(event) end
  if scripted_effects then scripted_effects.on_research_finished(event) end
  request_library_refresh(event)
end

local function on_research_reversed(event)
  if not (event and event.research) or event.research.valid == false then return end
  if lifecycle.caps_active() and not worker_storage_mutating(event) then lifecycle.on_research_reversed(event) end
  if competing_productivity and not migration_held("competing") then competing_productivity.on_research_reversed(event) end
  if scripted_effects then scripted_effects.on_research_reversed(event) end
  request_library_refresh(event)
end

local function on_technology_effects_reset(event)
  local native_credit_plan = native_credits and not migration_held("recipes") and native_credits.preflight_technology_effects_reset(event)
  if native_credit_plan and native_credit_plan.absent_credit then
    local index = native_credit_plan.force.index
    if not reset_credit_holds[index] and log then
      log(native_credit_plan.absent_credit .. " (effects reset left research work as loaded)")
    end
    reset_credit_holds[index] = true
  end
  local force = event and event.force
  local protected_queue = force and force.valid ~= false and reset_credit_holds[force.index]
  if not protected_queue then
    gun_event("on_technology_effects_reset", event)
    if not worker_storage_mutating(event) then lifecycle.on_technology_effects_reset(event) end
    if native_credits and not migration_held("recipes") then native_credits.on_technology_effects_reset(event, native_credit_plan) end
    if competing_productivity and not migration_held("competing") then competing_productivity.on_technology_effects_reset(event) end
  end
  if scripted_effects then scripted_effects.on_technology_effects_reset(event) end
  if legacy_module_credits and not migration_held("modules") then legacy_module_credits.on_technology_effects_reset(event) end
  if legacy_cannon_credits and not migration_held("cannons") then legacy_cannon_credits.on_technology_effects_reset(event) end
  if worker_effects_reset_scheduled and not protected_queue then
    worker_robot_storage.reconcile_external_default_effects_reset(event, WORKER_EXTERNAL, WORKER_ORDINARY_DEFAULT)
  end
  request_library_refresh(event)
end

local function on_research_started(event)
  if not (event and event.research) or event.research.valid == false then return end
  if worker_robot_storage and worker_robot_storage.on_research_event(event) then bind_runtime_events(library_events_scheduled) end
  gun_event("on_research_queue_event", event)
  if lifecycle.caps_active() and not worker_storage_mutating(event) then lifecycle.on_research_started(event) end
  if competing_productivity and not migration_held("competing") then competing_productivity.on_research_started(event) end
  request_library_refresh(event)
end

local function on_research_cancelled(event)
  gun_event("on_research_cancelled", event)
  if worker_robot_storage and worker_robot_storage.on_research_event(event) then bind_runtime_events(library_events_scheduled) end
  local restored_recipe
  if native_credits and not migration_held("recipes") then
    local rebind, restored = native_credits.on_research_cancelled(event)
    if rebind then bind_runtime_events(library_events_scheduled) end
    restored_recipe = restored
  end
  if (lifecycle.caps_active() or competing_retirements_active()) and not worker_storage_mutating(event) then
    lifecycle.on_research_cancelled(event)
    if restored_recipe then lifecycle.on_research_cancelled({research=restored_recipe}) end
  end
  if competing_productivity and not migration_held("competing") then competing_productivity.on_research_cancelled(event) end
  request_library_refresh(event)
end

local function on_worker_completion_tick(event)
  local changed, settled = worker_robot_storage.default_owner_on_completion_tick(event, lifecycle.record_completed_worker_cap)
  if lifecycle.caps_active() and changed and type(settled) == "table" then
    for _, force in ipairs(settled) do
      lifecycle.on_research_finished({research=force.technologies["worker-robots-storage-4"]})
    end
  end
  worker_robot_storage.on_prepared_queue_tick(event)
  -- Release the one-shot subscription after the last durable marker settles.
  bind_runtime_events(library_events_scheduled)
end

local function on_tower_planted_seed(event)
  if scripted_effects then scripted_effects.on_tower_planted_seed(event) end
end

local function on_force_created(event)
  local native_credit_plan = native_credits and not migration_held("recipes") and native_credits.preflight_force_created(event)
  gun_event("on_force_created", event)
  if worker_robot_storage then
    worker_robot_storage.on_force_created(event)
    worker_robot_storage.default_owner_on_force_created(event)
  end
  if event and event.force and not migration_held("imersite") and not recipe_queue_held(event.force.index) then
    initialize_imersite(event.force)
  end
  if native_credits and not migration_held("recipes") then native_credits.on_force_created(event, native_credit_plan) end
  -- Authored prototype disablement may retain restoration rights even when
  -- all caps are unlimited. Clear those rights at existing force boundaries.
  lifecycle.on_force_created(event)
  if competing_productivity and not migration_held("competing") then competing_productivity.on_force_created(event) end
  if scripted_effects then scripted_effects.on_force_created(event) end
  bind_runtime_events(library_events_scheduled)
  request_library_refresh(event)
end

local function on_force_reset(event)
  local native_credit_plan = native_credits and not migration_held("recipes") and native_credits.preflight_force_reset(event)
  gun_event("on_force_reset", event)
  if worker_robot_storage then
    worker_robot_storage.on_force_reset(event)
    worker_robot_storage.default_owner_on_force_reset(event)
  end
  if event and event.force and not migration_held("imersite") and not recipe_queue_held(event.force.index) then
    initialize_imersite(event.force)
  end
  if native_credits and not migration_held("recipes") then native_credits.on_force_reset(event, native_credit_plan) end
  lifecycle.on_force_reset(event)
  if competing_productivity and not migration_held("competing") then competing_productivity.on_force_reset(event) end
  if scripted_effects then scripted_effects.on_force_reset(event) end
  bind_runtime_events(library_events_scheduled)
  request_library_refresh(event)
end

local function on_forces_merging(event)
  if not worker_robot_storage or migration_held("worker") then return end
  local observed = migration_outcome.read(worker_robot_storage.default_owner_on_forces_merging, event)
  if migration_outcome.is_deferred(observed) then
    local entries = {}
    add_migration_notice(entries, observed, "worker-robots-storage", "held")
    entries[1].scope = "worker"
    worker_robot_storage.defer_configuration(nil)
    migration_report.record(entries, {worker=true})
    bind_runtime_events(library_events_scheduled)
  end
end

local function on_forces_merged(event)
  local native_credit_plan = native_credits and not migration_held("recipes") and native_credits.preflight_forces_merged(event)
  gun_event("on_forces_merged", event)
  local worker_merge_unqualified = false
  if worker_robot_storage then
    worker_robot_storage.on_forces_merged(event)
    local _, disposition = worker_robot_storage.default_owner_on_forces_merged(event)
    worker_merge_unqualified = disposition == "unqualified-native-merge-frame"
    if worker_merge_unqualified then
      log("MIR worker storage: mixed native merge work retained without worker-cargo cap reconciliation; this draft case is unqualified")
    end
  end
  if native_credits and not migration_held("recipes") then native_credits.on_forces_merged(event, native_credit_plan) end
  if imersite and event and event.destination and not migration_held("imersite")
      and not recipe_queue_held(event.destination.index) then
    local state = imersite_state()
    if state then
      state.forces[event.source_index] = nil
      state.forces[event.destination.index] = nil
    end
    initialize_imersite(event.destination)
    reconcile_imersite(event.destination)
  end
  lifecycle.on_forces_merged(event, worker_merge_unqualified and "worker-robots-storage" or nil)
  if competing_productivity and not migration_held("competing") then competing_productivity.on_forces_merged(event) end
  if scripted_effects then scripted_effects.on_forces_merged(event) end
  if legacy_module_credits and not migration_held("modules") and event and event.destination then
    legacy_module_credits.on_technology_effects_reset({force=event.destination})
  end
  if legacy_cannon_credits and not migration_held("cannons") and event and event.destination then
    legacy_cannon_credits.on_technology_effects_reset({force=event.destination})
  end
  bind_runtime_events(library_events_scheduled)
  request_library_refresh(event)
end

local function on_research_queued(event)
  if not (event and event.research) or event.research.valid == false then return end
  if worker_robot_storage and worker_robot_storage.on_research_event(event) then bind_runtime_events(library_events_scheduled) end
  gun_event("on_research_queue_event", event)
  if DISCOVERY_TREE then
    if lifecycle.caps_active() and not worker_storage_mutating(event) then lifecycle.on_discovery_tree_queue_changed(event) end
    if competing_productivity and not migration_held("competing") and competing_productivity.active() then competing_productivity.on_discovery_tree_queue_changed(event) end
  end
  request_library_refresh(event)
end

local function on_discovery_setting_changed(event)
  if lifecycle.caps_active() then lifecycle.on_discovery_tree_changed(event) end
  if competing_productivity and not migration_held("competing") and competing_productivity.active() then competing_productivity.on_discovery_tree_changed(event) end
  request_library_refresh(event)
end

-- Gameplay callbacks reuse the last known Library subscription.
bind_runtime_events = function(library_open)
  local credit_pending = native_credits and not migration_held("recipes") and native_credits.needs_research_events() or false
  local gun_credit_pending = native_gun_credits and not migration_held("guns") and native_gun_credits.needs_research_events() or false
  credit_pending = credit_pending or gun_credit_pending
  local worker_pending = worker_robot_storage and worker_robot_storage.needs_research_events() or false
  local worker_effects_reset = worker_robot_storage
    and worker_robot_storage.needs_external_default_effects_reset(WORKER_EXTERNAL, WORKER_ORDINARY_DEFAULT) or false
  local worker_held_force_events = worker_robot_storage and worker_robot_storage.is_deferred()
    and worker_robot_storage.force_events() or false
  local worker_completion_tick = worker_robot_storage
    and (worker_robot_storage.default_owner_completion_pending_tick() or worker_robot_storage.prepared_queue_pending()) or nil
  credit_pending = credit_pending or worker_pending
  local library_subscription_changed = library_events_scheduled ~= library_open
  local report_open = migration_report.available()
  local report_subscription_changed = report_events_scheduled ~= report_open
  if not library_subscription_changed and not report_subscription_changed and credit_events_scheduled == credit_pending
      and gun_credit_events_scheduled == gun_credit_pending
      and worker_events_scheduled == worker_pending and worker_effects_reset_scheduled == worker_effects_reset
      and worker_held_force_events_scheduled == worker_held_force_events
      and worker_completion_tick_scheduled == worker_completion_tick then return end
  library_events_scheduled = library_open
  report_events_scheduled = report_open
  credit_events_scheduled = credit_pending
  gun_credit_events_scheduled = gun_credit_pending
  worker_events_scheduled = worker_pending
  worker_effects_reset_scheduled = worker_effects_reset
  worker_held_force_events_scheduled = worker_held_force_events
  worker_completion_tick_scheduled = worker_completion_tick
  local events = defines and defines.events or {}
  -- Shortcuts and the remote open interface reconcile after creating a view.
  if library_subscription_changed then
    for _, name in ipairs{
      "on_gui_text_changed", "on_gui_selected_tab_changed", "on_gui_selection_state_changed",
      "on_gui_checked_state_changed", "on_gui_location_changed", "on_gui_closed",
    } do
      local id = events[name]
      if id then
        script.on_event(id, library_open and function(event)
          if not library.has_library_gui_name(event) then return end
          library[name](event)
          reconcile_translations()
        end or nil)
      end
    end
  end
  if events.on_gui_click and (library_subscription_changed or report_subscription_changed) then
    script.on_event(events.on_gui_click, (library_open or report_open) and function(event)
      if report_open and migration_report.on_gui_click(event) then return end
      if not library_open or not library.has_library_gui_name(event) then return end
      library.on_gui_click(event)
      reconcile_translations()
    end or nil)
  end
  local competing_active = competing_productivity and not migration_held("competing") and competing_productivity.active()
  local retirements_active = competing_retirements_active()
  local force_lifecycle_active = lifecycle.caps_active()
    or retirements_active
    or native_credits ~= nil
    or native_gun_credits ~= nil
    or competing_active
    or (scripted_effects and scripted_effects.events_active())
    or imersite ~= nil
    or (worker_robot_storage and worker_robot_storage.force_events())
    or library_open
  if force_lifecycle_active then
    if events.on_force_created then script.on_event(events.on_force_created, on_force_created) end
    if events.on_force_reset then script.on_event(events.on_force_reset, on_force_reset) end
    if events.on_forces_merging then script.on_event(events.on_forces_merging, on_forces_merging) end
    if events.on_forces_merged then script.on_event(events.on_forces_merged, on_forces_merged) end
  else
    -- Remove previous closures when no runtime owner or open Library needs
    -- these force boundaries after a configuration/view transition.
    if events.on_force_created then script.on_event(events.on_force_created, nil) end
    if events.on_force_reset then script.on_event(events.on_force_reset, nil) end
    if events.on_forces_merging then script.on_event(events.on_forces_merging, nil) end
    if events.on_forces_merged then script.on_event(events.on_forces_merged, nil) end
  end
  -- The Library observes native changes only while a connected owned view is
  -- open. Cap admission and scripted effects retain their independent guards.
  if events.on_research_started then
    local active = lifecycle.caps_active() or competing_active or library_open or worker_pending or gun_credit_pending
    script.on_event(events.on_research_started, active and on_research_started or nil)
  end
  if events.on_research_cancelled then
    local active = lifecycle.caps_active() or retirements_active or competing_active or library_open or credit_pending
    script.on_event(events.on_research_cancelled, active and on_research_cancelled or nil)
  end
  if events.on_research_finished then
    local active = lifecycle.caps_active() or retirements_active or competing_active
      or (scripted_effects and scripted_effects.events_active()) or library_open or credit_pending
    script.on_event(events.on_research_finished, active and on_research_finished or nil)
  end
  if events.on_research_reversed then
    local active = lifecycle.caps_active() or competing_active or (scripted_effects and scripted_effects.events_active()) or library_open
    script.on_event(events.on_research_reversed, active and on_research_reversed or nil)
  end
  if events.on_technology_effects_reset then
    local active = lifecycle.caps_active() or native_credits ~= nil or native_gun_credits ~= nil
      or competing_active or (scripted_effects and scripted_effects.events_active()) or library_open or worker_effects_reset
    script.on_event(events.on_technology_effects_reset, active and on_technology_effects_reset or nil)
  end
  if events.on_research_queued then
    local active = library_open or worker_pending or gun_credit_pending
      or (DISCOVERY_TREE and (lifecycle.caps_active() or competing_active))
    script.on_event(events.on_research_queued, active and on_research_queued or nil)
  end
  if events.on_runtime_mod_setting_changed and DISCOVERY_TREE then
    script.on_event(events.on_runtime_mod_setting_changed,
      (lifecycle.caps_active() or competing_active or library_open) and on_discovery_setting_changed or nil)
  end
  if events.on_research_moved then script.on_event(events.on_research_moved, library_open and request_library_refresh or nil) end
  if events.on_tick then script.on_event(events.on_tick, worker_completion_tick and on_worker_completion_tick or nil) end
end

on_library_native_refresh = function(event)
  library.on_native_refresh_tick(event)
  reconcile_translations()
end

function M.register()
  library.set_cap_provider(lifecycle.cap_limits)
  if lifecycle.set_migration_protection then
    local current_worker_cap = WORKER_DEFAULT_SPLIT and not WORKER_EXTERNAL and worker_robot_storage.deferred_public_cap
    lifecycle.set_migration_protection(cap_migration_protection, current_worker_cap)
  end
  if competing_productivity and competing_productivity.set_queue_protection then
    competing_productivity.set_queue_protection(recipe_queue_held)
  end
  if DISCOVERY_TREE then library.set_discovery_visibility_provider(lifecycle.discovery_visibility) end

  register_interface(API_INTERFACE, {
    get_version = runtime_api.get_version,
    get_capabilities = runtime_api.get_capabilities,
    get_research = runtime_api.get_research
  }, "API")
  register_interface(BROWSER_INTERFACE, {open = open_browser}, "Research Library")
  register_interface(SETTINGS_INTERFACE, {
    export_string = settings_profile.export_string,
    validate_string = settings_profile.validate_string
  }, "Settings profile")
  add_command()
  migration_report.register_command()

  if script and type(script.on_init) == "function" then script.on_init(on_init) end
  if script and type(script.on_configuration_changed) == "function" then
    script.on_configuration_changed(on_configuration_changed)
  end
  if script and type(script.on_load) == "function" then script.on_load(on_load) end

  local events = defines and defines.events or {}
  schedule_repair(false)
  schedule_translations(false)
  library_events_scheduled = nil
  report_events_scheduled = nil
  credit_events_scheduled = nil
  gun_credit_events_scheduled = nil
  worker_events_scheduled = nil
  worker_effects_reset_scheduled = nil
  worker_held_force_events_scheduled = nil
  worker_completion_tick_scheduled = nil
  bind_runtime_events(false)
  script.on_nth_tick(library.native_refresh_ticks, nil)
  library_refresh_scheduled = false
  if events.on_entity_damaged then
    script.on_event(events.on_entity_damaged, repair_config.enabled and on_entity_damaged or nil,
      repair_config.enabled and {{filter = "type", type = "wall"}, {filter = "type", type = "gate", mode = "or"}} or nil)
  end
  if events.on_tower_planted_seed then
    local active = scripted_effects and scripted_effects.agriculture_events_active()
    script.on_event(events.on_tower_planted_seed, active and on_tower_planted_seed or nil)
  end
  if events.on_lua_shortcut then script.on_event(events.on_lua_shortcut, on_library_shortcut) end
  if events.on_player_display_scale_changed then script.on_event(events.on_player_display_scale_changed, on_library_display_changed) end
  if events.on_player_display_resolution_changed then script.on_event(events.on_player_display_resolution_changed, on_library_display_changed) end
  if events.on_pre_player_removed then script.on_event(events.on_pre_player_removed, on_library_player_pre_removed) end
  if events.on_player_removed then script.on_event(events.on_player_removed, on_library_player_removed) end
  if events.on_string_translated then script.on_event(events.on_string_translated, on_library_string_translated) end
  if events.on_player_locale_changed then script.on_event(events.on_player_locale_changed, on_library_locale_changed) end
  if events.on_player_changed_force then script.on_event(events.on_player_changed_force, on_library_force_changed) end
  if events.on_player_joined_game then script.on_event(events.on_player_joined_game, on_library_player_joined) end
  if events.on_player_left_game then script.on_event(events.on_player_left_game, on_library_player_left) end
end

return M
