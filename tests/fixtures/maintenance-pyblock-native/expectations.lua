-- Native foreign-only F210 2.1.23, PyBlock 3.3.1 with current Py closure.
-- The final engine vectors have 20 military packs. The upstream cache
-- and the host scenario with 30 military packs are separate observations.
return {
  price=2,
  time=1,
  lab="mir-maintenance-pyblock-lab",
  science={
    ["automation-science-pack"]=100, ["py-science-pack-1"]=60, ["logistic-science-pack"]=30,
    ["military-science-pack"]=20, ["py-science-pack-2"]=20, ["chemical-science-pack"]=10,
    ["py-science-pack-3"]=6, ["production-science-pack"]=3, ["py-science-pack-4"]=2,
    ["utility-science-pack"]=1,
  },
  families={
    {id="braking-force", first=8, prior_cost=3600, extra_space=true,
      effects={braking=0.15}},
    {id="inserter-capacity-bonus", first=8, prior_cost=1600,
      effects={inserter=2, bulk=4}},
    {id="laser-shooting-speed", first=8, prior_cost=3600, extra_space=true,
      effects={laser=0.5}},
    {id="research-speed", first=7, prior_cost=1300, extra_space=true,
      effects={laboratory=0.6}},
    {id="weapon-shooting-speed", first=7, prior_cost=750, extra_space=true,
      effects={bullet=0.4, shotgun=0.4}},
    {id="worker-robots-storage", first=4, prior_cost=1300,
      effects={storage=1}},
  },
}
