-- Immutable modern native-continuation terms observed from the published
-- 5.0.21059 Base-only route.  This is a historic observation, not a current
-- Generator declaration or a general Base compatibility policy.
local M = {}

local function flags()
  return {enabled={available=true, value=true}, hidden={available=true, value=false},
    visible_when_disabled={available=true, value=false},
    ignore_tech_cost_multiplier={available=true, value=false}}
end

local function prerequisites(values)
  local out = {}
  for _, value in ipairs(values) do out[value] = true end
  return out
end

local function optional(value)
  if value == false then return nil end
  return value
end

local function term(row)
  return {name=row[1], level=row[2], max_level=row[3], creator=row[4],
    count=optional(row[5]), formula=optional(row[6]), energy=row[7],
    effects=row[8], ingredients=row[9], prerequisites=prerequisites(row[10]), flags=flags()}
end

local ROWS = {
  -- braking-force
  {"braking-force-1",1,1,"base",100,false,1800,{{hidden=false,modifier=0.1,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"}},{"chemical-science-pack","railway"}},
  {"braking-force-2",2,2,"base",200,false,1800,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"}},{"braking-force-1"}},
  {"braking-force-3",3,3,"base",250,false,1800,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"braking-force-2","production-science-pack"}},
  {"braking-force-4",4,4,"base",350,false,1800,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"braking-force-3"}},
  {"braking-force-5",5,5,"base",450,false,2100,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"braking-force-4"}},
  {"braking-force-6",6,6,"base",550,false,2700,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"braking-force-5","utility-science-pack"}},
  {"braking-force-7",7,7,"base",650,false,3600,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"braking-force-6"}},
  {"braking-force-8",8,4294967295,"more-infinite-research",false,"861.51212960553*1.33333^(L-8)",3600,{{hidden=false,modifier=0.15,type="train-braking-force-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"automation-science-pack","braking-force-6","braking-force-7","chemical-science-pack","logistic-science-pack","production-science-pack","utility-science-pack"}},
  -- inserter-capacity-bonus
  {"inserter-capacity-bonus-1",1,1,"base",200,false,1800,{{hidden=false,modifier=1,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"}},{"bulk-inserter"}},
  {"inserter-capacity-bonus-2",2,2,"base",250,false,1800,{{hidden=false,modifier=1,type="inserter-stack-size-bonus"},{hidden=false,modifier=1,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"}},{"inserter-capacity-bonus-1"}},
  {"inserter-capacity-bonus-3",3,3,"base",250,false,1800,{{hidden=false,modifier=1,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"}},{"chemical-science-pack","inserter-capacity-bonus-2"}},
  {"inserter-capacity-bonus-4",4,4,"base",250,false,1800,{{hidden=false,modifier=1,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"inserter-capacity-bonus-3","production-science-pack"}},
  {"inserter-capacity-bonus-5",5,5,"base",300,false,1800,{{hidden=false,modifier=2,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"inserter-capacity-bonus-4"}},
  {"inserter-capacity-bonus-6",6,6,"base",400,false,1800,{{hidden=false,modifier=2,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"inserter-capacity-bonus-5"}},
  {"inserter-capacity-bonus-7",7,7,"base",600,false,1800,{{hidden=false,modifier=1,type="inserter-stack-size-bonus"},{hidden=false,modifier=2,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"inserter-capacity-bonus-6","utility-science-pack"}},
  {"inserter-capacity-bonus-8",8,4294967295,"more-infinite-research",false,"914488.340211249*3.33333^(L-8)",3600,{{hidden=false,modifier=2,type="inserter-stack-size-bonus"},{hidden=false,modifier=4,type="bulk-inserter-capacity-bonus"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"automation-science-pack","chemical-science-pack","inserter-capacity-bonus-6","inserter-capacity-bonus-7","logistic-science-pack","production-science-pack","utility-science-pack"}},
  -- laser-shooting-speed
  {"laser-shooting-speed-1",1,1,"base",50,false,1800,{{ammo_category="laser",hidden=false,modifier=0.1,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"laser","military-science-pack"}},
  {"laser-shooting-speed-2",2,2,"base",100,false,1800,{{ammo_category="laser",hidden=false,modifier=0.2,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"laser-shooting-speed-1"}},
  {"laser-shooting-speed-3",3,3,"base",200,false,3600,{{ammo_category="laser",hidden=false,modifier=0.3,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"laser-shooting-speed-2"}},
  {"laser-shooting-speed-4",4,4,"base",200,false,3600,{{ammo_category="laser",hidden=false,modifier=0.3,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"laser-shooting-speed-3"}},
  {"laser-shooting-speed-5",5,5,"base",200,false,3600,{{ammo_category="laser",hidden=false,modifier=0.4,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"laser-shooting-speed-4","utility-science-pack"}},
  {"laser-shooting-speed-6",6,6,"base",350,false,3600,{{ammo_category="laser",hidden=false,modifier=0.4,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"laser-shooting-speed-5"}},
  {"laser-shooting-speed-7",7,7,"base",450,false,3600,{{ammo_category="laser",hidden=false,modifier=0.5,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"laser-shooting-speed-6"}},
  {"laser-shooting-speed-8",8,4294967295,"more-infinite-research",false,"1025.15625*1.5^(L-8)",7200,{{ammo_category="laser",hidden=false,modifier=0.5,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"automation-science-pack","chemical-science-pack","laser-shooting-speed-6","laser-shooting-speed-7","logistic-science-pack","military-science-pack","utility-science-pack"}},
  -- research-speed
  {"research-speed-1",1,1,"base",100,false,1800,{{hidden=false,modifier=0.2,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"}},{"automation-2"}},
  {"research-speed-2",2,2,"base",200,false,1800,{{hidden=false,modifier=0.3,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"}},{"research-speed-1"}},
  {"research-speed-3",3,3,"base",250,false,1800,{{hidden=false,modifier=0.4,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"}},{"chemical-science-pack","research-speed-2"}},
  {"research-speed-4",4,4,"base",500,false,1800,{{hidden=false,modifier=0.5,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"}},{"research-speed-3"}},
  {"research-speed-5",5,5,"base",500,false,1800,{{hidden=false,modifier=0.5,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"}},{"production-science-pack","research-speed-4"}},
  {"research-speed-6",6,6,"base",500,false,1800,{{hidden=false,modifier=0.6,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"research-speed-5","utility-science-pack"}},
  {"research-speed-7",7,4294967295,"more-infinite-research",false,"683.4375*1.5^(L-7)",7200,{{hidden=false,modifier=0.6,type="laboratory-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="production-science-pack"},{amount=1,name="utility-science-pack"}},{"automation-science-pack","chemical-science-pack","logistic-science-pack","military-science-pack","production-science-pack","research-speed-5","research-speed-6","utility-science-pack"}},
  -- weapon-shooting-speed
  {"weapon-shooting-speed-1",1,1,"base",100,false,1800,{{ammo_category="bullet",hidden=false,modifier=0.1,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.1,type="gun-speed"}},{{amount=1,name="automation-science-pack"}},{"military"}},
  {"weapon-shooting-speed-2",2,2,"base",200,false,1800,{{ammo_category="bullet",hidden=false,modifier=0.2,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.2,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"}},{"logistic-science-pack","weapon-shooting-speed-1"}},
  {"weapon-shooting-speed-3",3,3,"base",300,false,3600,{{ammo_category="bullet",hidden=false,modifier=0.2,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.2,type="gun-speed"},{ammo_category="rocket",hidden=false,modifier=0.5,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"military-science-pack","weapon-shooting-speed-2"}},
  {"weapon-shooting-speed-4",4,4,"base",400,false,3600,{{ammo_category="bullet",hidden=false,modifier=0.3,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.3,type="gun-speed"},{ammo_category="rocket",hidden=false,modifier=0.7,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"weapon-shooting-speed-3"}},
  {"weapon-shooting-speed-5",5,5,"base",500,false,3600,{{ammo_category="bullet",hidden=false,modifier=0.3,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.4,type="gun-speed"},{ammo_category="cannon-shell",hidden=false,modifier=0.8,type="gun-speed"},{ammo_category="rocket",hidden=false,modifier=0.9,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"}},{"chemical-science-pack","weapon-shooting-speed-4"}},
  {"weapon-shooting-speed-6",6,6,"base",600,false,3600,{{ammo_category="bullet",hidden=false,modifier=0.4,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.4,type="gun-speed"},{ammo_category="cannon-shell",hidden=false,modifier=1.5,type="gun-speed"},{ammo_category="rocket",hidden=false,modifier=1.3,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"utility-science-pack","weapon-shooting-speed-5"}},
  {"weapon-shooting-speed-7",7,4294967295,"more-infinite-research",false,"683.4375*1.5^(L-7)",7200,{{ammo_category="bullet",hidden=false,modifier=0.4,type="gun-speed"},{ammo_category="shotgun-shell",hidden=false,modifier=0.4,type="gun-speed"}},{{amount=1,name="automation-science-pack"},{amount=1,name="chemical-science-pack"},{amount=1,name="logistic-science-pack"},{amount=1,name="military-science-pack"},{amount=1,name="utility-science-pack"}},{"automation-science-pack","chemical-science-pack","logistic-science-pack","military-science-pack","utility-science-pack","weapon-shooting-speed-5","weapon-shooting-speed-6"}},
}

local STARTS = { ["braking-force"]=8, ["inserter-capacity-bonus"]=8,
  ["laser-shooting-speed"]=8, ["research-speed"]=7, ["weapon-shooting-speed"]=7 }

local SNAPSHOT = {schema=1, routes={}, terms={}}
for _, row in ipairs(ROWS) do SNAPSHOT.terms[row[1]] = term(row) end
for family, level in pairs(STARTS) do
  local finite = {}
  for number = 1, level - 1 do finite[number] = {name=family .. "-" .. number, max_level=number} end
  SNAPSHOT.routes[family] = {technology=family .. "-" .. level, level=level,
    predecessor=family .. "-" .. (level - 1), owned=true, finite=finite}
end

-- The caller compares this exact observation to a current snapshot before
-- seeding a missing saved marker. It must never be regenerated from current
-- declarations, which are the thing this historic exception authenticates.
function M.snapshot()
  return SNAPSHOT
end

return M
