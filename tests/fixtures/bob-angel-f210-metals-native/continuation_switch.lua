-- Start from the scored .67 full Space Age continuation save, not a fresh map.
local facts = require("facts")
local production = require("production")
local ACTOR, MIR = "mir-fixture-bob-angel-metals-native", "more-infinite-research"
local API = "more-infinite-research.api.v1"
local CASE, SAVE = "bob-angel-f210-continuation-switch", "mir5-native-complete"
local RECEIPT = "continuation_switch"
local PAID, PRICE, EFFECT, INFINITE = 1, 2000, .02, 4294967295
local MILITARY, FOREIGN = "military", "mir-ba-metals-companion"
local RED, GREEN, UTILITY, SPACE = "automation-science-pack", "logistic-science-pack",
  "utility-science-pack", "space-science-pack"
local TIN, ZINC = facts.metals[1], facts.metals[2]
local NARROW_TIN_TAIL = "recipe-prod-research_material_tin-bobtech-4"
local VERSION = script.active_mods[ACTOR]
local MODES = {
  ["0.3.1"]={name="narrow", from={["0.3.0"]=true}, narrow=true},
  ["0.3.2"]={name="return", from={["0.3.1"]=true}},
  ["0.3.3"]={name="capped-return", from={["0.3.1"]=true}, capped=true},
  ["0.3.4"]={name="relax", from={["0.3.3"]=true}},
  ["0.3.5"]={name="settle", from={["0.3.2"]=true, ["0.3.4"]=true}, settle=true},
}
local MODE = assert(MODES[VERSION], "unexpected paid continuation switch fixture version")
local COMMON = {
  base="2.1.28", ["space-age"]="2.1.28", ["elevated-rails"]="2.1.28", quality="2.1.28", recycler="2.1.28",
  boblibrary="3.0.1", bobores="3.0.0", bobplates="3.0.2", bobelectronics="3.0.1", bobtech="3.0.0",
  angelsrefining="2.1.3", angelsrefininggraphics="2.1.0", angelspetrochem="2.1.3",
  angelspetrochemgraphics="2.1.0", angelssmelting="2.1.1", angelssmeltinggraphics="2.1.1",
  ["mir-fixture-mir5-active-mods-observer"]="0.1.0", [MIR]="5.0.21067", [ACTOR]=VERSION,
}
local FULL_ONLY = {
  ["angelsaddons-mobility"]="2.1.1", ["angelsaddons-mobility-graphics-crawler"]="2.1.0",
  ["angelsaddons-mobility-graphics-petro"]="2.1.0", ["angelsaddons-mobility-graphics-smelting"]="2.1.0",
  ["angelsaddons-storage"]="2.1.1", angelsbioprocessing="2.1.2", angelsbioprocessinggraphics="2.1.0",
  angelsinfiniteores="2.1.0", bobassembly="3.0.2", bobenemies="3.0.1", bobequipment="3.0.0",
  bobgreenhouse="3.0.1", bobinserters="3.0.0", boblogistics="3.0.2", bobmining="3.0.2",
  bobmodules="3.0.1", bobpower="3.0.1", bobrevamp="3.0.1", bobvehicleequipment="3.0.0",
  bobwarfare="3.0.2",
}
local MATERIALS = {"aluminium", "brass", "bronze", "cobalt_steel", "copper_tungsten", "glycerol", "gold", "gunmetal",
  "hydrochloric_acid", "hydrofluoric_acid", "invar", "lead", "nickel", "nitinol", "nitric_acid", "platinum", "silver",
  "tin", "titanium", "zinc"}
local pending, cold, paying

local function check(value, message)
  return assert(value, "[mir5-continuation-switch] " .. message)
end

local function close(actual, expected)
  return type(actual) == "number" and math.abs(actual - expected) <= .00000001
end

local function same(left, right)
  if type(left) ~= type(right) then return false end
  if type(left) == "number" then return close(left, right) end
  if type(left) ~= "table" then return left == right end
  for key, value in pairs(left) do if not same(value, right[key]) then return false end end
  for key in pairs(right) do if left[key] == nil then return false end end
  return true
end

local function check_selection()
  for name, version in pairs(COMMON) do
    check(script.active_mods[name] == version, "unexpected shared mod version " .. name)
  end
  if not MODE.narrow then
    for name, version in pairs(FULL_ONLY) do
      check(script.active_mods[name] == version, "unexpected full-profile mod version " .. name)
    end
  end
  for name in pairs(script.active_mods) do
    check(COMMON[name] or (not MODE.narrow and FULL_ONLY[name]), "unexpected selected mod " .. name)
  end
  for _, material in ipairs(MATERIALS) do
    local setting = settings.startup["ips-enable-research_material_" .. material]
    check(setting and setting.value == true, "the protected all-enabled startup selection changed on " .. material)
  end
  for _, metal in ipairs(facts.metals) do
    local tuning = {
      ["ips-cost-base-"]=200, ["ips-cost-linear-increment-"]=0,
      ["ips-cost-growth-"]=2, ["ips-research-time-"]=30, ["ips-effect-per-level-"]=2,
      ["ips-max-level-"]=MODE.capped and 5 or 0,
    }
    for prefix, expected in pairs(tuning) do
      local name = prefix .. metal.family
      local setting = settings.startup[name]
      check(setting and setting.value == expected, "incorrect startup setting " .. name)
    end
  end
  local imported = settings.startup["mir-settings-profile-import"]
  check(not imported or imported.value == "", "the switch requires the default tuning without a profile override")
end

local function check_event(event)
  local changes = event.mod_changes
  local actor = changes and changes[ACTOR]
  check(actor and actor.new_version == VERSION and MODE.from[actor.old_version], "wrong preceding fixture version")
  local selection_changed = MODE.narrow or MODE.name == "return" or MODE.name == "capped-return"
  for name, change in pairs(changes) do
    if name ~= ACTOR then
      local pinned = FULL_ONLY[name]
      check(selection_changed and pinned and
        ((MODE.narrow and change.old_version == pinned and not change.new_version)
          or (not MODE.narrow and change.new_version == pinned and not change.old_version)),
        "unexpected mod change " .. name)
    end
  end
  if selection_changed then
    for name in pairs(FULL_ONLY) do check(changes[name], "missing expected profile change " .. name) end
  end
  local prior = storage[RECEIPT]
  check(storage.phase == "done" and (MODE.narrow and not prior
    or not MODE.narrow and prior and prior.actor == actor.old_version and prior.after),
    "run this phase from the protected completed predecessor")
end

local function queue(force, names, progress)
  local actual = {}
  for _, value in ipairs(force.research_queue) do actual[#actual + 1] = value.name end
  local current = force.current_research
  check(same(actual, names) and (current and current.name or false) == (names[1] or false)
    and close(force.research_progress, progress), "queue or current payment changed on " .. force.name)
  return {names=actual, progress=force.research_progress}
end

local function lab_has_no_science(lab)
  check(lab and lab.valid and lab.disabled_by_script and lab.energy == 0, "an inherited lab is not stopped")
  local input = lab.get_inventory(defines.inventory.lab_input)
  check(input and input.is_empty(), "an inherited lab still has science")
  for _, name in ipairs({RED, GREEN, UTILITY}) do
    local stored = lab.get_stored_durability(name)
    check(not stored or math.abs(stored.durability) < .000001, "unobserved science in " .. name)
  end
end

local function bill_for(metal, continuation, narrow)
  local packs = metal == TIN and {RED} or {RED, GREEN}
  if continuation then packs[#packs + 1] = narrow and SPACE or UTILITY end
  return packs
end

local function row(force, metal, id, terms)
  local technology = check(force.technologies[id], "missing technology " .. id)
  local prototype = technology.prototype
  local history = prototypes.get_history("technology", id)
  check(technology.valid and technology.name == id and history and history.created == MIR
    and prototype.enabled and prototype.hidden == terms.hidden and technology.enabled == terms.enabled,
    "wrong identity or enablement for " .. force.name .. "/" .. id)
  local maximum, start = terms.continuation and INFINITE or 3, terms.continuation and 4 or 1
  check(prototype.level == start and prototype.max_level == maximum and technology.level == terms.level
    and technology.researched == terms.researched and technology.research_unit_count == terms.price
    and technology.research_unit_energy == 1800, "wrong progression or quote for " .. force.name .. "/" .. id)
  local paid = technology.saved_progress or 0
  check(close(paid, terms.progress), "wrong parked research for " .. force.name .. "/" .. id)
  local api = remote.call(API, "get_research", force.index, id)
  check(api and api.name == id and api.force_index == force.index and api.max_level == maximum
    and api.level == terms.level and api.researched == terms.researched and api.enabled == terms.enabled
    and close(api.saved_progress or 0, paid), "literal native API result differs for " .. id)
  local effects, expected = prototype.effects or {}, {}
  for _, route in ipairs(metal.routes) do expected[route.recipe] = true end
  check(#effects == (terms.effects and #metal.routes or 0), "wrong effect count for " .. id)
  for _, effect in ipairs(effects) do
    check(expected[effect.recipe] and effect.type == "change-recipe-productivity" and close(effect.change, EFFECT),
      "duplicate or changed effect on " .. id)
    expected[effect.recipe] = nil
  end
  local names, expected_packs = {}, {}
  for _, name in ipairs(bill_for(metal, terms.continuation, terms.narrow_science)) do expected_packs[name] = true end
  for _, pack in ipairs(technology.research_unit_ingredients) do
    check(pack.amount == 1 and expected_packs[pack.name], "wrong science on " .. id)
    names[#names + 1], expected_packs[pack.name] = pack.name, nil
  end
  check(not next(expected_packs), "missing science on " .. id)
  if terms.effects and terms.continuation then
    local early = terms.narrow_science and TIN.direct[1] or metal.id
    check(technology.prerequisites[early] and technology.prerequisites[metal.smelting]
      and technology.prerequisites[metal.casting] and technology.prerequisites[terms.narrow_science and SPACE or UTILITY],
      "wrong continuation prerequisite on " .. id)
  end
  return {id=id, level=technology.level, maximum=maximum, price=technology.research_unit_count,
    enabled=technology.enabled, hidden=prototype.hidden, researched=technology.researched, parked=paid,
    effect_count=#effects, science=names, creator=history.created}
end

local function state_of_material(force, metal, invested, settled)
  local hidden, effects = MODE.narrow == true, not MODE.narrow or metal == ZINC
  local early = row(force, metal, metal.id, {continuation=false, level=invested and 3 or 1,
    enabled=not hidden, hidden=hidden, researched=invested, price=invested and 800 or 200,
    progress=0, effects=effects})
  local level = invested and (settled and 7 or 6) or 4
  local cap_applies = MODE.capped and invested
  local late = row(force, metal, metal.late, {continuation=true, level=level,
    enabled=not hidden and not cap_applies, hidden=hidden, researched=false,
    price=1600 + 200 * (level - 4), progress=invested and not settled and PAID/PRICE or 0, effects=effects})
  local bonus, rewards = 0, {}
  if effects and invested then bonus = settled and .12 or .10 end
  for _, route in ipairs(metal.routes) do
    local recipe = production.route(force, route, bonus)
    check(close(recipe.prototype.maximum_productivity, 3), "recipe ceiling changed on " .. route.recipe)
    rewards[route.recipe] = recipe.productivity_bonus
  end
  return {early=early, late=late, rewards=rewards}
end

local function opposing_tin(force)
  local enabled = MODE.narrow == true
  local early = row(force, TIN, TIN.direct[1], {continuation=false, level=1, enabled=enabled, hidden=not enabled,
    researched=false, price=200, progress=0, effects=enabled})
  local narrow = row(force, TIN, NARROW_TIN_TAIL, {continuation=true, level=4, enabled=enabled, hidden=not enabled,
    researched=false, price=1600, progress=0, effects=enabled, narrow_science=true})
  local direct = check(force.technologies[TIN.direct[2]], "direct Tin tail disappeared")
  local original = prototypes.get_history("technology", TIN.direct[2])
  check(original and original.created == MIR and direct.valid and direct.prototype.hidden
    and not direct.enabled and direct.level == 4 and not direct.researched
    and close(direct.saved_progress or 0, 0) and #(direct.prototype.effects or {}) == 0,
    "paid casting work moved into the direct Bob tail")
  return {early=early, narrow=narrow, direct={id=direct.name, level=direct.level, enabled=direct.enabled}}
end

local function predecessor_facts()
  check(#storage.bills == 4 and #storage.new_casting == 4 and #storage.labs == 100,
    "the completed .67 payment and production witnesses are required")
  local index, previous = 0, {}
  for _, level in ipairs({4, 5}) do
    for _, metal in ipairs(facts.metals) do
      index = index + 1
      local expected = {name=metal.late, level=level, price=1600 + 200 * (level - 4), science=bill_for(metal, true)}
      check(same(storage.bills[index], expected), "prior paid level does not match " .. metal.late)
    end
  end
  for index, batch in ipairs(storage.new_casting) do
    local machine = batch.machine
    check(batch.finished and batch.output == 444 and machine and machine.valid and machine.disabled_by_script
      and machine.energy == 0 and not machine.is_crafting()
      and machine.get_inventory(defines.inventory.crafter_output).is_empty(), "the protected production witness changed")
    previous[index] = {recipe=batch.route.recipe, output=batch.output}
  end
  return previous
end

local function observation(settled)
  check_selection()
  local previous = predecessor_facts()
  local player, companion = game.forces.player, game.forces[FOREIGN]
  local player_queue = queue(player, {MILITARY}, 0)
  local extra
  if companion or storage.foreign_lab then
    check(companion and storage.foreign_lab, "incomplete protected companion witness")
    extra = {queue=queue(companion, {"automation", "landfill"}, .1), materials={}, alternate_tin=opposing_tin(companion)}
    lab_has_no_science(storage.foreign_lab)
    for _, metal in ipairs(facts.metals) do
      extra.materials[metal.name] = state_of_material(companion, metal, false, false)
    end
  end
  for _, lab in ipairs(storage.labs) do lab_has_no_science(lab) end
  local affected = {}
  for _, metal in ipairs(facts.metals) do
    affected[metal.name] = state_of_material(player, metal, true, settled)
  end
  return {phase=MODE.name, actor=VERSION, prior_outputs=previous, player_queue=player_queue,
    companion=extra, affected=affected, alternate_tin=opposing_tin(player)}
end

local function marker(stage, receipt)
  log("[MIR5_NATIVE_FIXTURE] RESULT " .. helpers.table_to_json{
    case=CASE, stage=stage, status="passed", on_load_read_only=stage == "reload", witnesses=receipt,
  })
end

local function save(before, after, payments)
  local receipt = {actor=VERSION, mode=MODE.name, before=before, after=after, payments=payments}
  storage[RECEIPT] = receipt
  marker("initial", receipt)
  game.server_save(SAVE)
end

-- Explicit test-only rearrangement to pay the resumed level. The hold and
-- return checks above observe the inherited queue before any fixture writes.
local function begin_payment(step)
  local force, metal = game.forces.player, facts.metals[step]
  queue(force, {MILITARY}, 0)
  local tail = force.technologies[metal.late]
  check(close(tail.saved_progress, PAID/PRICE), "paid work changed before selecting " .. metal.late)
  force.research_queue = {tail, force.technologies[MILITARY]}
  queue(force, {metal.late, MILITARY}, PAID/PRICE)
  local packs = bill_for(metal, true)
  local remainder, count = PRICE - PAID, #storage.labs
  local each = math.floor(remainder / count)
  for index, lab in ipairs(storage.labs) do
    lab_has_no_science(lab)
    local amount = each + (index <= remainder % count and 1 or 0)
    local input = lab.get_inventory(defines.inventory.lab_input)
    for _, pack in ipairs(packs) do
      check(input.insert{name=pack, count=amount} == amount, "could not feed the verified unpaid balance")
    end
    lab.disabled_by_script, lab.energy = false, 1000000000
  end
  paying.step, paying.done = step, false
end

script.on_init(function() error("continuation switch requires its protected predecessor") end)
script.on_load(function() cold = true end)
script.on_configuration_changed(function(event)
  check_selection()
  check_event(event)
  pending, cold = true, false
end)

script.on_event(defines.events.on_research_finished, function(event)
  local research = event.research
  if research.force ~= game.forces.player then return end
  if research.name ~= TIN.late and research.name ~= ZINC.late then return end
  check(paying and not paying.done and event.by_script == false and research.name == facts.metals[paying.step].late,
    "unexpected or scripted continuation completion")
  for _, lab in ipairs(storage.labs) do lab.disabled_by_script, lab.energy = true, 0 end
  paying.done = true
end)

script.on_event(defines.events.on_tick, function()
  if pending then
    local before = observation(false)
    pending = false
    if MODE.settle then
      paying = {before=before, payments={}, deadline=game.tick + 150000}
      begin_payment(1)
    else
      save(nil, before, nil)
    end
  elseif paying then
    check(game.tick < paying.deadline, "timed out paying the remaining native science")
    if not paying.done then
      for _, lab in ipairs(storage.labs) do lab.energy = 1000000000 end
      return
    end
    local metal = facts.metals[paying.step]
    for _, lab in ipairs(storage.labs) do lab_has_no_science(lab) end
    state_of_material(game.forces.player, metal, true, true)
    queue(game.forces.player, {MILITARY}, 0)
    paying.payments[#paying.payments + 1] = {name=metal.late, level=6, price=PRICE,
      initial_paid=PAID, additional=PRICE-PAID, science=bill_for(metal, true)}
    if paying.step == 1 then
      begin_payment(2)
    else
      local before, payments = paying.before, paying.payments
      paying = nil
      save(before, observation(true), payments)
    end
  elseif cold then
    local prior = storage[RECEIPT]
    check(prior and prior.actor == VERSION and same(observation(MODE.settle == true), prior.after),
      "cold continuation observation differs from the saved result")
    marker("reload", prior)
    cold = false
  end
end)
