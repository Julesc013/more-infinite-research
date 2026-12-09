-- Both public source and private successor must emit the same native paid terms.
local plan=require("plan")
local name="recipe-prod-research_character_mining_speed-1"
assert(mods.base==plan.engine and mods["more-infinite-research"]==plan.mir and mods[plan.fixture]==plan.version)
local row=assert(data.raw.technology[name])
local formula=plan.legacy and "1*(8*2^(L-1))" or "8*2^(L-1)"
assert(row.level==1 and row.upgrade==true and row.max_level=="infinite" and row.enabled~=false)
assert(row.unit.count==nil and row.unit.count_formula==formula and row.unit.time==1,"native anchor formula changed")
local science={}
for _,v in ipairs(row.unit.ingredients) do assert(v[2]==1 and science[v[1]]==nil);science[v[1]]=true end
assert(#row.unit.ingredients==2 and science["military-science-pack"] and science["utility-science-pack"])
assert(#row.effects==1 and row.effects[1].type=="character-mining-speed" and row.effects[1].modifier==.05)
-- No data-side acceleration or product/fixture technology mutation follows.
