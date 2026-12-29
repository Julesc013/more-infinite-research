local rows = require("rows")
local technologies = {}
for _, row in ipairs(rows) do
  assert(not data.raw.technology[row.id], "fixture technology already exists")
  technologies[#technologies+1] = {
    type="technology", name=row.id, localised_name={"",row.title},
    icon="__base__/graphics/technology/automation-1.png", icon_size=256,
    effects={}, unit={count=10, time=1, ingredients={{"automation-science-pack",1}}},
  }
end
data:extend(technologies)
