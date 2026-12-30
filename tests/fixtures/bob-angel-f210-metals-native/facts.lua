local facts = {
  case = "bob-angel-f210-metals-native",
  source = "5.0.21065",
  successor = "5.0.21066",
  count = 16,
  growth = 2,
  time = 1,
  effect = 0.02,
  crafts = 101,
  packs = {"automation-science-pack", "logistic-science-pack"},
  metals = {
    {name = "tin", science_count = 1, category = "angels-casting"},
    {name = "zinc", science_count = 2, category = "angels-casting-2"},
  },
}

for _, metal in ipairs(facts.metals) do
  metal.family = "research_material_" .. metal.name
  metal.id = "recipe-prod-" .. metal.family .. "-1"
  metal.late = "recipe-prod-" .. metal.family .. "-4"
  metal.smelting = "angels-" .. metal.name .. "-smelting-1"
  metal.casting = "angels-" .. metal.name .. "-casting-2"
  local recipe = "angels-plate-" .. metal.name
  local product = "bob-" .. metal.name .. "-plate"
  metal.routes = {
    {recipe = recipe, product = product, unlock = metal.smelting, kind = "fluid",
      ingredient = "angels-liquid-molten-" .. metal.name, quantity = 40, energy = 4,
      category = metal.category, machine = "angels-casting-machine-4"},
    {recipe = recipe .. "-2", product = product, unlock = metal.casting, kind = "item",
      ingredient = "angels-roll-" .. metal.name, quantity = 1, energy = .5,
      category = "advanced-crafting", machine = "assembling-machine-1"},
  }
end

return facts
