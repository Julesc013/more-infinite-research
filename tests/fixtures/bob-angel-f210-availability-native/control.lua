local plan = require("materials")
local availability = require("__more-infinite-research__/presentation/availability")
local target = require("__more-infinite-research__/platform/target")
local streams = require("__more-infinite-research__/runtime/configuration").streams

local function native_stage(force, name)
  local tech = force.technologies[name]
  if tech == nil then return false end
  local proto, history = tech.prototype, prototypes.get_history("technology",name)
  assert(tech.valid and proto.valid and history and history.created,"incomplete native stage: "..name)
  local effects = {}
  for index, effect in ipairs(proto.effects) do
    if effect.type == "change-recipe-productivity" then
      assert(type(effect.change) == "number","native recipe productivity has no numeric change: "..name)
    end
    effects[index] = {type=effect.type,recipe=effect.recipe,change=effect.change}
  end
  return {name=tech.name,creator=history.created,enabled=tech.enabled,prototype_enabled=proto.enabled,
    hidden=proto.hidden,visible_when_disabled=tech.visible_when_disabled,level=tech.level,max_level=proto.max_level,
    count=tech.research_unit_count,energy=tech.research_unit_energy,formula=proto.research_unit_count_formula or false,
    effects=effects}
end

script.on_init(function()
  local active = script.active_mods
  local version = active["more-infinite-research"]
  assert(active.base == "2.1.23" and (version == "5.0.21065" or version == "5.0.21066")
    and target.id == "f210" and target.distribution_version == version and target.recipe_productivity,
    "wrong native availability package or engine")
  local profile = active["space-age"] and "space_age" or "base"
  local force = game.forces.player
  local materials = {}
  for _, material in ipairs(plan.materials) do
    local family = "research_material_"..material
    local effective = assert(streams[family],"missing effective material stream: "..family)
    assert(effective.enabled == true,"material stream is not effectively enabled: "..family)
    local values = {}
    for _, prefix in ipairs(plan.settings) do
      local name = prefix..family
      local startup = assert(settings.startup[name],"missing native startup setting: "..name)
      local proto = assert(prototypes.mod_setting[name],"missing setting prototype: "..name)
      assert(proto.valid and proto.hidden == false and proto.setting_type == "startup","hidden or invalid setting: "..name)
      values[prefix] = startup.value
    end
    assert(values["ips-enable-"] == true,"native switch is not on: "..family)
    materials[material] = {effective_enabled=effective.enabled,settings=values,
      early=native_stage(force,"recipe-prod-"..family.."-1"),
      late=native_stage(force,"recipe-prod-"..family.."-4")}
  end
  local reasons = {}
  for _, row in ipairs(availability.rows(active,target,force,"material",streams)) do
    if row.family:match("^research_material_") then
      reasons[#reasons+1] = {family=row.family,status=row.status,reason=row.reason}
    end
  end
  log("[MIR5_BOB_ANGEL_MATERIALS] RESULT "..helpers.table_to_json{
    stage="init", profile=profile, mir=version, base=active.base, force=force.name,
    materials=materials, reasons=reasons,
  })
end)
