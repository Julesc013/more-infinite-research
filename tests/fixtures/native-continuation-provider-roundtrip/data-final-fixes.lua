-- This runs after MIR's final continuation selection. It observes the real
-- selected route and contributes only a fast, ordinary-lab prototype.
local provider=mods.factorioplus~=nil
local seven=assert(data.raw.technology["weapon-shooting-speed-7"])
local eight=data.raw.technology["weapon-shooting-speed-8"]
if provider then
  assert(mods.factorioplus=="2.12.6","roundtrip fixture requires Factorio+ 2.12.6")
  assert(seven.max_level~="infinite" and eight and eight.max_level=="infinite" and eight.level==8,
    "Factorio+ must retain finite weapon-shooting-speed-7 and MIR must continue at 8")
else
  assert(seven.max_level=="infinite" and eight==nil,
    "without Factorio+ MIR must retain canonical weapon-shooting-speed-7")
end
local lab=table.deepcopy(assert(data.raw.lab.lab))
lab.name="mir-native-continuation-provider-roundtrip-lab"
lab.researching_speed=1
lab.energy_source={type="void"}
lab.energy_usage="1W"
data:extend({lab})
