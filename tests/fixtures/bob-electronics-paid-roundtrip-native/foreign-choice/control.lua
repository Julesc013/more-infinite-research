local ACTOR = "mir-fixture-bob-electronics-paid-roundtrip"
local MIR = "more-infinite-research"
local FORCE = "mir-board-foreign"
local BOARD = "recipe-prod-research_bob_wooden_board-1"
local RECIPE = "bob-wooden-board"

script.on_configuration_changed(function(event)
  local version = script.active_mods[ACTOR]
  local phase = ({["0.2.0"] = "hold", ["0.3.0"] = "return"})[version]
  local prior_version = phase == "hold" and "0.1.0" or "0.2.0"
  local cap = phase == "hold" and 0 or 3
  local change = assert(event.mod_changes[ACTOR], "no paid-board phase transition")
  assert(phase and change.old_version == prior_version and change.new_version == version
    and not event.mod_startup_settings_changed and script.active_mods[MIR] == "5.0.21067",
    "wrong paid-board transition")
  for name in pairs(event.mod_changes) do
    assert(name == ACTOR, "unexpected additional changed mod " .. name)
  end
  local force = assert(game.forces[FORCE], "missing foreign force")
  local technology = assert(force.technologies[BOARD], "missing Wooden board offer")
  local recipe = assert(prototypes.recipe[RECIPE], "missing Wooden board recipe")
  assert(technology.level == 1 and not technology.researched and technology.saved_progress == 0
    and technology.prototype.enabled and recipe.maximum_productivity == cap,
    "wrong foreign offer or final recipe ceiling")
  local incoming = technology.enabled
  assert(incoming == true, "the foreign flag reset was not observed")
  technology.enabled = false
  assert(technology.enabled == false, "the foreign flag choice was not applied")
  log("[MIR5_BOARD_FOREIGN_CHOICE] " .. helpers.table_to_json{
    phase = phase, actor = version, force = FORCE, technology = BOARD,
    incoming = incoming, applied = technology.enabled, ceiling = cap, tick = game.tick,
  })
end)
