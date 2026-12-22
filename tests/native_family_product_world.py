"""Explicit native-family data worlds; historical expectations stay with the tests."""
from historical_sources import read_published_source
from generator_world import build_generator_world, lua_table, read_generator_fixture_inputs

SCIENCE_SOURCE_ORACLE, K2SO_MATERIAL_NATIVE = read_generator_fixture_inputs()
OWNERS = {
    "research_low_density_structure": ("low-density-structure-productivity", ["low-density-structure", "casting-low-density-structure"]),
    "research_plastic": ("plastic-bar-productivity", ["plastic-bar", "bioplastic"]),
    "research_processing_unit": ("processing-unit-productivity", ["processing-unit"]),
    "research_rocket_fuel": ("rocket-fuel-productivity", ["rocket-fuel", "rocket-fuel-from-jelly", "ammonia-rocket-fuel"]),
    "research_steel": ("steel-plate-productivity", ["steel-plate", "casting-steel"]),
}
RECIPES = {
    "research_low_density_structure": "mir-fixture-adopt-low-density-structure",
    "research_plastic": "mir-fixture-adopt-plastic-bar",
    "research_processing_unit": "mir-fixture-adopt-processing-unit",
    "research_rocket_fuel": "mir-fixture-adopt-rocket-fuel",
    "research_steel": "mir-fixture-adopt-steel-plate",
}


def plain(value):
    if not hasattr(value, "items"):
        return value
    rows = dict(value.items())
    if rows and set(rows) == set(range(1, len(rows) + 1)):
        return [plain(rows[i]) for i in range(1, len(rows) + 1)]
    return {k: plain(v) for k, v in rows.items()}


def read_product_producer(repo_root):
    # These exact blobs are identical at the published 4.7.2/4.7.3 refs.
    return read_published_source(repo_root,
        "fixtures/vanilla-family-adoption-recipes/data.lua",
        "22B80CE74F4940FC4BCE4CA77F36120D6557E15520424987297C343F1305B9A9").decode()


class NativeFamilyProductWorld:
    def __init__(self, runtime_factory, *, source_root, producer, target=None):
        self.runtime_factory = runtime_factory
        self.source_root = source_root
        self.producer = producer
        self.target = target
        self.boot()

    def boot(self):
        self.lua = build_generator_world(
            self.runtime_factory, source_root=self.source_root,
            science_sources=SCIENCE_SOURCE_ORACLE["profiles"],
            material_native=K2SO_MATERIAL_NATIVE, target=self.target,
        )
        self.lua.execute('''
          local version = require("platform.target").minimum_base
          mods={base=version,["space-age"]=version}
          package.loaded["research.settings"]=nil
          local config=require("research.settings");local startup={}
          for _,row in ipairs(config.prototypes()) do startup[row.name]={value=row.default_value} end
          settings,data,helpers,log={startup=startup},full_world(mods,true),nil,function() end
          function data:extend(rows)
            self.writes=self.writes+1;self.emitted=rows
            for _,row in ipairs(rows) do
              self.raw[row.type]=self.raw[row.type] or {}
              assert(self.raw[row.type][row.name]==nil,"duplicate publication")
              self.raw[row.type][row.name]=row
            end
          end
        ''')
        # Canonical native scaffold, independent of the candidate selector.
        # This supports host preflight; it is not an engine observation.
        for owner, recipes in OWNERS.values():
            self.lua.globals().data.raw.technology[owner] = lua_table(self.lua, {
                "name": owner, "type": "technology", "max_level": "infinite",
                "effects": [{"type": "change-recipe-productivity", "recipe": recipe, "change": .1}
                            for recipe in recipes],
                "unit": {"count_formula": "1.5^L*1000", "time": 60},
            })
        self.lua.execute(self.producer)
        self.lua.execute('dofile(player_root.."/data.lua")')
        self.lua.execute("data.writes,data.emitted=0,nil")

    def pipeline(self):
        self.lua.execute("dofile(data_final_path)")

    def owner(self, family):
        return self.lua.globals().data.raw.technology[OWNERS[family][0]]

    def owner_rows(self):
        return {family: plain(self.owner(family)) for family in OWNERS}

    def changes(self, family, recipe=None):
        recipe = recipe or RECIPES[family]
        return [row["change"] for row in plain(self.owner(family).effects)
                if row.get("type") == "change-recipe-productivity" and row.get("recipe") == recipe]


def boot_native_owner_fallback(runtime_factory, *, source_root, producer, family, uncovered=False, combined=False):
    case = NativeFamilyProductWorld(runtime_factory, source_root=source_root, producer=producer)
    lua = case.lua
    for key, recipe in RECIPES.items():
        if key != family or not uncovered:
            lua.globals().data.raw.recipe[recipe] = None
    owner = case.owner(family)
    owner.unit.count_formula = "1000 + 100 * L^2"
    for key, value in [("ips-cost-base-", 200), ("ips-cost-linear-increment-", 3), ("ips-cost-growth-", 1.25)]:
        lua.globals().settings.startup[key + family].value = value
    if combined:
        for key, value in [("ips-effect-per-level-", 17), ("ips-research-time-", 31), ("ips-max-level-", 50)]:
            lua.globals().settings.startup[key + family].value = value
    return case
