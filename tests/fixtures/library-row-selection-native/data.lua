local technologies = {}
for _, letter in ipairs({"a", "b", "c"}) do
  local id = "mir-row-selection-" .. letter
  assert(not data.raw.technology[id], "fixture identity is occupied: " .. id)
  technologies[#technologies + 1] = {
    type = "technology",
    name = id,
    localised_name = {"", "MIR row selection " .. letter:upper()},
    icon = "__base__/graphics/technology/automation-1.png",
    icon_size = 256,
    effects = {},
    unit = {count = 10, time = 1, ingredients = {{"automation-science-pack", 1}}},
  }
end
data:extend(technologies)
