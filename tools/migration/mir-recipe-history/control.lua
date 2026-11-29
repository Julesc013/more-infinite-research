local MIR = "more-infinite-research"
local families = {
  "research_low_density_structure",
  "research_plastic",
  "research_processing_unit",
  "research_rocket_fuel",
  "research_steel",
}

local function record_recipe_history()
  local active = script.active_mods
  if active[MIR] ~= "4.7.20002" then return end
  storage.recipe_history = nil
  if active.base ~= "2.0.77" or active["space-exploration"] ~= "0.7.57" then return end

  local record = {schema=1, mods={}, recipes={}}
  for name, version in pairs(active) do record.mods[name] = version end
  for _, family in ipairs(families) do
    local name = "recipe-prod-" .. family .. "-1"
    local technology = prototypes.technology[name]
    local recipes = {}
    if technology then
      local history = prototypes.get_history("technology", name)
      if type(history) ~= "table" or history.created ~= MIR or technology.level ~= 1
          or technology.max_level ~= 4294967295 then return end
      for _, effect in ipairs(technology.effects or {}) do
        local recipe, change = effect.recipe, effect.change
        if effect.type ~= "change-recipe-productivity" or type(recipe) ~= "string"
            or recipes[recipe] ~= nil or type(change) ~= "number" or change ~= change
            or change <= 0 or change == math.huge then return end
        recipes[recipe] = change
      end
    end
    record.recipes[family] = recipes
  end
  storage.recipe_history = record
  log("[MIR Recipe History] Recorded the five recipe families in MIR 4.7.20002")
end

script.on_init(record_recipe_history)
script.on_configuration_changed(record_recipe_history)
remote.add_interface("mir-recipe-history", {
  read = function() return storage.recipe_history end,
})
