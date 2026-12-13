-- Reduced targets expose the same bounded runtime API without Library or
-- scripted-effect event maintenance.
local target = require("platform.target")
local runtime_api = require("api.v1.runtime")

local M = {}
local INTERFACE = "more-infinite-research.api.v1"

local function add_recovery_command(history)
  local current_commands = rawget(_G, "commands")
  if current_commands == nil or type(current_commands.add_command) ~= "function" then return end
  current_commands.add_command("mir-native-continuation-recovery", history.command_help, function(command)
    return history.command(command, function(selected) return history.reduced_prepare(target.id, selected) end)
  end)
end

function M.apply()
  if target.reduced ~= true then error("MIR reduced control adapter requires a reduced target", 2) end
  local current_remote = rawget(_G, "remote")
  if current_remote == nil then
    error("MIR reduced control adapter requires remote.add_interface", 2)
  end
  local readable_interfaces, interfaces = pcall(function() return current_remote.interfaces end)
  if not readable_interfaces or interfaces == nil then
    error("MIR reduced control adapter requires readable remote.interfaces", 2)
  end
  local readable_existing, existing = pcall(function() return interfaces[INTERFACE] end)
  if not readable_existing then
    error("MIR reduced control adapter requires readable remote.interfaces", 2)
  end
  if existing ~= nil then
    error("MIR API interface already exists: " .. INTERFACE, 2)
  end
  local readable_register, register = pcall(function() return current_remote.add_interface end)
  if not readable_register or register == nil then
    error("MIR reduced control adapter requires remote.add_interface", 2)
  end
  local registered, message = pcall(register, INTERFACE, {
    get_version=runtime_api.get_version,
    get_capabilities=runtime_api.get_capabilities,
    get_research=runtime_api.get_research,
  })
  if not registered then error("MIR reduced control adapter could not register API: " .. tostring(message), 2) end

  -- Only the two historical research-level targets own the six shared native
  -- continuation families.  Their compact history reader observes those
  -- exact names at lifecycle boundaries; it installs no tick handler and does
  -- not replace the independently qualified F100 -> F110 laser migration.
  if (target.id == "f100" or target.id == "f110") and script ~= nil then
    local history = require("runtime.native_continuation_history")
    local report = require("runtime.migration_report")
    if type(script.on_init) == "function" then
      script.on_init(function() history.reduced_on_init(target.id) end)
    end
    if type(script.on_configuration_changed) == "function" then
      script.on_configuration_changed(function(event)
        local plan = history.reduced_preflight(event, target.id, true)
        history.apply(plan)
        if plan and plan.notice then report.record({plan.notice}, {}) end
      end)
    end
    if type(script.on_load) == "function" then script.on_load(history.on_load) end
    add_recovery_command(history)
    report.register_command()
    local events = defines and defines.events or {}
    if type(script.on_event) == "function" then
      if events.on_player_joined_game then script.on_event(events.on_player_joined_game, report.on_player_joined) end
      if events.on_gui_click then script.on_event(events.on_gui_click, report.on_gui_click) end
      if events.on_player_removed then script.on_event(events.on_player_removed, report.on_player_removed) end
    end
  end
end

return M
