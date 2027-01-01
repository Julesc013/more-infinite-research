local version = mods["mir-fixture-bob-electronics-paid-roundtrip"]
if version == "0.2.0" then
  -- The actor depends on exact MIR .67, so the change runs after its final-fixes.
  local recipe = assert(data.raw.recipe["bob-wooden-board"], "missing ordinary Wooden board recipe")
  assert(recipe.name == "bob-wooden-board" and not recipe.hidden)
  recipe.maximum_productivity = 0
end
