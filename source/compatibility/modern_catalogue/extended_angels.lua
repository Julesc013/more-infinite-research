-- Extended Angels 0.7.0 replaces these Bob recipes with named sintering
-- routes. Item identities stay unchanged; recipes and unlock owners do not.
-- Shared Bob/Angel construction and preflight consume the same bindings.
return {
  ["tungsten-carbide"] = {
    recipe="angels-plate-tungsten-carbide", owner="angels-tungsten-carbide-smelting-1",
    ingredients={{type="item", name="angels-powder-tungsten-carbide", amount=12}},
    results={{type="item", name="tungsten-carbide", amount=12}},
  },
  ["bob-copper-tungsten-alloy"] = {
    recipe="angels-molten-copper-tungsten-smelting-1", owner="angels-copper-tungsten-smelting-1",
    ingredients={{type="item", name="angels-powder-copper-tungsten", amount=4}},
    results={{type="item", name="bob-copper-tungsten-alloy", amount=4}},
  },
}
