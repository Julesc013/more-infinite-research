"""Report observed research outcomes in existing host worlds.

Run on the unchanged and proposed checkouts separately. A successful probe
can report rejected imports, ineffective switches and preflight errors. It
does not assert those results as correct or run a Factorio executable.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import test_angel_f210_pipeline as angel
import test_bob_angel_f210_pipeline as combined
import test_worker_storage_continuation as worker
from generator_world import native_chain_rows


def worker_rows(target, start, ranged):
    family = "worker-robots-storage"
    _, _, rows = native_chain_rows(family, target)
    if start is None:
        return rows
    rows.update(worker.finite_chain(start))
    finite = [(i, i) for i in range(1, start)]
    if ranged:
        finite = [(1, 2), (3, 4)] if start == 5 else [(1, start - 1)]
    selected, previous = {}, None
    for first, last in [*finite, (start, "infinite")]:
        name = f"{family}-{first}"
        rows[name].update(max_level=last, prerequisites=[previous] if previous else [])
        selected[name], previous = rows[name], name
    return selected


def worker_imports():
    case = worker.WorkerStorageContinuationTests()
    changes = {
        "missing predecessor": "route.predecessor=nil",
        "overlap": "route.finite[1].max_level=2",
        "missing history": "route.finite={}",
        "finite endpoint": "native_prototypes[route.technology].max_level=4",
        "lost prerequisite": "native_prototypes[route.technology].prerequisites={}",
        "changed creator": 'foreign_rows[route.technology]=nil; native_creators[route.technology]="more-infinite-research"',
        "generic past four": "transport.worker_storage=nil; transport.worker_default_split=nil",
    }
    for target in ("f200", "f210"):
        jobs = [(start, enabled, ranged, None) for start in (None, 1, 2, 3, 4, 5)
                for enabled in (True, False) for ranged in ((False, True) if start in (3, 4, 5) else (False,))]
        jobs.extend((5 if change == "generic past four" else 4, True, False, change) for change in changes)
        for start, enabled, ranged, change in jobs:
            rows = worker_rows(target, start, ranged)
            lua = case.stage(rows, target, {"mir-enable-worker-robots-storage": enabled})
            for level in range(1, 4):
                name = f"worker-robots-storage-{level}"
                if name not in rows:
                    lua.globals().data.raw.technology[name] = None
            case.pipeline(lua)
            case.runtime(lua)
            lua.execute('''
                storage, defines = {}, {events={}}
                remote, commands = {interfaces={}, add_interface=function() end}, {add_command=function() end}
                script.on_event, script.on_nth_tick = function() end, function() end
                script.on_init = function(f) init=f end
                script.on_load = function(f) reload=f end
                script.on_configuration_changed = function(f) configure=f end
                transport = prototypes.mod_data["more-infinite-research-native-adoptions"].data
                route = transport.continuations["worker-robots-storage"]
            ''')
            if change:
                lua.execute(changes[change])
            ok, message = lua.execute('''
                local ok, message = pcall(dofile, player_root.."/control.lua")
                if ok then assert(init and reload and configure) end
                return ok, tostring(message)
            ''')
            yield dict(target=target, external_start=start, enabled=enabled, ranged=ranged,
                       endpoint=lua.globals().route.technology, owned=lua.globals().route.owned,
                       changed=change, dedicated=lua.globals().transport.worker_storage is not None, imported=ok,
                       error=None if ok else message.splitlines()[0])


def material_switches():
    case = combined.BobAngelF210PipelineTests()
    case.setUpClass()
    families = ["research_material_" + key for key in combined.BOB_ANGEL_MATERIAL_FAMILIES]
    enabled = {"ips-enable-" + family: True for family in families}
    for profile in ("base", "space_age"):
        lua = case.stage(profile, startup=enabled)
        baseline, settings = case._rows(lua), case._setting_rows(lua)
        reasons = lua.execute('''
            local by_family = {}
            local force = {technologies=data.raw.technology}
            local streams = require("runtime.configuration").streams
            local availability = require("presentation.availability")
            for _,row in ipairs(availability.rows(mods,require("platform.target"),force,nil,streams)) do
                by_family[row.family] = row.reason
            end
            return by_family
        ''')
        for family in families:
            fields = [settings[prefix + family] for prefix in combined.MATERIAL_SETTING_PREFIXES]
            other = case._rows(case.stage(profile, startup={**enabled, "ips-enable-" + family: False}))
            yield dict(profile=profile, family=family, visible=sum(not row.get("hidden") for row in fields),
                       reason=reasons[family], changed=sorted(name for name in baseline.keys() | other.keys()
                                                              if baseline.get(name) != other.get(name)))


def angel_routes():
    case = angel.AngelF210PipelineTests()
    case.setUpClass()
    fish = "angels-liquid-fish-oil-refining"
    for profile in ("base", "space_age"):
        for change in ("unchanged", "missing", "enabled", "allow", "deny", "no results", "amount",
                       "hidden", "zero probability", "fully ignored", "mineral only", "both allowed"):
            raw = deepcopy(case.context["cases"][profile]["raw"])
            recipe = raw["recipe"][fish]
            result = next(row for row in recipe["results"] if row["name"] == "lubricant")
            if change == "missing":
                del raw["recipe"][fish]
            elif change in ("enabled", "hidden"):
                recipe[change] = True
            elif change in ("allow", "deny", "both allowed"):
                recipe["allow_productivity"] = change != "deny"
            elif change == "no results":
                del recipe["results"]
            elif change == "amount":
                result["amount"] += 1
            elif change == "zero probability":
                result["probability"] = 0
            elif change == "fully ignored":
                result["ignored_by_productivity"] = result["amount"]
            if change in ("mineral only", "both allowed"):
                raw["recipe"]["angels-mineral-oil-lubricant"]["allow_productivity"] = True
            targets = None
            try:
                lua = case.stage(profile, raw_override=raw)
                row = lua.globals().data.raw.technology["recipe-prod-research_lubricant_productivity-1"]
                targets = sorted(effect.recipe for effect in row.effects.values()
                                 if effect.type == "change-recipe-productivity") if row and row.effects else []
                error = None
            except LuaError as exc:
                error = str(exc).splitlines()[0]
            yield dict(profile=profile, change=change, error=error, lubricant_targets=targets)


if __name__ == "__main__":
    probes = {"worker": worker_imports, "materials": material_switches, "angel": angel_routes}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    parser.add_argument("case", choices=probes)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaError, LuaRuntime

    worker.LuaRuntime = combined.LuaRuntime = angel.LuaRuntime = LuaRuntime
    for observation in probes[args.case]():
        print(json.dumps(observation, sort_keys=True))
