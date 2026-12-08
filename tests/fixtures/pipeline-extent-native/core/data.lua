-- Fixture-owned ordinary native entities; no MIR internals or copied artwork.
local prefix = "mir5-pipeline-"
local mode = settings.startup["mir-fixture-pipeline-extent-case"].value
local utility = assert(data.raw["utility-constants"].default)
local function clone(kind, original, suffix)
  local prototype = table.deepcopy(assert(data.raw[kind][original]))
  prototype.name = prefix .. suffix
  prototype.next_upgrade = nil
  return prototype
end
local pipe = clone("pipe", "pipe", "pipe")
pipe.fluid_box.max_pipeline_extent = nil
if mode == "zero" then
  -- Separate CreateOnly arm: ask the engine to validate both zero fields, not
  -- to interpret zero's physical network behavior or score positive lengths.
  utility.default_pipeline_extent = 0
  local explicit = clone("pipe", "pipe", "zero")
  explicit.fluid_box.max_pipeline_extent = 0
  data:extend({pipe, explicit})
  return
end

utility.default_pipeline_extent = 32
local limiter = clone("storage-tank", "storage-tank", "limiter")
limiter.fluid_box.max_pipeline_extent = 12
local supply = clone("storage-tank", "storage-tank", "supply")
supply.fluid_box.max_pipeline_extent = 64
local pump = clone("pump", "pump", "pump")
pump.fluid_box.max_pipeline_extent = 64
pump.energy_source = {type="void"}

local machine = clone("assembling-machine", "chemical-plant", "consumer")
local input = assert(machine.fluid_boxes[1])
assert(input.production_type == "input" and #input.pipe_connections == 1)
machine.fluid_boxes = {input}
input.max_pipeline_extent = 24
machine.energy_source = {type="void"}
machine.crafting_categories = {prefix .. "chemistry"}
machine.crafting_speed = 1
machine.fixed_recipe = nil
machine.module_slots = 0
machine.allowed_effects = {}
local recipe = {
  type="recipe", name=prefix .. "water-craft", enabled=true,
  icon="__base__/graphics/icons/iron-gear-wheel.png", icon_size=64,
  energy_required=0.1, allow_productivity=false,
  ingredients={{type="fluid", name="water", amount=1}},
  results={{type="item", name="iron-gear-wheel", amount=1}}
}
if string.sub(mods.base, 1, 4) == "2.0." then
  recipe.category = prefix .. "chemistry"
else
  recipe.categories = {prefix .. "chemistry"}
end
data:extend({pipe, limiter, supply, pump, machine, recipe,
  {type="recipe-category", name=prefix .. "chemistry"}})
