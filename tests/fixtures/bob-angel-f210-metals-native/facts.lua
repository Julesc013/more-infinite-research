local facts = {
  case = "bob-angel-f210-metals-native",
  source = "5.0.21065",
  successor = "5.0.21066",
  actor = {paid = "0.2.0", hold = "0.2.1", restored = "0.2.2"},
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
  local stem = "recipe-prod-" .. metal.family
  metal.id, metal.late = stem .. "-casting-1", stem .. "-casting-4"
  metal.direct = {stem .. "-1", stem .. "-4"}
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

local function checked_row(force, name, dormant)
  local row = assert(force.technologies[name], "missing native material row: " .. name)
  local prototype = row.prototype
  local history = prototypes.get_history("technology", name)
  assert(history and history.created == "more-infinite-research" and prototype.hidden == dormant
    and prototype.enabled and row.enabled == not dormant, "wrong native material owner or state: " .. name)
  return prototype.effects or {}, {creator = history.created, hidden = prototype.hidden,
    prototype_enabled = prototype.enabled, enabled = row.enabled}
end

function facts.full_holders(force, profile)
  assert(profile == "base" or profile == "space_age", "expected a full Bob and Angel profile")
  local holders = {}
  for _, metal in ipairs(facts.metals) do
    assert(not force.technologies[metal.late], "unexpected casting continuation: " .. metal.late)
    for _, name in ipairs(metal.direct) do
      if metal.name == "tin" or profile == "base" then
        local effects, row = checked_row(force, name, true)
        assert(#effects == 0, "unexpected effect on dormant direct material row: " .. name)
        row.effect_count = #effects
        holders[name] = row
      else
        assert(not force.technologies[name], "unexpected direct zinc row in full Space Age: " .. name)
      end
    end
  end
  return holders
end

function facts.narrow_rows(force)
  local tin, zinc = facts.metals[1], facts.metals[2]
  local _, tin_direct = checked_row(force, tin.direct[1], false)
  local tin_effects, tin_casting = checked_row(force, tin.id, true)
  assert(#tin_effects == 0, "dormant tin casting must have no effects beside active BobTech tin")
  local zinc_effects, zinc_casting = checked_row(force, zinc.id, true)
  local expected = {[zinc.routes[1].recipe] = true, [zinc.routes[2].recipe] = true}
  assert(#zinc_effects == 2, "dormant zinc casting must retain both recipe effects")
  for _, effect in ipairs(zinc_effects) do
    assert(effect.type == "change-recipe-productivity" and expected[effect.recipe]
      and math.abs(effect.change - facts.effect) <= 0.0001, "unexpected dormant zinc casting effect")
    expected[effect.recipe] = nil
  end
  assert(not force.technologies[tin.late] and not force.technologies[zinc.late], "unexpected narrow casting continuation")
  tin_casting.effect_count, zinc_casting.effect_count = #tin_effects, #zinc_effects
  return {[tin.direct[1]] = tin_direct, [tin.id] = tin_casting, [zinc.id] = zinc_casting}
end

return facts
