-- Independent disposable F200 Base continuation witness. The foreign arm
-- authors the same native name before MIR final-fixes, never by replacing it.
local M = {}
local NAME = "braking-force-8"
local SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack",
  "production-science-pack", "utility-science-pack"}
local PREREQUISITES = {"braking-force-6", "braking-force-7"}
for _, name in ipairs(SCIENCE) do PREREQUISITES[#PREREQUISITES+1] = name end
local FORMULA = "861.51212960553*1.33333^(L-8)"

function M.settings(cap)
  assert(cap == 0 or cap == 10, "unknown braking fixture cap")
  local maximum = assert(data.raw["int-setting"]["mir-max-level-braking-force"])
  assert(maximum.minimum_value == nil or maximum.minimum_value <= cap)
  maximum.default_value = cap
end

function M.create(topology)
  assert(topology == "mir" or topology == "foreign")
  assert(not data.raw.technology[NAME], "braking continuation existed before named creator")
  if topology == "mir" then return end
  local science = {}
  for i, name in ipairs(SCIENCE) do science[i] = {name, 1} end
  data:extend{{type="technology",name=NAME,level=8,max_level="infinite",upgrade=true,hidden=false,
    icon="__base__/graphics/technology/braking-force.png",icon_size=256,
    localised_name={"technology-name.braking-force"},localised_description={"technology-description.braking-force"},
    prerequisites=PREREQUISITES,unit={count_formula=FORMULA,time=60,ingredients=science},
    effects={{type="train-braking-force-bonus",modifier=.15}}}}
end

function M.accelerate(topology, cap, version, mir_version)
  -- The retained .59 actors omit this fourth argument.  The only admitted
  -- replay alias is .60; fixtures cannot silently follow an arbitrary build.
  mir_version = mir_version or "5.0.20059"
  assert(mir_version == "5.0.20059" or mir_version == "5.0.20060", "unknown braking fixture MIR version")
  assert(mods.base == "2.0.77" and mods["more-infinite-research"] == mir_version
    and mods["mir-fixture-mir5-f200-braking-creator-cap"] == version
    and mods["mir-fixture-mir5-active-mods-observer"] == "0.1.0" and not mods["space-age"],
    "braking fixture closure differs")
  assert(settings.startup["mir-max-level-braking-force"].value == cap
    and settings.startup["mir-effect-per-level-braking-force"].value == 15,
    "braking settings differ")
  local row=assert(data.raw.technology[NAME])
  assert(row.name==NAME and row.type=="technology" and row.level==8 and row.upgrade==true
    and row.max_level=="infinite" and row.enabled~=false and row.hidden==false,
    "unmodified braking identity differs")
  assert((row.show_levels_info==false)==(topology=="mir" and cap==10),"foreign/owned data cap presentation differs")
  assert(#row.prerequisites==#PREREQUISITES and #row.unit.ingredients==#SCIENCE)
  for i,name in ipairs(PREREQUISITES) do assert(row.prerequisites[i]==name,"braking prerequisite differs") end
  for i,name in ipairs(SCIENCE) do
    local ingredient=row.unit.ingredients[i]
    assert(ingredient[1]==name and ingredient[2]==1 and ingredient[3]==nil,"braking science differs")
  end
  assert(row.unit.count==nil and row.unit.count_formula==FORMULA and row.unit.time==60,"unmodified braking terms differ")
  assert(#row.effects==1 and row.effects[1].type=="train-braking-force-bonus" and row.effects[1].modifier==.15,
    "unmodified braking effect differs")
  -- Preserve the real native continuation/prerequisites/effect. Accelerate only
  -- its disposable ordinary lab count/time, identically across every stage.
  row.unit.count_formula,row.unit.time="1",1
end

return M
