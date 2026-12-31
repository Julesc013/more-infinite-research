-- The narrow Space Age profile retains its published early Tin ID. Its
-- continuation must never inherit paid work from direct Bob smelting.
local pair = require("research.material_progression")

local function material(definition, progression)
  definition.early, definition.continuation = progression.early, progression.continuation
  return definition
end

return {
  material({
    key = "research_material_tin",
    item = "bob-tin-plate",
    icon = "__angelssmeltinggraphics__/graphics/icons/plate-tin.png",
    icon_size = 32,
    productivity_ceiling = 3,
    routes = {
      {
        recipe = "angels-plate-tin",
        owner = "angels-tin-smelting-1",
        maximum_productivity = 3,
        ingredients = {{type="fluid", name="angels-liquid-molten-tin", amount=40}},
        results = {{type="item", name="bob-tin-plate", amount=4}},
        owner_prerequisites = {"angels-metallurgy-1"},
        owner_science = {{type="item", name="automation-science-pack", amount=1}},
      },
      {
        recipe = "angels-plate-tin-2",
        owner = "angels-tin-casting-2",
        maximum_productivity = 3,
        ingredients = {{type="item", name="angels-roll-tin", amount=1}},
        results = {{type="item", name="bob-tin-plate", amount=4}},
        owner_prerequisites = {"angels-strand-casting-1", "angels-tin-smelting-1", "angels-copper-casting-2"},
        owner_science = {
          {type="item", name="automation-science-pack", amount=1},
          {type="item", name="logistic-science-pack", amount=1},
        },
      },
    },
  }, pair("research_material_tin",
    {"automation-science-pack"},
    {"automation-science-pack", "angels-tin-smelting-1", "angels-tin-casting-2"},
    {"automation-science-pack", "space-science-pack"},
    {"automation-science-pack", "angels-tin-smelting-1", "angels-tin-casting-2",
      "space-science-pack", "recipe-prod-research_material_tin-1"},
    nil, "recipe-prod-research_material_tin-bobtech-4")),
  material({
    key = "research_material_gunmetal",
    item = "bob-gunmetal-alloy",
    icon = "__angelssmeltinggraphics__/graphics/icons/plate-gunmetal.png",
    icon_size = 32,
    productivity_ceiling = 3,
    routes = {
      {
        recipe = "angels-plate-gunmetal",
        owner = "angels-gunmetal-smelting-1",
        maximum_productivity = 3,
        ingredients = {{type="fluid", name="angels-liquid-molten-gunmetal", amount=40}},
        results = {{type="item", name="bob-gunmetal-alloy", amount=4}},
        owner_prerequisites = {"angels-tin-smelting-1", "angels-zinc-smelting-1", "angels-copper-smelting-1"},
        owner_science = {
          {type="item", name="automation-science-pack", amount=1},
          {type="item", name="logistic-science-pack", amount=1},
        },
      },
    },
  }, pair("research_material_gunmetal",
    {"automation-science-pack", "logistic-science-pack"},
    {"angels-gunmetal-smelting-1", "automation-science-pack", "logistic-science-pack"},
    {"automation-science-pack", "logistic-science-pack", "space-science-pack"},
    {"angels-gunmetal-smelting-1", "automation-science-pack", "logistic-science-pack",
      "space-science-pack", "recipe-prod-research_material_gunmetal-1"})),
  material({
    key = "research_material_invar",
    item = "bob-invar-alloy",
    icon = "__angelssmeltinggraphics__/graphics/icons/plate-invar.png",
    icon_size = 32,
    productivity_ceiling = 3,
    routes = {
      {
        recipe = "angels-plate-invar",
        owner = "angels-invar-smelting-1",
        maximum_productivity = 3,
        ingredients = {{type="fluid", name="angels-liquid-molten-invar", amount=40}},
        results = {{type="item", name="bob-invar-alloy", amount=4}},
        owner_prerequisites = {"angels-steel-smelting-1", "angels-nickel-smelting-1"},
        owner_science = {
          {type="item", name="automation-science-pack", amount=1},
          {type="item", name="logistic-science-pack", amount=1},
        },
      },
    },
  }, pair("research_material_invar",
    {"automation-science-pack", "logistic-science-pack"},
    {"angels-invar-smelting-1", "automation-science-pack", "logistic-science-pack"},
    {"automation-science-pack", "logistic-science-pack", "space-science-pack"},
    {"angels-invar-smelting-1", "automation-science-pack", "logistic-science-pack",
      "space-science-pack", "recipe-prod-research_material_invar-1"})),
}
