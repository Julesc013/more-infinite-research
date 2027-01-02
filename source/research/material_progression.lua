-- Bob Plates, BobTech and combined casting use the same native two-stage
-- progression. Separate IDs are required where the underlying processes
-- have distinct payment histories. Science and owners remain explicit.
return function(key, early_science, early_prerequisites, late_science, late_prerequisites, early_id, late_id)
  return {
    early = {
      id = early_id or "recipe-prod-" .. key .. "-1", max_level = 3, order = "p[" .. key .. "]",
      science = early_science, prerequisites = early_prerequisites,
    },
    continuation = {
      id = late_id or "recipe-prod-" .. key .. "-4", first_level = 4,
      predecessor_count = 800, previous_count = 400, max_level = "infinite",
      order = "p[" .. key .. "__continuation]", science = late_science,
      prerequisites = late_prerequisites, show_levels_info = false, visible_when_disabled = true,
    },
  }
end
