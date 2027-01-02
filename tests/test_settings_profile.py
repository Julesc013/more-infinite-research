"""MIRSET1 settings-profile host controls (Lua 5.2; not native evidence)."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import unittest
import zlib

from test_locale_catalogue import parse_cfg

ROOT = Path(__file__).resolve().parents[1]


class SettingsProfileTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          decoded, reports = {}, {}
          helpers = {
            encode_string = function(text) last_encoded = text; return text end,
            decode_string = function(text)
              if text == "bad-decode" then return nil end
              return text
            end,
            json_to_table = function(text) return decoded[text] end,
            game_version = "2.1.23"
          }
          script = {active_mods = {['more-infinite-research'] = '5.0.0-draft'}}
          config = require("research.settings")
          codec = require("research.settings_profile")
          facade = require("runtime.settings_profile")
          function defaults()
            local out = {}
            for _, spec in ipairs(config.prototypes()) do out[spec.name] = {value = spec.default_value} end
            return out
          end
          settings = {startup = defaults()}
        ''')

    def test_worker_speed_cap_belongs_with_native_cargo_settings(self):
        # Presentation is independent of setting identity and progression. In
        # both modern editions, the standalone native speed cap must follow
        # the cargo research group instead of splitting compatibility options.
        self.lua.execute(r'''
          local target = require("platform.target")
          local function check(active)
            script.active_mods = active
            package.loaded["research.settings"] = nil
            local visible, seen, position = {}, {}, {}
            for _, row in ipairs(require("research.settings").prototypes()) do
              if not row.hidden then
                assert(type(row.order) == "string" and row.order ~= "", row.name)
                assert(not seen[row.order], "duplicate startup order: " .. row.order)
                seen[row.order] = true
                visible[#visible + 1] = row
              end
            end
            table.sort(visible, function(a, b) return a.order < b.order end)
            for index, row in ipairs(visible) do position[row.name] = index end
            local first = assert(position["mir-enable-worker-robots-storage"])
            local last = assert(position["mir-effect-per-level-worker-robots-storage"])
            assert(last - first == 6, "native cargo group was split")
            local cap = assert(position["mir-max-level-worker-robots-speed"])
            assert(cap == last + 1, "native worker speed cap is outside its research group")
            local row = visible[cap]
            assert(row.setting_type == "startup" and row.type == "int-setting"
              and row.default_value == 0 and row.minimum_value == 0
              and row.maximum_value == 2147483647 and row.allowed_values == nil
              and row.localised_name[1] == "mod-setting-name.mir-max-level-worker-robots-speed"
              and row.localised_description[1] == "mod-setting-description.mir-max-level-worker-robots-speed")
          end
          check({base="2.1.23"})
          check({base="2.1.23", ["space-age"]="2.1.23"})
          target.id, target.factorio_version, target.cargo_research = "f200", "2.0", false
          check({base="2.0.77"})
          check({base="2.0.77", ["space-age"]="2.0.77"})
        ''')

    def test_unchanged_startup_labels_retain_published_translations_and_rich_text(self):
        # Exact missing values from published4.7.21003/B6EB9430, not generated
        # translations. The five labels whose English wording changed remain
        # on the current fallback; this projection covers only recovered keys.
        keys = (
            "ips-require-space-gate", "mir-science-pack-ingredient-policy",
            "mir-enable-base-tech", "mir-cost-linear-increment", "mir-cost-growth",
            "mir-max-level", "mir-research-time", "mir-effect-per-level",
            "mir-prefer-this-mod-for-competing-techs", "mir-use-installed-space-age-icons",
        )
        russian_keys = keys[3:8]  # The other five already have translations.
        projection = {}
        for path in sorted((ROOT / "source/locale").glob("*/more-infinite-research.cfg")):
            language = path.parent.name
            if language == "en":
                continue
            names = parse_cfg(path)["mod-setting-name"]
            selected = russian_keys if language == "ru" else keys
            projection[language] = {}
            for key in selected:
                self.assertIn(key, names, f"{language}: published startup label lost")
                value = names[key]
                projection[language][key] = value
                arguments = re.findall(r"__(\d+)__", value)
                self.assertEqual(arguments, ["1"] if key.startswith((
                    "mir-enable-base-", "mir-cost-", "mir-max-level", "mir-research-time", "mir-effect-")) else [])
                stack = []
                for closing, tag in re.findall(r"\[(/?)(font|color)(?:=[^\]]+)?\]", value):
                    if closing:
                        self.assertTrue(stack, f"{language}: unmatched rich-text close in {key}")
                        self.assertEqual(stack.pop(), tag)
                    else:
                        stack.append(tag)
                self.assertEqual(stack, [], f"{language}: unclosed rich text in {key}")
        self.assertEqual(len(projection), 49)
        self.assertEqual(sum(map(len, projection.values())), 485)
        encoded = json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(hashlib.sha256(encoded).hexdigest(),
                         "2357b9dfc1ac6cf87c2484ef3e24ee62a084a9f4b4e96e9837f79080862264c4")

    def test_all_generated_setting_labels_notes_and_choices_have_mir_locale_keys(self):
        required = {}
        prefixes = (
            "mod-setting-name.mir-", "mod-setting-name.ips-",
            "mod-setting-description.mir-", "mod-setting-description.ips-",
            "string-mod-setting.mir-", "string-mod-setting.ips-",
            "technology-name.more-infinite-research.",
            "technology-description.more-infinite-research.",
        )

        def collect(expression, setting):
            if not hasattr(expression, "items"):
                return
            key = expression[1]
            self.assertIsInstance(key, str)
            if key == "?":
                # Only the reviewed Platinum fallback may refer to a missing
                # provider string. Continue below to check its MIR fallback
                # against every supported locale.
                self.assertTrue(setting.endswith("-research_material_platinum"), setting)
                self.assertEqual(3, len(expression))
                self.assertEqual("", expression[2][1])
                self.assertEqual("item-name.bob-platinum-plate", expression[2][4][1])
                self.assertEqual(1, len(expression[3]))
                self.assertEqual("technology-name.more-infinite-research.research_material_platinum",
                                 expression[3][1])
            if key.startswith(prefixes):
                required.setdefault(key, []).append((setting, len(expression) - 1))
            for index, child in expression.items():
                if isinstance(index, int) and index > 1:
                    collect(child, setting)

        for _, prototype in self.lua.eval("config.prototypes()").items():
            for field in ("localised_name", "localised_description"):
                collect(prototype[field], prototype["name"])
            choices = prototype["allowed_values"]
            if choices is not None:
                for _, choice in choices.items():
                    key = "string-mod-setting." + prototype["name"] + "-" + str(choice)
                    required.setdefault(key, []).append((prototype["name"], 0))

        def language_values(language):
            values = {}
            for path in sorted((ROOT / "source" / "locale" / language).glob("*.cfg")):
                for section, entries in parse_cfg(path).items():
                    for key, text in entries.items():
                        full_key = section + "." + key
                        self.assertNotIn(full_key, values, str(path))
                        values[full_key] = text
            return values

        english = language_values("en")
        self.assertTrue(required)
        # Native Base technology labels are owned by the engine, outside this
        # MIR-only lookup. Missing translated MIR keys use the English fallback.
        for directory in sorted((ROOT / "source" / "locale").iterdir()):
            if not directory.is_dir():
                continue
            translated = language_values(directory.name)
            for key, uses in required.items():
                with self.subTest(language=directory.name, key=key):
                    text = translated.get(key, english.get(key, ""))
                    self.assertTrue(text.strip(), f"Missing MIR locale key {key}; used by {uses}")
                    arguments = {int(number) for number in re.findall(r"__(\d+)__", text)}
                    if arguments:
                        self.assertLessEqual(max(arguments), min(count for _, count in uses), key)

    def test_registered_settings_are_the_single_active_profile_authority(self):
        self.lua.execute(r'''
          local prototypes, names = config.prototypes(), config.registered_names()
          -- The profile import transport is the one non-exportable descriptor.
          -- The other 888 shipped startup descriptors are the complete F210
          -- Base/Space Age settings closure, including retained identities.
          assert(#prototypes == 889 and #names == 888)
          assert(prototypes[1].name == config.import_setting_name)
          local found, prototype_by_name, type_count = {}, {}, {}
          for _, prototype in ipairs(prototypes) do
            assert(not prototype_by_name[prototype.name])
            prototype_by_name[prototype.name] = prototype
            type_count[prototype.type] = (type_count[prototype.type] or 0) + 1
          end
          assert(type_count["bool-setting"] == 135)
          assert(type_count["int-setting"] == 499)
          assert(type_count["double-setting"] == 240)
          assert(type_count["string-setting"] == 15)
          for _, name in ipairs(names) do
            assert(not found[name] and prototype_by_name[name])
            found[name] = true
            local spec = config.spec(name)
            assert(spec and spec.name == name)
            assert(config.default_value(name) == spec.default_value)
            assert(config.validate_value(name, spec.default_value))
          end
          assert(not found[config.import_setting_name])
          assert(found["ips-enable-research_gears"])
          assert(found["ips-enable-research_agricultural_growth_speed"])
          assert(found["ips-enable-research_artificial_soil"])
          assert(found["mir-enable-braking-force"])
          assert(found["mir-max-level-worker-robots-speed"])
          assert(found["mir-enable-passive-repair"])
          assert(found["mir-unrestricted-modules"])
          assert(config.default_value("mir-enable-passive-repair") == false)
          assert(config.default_value("mir-unrestricted-modules") == false)
          local growth
          for _, spec in ipairs(prototypes) do
            if spec.name == "ips-cost-growth-research_gears" then growth = spec end
          end
          assert(growth and growth.maximum_value == 1000 and growth.minimum_value == 1)
          assert(growth.localised_name[1] == "mod-setting-name.ips-cost-growth-stream")
          local valid, reason = config.validate_value("ips-cost-growth-research_gears", 1001)
          assert(not valid and reason == "above maximum")
          assert(config.validate_value("ips-cost-growth-research_gears", 1000))
        ''')

    def test_direct_growth_ceiling_refuses_before_construction_and_keeps_native_zero_inheritance(self):
        self.lua.execute(r'''
          local normal = "ips-cost-growth-research_gears"
          local inherited = "mir-cost-growth-inserter-capacity-bonus"

          settings.startup[normal].value = 1001
          local ok, message = pcall(config.resolve, settings.startup)
          assert(not ok and string.find(message, "MIR invalid effective setting: " .. normal, 1, true))
          -- Resolution rejects the direct setting; it does not clamp or invoke
          -- a constructor with a different value.
          assert(settings.startup[normal].value == 1001)

          settings.startup[normal].value = 1000
          settings.startup[inherited].value = 0
          local values = config.resolve(settings.startup)
          assert(values.streams.research_gears.growth_factor == 1000)
          local gears = require("research.productivity").gears(values)
          assert(type(gears.unit.count_formula) == "string"
            and gears.unit.count_formula:find("1000", 1, true))

          -- Zero remains the named native-continuation inheritance sentinel.
          local continuation
          for _, row in ipairs(require("compatibility.modern_catalogue").continuations({})) do
            if row.id == "inserter-capacity-bonus-8" then continuation = row end
          end
          assert(continuation and values.native_continuations[continuation.family].growth_factor == 0)
          local output = require("research.modern").continuation(continuation, values)
          assert(type(output.unit.count_formula) == "string" and not output.unit.count_formula:find("nan", 1, true))
        ''')

    def test_import_precedence_uses_profile_validation_before_consumer_normalization(self):
        self.lua.execute(r'''
          settings.startup["ips-cost-base-research_gears"].value = 100
          settings.startup["ips-cost-growth-research_gears"].value = 2
          settings.startup["mir-unrestricted-modules"].value = true
          settings.startup[config.import_setting_name].value = "MIRSET1:incoming"
          decoded.incoming = {schema=1, kind="mir-settings-profile", settings={
            ["ips-enable-research_gears"] = false,
            ["ips-cost-base-research_gears"] = 777,
            ["ips-cost-growth-research_gears"] = 1001,
            ["ips-research-time-research_gears"] = 0,
            ["mir-enable-passive-repair"] = true,
            ["mir-unrestricted-modules"] = false
          }}
          local effective = config.effective_values(settings.startup, helpers)
          local result = config.resolve(settings.startup, helpers)
          assert(effective["ips-cost-base-research_gears"] == 777)
          assert(effective["ips-cost-growth-research_gears"] == 2)
          assert(effective["ips-research-time-research_gears"] == 0)
          assert(result.enabled == false and result.base_cost == 777 and result.growth_factor == 2)
          assert(result.research_time == 60 and result.passive_repair_enabled == true)
          assert(result.unrestricted_modules == false)
          assert(settings.startup[config.import_setting_name].value == "MIRSET1:incoming")
        ''')

    def test_profile_keeps_exact_price_override_at_the_native_default_boundary(self):
        growth = "ips-cost-growth-research_steel"
        self.lua.globals().helpers.json_to_table = (
            lambda text: self.lua.table_from(json.loads(text), recursive=True))
        sender = self.lua.globals().settings.startup
        for value in (math.nextafter(2, 1), math.nextafter(2, 3), 1.5, 2.0):
            for compact in (False, True):
                with self.subTest(value=value, compact=compact):
                    sender[growth].value = value
                    token = self.lua.globals().facade.export_string(self.lua.table_from({"compact": compact}))
                    profile = json.loads(token.removeprefix("MIRSET1:"))
                    if compact and value == 2:
                        self.assertNotIn(growth, profile["settings"])
                    else:
                        self.assertEqual(profile["settings"][growth], value)
                    receiver = self.lua.eval("defaults()")
                    receiver["mir-settings-profile-import"].value = token
                    values = self.lua.globals().config.resolve(receiver, self.lua.globals().helpers)
                    steel = values.streams.research_steel
                    self.assertEqual(steel.growth_factor, value)
                    self.assertIs(steel.configured.growth_factor, value != 2)

    def test_reexport_uses_the_middle_installations_effective_values(self):
        # The second export can omit an explicitly imported default, but must
        # carry a zero inherited from the middle installation's direct settings.
        self.lua.globals().helpers.json_to_table = (
            lambda text: self.lua.table_from(json.loads(text), recursive=True))
        self.lua.execute(r'''
          local family = "inserter-capacity-bonus"
          local base, growth = "mir-cost-base-" .. family, "mir-cost-growth-" .. family
          local steel = "ips-cost-growth-research_steel"
          local build = require("research.modern").continuation
          local definition
          for _, row in ipairs(require("compatibility.modern_catalogue").continuations({})) do
            if row.family == family then definition = row end
          end
          local function receive(wire, direct)
            local startup = defaults()
            startup[growth].value, startup[steel].value = direct, 1.25
            startup[config.import_setting_name].value = wire
            settings.startup = startup
            local values = config.resolve(startup, helpers)
            assert(values.streams.research_steel.growth_factor == 2 - 2^-52)
            assert(values.streams.research_steel.configured.growth_factor)
            assert(startup[growth].value == direct and startup[steel].value == 1.25)
            return build(assert(definition), values).unit.count_formula
          end
          local inherited = "1708.59375*1.5^(L-8)"
          local published = "457244.170105624*3.33333^(L-8)"
          local receiving = "12800*2^(L-8)"
          for _, first in ipairs({false, true}) do
            settings.startup = defaults()
            settings.startup[base].value, settings.startup[steel].value = 100, 2 - 2^-52
            local original = facade.export_string({compact=first})
            assert(receive(original, 0) == (first and inherited or published))
            local compact, full = facade.export_string({compact=true}), facade.export_string()
            assert(receive(compact, 2) == (first and inherited or receiving))
            assert(receive(full, 2) == (first and inherited or published))
          end
        ''')

    def test_profile_numbers_round_trip_without_reformatting_ordinary_values(self):
        numbers = [x for i in range(1, 513) for x in (1 + i / 991, i / 481, 1 + i * 2**-52, 2 - i * 2**-52)]
        numbers.extend([-0.12345678901234566, 1.23e-100, 999999.9999999999, 0.0062370062370062378])
        self.lua.globals().samples = self.lua.table_from(numbers)
        wire = self.lua.eval('codec.encode({settings={samples=samples,low=0,normal=1.5,high=3.333333333333}},helpers)')
        self.assertEqual(json.loads(wire.removeprefix("MIRSET1:"))["settings"]["samples"], numbers)
        self.assertIn('"high":3.333333333333,"low":0,"normal":1.5,', wire)

    def test_5063_profile_transfers_across_inherited_price_trials(self):
        # Real MIR sender and receiver, Python stand-ins for the engine codecs.
        # Freeze the old coefficients separately from the receiver. The counts
        # measure changes in deliberately chosen examples, not player incidence.
        targets = json.loads((ROOT / "targets/editions.json").read_bytes())["targets"]
        for target in ("f200", "f210"):
            for space in (False, True):
                with self.subTest(target=target, space_age=space):
                    lua = LuaRuntime(unpack_returned_tuples=True)
                    env = lua.globals()
                    env.player_root = (ROOT / "source").as_posix()
                    env.target = lua.table_from(dict(targets[target], id=target))
                    env.space = space
                    env.pack = lambda s: base64.b64encode(zlib.compress(s.encode())).decode()
                    env.unpack_profile = lambda s: zlib.decompress(base64.b64decode(s)).decode()
                    env.parse = lambda s: lua.table_from(json.loads(s), recursive=True)
                    lua.execute(r'''
                      package.path, package.cpath = player_root .. "/?.lua", ""
                      package.loaded["platform.target"] = target
                      local mods = {base=target.minimum_base}
                      if space then
                        mods["space-age"], mods.quality, mods["elevated-rails"] = mods.base, mods.base, mods.base
                      end
                      script = {active_mods=mods}
                      helpers = {encode_string=pack, decode_string=unpack_profile, json_to_table=parse}
                      local config = require("research.settings")
                      local codec = require("research.settings_profile")
                      local facade = require("runtime.settings_profile")
                      local build = require("research.modern").continuation
                      local rows = require("compatibility.modern_catalogue").continuations(mods)
                      local old = {
                        ["braking-force"]={115,1.333333333333}, ["inserter-capacity-bonus"]={200,3.333333333333},
                        ["laser-shooting-speed"]={60,1.5}, ["research-speed"]={60,1.5},
                        ["weapon-shooting-speed"]={60,1.5}, ["worker-robots-storage"]={200,1.5},
                      }
                      local startup, defaults = {}, {}
                      for _,spec in ipairs(config.prototypes()) do
                        startup[spec.name]={value=spec.default_value}
                        defaults[spec.name]=spec.default_value
                      end
                      settings = {startup=startup}
                      local diffs = {0,0,0}
                      assert(#rows == 6)
                      for _, row in ipairs(rows) do
                        local family = row.family
                        local b,g,d = "mir-cost-base-"..family,"mir-cost-growth-"..family,
                          "mir-cost-linear-increment-"..family
                        local B,G = old[family][1],old[family][2]
                        local function set(base,growth,increment,token)
                          startup[b].value, startup[g].value, startup[d].value = base, growth, increment
                          startup[config.import_setting_name].value=token or ""
                        end
                        local function formula()
                          return build(row, config.resolve(startup, helpers)).unit.count_formula
                        end
                        for _, input in ipairs({{}, {B,G}, {100}, {B,1.4}, {100,1.4}, {0,0}, {B,G,7}, {B,2}}) do
                          set(input[1] or defaults[b],input[2] or defaults[g],input[3] or 0)
                          local original = formula()
                          local small, full = facade.export_string({compact=true}), facade.export_string()
                          local subset, all = codec.decode(small,helpers).settings,codec.decode(full,helpers).settings
                          for _, key in ipairs({b,g,d}) do
                            assert(all[key] == startup[key].value, key)
                            assert((subset[key] == nil) == (startup[key].value == defaults[key]), key)
                          end
                          for index, trial in ipairs({{0,G},{B,0},{0,0}}) do
                            set(trial[1],trial[2],0,small)
                            if formula() ~= original then diffs[index]=diffs[index]+1 end
                            set(trial[1],trial[2],0,full)
                            assert(formula()==original, family)
                            assert(startup[b].value==trial[1] and startup[g].value==trial[2])
                          end
                        end
                        set(B,G,0)
                      end
                      assert(table.concat(diffs,",")=="27,20,32", table.concat(diffs,","))
                    ''')

    def test_legacy_inserter_profile_keeps_the_receivers_omitted_values(self):
        # Frozen projections of 5.0.63 exports. Do not regenerate the expected
        # keys from the candidate defaults or missing overrides disappear.
        self.lua.execute(r'''
          local family = "inserter-capacity-bonus"
          local base, growth = "mir-cost-base-" .. family, "mir-cost-growth-" .. family
          local legacy = 3.333333333333
          decoded.compact = {schema=1, settings={[base]=100}}
          decoded.full = {schema=1, settings={[base]=100, [growth]=legacy}}
          decoded.zeros = {schema=1, settings={[base]=0, [growth]=0}}
          local definition
          for _, row in ipairs(require("compatibility.modern_catalogue").continuations({})) do
            if row.family == family then definition = row end
          end
          local build = require("research.modern").continuation
          local function formula(receiver, profile)
            local startup = defaults()
            startup[base].value, startup[growth].value = receiver[1], receiver[2]
            startup[config.import_setting_name].value = "MIRSET1:" .. profile
            local resolved = config.resolve(startup, helpers)
            assert(startup[base].value == receiver[1] and startup[growth].value == receiver[2])
            return build(assert(definition), resolved).unit.count_formula
          end
          local old, inherited = {200, legacy}, {0, 0}
          local pinned = "457244.170105624*3.33333^(L-8)"
          assert(formula(old, "compact") == pinned)
          assert(formula(inherited, "compact") == "1708.59375*1.5^(L-8)")
          assert(formula(inherited, "full") == pinned)
          assert(formula(old, "zeros") == "900.00004921875*1.5^(L-8)")
          assert(formula(old, "compact") == pinned)
        ''')

    def test_malformed_import_falls_back_without_executing_input(self):
        self.lua.execute(r'''
          settings.startup["ips-cost-base-research_gears"].value = 345
          settings.startup[config.import_setting_name].value = "MIRSET1:missing"
          local result = config.resolve(settings.startup, helpers, function(message) reports[#reports + 1] = message end)
          assert(result.base_cost == 345 and #reports == 1)
          assert(reports[1] == "[more-infinite-research] Ignoring invalid MIR settings profile import")
        ''')

    def test_raw_json_import_bypasses_compressed_decode_and_preserves_empty_zero_false(self):
        # Published startup_settings_decode_reuse.lua, blob5c4ccb19: raw JSON
        # bypasses compressed decoding; zero/false and empty profiles retain
        # their meanings. These are controlled host codecs, not native timing.
        self.lua.execute(r'''
          local incoming = '{"schema":1,"settings":{"ips-enable-research_gears":false,"ips-research-time-research_gears":0}}'
          local empty = '{"schema":1,"settings":{}}'
          local parses = 0
          helpers.decode_string = function(_) error("raw JSON reached compressed decoder") end
          helpers.json_to_table = function(text)
            parses = parses + 1
            return decoded[text]
          end
          decoded[incoming] = {schema=1, settings={
            ["ips-enable-research_gears"]=false, ["ips-research-time-research_gears"]=0
          }}
          decoded[empty] = {schema=1, settings={}}
          settings.startup["ips-cost-base-research_gears"].value = 345
          settings.startup[config.import_setting_name].value = incoming
          local values = config.effective_values(settings.startup, helpers)
          assert(values["ips-enable-research_gears"] == false)
          assert(values["ips-research-time-research_gears"] == 0)
          assert(values["ips-cost-base-research_gears"] == 345 and parses == 1)
          settings.startup[config.import_setting_name].value = empty
          values = config.effective_values(settings.startup, helpers)
          assert(values["ips-enable-research_gears"] == true)
          assert(values["ips-cost-base-research_gears"] == 345 and parses == 2)
          assert(settings.startup[config.import_setting_name].value == empty)
          assert(settings.startup["ips-enable-research_gears"].value == true)
        ''')

    def test_profile_header_defaults_only_absent_values_and_refuses_false_or_zero(self):
        # Old raw profiles legitimately omit transport headers. A supplied
        # header is instead an identity claim: false, zero and wrong typed
        # values must not be treated as that legacy absence.
        self.lua.execute(r'''
          local enabled, time = "ips-enable-research_gears", "ips-research-time-research_gears"
          local legacy = {schema=1, settings={[enabled]=false, [time]=0}}
          local canonical = {schema=1, format=1, codec="canonical-json-deflate-base64",
            settings={[enabled]=false, [time]=0}}
          decoded.legacy_headers, decoded.canonical_headers = legacy, canonical
          for _, case in ipairs({
            {name="legacy_headers", source=legacy}, {name="canonical_headers", source=canonical}
          }) do
            local profile, err = codec.decode("MIRSET1:" .. case.name, helpers)
            assert(profile and err == nil and profile.format == 1
              and profile.codec == "canonical-json-deflate-base64")
            settings.startup[config.import_setting_name].value = "MIRSET1:" .. case.name
            local values = config.effective_values(settings.startup, helpers)
            assert(values[enabled] == false and values[time] == 0, case.name)
            assert(case.source.format == nil or case.source.format == 1)
            assert(case.source.codec == nil or case.source.codec == "canonical-json-deflate-base64")
            assert(case.source.settings[enabled] == false and case.source.settings[time] == 0)
          end

          local invalid = {
            false_value=false, zero_value=0, boolean_value=true, string_value="wrong", table_value={}, numeric_value=2
          }
          for _, field in ipairs({"format", "codec"}) do
            for label, value in pairs(invalid) do
              local name = field .. "_" .. label
              local source = {schema=1, settings={[enabled]=false, [time]=0}}
              source[field] = value
              decoded[name] = source
              local profile, err = codec.decode("MIRSET1:" .. name, helpers)
              assert(profile == nil and type(err) == "string"
                and err:find("unsupported profile " .. field, 1, true), name .. ": " .. tostring(err))
              settings.startup[enabled].value, settings.startup[time].value = true, 17
              settings.startup[config.import_setting_name].value = "MIRSET1:" .. name
              local reports = {}
              local values = config.effective_values(settings.startup, helpers,
                function(message) reports[#reports + 1] = message end)
              assert(values[enabled] == true and values[time] == 17 and #reports == 1, name)
              assert(source[field] == value, name .. " mutated decoded input")
              assert(source.settings[enabled] == false and source.settings[time] == 0,
                name .. " mutated decoded settings")
            end
          end
        ''')

    def test_missing_profile_helpers_fall_back_and_fresh_resolution_recovers(self):
        # The same published fixture requires raw fallback while helpers are
        # absent, then valid import after availability changes. Do not restore
        # the retired per-lookup cache or imply live startup settings mutation.
        self.lua.execute(r'''
          local incoming = "MIRSET1:recovery"
          decoded.recovery = {schema=1, settings={
            ["ips-cost-base-research_gears"]=777, ["ips-enable-research_gears"]=false
          }}
          settings.startup["ips-cost-base-research_gears"].value = 345
          settings.startup[config.import_setting_name].value = incoming
          local original = helpers
          local partial = {
            false, {},
            {encode_string=original.encode_string, decode_string=original.decode_string},
            {encode_string=original.encode_string, json_to_table=original.json_to_table},
            {decode_string=original.decode_string, json_to_table=original.json_to_table}
          }
          local function fallback(api)
            local errors = {}
            local values = config.effective_values(settings.startup, api,
              function(message) errors[#errors+1] = message end)
            assert(values["ips-cost-base-research_gears"] == 345)
            assert(values["ips-enable-research_gears"] == true)
            assert(#errors == 1 and errors[1] ==
              "[more-infinite-research] Ignoring invalid MIR settings profile import")
          end
          fallback(nil)
          for _, api in ipairs(partial) do fallback(api) end
          local values = config.effective_values(settings.startup, original)
          assert(values["ips-cost-base-research_gears"] == 777)
          assert(values["ips-enable-research_gears"] == false)
          assert(settings.startup["ips-cost-base-research_gears"].value == 345)
          assert(settings.startup[config.import_setting_name].value == incoming)
        ''')

    def test_codec_uses_fresh_text_conversion_and_current_supplied_helpers(self):
        # Published fixture5c4ccb19 and codec54e96103 preserve tostring input
        # and current helper results. This exercises the low-level host codec;
        # it does not assert metatable transport across Factorio remote.call.
        self.lua.execute(r'''
          decoded.first = {schema=1, settings={cap=40, enabled=false}}
          decoded.second = {schema=1, settings={cap=60, enabled=true}}
          local text = "MIRSET1:first"
          local input = setmetatable({}, {__tostring=function() return text end})
          local profile = assert(codec.decode(input, helpers))
          assert(profile.settings.cap == 40 and profile.settings.enabled == false)
          text = "MIRSET1:second"
          profile = assert(codec.decode(input, helpers))
          assert(profile.settings.cap == 60 and profile.settings.enabled == true)
          helpers.json_to_table = function(value)
            if value == "first" then return {schema=1, settings={cap=80, enabled=false}} end
            return {schema=1, settings={cap=70, enabled=true}}
          end
          profile = assert(codec.decode(input, helpers))
          assert(profile.settings.cap == 70 and profile.settings.enabled == true)
          helpers.decode_string = function(_) return "first" end
          profile = assert(codec.decode(input, helpers))
          assert(profile.settings.cap == 80 and profile.settings.enabled == false)
          assert(text == "MIRSET1:second")
        ''')

    def test_codec_has_canonical_identity_and_strict_compact_option(self):
        self.lua.execute(r'''
          local full = codec.current_profile({
            names = {"ips-cost-base-research_gears", "mir-enable-passive-repair"},
            value_resolver = function(name)
              if name == "ips-cost-base-research_gears" then return 8000 end
              return false
            end,
            is_default = config.is_default_value,
            compact = 1,
            metadata = {z = "last", a = "first"}
          })
          assert(full.metadata.export_mode == "full" and codec.count_settings(full) == 2)
          local compact = codec.current_profile({
            names = {"ips-cost-base-research_gears", "mir-enable-passive-repair"},
            value_resolver = function(name)
              if name == "ips-cost-base-research_gears" then return 8000 end
              return true
            end,
            is_default = config.is_default_value,
            compact = true
          })
          assert(compact.metadata.export_mode == "compact" and codec.count_settings(compact) == 1)
          local wire, err = codec.encode(full, helpers)
          assert(not err and wire:sub(1, 8) == "MIRSET1:")
          assert(last_encoded:find('"codec":"canonical-json-deflate-base64"', 1, true))
          assert(last_encoded:find('"format":1', 1, true))
          assert(last_encoded:find('"kind":"mir-settings-profile"', 1, true))
          assert(last_encoded:find('"schema":1', 1, true))
          local profile, decode_error = codec.decode("MIRSET1:", helpers)
          assert(profile == nil and decode_error == "empty")
          profile, decode_error = codec.decode("not-a-profile", helpers)
          assert(profile == nil and decode_error == "unsupported profile format")
        ''')

    def test_profile_export_metadata_is_detached_from_the_supplied_table(self):
        # current_profile is also used by explicit server and GUI export
        # callers. A result-only export_mode annotation must not overwrite
        # caller metadata, even on repeated full/compact conversions.
        self.lua.execute(r'''
          local nested = {marker = "unchanged"}
          local metadata = {export_mode = "original", owner = "caller", extra = nested}
          local options = {
            metadata = metadata,
            names = {"mir-enable-passive-repair"},
            value_resolver = function() return false end
          }
          local full = codec.current_profile(options)
          assert(metadata.export_mode == "original" and metadata.owner == "caller")
          assert(full.metadata ~= metadata and full.metadata.export_mode == "full"
            and full.metadata.owner == "caller" and full.metadata.extra == nested)
          assert(full.settings["mir-enable-passive-repair"] == false,
            "detaching export metadata must not discard a false setting")

          options.compact = true
          local compact = codec.current_profile(options)
          assert(compact.metadata ~= metadata and compact.metadata ~= full.metadata)
          assert(compact.metadata.export_mode == "compact"
            and full.metadata.export_mode == "full"
            and metadata.export_mode == "original",
            "converting an existing input twice must not rewrite prior metadata")
          compact.metadata.owner = "changed"
          assert(full.metadata.owner == "caller" and metadata.owner == "caller"
            and metadata.extra == nested,
            "mutating a result must not mutate sibling or caller top-level metadata")
        ''')

    def test_codec_rejects_nonfinite_and_cycle_without_silently_dropping_values(self):
        # The restricted export must not quietly omit malformed settings or
        # metadata, even at nested positions. This is a codec-only host check,
        # not a claim that registered Factorio settings admit these values.
        self.lua.execute(r'''
          local calls = 0
          local checked_helpers = {
            json_to_table = helpers.json_to_table,
            decode_string = helpers.decode_string,
            encode_string = function(text) calls = calls + 1; return text end,
          }
          local ok_wire, ok_error = codec.encode({
            mod = "example-mod",
            settings = {count = 0, enabled = false, nested = {limit = 1}},
            metadata = {tags = {"one", "two"}},
          }, checked_helpers)
          assert(ok_wire and not ok_error and calls == 1)
          assert(ok_wire:find('"count":0', 1, true))
          assert(ok_wire:find('"enabled":false', 1, true))
          assert(ok_wire:find('"limit":1', 1, true))
          assert(ok_wire:find('"mod":"example-mod"', 1, true))

          local invalid_profiles = {
            {settings = {good = false, bad = math.huge}},
            {settings = {good = 0, deep = {bad = -math.huge}}},
            {settings = {good = true, deep = {bad = 0/0}}},
            {settings = {good = false}, metadata = {nested = {bad = math.huge}}},
          }
          for _, profile in ipairs(invalid_profiles) do
            local wire, err = codec.encode(profile, checked_helpers)
            assert(wire == nil and err == "profile contains a non-finite number",
              "bad numeric data was silently discarded")
          end

          local unsupported_profiles = {
            {settings = {good = false, bad = function() end}},
            {settings = {good = 0}, metadata = {bad = function() end}},
          }
          for _, profile in ipairs(unsupported_profiles) do
            local wire, err = codec.encode(profile, checked_helpers)
            assert(wire == nil and err == "profile contains an unsupported value",
              "unsupported data was silently discarded")
          end

          for _, metadata in ipairs({"scalar", false, true, 1}) do
            local wire, err = codec.encode({settings = {good = false}, metadata = metadata}, checked_helpers)
            assert(wire == nil and err == "profile metadata must be a table",
              "scalar metadata was silently discarded")
          end

          for _, mod in ipairs({false, true, 1, {}, function() end, ""}) do
            local wire, err = codec.encode({mod = mod, settings = {good = false}}, checked_helpers)
            assert(wire == nil and err == "profile mod must be a non-empty string",
              "invalid mod identity was silently changed")
          end

          local envelope_opponents = {
            {profile = {schema = false, settings = {good = false}}, error = "unsupported profile schema false"},
            {profile = {kind = false, settings = {good = false}}, error = "unsupported profile kind false"},
          }
          for _, opponent in ipairs(envelope_opponents) do
            local wire, err = codec.encode(opponent.profile, checked_helpers)
            assert(wire == nil and err == opponent.error,
              "false envelope identity was silently defaulted")
          end

          local settings_cycle = {}
          settings_cycle.self = settings_cycle
          local wire, err = codec.encode({settings = {good = false, bad = settings_cycle}}, checked_helpers)
          assert(wire == nil and err == "profile contains a cycle",
            "cyclic setting data was silently discarded")
          local metadata_cycle = {}
          metadata_cycle.nested = {parent = metadata_cycle}
          wire, err = codec.encode({settings = {good = false}, metadata = metadata_cycle}, checked_helpers)
          assert(wire == nil and err == "profile contains a cycle",
            "cyclic metadata was silently discarded")
          assert(calls == 1, "malformed values reached the compression/string encoder")
        ''')

    def test_codec_rejects_nested_nonstring_object_keys_before_the_encoder(self):
        # JSON object keys are strings.  A numeric key in a nested object can
        # otherwise collide with its textual spelling during JSON emission.
        # Dense arrays remain valid because their numeric keys are positions,
        # not JSON object names.
        self.lua.execute(r'''
          local calls = 0
          local checked_helpers = {
            json_to_table = helpers.json_to_table,
            decode_string = helpers.decode_string,
            encode_string = function(text) calls = calls + 1; return text end,
          }
          local valid, valid_error = codec.encode({
            settings = {x = {"first", "second"}},
            metadata = {labels = {"one", "two"}},
          }, checked_helpers)
          assert(valid and not valid_error and calls == 1,
            "dense nested arrays must remain valid JSON values")

          local opponents = {
            {settings = {x = {[1] = "number", ["1"] = "string"}}},
            {settings = {good = false}, metadata = {x = {[1] = "number", ["1"] = "string"}}},
            {settings = {x = {[1] = "first", [3] = "third"}}},
            {settings = {good = 0}, metadata = {x = {[1] = "first", [3] = "third"}}},
          }
          for _, profile in ipairs(opponents) do
            local wire, err = codec.encode(profile, checked_helpers)
            assert(wire == nil and err == "profile object key must be a string",
              "non-string nested object key was silently made lossy")
          end
          assert(calls == 1, "lossy object keys reached the compression/string encoder")
        ''')

    def test_all_registered_effect_defaults_export_in_full_and_disappear_in_compact(self):
        # Published round-trip fixture635deae0 tests the entire effect-setting
        # surface, independently of any serializer's selected examples/counts.
        self.lua.execute(r'''
          expected_effect_defaults = {}
          for _, spec in ipairs(config.prototypes()) do
            if spec.name:find("^ips%-effect%-per%-level%-") or spec.name:find("^mir%-effect%-per%-level%-") then
              assert(spec.type == "int-setting" or spec.type == "double-setting")
              assert(config.validate_value(spec.name, spec.default_value))
              if spec.minimum_value ~= nil then
                assert(not config.validate_value(spec.name, spec.minimum_value - 1))
              end
              if spec.maximum_value ~= nil then
                assert(not config.validate_value(spec.name, spec.maximum_value + 1))
              end
              expected_effect_defaults[spec.name] = spec.default_value
            end
          end
          full_effect_wire = assert(facade.export_string({compact=false}))
          compact_effect_wire = assert(facade.export_string({compact=true}))
        ''')
        expected = dict(self.lua.globals().expected_effect_defaults.items())
        self.assertIn("ips-effect-per-level-research_gears", expected)
        self.assertIn("mir-effect-per-level-weapon-shooting-speed", expected)
        for mode in ["full", "compact"]:
            wire = self.lua.globals()[mode + "_effect_wire"]
            self.assertTrue(wire.startswith("MIRSET1:"))
            profile = json.loads(wire[len("MIRSET1:"):])
            self.assertEqual(profile["metadata"]["export_mode"], mode)
            settings_values = profile["settings"]
            # The empty Lua table encodes as []; this port checks zero
            # settings, as the published fixture does, not object spelling.
            if isinstance(settings_values, list):
                self.assertEqual(settings_values, [])
                settings_values = {}
            self.assertIsInstance(settings_values, dict)
            effects = {name: value for name, value in settings_values.items()
                       if name.startswith(("ips-effect-per-level-", "mir-effect-per-level-"))}
            self.assertEqual(effects, expected if mode == "full" else {})

    def test_published_numeric_dropdown_imports_reach_effects_and_export_without_raw_writes(self):
        # Independent inputs/ranges from published4.7.3's profile catalogue
        # and round-trip fixture635deae0, not native dropdown values.
        self.lua.execute(r'''
          portable_values = {
            ["mir-pipeline-extent-multiplier"]=123.45,
            ["mir-prototype-productivity-cap"]=4321.5,
            ["mir-prototype-efficiency-cap"]=-83.25,
            ["mir-prototype-pollution-cap"]=-91.125,
            ["mir-prototype-speed-floor"]=-75.5,
            ["mir-prototype-speed-cap"]=1234.5,
            ["mir-prototype-quality-cap"]=678.9,
            ["mir-recycling-return-chance"]=12.34,
          }
          for name,value in pairs(portable_values) do
            local ok,why=config.validate_value(name,value)
            assert(ok,name..": "..tostring(why))
            assert(config.spec(name).type=="string-setting")
          end
          decoded.portable={schema=1,settings=portable_values}
          settings.startup[config.import_setting_name].value="MIRSET1:portable"
          local status=facade.validate_string("MIRSET1:portable")
          assert(status.valid and status.recognized==8 and status.invalid==0 and status.unknown==0)
          local values=config.resolve(settings.startup,helpers)
          for name,value in pairs(portable_values) do
            assert(values.options[name]==value)
            assert(settings.startup[name].value==config.default_value(name))
          end
          local raw={recipe={ordinary={maximum_productivity=1}},
            ["assembling-machine"]={a={effect_receiver={foreign=7}}},
            pipe={p={fluid_box={max_pipeline_extent=100}}}}
          require("overrides.prototype_limits").apply(raw,values.options)
          require("overrides.pipeline_extent").apply(raw,values.options["mir-pipeline-extent-multiplier"])
          local receiver=raw["assembling-machine"].a.effect_receiver
          assert(math.abs(raw.recipe.ordinary.maximum_productivity-43.215)<1e-12)
          assert(math.abs(receiver.consumption_limits.low+.8325)<1e-12)
          assert(math.abs(receiver.pollution_limits.low+.91125)<1e-12)
          assert(receiver.speed_limits.low==-.755 and receiver.speed_limits.high==12.345)
          assert(receiver.quality_limits.high==6.789 and receiver.foreign==7)
          assert(raw.pipe.p.fluid_box.max_pipeline_extent==123)
          portable_wire=assert(facade.export_string({compact=false}))
          assert(settings.startup[config.import_setting_name].value=="MIRSET1:portable")
        ''')
        exported = json.loads(self.lua.globals().portable_wire[len("MIRSET1:"):])["settings"]
        for name, value in self.lua.globals().portable_values.items():
            self.assertEqual(exported[name], value)

    def test_published_import_only_boundaries_and_aliases_do_not_expand_dropdowns(self):
        self.lua.execute(r'''
          local ranges={
            {"mir-pipeline-extent-multiplier",.1,100000},
            {"mir-prototype-productivity-cap",0,100000},
            {"mir-prototype-efficiency-cap",-99.99,0},
            {"mir-prototype-pollution-cap",-99.99,0},
            {"mir-prototype-speed-floor",-99.99,0},
            {"mir-prototype-speed-cap",0,100000},
            {"mir-prototype-quality-cap",0,100000},
            {"mir-recycling-return-chance",0,25},
          }
          for _,row in ipairs(ranges) do
            assert(config.validate_value(row[1],row[2]) and config.validate_value(row[1],row[3]))
            for _,bad in ipairs({row[2]-.01,row[3]+.01,true,{},0/0,math.huge,-math.huge}) do
              assert(not config.validate_value(row[1],bad),row[1].." accepted invalid import")
            end
          end
          assert(not config.validate_value("mir-science-pack-ingredient-policy",12.34))
          assert(not config.validate_value("not-an-authored-setting",12.34))
          local aliases={
            ["mir-prototype-speed-cap"]="bonus-100000",
            ["mir-prototype-quality-cap"]="bonus-100000",
            ["mir-recycling-return-chance"]="percent-25",
          }
          for name,value in pairs(aliases) do
            assert(config.validate_value(name,value))
            for _,visible in ipairs(config.spec(name).allowed_values) do assert(visible~=value) end
          end
          decoded.aliases={schema=1,settings=aliases}
          settings.startup[config.import_setting_name].value="MIRSET1:aliases"
          local effective=config.effective_values(settings.startup,helpers)
          for name,value in pairs(aliases) do assert(effective[name]==value) end
          decoded.invalid={schema=1,settings={["mir-recycling-return-chance"]=25.1}}
          settings.startup[config.import_setting_name].value="MIRSET1:invalid"
          effective=config.effective_values(settings.startup,helpers)
          assert(effective["mir-recycling-return-chance"]==config.default_value("mir-recycling-return-chance"))
          settings.startup[config.import_setting_name].value=""
          settings.startup["mir-pipeline-extent-multiplier"].value=123.45
          assert(not pcall(config.effective_values,settings.startup,helpers),"raw dropdown admitted a numeric import")
        ''')

    def test_runtime_facade_exports_effective_values_and_reports_read_only_counts(self):
        self.lua.execute(r'''
          settings.startup[config.import_setting_name].value = "MIRSET1:effective"
          decoded.effective = {schema=1, settings={
            ["ips-cost-base-research_gears"] = 901,
            ["mir-enable-passive-repair"] = true,
            ["mir-unrestricted-modules"] = true
          }}
          local wire, err = facade.export_string({compact = false})
          assert(not err and wire:sub(1, 8) == "MIRSET1:")
          assert(last_encoded:find('"ips%-cost%-base%-research_gears":901'))
          assert(last_encoded:find('"mir%-enable%-passive%-repair":true'))
          assert(last_encoded:find('"mir%-unrestricted%-modules":true'))
          local settings_part = last_encoded:sub(assert(last_encoded:find('"settings":{', 1, true)))
          assert(not settings_part:find(config.import_setting_name, 1, true))
          decoded.status = {schema=1, settings={
            ["ips-cost-base-research_gears"] = 901,
            ["ips-cost-growth-research_gears"] = 1001,
            [config.import_setting_name] = "ignored",
            unknown = 1
          }}
          local status = facade.validate_string("MIRSET1:status")
          assert(status.valid and status.recognized == 1 and status.invalid == 1 and status.unknown == 2)
          assert(status.import_setting == config.import_setting_name)
          local invalid = facade.validate_string("MIRSET1:bad-decode")
          assert(invalid.valid == false and invalid.error == "profile string decoding failed")
        ''')

    def test_settings_queries_and_runtime_profile_facade_work_after_module_loading_closes(self):
        # Port the published settings-catalogue lifecycle regression without
        # restoring its retired compiler-profile/provider transport.
        self.lua.execute(r'''
          local names, prototypes = config.registered_names(), config.prototypes()
          settings.startup[config.import_setting_name].value = "MIRSET1:lifecycle"
          decoded.lifecycle = {schema=1, settings={
            ["ips-enable-research_gears"] = false,
            ["ips-research-time-research_gears"] = 0,
            ["ips-cost-base-research_gears"] = 777
          }}
          require = function(name) error("post-parse require: " .. tostring(name)) end
          game = setmetatable({}, {__index=function() error("settings query read game") end})
          storage = setmetatable({}, {__index=function() error("settings query read storage") end,
            __newindex=function() error("settings query wrote storage") end})

          local after_names, after_prototypes = config.registered_names(), config.prototypes()
          assert(#after_names == #names and #after_prototypes == #prototypes)
          for index, name in ipairs(names) do
            assert(after_names[index] == name)
            local spec = config.spec(name)
            assert(spec.name == name and config.default_value(name) == spec.default_value)
            assert(config.validate_value(name, spec.default_value))
          end
          local effective = config.effective_values(settings.startup, helpers)
          assert(effective["ips-enable-research_gears"] == false)
          assert(effective["ips-research-time-research_gears"] == 0)
          assert(effective["ips-cost-base-research_gears"] == 777)
          local status = facade.validate_string("MIRSET1:lifecycle")
          assert(status.valid and status.recognized == 3 and status.invalid == 0 and status.unknown == 0)
          local wire, err = facade.export_string({compact=false})
          assert(not err and wire:sub(1,8) == "MIRSET1:")
          assert(last_encoded:find('"ips-enable-research_gears":false',1,true))
          assert(last_encoded:find('"ips-research-time-research_gears":0',1,true))
          assert(last_encoded:find('"ips-cost-base-research_gears":777',1,true))
          assert(settings.startup[config.import_setting_name].value == "MIRSET1:lifecycle")
          assert(settings.startup["ips-enable-research_gears"].value == true)
        ''')

    def test_settings_descriptors_remain_stable_after_caller_mutation_and_parse_closure(self):
        self.lua.execute(r'''
          local function copy(value)
            if type(value) ~= "table" then return value end
            local result = {}
            for key, child in pairs(value) do result[key] = copy(child) end
            return result
          end
          local function same(actual, expected)
            assert(type(actual) == type(expected), "descriptor type changed")
            if type(expected) ~= "table" then assert(actual == expected, "descriptor value changed"); return end
            for key, child in pairs(expected) do same(actual[key], child) end
            for key in pairs(actual) do assert(expected[key] ~= nil, "descriptor gained a field") end
          end
          local function mutate(value)
            for key, child in pairs(value) do
              if type(child) == "table" then mutate(child)
              elseif type(child) == "string" then value[key] = "caller-mutated"
              elseif type(child) == "number" then value[key] = child + 1
              elseif type(child) == "boolean" then value[key] = not child end
            end
          end
          local names = copy(config.registered_names())
          local prototypes = copy(config.prototypes())
          local specs = {}
          for _, name in ipairs(names) do specs[name] = copy(config.spec(name)) end
          require = function(name) error("post-parse require: " .. tostring(name)) end
          mutate(config.registered_names())
          mutate(config.prototypes())
          for _, name in ipairs(names) do mutate(config.spec(name)) end
          same(config.registered_names(), names)
          same(config.prototypes(), prototypes)
          for _, name in ipairs(names) do
            same(config.spec(name), specs[name])
            assert(config.default_value(name) == specs[name].default_value)
          end
        ''')


    def test_codec_rejects_setting_name_coercion_before_encoding(self):
        # The public restricted codec is also callable with arbitrary Lua
        # tables. tostring(1) collides with the distinct string key "1";
        # malformed inputs must not produce a silently incomplete MIRSET1.
        # Registered MIR settings already have non-empty string identities.
        self.lua.execute(r'''
          local calls, encoded = 0, nil
          local checked_helpers = {
            json_to_table = helpers.json_to_table,
            decode_string = helpers.decode_string,
            encode_string = function(text)
              calls = calls + 1
              encoded = text
              return text
            end,
          }
          local good, good_error = codec.encode({
            settings = {
              ["ips-enable-research_gears"] = false,
              ["future-profile-setting"] = 0,
            }
          }, checked_helpers)
          assert(good and good_error == nil and calls == 1)
          assert(encoded:find('"ips-enable-research_gears":false', 1, true))
          assert(encoded:find('"future-profile-setting":0', 1, true))

          local invalid = {
            {settings = {[1] = true, ["1"] = false}},
            {settings = {[false] = true, ["false"] = false}},
            {settings = {[""] = false}},
            {settings = {[{}] = "foreign"}},
          }
          for _, profile in ipairs(invalid) do
            local token, err = codec.encode(profile, checked_helpers)
            assert(token == nil and err == "profile setting name must be a non-empty string",
              "non-string or empty setting name was coerced to a serialized identity")
          end
          assert(calls == 1, "invalid setting-key input reached the string encoder")
        ''')

    def test_real_888_descriptor_profile_survives_versioned_settings_dat_and_raw_conflicts(self):
        # Host-only cross-language transport control. The profile uses an
        # identity helper codec, NOT Factorio's compressed MIRSET1 wire format.
        # In particular, neither a native import nor a save upgrade is proven.
        sys.path.insert(0, str(ROOT / "tools"))
        import read_mod_settings_dat as dat_reader
        import write_mod_settings_dat as dat_writer

        self.lua.globals().json_to_lua_profile = (
            lambda text: self.lua.table_from(json.loads(text), recursive=True))
        self.lua.execute("""
          helpers.json_to_table = json_to_lua_profile
          settings.startup["ips-enable-research_gears"].value = false
          settings.startup["ips-cost-base-research_gears"].value = 1
          settings.startup["ips-research-time-research_gears"].value = 0
          settings.startup["mir-enable-passive-repair"].value = true
          settings.startup["mir-unrestricted-modules"].value = false
        """)
        names = self.lua.eval("config.registered_names()")
        source = self.lua.eval("config.effective_values(settings.startup, helpers)")
        expected = {names[i]: source[names[i]] for i in range(1, len(names) + 1)}
        self.assertEqual(len(expected), 888)
        token = self.lua.eval("facade.export_string()")
        self.assertTrue(token.startswith("MIRSET1:"))

        descriptors = self.lua.eval("config.prototypes()")
        raw = {descriptors[i]["name"]: descriptors[i]["default_value"]
               for i in range(1, len(descriptors) + 1)}
        self.assertEqual(len(raw), 889)  # 888 exported plus the import carrier.
        raw.update({
            "mir-settings-profile-import": token,
            "ips-enable-research_gears": True,
            "ips-cost-base-research_gears": 8000,
            "ips-research-time-research_gears": 1,
            "mir-unrestricted-modules": True,
        })

        for engine in ("2.0.77", "2.1.23"):
            with self.subTest(engine=engine):
                encoded = dat_writer.encode(engine, raw)
                decoded = dat_reader.decode(encoded)
                self.assertEqual(decoded["engine"], engine)
                self.assertEqual(decoded["startup"], raw)
                self.assertIs(decoded["startup"]["mir-unrestricted-modules"], True)
                self.assertIs(decoded["startup"]["ips-enable-research_gears"], True)
                self.assertEqual(decoded["startup"]["ips-cost-base-research_gears"], 8000.0)
                self.assertEqual(decoded["startup"]["mir-settings-profile-import"], token)

                # Deliver every decoded scalar, not a hand-picked artificial
                # subset, to the shipped Lua profile resolver.
                active = self.lua.table_from(
                    {name: {"value": value} for name, value in decoded["startup"].items()},
                    recursive=True)
                self.lua.globals().settings.startup = active
                effective = self.lua.eval("config.effective_values(settings.startup, helpers)")
                self.assertEqual({name: effective[name] for name in expected}, expected)
                self.assertIs(effective["ips-enable-research_gears"], False)
                self.assertIs(effective["mir-unrestricted-modules"], False)
                self.assertIs(effective["mir-enable-passive-repair"], True)
                self.assertEqual(effective["ips-cost-base-research_gears"], 1)
                self.assertEqual(effective["ips-research-time-research_gears"], 0)
                # Profile precedence must not silently rewrite the raw wire.
                self.assertIs(active["mir-unrestricted-modules"]["value"], True)
                self.assertEqual(active["ips-cost-base-research_gears"]["value"], 8000.0)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(SettingsProfileTests)
    )
    sys.exit(0 if result.wasSuccessful() else 1)
