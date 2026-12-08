-- Only a fresh disposable world; no GUI mutation, event injection or lab claim.
local GEAR = "recipe-prod-research_gears-1"
script.on_init(function()
  local force = game.forces.player
  local gear = assert(force.technologies[GEAR])
  assert(gear.level == 1 and not gear.researched and gear.enabled and gear.saved_progress == 0
    and gear.prototype.max_level == 4294967295 and #force.research_queue == 0, "fresh infinite Gear unavailable")
  for _, prerequisite in pairs(gear.prerequisites) do prerequisite.research_recursive() end
  assert(force.add_research(gear) and force.current_research == gear, "native queue rejected Gear")
  force.research_progress = .27
  assert(#force.research_queue == 1 and force.research_queue[1] == gear and math.abs(force.research_progress - .27) < 1e-9)
  log("[MIR5_LIBRARY_MODE_SEED] RESULT " .. helpers.table_to_json({stage="init", status="passed",
    engine=script.active_mods.base, mir=script.active_mods["more-infinite-research"], row=GEAR,
    maximum=gear.prototype.max_level, level=gear.level, progress=force.research_progress,
    count=gear.research_unit_count, energy=gear.research_unit_energy, origin="fixture-seeded-no-lab"}))
end)
