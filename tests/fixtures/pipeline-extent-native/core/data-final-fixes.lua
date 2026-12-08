-- Literal expectations, independent of MIR's implementation or arithmetic.
local prefix = "mir5-pipeline-"
local mode = settings.startup["mir-fixture-pipeline-extent-case"].value
local multiplier = settings.startup["mir-pipeline-extent-multiplier"].value
local utility = data.raw["utility-constants"].default
local pipe = data.raw.pipe[prefix .. "pipe"].fluid_box
local function expect(actual, expected, label)
  assert(actual == expected, "[MIR5 pipeline data] " .. label .. ": " .. tostring(actual)
    .. " instead of " .. tostring(expected))
end
if mode == "zero" then
  expect(multiplier, "150", "zero startup multiplier")
  expect(utility.default_pipeline_extent, 0, "zero utility default")
  expect(pipe.max_pipeline_extent, 0, "inherited zero")
  expect(data.raw.pipe[prefix .. "zero"].fluid_box.max_pipeline_extent, 0, "explicit zero")
  log("[MIR5_PIPELINE_DATA] mode=zero;multiplier=150;utility=0;implicit=0;explicit=0")
  return
end
local expectations = {
  default={multiplier="100", tank=12, machine=24, supply=64},
  experimental={multiplier="150", pipe=48, tank=18, machine=36, supply=96}
}
local expected = assert(expectations[mode])
expect(multiplier, expected.multiplier, "startup multiplier")
expect(utility.default_pipeline_extent, 32, "utility default")
expect(pipe.max_pipeline_extent, expected.pipe, "implicit pipe")
expect(data.raw["storage-tank"][prefix .. "limiter"].fluid_box.max_pipeline_extent, expected.tank, "tank")
expect(data.raw["storage-tank"][prefix .. "supply"].fluid_box.max_pipeline_extent, expected.supply, "supply")
expect(data.raw.pump[prefix .. "pump"].fluid_box.max_pipeline_extent, expected.supply, "pump")
local boxes = data.raw["assembling-machine"][prefix .. "consumer"].fluid_boxes
expect(#boxes, 1, "consumer fluid box count")
expect(boxes[1].max_pipeline_extent, expected.machine, "consumer")
log("[MIR5_PIPELINE_DATA] mode=" .. mode .. ";multiplier=" .. multiplier .. ";utility=32;implicit="
  .. tostring(expected.pipe) .. ";tank=" .. expected.tank .. ";consumer=" .. expected.machine
  .. ";supply=" .. expected.supply)
