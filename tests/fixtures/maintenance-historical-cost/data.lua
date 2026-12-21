-- Modify different families so neither individual regression masks the other.
local native = data.raw.technology
local last = assert(native["inserter-capacity-bonus-7"])
assert(last.unit.count == 600 and native["inserter-capacity-bonus-6"].unit.count == 400)
last.unit.count = 601
assert(native["worker-robots-storage-3"]).order = "mir-fixture-presentation-only"
