"""Compare the retained BZ data-stage captures and exercise the native constructor.

This offline probe uses the recorded Factorio 2.1.23 captures. It deliberately
supplies two experimental stream values outside the player settings registry.
It cannot establish runtime ownership, physical output or save qualification.
"""

import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

from generator_world import lua_table, plain_lua


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "spec/evidence/broad-ecosystem-f210-ea41-native-receipts-r01.json.gz"
BZ_SHA = "CC2B262CD4C042198317BF8BD2982D10BFFB9A736DB3A8B7137ED1922138080E"
ENGINE_SHA = "FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060"
RECIPES = {
    "zirconia": ("zircon", 2, "zirconia-processing"),
    "zirconium-plate": ("zirconium-sponge", 1, "zirconium-processing"),
}
ARMS = ("q033-upstream", "q033-published", "q033-candidate", "q034-upstream", "q021-upstream")


def sha(body):
    return hashlib.sha256(body).hexdigest().upper()


def checked(body, digest, description):
    if sha(body) != digest.upper():
        raise ValueError(f"{description} did not match its recorded SHA-256")
    return body


def load_capture(root, arm, row):
    receipt = json.loads(checked(base64.b64decode(row["base64"]), row["sha256"], arm))
    assert receipt["status"] == "completed-data-stage-observation-only"
    assert receipt["engine"]["sha256"] == ENGINE_SHA
    selected = receipt["selected_archives"]
    assert any(entry["sha256"] == BZ_SHA for entry in selected)
    profile, condition = arm.split("-", 1)
    outputs = {}
    for name in ("data_raw", "mod_settings"):
        record = receipt["dumps"][name]
        path = root / profile / condition / record["path"]
        body = checked(path.read_bytes(), record["sha256"], f"{arm} {name}")
        assert len(body) == record["bytes"]
        outputs[name] = json.loads(body)
    return receipt, outputs


def observe_capture(arm, outputs):
    raw = outputs["data_raw"]
    recipes, technologies = raw["recipe"], raw["technology"]
    unlocks = {recipe: [] for recipe in RECIPES}
    recipes_for_product = {recipe: {} for recipe in RECIPES}
    other_owners = {}
    for name, recipe in recipes.items():
        for output in recipe.get("results", ()):
            if output["type"] == "item" and output["name"] in recipes_for_product:
                recipes_for_product[output["name"]][name] = (
                    recipe.get("allow_productivity"), recipe.get("hidden", False)
                )
    for name, technology in technologies.items():
        for effect in technology.get("effects", ()):
            recipe = effect.get("recipe")
            if recipe in unlocks and effect["type"] == "unlock-recipe":
                unlocks[recipe].append(name)
            if effect["type"] == "change-recipe-productivity" and any(
                recipe in routes for routes in recipes_for_product.values()
            ):
                other_owners.setdefault(recipe, []).append(name)

    multi_bz = arm == "q021-upstream"
    for name, (ingredient, amount, unlock) in RECIPES.items():
        recipe = recipes[name]
        assert recipe["categories"] == ["smelting"]
        assert recipe["enabled"] is False and not recipe.get("hidden", False)
        assert recipe["allow_productivity"] is True and "maximum_productivity" not in recipe
        assert recipe["ingredients"] == [{"type": "item", "name": ingredient, "amount": 1}]
        expected = [{"type": "item", "name": name, "amount": amount}]
        if multi_bz and name == "zirconia":
            expected[0]["independent_probability"] = 0.95
            expected.append({"type": "item", "name": "titanium-ore", "amount": 1, "independent_probability": 0.1})
        assert recipe["results"] == expected
        assert unlocks[name] == [unlock]
    assert technologies["zirconia-processing"]["research_trigger"] == {"type": "mine-entity", "entities": ["zircon"]}
    assert technologies["zirconium-processing"]["prerequisites"] == ["zirconia-processing", "sulfur-processing"]
    assert technologies["zirconium-processing"]["unit"] == {
        "count": 75, "time": 30, "ingredients": [["automation-science-pack", 1], ["logistic-science-pack", 1]],
    }
    if arm.startswith("q033-"):
        assert all(set(routes) == {name} for name, routes in recipes_for_product.items())
        assert not other_owners
    if arm == "q034-upstream":
        assert recipes_for_product["zirconia"]["advanced-oxide-asteroid-crushing-zirc"] == (True, False)
        assert recipes_for_product["zirconia"]["zirconia-from-egg"] == (None, False)
        assert recipes_for_product["zirconium-plate"]["zirconium-in-foundry"] == (True, False)
        assert recipes_for_product["zirconia"]["steel-furnace-recycling"] == (None, True)
        assert other_owners["advanced-oxide-asteroid-crushing-zirc"] == ["asteroid-productivity"]
        assert recipes["zircon-synthesis"]["results"] == [{"type": "item", "name": "zircon", "amount": 1}]
        assert recipes["zirconium-plate-recycling"]["results"] == [
            {"type": "item", "name": "zirconium-sponge", "amount": 0, "extra_count_fraction": 0.25},
        ]
    defaults = {name: setting["default_value"] for rows in outputs["mod_settings"].values()
                for name, setting in rows.items() if name.startswith("bzzirconium-")}
    assert defaults["bzzirconium-byproduct"] is True
    assert defaults["bzzirconium-early"] is True
    assert defaults["bzzirconium-enable-intermediates"] == "no"
    assert defaults["bzzirconium-recipe-bypass"] == ""
    return dict(defaults=defaults, unlocks=unlocks, recipes_for_product=recipes_for_product, other_owners=other_owners)


def host_probe(runtime, raw, mods, construct):
    lua = runtime(unpack_returned_tuples=True)
    lua.globals().player_root = (ROOT / "source").as_posix()
    lua.globals().mods = lua_table(lua, mods)
    lua.globals().raw = lua_table(lua, {
        key: value for key, value in raw.items()
        if key.startswith("item") or key in ("recipe", "tool", "technology", "lab", "fluid")
    })
    lua.globals().construct = construct
    return plain_lua(lua.execute('''
      package.path, package.cpath = player_root .. "/?.lua;" .. player_root .. "/?/init.lua", ""
      local returns = require("compatibility.material_returns")
      local index = returns.prepare(raw)
      local settings = require("research.settings")
      local values = settings.resolve({})
      local modern = require("research.modern")
      local generator = require("research.generator")
      local targets = require("compatibility.product_targets")
      local science = require("research.science")
      local labs = science.prepare({raw=raw, target=require("platform.target"), mods=mods})
      local rows, findings = {}, {}
      for _, route in ipairs({{"zirconia", "zirconia-processing"}, {"zirconium-plate", "zirconium-processing"}}) do
        local name, unlock = route[1], route[2]
        local recipe, family = raw.recipe[name], "research_material_" .. name:gsub("-", "_")
        local binding = {family=family, weight=1, recipes={name}, products={{type="item", name=name}},
          require_productivity_permission=true}
        local bound = targets.prepare({binding})
        local collected = targets.collect({[name]=recipe}, bound).targets
        local reason = returns.find_return(raw, recipe.results, recipe.ingredients, index, name)
        assert(#collected == 1 and values.streams[family] == nil)
        assert((reason ~= nil) == (mods["space-age"] ~= nil))
        local result = {possible_return=reason or false, settings_registered=false}
        findings[name] = result
        if construct then
          local permitted = recipe.allow_productivity
          recipe.allow_productivity = false
          assert(#targets.collect({[name]=recipe}, bound).targets == 0)
          recipe.allow_productivity = permitted
          local definition = {key=family, family=family, kind="productivity",
            science="science_automation_logistic", prerequisites={unlock},
            effects={{recipe=name, scale=1}}, order="p[" .. family .. "]",
            icons={{icon=raw.item[name].icon, icon_size=raw.item[name].icon_size}}}
          -- Independent proposal for this probe only. Never a shipped default.
          values.streams[family] = {enabled=true, base_cost=100, linear_increment=0, growth_factor=2,
            research_time=30, effect_percent=10, max_level=0}
          local row = modern.technology(definition, values)
          assert(science.has_accepting_lab(row.unit.ingredients, labs))
          assert(row.level == 1 and row.max_level == "infinite")
          assert(row.unit.count_formula == "100*2^(L-1)" and row.unit.time == 30)
          assert(row.effects[1].recipe == name and row.effects[1].change == 0.1 and #row.effects == 1)
          assert(row.prerequisites[#row.prerequisites] == unlock)
          rows[#rows + 1] = row
          result.constructed = {id=row.name, formula=row.unit.count_formula, prerequisites=row.prerequisites}
        end
      end
      if construct then
        generator.preflight(rows, {raw=raw})
        local foreign = {type="technology", effects={{type="change-recipe-productivity", recipe="zirconia", change=0.1}}}
        raw.technology[rows[1].name] = foreign
        local rejection = {}
        assert(not pcall(generator.preflight, rows, {raw=raw}, rejection) and rejection.reason == "duplicate_identity")
        raw.technology[rows[1].name] = nil
        -- A distinct ID offering the same effect requires upstream
        -- admission. The local Generator intentionally has no such policy.
        raw.technology["probe-foreign-zirconia"] = foreign
        generator.preflight(rows, {raw=raw})
        raw.technology["probe-foreign-zirconia"] = nil
        -- A named product and a valid detached prototype do not establish
        -- runtime ownership. No metadata for these research families exists.
        script, prototypes = {active_mods=mods}, {technology={}}
        for _, row in ipairs(rows) do prototypes.technology[row.name] = row end
        local ids = {}
        for _, row in ipairs(require("runtime.catalogue").declared()) do ids[row.id] = true end
        for _, result in pairs(findings) do
          assert(not ids[result.constructed.id])
          result.runtime_registered = false
        end
      end
      return findings
    '''))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-root", type=Path, required=True, help="directory containing q021, q033 and q034")
    parser.add_argument("--bz-archive", type=Path, required=True)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime

    checked(args.bz_archive.read_bytes(), BZ_SHA, "direct BZ archive")
    with zipfile.ZipFile(args.bz_archive) as archive:
        info = json.loads(archive.read("bzzirconium_2.1.14/info.json"))
        assert (info["name"], info["version"]) == ("bzzirconium", "2.1.14")
    checked(args.bz_archive.read_bytes(), BZ_SHA, "direct BZ archive after readback")

    rows = {PurePosixPath(entry["path"]).parent.name: entry for entry in json.loads(gzip.decompress(
        checked(EVIDENCE.read_bytes(), "3AD91BD974203731DF17402BD498702427F11E4410FCA186ACC22A71B0893D84",
                "capture receipt capsule")
    ))["files"] if entry["path"].endswith("/result.json")}
    for arm in ARMS:
        receipt, outputs = load_capture(args.capture_root, arm, rows[arm])
        observed = observe_capture(arm, outputs)
        if arm.endswith("-upstream"):
            mods = dict(identity.split("@", 1) for identity in receipt["loaded_selection"])
            observed["host"] = host_probe(LuaRuntime, outputs["data_raw"], mods, arm == "q033-upstream")
        print(json.dumps({"arm": arm, "gameplay_qualification": False, **observed}, sort_keys=True))


if __name__ == "__main__":
    main()
