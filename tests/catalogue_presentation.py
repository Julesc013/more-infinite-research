"""Explicit presentation changes over independent published catalogue rows."""


BASE_LITERAL_TITLES = {
    "recipe-prod-research_mining_drill-1": ("research_mining_drill", "electric-mining-drill"),
    "recipe-prod-research_walls-1": ("research_walls", "stone-wall"),
}


def expected_worker_speed_setting_order(captured):
    """Keep the published cap descriptor except its reviewed display grouping."""
    if (captured.get("name") != "mir-max-level-worker-robots-speed"
            or captured.get("order") != "a-1-015"):
        raise AssertionError("published worker speed cap is not the reviewed presentation input")
    return {**captured, "order": "b-050-worker-robot-speed-base-worker-robots-speed-4"}


def expected_setting_presentation(row):
    """Allow only the named display changes over the published descriptors."""
    name = row["name"]
    if name == "mir-max-level-worker-robots-speed":
        return expected_worker_speed_setting_order(row)
    if not name.endswith("-research_material_platinum"):
        return row
    old = ["", ["description.productivity-bonus"], ": ", ["item-name.bob-platinum-plate"]]
    translated = ["?", old, ["technology-name.more-infinite-research.research_material_platinum"]]
    expected = dict(row)
    for field in ("localised_name", "localised_description"):
        if row[field][1:] != [old]:
            raise AssertionError(f"unexpected published platinum argument: {name}/{field}")
        expected[field] = [row[field][0], translated]
    return expected


def expected_base_presentation_rows(captured_rows):
    """Keep captured rows intact and apply only the reviewed LocalisedStrings."""
    expected = dict(captured_rows)
    for technology, (title, former_item) in BASE_LITERAL_TITLES.items():
        row = captured_rows.get(technology, {})
        title_key = "technology-name.more-infinite-research." + title
        if row.get("localised_name") != [title_key, ["item-name." + former_item]]:
            raise AssertionError(f"captured Base presentation changed: {technology}")
        expected[technology] = {**row, "localised_name": [title_key]}

    drill_id = "recipe-prod-research_mining_drill-1"
    expected[drill_id] = expected_drill_extraction_row(expected[drill_id])
    return expected


def expected_drill_extraction_row(captured):
    """Add the reviewed extraction guidance to the captured recipe description."""
    generic_description = ["technology-description.more-infinite-research.recipe_productivity"]
    if captured.get("localised_description") != generic_description:
        raise AssertionError("published oracle changed its captured mining drill description")
    return {**captured, "localised_description": [
        "", generic_description, " ", ["technology-description.more-infinite-research.mining_drill_extraction"],
    ]}
