-- Native ordinary-lab witness for finite-provider continuation admission.
-- Each selected provider is paid first, then its admitted MIR tail completes
-- two real levels. The controller has no queue/recovery authority.
local KEY = "mir_native_continuation_families"
local FIXTURE = "mir-fixture-native-continuation-families"
local MIR = "more-infinite-research"
local FRESH_ACTOR, PROVIDER_INSTALL_ACTOR = "0.1.2", "0.1.3"
local CASE = script.active_mods[FIXTURE] == PROVIDER_INSTALL_ACTOR
  and "native-continuation-provider-install" or "native-continuation-families"
local loaded, reported = false, false
local administrative_grants = {}

local function fail(message) error("[mir-native-continuation-families] " .. message) end
local function check(value, message) if not value then fail(message) end return value end
local function close(left, right) return type(left) == "number" and type(right) == "number" and math.abs(left-right) < .000001 end
local function state_table() return rawget(_G, "storage") or global end
local function state() return state_table()[KEY] end
local function set_state(value) state_table()[KEY] = value end
local function technology(force, name) return check(force.technologies[name], "missing technology " .. name) end

local function target_id()
  local base = check(script.active_mods.base, "Base is absent")
  if base:match("^1[.]0[.]") then return "f100" end
  if base:match("^1[.]1[.]") then return "f110" end
  if base:match("^2[.]0[.]") then return "f200" end
  if base:match("^2[.]1[.]") then return "f210" end
  fail("unsupported Base " .. base)
end

local function rows(target)
  if script.active_mods.factorioplus ~= nil then
    -- The authentic-provider arm adds only the fixture lab. It pays the
    -- upstream row itself and cannot conceal its terms with a synthetic row.
    return {{family="weapon-shooting-speed", provider="weapon-shooting-speed-7",
      mir="weapon-shooting-speed-8", level=8, probe="weapon", owner="factorio-plus"}}
  end
  local laser = target == "f100" and "laser-turret-speed" or "laser-shooting-speed"
  return {
    {family="braking-force", provider="braking-force-8", mir="braking-force-9", level=9, probe="braking"},
    {family="inserter-capacity-bonus", provider="inserter-capacity-bonus-8", mir="inserter-capacity-bonus-9", level=9, probe="inserter"},
    {family="laser-shooting-speed", provider=laser .. "-8", mir=laser .. "-9", level=9, probe="laser"},
    {family="research-speed", provider="research-speed-7", mir="research-speed-8", level=8, probe="research"},
    {family="worker-robots-storage", provider="worker-robots-storage-4", mir="worker-robots-storage-5", level=5, probe="storage"},
    {family="weapon-shooting-speed", provider="weapon-shooting-speed-7", mir="weapon-shooting-speed-8", level=8, probe="weapon"},
  }
end

local function prerequisite_technology(force, value)
  if type(value) == "string" then return technology(force, value) end
  return value
end

-- The fixture sees only direct prerequisites carried by the research it is
-- about to pay. It never recursively researches a Base graph.
local function unlock_direct(force, value, retained)
  for _, raw in pairs(value.prerequisites or {}) do
    local prerequisite = prerequisite_technology(force, raw)
    if prerequisite.name ~= retained then
      prerequisite.enabled = true
      if not prerequisite.researched then
        -- Native engines may emit by_script completion callbacks for these
        -- explicitly named prerequisites. They are not paid test subjects.
        administrative_grants[prerequisite.name] = true
        prerequisite.researched = true
      end
    end
  end
end

local function technology_effects(value)
  -- 1.0/1.1 expose LuaTechnology effects; current engines expose the
  -- immutable prototype. Keep the old API branch explicit.
  if value.prototype and value.prototype.effects then return value.prototype.effects end
  return check(value.effects, "old-engine technology effects are absent " .. value.name)
end

local function effect_key(effect)
  return effect.type .. "/" .. (effect.ammo_category or "")
end

local function exact_effect_vector(value, expected, label)
  local actual = technology_effects(value)
  check(#actual == #expected, label .. " native effect count differs")
  local observed = {}
  for _, effect in ipairs(actual) do
    local key = effect_key(effect)
    check(not observed[key], label .. " repeated effect " .. key)
    observed[key] = effect.modifier
  end
  for _, effect in ipairs(expected) do
    local key = effect_key(effect)
    check(close(observed[key], effect.modifier), label .. " native effect vector differs " .. key)
  end
end

local FACTORIO_PLUS_WEAPON_VECTORS = {
  ["0.1.1"]={"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet"},
  ["0.2.99"]={"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "sniper-shell"},
  ["2.7.7"]={"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "sniper-shell"},
  ["2.9.5"]={"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "sniper-shell"},
  ["2.12.6"]={"bullet", "shotgun-shell", "cannon-shell", "rocket", "beltfed-bullet", "box-ammo", "sniper-shell"},
}

local function weapon_vector(categories)
  local out = {}
  for _, category in ipairs(categories) do
    out[#out + 1] = {type="gun-speed", ammo_category=category, modifier=.1}
  end
  return out
end

local SYNTHETIC_WEAPON = {"bullet", "shotgun-shell", "cannon-shell", "rocket"}
local function current_target(target) return target == "f200" or target == "f210" end

-- These vectors are literals for this fixture. They intentionally do not
-- inspect a generated technology: the provider has to match its declared
-- vector and the generated successor has to match the target's independent
-- contract. Both selected constructors apply the existing dedicated
-- cannon/rocket overlap; foreign effects must still remain intact.
local function expected_provider_effects(row, target)
  if script.active_mods.factorioplus ~= nil then
    local categories = check(FACTORIO_PLUS_WEAPON_VECTORS[script.active_mods.factorioplus],
      "unqualified Factorio+ weapon vector " .. script.active_mods.factorioplus)
    return weapon_vector(categories)
  end
  if row.probe == "braking" then return {{type="train-braking-force-bonus", modifier=.15}} end
  if row.probe == "inserter" then
    if target == "f100" or target == "f110" then
      return {{type="inserter-stack-size-bonus", modifier=2}, {type="stack-inserter-capacity-bonus", modifier=4}}
    end
    return {{type="inserter-stack-size-bonus", modifier=2}, {type="bulk-inserter-capacity-bonus", modifier=4}}
  end
  if row.probe == "laser" then
    return {{type="gun-speed", ammo_category=target == "f100" and "laser-turret" or "laser", modifier=.5}}
  end
  if row.probe == "research" then return {{type="laboratory-speed", modifier=.4}} end
  if row.probe == "storage" then return {{type="worker-robot-storage", modifier=1}} end
  if row.probe == "weapon" then return weapon_vector(SYNTHETIC_WEAPON) end
  fail("unknown native effect probe " .. tostring(row.probe))
end

local function expected_mir_effects(row, target)
  if script.active_mods.factorioplus ~= nil then
    local provider = expected_provider_effects(row, target)
    local retained = {}
    for _, effect in ipairs(provider) do
      if effect.ammo_category ~= "cannon-shell" and effect.ammo_category ~= "rocket" then
        retained[#retained + 1] = effect
      end
    end
    return retained
  end
  if row.probe == "research" then
    -- All adaptive constructors preserve the admitted terminal's 40% native
    -- vector at the existing default 60%-anchor setting.
    return {{type="laboratory-speed", modifier=.4}}
  end
  if row.probe == "weapon" then
    return weapon_vector({"bullet", "shotgun-shell"})
  end
  return expected_provider_effects(row, target)
end

-- Independent native integer prices. Synthetic rows use the real configured
-- base8/growth1/linear8/time1 (see settings-updates); the authentic provider
-- retains the default 1025.15625 coefficient and 1.5 growth, with native
-- research_unit_count exposed as its integral price.
local MIR_PRICES = {synthetic={8, 16}, authentic={1025, 1537}}

local function expected_price(row, role)
  if role == "foreign" then return script.active_mods.factorioplus ~= nil and 800 or 4 end
  local prices = script.active_mods.factorioplus and MIR_PRICES.authentic or MIR_PRICES.synthetic
  if role == "mir-first" then return prices[1] end
  if role == "mir-second" then return prices[2] end
  fail("unknown payment role " .. tostring(role))
end

local function effect_value(force, effect)
  if effect.type == "train-braking-force-bonus" then return force.train_braking_force_bonus end
  if effect.type == "inserter-stack-size-bonus" then return force.inserter_stack_size_bonus end
  if effect.type == "stack-inserter-capacity-bonus" then return force.stack_inserter_capacity_bonus end
  if effect.type == "bulk-inserter-capacity-bonus" then return force.bulk_inserter_capacity_bonus end
  if effect.type == "laboratory-speed" then return force.laboratory_speed_modifier end
  if effect.type == "worker-robot-storage" then return force.worker_robots_storage_bonus end
  if effect.type == "gun-speed" then return force.get_gun_speed_modifier(effect.ammo_category) end
  fail("unmeasurable native effect " .. tostring(effect.type))
end

local function earned_effect_vector(force, expected, multiplier, label)
  for index, effect in ipairs(expected.effects) do
    check(close(effect_value(force, effect), expected.before[index] + multiplier * effect.modifier),
      label .. " earned native effect differs " .. effect_key(effect))
  end
end

local function science_inputs(value)
  local inputs, seen = {}, {}
  for _, ingredient in pairs(value.research_unit_ingredients or {}) do
    local name, amount = ingredient.name or ingredient[1], ingredient.amount or ingredient[2]
    check(type(name) == "string" and name ~= "" and type(amount) == "number" and amount > 0,
      "research ingredient is invalid for " .. value.name)
    check(not seen[name], "research repeats ingredient " .. name)
    inputs[#inputs + 1], seen[name] = {name=name, amount=amount}, true
  end
  check(#inputs > 0, "research has no lab ingredients " .. value.name)
  return inputs
end

local function start(force, value)
  value.enabled = true
  check(not value.researched, "fixture target was pre-researched " .. value.name)
  local queued
  if type(force.add_research) == "function" then queued = force.add_research(value)
  else force.current_research = value.name; queued = force.current_research ~= nil end
  check(queued and force.current_research ~= nil, "could not start ordinary lab research " .. value.name)
end

local function begin_payment(value, role, research, expected_price)
  local inventory = check(value.lab.get_inventory(defines.inventory.lab_input), "lab input inventory is absent")
  inventory.clear()
  local price = research.research_unit_count
  check(type(price) == "number" and price > 0 and price == math.floor(price), "research price is invalid " .. research.name)
  check(price == expected_price, "research price differs " .. research.name .. ": expected " .. expected_price .. ", got " .. price)
  value.payment = {role=role, name=research.name, price=price, expected_price=expected_price,
    inputs=science_inputs(research), supplied={}}
  for _, input in ipairs(value.payment.inputs) do value.payment.supplied[input.name] = 0 end
  start(game.forces.player, research)
end

local function observe_effects(force, effects)
  local before = {}
  for index, effect in ipairs(effects) do
    check(type(effect.modifier) == "number" and effect.modifier > 0, "invalid native effect " .. effect_key(effect))
    before[index] = effect_value(force, effect)
  end
  return {effects=effects, before=before}
end

local function feed(value)
  local inventory = check(value.lab.get_inventory(defines.inventory.lab_input), "lab input inventory is absent")
  for _, input in ipairs(value.payment.inputs) do
    local remaining = value.payment.price * input.amount - value.payment.supplied[input.name]
    if remaining > 0 and inventory.get_item_count(input.name) < 64 then
      -- Older engines can spend another fraction in the finishing lab tick.
      -- Supply at most the exposed payable integer price, and observe that
      -- actual completion consumes precisely that bank rather than an
      -- accidental surplus from the accelerated fixture.
      local accepted = inventory.insert{name=input.name, count=math.min(remaining, 256)}
      check(type(accepted) == "number" and accepted > 0, "ordinary lab rejected " .. input.name)
      value.payment.supplied[input.name] = value.payment.supplied[input.name] + accepted
    end
  end
  value.lab.energy = 1000000000
end

local function remaining_science(input, value, inventory, supplied, expected)
  if value.target == "f210" then
    local item = check(prototypes.item[input.name], "current-engine science prototype is absent " .. input.name)
    local stored = value.lab.get_stored_durability(input.name)
    local durability = stored and stored.durability or 0
    check(type(durability) == "number" and type(item.science_capacity) == "number" and item.science_capacity > 0,
      "current-engine science durability is unavailable " .. input.name)
    local count = inventory.get_item_count(input.name)
    local excludes_stored = count + durability / item.science_capacity
    if close(supplied - excludes_stored, expected) then return excludes_stored, "count-excludes-stored" end
    local includes_stored = count - (stored and 1 or 0) + durability / item.science_capacity
    if close(supplied - includes_stored, expected) then return includes_stored, "count-includes-stored" end
    fail("current-engine science representation differs " .. input.name)
  end
  local units = 0
  for index = 1, #inventory do
    local stack = inventory[index]
    if stack.valid_for_read and stack.name == input.name then
      local maximum = 1
      if value.target == "f200" then
        local item = check(prototypes.item[input.name], "F200 science prototype is absent " .. input.name)
        maximum = check(item.get_durability and item.get_durability(stack.quality), "F200 science durability is absent " .. input.name)
      end
      check(type(stack.durability) == "number" and stack.durability > 0 and stack.durability <= maximum,
        "legacy science durability differs " .. input.name)
      units = units + stack.count - 1 + stack.durability / maximum
    end
  end
  check(close(supplied - units, expected), "legacy science representation differs " .. input.name
    .. " supplied=" .. supplied .. " remaining=" .. units .. " expected=" .. expected)
  return units, "tool-stack"
end

local function settle_payment(value)
  local inventory = check(value.lab.get_inventory(defines.inventory.lab_input), "lab input inventory is absent")
  local payment, science = value.payment, {}
  for _, input in ipairs(payment.inputs) do
    local expected = payment.price * input.amount
    local remaining, representation = remaining_science(input, value, inventory, payment.supplied[input.name], expected)
    local spent = payment.supplied[input.name] - remaining
    check(close(spent, expected), "ordinary lab science payment differs " .. payment.name .. "/" .. input.name)
    science[#science + 1] = {name=input.name, consumed=spent, representation=representation}
    value.science_payment_checks = value.science_payment_checks + 1
    value.science_representation = representation
  end
  value.unit_price_checks = value.unit_price_checks + 1
  value.payments[#value.payments + 1] = {name=payment.name, price=payment.price,
    expected_price=payment.expected_price, role=payment.role, science=science}
  value.payment = nil
end

local function current_queue_empty(force)
  if force.current_research ~= nil then return false end
  for _ in pairs(force.research_queue or {}) do return false end
  return true
end

local function assert_saved(value, stage)
  local force = game.forces.player
  check(current_queue_empty(force), stage .. " retained a research queue")
  for _, row in ipairs(value.rows) do
    local provider, mir = technology(force, row.provider), technology(force, row.mir)
    check(provider.researched and provider.enabled ~= false, stage .. " lost paid foreign provider " .. row.provider)
    check(provider.research_unit_count == expected_price(row, "foreign"),
      stage .. " changed paid foreign price " .. row.provider)
    exact_effect_vector(provider, expected_provider_effects(row, value.target),
      stage .. " changed paid foreign effects " .. row.provider)
    check(mir.level == row.level + 2 and not mir.researched and mir.enabled ~= false,
      stage .. " changed admitted MIR level or flags " .. row.mir)
    local expected = check(value.expected[row.mir], stage .. " lacks stored expected effect " .. row.mir)
    exact_effect_vector(mir, expected.effects, stage .. " changed declared effect " .. row.mir)
    earned_effect_vector(force, expected, 2, stage .. " changed " .. row.mir)
  end
  check(#value.payments == value.foreign_completions + value.mir_completions,
    stage .. " lost recorded ordinary payments")
end

-- The 0.1.3 provider-install source intentionally has no MIR prototype yet.
-- Record and recheck the earned Factorio+ stage in the same actor state before
-- the successor path is allowed to start its first MIR lab payment.
local function assert_provider_source(value, stage)
  local force, row = game.forces.player, check(value.rows[1], "source lacks provider row")
  local provider = technology(force, row.provider)
  check(current_queue_empty(force), stage .. " retained a research queue")
  check(provider.researched and provider.enabled ~= false, stage .. " lost paid foreign provider " .. row.provider)
  check(provider.research_unit_count == expected_price(row, "foreign"),
    stage .. " changed paid foreign price " .. row.provider)
  exact_effect_vector(provider, expected_provider_effects(row, value.target),
    stage .. " changed paid foreign effects " .. row.provider)
  check(value.foreign_completions == 1 and value.mir_completions == 0 and #value.payments == 1,
    stage .. " changed paid foreign research record")
  local payment = value.payments[1]
  check(payment.role == "foreign" and payment.name == row.provider and payment.price == expected_price(row, "foreign"),
    stage .. " changed recorded foreign payment")
  earned_effect_vector(force, value.provider_expected, 1, stage .. " changed paid foreign effects")
end

local function native_effect_deltas_json(value)
  local rows = {}
  for _, row in ipairs(value.rows) do
    local expected = check(value.expected[row.mir], "missing stored native vector " .. row.mir)
    local effects = {}
    for index, effect in ipairs(expected.effects) do
      effects[#effects + 1] = "{\"type\":\"" .. effect.type .. "\",\"category\":"
        .. (effect.ammo_category and ("\"" .. effect.ammo_category .. "\"") or "null")
        .. ",\"per_level\":" .. tostring(effect.modifier)
        .. ",\"before\":" .. tostring(expected.before[index])
        .. ",\"after\":" .. tostring(effect_value(game.forces.player, effect)) .. "}"
    end
    rows[#rows + 1] = "\"" .. row.mir .. "\":[" .. table.concat(effects, ",") .. "]"
  end
  return "{" .. table.concat(rows, ",") .. "}"
end

local function source_effect_deltas_json(value)
  local row, expected = check(value.rows[1], "source lacks row"), check(value.provider_expected, "source lacks effects")
  local effects = {}
  for index, effect in ipairs(expected.effects) do
    effects[#effects + 1] = "{\"type\":\"" .. effect.type .. "\",\"category\":"
      .. (effect.ammo_category and ("\"" .. effect.ammo_category .. "\"") or "null")
      .. ",\"per_level\":" .. tostring(effect.modifier)
      .. ",\"before\":" .. tostring(expected.before[index])
      .. ",\"after\":" .. tostring(effect_value(game.forces.player, effect)) .. "}"
  end
  return "{\"" .. row.provider .. "\":[" .. table.concat(effects, ",") .. "]}"
end

local function payments_json(value)
  local payments = {}
  for _, payment in ipairs(value.payments) do
    local science = {}
    for _, input in ipairs(payment.science) do
      science[#science + 1] = "{\"name\":\"" .. input.name .. "\",\"consumed\":" .. tostring(input.consumed)
        .. ",\"representation\":\"" .. input.representation .. "\"}"
    end
    payments[#payments + 1] = "{\"name\":\"" .. payment.name .. "\",\"role\":\"" .. payment.role
      .. "\",\"price\":" .. tostring(payment.price) .. ",\"expected_price\":" .. tostring(payment.expected_price)
      .. ",\"science\":[" .. table.concat(science, ",") .. "]}"
  end
  return "[" .. table.concat(payments, ",") .. "]"
end

local function result(stage, value)
  log("[MIR5_NATIVE_FIXTURE] RESULT {"
    .. "\"case\":\"" .. CASE .. "\","
    .. "\"stage\":\"" .. stage .. "\","
    .. "\"status\":\"passed\","
    .. "\"target\":\"" .. value.target .. "\","
    .. "\"provider_install_stage\":\"" .. (value.install_stage or "fresh") .. "\","
    .. "\"source_provider_retained\":" .. tostring(value.source_provider_retained == true) .. ","
    .. "\"foreign_lab_completions\":" .. tostring(value.foreign_completions) .. ","
    .. "\"mir_lab_completions\":" .. tostring(value.mir_completions) .. ","
    .. "\"unit_price_checks\":" .. tostring(value.unit_price_checks) .. ","
    .. "\"science_payment_checks\":" .. tostring(value.science_payment_checks) .. ","
    .. "\"queue_empty\":true,"
    .. "\"force_rows_verified\":" .. tostring(#value.rows) .. ","
    .. "\"science_representation\":\"" .. value.science_representation .. "\","
    .. "\"native_effect_deltas\":"
    .. (value.install_stage == "source" and source_effect_deltas_json(value) or native_effect_deltas_json(value)) .. ","
    .. "\"paid_research\":" .. payments_json(value) .. ","
    .. "\"two_cold_reload_witness\":" .. tostring(stage == "reload") .. ","
    .. "\"on_load_read_only\":" .. tostring(stage == "reload") .. "}")
end

local function finish_source(value)
  check(value.index == 1, "provider-install source completed out of order")
  value.lab.energy = 0
  value.phase = "source-saved"
  assert_provider_source(value, "initial")
  result("initial", value)
  check(game.is_multiplayer(), "native fixture requires the runner server")
  game.server_save("mir5-native-complete")
  loaded, reported = false, true
end

local function finish(value)
  check(value.index == #value.rows + 1, "fixture completed out of order")
  value.lab.energy = 0
  value.phase = "saved"
  assert_saved(value, "initial")
  result("initial", value)
  check(game.is_multiplayer(), "native fixture requires the runner server")
  game.server_save("mir5-native-complete")
  loaded, reported = false, true
end

local function begin_current(value)
  local row, force = value.rows[value.index], game.forces.player
  value.current = row
  local provider = technology(force, row.provider)
  check(provider.level == tonumber(row.provider:match("(%d+)$")), "foreign finite provider level differs " .. row.provider)
  exact_effect_vector(provider, expected_provider_effects(row, value.target), "foreign provider " .. row.provider)
  if value.install_stage ~= "source" then
    local mir = technology(force, row.mir)
    check(mir.level == row.level and not mir.researched, "MIR successor identity differs " .. row.mir)
  end
  unlock_direct(force, provider)
  value.provider_expected = observe_effects(force, expected_provider_effects(row, value.target))
  value.phase = "foreign"
  begin_payment(value, "foreign", provider, expected_price(row, "foreign"))
end

local function begin_mir(value)
  local row, force = value.current, game.forces.player
  local provider, mir = technology(force, row.provider), technology(force, row.mir)
  unlock_direct(force, mir, row.provider)
  check(provider.researched, "paid foreign provider was not retained " .. row.provider)
  local effects = expected_mir_effects(row, value.target)
  check(#effects > 0, "MIR successor has no retained native effect vector " .. row.mir)
  exact_effect_vector(mir, effects, "MIR successor " .. row.mir)
  value.expected[row.mir] = observe_effects(force, effects)
  value.phase = "mir-first"
  begin_payment(value, "mir-first", mir, expected_price(row, "mir-first"))
end

local function initialize()
  local actor = script.active_mods[FIXTURE]
  check(actor == FRESH_ACTOR or actor == PROVIDER_INSTALL_ACTOR, "fixture actor differs")
  check(not (actor == PROVIDER_INSTALL_ACTOR and script.active_mods[MIR] ~= nil),
    "provider-install successor must use its earned source save")
  check(actor == PROVIDER_INSTALL_ACTOR or script.active_mods[MIR] ~= nil, "fixture or MIR is absent")
  check(actor ~= PROVIDER_INSTALL_ACTOR or script.active_mods.factorioplus ~= nil,
    "provider-install source requires Factorio+")
  local target = target_id()
  if not script.active_mods.factorioplus then
    for _, row in ipairs(rows(target)) do
      for name, wanted in pairs{["cost-base"]=8, ["cost-growth"]=1,
          ["cost-linear-increment"]=8, ["research-time"]=1} do
        local selected = check(settings.startup["mir-" .. name .. "-" .. row.family], "missing synthetic setting")
        check(selected.value == wanted, "synthetic native price setting differs " .. row.family)
      end
    end
  end
  local surface, force = game.surfaces[1], game.forces.player
  local lab = check(surface.create_entity{name="mir-native-continuation-families-lab", position={0, 0}, force=force}, "could not create ordinary lab")
  set_state({target=target, rows=rows(target), index=1, phase="new", lab=lab, expected={}, payments={},
    install_stage=actor == PROVIDER_INSTALL_ACTOR and "source" or nil,
    foreign_completions=0, mir_completions=0, unit_price_checks=0, science_payment_checks=0,
    science_representation=target == "f210" and "count-excludes-stored" or "tool-stack", deadline=game.tick+108000})
  begin_current(state())
end

script.on_init(initialize)
script.on_load(function() loaded, reported = true, false end)

script.on_configuration_changed(function()
  local value = state()
  if value == nil or value.install_stage ~= "source" or script.active_mods[MIR] == nil then return end
  check(script.active_mods[FIXTURE] == PROVIDER_INSTALL_ACTOR and value.phase == "source-saved",
    "provider-install successor source state differs")
  assert_provider_source(value, "successor")
  local row = check(value.rows[1], "provider-install successor lacks row")
  local mir = technology(game.forces.player, row.mir)
  check(mir.level == row.level and not mir.researched and mir.enabled ~= false,
    "provider-install successor MIR identity differs " .. row.mir)
  value.install_stage, value.source_provider_retained = "successor", true
  value.current = row
  begin_mir(value)
end)

script.on_event(defines.events.on_research_finished, function(event)
  local value = state()
  if value == nil or event.research == nil or event.research.force ~= game.forces.player then return end
  local row = value.current
  local expected = value.phase == "foreign" and row.provider or row.mir
  if event.research.name ~= expected then
    check(administrative_grants[event.research.name] and event.by_script ~= false,
      "unexpected non-target completion " .. event.research.name)
    administrative_grants[event.research.name] = nil
    return
  end
  check((not current_target(value.target) and event.by_script ~= true) or event.by_script == false,
    "research did not complete in an ordinary lab")
  check(event.research.name == expected and (value.phase == "foreign" or value.phase == "mir-first"
    or value.phase == "mir-second"), "unexpected ordinary completion " .. event.research.name)
  -- Observe completed native state on the next tick, after Factorio has
  -- settled the queue, bonus and final science debit; never clear/requeue
  -- an inventory from inside its completion callback.
  value.phase = value.phase .. "-settled"
end)

local function settle(value)
  local row, force = value.current, game.forces.player
  check(current_queue_empty(force), "native queue did not settle")
  if value.phase == "foreign-settled" then
    check(technology(force, row.provider).researched, "foreign research did not complete")
    earned_effect_vector(force, value.provider_expected, 1, "foreign " .. row.provider)
    settle_payment(value); value.foreign_completions = value.foreign_completions + 1
    if value.install_stage == "source" then finish_source(value) else begin_mir(value) end
  elseif value.phase == "mir-first-settled" then
    local current = technology(game.forces.player, row.mir)
    local expected = value.expected[row.mir]
    check(current.level == row.level + 1,
      "first MIR level differs " .. row.mir)
    earned_effect_vector(game.forces.player, expected, 1, "first " .. row.mir)
    settle_payment(value); value.mir_completions = value.mir_completions + 1
    value.phase = "mir-second"; begin_payment(value, "mir-second", current, expected_price(row, "mir-second"))
  elseif value.phase == "mir-second-settled" then
    local current, expected = technology(game.forces.player, row.mir), value.expected[row.mir]
    check(current.level == row.level + 2 and not current.researched,
      "second MIR level differs " .. row.mir)
    earned_effect_vector(game.forces.player, expected, 2, "second " .. row.mir)
    settle_payment(value); value.mir_completions = value.mir_completions + 1; value.index = value.index + 1
    if value.index > #value.rows then finish(value) else begin_current(value) end
  else fail("unexpected research completion phase " .. tostring(value.phase)) end
end

script.on_event(defines.events.on_tick, function()
  local value = state()
  if value == nil then return end
  if value.phase == "source-saved" then
    if loaded and not reported then assert_provider_source(value, "cold"); result("reload", value); reported = true end
    return
  end
  if value.phase == "saved" then
    if loaded and not reported then assert_saved(value, "cold"); result("reload", value); reported = true end
    return
  end
  check(game.tick <= value.deadline, "ordinary laboratory deadline")
  if value.phase:match("%-settled$") then settle(value); return end
  feed(value)
end)
