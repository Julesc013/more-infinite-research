"""Pure Lua 5.2 controls for the bounded MIR 5 Library model, not native GUI evidence."""
import argparse
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class LibraryModelTests(unittest.TestCase):
    def test_bob_core_gate_and_availability_preserve_named_selection_cases(self):
        facts = json.loads((ROOT / "tests/fixtures/bob-core-f210-captured-facts.json").read_bytes())
        # Supply independent captured names as Lua literals, not candidate output.
        self.lua.execute("core_selection={" + ",".join(
            f"[{json.dumps(name)}]={json.dumps(version)}" for name, version in facts["required_mods"].items()
        ) + "}")
        self.lua.globals().expected_core_omissions = len(facts["withheld_families"])
        self.lua.execute(r'''
          local gate = require("compatibility.bob_core_profile")
          local availability = require("presentation.availability")
          local target = require("platform.target")
          local prior = {target.id, target.factorio_version, target.minimum_base, target.recipe_productivity}
          local cases = {
            {name="captured", selected=true},
            {name="reskin", addition="unrelated-reskin", selected=true},
            {name="asset", addition="Krastorio2Assets", selected=true},
            {name="missing-bobtech", removal="bobtech", selected=false},
            {name="missing-space-age", removal="space-age", selected=false},
            {name="Angel", addition="angelsbioprocessing", selected=false},
            {name="Angel-with-raised-metadata", addition="angelsbioprocessing", minimum="2.1.24", selected=false},
            {name="partial-before-overhaul", removal="bobtech", addition="Krastorio2", selected=false},
            {name="Krastorio", addition="Krastorio2", error="unsupported overhaul selection"},
            {name="Py", addition="pycoalprocessing", error="unsupported overhaul selection"},
            {name="raised-metadata", minimum="2.1.24", selected=true},
            {name="raised-metadata-overhaul", minimum="2.1.24", addition="Krastorio2", error="unsupported overhaul selection"},
            {name="wrong-target", target="f200", selected=false},
            {name="wrong-line", line="2.0", selected=false}
          }
          local force = {technologies=setmetatable({}, {
            __pairs=function() error("Availability enumerated technology catalogue") end,
            __newindex=function() error("Availability wrote a technology") end
          })}
          for _, case in ipairs(cases) do
            target.id,target.factorio_version,target.minimum_base,target.recipe_productivity =
              case.target or "f210",case.line or "2.1",case.minimum or "2.1.23",true
            local active = {}
            for name, version in pairs(core_selection) do active[name]=version end
            if case.removal then active[case.removal]=nil end
            if case.addition then active[case.addition]="present" end
            local ok, selected = pcall(gate.applies, active)
            if case.error then
              assert(not ok and selected:find(case.error,1,true),case.name)
            else assert(ok and selected==case.selected,case.name) end
            local rows=availability.rows(active,target,force,"material")
            assert(#rows==(case.selected and expected_core_omissions or 0),case.name)
            for _, row in ipairs(rows) do assert(row.reason=="not-available-in-bob-core-profile") end
            for name, version in pairs(core_selection) do
              assert(active[name]==(name~=case.removal and version or nil),case.name)
            end
            if case.addition then assert(active[case.addition]=="present") end
          end
          target.id,target.factorio_version,target.minimum_base,target.recipe_productivity =
            prior[1],prior[2],prior[3],prior[4]
        ''')

    def test_benefit_captions_use_native_labels_and_correct_percent_or_count_units(self):
        self.lua.execute('''
          local effects=require("presentation.library_effects")
          for _,kind in ipairs{"laboratory-speed","laboratory-productivity","worker-robot-battery",
            "worker-robot-speed","character-crafting-speed","character-mining-speed",
            "character-running-speed","mining-drill-productivity-bonus","train-braking-force-bonus",
            "artillery-range"} do
            local effect={type=kind,modifier=.15}
            local caption=effects.caption(effect)
            assert(caption[1]=="" and caption[2][1]=="gui-bonus."..kind and caption[4]=="+15%")
            assert(effect.type==kind and effect.modifier==.15 and effect.caption==nil)
          end
          for _,kind in ipairs{"worker-robot-storage","character-inventory-slots-bonus",
            "character-logistic-trash-slots","character-reach-distance","character-build-distance",
            "character-resource-reach-distance","character-item-drop-distance",
            "character-item-pickup-distance","character-loot-pickup-distance",
            "character-health-bonus","bulk-inserter-capacity-bonus","inserter-stack-size-bonus",
            "maximum-following-robots-count"} do
            local caption=effects.caption({type=kind,modifier=2})
            assert(caption[2][1]=="gui-bonus."..kind and caption[4]=="+2")
          end
          assert(effects.caption({type="laboratory-speed",modifier=-.15})[4]=="-15%")
          assert(effects.caption({type="worker-robot-storage",modifier=0})[4]=="+0")
        ''')

    def test_benefit_captions_retain_ammo_turret_and_scripted_effect_meaning(self):
        self.lua.execute('''
          local effects=require("presentation.library_effects")
          local gun=effects.caption({type="gun-speed",ammo_category="cannon-shell",modifier=1.5})
          assert(gun[2][1]=="?" and gun[2][2][1]=="ammo-category-name.cannon-shell")
          assert(gun[4][1]=="gui-bonus.shooting-speed-bonus" and gun[6]=="+150%")
          local damage=effects.caption({type="ammo-damage",ammo_category="mortar-bomb",modifier=.25})
          assert(damage[2][3]=="mortar-bomb" and damage[4][1]=="gui-bonus.damage-bonus"
            and damage[6]=="+25%")
          local turret=effects.caption({type="turret-attack",turret_id="gun-turret",modifier=.3})
          assert(turret[2][2][1]=="entity-name.gun-turret" and turret[6]=="+30%")
          local description={"modifier-description.more-infinite-research.agricultural_growth_speed","10"}
          local scripted={type="nothing",effect_description=description}
          assert(effects.caption(scripted)==description and scripted.type=="nothing")
          local recipe=effects.caption({type="change-recipe-productivity",recipe="gears",change=.1})
          assert(recipe[1]=="mir-browser.productivity-increment" and recipe[2]=="10")
          local negative=effects.caption({type="change-recipe-productivity",recipe="gears",change=-.1})
          assert(negative[2][1]=="gui-bonus.productivity-bonus" and negative[4]=="-10%")
        ''')

    def test_authored_space_age_and_historical_capacity_benefits_use_count_units(self):
        self.lua.execute('''
          local effects=require("presentation.library_effects")
          local distance=effects.caption({type="max-cargo-bay-unloading-distance",modifier=10})
          assert(distance[2][1]=="technology-name.more-infinite-research.research_cargo_bay_unloading_distance"
            and distance[4]=="+10")
          local pads=effects.caption({type="cargo-landing-pad-count",modifier=1})
          assert(pads[2][1]=="technology-name.more-infinite-research.research_cargo_landing_pad_count"
            and pads[4]=="+1")
          local stack=effects.caption({type="stack-inserter-capacity-bonus",modifier=2})
          assert(stack[2][1]=="?" and stack[2][2][1]=="gui-bonus.stack-inserter-capacity-bonus"
            and stack[2][3][1]=="gui-bonus.bulk-inserter-capacity-bonus" and stack[4]=="+2")
        ''')

    def test_unknown_or_invalid_effects_do_not_invent_a_benefit(self):
        self.lua.execute('''
          local effects=require("presentation.library_effects")
          for _,effect in ipairs{{type="future-foreign-effect",modifier=.1},
            {type="laboratory-speed",modifier=0/0},{type="laboratory-speed",modifier=math.huge},
            {type="laboratory-speed",modifier=1e308},{type="worker-robot-storage",modifier="2"},
            {type="gun-speed",modifier=.1},{type="turret-attack",modifier=.1},
            {type="change-recipe-productivity",change=math.huge}} do
            assert(effects.caption(effect)==nil)
          end
        ''')

    def test_scripted_detail_retains_its_authored_description_without_numeric_variant_reads(self):
        self.lua.execute('''
          local id="recipe-prod-research_gears-1"
          local description={"modifier-description.more-infinite-research.spoilage_preservation","10"}
          local effect=setmetatable({type="nothing",effect_description=description},
            {__index=function(_,key) error("invalid scripted-effect field: "..tostring(key)) end})
          local native=technology(id,{effects={effect}})
          local force={technologies={[id]=native},research_queue={}}
          local detail=assert(model.detail(force,{{id=id,family="mir"}},{selected=id}))
          assert(detail.effects_complete and #detail.effects==1)
          assert(detail.effects[1].type=="nothing" and detail.effects[1].effect_description~=description)
          assert(detail.effects[1].effect_description[1]==description[1]
            and detail.effects[1].effect_description[2]=="10")
          detail.effects[1].effect_description[2]="mutated"
          assert(description[2]=="10","detail aliases a native effect's localized table")
          assert(detail.effects[1].modifier==nil and detail.effects[1].ammo_category==nil)
          assert(native.prototype.effects[1]==effect and native.level==1)
        ''')

    def test_scripted_descriptions_refuse_unbounded_or_cyclic_text_without_aliasing(self):
        self.lua.execute('''
          local id="recipe-prod-research_gears-1"
          local cycle={""}; cycle[2]=cycle
          local large={"",string.rep("x",65537)}
          for _,description in ipairs{cycle,large} do
            local native=technology(id,{effects={{type="nothing",effect_description=description}}})
            local detail=assert(model.detail({technologies={[id]=native},research_queue={}},
              {{id=id,family="mir"}},{selected=id}))
            assert(not detail.effects_complete and detail.effects[1].effect_description==nil)
            assert(native.prototype.effects[1].effect_description==description)
          end
        ''')

    def test_data_stage_identity_lookup_does_not_select_a_runtime_catalogue(self):
        self.lua.execute('''
          script, mods = nil, {}
          package.loaded["research.catalogue"] = nil
          local modern = require("compatibility.modern_catalogue")
          modern.select = function() error("data identity lookup selected runtime metadata") end
          local catalogue = require("research.catalogue")
          assert(catalogue.gear_id() == "recipe-prod-research_gears-1")
        ''')

    def test_runtime_catalogue_passes_foreign_technology_map_to_pure_declarations(self):
        self.lua.execute('''
          script, mods = {active_mods={base="2.1.23", foreign="1.0.0",
            ["more-infinite-research"]="5.0.21001"}}, nil
          prototypes = {technology={ ["braking-force-8"]={owner="foreign"} },
            get_history=function(kind, name)
              assert(kind == "technology" and name == "braking-force-8")
              return {created="foreign", changed={"more-infinite-research"}}
            end}
          package.loaded["research.catalogue"] = nil
          package.loaded["runtime.catalogue"] = nil
          local catalogue = require("runtime.catalogue")
          local ids = {}
          for _, row in ipairs(catalogue.declared()) do ids[row.id] = true end
          assert(not ids["braking-force-8"], "runtime adapter retained an already-owned native id")
          assert(ids["research-speed-7"], "runtime adapter omitted an unrelated MIR continuation")
        ''')

    def test_runtime_catalogue_requires_and_invokes_pure_prepare_at_control_parse(self):
        self.lua.execute('''
          local prepared, declared = 0, 0
          package.preload["research.catalogue"] = function()
            return {
              prepare = function(foreign, withheld, finite_speed, worker, split)
                prepared = prepared + 1
                assert(foreign == nil and withheld == nil and finite_speed == false
                  and worker == nil and split == nil)
              end,
              inactive_plates = function()
                assert(prepared == 1, "inactive stages must come from the prepared catalogue")
                return {}
              end,
              declared = function()
                declared = declared + 1
                return {{id="prepared-row", settings={"prepared-setting"}}}
              end
            }
          end
          script, mods, prototypes, game = {active_mods={base="2.1.23"}}, nil, nil, nil
          package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
          local runtime = require("runtime.catalogue")
          assert(prepared == 1 and declared == 0, "prepare must be exactly control-parse work")
          local first = runtime.declared()
          assert(declared == 1 and first[1].id == "prepared-row")
          first[1].id, first[1].settings[1] = "foreign", "foreign"
          local second = runtime.declared()
          assert(declared == 2 and second[1].id == "prepared-row" and second[1].settings[1] == "prepared-setting")
        ''')

        self.lua.execute('''
          local declared = 0
          package.preload["research.catalogue"] = function()
            return {declared=function() declared = declared + 1; error("must not declare") end}
          end
          script, mods, prototypes, game = {active_mods={base="2.1.23"}}, nil, nil, nil
          package.loaded["research.catalogue"], package.loaded["runtime.catalogue"] = nil, nil
          local ok, message = pcall(require, "runtime.catalogue")
          assert(not ok and tostring(message):find("prepare", 1, true), tostring(message))
          assert(declared == 0, "missing prepare reached declaration work")
        ''')

    def test_real_catalogue_queries_need_no_imports_or_reselection_after_control_parse(self):
        editions = json.loads((ROOT / "targets/editions.json").read_text())["targets"]
        profiles = [
            "library-multiplayer-f200-2077", "library-native-f210", "space-age-f210-2123",
            "k2-base-f200-2077", "k2so-f210-2123", "bob-angel-f200-2077",
            "bob-core-f210-2123", "py-coal-f200-2077",
            "py-alienlife-hightech-f200-2077", "armor-bobwarfare-f200-2077",
            "atan-base-f200-2077", "atan-space-age-f200-2077",
        ]
        with_boards = {
            "bob-angel-full-space-age-f200-2077", "bob-angel-full-base-f210-2123",
            "bob-angel-full-space-age-f210-2123",
        }
        for name in profiles + sorted(with_boards):
            with self.subTest(profile=name):
                profile = json.loads((ROOT / f"tests/profiles/{name}.json").read_text())
                lua = LuaRuntime(unpack_returned_tuples=True)
                lua.globals().player_root = (ROOT / "source").as_posix()
                target_id = "f210" if name == "library-native-f210" else profile["target"]
                target = lua.table_from(editions[target_id])
                target["id"] = target_id
                lua.globals().selected_target = target
                lua.globals().expect_board_omissions = name in with_boards
                lua.globals().selected_mods = lua.table_from({
                    mod["name"]: mod["version"] for mod in profile["mods"] if mod["enabled"]
                })
                lua.execute('''
                  package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
                  package.loaded["platform.target"] = selected_target
                  script, mods = {active_mods=selected_mods}, selected_mods
                  settings = {startup={}}
                  for _, setting in ipairs(require("research.settings").prototypes()) do
                    settings.startup[setting.name] = {value=setting.default_value}
                  end
                  prototypes = {technology={}, recipe={}, get_history=function() return nil end}
                  local modern = require("compatibility.modern_catalogue")
                  local select, selections = modern.select, 0
                  modern.select = function(...)
                    selections = selections + 1
                    return select(...)
                  end
                  local catalogue = require("runtime.catalogue")
                  local available = require("presentation.availability")
                  local parse_selections = selections
                  if expect_board_omissions then
                    require("compatibility.bob_electronics_productivity").definitions = function()
                      error("Availability reconstructed board declarations after control parse")
                    end
                  end
                  -- Factorio refuses even cached require calls in callbacks.
                  require = function(name) error("late runtime import: " .. name) end
                  local first, second = catalogue.declared(), catalogue.declared()
                  assert(parse_selections == 1 and selections == parse_selections,
                    "runtime query rebuilt the authored profile")
                  assert(#first > 1 and #first == #second)
                  assert(first[1].id == "recipe-prod-research_gears-1")
                  first[1].id, first[1].settings[1] = "foreign", "foreign"
                  local third = catalogue.declared()
                  assert(second[1].id == "recipe-prod-research_gears-1"
                    and third[1].id == second[1].id
                    and third[1].settings[1] == "ips-enable-research_gears")
                  assert(package.loaded["research.generator"] == nil)
                  local omissions = catalogue.electronics_availability()
                  assert(#omissions == (expect_board_omissions and 4 or 0))
                  if expect_board_omissions then
                    local rows = available.rows(mods, selected_target, nil, "wooden board", {}, nil, omissions)
                    assert(#rows == 1 and rows[1].status == "withheld")
                    local family = "research_bob_wooden_board"
                    assert(rows[1].family == family)
                    local title = available.localised_name(family, omissions)
                    assert(title[2][1] == "description.productivity-bonus" and title[4][1] == "item-name.bob-wooden-board")
                    local searched = available.filter(rows, "Holzplatine", function(id)
                      return available.localised_name(id, omissions)[4][1] == "item-name.bob-wooden-board"
                    end)
                    assert(#searched == 1 and searched[1].family == family)
                    local effective = {[family]={enabled=false}}
                    assert(#available.rows(mods, selected_target, nil, "wooden board", effective, nil, omissions) == 0)
                    title[4][1] = "foreign"
                    local fresh = catalogue.electronics_availability()
                    assert(available.localised_name(family, fresh)[4][1] == "item-name.bob-wooden-board")
                  end
                ''')

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute('''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          catalogue = require("research.catalogue")
          model = require("presentation.library_model")

          function technology(name, options)
            options = options or {}
            local prerequisite = options.prerequisites or {automation = {name = "automation", researched = true}}
            local effects = options.effects or {{type = "change-recipe-productivity", recipe = "iron-gear-wheel", change = .1}}
            return {
              name = name,
              level = options.level or 1,
              researched = options.researched == true,
              enabled = options.enabled ~= false,
              visible_when_disabled = options.visible_when_disabled == true,
              order = options.order or "p[research_gears]",
              prerequisites = prerequisite,
              prototype = {max_level = options.max_level or 4294967295, effects = effects, hidden = false},
              research_unit_count = options.count or 8000,
              research_unit_count_formula = options.count_formula,
              research_unit_energy = options.energy or 60,
              research_unit_ingredients = options.ingredients or {
                {name = "automation-science-pack", amount = 1},
                {name = "logistic-science-pack", amount = 1}
              }
            }
          end
        ''')


    def test_split_material_stage_keeps_native_maximum_and_effective_cap_separate(self):
        self.lua.execute("""
          local id = "recipe-prod-research_material_tin-1"
          local native = technology(id, {max_level=3})
          local force = {technologies={[id]=native},research_queue={}}
          local stage = {id=id, family="research_material_tin"}
          local function observed(limit)
            local ctx = {cap_provider=function() return {[id]=limit} end}
            local rows = model.rows(force, {stage}, {family="mir"}, {}, ctx)
            assert(#rows == 1 and rows[1].cap == limit and rows[1].max_level == 3)
          end
          observed(2)
          observed(3)
          observed(150)
        """)

    def test_catalogue_is_complete_base_metadata_and_detached(self):
        self.lua.execute('''
          local first, second = catalogue.declared(), catalogue.declared()
          local first_by_id, second_by_id = {}, {}
          local families = {}
          for _, row in ipairs(first) do first_by_id[row.id], families[row.family] = row, true end
          for _, row in ipairs(second) do second_by_id[row.id] = row end
          local gear = first_by_id["recipe-prod-research_gears-1"]
          local science = first_by_id["recipe-prod-research_science_pack_productivity-1"]
          assert(#first == 54 and gear and gear.family == "research_gears" and gear.recipe == "iron-gear-wheel")
          assert(families.research_gears and families["braking-force"])
          assert(first_by_id["braking-force-8"].cap_setting == "mir-max-level-braking-force")
          assert(not families.research_agricultural_growth_speed and not families.research_spoilage_preservation)
          assert(gear.cap_setting == "ips-max-level-research_gears")
          assert(#gear.settings == 7 and gear.settings[1] == "ips-enable-research_gears")
          assert(science and science.family == "research_science_pack_productivity"
            and science.setting == "ips-enable-research_science_pack_productivity"
            and science.cap_setting == "ips-max-level-research_science_pack_productivity"
            and #science.settings == 7)
          gear.settings[1] = "foreign"; gear.id = "foreign"
          assert(second_by_id["recipe-prod-research_gears-1"]
            and second_by_id["recipe-prod-research_gears-1"].settings[1] == "ips-enable-research_gears")
        ''')

    def test_internal_credit_id_metadata_is_exact_and_detached(self):
        self.lua.execute('''
          local expected = {}
          for _, descriptor in ipairs(require("research.legacy_module_credit_definitions").descriptors()) do
            expected[descriptor.id] = true
          end
          expected[require("research.legacy_cannon_credit_definitions").descriptor().id] = true
          expected["mir-worker-storage-preservation-4"] = true
          expected["mir-worker-storage-head-4"] = true
          expected["mir-worker-storage-provider-credit-4"] = true
          expected["mir-k2-imersite-staged-state-1"] = true
          expected["mir-k2-imersite-continuation-state-4"] = true
          expected["mir-native-credit-research_electric_shooting_speed-electric-positive"] = true
          expected["zz-mir-native-credit-research_electric_shooting_speed-electric-negative"] = true
          expected["mir-native-credit-research_electric_shooting_speed-tesla-positive"] = true
          expected["zz-mir-native-credit-research_electric_shooting_speed-tesla-negative"] = true
          local first, second = catalogue.internal_credit_ids(), catalogue.internal_credit_ids()
          local count = 0
          for id, value in pairs(first) do
            assert(value == true and expected[id] == true, "unexpected private credit identity: " .. tostring(id))
            count = count + 1
          end
          assert(count == 13)
          for id in pairs(expected) do assert(first[id] == true and second[id] == true) end
          local changed = "mir-legacy-module-credit-speed-module"
          first[changed] = false
          assert(second[changed] == true and catalogue.internal_credit_ids()[changed] == true,
            "private credit metadata aliases caller state")
          for _, row in ipairs(catalogue.declared()) do
            assert(expected[row.id] == nil, "private credit leaked into authored Library declarations")
          end
        ''')

    def test_availability_is_small_authored_detached_and_checks_only_the_named_lab_owner(self):
        self.lua.execute('''
          local availability = require("presentation.availability")

          local productivity_target = {recipe_productivity = true}
          local base = availability.rows({}, productivity_target, nil, "")
          assert(#base == 2
            and base[1].family == "research_agricultural_growth_speed"
            and base[2].family == "research_spoilage_preservation")
          assert(base[1].status == "not-added" and base[1].reason == "requires-space-age"
            and base[1].required_mod == "space-age" and base[1].technology_id == nil)
          base[1].family, base[1].required_mod = "foreign", "foreign"
          local fresh = availability.rows({}, productivity_target, nil, "")
          assert(fresh[1].family == "research_agricultural_growth_speed"
            and fresh[1].required_mod == "space-age")
          local spoilage = availability.rows({}, productivity_target, nil, "spoilage-preservation")
          assert(#spoilage == 1 and spoilage[1].family == "research_spoilage_preservation")

          local product = {valid = true, prototype = {effects = {
            {type = "laboratory-productivity", modifier = .10000000149}
          }}}
          local force = {
            technologies = setmetatable({["research-productivity"] = product}, {
              __pairs = function() error("availability scanned native technologies") end
            })
          }
          local space_age = { ["space-age"] = "2.1.23" }
          local native = availability.rows(space_age, productivity_target, force, "lab")
          assert(#native == 1 and native[1].family == "research_lab_productivity"
            and native[1].reason == "native-research-productivity"
            and native[1].native_owner == "research-productivity"
            and native[1].technology_id == nil)
          assert(#availability.rows(space_age, productivity_target, force, "spoilage") == 0,
            "active Space Age must not report its two absent-DLC explanations")

          assert(#availability.rows({}, {recipe_productivity = false}, force, "") == 0,
            "historical targets without recipe productivity must not advertise modern omissions")

          product.prototype.effects[1].modifier = .1001
          assert(#availability.rows(space_age, productivity_target, force, "") == 0,
            "a changed named native effect must not invent the laboratory explanation")
          product.prototype.effects = {{type = "laboratory-productivity", modifier = .1}, {type = "other", modifier = .1}}
          assert(#availability.rows(space_age, productivity_target, force, "") == 0,
            "the captured owner contract has exactly one effect")
          force.technologies["research-productivity"] = nil
          assert(#availability.rows(space_age, productivity_target, force, "") == 0,
            "an absent named owner must not be inferred from the wider technology set")
          force.technologies["research-productivity"] = setmetatable({}, {
            __index = function() error("malformed named owner") end
          })
          assert(#availability.rows(space_age, productivity_target, force, "") == 0,
            "a malformed named owner must not escape the bounded availability check")
        ''')

    def test_missing_space_age_availability_respects_effectively_disabled_streams(self):
        # Host-only authored-explanation contract. Use the already-resolved
        # stream map, not raw startup settings or a guessed historical save.
        self.lua.execute(r'''
          local availability = require("presentation.availability")
          local target = {recipe_productivity = true}
          local baseline = availability.rows({}, target, nil, "")
          assert(#baseline == 2 and baseline[1].family == "research_agricultural_growth_speed"
            and baseline[2].family == "research_spoilage_preservation")

          local effective = {
            research_agricultural_growth_speed = {enabled = false},
            research_spoilage_preservation = {enabled = true},
          }
          local rows = availability.rows({}, target, nil, "", effective)
          assert(#rows == 1 and rows[1].family == "research_spoilage_preservation"
            and rows[1].reason == "requires-space-age",
            "disabled agriculture must not be described as withheld by Space Age")
          assert(#availability.rows({}, target, nil, "agricultural", effective) == 0)

          effective.research_agricultural_growth_speed.enabled = true
          effective.research_spoilage_preservation.enabled = false
          rows = availability.rows({}, target, nil, "", effective)
          assert(#rows == 1 and rows[1].family == "research_agricultural_growth_speed",
            "disabled spoilage must not be described as withheld by Space Age")
          assert(#availability.rows({}, target, nil, "spoilage", effective) == 0)

          effective.research_agricultural_growth_speed.enabled = false
          assert(#availability.rows({}, target, nil, "", effective) == 0)
          assert(#availability.rows({}, target, nil, "", nil) == 2,
            "an unknown effective stream is not evidence of a disabled stream")
          assert(#availability.rows({["space-age"] = "2.1.23"}, target, nil, "", effective) == 0)
          assert(effective.research_agricultural_growth_speed.enabled == false
            and effective.research_spoilage_preservation.enabled == false,
            "Availability must never mutate the effective configuration")
        ''')

    def test_native_lab_availability_omits_explicitly_disabled_stream(self):
        # Host-only Availability semantics: the captured native Space Age
        # owner may exist even when MIR's lab-productivity stream is disabled.
        # A disabled stream must not be described as omitted by that owner.
        self.lua.execute(r'''
          local availability = require("presentation.availability")
          local mods = {["space-age"] = "2.1.23"}
          local target = {recipe_productivity = true}
          local native = {
            valid = true,
            prototype = {effects = {{type = "laboratory-productivity", modifier = 0.1}}}
          }
          local technologies = setmetatable({["research-productivity"] = native}, {
            __pairs = function() error("Availability enumerated technology catalogue") end
          })
          local force = {technologies = technologies}
          local enabled = {research_lab_productivity = {enabled = true}}
          local disabled = {research_lab_productivity = {enabled = false}}
          local baseline = availability.rows(mods, target, force, "lab", enabled)
          assert(#baseline == 1 and baseline[1].family == "research_lab_productivity"
            and baseline[1].reason == "native-research-productivity")
          assert(#availability.rows(mods, target, force, "lab", disabled) == 0,
            "explicitly disabled lab stream is not a native-owner omission")
          assert(#availability.rows(mods, target, force, "", disabled) == 0)
          assert(#availability.rows(mods, target, force, "lab", nil) == 1,
            "unspecified stream state must retain its previous explanation")
          assert(#availability.rows(mods, target, force, "lab", {}) == 1)
          assert(#availability.rows(mods, {recipe_productivity = false}, force, "", enabled) == 0)
          assert(enabled.research_lab_productivity.enabled == true
            and disabled.research_lab_productivity.enabled == false
            and technologies["research-productivity"] == native
            and native.prototype.effects[1].modifier == 0.1,
            "Availability must not mutate effective settings or native facts")
        ''')

    def test_availability_never_claims_named_present_research_was_omitted(self):
        # Pure source regression: an authored terminal explanation is not
        # authoritative when the exact technology exists in the force.
        # This does not infer historical work from current/default research.
        self.lua.execute(r'''
          local availability = require("presentation.availability")
          local target = {recipe_productivity = true}
          local ag = "recipe-prod-research_agricultural_growth_speed-1"
          local spoil = "recipe-prod-research_spoilage_preservation-1"
          local lab = "recipe-prod-research_lab_productivity-1"
          local function force_with(technologies)
            return {technologies = setmetatable(technologies, {
              __pairs = function() error("Availability enumerated native technologies") end
            })}
          end
          local present = {valid = true}
          local absent_dlc_force = force_with({[ag] = present})
          local rows = availability.rows({}, target, absent_dlc_force, "")
          assert(#rows == 1 and rows[1].family == "research_spoilage_preservation",
            "a present agriculture technology must not be described as absent")
          absent_dlc_force.technologies[spoil] = present
          assert(#availability.rows({}, target, absent_dlc_force, "") == 0,
            "a present spoilage technology must not be described as absent")
          absent_dlc_force.technologies[ag] = nil
          assert(#availability.rows({}, target, absent_dlc_force, "") == 1
            and availability.rows({}, target, absent_dlc_force, "")[1].family
              == "research_agricultural_growth_speed",
            "the other actually absent identity retains its explanation")
          assert(#availability.rows({}, target, nil, "") == 2,
            "a null-force pure projection retains its historical baseline")
          absent_dlc_force.technologies[ag] = {valid = false}
          assert(#availability.rows({}, target, absent_dlc_force, "") == 1,
            "an invalid named technology is not an existing research identity")

          local native_owner = {valid = true, prototype = {effects = {
            {type = "laboratory-productivity", modifier = 0.1}
          }}}
          local native_force = force_with({["research-productivity"] = native_owner})
          local mods = {["space-age"] = "2.1.23"}
          assert(#availability.rows(mods, target, native_force, "lab") == 1,
            "the exact native owner still explains an actually absent MIR lab")
          native_force.technologies[lab] = present
          assert(#availability.rows(mods, target, native_force, "lab") == 0,
            "an existing MIR lab cannot simultaneously be not-added")
          assert(native_force.technologies[lab] == present
            and native_force.technologies["research-productivity"] == native_owner
            and native_owner.prototype.effects[1].modifier == 0.1,
            "projection must not change native facts")

          local invalid_lab = {valid = false}
          native_force.technologies[lab] = invalid_lab
          local invalid_rows = availability.rows(mods, target, native_force, "lab")
          assert(#invalid_rows == 1 and invalid_rows[1].family == "research_lab_productivity",
            "an invalid named MIR lab retains the valid native owner's explanation")
          assert(native_force.technologies[lab] == invalid_lab and invalid_lab.valid == false,
            "projection must not repair or replace an invalid native object")

          local unreadable_lab = {technologies = setmetatable({
            ["research-productivity"] = native_owner
          }, {
            __index = function(_, name)
              assert(name == lab, "Availability read an unrelated technology")
              error("named MIR lab lookup refused")
            end,
            __pairs = function() error("Availability enumerated native technologies") end,
            __newindex = function() error("Availability mutated native technologies") end
          })}
          assert(#availability.rows(mods, target, unreadable_lab, "lab") == 0,
            "a failed named MIR lab lookup is not proof of omission, even with a valid native owner")
          assert(unreadable_lab.technologies["research-productivity"] == native_owner
            and rawget(unreadable_lab.technologies, lab) == nil
            and native_owner.prototype.effects[1].modifier == 0.1,
            "the unreadable projection must preserve the native owner and missing MIR key")

          local unreadable = {technologies = setmetatable({}, {
            __index = function() error("named technology read refused") end,
            __pairs = function() error("Availability enumerated native technologies") end
          })}
          assert(#availability.rows({}, target, unreadable, "") == 0,
            "a failed named lookup is not proof that a technology is absent")
        ''')

    def test_availability_binds_withheld_materials_to_exact_bob_closures_without_force_mutation(self):
        self.lua.execute('''
          local availability = require("presentation.availability")

          local function locked_force(technologies)
            setmetatable(technologies, {
              __pairs = function() error("availability scanned native technologies") end,
              __newindex = function() error("availability mutated native technologies") end,
            })
            return {technologies = technologies}
          end

          local f200 = {id = "f200", factorio_version = "2.0", minimum_base = "2.0.77", recipe_productivity = true}
          local bob_angel = {
            base = "2.0.77", angelsbioprocessing = true, angelsbioprocessinggraphics = true,
            angelspetrochem = true, angelspetrochemgraphics = true, angelsrefining = true,
            angelsrefininggraphics = true, angelssmelting = true, angelssmeltinggraphics = true,
            bobelectronics = true, boblibrary = true, bobores = true, bobplates = true, bobrevamp = true,
          }
          local empty_force = locked_force({})
          local enabled_streams = {research_material_lead = {enabled = true}}
          local f200_rows = availability.rows(bob_angel, f200, empty_force, "material", enabled_streams)
          assert(#f200_rows == 11 and f200_rows[1].family == "research_material_lead"
            and f200_rows[1].reason == "not-available-in-bob-angel-profile")
          assert(f200_rows[1].emitted_id == nil,
            "availability must return detached player descriptors")
          f200_rows[1].family = "foreign"
          assert(availability.rows(bob_angel, f200, empty_force, "lead", enabled_streams)[1].family == "research_material_lead")

          bob_angel.bobrevamp = nil
          assert(#availability.rows(bob_angel, f200, empty_force, "material", enabled_streams) == 0,
            "an incomplete Bob/Angel closure must not advertise these material explanations")
          bob_angel.bobrevamp = true
          bob_angel["space-age"] = "2.1.23"
          assert(#availability.rows(bob_angel, f200, empty_force, "lead", enabled_streams) == 0,
            "a mixed Bob/Angel closure must not inherit the captured F200 explanation")
          bob_angel["space-age"] = nil

          local present_force = locked_force({["recipe-prod-research_material_lead-1"] = {valid = true}})
          assert(#availability.rows(bob_angel, f200, present_force, "lead", enabled_streams) == 0,
            "a real exact technology must suppress its terminal explanation")
          settings = {startup = { ["ips-enable-research_material_lead"] = {value = false} }}
          assert(#availability.rows(bob_angel, f200, empty_force, "lead", enabled_streams) == 1,
            "Availability must use the supplied effective stream, not a raw setting")
          local disabled_streams = {research_material_lead = {enabled = false}}
          settings.startup["ips-enable-research_material_lead"].value = true
          assert(#availability.rows(bob_angel, f200, empty_force, "lead", disabled_streams) == 0,
            "an effective disabled stream must not receive an omission explanation")

          local f210 = {id = "f210", factorio_version = "2.1", minimum_base = "2.1.23", recipe_productivity = true}
          local bobtech_angel = {
            base = "2.1.23", ["space-age"] = "2.1.23", boblibrary = true, bobores = true,
            bobplates = true, bobelectronics = true, bobtech = true, angelsrefining = true,
            angelsrefininggraphics = true, angelspetrochem = true, angelspetrochemgraphics = true,
            angelssmelting = true, angelssmeltinggraphics = true,
          }
          local f210_rows = availability.rows(bobtech_angel, f210, empty_force, "lead", enabled_streams)
          assert(#f210_rows == 1 and f210_rows[1].family == "research_material_lead"
            and f210_rows[1].reason == "not-available-in-bobtech-angel-profile")
          assert(#availability.rows(bobtech_angel, f210, empty_force, "zinc", enabled_streams) == 0,
            "the F210 explanation list must not invent a family outside its captured withholding")
          f210.minimum_base = "2.1.24"
          local raised_metadata_rows = availability.rows(bobtech_angel, f210, empty_force, "lead", enabled_streams)
          assert(#raised_metadata_rows == 1 and raised_metadata_rows[1].family == "research_material_lead"
            and raised_metadata_rows[1].reason == "not-available-in-bobtech-angel-profile",
            "a declared F210 minimum change must preserve the exact BobTech omission")
          f210.factorio_version = "2.0"
          assert(#availability.rows(bobtech_angel, f210, empty_force, "lead", enabled_streams) == 0,
            "a wrong Factorio line must not reuse the BobTech explanation")
          f210.factorio_version = "2.1"
          bobtech_angel.Krastorio2 = true
          assert(#availability.rows(bobtech_angel, f210, empty_force, "lead", enabled_streams) == 0,
            "an excluded mixed closure must not reuse the BobTech explanation")
          bobtech_angel.Krastorio2 = nil

          assert(next(empty_force.technologies) == nil and present_force.technologies["recipe-prod-research_material_lead-1"] ~= nil,
            "availability must not mutate the force or named technologies")
        ''')

    def test_normalize_preserves_schema_three_defaults_and_copies_view(self):
        self.lua.execute('''
          local hidden = {["recipe-prod-research_gears-1"] = true}
          local view = model.normalize({mode = 9, status = 0, page = 0,
            search = "  Iron_Gear-Wheel  ", family = "research_gears", sort = "other",
            hidden = hidden, selected = "recipe-prod-research_gears-1"})
          assert(view.schema == 3 and view.mode == 1 and view.status == 1 and view.page == 1)
          assert(view.family == "research_gears" and view.sort == "progression" and view.stable_sort == "progression")
          assert(view.search == "iron gear wheel" and view.tab == "research" and view.settings_scope == "research")
          assert(view.hidden["recipe-prod-research_gears-1"] and view.selected == "recipe-prod-research_gears-1")
          hidden["recipe-prod-research_gears-1"] = false
          assert(view.hidden["recipe-prod-research_gears-1"])
          assert(model.normalize({family = "unlisted-authored-family"}).family == "unlisted-authored-family")
          assert(model.normalize({family = string.rep("x", 161)}).family == "mir")
          local availability = model.normalize({tab = "availability", visibility = 3})
          assert(availability.tab == "research" and availability.visibility == 3)
        ''')

    def test_normalize_keeps_bounded_historical_page_and_sort_state(self):
        self.lua.execute('''
          local normalized = model.normalize({page = 30000, sort = "name-desc",
            stable_sort = "native", hidden = {"recipe-prod-research_gears-1"}})
          assert(normalized.page == 30000 and normalized.sort == "name-desc"
            and normalized.stable_sort == "native"
            and normalized.hidden["recipe-prod-research_gears-1"])
          assert(model.normalize({page = 30001}).page == 1)
        ''')

    def test_retained_page_never_slices_or_reorders_the_continuous_library_rows(self):
        self.lua.execute('''
          local technologies = {}
          for index = 1, 25 do
            local id = string.format("page-continuity-%02d", index)
            technologies[id] = technology(id, {order = string.format("p[%02d]", index)})
          end
          local force = {technologies = technologies, research_queue = {}}
          local function ids(page)
            local rows = model.rows(force, {}, {family = "all", sort = "native", page = page}, {})
            local result = {}
            for index, row in ipairs(rows) do result[index] = row.id end
            return table.concat(result, ",")
          end
          local first = ids(1)
          assert(#model.rows(force, {}, {family = "all", sort = "native", page = 1}, {}) == 25)
          assert(ids(2) == first and ids(30000) == first)
          assert(first == "page-continuity-01,page-continuity-02,page-continuity-03,page-continuity-04,page-continuity-05,page-continuity-06,page-continuity-07,page-continuity-08,page-continuity-09,page-continuity-10,page-continuity-11,page-continuity-12,page-continuity-13,page-continuity-14,page-continuity-15,page-continuity-16,page-continuity-17,page-continuity-18,page-continuity-19,page-continuity-20,page-continuity-21,page-continuity-22,page-continuity-23,page-continuity-24,page-continuity-25")
        ''')

    def test_hidden_input_budget_counts_visited_entries_including_rejected_values(self):
        self.lua.execute('''
          local visits = 0
          local hostile = setmetatable({}, {
            __pairs = function()
              local index = 0
              return function()
                index, visits = index + 1, visits + 1
                if visits > 129 then error("hidden input was scanned past its visit budget") end
                if index <= 200 then return "invalid-hidden-" .. index, false end
              end
            end
          })
          local normalized = model.normalize({hidden = hostile})
          -- `pairs` makes one final iterator call to observe termination;
          -- exactly 128 hostile entries were inspected.
          assert(next(normalized.hidden) == nil and visits == 129)
        ''')

    def test_default_mir_view_does_not_enumerate_foreign_catalogue(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {level = 10})
          local unrelated = technology("foreign-unrelated", {order = "a[foreign]"})
          local technologies = setmetatable({[id] = gear, [unrelated.name] = unrelated}, {
            __pairs = function() error("default MIR view enumerated native catalogue") end
          })
          local force = {
            technologies = technologies, research_queue = {gear, unrelated, gear}, current_research = gear
          }
          local rows = model.rows(force, {{id = id, family = "research_gears"}}, {}, {[id] = "Iron Gear Wheel Productivity"})
          assert(#rows == 1)
          local row = rows[1]
          assert(row.id == id and row.name == "Iron Gear Wheel Productivity" and row.family == "research_gears")
          assert(row.current_level == 10 and row.completed_count == nil)
          assert(row.cap == nil and row.cap_state == "unavailable" and row.finite == false and row.status == "queued")
          assert(row.queued_count == 2 and row.queue_index == 1 and row.current and row.ready)
          assert(#row.prerequisites == 1 and row.prerequisites[1] == "automation")
          assert(unrelated.order == "a[foreign]" and gear.level == 10)
        ''')

    def test_prepared_detail_reuses_the_list_queue_observation_and_declaration(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {level = 3})
          local declarations = {{id = id, family = "research_gears", progression = 7}}
          local prepared = model.prepare_declarations(declarations)
          local queue_reads, queue = 0, {gear}
          local force = setmetatable({
            technologies = {[id] = gear}, current_research = gear
          }, {__index = function(_, key)
            if key == "research_queue" then queue_reads = queue_reads + 1; return queue end
          end})
          local rows, reason, observation = model.rows(force, declarations, {selected = id}, {}, nil, prepared)
          assert(reason == nil and #rows == 1 and queue_reads == 1)
          assert(rows[1].family == "research_gears" and rows[1].queued_count == 1 and rows[1].current)
          -- The prepared copy remains the render's authoritative immutable
          -- declaration even if the host's discarded input is later changed.
          declarations[1].family = "corrupted"
          queue = {}
          local detail = assert(model.detail(force, declarations, {selected = id}, {}, nil, prepared, observation))
          assert(queue_reads == 1, "detail reread the native queue")
          assert(detail.family == "research_gears" and detail.queued_count == 1 and detail.current)
          assert(gear.level == 3 and declarations[1].family == "corrupted")
        ''')

    def test_authored_family_descriptor_filters_declared_rows_without_native_discovery(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {level = 3})
          local force = {technologies = setmetatable({[id] = gear}, {
            __pairs = function() error("authored family enumerated native catalogue") end
          }), research_queue = {}}
          local declared = {{id = id, family = "research_gears", progression = 1}}
          local rows = model.rows(force, declared, {family = "research_gears"}, {})
          assert(#rows == 1 and rows[1].id == id and rows[1].family == "research_gears")
          assert(#model.rows(force, declared, {family = "unknown-family"}, {}) == 0)
        ''')

    def test_library_rows_observe_only_visible_families_and_read_each_prototype_once(self):
        self.lua.execute('''
          local technologies, reads = {}, {}
          local function add(id)
            local native = technology(id)
            technologies[id] = setmetatable({}, {__index=function(_, field)
              if field == "prototype" then reads[id] = (reads[id] or 0) + 1 end
              return native[field]
            end})
          end
          add("gears")
          add("plates")
          add("other")
          local force = {technologies = technologies, research_queue = {}}
          local declared = {{id = "gears", family = "research_gears"}, {id = "plates", family = "research_plates"}}
          local function check(view, expected)
            reads = {}
            local rows, reason = model.rows(force, declared, view, {})
            assert(reason == nil and #rows == #expected)
            for index, id in ipairs(expected) do
              assert(rows[index].id == id and reads[id] == 1, id .. " must be observed once")
              reads[id] = nil
            end
            assert(next(reads) == nil, "excluded research must not require prototype observations")
          end
          check({}, {"gears", "plates"})
          check({family = "research_gears"}, {"gears"})
          check({family = "external"}, {"other"})
          check({family = "all", hidden = {gears = true}}, {"other", "plates"})
          check({family = "all", visibility = 2, hidden = {gears = true}}, {"gears"})
          check({family = "unrecognized"}, {})
        ''')

    def test_absent_declared_technology_is_not_a_library_row_or_availability_placeholder(self):
        self.lua.execute('''
          local present_id = "recipe-prod-research_gears-1"
          local absent_id = "agricultural-growth-speed"
          local present = technology(present_id, {level = 3})
          local force = {technologies = {[present_id] = present}, research_queue = {}}
          local declared = {
            {id = present_id, family = "research_gears", progression = 1},
            {id = absent_id, family = "research_agricultural_growth_speed", progression = 2}
          }
          local normal = model.rows(force, declared, {family = "mir"}, {})
          local absent_family = model.rows(force, declared, {
            family = "research_agricultural_growth_speed",
            hidden = {[absent_id] = true},
            visibility = 2
          }, {})
          assert(#normal == 1 and normal[1].id == present_id)
          assert(#absent_family == 0)
          local detail, reason = model.detail(force, declared, {selected = absent_id}, {})
          assert(detail == nil and reason == "technology_not_found")
        ''')

    def test_explicit_external_and_all_views_scan_once_and_sort_deterministically(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {order = "p[gear]"})
          local alpha = technology("alpha-external", {order = "a[same]"})
          local beta = technology("beta-external", {order = "a[same]"})
          local scans = 0
          local raw = {[id] = gear, [alpha.name] = alpha, [beta.name] = beta}
          local force = {technologies = setmetatable(raw, {
            __pairs = function(value) scans = scans + 1; return next, value, nil end
          }), research_queue = {}}
          local external = model.rows(force, catalogue.declared(), {family = "external", sort = "native"}, {})
          assert(scans == 1 and #external == 2 and external[1].id == alpha.name and external[2].id == beta.name)
          local all = model.rows(force, catalogue.declared(), {family = "all", sort = "name-desc"}, {
            [id] = "Gear", [alpha.name] = "Alpha", [beta.name] = "Beta"
          })
          assert(scans == 2 and #all == 3 and all[1].id == id and all[2].id == beta.name and all[3].id == alpha.name)
        ''')

    def test_exact_private_credits_stay_out_of_library_views_and_detail(self):
        self.lua.execute('''
          local gear_id = "recipe-prod-research_gears-1"
          local gear = technology(gear_id, {order = "p[gear]"})
          local foreign = technology("foreign-hidden-technology", {order = "a[foreign]"})
          foreign.prototype.hidden = true
          local ids = {
            "mir-worker-storage-provider-credit-4",
            "mir-legacy-module-credit-speed-module",
            "mir-legacy-module-credit-productivity-module",
            "mir-legacy-module-credit-efficiency-module",
            "mir-legacy-cannon-credit-rocket-shooting-speed",
            "mir-k2-imersite-staged-state-1",
            "mir-k2-imersite-continuation-state-4",
          }
          local technologies = {[gear_id] = gear, [foreign.name] = foreign}
          for index, id in ipairs(ids) do
            local holder = technology(id, {level = index + 1, enabled = false,
              visible_when_disabled = false, order = "zz[private]-" .. index})
            holder.prototype.hidden = true
            holder.saved_progress = .27
            technologies[id] = holder
          end
          local force = {technologies = technologies, research_queue = {gear}}
          local context = {private_credit_ids = catalogue.internal_credit_ids()}
          local function names(rows)
            local out = {}
            for index, row in ipairs(rows) do out[index] = row.id end
            return table.concat(out, ",")
          end
          local external = model.rows(force, catalogue.declared(), {family = "external", sort = "native"}, {}, context)
          assert(names(external) == foreign.name,
            "only a known MIR private credit, not a foreign hidden row, may be excluded from external")
          local all = model.rows(force, catalogue.declared(), {family = "all", sort = "native"}, {}, context)
          assert(names(all) == foreign.name .. "," .. gear_id,
            "known private credits leaked into the all-research view")
          local declared = {{id = ids[1], family = "research_modules"}}
          assert(#model.rows(force, declared, {family = "mir"}, {}, context) == 0,
            "a private credit declaration must not create an ordinary Library row")
          for index, id in ipairs(ids) do
            local detail, reason = model.detail(force, catalogue.declared(), {selected = id}, {}, context)
            assert(detail == nil and reason == "technology_not_found", "private credit detail admitted: " .. id)
            local holder = technologies[id]
            assert(holder.level == index + 1 and holder.enabled == false
              and holder.visible_when_disabled == false and holder.saved_progress == .27,
              "Library inspection changed earned private credit state: " .. id)
          end
          assert(model.detail(force, catalogue.declared(), {selected = foreign.name}, {}, context) ~= nil,
            "foreign hidden technology detail was incorrectly excluded")
        ''')

    def test_name_sort_is_strict_for_both_directions_and_casefold_ties(self):
        self.lua.execute('''
          local labels = {
            ["alpha-a"] = "ALPHA", ["alpha-b"] = "alpha", ["bravo"] = "Bravo",
            ["charlie"] = "Charlie", ["delta"] = "Delta"
          }
          local function observed(insertion, sort)
            local technologies = {}
            for _, id in ipairs(insertion) do
              technologies[id] = technology(id, {order = "z[unrelated]"})
            end
            local rows = model.rows({technologies = technologies, research_queue = {}}, {}, {
              family = "all", sort = sort
            }, labels)
            local ids = {}
            for index, row in ipairs(rows) do ids[index] = row.id end
            return table.concat(ids, ",")
          end
          local forward = {"alpha-a", "alpha-b", "bravo", "charlie", "delta"}
          local reverse = {"delta", "charlie", "bravo", "alpha-b", "alpha-a"}
          local asc = "alpha-a,alpha-b,bravo,charlie,delta"
          local desc = "delta,charlie,bravo,alpha-a,alpha-b"
          assert(observed(forward, "name-asc") == asc and observed(reverse, "name-asc") == asc)
          assert(observed(forward, "name-desc") == desc and observed(reverse, "name-desc") == desc)
        ''')

    def test_name_sort_remains_transitive_for_finite_and_continuing_same_caption_stages(self):
        self.lua.execute('''
          local head_id = "worker-robots-storage-4"
          local tail_id = "mir-worker-storage-default-4"
          local ordinary_id = "transport-belt-productivity"
          local technologies = {
            [head_id] = technology(head_id),
            [tail_id] = technology(tail_id),
            [ordinary_id] = technology(ordinary_id)
          }
          local declared = {
            {id = head_id, family = "worker-robots-storage", progression = 4,
              locale_key = "technology-name.worker-robots-storage", fixed_maximum = 4},
            {id = tail_id, family = "worker-robots-storage", progression = 4,
              locale_key = "technology-name.worker-robots-storage"},
            {id = ordinary_id, family = "worker-robots-storage", progression = 9,
              locale_key = "technology-name.transport-belt-productivity"}
          }
          local function observed(translations)
            local rows = model.rows({technologies = technologies, research_queue = {}}, declared, {
              family = "worker-robots-storage", sort = "name-asc"
            }, translations)
            local ids = {}
            for index, row in ipairs(rows) do ids[index] = row.id end
            return table.concat(ids, ",")
          end
          local expected = tail_id .. "," .. ordinary_id .. "," .. head_id
          assert(observed({}) == expected,
            "the untranslated finite stage must not override the established name comparator")
          assert(observed({
            [head_id] = "Worker robot cargo size",
            [tail_id] = "mir-worker-storage-default-4",
            [ordinary_id] = "Transport belt productivity"
          }) == expected,
            "the translated finite stage must not create a non-transitive name comparator")
        ''')

    def test_search_filters_modes_status_and_hidden_entries(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {level = 3})
          local force = {technologies = {[id] = gear}, research_queue = {}}
          local translated = {[id] = "Iron Gear Wheel Productivity"}
          local declared = {{id = id, family = "research_gears"}}
          assert(#model.rows(force, declared, {search = "iron_gear", mode = 3, status = 2}, translated) == 1)
          assert(#model.rows(force, declared, {mode = 2}, translated) == 0)
          assert(#model.rows(force, declared, {hidden = {[id] = true}}, translated) == 0)
          local hidden = model.rows(force, declared, {
            hidden = {[id] = true}, visibility = 2
          }, translated)
          assert(#hidden == 1 and hidden[1].hidden and hidden[1].status == "ready")
        ''')

    def test_localized_german_search_casefolds_without_losing_diacritics(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id, {level = 3})
          local force = {technologies = {[id] = gear}, research_queue = {}}
          local declared = {{id = id, family = "research_gears"}}
          local sharp_s = string.char(195, 159)
          local upper_sharp_s = string.char(225, 186, 158)
          local upper_a, lower_a = string.char(195, 132), string.char(195, 164)
          local upper_o, lower_o = string.char(195, 150), string.char(195, 182)
          local upper_u, lower_u = string.char(195, 156), string.char(195, 188)
          local cyrillic_upper, cyrillic_lower = string.char(208, 150, 208, 163, 208, 154),
            string.char(208, 182, 209, 131, 208, 186)
          local greek_upper, greek_lower = string.char(206, 169), string.char(207, 137)
          local calls = {}
          local function native_lower(value)
            calls[#calls + 1] = value
            value = value:gsub(upper_a, lower_a):gsub(upper_o, lower_o):gsub(upper_u, lower_u)
            value = value:gsub(upper_sharp_s, sharp_s)
            value = value:gsub(cyrillic_upper, cyrillic_lower):gsub(greek_upper, greek_lower)
            return (value:gsub("[A-Z]", function(letter) return string.char(string.byte(letter) + 32) end))
          end
          assert(model.matches_search("Iron-Gear", "iron gear", {search_normalizer = native_lower}))
          assert(#calls == 1, "separator-insensitive matching repeated native casefolding")
          assert(model.search_text("STRA" .. upper_sharp_s .. "E", {search_normalizer = native_lower}) == "strasse",
            "uppercase sharp S must have the same spelling as lowercase sharp S")
          local translated = {[id] = "Fu" .. sharp_s .. " Gr" .. lower_o .. sharp_s .. "e "
            .. upper_a .. "rger " .. upper_u .. "bung " .. cyrillic_upper .. " " .. greek_upper}
          for _, search in ipairs{
            "FUSS", "fuss", "GR" .. upper_o .. "SSE", "gr" .. lower_o .. "sse",
            upper_a .. "RGER", lower_a .. "rger", upper_u .. "BUNG", lower_u .. "bung",
            cyrillic_lower, greek_lower
          } do
            local rows = model.rows(force, declared, {search = search}, translated, {search_normalizer = native_lower})
            assert(#rows == 1 and rows[1].id == id,
              "injected multilingual normalizer lost localized search")
          end
          assert(#model.rows(force, declared, {search = "arger"}, translated, {search_normalizer = native_lower}) == 0,
            "localized search must not strip the umlaut while casefolding")
          assert(#calls >= 12, "model did not route labels and queries through the injected normalizer")
          assert(gear.level == 3 and gear.enabled and not gear.researched
            and #force.research_queue == 0,
            "localized row search changed native research state")
        ''')

    def test_german_belt_search_preserves_sharp_s_before_native_transliteration(self):
        self.lua.execute('''
          local id = "recipe-prod-research_belts-1"
          local sharp_s = string.char(195, 159)
          local upper_sharp_s = string.char(225, 186, 158)
          local belt = "Flie" .. sharp_s .. "band"
          local context = {search_normalizer = function(value)
            -- Factorio 2.1.24 folds the lowercase sharp S to a single s.
            return (value:gsub(sharp_s, "s"):gsub(upper_sharp_s, "s"):lower())
          end}
          local force = {technologies = {[id] = technology(id)}, research_queue = {}}
          local declared = {{id = id, family = "research_belts"}}
          local translated = {[id] = belt .. "-Produktivitat"}
          for _, query in ipairs{"Fliessband", belt, "FLIE" .. upper_sharp_s .. "BAND"} do
            local rows = model.rows(force, declared, {search = query}, translated, context)
            assert(#rows == 1 and rows[1].id == id, "native fold lost the authored belt title")
          end
          assert(#model.rows(force, declared, {search = "mirzzyxnonexistent538"}, translated, context) == 0)
        ''')

    def test_stable_secondary_recipe_ids_remain_searchable_without_translated_labels(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local native = technology(id, {effects={
            {type="change-recipe-productivity",recipe="primary-route",change=.1},
            {type="change-recipe-productivity",recipe="secondary-stable-route",change=.1},
            {type="unlock-recipe",recipe="alternate-unlock-route"}
          }})
          local queue = {native}
          local force = {technologies={[id]=native},research_queue=queue,
            current_research=native,research_progress=.37}
          local declared = {{id=id,family="research_gears",recipe="primary-route"}}
          local translated = {[id]="Friendly caption"..string.char(31)
            .."Friendly primary Friendly secondary Friendly alternate"}
          for _, labels in ipairs{{},translated} do
            for _, search in ipairs{
              "secondary-stable-route", "SECONDARY_STABLE_ROUTE", "secondary  --stable_   route", "alternate unlock route"
            } do
              local rows = model.rows(force,declared,{search=search},labels)
              assert(#rows==1 and rows[1].id==id,
                "raw affected recipe ID lost before/after translation: "..search)
              assert(rows[1].recipe=="primary-route" and rows[1].recipe_targets==nil
                and rows[1].effects==nil and rows[1].recipe_benefits==nil,
                "search must not copy selected detail into every list row")
            end
            assert(#model.rows(force,declared,{search="unknown stable route"},labels)==0,
              "a matching final search term must still check the whole query")
          end
          assert(force.research_queue==queue and #queue==1 and queue[1]==native
            and force.current_research==native and force.research_progress==.37
            and native.enabled and not native.researched and native.level==1,
            "raw ID search changed native research state")
        ''')

    def test_search_results_stay_independent_after_rejected_identities(self):
        self.lua.execute('''
          local first = technology("first", {level = 4})
          local second = technology("second", {level = 9})
          local rejected = technology("rejected", {level = 1})
          local force = {
            technologies = {first = first, second = second, rejected = rejected},
            research_queue = {first, first}, current_research = first, research_progress = .25
          }
          local declared = {
            {id = "first", family = "research_gears", recipe = "primary-wheel", locale_key = "first-caption"},
            {id = "second", family = "research_gears"},
            {id = "rejected", family = "research_gears", recipe = "slag", locale_key = "refused"}
          }
          local labels = {first = "Wheel", second = "Other"}
          local context = {recipe_search_cache = {
            recipes = {first = {}, second = {"secondary-wheel"}, rejected = {}}, remaining_bytes = 0
          }}
          local rows = model.rows(force, declared, {search = "wheel"}, labels, context)
          assert(#rows == 2)
          local by_id = {}
          for _, row in ipairs(rows) do by_id[row.id] = row end
          assert(by_id.first.name == "Wheel" and by_id.first.recipe == "primary-wheel")
          assert(by_id.first.locale_key == "first-caption" and by_id.first.queued_count == 2)
          assert(by_id.second.name == "Other" and by_id.second.recipe == nil)
          assert(by_id.second.locale_key == nil and by_id.second.queued_count == 0)
          local later = model.rows(force, declared, {search = "slag"}, labels, context)
          assert(#later == 1 and later[1].id == "rejected" and later[1].recipe == "slag")
          assert(by_id.first.id == "first" and by_id.second.id == "second")
        ''')

    def test_prepared_declarations_are_detached_and_keep_first_valid_entry(self):
        self.lua.execute('''
          local id = "authored-research"
          local native = technology(id)
          local force = {technologies={[id]=native}, research_queue={}}
          local authored = {
            {id=id, family="invalid", settings={false}},
            {id=id, family="original", settings={"mir-original"}},
            {id=id, family="duplicate", settings={"mir-duplicate"}}
          }
          local view = {family="mir"}
          local indexed = model.prepare_declarations(authored)
          local rows = model.rows(force, authored, view, {}, nil, indexed)
          assert(#rows==1 and rows[1].family=="original" and rows[1].settings[1]=="mir-original")
          authored[2].family, authored[2].settings[1] = "updated", "mir-updated"
          rows[1].settings[1] = "changed-by-caller"
          native.level = 2
          rows = model.rows(force, authored, view, {}, nil, indexed)
          assert(#rows==1 and rows[1].family=="original" and rows[1].settings[1]=="mir-original")
          assert(rows[1].current_level==2, "prepared declarations cached live research")
          local plain = model.rows(force, authored, view, {}, nil)
          assert(#plain==1 and plain[1].family=="updated" and plain[1].settings[1]=="mir-updated")
        ''')

    def test_recipe_search_cache_keeps_only_complete_observations_within_budget(self):
        self.lua.execute('''
          local id = "generated-technology"
          local tech = technology(id)
          local reads, available = 0, true
          tech.prototype = setmetatable({max_level=20,hidden=false}, {__index=function(_, key)
            if key ~= "effects" then return nil end
            reads = reads + 1
            if not available then error("prototype effects temporarily unavailable") end
            return {{type="unlock-recipe",recipe="first-recipe"},
                    {type="change-recipe-productivity",recipe="last-recipe"}}
          end})
          local force = {technologies={[id]=tech},research_queue={}}
          local declarations = {{id=id,family="research_test"}}
          local cache = {remaining_bytes=4096, recipes={}}
          local context = {recipe_search_cache=cache}
          local function count(query) return #(model.rows(force,declarations,{search=query},{},context)) end
          assert(count("first recipe")==1 and reads==1)
          available = false
          assert(count("last recipe")==0 and reads==2, "an early match retained partial data")
          available = true
          assert(count("unknown recipe")==0 and reads==3)
          assert(count("last recipe")==1 and reads==3, "a complete miss should retain all recipe IDs")
          context.search_normalizer = function(value) return (value:gsub("last", "other")) end
          assert(count("other recipe")==1 and reads==3, "cache must preserve raw recipe IDs")
          context.search_normalizer = nil
          context.recipe_search_cache = {remaining_bytes=1, recipes={}}
          assert(count("unknown recipe")==0 and count("last recipe")==1 and reads==5,
            "the cache budget must preserve fallback search")
        ''')

    def test_raw_recipe_search_is_lazy_linear_and_independent_of_preview_limits(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local actual = {}
          for index=1,1050 do
            actual[index] = setmetatable({type="laboratory-speed",modifier=.01}, {
              __index=function(_,key) error("invalid modifier property: "..tostring(key)) end
            })
          end
          for index=1,600 do
            actual[#actual+1] = {type="change-recipe-productivity",
              recipe="stable-route-"..index,change=.1}
          end
          local effect_reads, array_reads = 0, 0
          local effects = setmetatable({}, {
            __len=function() return #actual end,
            __index=function(_,index) array_reads=array_reads+1; return actual[index] end
          })
          local native = technology(id)
          native.prototype = setmetatable({max_level=4294967295,hidden=false}, {
            __index=function(_,key)
              if key=="effects" then effect_reads=effect_reads+1; return effects end
              return nil
            end
          })
          local queue = {native}
          local force = {technologies=setmetatable({[id]=native}, {
              __pairs=function() error("authored search enumerated the native catalogue") end
            }),research_queue=queue,current_research=native,research_progress=.37,
            recipes=setmetatable({}, {__index=function() error("search read a live recipe") end})}
          local declared = {{id=id,family="research_gears",recipe="primary-route"}}
          local function rows(view) return model.rows(force,declared,view,{}) end
          assert(#rows({})==1 and #rows({search="primary route"})==1
            and #rows({search=id})==1)
          assert(#rows({search="stable route 600",mode=2})==0
            and #rows({search="stable route 600",status=3})==0
            and #rows({search="stable route 600",family="research_other"})==0
            and #rows({search="stable route 600",hidden={[id]=true}})==0)
          assert(effect_reads==0 and array_reads==0,
            "empty, matching or filtered searches must avoid added effect work")
          local selected = rows({search="stable route 600"})
          assert(#selected==1 and selected[1].id==id,
            "stable recipe ID search was truncated at a detail/localization preview limit")
          assert(effect_reads==1 and array_reads==#actual,
            "search must read the selected finite effect array once without copying detail")
          local first = rows({search="stable route 1"})
          assert(#first==1 and effect_reads==2 and array_reads==#actual+1051,
            "raw ID search did not stop on its first match")
          local prerequisite_reads = 0
          native.prerequisites = nil
          setmetatable(native, {__index=function(_, key)
            if key == "prerequisites" then prerequisite_reads = prerequisite_reads + 1; return {} end
          end})
          actual[#actual] = {type="laboratory-speed",recipe="unrelated-field"}
          assert(#rows({search="unrelated field"})==0,
            "a non-recipe native modifier supplied a searchable recipe field")
          assert(prerequisite_reads == 0, "unmatched research read native readiness")
          assert(rows({search="primary route"})[1].prerequisites_complete and prerequisite_reads == 1,
            "matching research lost its live readiness fields")
          effects = setmetatable({}, {__len=function() error("invalid native array") end})
          assert(#rows({search="stable route 600"})==0,
            "an unavailable native effect array must not abort the Library")
          assert(force.research_queue==queue and #queue==1 and queue[1]==native
            and force.current_research==native and force.research_progress==.37
            and native.enabled and not native.researched and native.level==1)
        ''')

    def test_native_readiness_excludes_hidden_completed_disabled_and_trigger_research_without_losing_queues(self):
        self.lua.execute('''
          for _, engine in ipairs{"f200", "f210"} do
            for _, case in ipairs{
              {name="ordinary", ready=true, status="ready"},
              {name="disabled", enabled=false, status="disabled", locked=true},
              {name="completed", researched=true, status="complete"},
              {name="hidden", hidden=true, status="locked", locked=true},
              {name="trigger", trigger=true, status="locked", locked=true},
              {name="prerequisite", prerequisite=false, status="locked", locked=true},
              {name="queued", queued=true, ready=true, status="queued"},
              {name="hidden-queued", hidden=true, queued=true, status="queued", locked=true},
            } do
              local id = engine .. "-" .. case.name
              local native = technology(id, {enabled=case.enabled, researched=case.researched,
                prerequisites={gate={name="gate", researched=case.prerequisite ~= false}}})
              native.prototype.hidden = case.hidden == true
              native.prototype.research_trigger = case.trigger
                and {type="craft-item", item="iron-plate", count=1} or nil
              local queue = case.queued and {native} or {}
              local force = {technologies={[id]=native}, research_queue=queue, research_progress=.42}
              local context = {research_triggers_supported=true}
              local rows = model.rows(force, {}, {family="all"}, {}, context)
              assert(#rows == 1 and rows[1].id == id,
                "hidden and completed native research must remain inspectable")
              assert(rows[1].ready == (case.ready == true) and rows[1].status == case.status,
                "Library readiness must follow native enabled, completed, hidden and trigger state: " .. id)
              local ready = model.rows(force, {}, {family="all", status=2}, {}, context)
              local locked = model.rows(force, {}, {family="all", status=3}, {}, context)
              local queued = model.rows(force, {}, {family="all", status=4}, {}, context)
              assert(#ready == (case.ready and 1 or 0), "Ready filter admitted unavailable research: " .. id)
              assert(#locked == (case.locked and 1 or 0), "Locked filter lost native availability: " .. id)
              assert(#queued == (case.queued and 1 or 0), "Queue inspection changed: " .. id)
              local detail = assert(model.detail(force, {}, {selected=id}, {}, context))
              assert(detail.status == case.status and detail.ready == (case.ready == true))
              assert(force.research_queue == queue and force.research_progress == .42
                and native.enabled == (case.enabled ~= false) and native.researched == (case.researched == true)
                and native.prototype.hidden == (case.hidden == true),
                "readiness inspection must preserve native research and queued state")
            end
          end
        ''')

    def test_legacy_readiness_never_reads_a_modern_trigger_property(self):
        self.lua.execute('''
          local id = "legacy-visible"
          local native = technology(id)
          local trigger_reads = 0
          native.prototype.hidden = false
          setmetatable(native.prototype, {__index=function(_, key)
            if key == "research_trigger" then trigger_reads = trigger_reads + 1 end
            error("unsupported legacy prototype property: " .. tostring(key))
          end})
          local force = {technologies={[id]=native}, research_queue={}}
          local rows = model.rows(force, {}, {family="all", status=2}, {}, {research_triggers_supported=false})
          assert(#rows == 1 and rows[1].ready and trigger_reads == 0,
            "legacy availability must not probe an unsupported research_trigger property")
        ''')

    def test_selected_productivity_details_refresh_live_recipes_without_eager_list_reads(self):
        self.lua.execute('''
          local id, recipe_id = "recipe-prod-research_gears-1", "iron-gear-wheel"
          local native = technology(id, {effects={
            {type="change-recipe-productivity", recipe=recipe_id, change=.1},
            {type="change-recipe-productivity", recipe=recipe_id, change=.2},
            {type="unlock-recipe", recipe="unrelated-unlock"}
          }})
          local effects = native.prototype.effects
          native.prototype.effects = nil
          local effect_reads = 0
          setmetatable(native.prototype, {__index=function(_, key)
            if key=="effects" then effect_reads=effect_reads+1; return effects end
          end})
          local recipe = {valid=true, productivity_bonus=0, prototype={maximum_productivity=3}}
          local reads = 0
          local force = {technologies={[id]=native}, research_queue={}, recipes=setmetatable({}, {
            __index=function(_, name) reads=reads+1; assert(name==recipe_id); return recipe end,
            __pairs=function() error("detail enumerated recipes") end
          })}
          local declared = {{id=id, family="research_gears"}}
          local context = {recipe_productivity_supported=true}
          assert(#model.rows(force, declared, {}, {}, context) == 1 and reads == 0 and effect_reads == 0,
            "ordinary Library lists must not inspect live recipe productivity")
          local first = assert(model.detail(force, declared, {selected=id}, {}, context))
          assert(effect_reads==1,"one selected detail read the same effects "..effect_reads.." times")
          assert(first.recipe_benefits_state == "available" and #first.recipe_benefits == 1,
            "selected MIR detail must restore live recipe benefit facts")
          local benefit = first.recipe_benefits[1]
          assert(reads == 1 and benefit.recipe_id == recipe_id and math.abs(benefit.effect_change-.3)<1e-12
            and benefit.current_productivity_bonus == 0 and benefit.maximum_productivity == 3
            and first.next_level_eligible == true and first.next_level_has_effective_benefit == true)
          first.recipe_benefits[1].recipe_id = "forged"
          recipe.productivity_bonus = 3
          local second = assert(model.detail(force, declared, {selected=id}, {}, context))
          assert(second.recipe_benefits[1].recipe_id == recipe_id
            and second.recipe_benefits[1].current_productivity_bonus == 3
            and second.next_level_has_effective_benefit == false and reads == 2 and effect_reads == 2,
            "reopening selected detail must observe saturation without retaining or mutating native facts")
          assert(native.level == 1 and native.enabled and not native.researched and #force.research_queue == 0)
          assert(first.recipe_benefits[1].current_productivity_bonus == 0)
        ''')

    def test_productivity_detail_missing_facts_and_budgets_never_invent_zero_or_a_gain(self):
        self.lua.execute('''
          local id, recipe_id = "recipe-prod-research_gears-1", "gear"
          local native = technology(id, {effects={{type="change-recipe-productivity",recipe=recipe_id,change=.1}}})
          local recipe = {valid=true,productivity_bonus=0,prototype={maximum_productivity=3}}
          local reads = 0
          local force = {technologies={[id]=native},research_queue={},recipes=setmetatable({}, {
            __index=function() reads=reads+1; return recipe end
          })}
          local declared = {{id=id,family="research_gears"}}
          local function detail(context) return assert(model.detail(force,declared,{selected=id},{},context)) end
          local unsupported = detail({recipe_productivity_supported=false})
          assert(unsupported.recipe_benefits == nil and reads == 0,
            "unsupported engines must not read recipe productivity fields")
          local foreign = assert(model.detail(force,{}, {selected=id},{},{recipe_productivity_supported=true}))
          assert(foreign.recipe_benefits == nil and reads == 0,
            "undeclared foreign research must not gain MIR benefit claims")
          for _, bad in ipairs{false,-1,math.huge,0/0,"0"} do
            recipe.productivity_bonus = bad
            local missing = detail({recipe_productivity_supported=true})
            assert(missing.recipe_benefits_state == "unavailable" and missing.recipe_benefits == nil
              and missing.next_level_has_effective_benefit == nil,
              "unverified live facts must remain unavailable rather than become zero or a saturation claim")
          end
          recipe.productivity_bonus, recipe.valid = 0, false
          assert(detail({recipe_productivity_supported=true}).recipe_benefits_state == "unavailable")
          recipe.valid = true; recipe.prototype.maximum_productivity = nil
          assert(detail({recipe_productivity_supported=true}).recipe_benefits_state == "unavailable")
          recipe = nil
          assert(detail({recipe_productivity_supported=true}).recipe_benefits_state == "unavailable")
          native.prototype.effects = {{type="unlock-recipe",recipe="not-productive"}}
          local before = reads
          assert(detail({recipe_productivity_supported=true}).recipe_benefits == nil and reads == before)
          local effects = {}
          for index=1,1025 do effects[index]={type="change-recipe-productivity",recipe="many-"..index,change=.1} end
          native.prototype.effects = effects
          local bounded = detail({recipe_productivity_supported=true})
          assert(bounded.recipe_benefits_state == "unavailable" and reads == before,
            "oversized selected effects must refuse before any live recipe reads or aggregate benefit claim")
          effects = {}
          for index=1,1025 do effects[index]={type="change-recipe-productivity",recipe=recipe_id,change=.1} end
          native.prototype.effects = effects
          assert(detail({recipe_productivity_supported=true}).recipe_benefits_state == "unavailable"
            and reads == before, "duplicate recipe identities cannot bypass the native effect scan bound")
        ''')

    def test_live_productivity_facts_do_not_drop_recipes_beyond_the_short_effect_preview(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local effects, recipes = {}, {}
          for index=1,600 do
            local recipe_id = "gear-" .. index
            effects[index] = {type="change-recipe-productivity",recipe=recipe_id,change=.1}
            recipes[recipe_id] = {valid=true,productivity_bonus=index==600 and 0 or 3,
              prototype={maximum_productivity=3}}
          end
          local native = technology(id,{effects=effects})
          local detail = assert(model.detail({technologies={[id]=native},research_queue={},recipes=recipes},
            {{id=id,family="research_gears"}},{selected=id},{},{recipe_productivity_supported=true}))
          assert(#detail.effects == 16 and #detail.recipe_targets == 512 and #detail.recipe_benefits == 600
            and detail.next_level_has_effective_benefit == true,
            "a useful recipe beyond the effect preview must prevent a false no-benefit claim")
        ''')

    def test_productivity_headroom_retains_absolute_cap_and_native_final_level_boundaries(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local native = technology(id, {level=2,max_level=2,effects={
            {type="change-recipe-productivity",recipe="gear",change=.1}
          }})
          local recipe = {valid=true,productivity_bonus=0,prototype={maximum_productivity=3}}
          local force = {technologies={[id]=native},research_queue={},recipes={gear=recipe}}
          local declared = {{id=id,family="research_gears"}}
          local context = {recipe_productivity_supported=true,cap_provider=function()return {[id]=2}end}
          local function detail() return assert(model.detail(force,declared,{selected=id},{},context)) end
          assert(detail().next_level_has_effective_benefit == true,
            "the final selected native level remains researchable at the inclusive cap")
          native.level = 3
          assert(detail().next_level_eligible == false and detail().next_level_has_effective_benefit == false)
          native.level = 2; native.enabled = false
          assert(detail().next_level_has_effective_benefit == false)
          native.enabled = true; native.researched = true
          assert(detail().next_level_has_effective_benefit == false)
          native.researched = false
          recipe.productivity_bonus = 3-2e-9
          assert(detail().next_level_has_effective_benefit == true)
          recipe.productivity_bonus = 3-.5e-9
          assert(detail().next_level_has_effective_benefit == false,
            "retain the independently published1e-9 headroom boundary")
          recipe.productivity_bonus = 4
          assert(detail().recipe_benefits[1].current_productivity_bonus == 4
            and detail().next_level_has_effective_benefit == false)
          context.cap_provider = nil; native.level = 3
          assert(detail().next_level_eligible == false,
            "absence of a MIR cap must not override the finite native maximum")
        ''')

    def test_localized_recipe_and_product_search_text_is_separate_from_the_caption(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local gear = technology(id)
          local force = {technologies = {[id] = gear}, research_queue = {}}
          local translated = {[id] = "Gear productivity\\31Gear recipe\\31Gear product"}
          local declared = {{id = id, family = "research_gears"}}
          local rows = model.rows(force, declared, {search = "gear product"}, translated)
          assert(#rows == 1 and rows[1].name == "Gear productivity"
            and rows[1].search_text == "Gear recipe\\31Gear product")
          assert(#model.rows(force, declared, {search = "gear recipe"}, translated) == 1)
          assert(#model.rows(force, declared, {search = "not a translated term"}, translated) == 0)
        ''')

    def test_selected_detail_retains_bounded_affected_recipe_targets_beyond_effect_preview(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local effects = {}
          for index = 1, 70 do
            effects[index] = {type = "change-recipe-productivity", recipe = "recipe-" .. index, change = .1}
          end
          local gear = technology(id, {effects = effects})
          local force = {technologies = {[id] = gear}, research_queue = {}}
          local detail = assert(model.detail(force, {{id = id, family = "research_gears"}}, {selected = id}, {}))
          assert(#detail.effects == 16 and not detail.effects_complete)
          assert(#detail.recipe_targets == 70 and detail.recipe_targets_complete)
          assert(detail.recipe_targets[1] == "recipe-1" and detail.recipe_targets[70] == "recipe-70")
          detail.recipe_targets[1] = "changed"
          assert(effects[1].recipe == "recipe-1")
        ''')

    def test_search_localization_payload_contains_bounded_recipe_and_product_names(self):
        self.lua.execute('''
          local localization = require("presentation.library_localization")
          local request, subjects, limited = localization.search_request({
            name = "research-gears", localised_name = {"technology-name.research-gears"},
            prototype = {effects = {{type="unlock-recipe", recipe="gear-recipe"}}}
          }, {
            recipe = { ["gear-recipe"] = {localised_name={"recipe-name.gear"},products={{type="item",name="gear"}}} },
            item = {gear = {localised_name={"item-name.gear"}}}, fluid = {}
          })
          assert(type(request) == "table" and subjects == 2 and not limited)
          assert(request[1] == "" and #request <= 20)
          local rows = model.rows({technologies={
            ["recipe-prod-research_gears-1"] = technology("recipe-prod-research_gears-1")
          }, research_queue={}}, {{id="recipe-prod-research_gears-1",family="research_gears"}},
            {search="localized-product"}, {["recipe-prod-research_gears-1"]="Gear research\\31Localized recipe\\31Localized product"})
          assert(#rows == 1)
        ''')

    def test_localization_deduplicates_namespaces_and_keeps_subject_work_and_parameter_bounds(self):
        self.lua.execute(r'''
          local localization = require("presentation.library_localization")
          local technology = {name="discovery-metallurgy",localised_name="Metallurgie",prototype={effects={
            {type="unlock-recipe",recipe="casting"},
            {type="change-recipe-productivity",recipe="casting",change=.02}
          }}}
          local collections = {
            recipe={casting={localised_name="Fonte raffinee",products={
              {type="item",name="gold"},{type="fluid",name="gold"},{type="item",name="gold"}
            }}},
            item={gold={localised_name="Plaque doree"}},
            fluid={gold={localised_name="Vapeur enrichie"}}
          }
          local function translate(value, depth)
            depth=(depth or 0)+1
            assert(depth<=20,"localization exceeded the historical engine nesting bound")
            if type(value)=="string" then return value end
            assert(type(value)=="table" and #value<=21,
              "localization exceeded twenty parameters per LocalisedString node")
            if value[1]=="?" then return translate(value[2],depth) end
            assert(value[1]=="")
            local parts={}; for index=2,#value do parts[#parts+1]=translate(value[index],depth) end
            return table.concat(parts)
          end
          local payload,subjects,limited=localization.search_request(technology,collections)
          assert(subjects==3 and not limited,
            "duplicate recipe/product references must keep distinct item and fluid namespaces")
          assert(translate(payload)=="Metallurgie\31Fonte raffinee\31Plaque doree\31Vapeur enrichie",
            "recipe/material discovery lost identity, stable order or deduplication")

          -- Literal bounds are recovered from the old discovery opponents,
          -- rather than read from the candidate module to generate expectations.
          local crowded={name="crowded",localised_name="Crowded",prototype={effects={}}}
          local recipes={}
          for index=1,129 do
            local name="recipe-"..index
            crowded.prototype.effects[index]={type="unlock-recipe",recipe=name}
            recipes[name]={localised_name=name,products={}}
          end
          payload,subjects,limited=localization.search_request(crowded,{recipe=recipes})
          assert(subjects==128 and limited,"discovery subject overflow must be bounded and disclosed")
          local text=translate(payload)
          assert(text:find("\31recipe-128",1,true) and not text:find("\31recipe-129",1,true))
          crowded.prototype.effects={}
          for index=1,1025 do crowded.prototype.effects[index]={type="nothing"} end
          payload,subjects,limited=localization.search_request(crowded,{recipe={}})
          assert(subjects==0 and limited and payload=="Crowded",
            "irrelevant effects must not evade the finite prototype-work bound")
        ''')

    def test_selected_detail_is_bounded_and_never_reuses_native_tables(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local effects, ingredients = {}, {}
          for index = 1, 17 do
            effects[index] = {type = "change-recipe-productivity", recipe = "recipe-" .. index, change = .1}
            ingredients[index] = {name = "pack-" .. index, amount = index}
          end
          local gear = technology(id, {effects = effects, ingredients = ingredients, count_formula = "100*L"})
          local force = {technologies = setmetatable({[id] = gear}, {
            __pairs = function() error("detail scanned full native catalogue") end
          }), research_queue = {}}
          local detail = assert(model.detail(force, catalogue.declared(), {selected = id}, {[id] = "Gears"}))
          assert(detail.name == "Gears" and #detail.effects == 16 and not detail.effects_complete)
          assert(#detail.cost.ingredients == 16 and not detail.ingredients_complete and detail.cost.count_formula == "100*L")
          detail.effects[1].recipe = "mutated"; detail.cost.ingredients[1].name = "mutated"
          assert(effects[1].recipe == "recipe-1" and ingredients[1].name == "pack-1")
        ''')

    def test_selected_detail_reads_only_matching_declarations(self):
        self.lua.execute('''
          local id = "recipe-prod-research_gears-1"
          local force = {technologies = {[id] = technology(id)}, research_queue = {}}
          local unrelated = setmetatable({id = "unrelated"}, {__index = function(_, field)
            error("detail read an unrelated declaration field: " .. field)
          end})
          local invalid = {id = id, settings = {false}}
          local authored = {id = id, family = "research_gears", settings = {"gear-cap"}}
          local duplicate = {id = id, family = "later-duplicate"}
          local detail = model.detail(force, {unrelated, invalid, authored, duplicate}, {selected = id}, {})
          assert(detail.family == "research_gears" and detail.settings[1] == "gear-cap")
          detail.settings[1] = "changed"
          assert(authored.settings[1] == "gear-cap")
        ''')

    def test_selected_detail_keeps_named_native_modifier_fields_without_catalogue_scan(self):
        self.lua.execute('''
          local id = "weapon-shooting-speed-7"
          local weapon = technology(id, {effects = {
            {type = "gun-speed", ammo_category = "bullet", modifier = .2},
            {type = "worker-robot-storage", modifier = 1}
          }})
          local force = {technologies = setmetatable({[id] = weapon}, {
            __pairs = function() error("detail scanned native catalogue") end
          }), research_queue = {}}
          local detail = assert(model.detail(force, {{id = id, family = "weapon-shooting-speed"}}, {selected = id}, {}))
          assert(detail.effects[1].type == "gun-speed" and detail.effects[1].modifier == .2
            and detail.effects[1].ammo_category == "bullet")
          assert(detail.effects[2].type == "worker-robot-storage" and detail.effects[2].modifier == 1)
        ''')

    def test_unreadable_selected_technology_and_current_research_do_not_establish_absence(self):
        self.lua.execute(r'''
          local id = "gear"
          local tech = {name=id, enabled=true, prototype={}, prerequisites={}}
          local force = {valid=true, research_queue={}, technologies={[id]=tech}}
          local view = {selected=id}
          setmetatable(force, {__index=function(_, key)
            if key == "current_research" then error("current research unavailable") end
          end})
          local detail = assert(model.detail(force, {}, view))
          assert(detail.current == nil and detail.queued_count == nil and detail.status == "queue_unavailable")
          setmetatable(force, nil)
          assert(model.detail(force, {}, view).current == false)
          force.technologies = setmetatable({}, {__index=function() error("native lookup unavailable") end})
          local row, reason = model.detail(force, {}, view)
          assert(row == nil and reason == "research_unavailable")
          force.technologies = {}
          row, reason = model.detail(force, {}, view)
          assert(row == nil and reason == "technology_not_found")
        ''')

    def test_native_style_proxies_reject_unsupported_member_reads(self):
        self.lua.execute('''
          local reads = {}
          local function hostile(fields, label)
            return setmetatable({}, {
              __index = function(_, key)
                local value = fields[key]
                if value ~= nil then return value end
                reads[#reads + 1] = label .. "." .. tostring(key)
                error(label .. " unknown member " .. tostring(key))
              end,
              __newindex = function() error(label .. " write") end
            })
          end
          local id = "recipe-prod-research_gears-1"
          local ingredient = hostile({name = "automation-science-pack", amount = 1}, "ResearchIngredient")
          local effect = hostile({type = "change-recipe-productivity", recipe = "iron-gear-wheel", change = .1}, "TechnologyModifier")
          local prerequisite = hostile({name = "automation", researched = true}, "LuaTechnology prerequisite")
          local prototype = hostile({max_level = 4294967295, effects = {effect}, hidden = false}, "LuaTechnologyPrototype")
          local gear = hostile({
            valid = true, name = id, level = 6, researched = false, enabled = true,
            visible_when_disabled = false, order = "p[research_gears]",
            prerequisites = {automation = prerequisite}, prototype = prototype,
            research_unit_count = 8000, research_unit_count_formula = "100*L",
            research_unit_energy = 60, research_unit_ingredients = {ingredient}
          }, "LuaTechnology")
          local force = hostile({
            valid = true, technologies = {[id] = gear}, research_queue = {id}, current_research = gear
          }, "LuaForce")
          local context = {cap_provider = function(actual_force)
            assert(actual_force == force)
            return {[id] = 10}
          end}
          local declared = {{id = id, family = "research_gears"}}
          local rows = model.rows(force, declared, {}, {[id] = "Gears"}, context)
          assert(#rows == 1 and rows[1].current_level == 6 and rows[1].queued_count == 1)
          assert(rows[1].completed_count == nil and rows[1].cap == 10 and rows[1].cap_state == "finite")
          local detail = assert(model.detail(force, declared, {selected = id}, {}, context))
          assert(detail.cost.ingredients[1].name == "automation-science-pack")
          assert(detail.effects[1].recipe == "iron-gear-wheel" and detail.effects[1].change == .1)
          assert(#reads == 0, table.concat(reads, ", "))
        ''')

    def test_model_does_not_import_generator_or_touch_host_globals(self):
        source = (ROOT / "source/presentation/library_model.lua").read_text(encoding="utf-8")
        availability = (ROOT / "source/presentation/availability.lua").read_text(encoding="utf-8")
        catalogue = (ROOT / "source/research/catalogue.lua").read_text(encoding="utf-8")
        self.assertNotIn("require(", source)
        self.assertNotIn("Generator", source)
        # Only the small pure selection facts are shared. Presentation must
        # not import a profile constructor, Generator or runtime authority.
        self.assertEqual(availability.count("require("), 3)
        for selector in ("bob_core_selection", "bob_angel_profile", "bob_angel_f210_profile"):
            self.assertIn(f'require("compatibility.{selector}")', availability)
        selection = (ROOT / "source/compatibility/bob_core_selection.lua").read_text(encoding="utf-8")
        for forbidden in ("require(", "game.", "storage.", "data.raw", "prototypes."):
            self.assertNotIn(forbidden, selection)
        for forbidden in ("game.", "storage.", "data.raw", "pairs(technologies)", "technology_id"):
            self.assertNotIn(forbidden, availability)
        self.assertIn('require("compatibility.modern_catalogue")', catalogue)
        for forbidden in ('require("research.generator")', 'require("research.modern")',
                          'require("research.settings")', "data.raw"):
            self.assertNotIn(forbidden, catalogue)
        # Match actual host-global identifiers, not pure local route names
        # such as worker_storage.finite.
        self.assertNotRegex(catalogue, r"(?<![\w_])(?:game|storage)\.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(LibraryModelTests))
    sys.exit(0 if result.wasSuccessful() else 1)
