"""MIG-01 controls for the recovered fallback data-boundary failures.

These expose identity/startup gaps before native earned/partial/queue tests.
They do not emulate engine persistence or prescribe a credit implementation.
Original red receipts remain preserved. These are host boundary controls,
not engine persistence, pending-work or release-acceptance evidence.
"""
import argparse
from pathlib import Path
import sys
import unittest

import native_family_product_world as fixture
import test_sif_retained_manufacturing as sif
from generator_world import lua_table

ROOT = Path(__file__).resolve().parents[1]


class FallbackStateBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.product_producer = fixture.read_product_producer(ROOT)

    def test_clearing_cost_override_retains_the_previously_public_identity(self):
        for family in fixture.OWNERS:
            with self.subTest(family=family):
                source = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, uncovered=True, combined=True)
                source.pipeline()
                name = "recipe-prod-" + family + "-1"
                self.assertIsNotNone(source.lua.globals().data.raw.technology[name])
                destination = fixture.boot_native_owner_fallback(
                    LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
                    family=family, uncovered=True, combined=True)
                destination.lua.globals().family = family
                destination.lua.execute('''
                  for _,row in ipairs(require("research.settings").prototypes()) do
                    if row.name=="ips-cost-base-"..family
                      or row.name=="ips-cost-linear-increment-"..family
                      or row.name=="ips-cost-growth-"..family then
                      settings.startup[row.name].value=row.default_value
                    end
                  end
                ''')
                destination.pipeline()
                self.assertIsNotNone(destination.lua.globals().data.raw.technology[name],
                    "engine loading cannot preserve earned/partial/queued state for an omitted prior MIR identity")

    def test_sif_paid_identities_and_uncovered_fallback_can_compose(self):
        family = "research_processing_unit"
        case = fixture.boot_native_owner_fallback(
            LuaRuntime, source_root=ROOT / "source", producer=self.product_producer,
            family=family, uncovered=True, combined=True)
        sif.LuaRuntime = LuaRuntime
        paid = sif.SIFRetainedManufacturingTests()
        paid.setUp()
        case.lua.globals().paid_raw = lua_table(case.lua, paid.raw)
        case.lua.execute('''
          local target=require("platform.target")
          target.id,target.factorio_version,target.minimum_base="f200","2.0","2.0.77"
          target.cargo_research,target.productivity_ignores_stats=false,true
          target.recipe_probability,target.receiver_limits="probability",false
          mods={base="2.0.77",["space-age"]="2.0.77",["space-is-fake"]="1.0.60",["cr-commons"]="1.0.27"}
          for kind,rows in pairs(paid_raw) do
            data.raw[kind]=data.raw[kind] or {}
            for name,row in pairs(rows) do data.raw[kind][name]=row end
          end
          data.raw.technology["processing-unit-productivity"].unit.count_formula="1000 + 100 * L^2"
        ''')
        before = case.owner_rows()
        case.pipeline()
        self.assertEqual(before, case.owner_rows())
        for row in sif.EXPECTED["rows"]:
            self.assertIsNotNone(case.lua.globals().data.raw.technology[row["id"]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    unittest.main(argv=[sys.argv[0]])
