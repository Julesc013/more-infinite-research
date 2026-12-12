-- Six deliberately finite provider stages for the shared native chains.
-- This is data-updates deliberately: the optional MIR dependency does not
-- order final-fixes, while every data-updates pass completes before MIR reads
-- native continuations in data-final-fixes. The fixture never writes an
-- infinite successor or mutates a row after MIR selects it.
local base = assert(mods and mods.base, "native continuation fixture requires the Base version")
local f100 = base:match("^1[.]0[.]") ~= nil
local legacy_inserter = base:match("^1[.]") ~= nil
local laser = f100 and "laser-turret-speed" or "laser-shooting-speed"
local factorio_plus = mods.factorioplus ~= nil

local stages = {
  {family="braking-force", name="braking-force-8", previous="braking-force-7", level=8,
    effects={{type="train-braking-force-bonus", modifier=.15}}},
  -- Both target vocabularies retain the shared non-stack capacity increment.
  -- F100/F110 use stack-inserter-capacity; F200/F210 use bulk capacity.
  {family="inserter-capacity-bonus", name="inserter-capacity-bonus-8", previous="inserter-capacity-bonus-7", level=8,
    effects=legacy_inserter
      and {{type="inserter-stack-size-bonus", modifier=2}, {type="stack-inserter-capacity-bonus", modifier=4}}
      or {{type="inserter-stack-size-bonus", modifier=2}, {type="bulk-inserter-capacity-bonus", modifier=4}}},
  {family="laser-shooting-speed", name=laser .. "-8", previous=laser .. "-7", level=8,
    effects={{type="gun-speed", ammo_category=f100 and "laser-turret" or "laser", modifier=.5}}},
  -- Modern research-speed retains this terminal vector; the historical
  -- constructor keeps its documented .6 default instead.
  {family="research-speed", name="research-speed-7", previous="research-speed-6", level=7,
    effects={{type="laboratory-speed", modifier=.4}}},
  -- The four Base categories are intentionally explicit. This makes the
  -- overlap assertion exercise removal of cannon and rocket on modern lines.
  {family="weapon-shooting-speed", name="weapon-shooting-speed-7", previous="weapon-shooting-speed-6", level=7,
    effects={{type="gun-speed", ammo_category="bullet", modifier=.1}, {type="gun-speed", ammo_category="shotgun-shell", modifier=.1},
      {type="gun-speed", ammo_category="cannon-shell", modifier=.1}, {type="gun-speed", ammo_category="rocket", modifier=.1}}},
  {family="worker-robots-storage", name="worker-robots-storage-4", previous="worker-robots-storage-3", level=4,
    effects={{type="worker-robot-storage", modifier=1}}},
}

local emitted = {}
if not factorio_plus then
  for _, stage in ipairs(stages) do
    local source = assert(data.raw.technology[stage.previous], "native continuation fixture missing " .. stage.previous)
    assert(data.raw.technology[stage.name] == nil, "native continuation fixture stage is occupied " .. stage.name)
    local technology = table.deepcopy(source)
    technology.name, technology.level, technology.max_level = stage.name, stage.level, nil
    technology.prerequisites = {stage.previous}
    technology.effects = table.deepcopy(stage.effects)
    -- This is a finite provider's actual payable research unit. A native lab
    -- completes it before it completes either generated MIR level.
    technology.unit = {count=4, time=1, ingredients={{"automation-science-pack", 1}}}
    emitted[#emitted + 1] = technology
  end
else
  -- The authentic-provider arm must observe Factorio+'s own finite row before
  -- MIR runs. Refuse rather than silently falling back to an ordinary Base
  -- continuation or a fixture-created substitute.
  local upstream = assert(data.raw.technology["weapon-shooting-speed-7"],
    "Factorio+ fixture arm requires its native weapon-shooting-speed-7")
  assert(upstream.type == "technology" and upstream.name == "weapon-shooting-speed-7"
    and upstream.max_level ~= "infinite" and type(upstream.unit) == "table"
    and upstream.unit.count ~= nil and upstream.unit.time ~= nil,
    "Factorio+ fixture arm requires a finite payable weapon-shooting-speed-7")
end

local lab = table.deepcopy(assert(data.raw.lab.lab, "native continuation fixture requires lab"))
lab.name, lab.researching_speed, lab.energy_source, lab.energy_usage =
  "mir-native-continuation-families-lab", factorio_plus and 14400 or 60, {type="void"}, "1W"
emitted[#emitted + 1] = lab
data:extend(emitted)
