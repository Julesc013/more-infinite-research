-- Exact F210 Py HighTech data delta.  This table is intentionally inert:
-- profile selection, raw preflight, collection, and publication stay with the
-- shared Py adapters.
return {
  breeding_required_target_additions = {"xeno-rc-breeding"},
  exact_product_targets = {
    research_plastic = {"aromatics-to-plastic", "nylon-plastic", "plastic-bar-02", "plastic2", "plastic3", "plastics-mk03"},
    research_steel = {"steel-plate"},
  },
  retained_disabled_identities = {
    research_batteries = {available=false, effects={}},
  },
  additions = {
    {
      key="research_lithium", family="research_lithium", kind="productivity",
      science="science_automation_logistic_chemical_production", prerequisites={},
      effects={{recipe="lithium", scale=0.5}},
      icon="__pyalternativeenergygraphics__/graphics/technology/lithium-processing.png", icon_size=128,
      overlay="__core__/graphics/icons/technology/constants/constant-recipe-productivity.png",
      localised_name={"technology-name.more-infinite-research.research_lithium", {"technology-name.lithium-processing"}},
      localised_description={"technology-description.more-infinite-research.recipe_productivity"},
      order="p[research_lithium]",
    },
  },
  py_productivity = {
    mod = "py_productivity",
    exact_product_targets = {
      research_copper = {"copper-plate", "copper-plate-1", "copper-plate-4", "low-grade-smelting-copper"},
      research_copper_cable = {"copper-cable"},
      research_engine = {"engine-unit", "engine-unit-2"},
      research_gears = {"iron-gear-wheel"},
      research_iron = {"iron-oxide-smelting", "iron-plate", "iron-plate-1", "low-grade-smelting-iron"},
      research_iron_sticks = {"cage-recycle-into-titanium", "iron-stick"},
      research_plastic = {"aromatics-to-plastic", "nylon-plastic", "plastic-bar-02", "plastic2", "plastic3", "plastics-mk03"},
      research_steel = {"steel-plate"},
      research_sulfur = {"bitumen-to-sulfur", "cadaveric-to-sulfur", "calcinate-separation", "extract-ammonia-scrude",
        "extract-nitrogen-scrude", "extract-olefin-scrude", "extract-sulfur", "fawogae-to-sulfur", "molybdenum-oxide",
        "oleo-heavy", "outlet-gas-02", "outlet-gas-03", "yaedol-to-sulfur"},
    },
  },
}
