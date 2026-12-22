local mode = require("mir-historical-price-mode")
local native = data.raw.technology
local inserter = assert(native["inserter-capacity-bonus-8"])
local storage = assert(native["worker-robots-storage-4"])
assert(native["inserter-capacity-bonus-7"].unit.count == 601)
assert(native["worker-robots-storage-3"].order == "mir-fixture-presentation-only")
assert(inserter.order == "c-o-h" and storage.order == "c-k-g-c")
assert(inserter.unit.time == 60 and storage.unit.time == 60)
assert(#inserter.effects == 2 and #storage.effects == 1)
assert(inserter.effects[1].type == "inserter-stack-size-bonus" and inserter.effects[1].modifier == 2)
assert(inserter.effects[2].type == "stack-inserter-capacity-bonus" and inserter.effects[2].modifier == 4)
assert(storage.effects[1].type == "worker-robot-storage" and storage.effects[1].modifier == 1)
if mode == "numeric" then
  assert(inserter.unit.count == 914489 and not inserter.unit.count_formula)
  assert(storage.unit.count == 675 and not storage.unit.count_formula)
else
  assert(storage.unit.count_formula == "1*(675*1.5^(L-4))")
  if mode == "inherited" then
    assert(settings.startup["mir-cost-base-inserter-capacity-bonus"].value == 0)
    assert(settings.startup["mir-cost-growth-inserter-capacity-bonus"].value == 0)
    assert(inserter.unit.count_formula == "1*(903.00205187397*1.5025^(L-8))")
  else
    assert(mode == "fixed")
    assert(inserter.unit.count_formula == "1*(914488.340211249*3.33333^(L-8))")
  end
end
