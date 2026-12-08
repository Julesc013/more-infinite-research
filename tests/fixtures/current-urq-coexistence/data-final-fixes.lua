-- Independent vanilla gear declaration, from the existing Generator oracle.
assert(mods.base == "2.1.24" and mods["more-infinite-research"] == "5.0.21058"
    and mods.UltimateResearchQueue2 == "2.1.3" and mods.flib == "0.17.2"
    and mods["mir-fixture-current-urq-coexistence"] == "0.1.0"
    and mods["mir-fixture-mir5-active-mods-observer"] == "0.1.0" and not mods["space-age"],
  "unexpected URQ fixture closure")
local name = "recipe-prod-research_gears-1"
local science = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack"}
local t = assert(data.raw.technology[name])
assert(t.name == name and t.type == "technology" and t.level == 1 and t.max_level == "infinite"
    and t.upgrade == true and t.enabled ~= false and t.hidden == nil and t.visible_when_disabled == nil,
  "unmodified MIR gear identity differs")
assert(#t.prerequisites == #science and #t.unit.ingredients == #science)
for i, pack in ipairs(science) do
  local ingredient = t.unit.ingredients[i]
  assert(t.prerequisites[i] == pack and ingredient[1] == pack and ingredient[2] == 1 and ingredient[3] == nil,
    "unmodified gear science or prerequisite differs")
end
assert(t.unit.count == nil and t.unit.count_formula == "8000*2^(L-1)" and t.unit.time == 60,
  "unmodified gear count/time differs")
assert(#t.effects == 1 and t.effects[1].type == "change-recipe-productivity"
    and t.effects[1].recipe == "iron-gear-wheel" and t.effects[1].change == .1,
  "unmodified gear effect differs")
-- Accelerate only this disposable lab target. Two paid-progress opportunities
-- at constant terms; no change to prerequisite, science or gameplay reward.
t.unit.count_formula, t.unit.time = "1", 1
