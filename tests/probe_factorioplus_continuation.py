"""Explicit historical-red/future-green data-stage probe; no native qualification."""
import argparse
import json
import math
from pathlib import Path
import sys

from generator_world import build_generator_world, lua_table, plain_lua, read_generator_fixture_inputs


ROOT = Path(__file__).resolve().parents[1]
FACTS = ROOT / "tests/fixtures/factorioplus-f210-weapon-source-facts.json"
SIX = "weapon-shooting-speed-6"
SEVEN = "weapon-shooting-speed-7"
EIGHT = "weapon-shooting-speed-8"
DUPLICATE = "duplicate technology weapon-shooting-speed-7 already exists in data.raw.technology (max_level=single)"


def probe(runtime, source_root, expect):
    """Read the same independent input and check one explicitly chosen outcome."""
    facts = json.loads(FACTS.read_text(encoding="utf-8"))
    science, material = read_generator_fixture_inputs()
    scenarios = (
        ("default", {}, None, None),
        ("inherited", {
            "mir-adjust-vanilla-weapon-speed-techs": "off",
            "mir-cost-base-weapon-shooting-speed": 0,
            "mir-cost-growth-weapon-shooting-speed": 0,
            "mir-research-time-weapon-shooting-speed": 0,
            "mir-effect-per-level-weapon-shooting-speed": 20,
        }, 1066.6494047793408, 60),
        ("overlap-off", {"mir-adjust-vanilla-weapon-speed-techs": "off"}, 1025.15625, 120),
    )
    for scenario, overrides, expected_cost, expected_time in scenarios:
        lua = build_generator_world(runtime, source_root=source_root, science_sources=science["profiles"],
                                    material_native=material)
        lua.globals().mods = lua_table(lua, {"base": facts["base"]["version"],
            facts["provider"]["id"]: facts["provider"]["version"]})
        lua.globals().foreign_rows = lua_table(lua, facts["technologies"])
        lua.globals().overrides = lua_table(lua, overrides)
        lua.execute('''
          environment = full_world(mods)
          for name, row in pairs(foreign_rows) do environment.raw.technology[name] = row end
          for _, effect in ipairs(foreign_rows["weapon-shooting-speed-7"].effects) do
            environment.raw["ammo-category"][effect.ammo_category] = {type="ammo-category", name=effect.ammo_category}
          end
          local startup = defaults()
          for name, value in pairs(overrides) do startup[name].value = value end
          data, settings, helpers, log = environment, {startup=startup}, nil, function() end
          outcome, message = pcall(dofile, data_final_path)
        ''')
        g = lua.globals()
        for name in (SIX, SEVEN):
            assert plain_lua(g.environment.raw.technology[name]) == facts["technologies"][name], name
        if expect == "published-refusal":
            assert not g.outcome and DUPLICATE in str(g.message), str(g.message)
            assert g.environment.writes == 0, "rejected model wrote native technologies"
        else:
            assert g.outcome, str(g.message)
            assert g.environment.writes == 1, "expected one Generator publication"
            outputs = plain_lua(g.environment.emitted)
            assert not [row for row in outputs if row["name"] in (SIX, SEVEN)]
            rows = [row for row in outputs if row["name"] == EIGHT]
            assert len(rows) == 1, "expected exactly one declared infinite successor"
            row = rows[0]
            assert row["level"] == 8 and row["max_level"] == "infinite"
            assert {SEVEN, "space-science-pack"} <= set(row["prerequisites"])
            assert row["unit"]["ingredients"] == facts["technologies"][SEVEN]["unit"]["ingredients"]
            assert row["unit"]["time"] == (expected_time or 120)
            evaluate = lua.eval("function(formula, level) return assert(load('return function(L) return ' .. formula .. ' end'))()(level) end")
            assert math.isclose(evaluate(row["unit"]["count_formula"], 8), expected_cost or 1025.15625, rel_tol=1e-12)
            effects = facts["technologies"][SEVEN]["effects"]
            if scenario == "default":
                # Both enabled authored dedicated families replace those two
                # categories only; the four other upstream categories remain.
                effects = [e for e in effects if e["ammo_category"] not in {"cannon-shell", "rocket"}]
            assert len(row["effects"]) == len(effects)
            for actual, expected in zip(row["effects"], effects):
                assert actual["type"] == expected["type"] and actual["ammo_category"] == expected["ammo_category"]
                assert math.isclose(actual["modifier"], expected["modifier"] * (.5 if scenario == "inherited" else 1))
        print(json.dumps({"scenario": scenario, "expectation": expect, "model_matched": True,
                          "publication_calls": g.environment.writes, "foreign_rows_unchanged": True,
                          "native_execution": False, "release_qualification": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, default=ROOT / "source")
    parser.add_argument("--expect", choices=("published-refusal", "continued"), required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    probe(LuaRuntime, args.source_root.resolve(strict=True), args.expect)


if __name__ == "__main__":
    main()
