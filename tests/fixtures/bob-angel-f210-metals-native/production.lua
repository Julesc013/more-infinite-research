local facts = require("facts")
local M = {}
local POWER, EPS = 1000000000, 0.0001

local function close(left, right)
  return type(left) == "number" and math.abs(left - right) <= EPS
end

function M.route(force, route, reward)
  local recipe = assert(force.recipes[route.recipe], "missing real casting route: " .. route.recipe)
  local prototype = recipe.prototype
  local ingredient, product = prototype.ingredients[1], prototype.products[1]
  assert(recipe.enabled and prototype.energy == route.energy and #prototype.ingredients == 1
    and ingredient.type == route.kind and ingredient.name == route.ingredient and ingredient.amount == route.quantity
    and #prototype.products == 1 and product.type == "item" and product.name == route.product and product.amount == 4
    and (product.probability == nil or product.probability == 1)
    and (product.ignored_by_productivity or 0) == 0 and prototype.maximum_productivity >= facts.effect,
    "native casting recipe terms differ: " .. route.recipe)
  assert(close(recipe.productivity_bonus, reward), "native recipe bonus differs: " .. route.recipe)
  return recipe
end

local function inventories(machine)
  local modules = machine.get_inventory(defines.inventory.crafter_modules)
  assert((not modules or modules.is_empty()) and close(machine.productivity_bonus, 0)
    and machine.quality.name == "normal", "physical witness requires a normal module-free machine")
  local input = machine.get_inventory(defines.inventory.crafter_input)
  local output = machine.get_inventory(defines.inventory.crafter_output)
  assert(input and output, "missing native crafting inventories")
  return input, output
end

local function input_amount(row, input)
  if row.route.kind == "fluid" then return row.machine.get_fluid_count(row.route.ingredient) end
  return input.get_item_count(row.route.ingredient)
end

function M.begin(force, surface, y, reward)
  local rows = {}
  for _, metal in ipairs(facts.metals) do
    for _, route in ipairs(metal.routes) do
      M.route(force, route, reward)
      local machine = assert(surface.create_entity{name=route.machine, position={(#rows + 1) * 8, y}, force=force},
        "could not place real casting or rolling machine")
      assert(machine.prototype.crafting_categories[route.category], "machine cannot craft the known category")
      machine.set_recipe(route.recipe)
      assert(machine.get_recipe() and machine.get_recipe().name == route.recipe, "real machine refused the route")
      local input, output = inventories(machine)
      local row = {machine=machine, route=route, reward=reward, inserted=0, output=0}
      assert(input.is_empty() and output.is_empty() and close(input_amount(row, input), 0)
        and close(machine.crafting_progress, 0) and close(machine.bonus_progress, 0), "machine did not start empty")
      rows[#rows + 1] = row
    end
  end
  return rows
end

local function output_target(row)
  return 4 * (facts.crafts + math.floor(facts.crafts * row.reward))
end

local function final_observation(row)
  local machine, route = row.machine, row.route
  local input, output = inventories(machine)
  local base = facts.crafts * 4
  -- Use a nonintegral theoretical bonus count. Both actual payouts and the
  -- residual bar are required to explain all 101 unchanged native cycles.
  local crafts = math.floor(facts.crafts * row.reward)
  local progress = facts.crafts * row.reward - crafts
  assert(machine.valid and machine.get_recipe().name == route.recipe and input.is_empty() and output.is_empty()
    and close(input_amount(row, input), 0) and close(machine.crafting_progress, 0) and not machine.is_crafting()
    and close(machine.bonus_progress, progress) and row.inserted == facts.crafts * route.quantity
    and row.output == output_target(row), "physical output, inputs or bonus residue differs: " .. route.recipe
      .. " output=" .. row.output .. " progress=" .. machine.bonus_progress)
  return {recipe=route.recipe, machine=machine.name, input=row.inserted, output=row.output, base_output=base,
    bonus_crafts=crafts, progress=machine.bonus_progress, entity_bonus=machine.productivity_bonus}
end

function M.tick(rows)
  local complete = true
  for _, row in ipairs(rows) do
    if not row.finished then
      local machine, route = row.machine, row.route
      local input, output = inventories(machine)
      local remaining = facts.crafts * route.quantity - row.inserted
      machine.energy = POWER
      if remaining > 0 then
        local inserted
        if route.kind == "fluid" then
          local amount = math.min(remaining, route.quantity)
          -- A complete recipe unit at a time keeps the fixture's transfer
          -- integral and leaves the real fluid box in control of acceptance.
          inserted = 0
          if input_amount(row, input) < route.quantity then
            inserted = machine.insert_fluid{name=route.ingredient, amount=amount}
            assert(close(inserted, amount), "real caster refused a complete fluid input")
          end
        else
          inserted = input.insert{name=route.ingredient, count=remaining}
        end
        assert(inserted >= 0 and inserted <= remaining, "wrong casting input admission")
        row.inserted = row.inserted + inserted
      end
      local count = output.get_item_count(route.product)
      if count > 0 then
        assert(output.remove{name=route.product, count=count} == count, "could not observe native output")
      end
      row.output = row.output + count
      assert(row.output <= output_target(row), "unexpected excess native output: " .. route.recipe .. " count=" .. row.output)
      -- On the tick the final input is taken, crafting_progress is still
      -- zero and the output is unchanged. Wait for the craft and full bill.
      if row.output == output_target(row) and row.inserted == facts.crafts * route.quantity
        and close(input_amount(row, input), 0) and close(machine.crafting_progress, 0)
        and not machine.is_crafting() then
        final_observation(row)
        row.finished = true
        machine.disabled_by_script = true
        machine.energy = 0
      end
    end
    if not row.finished then complete = false end
  end
  return complete
end

function M.describe(rows)
  local results = {}
  for _, row in ipairs(rows or {}) do
    local machine = row.machine
    local input, output = inventories(machine)
    results[#results + 1] = {recipe=row.route.recipe, inserted=row.inserted, input_left=input_amount(row, input),
      output=row.output, uncollected=output.get_item_count(row.route.product), expected=output_target(row),
      crafting=machine.is_crafting(), progress=machine.crafting_progress, bonus_progress=machine.bonus_progress,
      finished=not not row.finished, machine_status=machine.status}
  end
  return results
end

function M.observe(rows)
  assert(#rows == 4, "wrong physical route coverage")
  local observed = {}
  for _, row in ipairs(rows) do
    assert(row.finished and row.machine.disabled_by_script and row.machine.energy == 0,
      "casting observation needs a stopped completed batch")
    observed[#observed + 1] = final_observation(row)
  end
  return observed
end

return M
