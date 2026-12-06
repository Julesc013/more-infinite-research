-- Same-identity startup cost change, using the existing steel fallback producer.
-- The first level is earned in a real lab; unfinished work is explicitly seeded.
local KEY, CASE = "native_owner_fallback_paid_transition", "native-owner-fallback-paid-transition"
local OWNER, NATIVE, RECIPE = "recipe-prod-research_steel-1", "steel-plate-productivity", "mir-fixture-adopt-steel-plate"
local PARKED, PROBE = "fallback-parked", "automation"
local SCIENCE = {"automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack"}
local cold = false

local function require_fact(value, message)
  if not value then error("[" .. CASE .. "] " .. message) end
end
local function close(a, b) return type(a) == "number" and math.abs(a-b) < 1e-6 end
local function same(a, b, name)
  require_fact(type(a) == type(b), name .. " type")
  if type(a) == "table" then
    for k,v in pairs(a) do same(v,b[k],name .. "." .. tostring(k)) end
    for k in pairs(b) do require_fact(a[k] ~= nil, name .. " extra field") end
  elseif type(a) == "number" then require_fact(close(a,b),name .. " number")
  else require_fact(a == b,name .. " value") end
end

local function base_cost()
  same(script.active_mods, {base="2.1.23", quality="2.1.23", recycler="2.1.23",
    ["elevated-rails"]="2.1.23", ["space-age"]="2.1.23", ["more-infinite-research"]="5.0.21047",
    ["mir-fixture-native-owner-fallback"]="0.3.0"}, "selected mods")
  local base = settings.startup["ips-cost-base-research_steel"].value
  require_fact(base == 4 or base == 8, "undeclared base setting")
  for name,value in pairs({["ips-cost-linear-increment-research_steel"]=4,
    ["ips-cost-growth-research_steel"]=1.25, ["ips-research-time-research_steel"]=1,
    ["ips-effect-per-level-research_steel"]=17}) do
    require_fact(settings.startup[name].value == value, "changed independent setting " .. name)
  end
  return base
end

local function frame(force, base)
  local t, n = force.technologies[OWNER], force.technologies[NATIVE]
  local p, np = t.prototype, n.prototype
  require_fact(p.research_unit_count_formula == (base == 4 and "(4+4*(L-1))*1.25^(L-1)" or "(8+4*(L-1))*1.25^(L-1)")
    and close(p.research_unit_energy,60) and p.max_level == 4294967295 and not p.hidden, "residual terms")
  require_fact(#p.research_unit_ingredients == 4 and #p.effects == 1, "residual science/effect count")
  for i,name in ipairs(SCIENCE) do
    local ingredient = p.research_unit_ingredients[i]
    require_fact(ingredient.name == name and ingredient.amount == 1, "residual science")
  end
  local e = p.effects[1]
  require_fact(e.type == "change-recipe-productivity" and e.recipe == RECIPE and close(e.change,.17), "residual reward")
  require_fact(np.research_unit_count_formula == "1000 + 100 * L^2" and close(np.research_unit_energy,3600) and np.max_level == 4294967295
    and #np.effects == 3 and n.level == 1 and not n.researched and n.saved_progress == 0, "foreign native owner")
  for i,name in ipairs({"steel-plate", "casting-steel"}) do
    e = np.effects[i]
    require_fact(e.type == "change-recipe-productivity" and e.recipe == name and close(e.change,.1), "foreign recipe effect")
  end
  e = np.effects[3]
  require_fact(e.type == "ammo-damage" and e.ammo_category == "bullet" and close(e.modifier,.07), "foreign bullet effect")
  local queue = {}
  for i,x in ipairs(force.research_queue or {}) do queue[i] = x.name end
  local stable = {level=t.level, researched=t.researched, enabled=t.enabled, visible=t.visible_when_disabled,
    bonus=force.recipes[RECIPE].productivity_bonus, native_enabled=n.enabled, native_visible=n.visible_when_disabled,
    steel=force.recipes["steel-plate"].productivity_bonus, casting=force.recipes["casting-steel"].productivity_bonus,
    bullet=force.get_ammo_damage_modifier("bullet"), mining=force.mining_drill_productivity_bonus,
    lab_speed=force.laboratory_speed_modifier}
  require_fact(close(stable.steel,0) and close(stable.casting,0) and close(stable.bullet,0), "unearned foreign bonus")
  return {stable=stable, count=t.research_unit_count, queue=queue, current=force.current_research and force.current_research.name or false,
    active=force.research_progress, parked=t.saved_progress}
end

local function observe(base)
  return {player=frame(game.forces.player,base), parked=frame(game.forces[PARKED],base)}
end
local function supply(lab, count)
  local inv = lab.get_inventory(defines.inventory.lab_input)
  inv.clear()
  for _,name in ipairs(SCIENCE) do require_fact(inv.insert{name=name,count=count} == count,"science supply") end
end
local function retained_science(lab, count)
  local inv = lab.get_inventory(defines.inventory.lab_input)
  for _,name in ipairs(SCIENCE) do require_fact(inv.get_item_count(name) == count,"actual science payment") end
end
local function emit(stage, state, actual)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json({case=CASE,stage=stage,status="passed",
    role=state.phase, source=state.source, target_before=state.target_before, actual=actual,
    actual_lab_completions=state.completions, seeded_unfinished_units={active=2,parked=1}, target_lab_units=state.target_lab_units}))
end
local function completed(state, phase, actual)
  state.phase, state.expected = phase, actual
  emit("initial",state,actual)
  game.server_save("mir5-native-complete")
end

script.on_init(function()
  require_fact(base_cost() == 4, "source setting must be 4")
  storage[KEY] = {phase="pending",completions=0}
end)
script.on_load(function() cold=true end)
script.on_configuration_changed(function(event)
  cold=false
  local s=storage[KEY]
  require_fact(event.mod_startup_settings_changed == true and next(event.mod_changes or {}) == nil,"only startup settings may change")
  require_fact(s and s.phase == "source-complete" and base_cost() == 8, "unexpected configuration transition")
  local actual=observe(8)
  for _,role in ipairs({"player","parked"}) do
    same(actual[role].stable,s.source[role].stable,role .. " earned/foreign frame")
    same(actual[role].queue,s.source[role].queue,role .. " ordered queue")
    same(actual[role].current,s.source[role].current,role .. " current identity")
  end
  require_fact(actual.player.count == 15 and close(actual.player.active*15,2) and close(actual.player.parked,0), "two prior active units at new price")
  require_fact(actual.parked.count == 8 and close(actual.parked.parked*8,1) and close(actual.parked.active,.42), "one prior parked unit and unrelated active work")
  s.target_before=actual
  s.phase="target-pending"
end)
script.on_event(defines.events.on_research_finished,function(e)
  local s=storage[KEY]
  if not s or s.phase == "pending" then return end
  require_fact((s.phase == "source-lab" or s.phase == "target-lab") and e.research.name == OWNER
    and e.research.force == game.forces.player and e.by_script == false, "unexpected research completion")
  s.lab.disabled_by_script=true
  s.completions=s.completions+1
end)
script.on_event(defines.events.on_tick,function()
  local s=storage[KEY]
  require_fact(s ~= nil,"missing fixture state")
  local f=game.forces.player
  if s.phase == "pending" then
    -- Loading the initial seed is not a completed-state cold reload.
    cold=false
    local parked=game.create_force(PARKED)
    for _,force in ipairs({f,parked}) do
      for _,name in ipairs(SCIENCE) do force.technologies[name].researched=true end
    end
    local surface=game.create_surface("fallback-paid-transition",{width=64,height=64})
    local tiles={}
    for x=-3,3 do for y=-3,3 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
    surface.set_tiles(tiles)
    local lab=surface.create_entity{name="lab",position={0,0},force=f}
    require_fact(lab and lab.valid,"real lab")
    s.lab=lab; lab.disabled_by_script=true
    supply(lab,6)
    require_fact(frame(f,4).count == 4 and f.add_research(OWNER),"source level-one price and queue")
    s.phase="source-lab";s.deadline=game.tick+3000;lab.energy=100000000;lab.disabled_by_script=false
  elseif s.phase == "source-lab" then
    require_fact(game.tick <= s.deadline,"source lab timeout")
    if s.completions == 0 then s.lab.energy=100000000;return end
    require_fact(s.completions == 1,"single source completion")
    retained_science(s.lab,2)
    local t=f.technologies[OWNER]
    require_fact(t.level == 2 and t.research_unit_count == 10,"source level two price")
    f.research_queue={t,f.technologies[PROBE]};f.research_progress=.2
    local parked=game.forces[PARKED]
    parked.technologies[OWNER].saved_progress=.25
    parked.research_queue={parked.technologies[PROBE]};parked.research_progress=.42
    local actual=observe(4)
    same(actual.player.queue,{OWNER,PROBE},"source queue")
    same(actual.parked.queue,{PROBE},"source parked queue")
    require_fact(actual.player.current == OWNER and close(actual.player.active,.2) and close(actual.player.parked,0)
      and close(actual.player.stable.bonus,.17),"source earned and seeded active frame")
    require_fact(actual.parked.current == PROBE and actual.parked.count == 4 and actual.parked.stable.level == 1
      and close(actual.parked.parked,.25) and close(actual.parked.active,.42) and close(actual.parked.stable.bonus,0),"source seeded parked frame")
    s.source=actual;completed(s,"source-complete",actual)
  elseif s.phase == "target-pending" then
    s.target_lab_units=13;supply(s.lab,13)
    s.phase="target-lab";s.deadline=game.tick+3000;s.lab.energy=100000000;s.lab.disabled_by_script=false
  elseif s.phase == "target-lab" then
    require_fact(game.tick <= s.deadline,"target lab timeout")
    if s.completions == 1 then s.lab.energy=100000000;return end
    require_fact(s.completions == 2,"single target completion")
    retained_science(s.lab,0)
    local actual=observe(8)
    same(actual.parked,s.target_before.parked,"parked force unchanged during lab payment")
    same(actual.player.queue,{PROBE},"remaining queue")
    local earned={}
    for k,v in pairs(s.target_before.player.stable) do earned[k]=v end
    earned.level,earned.bonus=3,.34
    same(actual.player.stable,earned,"target earned level and unrelated effects")
    require_fact(actual.player.current == PROBE and close(actual.player.active,0) and close(actual.player.parked,0),"settled target queue")
    completed(s,"target-complete",actual)
  elseif cold then
    require_fact(s.phase == "source-complete" or s.phase == "target-complete","cold incomplete state")
    local actual=observe(base_cost())
    same(actual,s.expected,"cold reloaded state")
    require_fact(s.lab.valid and s.lab.disabled_by_script,"lab stopped")
    retained_science(s.lab,s.phase == "source-complete" and 2 or 0)
    emit("reload",s,actual);cold=false
  end
end)
