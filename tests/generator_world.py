"""Explicit data-stage Lua worlds; assertions and frozen expectations stay with tests."""
import json
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# Independent ordinary provider models. Their effects and economics are
# synthetic inputs; they are not captures of actual provider archives.
FAMILIES = {
    "braking-force": (8, 650, 550, 60, [{"type": "train-braking-force-bonus", "modifier": .15}]),
    "inserter-capacity-bonus": (8, 600, 400, 30, [
        {"type": "inserter-stack-size-bonus", "modifier": 1},
        {"type": "bulk-inserter-capacity-bonus", "modifier": 2},
    ]),
    "laser-shooting-speed": (8, 450, 350, 60, [{"type": "gun-speed", "ammo_category": "laser", "modifier": .5}]),
    "research-speed": (7, 500, 500, 30, [{"type": "laboratory-speed", "modifier": .4}]),
    "weapon-shooting-speed": (7, 600, 500, 60, [
        {"type": "gun-speed", "ammo_category": "bullet", "modifier": .1},
        {"type": "gun-speed", "ammo_category": "shotgun-shell", "modifier": .1},
    ]),
    "worker-robots-storage": (4, 450, 300, 60, [{"type": "worker-robot-storage", "modifier": 2}]),
}


def native_chain_rows(family, target):
    start, last, previous, time, effects = FAMILIES[family]
    prefix = family
    effects = deepcopy(effects)
    if family == "laser-shooting-speed" and target == "f100":
        prefix = "laser-turret-speed"
        effects[0]["ammo_category"] = "laser-turret"
    if family == "inserter-capacity-bonus" and target in {"f100", "f110"}:
        effects[1]["type"] = "stack-inserter-capacity-bonus"
    rows = {}
    for level in range(1, start):
        name = f"{prefix}-{level}"
        count = last if level == start - 1 else previous if level == start - 2 else level * 50
        rows[name] = {
            "type": "technology", "name": name, "upgrade": True,
            "icon": "__base__/fake.png", "icon_size": 64,
            "effects": deepcopy(effects),
            "unit": {"count": count, "time": time, "ingredients": [["automation-science-pack", 1]]},
            "prerequisites": [] if level == 1 else [f"{prefix}-{level - 1}"],
        }
    return prefix, start, rows


def native_chain_world(target):
    rows = {}
    for family in FAMILIES:
        _, _, ordinary = native_chain_rows(family, target)
        rows.update(ordinary)
    return rows


def complete_native_chain_subset(raw, target):
    """Supply ordinary chain scaffolding in a focused, sparse HOST world.

    Older portable profile facts deliberately project only named technology
    fields. Keep every captured field exact; fill only absent model fields.
    Do not use this helper to project an actual native capture or a boundary
    fixture testing missing or disconnected provider rows.
    """
    technologies = raw.setdefault("technology", {})
    for name, model in native_chain_world(target).items():
        stage = technologies.setdefault(name, {})
        for field, value in model.items():
            if field == "unit" and isinstance(stage.get(field), dict):
                for term, default in value.items():
                    if term == "count" and "count_formula" in stage[field]:
                        continue
                    stage[field].setdefault(term, deepcopy(default))
            else:
                stage.setdefault(field, deepcopy(value))
    return raw


def install_native_chain_world(lua, target="f210"):
    lua.globals().native_chain_template = lua_table(lua, native_chain_world(target))
    lua.execute('''
      function native_technology_world(overrides)
        local function copy(value)
          if type(value) ~= "table" then return value end
          local out = {}
          for key, child in pairs(value) do out[key] = copy(child) end
          return out
        end
        local technologies = copy(native_chain_template)
        for name, row in pairs(overrides or {}) do technologies[name] = row end
        return technologies
      end
    ''')


def _current_k2so_material_facts(material_facts):
    """Return only named raw rows independently captured for the three additions."""
    current = material_facts["current_no_mir_native"]
    recipe_rows = {}
    for row in current["recipes"]:
        name = row["recipe"]
        if (row["enabled"] is not False or row["allow_productivity"] is not True
                or row["ignored_by_productivity"] != {
                    "present_on_recipe": False,
                    "present_on_ingredients": [False] * len(row["ingredients"]),
                    "present_on_products": [False] * len(row["products"]),
                }
                or row["probability"] != {
                    "present_on_recipe": False,
                    "present_on_ingredients": [False] * len(row["ingredients"]),
                    "present_on_products": [False] * len(row["products"]),
                }
                or row["shared_probability"] != {
                    "present_on_recipe": False,
                    "present_on_ingredients": [False] * len(row["ingredients"]),
                    "present_on_products": [False] * len(row["products"]),
                }
                or row["independent_probability"] != {
                    "present_on_recipe": False,
                    "present_on_ingredients": [False] * len(row["ingredients"]),
                    "present_on_products": [False] * len(row["products"]),
                }
                or row["extra_count_fraction"] != {
                    "present_on_recipe": False,
                    "present_on_ingredients": [False] * len(row["ingredients"]),
                    "present_on_products": [False] * len(row["products"]),
                }):
            raise AssertionError(f"invalid captured K2SO material recipe facts: {name}")
        recipe_rows[name] = {
            "enabled": row["enabled"],
            "allow_productivity": row["allow_productivity"],
            "ingredients": row["ingredients"],
            "results": row["products"],
        }
    owner_rows = {}
    for row in current["owners"]:
        if len(row["relevant_effects"]) != 1:
            raise AssertionError(f"invalid captured K2SO material owner facts: {row['technology']}")
        owner_rows[row["technology"]] = {"effects": row["relevant_effects"]}
    icons = {}
    for row in current["items"]:
        if row["icon_size"] != {"present": False, "value": None}:
            raise AssertionError(f"unexpected native item icon_size: {row['item']}")
        icons[row["item"]] = row["icon"]
    return {"recipe": recipe_rows, "technology": owner_rows, "icons": icons}


def read_generator_fixture_inputs():
    """Read independent captured inputs without loading executable tests."""
    science = json.loads(
        (ROOT / "tests/fixtures/science-source-native-oracle.json").read_text(encoding="utf-8")
    )
    material = json.loads(
        (ROOT / "spec/inventory/k2so-material-facts.json").read_text(encoding="utf-8")
    )
    return science, _current_k2so_material_facts(material)


def plain_lua(value):
    if not hasattr(value, "items"):
        return value
    items = dict(value.items())
    numeric = sorted(key for key in items if isinstance(key, int))
    if len(numeric) == len(items) and numeric == list(range(1, len(items) + 1)):
        return [plain_lua(items[index]) for index in numeric]
    return {key: plain_lua(item) for key, item in items.items()}


def lua_table(lua, value):
    if isinstance(value, dict):
        table = lua.table()
        for key, item in value.items():
            table[key] = lua_table(lua, item)
        return table
    if isinstance(value, list):
        table = lua.table()
        for index, item in enumerate(value, 1):
            table[index] = lua_table(lua, item)
        return table
    return value


def build_generator_world(runtime_factory, *, source_root, science_sources, material_native, target=None):
    """Construct the existing bounded world from explicit caller-owned inputs."""
    source_root = Path(source_root)
    lua = runtime_factory(unpack_returned_tuples=True)
    lua.globals().player_root = source_root.as_posix()
    if target is not None:
        # Select the package adapter before any consumer can cache it. The
        # stock science tables below remain shared synthetic scaffold.
        lua.globals().selected_target = lua_table(lua, target)
        lua.execute('package.loaded["platform.target"] = selected_target')
    lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          config = require("research.settings")
          productivity = require("research.productivity")
          cost = require("research.cost")
          gear_bindings = require("compatibility.gear_bindings")
          generator = require("research.generator")
          modern_catalogue = require("compatibility.modern_catalogue")
          modern = require("research.modern")
          function defaults()
            local values = {}
            for _, spec in ipairs(config.prototypes()) do values[spec.name] = {value = spec.default_value} end
            return values
          end
          function build()
            return productivity.gears(config.resolve(defaults()))
          end
          function world()
            local packs = {}
            for _, name in ipairs({"automation", "logistic", "chemical", "production"}) do
              packs[name .. "-science-pack"] = {}
            end
            return {raw = {technology = packs, tool = packs, recipe = {["iron-gear-wheel"] = {}}},
              writes = 0, extend = function(self, values) self.writes = self.writes + 1; self.emitted = values end}
          end
          function refused(prototypes, environment, fragment)
            local ok, message = pcall(generator.install, prototypes, environment)
            assert(not ok, "invalid family was accepted")
            assert(environment.writes == 0, "preflight rejection wrote prototypes")
            assert(tostring(message):find(fragment, 1, true), tostring(message))
          end
          -- Test fixture construction follows only the explicit authored
          -- selection; it never enumerates data.raw to make a family pass.
          local function source_copy(value)
            if type(value) ~= "table" then return value end
            local out = {}; for key, child in pairs(value) do out[key] = source_copy(child) end
            return out
          end
          function full_world(active_mods, before_data_stage)
            local tools, technologies, recipes = {}, {}, {}
            local function add_technology(name) if name then technologies[name] = technologies[name] or {} end end
            local function add_science(key)
              for _, name in ipairs(modern_catalogue.science_names(key)) do
                tools[name] = {}; add_technology(name)
              end
            end
            local selected = modern_catalogue.select(active_mods or {})
            for _, definition in ipairs(selected.definitions) do
              add_science(definition.science)
              for _, name in ipairs(definition.prerequisites) do add_technology(name) end
              for _, effect in ipairs(definition.effects) do if effect.recipe then recipes[effect.recipe] = {} end end
            end
            for _, definition in ipairs(selected.continuations) do
              add_science(definition.science)
              for _, name in ipairs(definition.prerequisites) do add_technology(name) end
            end
            if selected.k2_imersite then
              add_science("science_automation_logistic_chemical_production")
              add_science("science_production_space")
              add_technology("kr-quarry-minerals-extraction")
              recipes["kr-imersite-powder"] = {}
            end
            for _, name in ipairs({"automation", "logistic", "chemical", "production", "military", "utility", "space", "agricultural", "electromagnetic", "cryogenic", "metallurgic", "promethium"}) do
              tools[name .. "-science-pack"] = {}; add_technology(name .. "-science-pack")
            end
            recipes["iron-gear-wheel"] = {}
            if active_mods and active_mods["space-age"] then
              recipes["casting-iron-gear-wheel"] = {}; technologies["agriculture"] = {}; technologies["spoilage"] = {}
            end
            if modern_catalogue.is_k2so(active_mods) then
              recipes["kr-iron-gear-wheel-from-enriched-iron"] = {}; recipes["kr-iron-gear-wheel-from-iron-ore"] = {}
            end
            -- Independent native root/terminal models fill the otherwise
            -- empty native slots in the synthetic host world.
            local target = require("platform.target")
            for name,row in pairs(native_chain_worlds[target.id] or native_chain_worlds.f210) do
              if technologies[name] == nil or next(technologies[name]) == nil then
                technologies[name] = source_copy(row)
              end
            end
            local profile = active_mods and active_mods["space-age"] and "space-age-f210" or "base-f210"
            local sources = source_worlds[profile].raw
            for name, row in pairs(sources.recipe) do recipes[name] = source_copy(row) end
            for name, row in pairs(sources.technology) do technologies[name] = source_copy(row) end
            -- The K2SO host fixture is a named subset from the current
            -- no-MIR capture. It supplies only the four recipes and four
            -- owner effects that the restored material rows bind directly.
            if modern_catalogue.is_k2so(active_mods) then
              for name, row in pairs(k2so_material_native.recipe) do recipes[name] = source_copy(row) end
              for name, row in pairs(k2so_material_native.technology) do technologies[name] = source_copy(row) end
            end
            local lab_inputs = {}
            for name in pairs(tools) do lab_inputs[#lab_inputs + 1] = name end
            table.sort(lab_inputs)
            local items = source_copy(sources.item); items.spoilage = {}
            for name, recipe in pairs(recipes) do
              if recipe.type == nil then recipe.type = "recipe" end
              if recipe.name == nil then recipe.name = name end
            end
            -- Most controls enter directly at final-fixes. Supply data.lua's
            -- prior private transport, without counting it as Generator
            -- publication. Real data-stage controls request a pre-data world.
            local private
            if before_data_stage ~= true then
              private = {["more-infinite-research-native-adoptions"]={type="mod-data",
                name="more-infinite-research-native-adoptions",data={schema=1,owners={},withheld={},credits={}}}}
            end
            return {raw = {technology = technologies, tool = tools, item = items, recipe = recipes,
              ["mod-data"] = private,
              ["ammo-category"] = {["cannon-shell"] = {}},
              lab = {fixture = {inputs=lab_inputs}}}, writes = 0,
              extend = function(self, values) self.writes = self.writes + 1; self.emitted = values end}
          end
          function bound_output(active_mods, recipe_rows)
            local binding = gear_bindings.select(active_mods, {recipe = recipe_rows})
            return productivity.gears(config.resolve(defaults()), binding)
          end
          function disabled_data_final()
            mods = {['space-age'] = '2.1.23'}
            package.loaded["research.settings"] = nil
            local space_config = require("research.settings")
            local startup = {}
            for _, spec in ipairs(space_config.prototypes()) do startup[spec.name] = {value = spec.default_value} end
            local environment = full_world(mods)
            startup["ips-enable-research_gears"].value = false
            settings, data, helpers, log = {startup = startup}, environment, nil, function() end
            package.loaded["compatibility.gear_bindings"] = nil
            package.preload["compatibility.gear_bindings"] = function() error("inactive binding was loaded") end
            local ok, message = pcall(dofile, data_final_path)
            package.preload["compatibility.gear_bindings"] = nil
            package.loaded["compatibility.gear_bindings"] = gear_bindings
            return ok, message, environment
          end
          function missing_active_space_age_binding()
            local startup, environment = defaults(), world()
            settings, mods, data, helpers, log = {startup = startup}, {['space-age'] = '2.1.23'}, environment, nil, function() end
            local ok, message = pcall(dofile, data_final_path)
            return ok, message, environment
          end
        ''')
    lua.globals().data_final_path = (source_root / "data-final-fixes.lua").as_posix()
    lua.globals().native_chain_worlds = lua_table(lua, {
        target: native_chain_world(target) for target in ("f200", "f210", "f100", "f110")
    })
    install_native_chain_world(lua, target["id"] if target is not None else "f210")
    lua.globals().source_worlds = lua_table(lua, science_sources)
    lua.globals().k2so_material_native = lua_table(lua, material_native)
    return lua
