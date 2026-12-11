"""Report native-chain host boundaries before/after the repair.

This is a diagnostic using the existing host worlds. A successful report
execution can contain refusals and incompatible emissions. Adopt the cases
as positive/opposing regressions in the existing suites when the repair lands.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import test_historical_continuations as historical
from generator_world import build_generator_world, lua_table, plain_lua, read_generator_fixture_inputs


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
SCENARIOS = (
    "baseline", "finite-at-slot", "preceding-range", "preceding-infinite",
    "infinite-at-slot", "earlier-merged", "disconnected", "interior-overlap",
)


def input_rows(family, target, scenario):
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
    anchor = rows[f"{prefix}-{start - 1}"]
    if scenario in {"finite-at-slot", "infinite-at-slot"}:
        name = f"{prefix}-{start}"
        rows[name] = deepcopy(anchor)
        rows[name].update(name=name, prerequisites=[anchor["name"]])
        rows[name]["unit"]["count"] = last + 200
        if scenario == "infinite-at-slot":
            rows[name]["max_level"] = "infinite"
    elif scenario in {"preceding-range", "preceding-infinite", "earlier-merged", "interior-overlap"}:
        owner = anchor
        if scenario == "earlier-merged":
            owner = rows[f"{prefix}-{start - 2}"]
            del rows[anchor["name"]]
        if scenario == "interior-overlap":
            name = f"{prefix}-{start + 1}"
            rows[name] = deepcopy(anchor)
            rows[name].update(name=name, prerequisites=[anchor["name"]])
        owner["max_level"] = "infinite" if scenario == "preceding-infinite" else start + 2
        if target in {"f200", "f210"}:
            del owner["unit"]["count"]
            owner["unit"]["count_formula"] = "100+10*L"
    elif scenario == "disconnected":
        name = f"{prefix}-{start + 2}"
        rows[name] = deepcopy(anchor)
        rows[name].update(name=name, prerequisites=[f"{prefix}-{start + 1}"])
    return prefix, start, rows


def probe(runtime, target_id, target, family, scenario, science, material):
    prefix, start, rows = input_rows(family, target_id, scenario)
    for other in FAMILIES:
        if other != family:
            _, _, ordinary = input_rows(other, target_id, "baseline")
            rows.update(ordinary)
    reduced = target_id in {"f100", "f110"}
    if reduced:
        historical.LuaRuntime = runtime
        world = historical.HistoricalContinuationTests()
        world.setUp()
        lua = world.lua
    else:
        lua = build_generator_world(runtime, source_root=ROOT / "source",
                                    science_sources=science["profiles"], material_native=material)
    state = lua.globals()
    state.selected_target = lua_table(lua, dict(target, id=target_id))
    state.foreign_rows = lua_table(lua, rows)
    state.prefix, state.first_level = prefix, start
    if reduced:
        lua.execute('''
          local raw = raw_for(selected_target.id)
          for name,row in pairs(foreign_rows)do
            if raw.technology[name] then row.order=raw.technology[name].order end
          end
          data={raw=raw,writes=0,extend=function(self,rows)
            self.writes=self.writes+1;self.emitted=rows
          end}
          function publish()
            local rows=constructor.technologies(selected_target.id,values_for(selected_target.id),data.raw)
            require("research.generator").install(rows,data)
          end
        ''')
    else:
        lua.execute('''
          local target=require("platform.target")
          for key,value in pairs(selected_target)do target[key]=value end
          mods={base=target.minimum_base,["independent-native-research-provider"]="1.0.0"}
          data=full_world(mods)
          for _,name in ipairs({"bullet","shotgun-shell","laser","cannon-shell","rocket"})do
            data.raw["ammo-category"][name]={type="ammo-category",name=name}
          end
          settings,log={startup=defaults()},function()end
          -- Host evaluator only for the independent synthetic range formula.
          helpers={evaluate_expression=function(formula,variables)
            assert(formula=="100+10*L" and variables.L==variables.l)
            return 100+10*variables.L
          end}
          function publish() dofile(data_final_path) end
        ''')
    lua.execute('''
      for name,row in pairs(foreign_rows)do data.raw.technology[name]=row end
      local predecessor=prefix.."-"..(first_level-1)
      if not foreign_rows[predecessor] then data.raw.technology[predecessor]=nil end
    ''')
    before = {name: plain_lua(state.data.raw.technology[name]) for name in rows}
    lua.execute("ok,message=pcall(publish)")
    assert before == {name: plain_lua(state.data.raw.technology[name]) for name in rows}, (
        target_id, family, scenario, "foreign rows changed"
    )
    if not state.ok:
        assert state.data.writes == 0, (target_id, family, scenario, state.message)
        return "refuse", str(state.message).splitlines()[0]
    assert state.data.writes == 1
    emitted = [row.name[len(prefix) + 1:] for _, row in state.data.emitted.items()
               if row.name.startswith(prefix + "-")]
    return ",".join(emitted) or "omit", ""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    parser.add_argument("--details", action="store_true", help="Include every refusal's first diagnostic line")
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime

    science, material = read_generator_fixture_inputs()
    targets = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
    refusals = []
    for target_id in ("f200", "f210", "f100", "f110"):
        print(target_id, flush=True)
        print(" | ".join(("family", *SCENARIOS)))
        for family, facts in FAMILIES.items():
            outcomes = []
            for scenario in SCENARIOS:
                outcome, diagnostic = probe(LuaRuntime, target_id, targets[target_id], family, scenario, science, material)
                outcomes.append(outcome)
                if diagnostic: refusals.append((target_id, family, scenario, diagnostic))
            assert outcomes[0] == str(facts[0]), (target_id, family, outcomes)
            print(" | ".join((family, *outcomes)), flush=True)
    if args.details:
        for target, family, scenario, diagnostic in refusals:
            print(f"{target} | {family} | {scenario} | {diagnostic}")
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.globals().player_root = (ROOT / "source").as_posix()
    lua.execute('''
      package.path=player_root.."/?.lua;"..player_root.."/?/init.lua"
      ok,message=pcall(require("research.cost").continuation,
        {base_cost=200,growth_factor=1.5,linear_increment=0},1000004,2000006,2000004)
    ''')
    print("million-range continuation cost accepted:", bool(lua.globals().ok))
    if not lua.globals().ok:
        print(lua.globals().message)
    print(f"{4 * len(FAMILIES) * len(SCENARIOS)} synthetic scenario executions; no native qualification")


if __name__ == "__main__":
    main()
