"""Report native-chain host boundaries or audit captured continuation prices.

This is a diagnostic using the existing host worlds. A successful report
execution can contain refusals and incompatible emissions. Adopt the cases
as positive/opposing regressions in the existing suites when the repair lands.
"""
import argparse
from copy import deepcopy
from decimal import Decimal, ROUND_FLOOR
import hashlib
import json
from pathlib import Path
import re
import sys

import test_historical_continuations as historical
from generator_world import (FAMILIES, build_generator_world, lua_table, native_chain_rows, plain_lua,
                             read_generator_fixture_inputs)


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = (
    "baseline", "finite-at-slot", "preceding-range", "preceding-infinite",
    "infinite-at-slot", "earlier-merged", "disconnected", "interior-overlap",
    "multi-stage", "numeric-alias", "missing-root", "after-infinite",
    "wrong-anchor", "forward-prerequisite", "short-chain", "exhausted",
)
UINT32_MAX = 2**32 - 1
NUMBER = r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?"
PUBLISHED_PRICE = re.compile(rf"({NUMBER})(?:\*({NUMBER})\^\(L-(\d+)\))?")


def cost_map(runtime, target_id, *, space_age=False):
    """Read nominal declarations, including dormant settings. No prototype world or player files."""
    targets = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
    if target_id not in targets:
        raise ValueError(f"Unknown target {target_id!r} in targets/editions.json")
    target = targets[target_id]
    if space_age and target["reduced"]:
        raise ValueError("Space Age requires a modern target")
    lua = runtime(unpack_returned_tuples=True)
    env = lua.globals()
    env.player_root = (ROOT / "source").as_posix()
    env.target = lua_table(lua, dict(target, id=target_id))
    names = ["base", "space-age", "elevated-rails", "quality"] if space_age else ["base"]
    env.mods = lua_table(lua, {name: target["minimum_base"] for name in names})
    lua.execute('''
        package.path = player_root .. "/?.lua"
        package.cpath = ""
        package.loaded["platform.target"] = target
        cost = require("research.cost")
        if target.reduced then
          local direct = require("compatibility.historical_direct").for_target(target.id)
          values = require("research.historical_direct_settings").resolve(target.id, {})
          continuations = require("compatibility.historical_continuations").for_target(target.id).rows
          selected = {}
          for _, row in ipairs(direct.emitted) do
            selected[row.key] = {progression=1, id="recipe-prod-" .. row.key .. "-1"}
          end
        else
          local modern = require("compatibility.modern_catalogue")
          values = require("research.settings").resolve({})
          continuations = modern.continuations(mods)
          owners = modern.native_owners(mods)
          build = require("research.modern").continuation
          selected = {}
          for _, row in ipairs(require("research.catalogue").declared()) do selected[row.family] = row end
        end
    ''')
    owners = {row.family: row for row in env.owners.values()} if env.owners else {}
    rows = {}

    def terms(stream):
        fields = ("enabled", "base_cost", "linear_increment", "growth_factor",
                  "research_time", "max_level", "effect_percent")
        return {field: stream[field] for field in fields}

    values = env["values"]
    streams = dict(values.streams.items())
    if target["reduced"]:
        streams.update(values.base_extensions.items())
    for family, stream in streams.items():
        selected = env.selected[family]
        entry = {"kind": "settings only", "defaults": terms(stream)}
        if selected and selected.progression == 1:
            entry.update(kind="direct", first_level=selected.progression, technology=selected.id)
            if family in owners:
                # The three visible setting defaults do not set the inherited owner's cost.
                expected = owners[family].expected
                entry.update(kind="native owner", expected_formula=expected.count_formula,
                             expected_time=expected.research_time)
            elif not target["research_levels"]:
                entry.update(count=stream.base_cost)
            else:
                formula = env.cost.cost(stream.base_cost, stream.linear_increment, stream.growth_factor)
                entry.update(formula=f"1*({formula})" if target["reduced"] else formula)
        rows[family] = entry

    for row in env.continuations.values():
        entry = dict(kind="continuation", first_level=row.level, technology=row.id)
        if row.numeric:
            entry.update(count=row.unit_count, time=row.research_time)
        else:
            stream = streams[row.family]
            if target["reduced"]:
                last, prior = row.expected_predecessor_count, row.expected_previous_count
                formula = f"1*({env.cost.continuation(stream, row.level, last, prior)})"
            else:
                last, prior = row.inheritance.last_count, row.inheritance.previous_count
                formula = env.build(row, values).unit.count_formula
            entry.update(defaults=terms(stream), predecessor_counts=[prior, last], formula=formula)
        rows[row.family] = entry
    return rows


def compare_cost_map(families, technologies):
    """Compare every selected ID, price representation and time against one stock dump."""
    observed = {}
    for row in families.values():
        if row["kind"] == "settings only":
            continue
        name = row["technology"]
        if name in observed:
            raise ValueError(f"Duplicate selected technology {name}")
        unit = technologies.get(name, {}).get("unit", {})
        actual = [unit.get("count"), unit.get("count_formula"), unit.get("time")]
        expected = [row.get("count"), row.get("formula", row.get("expected_formula")),
                    row.get("time", row.get("expected_time", row.get("defaults", {}).get("research_time")))]
        if actual != expected:
            raise ValueError(f"{name} [count, formula, time] expected {expected!r}, got {actual!r}")
        observed[name] = actual
    if not observed:
        raise ValueError("No selected technology to compare")
    projection = json.dumps(observed, sort_keys=True, separators=(",", ":")).encode()
    return {"matched": len(observed), "terms_sha256": hashlib.sha256(projection).hexdigest()}


def price_terms(unit, level):
    if "count" in unit:
        return Decimal(unit["count"]), Decimal(1)
    formula = unit["count_formula"]
    match = PUBLISHED_PRICE.fullmatch(formula)
    if not match:
        raise ValueError(f"price outside the audited fixed and zero-increment forms: {formula!r}")
    first, growth, origin = match.groups()
    if origin is None:
        return Decimal(first), Decimal(1)
    growth = Decimal(growth)
    return Decimal(first) * growth ** (level - int(origin)), growth


def audit_costs(technologies):
    """Sample the published nominal continuation slots from a native prototype dump."""
    for name, family in FAMILIES.items():
        first_level = family[0]
        first_name = f"{name}-{first_level}"
        row = technologies.get(first_name)
        if row is None or "unit" not in row:
            yield {"technology": first_name, "observation": "no nominal continuation in this dump"}
            continue
        unit = row["unit"]
        maximum = row.get("max_level", first_level)
        cap = UINT32_MAX if maximum == "infinite" else first_level if maximum == "single" else int(maximum)
        first, growth = price_terms(unit, first_level)
        predecessors = []
        for level in (first_level - 2, first_level - 1):
            previous = technologies.get(f"{name}-{level}", {}).get("unit")
            predecessors.append(str(price_terms(previous, level)[0]) if previous else None)
        out_of_range = first_level if first > UINT32_MAX else None
        if out_of_range is None and growth > 1:
            limit = ((Decimal(UINT32_MAX) / first).ln() / growth.ln()).to_integral_value(rounding=ROUND_FLOOR)
            out_of_range = first_level + int(limit) + 1
        predecessor_ratio = str(Decimal(predecessors[1]) / Decimal(predecessors[0])) if all(predecessors) else None
        yield {"technology": first_name, "predecessor_prices": predecessors, "predecessor_ratio": predecessor_ratio,
               "first_step_ratio": str(first / Decimal(predecessors[-1])) if predecessors[-1] else None,
               "price_expression": unit.get("count_formula", unit.get("count")),
               "prices_before_native_rounding": {level: str(first * growth ** (level - first_level))
                   for level in (first_level, first_level + 1, first_level + 5, first_level + 10) if level <= cap},
               "cumulative_first_eleven_units": str(sum(first * growth ** offset
                   for offset in range(min(11, cap - first_level + 1)))),
               "first_price_above_uint32": out_of_range if out_of_range and out_of_range <= cap else None,
               "seconds_per_unit": unit["time"], "science_per_unit": unit["ingredients"], "effects": row["effects"]}


def input_rows(family, target, scenario):
    prefix, start, rows = native_chain_rows(family, target)
    _, last, _, _, _ = FAMILIES[family]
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
    elif scenario in {"multi-stage", "wrong-anchor", "forward-prerequisite", "numeric-alias", "after-infinite"}:
        name = f"{prefix}-{start}"
        if scenario == "numeric-alias":
            name = f"{prefix}-0{start}"
        rows[name] = deepcopy(anchor)
        rows[name].update(name=name, prerequisites=[anchor["name"]])
        rows[name]["unit"]["count"] = last + 200
        if scenario == "multi-stage":
            following = f"{prefix}-{start + 1}"
            rows[following] = deepcopy(rows[name])
            rows[following].update(name=following, prerequisites=[name])
            rows[following]["unit"]["count"] = last + 400
        elif scenario == "wrong-anchor":
            rows[name]["prerequisites"] = ["automation-science-pack"]
        elif scenario == "forward-prerequisite":
            rows[name]["prerequisites"].append(f"{prefix}-{start + 1}")
        elif scenario == "after-infinite":
            anchor["max_level"] = "infinite"
    elif scenario == "missing-root":
        del rows[f"{prefix}-1"]
    elif scenario == "short-chain":
        del rows[anchor["name"]]
    elif scenario == "exhausted":
        anchor["max_level"] = 4294967294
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
      local boundary=prefix.."-"
      for name in pairs(data.raw.technology)do
        if name:sub(1,#boundary)==boundary and name:sub(#boundary+1):match("^%d+$")
            and foreign_rows[name]==nil then data.raw.technology[name]=nil end
      end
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
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--lua-runtime-dir", type=Path)
    mode.add_argument("--cost-dump", type=Path, help="Read nominal continuation prices from a native data-raw dump")
    parser.add_argument("--cost-map", metavar="TARGET",
                        help="List stock family declarations and setting defaults for a targets/editions.json ID")
    parser.add_argument("--space-age", action="store_true", help="Select the Space Age cost map")
    parser.add_argument("--compare-dump", type=Path,
                        help="Compare every selected cost-map price and time against a stock data-raw dump")
    parser.add_argument("--details", action="store_true", help="Include every refusal's first diagnostic line")
    args = parser.parse_args()
    if (args.space_age or args.compare_dump) and not args.cost_map:
        parser.error("--space-age and --compare-dump require --cost-map")
    if args.cost_map and (args.cost_dump or args.details):
        parser.error("--cost-map requires --lua-runtime-dir and cannot be combined with --cost-dump or --details")
    if args.cost_dump:
        with args.cost_dump.open(encoding="utf-8") as capture:
            print(json.dumps(list(audit_costs(json.load(capture)["technology"])), indent=2))
        return
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime

    if args.cost_map:
        try:
            families = cost_map(LuaRuntime, args.cost_map, space_age=args.space_age)
            result = {"target": args.cost_map, "space_age": args.space_age, "scope": "stock declarations",
                      "native_execution": False}
            if args.compare_dump:
                raw = args.compare_dump.read_bytes()
                result.update(compare_cost_map(families, json.loads(raw)["technology"]),
                              dump_sha256=hashlib.sha256(raw).hexdigest())
            else:
                result["families"] = families
        except ValueError as error:
            parser.error(str(error))
        print(json.dumps(result, indent=2, sort_keys=True))
        return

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
