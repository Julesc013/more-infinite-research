"""Independent player-facing trial values for the four Bob Electronics offers."""

PRODUCTS = {
    "research_bob_wooden_board": ("bob-wooden-board", "electronics", 200, 200, 30, .02),
    "research_bob_basic_circuit_board": ("bob-basic-circuit-board", "electronics", 200, 200, 30, .02),
    "research_bob_multi_layer_circuit_board": (
        "bob-multi-layer-circuit-board", "bob-advanced-processing-unit", 1000, 500, 60, .05,
    ),
    "research_bob_advanced_processing_unit": (
        "bob-advanced-processing-unit", "bob-advanced-processing-unit", 1000, 500, 60, .05,
    ),
}
OFFER_IDS = {f"recipe-prod-{family}-1" for family in PRODUCTS}


def check_default_offers(case, technologies):
    for family, (recipe, owner, base, step, time, effect) in PRODUCTS.items():
        row = technologies[f"recipe-prod-{family}-1"]
        label = ["", ["description.productivity-bonus"], ": ", [f"item-name.{recipe}"]]
        packs = ["automation-science-pack", "logistic-science-pack"]
        if owner != "electronics":
            packs += ["chemical-science-pack", "production-science-pack"]
        case.assertEqual(label, row["localised_name"])
        case.assertEqual(1, row["level"])
        case.assertEqual("infinite", row["max_level"])
        case.assertTrue(row.get("enabled", True))
        case.assertFalse(row.get("hidden", False))
        case.assertEqual(packs + [owner], row["prerequisites"])
        case.assertEqual({
            "count_formula": f"{base}+{step}*(L-1)", "time": time,
            "ingredients": [[pack, 1] for pack in packs],
        }, row["unit"])
        case.assertEqual([{"type": "change-recipe-productivity", "recipe": recipe, "change": effect}], row["effects"])


def check_default_settings(case, settings):
    defaults = {}
    for family, (recipe, _owner, base, step, time, effect) in PRODUCTS.items():
        name = ["", ["description.productivity-bonus"], ": ", [f"item-name.{recipe}"]]
        for prefix, value in {
            "ips-enable-": True, "ips-cost-base-": base, "ips-cost-linear-increment-": step,
            "ips-cost-growth-": 1, "ips-max-level-": 0, "ips-research-time-": time,
            "ips-effect-per-level-": effect * 100,
        }.items():
            key = prefix + family
            row = settings[key]
            case.assertEqual(value, row["default_value"], key)
            case.assertEqual(name, row["localised_name"][1], key)
            case.assertFalse(row.get("hidden", False), key)
            defaults[key] = row
    return defaults
