local facts = require("facts")
-- This fixture depends on MIR, so these two writes occur after its publication.
for _, metal in ipairs(facts.metals) do
  local recipe = assert(data.raw.recipe[metal.routes[2].recipe], "missing roll-to-plate recipe")
  recipe.maximum_productivity = 5
end
