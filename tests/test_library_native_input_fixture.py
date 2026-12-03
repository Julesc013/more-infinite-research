"""Independent input-observer controls with native-shaped doubles, not native input evidence."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import mir_test_versions as SHARED
from historical_sources import read_legacy_settings_probe

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/library-native-input"
MIR_517_F210 = SHARED.alias_for("5.0.17", "f210").distribution_version
MIR_517_F200 = SHARED.alias_for("5.0.17", "f200").distribution_version


def plain(value):
    if not hasattr(value, "items"):
        return value
    values = list(value.items())
    if values and {k for k, _ in values} == set(range(1, len(values)+1)):
        return [plain(value[i]) for i in range(1, len(values)+1)]
    return {k: plain(v) for k, v in values}


class LibraryNativeInputFixtureControls(unittest.TestCase):
    def test_imported_preservation_501_metadata_changes_only_the_exact_mir_dependency(self):
        directory = ROOT / "tests/fixtures/migration-origins/f200-110-successor"
        for target, engine, player in [("f200", "2.0.77", "5.0.20001"), ("f210", "2.1.23", "5.0.21001")]:
            with self.subTest(target=target):
                old = json.loads((directory / f"info-{target}-source-defaults.json").read_text())
                new = json.loads((directory / f"info-{target}-source-defaults-501.json").read_text())
                expected = dict(old, dependencies=[f"base = {engine}", f"more-infinite-research = {player}"])
                self.assertEqual(new, expected)
                self.assertNotEqual(old["dependencies"], expected["dependencies"])
                self.assertEqual(new["name"], "mir-fixture-mir5-migration-origin-f200-110-source")
                self.assertEqual(new["version"], "0.3.0" if target == "f200" else "0.4.0")

    def test_r16_r17_profiles_reconstruct_exact_preservation_archives(self):
        records = [json.loads((ROOT / f"spec/evidence/library-native-input-imported110-prepared-blackglass-r{number:02}.json").read_text()) for number in (4, 5)]
        for record, prepared in [(record, prepared) for record in records for prepared in record["profiles"]]:
            profile = json.loads((ROOT / prepared["profile"]["source"]).read_text())
            historical = next(row for row in profile["mods"] if row["name"] == "mir-fixture-mir5-migration-origin-f200-110-source")
            root = historical["name"] + "_" + historical["version"]
            output = io.BytesIO()
            members = prepared["owned_imported_fixture_members"]
            self.assertEqual([member["destination"] for member in members], ["control.lua", "catalogue.lua", "data-final-fixes.lua", "settings-updates.lua", "info.json"])
            with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
                for member in members:
                    data = subprocess.check_output(["git", "show", member["source_revision"] + ":" + member["source"]], cwd=ROOT)
                    self.assertEqual(len(data), member["bytes"])
                    self.assertEqual(hashlib.sha256(data).hexdigest().upper(), member["sha256"])
                    if member["destination"] != "info.json":
                        original_revision = "dc3bb5899bac55396fd865fb2a504ce213b07bec"
                        if "fixture_guard_source" in record and member["destination"] in {"control.lua", "data-final-fixes.lua", "settings-updates.lua"}:
                            self.assertEqual(record["fixture_guard_source"], "9c6f952aaf2fea0348a910016c3a2c3c4e3937ef")
                            original_revision = record["fixture_guard_source"]
                        original = subprocess.check_output(["git", "show", original_revision + ":" + member["source"]], cwd=ROOT)
                        self.assertEqual(data, original)
                    else:
                        info = json.loads(data)
                        player = next(row for row in profile["mods"] if row["name"] == "more-infinite-research")
                        self.assertEqual(info["dependencies"], ["base = " + profile["engine"]["version"], "more-infinite-research = " + player["version"]])
                    entry = zipfile.ZipInfo(root + "/" + member["destination"], date_time=(1980, 1, 1, 0, 0, 0))
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    entry.compress_type = zipfile.ZIP_STORED
                    archive.writestr(entry, data)
            digest = hashlib.sha256(output.getvalue()).hexdigest().upper()
            self.assertEqual(digest, profile["archive_sha256"][root + ".zip"])
            self.assertEqual(digest, prepared["frozen_player_and_observer_archives"][root + ".zip"])

    def test_r18_preparation_changes_only_the_f200_observer_input_epoch(self):
        previous = json.loads((ROOT / "spec/evidence/library-native-input-imported110-prepared-blackglass-r05.json").read_text(encoding="utf-8"))
        current = json.loads((ROOT / "spec/evidence/library-native-input-imported110-prepared-blackglass-r06.json").read_text(encoding="utf-8"))
        self.assertEqual(current["profiles"][1], previous["profiles"][1])
        self.assertEqual(current["player_source_commit"], previous["player_source_commit"])
        self.assertEqual(current["player_tree"], previous["player_tree"])
        self.assertEqual(current["changed_player_members"], [])
        before, prepared = previous["profiles"][0], current["profiles"][0]
        for field in ("protected_input_save", "owned_imported_fixture_members"):
            self.assertEqual(prepared[field], before[field])
        profile_bytes = subprocess.check_output(["git", "show", prepared["profile"]["source_revision"] + ":" + prepared["profile"]["source"]], cwd=ROOT)
        self.assertEqual(len(profile_bytes), prepared["profile"]["bytes"])
        self.assertEqual(hashlib.sha256(profile_bytes).hexdigest().upper(), prepared["profile"]["sha256"])
        profile = json.loads(profile_bytes)
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
            for member in prepared["owned_input_observer_members"]:
                data = subprocess.check_output(["git", "show", member["source_revision"] + ":" + member["source"]], cwd=ROOT)
                self.assertEqual(len(data), member["bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest().upper(), member["sha256"])
                entry = zipfile.ZipInfo("mir-fixture-mir5-library-native-input_0.3.3/" + member["destination"], (1980, 1, 1, 0, 0, 0))
                entry.create_system, entry.external_attr = 3, 0o100644 << 16
                archive.writestr(entry, data)
        archive_name = "mir-fixture-mir5-library-native-input_0.3.3.zip"
        digest = hashlib.sha256(output.getvalue()).hexdigest().upper()
        self.assertEqual(digest, profile["archive_sha256"][archive_name])
        self.assertEqual(digest, prepared["frozen_player_and_observer_archives"][archive_name])
        self.assertNotEqual(digest, before["frozen_player_and_observer_archives"][archive_name])
        for name, checksum in before["frozen_player_and_observer_archives"].items():
            if name != archive_name:
                self.assertEqual(prepared["frozen_player_and_observer_archives"][name], checksum)
        self.assertFalse(current["independent_removed_slot_oracle"]["actual_native_execution"])

    def test_r20_witness_inputs_keep_published_player_saves_and_exact_archive_identity(self):
        previous = json.loads((ROOT / "spec/evidence/library-native-input-imported110-prepared-blackglass-r06.json").read_text())
        current = json.loads((ROOT / "spec/evidence/library-native-input-imported110-prepared-blackglass-r07.json").read_text())
        self.assertEqual(current["status"], "public-observer-and-actor-prepared-private-caller-not-yet-bound")
        self.assertEqual(current["source_commit"], "61393d0a0e83a86edd9c1443c102e6a5e1168fba")
        for field in ("player_source_commit", "player_tree", "public_helper_pins", "fixture_guard_source"):
            self.assertEqual(current[field], previous[field])
        self.assertEqual(current["changed_player_members"], [])
        self.assertFalse(current["performance_acceptance"])
        self.assertFalse(current["release_qualification"])
        self.assertFalse(current["independent_action_target_oracle"]["native_execution"])
        expected = {
            "f200": ("2.0.77", "5.0.20001", "1024x576", "91E5B2C3BEF4D18932816204E57C5627F507708FE456DF2E349F6C263B50F7F9"),
            "f210": ("2.1.23", "5.0.21001", "1280x720", "CC201B3C73BDC9A632864059C1E9112C2F588C20DACBD42E8B9AB1F1421152B4"),
        }
        archive_name = "mir-fixture-mir5-library-native-input_0.3.4.zip"
        for before, prepared in zip(previous["profiles"], current["profiles"], strict=True):
            with self.subTest(target=prepared["target"]):
                self.assertEqual(prepared["target"], before["target"])
                for field in ("protected_input_save", "owned_imported_fixture_members"):
                    self.assertEqual(prepared[field], before[field])
                reference = prepared["profile"]
                raw = subprocess.check_output(["git", "show", reference["source_revision"] + ":" + reference["source"]], cwd=ROOT)
                self.assertEqual(len(raw), reference["bytes"])
                self.assertEqual(hashlib.sha256(raw).hexdigest().upper(), reference["sha256"])
                self.assertEqual(raw, (ROOT / reference["source"]).read_bytes())
                profile = json.loads(raw)
                engine, player, requested, checksum = expected[prepared["target"]]
                mods = {m["name"]: m["version"] for m in profile["mods"] if m["enabled"]}
                self.assertEqual(mods["base"], engine)
                self.assertEqual(mods["more-infinite-research"], player)
                self.assertEqual(mods["mir-fixture-mir5-library-native-input"], "0.3.4")
                self.assertEqual(profile["display"]["requested_window"], requested)
                self.assertEqual(profile["display"]["actual_owned_client_geometry_required"], [1280, 720])
                self.assertTrue(profile["native_action_target_witness"]["fresh_report_before_each_actor"])
                self.assertTrue(profile["native_action_target_witness"]["actual_native_click_event_before_text"])
                self.assertFalse(profile["native_action_target_witness"]["focus_getter_claimed"])
                output = io.BytesIO()
                with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
                    for member in prepared["owned_input_observer_members"]:
                        self.assertEqual(member["source_revision"], current["source_commit"])
                        data = subprocess.check_output(["git", "show", member["source_revision"] + ":" + member["source"]], cwd=ROOT)
                        self.assertEqual(len(data), member["bytes"])
                        self.assertEqual(hashlib.sha256(data).hexdigest().upper(), member["sha256"])
                        entry = zipfile.ZipInfo("mir-fixture-mir5-library-native-input_0.3.4/" + member["destination"], (1980, 1, 1, 0, 0, 0))
                        entry.create_system, entry.external_attr = 3, 0o100644 << 16
                        archive.writestr(entry, data)
                self.assertEqual(hashlib.sha256(output.getvalue()).hexdigest().upper(), checksum)
                with zipfile.ZipFile(io.BytesIO(output.getvalue())) as archive:
                    self.assertIsNone(archive.testzip())
                    info = json.loads(archive.read("mir-fixture-mir5-library-native-input_0.3.4/info.json"))
                    self.assertEqual(info["version"], "0.3.4")
                    self.assertIn("base = " + engine, info["dependencies"])
                    self.assertIn("~ more-infinite-research = " + player, info["dependencies"])
                self.assertEqual(profile["archive_sha256"][archive_name], checksum)
                self.assertEqual(prepared["frozen_player_and_observer_archives"][archive_name], checksum)
                for name, digest in before["frozen_player_and_observer_archives"].items():
                    if name != "mir-fixture-mir5-library-native-input_0.3.3.zip":
                        self.assertEqual(prepared["frozen_player_and_observer_archives"][name], digest)

    def test_input_metadata_keeps_required_versions_without_mir_runtime_order_edges(self):
        historical = "mir-fixture-mir5-migration-origin-f200-110-source"
        fixture = "mir-fixture-mir5-library-native-input"
        cases = {
            "f200": ("2.0.77", "5.0.20000", "0.3.0",
                      (
                          ROOT / "tests/profiles/library-native-input-imported110-f200-2077-r12.json",
                          ROOT / "tests/profiles/library-native-input-imported110-f200-2077-r13.json",
                      ),
                      FIXTURE / "info-input-identity-f200.json"),
            "f210": ("2.1.23", "5.0.21000", "0.4.0",
                      (
                          ROOT / "tests/profiles/library-native-input-imported110-f210-2123-r12.json",
                          ROOT / "tests/profiles/library-native-input-imported110-f210-2123-r13.json",
                      ),
                      FIXTURE / "info-input-identity-f210.json"),
        }
        control = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        self.assertIn(f'require("__{historical}__/catalogue")', control)
        self.assertIn('script.active_mods["more-infinite-research"]', control)
        self.assertIn("script.active_mods[historical.fixture]", control)
        parser = ROOT / "tools/lib/compatibility/LibraryActivation.ps1"

        for target, (base, mir, source_version, profile_paths, info_path) in cases.items():
            for profile_path in profile_paths:
                info = json.loads(info_path.read_text(encoding="utf-8"))
                profile = json.loads(profile_path.read_text(encoding="utf-8"))
                expected_dependencies = [
                    f"base = {base}",
                    f"~ more-infinite-research = {mir}",
                    f"~ {historical} = {source_version}",
                ]
                self.assertEqual(info["dependencies"], expected_dependencies)
                self.assertEqual(
                    [(row["name"], row["version"], row["enabled"]) for row in profile["mods"]],
                    [
                        ("base", base, True),
                        ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
                        ("more-infinite-research", mir, True),
                        (historical, source_version, True),
                        (fixture, "0.3.0", True),
                    ],
                )
                # Factorio orders runtime handlers by dependency depth then natural
                # mod name.  The two order-neutral required rows leave this observer
                # at base depth, before MIR and the historical fixture.
                order = [
                    "base",
                    "mir-fixture-mir5-active-mods-observer",
                    fixture,
                    "more-infinite-research",
                    historical,
                ]
                self.assertLess(order.index(fixture), order.index("more-infinite-research"))
                self.assertLess(order.index(fixture), order.index(historical))

                def quote(path):
                    return str(path).replace("'", "''")

                command = f"""
                    $ErrorActionPreference = 'Stop'
                    . '{quote(parser)}'
                    $info = Get-Content -Raw -LiteralPath '{quote(info_path)}' | ConvertFrom-Json -AsHashtable
                    $profile = Get-Content -Raw -LiteralPath '{quote(profile_path)}' | ConvertFrom-Json -AsHashtable
                    $rows = @($info.dependencies | ForEach-Object {{ ConvertFrom-MIRDependencyString -Dependency $_ }})
                    if ($rows.Count -ne 3 -or $rows[0].kind -cne 'required' -or -not $rows[0].required) {{ throw 'base dependency is not required' }}
                    foreach ($row in @($rows[1], $rows[2])) {{
                      if ($row.kind -cne 'no_order' -or -not $row.required) {{ throw 'order-neutral dependency is not required' }}
                    }}
                    $selected = [Collections.Generic.List[object]]::new()
                    foreach ($row in @($profile.mods)) {{
                      $metadata = if ($row.name -ceq '{fixture}') {{ $info }} else {{ @{{ dependencies = @() }} }}
                      $selected.Add([pscustomobject]@{{ name = $row.name; version = $row.version; info = $metadata }})
                    }}
                    Assert-MIRLibraryDependencies -Selected $selected.ToArray()
                """
                completed = subprocess.run(
                    ["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)

    def test_501_f210_profile_pins_the_public_beta_and_distinct_observer(self):
        profile_path = ROOT / "tests/profiles/library-native-input-imported110-f210-2123-r14.json"
        info_path = FIXTURE / "info-input-identity-f210-501.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        info = json.loads(info_path.read_text(encoding="utf-8"))
        historical = "mir-fixture-mir5-migration-origin-f200-110-source"
        fixture = "mir-fixture-mir5-library-native-input"

        self.assertEqual(profile["kind"], "mir5-library-native-input-imported110-native-selection")
        self.assertEqual(profile["target"], "f210")
        self.assertEqual(profile["engine"], {
            "version": "2.1.23",
            "sha256": "8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38",
        })
        self.assertEqual(profile["protected_input_save"]["sha256"],
                         "8DCFC16FF929766D2E5CFEC4F7BC81367A9632CEB4B39558E40330FA43BD7F0C")
        self.assertEqual(info["name"], fixture)
        self.assertEqual(info["version"], "0.3.2")
        self.assertEqual(info["factorio_version"], "2.1")
        self.assertEqual(info["dependencies"], [
            "base = 2.1.23",
            "~ more-infinite-research = 5.0.21001",
            f"~ {historical} = 0.4.0",
        ])
        self.assertEqual(
            [(row["name"], row["version"], row["enabled"]) for row in profile["mods"]],
            [
                ("base", "2.1.23", True),
                ("mir-fixture-mir5-active-mods-observer", "0.1.0", True),
                ("more-infinite-research", "5.0.21001", True),
                (historical, "0.4.0", True),
                (fixture, "0.3.2", True),
            ],
        )
        self.assertEqual(
            profile["archive_sha256"]["more-infinite-research_5.0.21001.zip"],
            "C6C2470B438846484732E0E05D124DB31A1100C2F1AA0E770B327A4A6FBAFA5D",
        )
        control_path = FIXTURE / "control.lua"
        # Keep the .3.2 archive bound to the immutable source used when r14
        # was prepared; the current observer advances independently.
        r14_source_revision = "4fadd571dfddc93d8ac9f3482b7105d09c9fa4a7"
        control_bytes = subprocess.check_output(
            ["git", "show", f"{r14_source_revision}:tests/fixtures/library-native-input/control.lua"], cwd=ROOT
        )
        info_bytes = subprocess.check_output(
            ["git", "show", f"{r14_source_revision}:tests/fixtures/library-native-input/info-input-identity-f210-501.json"],
            cwd=ROOT,
        )
        self.assertIn(b'observer_version=="0.3.2"', control_bytes)
        archive_bytes = io.BytesIO()
        archive_name = f"{info['name']}_{info['version']}"
        with zipfile.ZipFile(archive_bytes, "w", compression=zipfile.ZIP_STORED) as archive:
            for destination, contents in (("control.lua", control_bytes), ("info.json", info_bytes)):
                entry = zipfile.ZipInfo(f"{archive_name}/{destination}", date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                entry.compress_type = zipfile.ZIP_STORED
                archive.writestr(entry, contents)
        self.assertEqual(len(archive_bytes.getvalue()), 31225)
        self.assertEqual(
            hashlib.sha256(archive_bytes.getvalue()).hexdigest().upper(),
            profile["archive_sha256"][f"{archive_name}.zip"],
        )
        self.assertEqual(
            profile["archive_sha256"][f"{archive_name}.zip"],
            "1A6CBB6E285402CB0EDEF3B461E5CFE70965B9882541594ECC42D4A563DE7C2C",
        )

        old = json.loads((ROOT / "tests/profiles/library-native-input-imported110-f210-2123-r13.json").read_text(encoding="utf-8"))
        self.assertEqual(old["mods"][2]["version"], "5.0.21000")
        self.assertEqual(old["mods"][4]["version"], "0.3.0")

    def test_503_r15_profiles_reconstruct_the_exact_observer_archives(self):
        record = json.loads(
            (ROOT / "spec/evidence/library-native-input-observer-r15-prepared.json").read_text(encoding="utf-8")
        )
        self.assertEqual(record["kind"], "MIRLibraryNativeInputObserverPreparedV1")
        self.assertEqual(record["status"], "exact r15 observer, archive and profile closure prepared; native execution pending")
        source_revision = record["source"]["commit"]
        self.assertEqual(len(source_revision), 40)

        def raw_git_bytes(member):
            return subprocess.check_output(
                ["git", "show", f"{member['source_revision']}:{member['source']}"], cwd=ROOT
            )

        for prepared in record["profiles_and_archives"]:
            target = prepared["target"]
            with self.subTest(target=target):
                profile_record = prepared["profile"]
                profile_bytes = (ROOT / profile_record["path"]).read_bytes()
                self.assertEqual(len(profile_bytes), profile_record["bytes"])
                self.assertEqual(hashlib.sha256(profile_bytes).hexdigest().upper(), profile_record["sha256"])
                profile = json.loads(profile_bytes)
                self.assertEqual(profile["target"], target)
                self.assertEqual(profile["engine"], prepared["engine"])
                self.assertEqual(profile["protected_input_save"], prepared["protected_input_save"])
                observer_rows = [row for row in profile["mods"] if row["name"] == "mir-fixture-mir5-library-native-input"]
                self.assertEqual([(row["version"], row["enabled"]) for row in observer_rows], [("0.3.3", True)])
                player_rows = [row for row in profile["mods"] if row["name"] == "more-infinite-research"]
                self.assertEqual(len(player_rows), 1)
                self.assertEqual(
                    profile["archive_sha256"][prepared["player_package"]["name"]],
                    prepared["player_package"]["sha256"],
                )
                self.assertEqual(len(prepared["archive"]["members"]), 2)
                self.assertTrue(all(row["source_revision"] == source_revision for row in prepared["archive"]["members"]))

                member_bytes = {row["destination"]: raw_git_bytes(row) for row in prepared["archive"]["members"]}
                for member in prepared["archive"]["members"]:
                    contents = member_bytes[member["destination"]]
                    self.assertEqual(len(contents), member["bytes"])
                    self.assertEqual(hashlib.sha256(contents).hexdigest().upper(), member["sha256"])
                info = json.loads(member_bytes["info.json"])
                self.assertEqual(info["name"], "mir-fixture-mir5-library-native-input")
                self.assertEqual(info["version"], "0.3.3")
                self.assertEqual(info["factorio_version"], prepared["factorio_line"])
                historical_rows = [row for row in profile["mods"] if row["name"] == "mir-fixture-mir5-migration-origin-f200-110-source"]
                self.assertEqual(len(historical_rows), 1)
                self.assertEqual(info["dependencies"], [
                    f"base = {prepared['engine']['version']}",
                    f"~ more-infinite-research = {player_rows[0]['version']}",
                    f"~ {historical_rows[0]['name']} = {historical_rows[0]['version']}",
                ])

                archive_record = prepared["archive"]
                archive_name = archive_record["name"]
                fixture_root = archive_record["root"]
                archive_bytes = io.BytesIO()
                with zipfile.ZipFile(archive_bytes, "w", compression=zipfile.ZIP_STORED) as archive:
                    for member in prepared["archive"]["members"]:
                        entry = zipfile.ZipInfo(
                            f"{fixture_root}/{member['destination']}", date_time=(1980, 1, 1, 0, 0, 0)
                        )
                        entry.create_system = 3
                        entry.external_attr = 0o100644 << 16
                        entry.compress_type = zipfile.ZIP_STORED
                        archive.writestr(entry, member_bytes[member["destination"]])
                rebuilt = archive_bytes.getvalue()
                digest = hashlib.sha256(rebuilt).hexdigest().upper()
                self.assertEqual(len(rebuilt), archive_record["bytes"])
                self.assertEqual(digest, archive_record["sha256"])
                self.assertEqual(profile["archive_sha256"][archive_name], digest)
                self.assertEqual(archive_name, "mir-fixture-mir5-library-native-input_0.3.3.zip")

    def test_order_neutral_input_archives_use_the_canonical_two_member_policy(self):
        record = json.loads(
            (ROOT / "spec/evidence/library-input-order-neutral-prepared-r01.json").read_text(encoding="utf-8")
        )
        fixture = "mir-fixture-mir5-library-native-input_0.3.0"
        cases = {
            "f200": "tests/fixtures/library-native-input/info-input-identity-f200.json",
            "f210": "tests/fixtures/library-native-input/info-input-identity-f210.json",
        }
        def raw_git_bytes(member):
            return subprocess.check_output(
                ["git", "show", f"{member['source_revision']}:{member['source']}"], cwd=ROOT
            )

        def write_archive(output, members):
            with zipfile.ZipFile(
                output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
            ) as archive:
                for destination, contents in members:
                    entry = zipfile.ZipInfo(
                        f"{fixture}/{destination}", date_time=(1980, 1, 1, 0, 0, 0)
                    )
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    entry.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(entry, contents, compresslevel=9)

        with tempfile.TemporaryDirectory() as temporary:
            temporary = Path(temporary)
            for target, info_source in cases.items():
                with self.subTest(target=target):
                    profile = next(
                        row
                        for row in record["profiles"]
                        if row["target"] == target and row["mode"] == "input"
                    )
                    members = {row["destination"]: row for row in profile["owned_fixture"]["members"]}
                    self.assertEqual(set(members), {"control.lua", "info.json"})
                    self.assertEqual(members["control.lua"]["source"], "tests/fixtures/library-native-input/control.lua")
                    self.assertEqual(members["info.json"]["source"], info_source)
                    control = raw_git_bytes(members["control.lua"])
                    info = raw_git_bytes(members["info.json"])
                    for destination, contents in (("control.lua", control), ("info.json", info)):
                        self.assertEqual(len(contents), members[destination]["bytes"])
                        self.assertEqual(
                            hashlib.sha256(contents).hexdigest().upper(),
                            members[destination]["sha256"],
                        )

                    output = temporary / f"{target}.zip"
                    write_archive(output, (("control.lua", control), ("info.json", info)))
                    raw = output.read_bytes()
                    self.assertEqual(len(raw), profile["owned_fixture"]["bytes"])
                    self.assertEqual(
                        hashlib.sha256(raw).hexdigest().upper(), profile["owned_fixture"]["sha256"]
                    )
                    self.assertEqual(
                        profile["archive_sha256"]["mir-fixture-mir5-library-native-input_0.3.0.zip"],
                        profile["owned_fixture"]["sha256"],
                    )
                    with zipfile.ZipFile(output) as archive:
                        infos = archive.infolist()
                        self.assertEqual(
                            [entry.filename for entry in infos],
                            [f"{fixture}/control.lua", f"{fixture}/info.json"],
                        )
                        for entry in infos:
                            self.assertEqual(entry.date_time, (1980, 1, 1, 0, 0, 0))
                            self.assertEqual(entry.create_system, 3)
                            self.assertEqual(entry.external_attr, 0o100644 << 16)
                            self.assertEqual(entry.compress_type, zipfile.ZIP_DEFLATED)
                    if target == "f200":
                        self.assertEqual(len(raw), 7996)
                        self.assertEqual(
                            hashlib.sha256(raw).hexdigest().upper(),
                            "6BD418D9EE0B6DE418B1C6BD8835B8E405779F250EB637221AED2B5F451B9C38",
                        )
                        crlf_checkout = temporary / "crlf-checkout-control.lua"
                        crlf_checkout.write_bytes(control.replace(b"\n", b"\r\n"))
                        self.assertNotEqual(crlf_checkout.read_bytes(), control)
                        crlf_output = temporary / "f200-crlf-checkout.zip"
                        write_archive(
                            crlf_output,
                            (("control.lua", crlf_checkout.read_bytes()), ("info.json", info)),
                        )
                        self.assertNotEqual(crlf_output.read_bytes(), raw)

    def test_removal_observed_archives_use_current_pinned_raw_members(self):
        record = json.loads(
            (ROOT / "spec/evidence/library-input-removal-observed-prepared-r01.json").read_text(encoding="utf-8")
        )
        fixture = "mir-fixture-mir5-library-native-input_0.3.0"

        def raw_git_bytes(member):
            return subprocess.check_output(
                ["git", "show", f"{member['source_revision']}:{member['source']}"], cwd=ROOT
            )

        def write_archive(output, members):
            with zipfile.ZipFile(
                output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
            ) as archive:
                for destination, contents in members:
                    entry = zipfile.ZipInfo(
                        f"{fixture}/{destination}", date_time=(1980, 1, 1, 0, 0, 0)
                    )
                    entry.create_system = 3
                    entry.external_attr = 0o100644 << 16
                    entry.compress_type = zipfile.ZIP_DEFLATED
                    archive.writestr(entry, contents, compresslevel=9)

        with tempfile.TemporaryDirectory() as temporary:
            temporary = Path(temporary)
            for target in ("f200", "f210"):
                with self.subTest(target=target):
                    profile = next(
                        row for row in record["profiles"] if row["target"] == target and row["mode"] == "input"
                    )
                    profile_bytes = (ROOT / profile["profile"]["path"]).read_bytes()
                    self.assertEqual(len(profile_bytes), profile["profile"]["bytes"])
                    self.assertEqual(
                        hashlib.sha256(profile_bytes).hexdigest().upper(), profile["profile"]["sha256"]
                    )
                    profile_value = json.loads(profile_bytes)
                    members = {row["destination"]: row for row in profile["owned_fixture"]["members"]}
                    self.assertEqual(set(members), {"control.lua", "info.json"})
                    control = raw_git_bytes(members["control.lua"])
                    info = raw_git_bytes(members["info.json"])
                    for destination, contents in (("control.lua", control), ("info.json", info)):
                        self.assertEqual(len(contents), members[destination]["bytes"])
                        self.assertEqual(
                            hashlib.sha256(contents).hexdigest().upper(), members[destination]["sha256"]
                        )
                    output = temporary / f"removal-observed-{target}.zip"
                    write_archive(output, (("control.lua", control), ("info.json", info)))
                    raw = output.read_bytes()
                    self.assertEqual(len(raw), profile["owned_fixture"]["bytes"])
                    self.assertEqual(
                        hashlib.sha256(raw).hexdigest().upper(), profile["owned_fixture"]["sha256"]
                    )
                    self.assertEqual(
                        profile["archive_sha256"]["mir-fixture-mir5-library-native-input_0.3.0.zip"],
                        profile["owned_fixture"]["sha256"],
                    )
                    self.assertEqual(
                        profile_value["archive_sha256"]["mir-fixture-mir5-library-native-input_0.3.0.zip"],
                        profile["owned_fixture"]["sha256"],
                    )

    def test_511_settings_search_composition_metadata_preserves_prior_inputs(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                old = json.loads((FIXTURE / f"info-input-511-{target}.json").read_bytes())
                new = json.loads((FIXTURE / f"info-input-511-settings-api-{target}.json").read_bytes())
                self.assertEqual(new, dict(old, version="0.3.10"))
                self.assertEqual(old["version"], "0.3.9")

    def test_511_settings_search_composition_checks_both_clients_before_existing_input(self):
        for target, player in (("f200", "5.0.20011"), ("f210", "5.0.21011")):
            with self.subTest(target=target):
                result = self.run_case(target, package_version=player, input_observer_version="0.3.10")
                self.assertTrue(result["ok"], result["message"])
                final = result["final"]
                search = final["legacy_settings_search"]
                self.assertTrue(search["completed"])
                self.assertEqual(len(search["observations"]), 14)
                for role in ("en", "de"):
                    rows = [row for row in search["observations"] if row["role"] == role]
                    self.assertEqual(len(rows), 7)
                    self.assertEqual(rows[1]["observation"]["selected_tab"], 3)
                    self.assertLess(rows[2]["observation"]["list_count"], rows[1]["observation"]["list_count"])
                    self.assertEqual(rows[3]["observation"]["settings_text"], "default")
                    self.assertEqual(rows[4]["observation"]["settings_text"], "x" * 160)
                    self.assertEqual(rows[4]["observation"]["list_count"], 0)
                    self.assertEqual(rows[6]["observation"]["settings_text"], "")
                    self.assertEqual(rows[6]["observation"]["research_text"],
                                     "recipe-prod-research_gears-1" if role == "en" else "recipe-prod-research_mining_drill-1")
                self.assertEqual((final["private_queries"], final["actual_joins"],
                                  final["requested_native_resets"], final["actual_removed_events"]), (48, 5, 2, 1))
                self.assertTrue(result["readonly_report"])
                self.assertFalse(result["native_input_evidence"])

    def test_511_settings_search_composition_refuses_bad_phases_filters_peer_and_world_changes(self):
        for target, player in (("f200", "5.0.20011"), ("f210", "5.0.21011")):
            for opponent, message in (("settings-skipped", "step out of order: settings-api-prepare expected waiting-clients"),
                                      ("settings-too-early", "check before GUI settle"),
                                      ("settings-repeated", "already started"),
                                      ("settings-unbounded", "settings query differs"),
                                      ("settings-unfiltered", "repair filter differs"),
                                      ("settings-wrong-scope", "Other options scope label differs"),
                                      ("settings-peer-query", "other client's view"),
                                      ("settings-peer-list", "other client's view"),
                                      ("settings-midload", "cannot resume a partial probe"),
                                      ("settings-native-mutation", "retained native technology changed")):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.3.10")
                    self.assertFalse(result["ok"], result["message"])
                    self.assertIn(message, result["message"])
                    self.assertEqual(result["saves"], {})
            with self.subTest(target=target, opponent="wrong-published-package"):
                self.assertFalse(self.run_case(target, package_version=player[:-2] + "10", input_observer_version="0.3.10")["ok"])
            with self.subTest(target=target, opponent="old-observer-protocol"):
                old = self.run_case(target, "settings-unsolicited", player, "0.3.9")
                self.assertFalse(old["ok"])
                self.assertIn("composition requires its exact observer", old["message"])

    def test_512_metadata_has_only_exact_next_release_tuples(self):
        for target, base, player in (("f200", "2.0.77", "5.0.20012"),
                                     ("f210", "2.1.23", "5.0.21012")):
            for kind, old_kind, version in (("input-512-settings-api", "input-511-settings-api", "0.3.11"),
                                            ("exports-512", "exports-511", "0.4.5")):
                with self.subTest(target=target, kind=kind):
                    previous = json.loads((FIXTURE / f"info-{old_kind}-{target}.json").read_text())
                    current = json.loads((FIXTURE / f"info-{kind}-{target}.json").read_text())
                    self.assertEqual(current, dict(previous, version=version,
                        dependencies=[f"base = {base}", f"~ more-infinite-research = {player}"]))

    def test_512_runs_all_fourteen_settings_pairs_then_full_input_lifecycle(self):
        stages = ["research", "settings-options-baseline", "settings-options-repair",
                  "settings-options-retained-default", "settings-options-no-match",
                  "restore-settings-options-empty", "restore-research"]
        for target, player in (("f200", "5.0.20012"), ("f210", "5.0.21012")):
            for opponent in (None, "removed-index-reused"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.3.11")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    search = final["legacy_settings_search"]
                    self.assertTrue(search["completed"])
                    self.assertEqual(len(search["observations"]), 14)
                    for role in ("en", "de"):
                        rows = [row for row in search["observations"] if row["role"] == role]
                        self.assertEqual([row["stage"] for row in rows], stages)
                        self.assertEqual(rows[1]["observation"]["selected_tab"], 3)
                        self.assertLess(rows[2]["observation"]["list_count"], rows[1]["observation"]["list_count"])
                        self.assertEqual(rows[3]["observation"]["settings_text"], "default")
                        self.assertEqual(rows[4]["observation"]["settings_text"], "x" * 160)
                        self.assertEqual(rows[4]["observation"]["list_count"], 0)
                        self.assertEqual(rows[6]["observation"]["settings_text"], "")
                        self.assertEqual(rows[6]["observation"]["research_text"],
                            "recipe-prod-research_gears-1" if role == "en" else "recipe-prod-research_mining_drill-1")
                    self.assertEqual((final["phase"], final["private_queries"], final["actual_joins"],
                        final["requested_native_resets"], final["actual_removed_events"],
                        final["actual_library_closed_events"]), ("delivered", 48, 5, 2, 1, 2))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                    self.assertTrue(result["readonly_report"])
                    self.assertFalse(result["native_input_evidence"])

    def test_512_input_rejects_wrong_tuples_and_retains_strict_state_peer_and_hierarchy_guards(self):
        opponents = ("settings-skipped", "settings-too-early", "settings-repeated", "settings-unbounded",
            "settings-unfiltered", "settings-wrong-scope", "settings-peer-query", "settings-peer-list",
            "settings-midload", "settings-native-mutation", "native-effect-change", "replacement-index-reuses-en",
            "helperfree-lost-foreign-work", "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work",
            "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-wrong-battery", "startup-credit-effect-lost",
            "missing-click-event", "changed-restart-index", "helperfree-wrong-engine",
            "helperfree-historical-controller", "extra-mod", "old-layout", "bad-filter-grid", "bad-filter-field",
            "foreign-query", "wrong-query-parent", "bad-query-type", "foreign-field", "wrong-field-parent")
        hierarchy_errors = {"old-layout": "authored research page is absent",
            "bad-filter-grid": "authored research filter grid is malformed",
            "bad-filter-field": "authored research filter field is malformed",
            "foreign-query": "authored research query is malformed or foreign",
            "wrong-query-parent": "authored research query is malformed or foreign",
            "bad-query-type": "authored research query is malformed or foreign",
            "foreign-field": "authored research filter field is foreign",
            "wrong-field-parent": "authored research filter field is foreign"}
        for target, player, other in (("f200", "5.0.20012", "5.0.21012"),
                                      ("f210", "5.0.21012", "5.0.20012")):
            for opponent in opponents:
                with self.subTest(target=target, opponent=opponent):
                    try:
                        result = self.run_case(target, opponent, player, "0.3.11")
                    except Exception as exc:
                        self.assertIn(opponent, hierarchy_errors)
                        self.assertIn(hierarchy_errors[opponent], str(exc))
                    else:
                        self.assertFalse(result["ok"], opponent)
                        if opponent in hierarchy_errors:
                            self.assertIn(hierarchy_errors[opponent], result["message"])
            for wrong_player, wrong_observer in ((player[:-2] + "11", "0.3.11"),
                (player[:-2] + "13", "0.3.11"), (other, "0.3.11"), (player, "0.3.10"), (player, "0.3.12")):
                with self.subTest(target=target, player=wrong_player, observer=wrong_observer):
                    self.assertFalse(self.run_case(target, package_version=wrong_player,
                        input_observer_version=wrong_observer)["ok"])

    def test_512_export_attachment_preserves_actual_imported_frame_and_exact_closure(self):
        for target, player, other in (("f200", "5.0.20012", "5.0.21012"),
                                      ("f210", "5.0.21012", "5.0.20012")):
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.4.5")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                        result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer",
                "helperfree-wrong-engine", "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                "preexisting-player", "extra-mod", "startup-baseline-early-report", "startup-credit-still-enabled",
                "startup-credit-level-lost", "startup-credit-effect-lost"):
                with self.subTest(target=target, opponent=opponent):
                    self.assertFalse(self.run_case(target, opponent, player, "0.4.5")["ok"])
            for wrong in (player[:-2] + "11", player[:-2] + "13", other):
                with self.subTest(target=target, player=wrong):
                    self.assertFalse(self.run_case(target, package_version=wrong, input_observer_version="0.4.5")["ok"])
            self.assertFalse(self.run_case(target, package_version=player, input_observer_version="0.4.4")["ok"])

    def test_512_responsive_grid_requires_exact_observed_width_and_columns(self):
        for target, player in (("f200", "5.0.20012"), ("f210", "5.0.21012")):
            for width, columns in ((1, 1), (439, 1), (440, 2), (619, 2),
                                   (620, 3), (959, 3), (960, 5), (1200, 5)):
                with self.subTest(target=target, width=width, columns=columns):
                    result = self.run_case(target, package_version=player,
                        input_observer_version="0.3.11", layout_width=width, layout_columns=columns)
                    self.assertTrue(result["ok"], result["message"])
                for wrong in (0, 1, 2, 3, 4, 5, 6):
                    if wrong == columns:
                        continue
                    with self.subTest(target=target, width=width, wrong_columns=wrong):
                        with self.assertRaisesRegex(Exception, "authored research filter grid is malformed"):
                            self.run_case(target, package_version=player, input_observer_version="0.3.11",
                                layout_width=width, layout_columns=wrong)
            for opponent, width in (("missing-layout-width", 1000), ("mismatched-layout-width", 1000),
                (None, 0), (None, -1), (None, 620.5), (None, "620"), (None, float("inf")), (None, float("nan"))):
                with self.subTest(target=target, opponent=opponent, width=width):
                    with self.assertRaisesRegex(Exception, "authored research frame width is malformed"):
                        self.run_case(target, opponent, player, "0.3.11", layout_width=width)
            with self.subTest(target=target, historical_observer="0.3.10"):
                with self.assertRaisesRegex(Exception, "authored research filter grid is malformed"):
                    self.run_case(target, package_version=player[:-2] + "11",
                        input_observer_version="0.3.10", layout_columns=5)

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().observer_path = (FIXTURE / "control.lua").as_posix()
        self.lua.globals().support_path = (FIXTURE / "support-exports.lua").as_posix()
        self.lua.globals().historical_path = (ROOT / "tests/fixtures/migration-origins/f200-110-successor/catalogue.lua").as_posix()
        self.lua.globals().settings_probe_path = (ROOT / "tests/fixtures/library-legacy-settings-search/probe.lua").as_posix()
        self.lua.globals().fingerprint = lambda value: json.dumps(plain(value), sort_keys=True)
        self.lua.execute(r'''
          function run_input_observer(target,opponent,package_version,input_observer_version,layout_width,layout_columns,base_override)
            local settings_api=input_observer_version=="0.3.10" or input_observer_version=="0.3.11" or input_observer_version=="0.3.12"
              or input_observer_version=="0.3.13" or input_observer_version=="0.3.14" or input_observer_version=="0.3.18"
            local candidate_input=input_observer_version=="0.3.15" or input_observer_version=="0.3.16" or input_observer_version=="0.3.18"
            local authored_page=input_observer_version=="0.3.6" or input_observer_version=="0.3.7" or input_observer_version=="0.3.8" or input_observer_version=="0.4.3" or input_observer_version=="0.3.9" or input_observer_version=="0.4.4" or input_observer_version=="0.4.5" or input_observer_version=="0.4.6" or input_observer_version=="0.4.7" or input_observer_version=="0.4.8" or candidate_input
            authored_page=authored_page or settings_api
            local flexible_layout=input_observer_version=="0.3.11" or input_observer_version=="0.3.12"
              or input_observer_version=="0.3.13" or input_observer_version=="0.3.14" or candidate_input
              or input_observer_version=="0.4.5" or input_observer_version=="0.4.6"
              or input_observer_version=="0.4.7" or input_observer_version=="0.4.8"
            local helper_free=input_observer_version=="0.3.5" or input_observer_version=="0.4.1" or authored_page or input_observer_version=="0.4.2"
            local historical=assert(loadfile(historical_path))()
            local events={on_player_joined_game=1,on_gui_text_changed=2,on_gui_click=3,on_gui_location_changed=4,
              on_gui_closed=5,on_technology_effects_reset=6,on_player_removed=7,on_tick=8,on_console_command=9}
            local ids={"mir-legacy-module-credit-speed-module","mir-legacy-module-credit-productivity-module",
              "mir-legacy-module-credit-efficiency-module","mir-legacy-cannon-credit-rocket-shooting-speed"}
            local gear,mining="recipe-prod-research_gears-1","recipe-prod-research_mining_drill-1"
            local root_name="mir_research_browser"
            local key="mir5_library_native_input"
            local store,callbacks,interfaces,memory,trace={},{},{},{},{}
            local calls,resets=0,0
            local logs={}
            local forces={}
            for force_index,name in ipairs({"player","mir5-migration-origin-f200-110-foreign","mir5-migration-origin-f200-110-detached"}) do
              local force={valid=true,name=name,index=force_index,technologies={},recipes={},research_queue={},research_progress=0,
                manual_mining_speed_modifier=0,worker_robots_battery_modifier=.1}
              for id,effects in pairs(historical.rows) do
                force.technologies[id]={valid=true,name=id,level=2,researched=false,enabled=true,visible_when_disabled=false,
                  saved_progress=0,prototype={hidden=false}}
                for _,effect in ipairs(effects) do
                  if effect.type=="change-recipe-productivity" then force.recipes[effect.recipe]={valid=true,productivity_bonus=0} end
                end
              end
              force.technologies[gear].level=force_index==1 and 3 or 1
              force.recipes["iron-gear-wheel"].productivity_bonus=force_index==1 and .2 or 0
              for index,id in ipairs(ids) do
                force.technologies[id]={valid=true,name=id,level=index<4 and 2 or 1,researched=false,enabled=false,
                  visible_when_disabled=false,saved_progress=0,prototype={hidden=true}}
              end
              for _,recipe in ipairs({"speed-module","productivity-module","efficiency-module"}) do
                force.recipes[recipe].productivity_bonus=.11
              end
              force.get_gun_speed_modifier=function(category)assert(category=="cannon-shell");return 0 end
              if force_index==2 then
                force.current_research=force.technologies[gear];force.research_progress=.42
                force.research_queue={force.technologies[gear],force.technologies["recipe-prod-research_plastic-1"]}
              elseif force_index==3 then force.technologies[gear].saved_progress=.27 end
              if helper_free then
                for _,value in pairs(force.recipes) do value.productivity_bonus=0 end
                for id,effects in pairs(historical.rows) do
                  local completed=id==gear and (force_index==1 and 2 or 0) or 1
                  for _,effect in ipairs(effects) do
                    if effect.type=="change-recipe-productivity" then
                      local value=force.recipes[effect.recipe]
                      value.productivity_bonus=value.productivity_bonus+effect.change*completed
                    end
                  end
                end
                if force_index==2 then force.research_progress=.42/8000
                elseif force_index==3 then force.technologies[gear].saved_progress=.27/8000 end
              end
              forces[name]=force
            end
            local game={forces=forces,players={},connected_players={},tick=0,saves={}}
            local function invalidate(node)
              if type(node)~="table" or node.type==nil then return end
              node.valid=false
              for key,child in pairs(node) do if key~="parent" and type(child)=="table" and child.type then invalidate(child) end end
            end
            local function element(kind,name)
              local dimensions={}
              local style=setmetatable({}, {
                __index=function(_,key)
                  if key=="width" or key=="height" then error("write-only LuaStyle convenience attribute was read") end
                  return dimensions[key]
                end,
                __newindex=function(_,key,value)
                  if key=="width" then dimensions.minimal_width=value;dimensions.maximal_width=value
                  elseif key=="height" then dimensions.minimal_height=value;dimensions.maximal_height=value
                  else dimensions[key]=value end
                end,
              })
              local node={valid=true,type=kind,name=name,style=style,visible=true,enabled=true,player_index=0}
              node.add=function(spec)
                local child=element(spec.type,spec.name);child.text=spec.text;node[spec.name]=child;return child
              end
              node.destroy=function()invalidate(node)end
              return node
            end
            local function connected()
              game.connected_players={}
              for _,p in pairs(game.players) do if p.connected then game.connected_players[#game.connected_players+1]=p end end
            end
            game.get_player=function(index)return game.players[index]end
            game.server_save=function(name)game.saves[#game.saves+1]=name end
            local en,de
            local function build(p,options)
              options=options or memory[p.index]
              if settings_api then
                local old=memory[p.index] or {}
                local tab=options.tab or old.tab or "research"
                local research,settings_text=old.search or "",old.settings_text or ""
                if options.search~=nil then
                  if tab=="settings" then
                    settings_text=opponent=="settings-unbounded" and options.search or options.search:sub(1,160)
                  else research=options.search end
                end
                options={search=research,settings_text=settings_text,tab=tab,
                  selected=options.selected or old.selected,family=options.family or old.family,sort=options.sort or old.sort}
              end
              local search=options.search or ""
              memory[p.index]={search=search,selected=options.selected,family=options.family,sort=options.sort}
              if settings_api then memory[p.index].tab=options.tab;memory[p.index].settings_text=options.settings_text end
              local root=p.gui.screen[root_name]
              if not root or not root.valid then
                root=element("frame",root_name);root.location=p.remembered_location or {x=200,y=100};root.style.width=1000
                if flexible_layout then
                  root.style.width=layout_width or 1000
                  if opponent=="missing-layout-width" then root.style.maximal_width=nil end
                  if opponent=="mismatched-layout-width" then root.style.minimal_width=999 end
                end
                root.get_mod=function()return opponent=="foreign-library-root" and "another-mod" or "more-infinite-research" end
                root.mir_library_filters=element("table","mir_library_filters")
                root.mir_library_filters.mir_library_query=element("textfield","mir_library_query")
                root.mir_library_filters.mir_library_family=element("drop-down","mir_library_family")
                root.mir_library_tabs=element("tabbed-pane","mir_library_tabs")
                p.gui.screen[root_name]=root
              end
              local filters=root.mir_library_filters
              filters.mir_library_query.text=search
              local family_control=filters.mir_library_family or filters.mir_library_filter_grid.mir_library_family_field.mir_library_family
              family_control.selected_index=options.family=="all" and 2 or (options.family=="external" and 3 or 1)
              local content=element("table","mir_library_research_content")
              content.column_count=2
              content.style.maximal_width=760
              root.mir_library_tabs.mir_library_research_content=content
              if (authored_page and opponent~="old-layout") or opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane" or opponent=="new-page" or opponent=="bad-page" or opponent=="foreign-page" or opponent=="bad-filter-grid" or opponent=="bad-filter-field" then
                local page=element(opponent=="bad-page" and "flow" or "scroll-pane","mir_library_research_page")
                page.get_mod=function() return opponent=="foreign-page" and "other" or "more-infinite-research" end
                filters.type,filters.direction="flow","vertical"
                local previous_grid=filters.mir_library_filter_grid
                local grid=element(opponent=="bad-filter-grid" and "flow" or "table","mir_library_filter_grid")
                grid.column_count=layout_columns or 2;filters.mir_library_filter_grid=grid
                if flexible_layout then grid.column_count=layout_columns or 5 end
                for _,name in ipairs({"family","status","mode","sort","visibility"}) do
                  local id="mir_library_"..name
                  local field=element(opponent=="bad-filter-field" and "table" or "flow",id.."_field")
                  field.direction="vertical";grid[id.."_field"]=field
                  field[id.."_label"]=element("label",id.."_label")
                  field[id]=filters[id] or (previous_grid and previous_grid[id.."_field"][id]) or element("drop-down",id)
                  filters[id]=nil
                end
                page.mir_library_filters=filters;page.mir_library_research_content=content
                if authored_page then
                  local owner=function()return "more-infinite-research" end
                  root.mir_library_tabs.parent=root;root.mir_library_tabs.get_mod=owner
                  page.parent=root.mir_library_tabs;filters.parent=page;filters.get_mod=owner
                  filters.mir_library_query.parent=opponent=="wrong-query-parent" and page or filters
                  filters.mir_library_query.get_mod=opponent=="foreign-query" and function()return "fixture" end or owner
                  if opponent=="bad-query-type" then filters.mir_library_query.type="button" end
                  grid.parent=filters;grid.get_mod=owner
                  for _,name in ipairs({"family","status","mode","sort","visibility"}) do
                    local id="mir_library_"..name;local field=grid[id.."_field"]
                    field.parent=grid;field.get_mod=owner;field[id].parent=opponent=="wrong-field-parent" and grid or field
                    field[id].get_mod=opponent=="foreign-field" and function()return "fixture" end or owner
                  end
                end
                root.mir_library_tabs.mir_library_research_page=page
              end
              local private=false;for _,id in ipairs(ids) do if search==id then private=true end end
              local present=not private
              if opponent=="private-listed" and private then present=true end
              if opponent=="empty-ordinary" and not private then present=false end
              content.mir_library_results=element("list-box","mir_library_results")
              content.mir_library_results.style.minimal_width=294
              content.mir_library_results.style.maximal_width=294
              content.mir_library_results.items=present and {search} or {}
              content.mir_library_results.selected_index=present and 1 or 0
              content.mir_library_detail=element("scroll-pane","mir_library_detail")
              content.mir_library_detail.vertical_scroll_policy="auto"
              content.mir_library_detail.style.minimal_width=442
              content.mir_library_detail.style.maximal_width=442
              local detail=content.mir_library_detail
              if present and (authored_page or opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane" or opponent=="new-page" or opponent=="bad-filter-grid" or opponent=="bad-filter-field") then
                local facts=element("scroll-pane","mir_library_research_facts")
                local heading=element("flow","mir_library_detail_heading");heading.direction="horizontal"
                detail.mir_library_research_facts=facts;facts.mir_library_detail_heading=heading
                heading.mir_library_detail_icon=element("sprite","mir_library_detail_icon")
                heading.mir_library_detail_title=element("label","mir_library_detail_title")
              else
                detail[present and "mir_library_detail_title" or "mir_library_detail_empty"]=element("label","label")
              end
              content.mir_library_actions=element("flow","mir_library_actions")
              content.mir_library_actions.mir_library_open_native=element("button","mir_library_open_native")
              content.mir_library_actions.mir_library_open_native.enabled=present
              if opponent=="list-pane" or opponent=="bad-list-pane" or opponent=="foreign-list-pane" then
                local pane=element(opponent=="bad-list-pane" and "frame" or "flow","mir_library_list_pane")
                pane.direction="vertical"
                pane.get_mod=function() return opponent=="foreign-list-pane" and "other" or "more-infinite-research" end
                pane.mir_library_results,pane.mir_library_actions=content.mir_library_results,content.mir_library_actions
                content.mir_library_list_pane=pane
                content.mir_library_results,content.mir_library_actions=nil,nil
              end
              if settings_api then
                local function owned(kind,name,parent)
                  local node=element(kind,name);node.parent=parent;node.get_mod=function()return "more-infinite-research"end
                  parent[name]=node;return node
                end
                root.parent=p.gui.screen;root.tags={["more-infinite-research.library-root.v1"]=true}
                local tabs=root.mir_library_tabs;tabs.selected_tab_index=options.tab=="settings" and 3 or 1
                local settings_page=owned("scroll-pane","mir_library_settings_content",tabs)
                local sq=owned("textfield","mir_library_settings_query",settings_page);sq.text=options.settings_text
                local dynamic=owned("table","mir_library_settings_dynamic",settings_page)
                local list=owned("list-box","mir_library_settings_list",dynamic)
                local text=options.settings_text
                list.items=text=="" and {"Repair","Default","Language","Other"}
                  or (text=="repair" and {"Repair"} or (text=="default" and {"Default"} or {}))
                if opponent=="settings-unfiltered" then list.items={"Repair","Default","Language","Other"} end
                owned("label","mir_library_settings_count",dynamic).caption={"mir-browser.settings-count",#list.items}
                owned("label","mir_library_settings_scope_label",dynamic).caption={
                  opponent=="settings-wrong-scope" and "mir-browser.settings-scope-research" or "mir-browser.settings-scope-options"}
                if options.tab=="settings" and text=="repair" then
                  if opponent=="settings-native-mutation" then forces.player.technologies[gear].level=99 end
                  if opponent=="settings-peer-query" then
                    local other=p==en and de or en;local query_peer=other.gui.screen[root_name].mir_library_filters.mir_library_query
                    query_peer.text="cross-client leak"
                  end
                  if opponent=="settings-peer-list" then
                    local other=p==en and de or en
                    other.gui.screen[root_name].mir_library_tabs.mir_library_settings_content
                      .mir_library_settings_dynamic.mir_library_settings_list.items={"cross-client leak"}
                  end
                end
              end
              p.opened=root
              return root
            end
            local function query(p)return p.gui.screen[root_name].mir_library_filters.mir_library_query end
            local function join(index,locale)
              local p=game.players[index]
              if not p then
                p={valid=true,index=index,name=locale=="en" and "MIR5English" or "MIR5Deutsch",locale=locale,
                  connected=true,force=forces.player,gui={screen=element("screen","screen")},display_scale=1,
                  display_resolution={width=1280,height=720},controller_type=locale=="en" and 7 or 11}
                game.players[index]=p
              end
              if opponent=="controller-type-non-scalar" and locale=="de" then p.controller_type="cutscene" end
              p.connected=true;connected()
              if locale=="de" and (opponent=="pending-locale" or opponent=="locale-never-ready") then p.locale="en" end
              if opponent=="unexpected-client-name" and locale=="de" then p.name="UnexpectedDeutsch" end
              callbacks.events[1]({player_index=index})
              if locale=="de" and opponent=="pending-locale" then
                local observed=interfaces["mir5-library-native-input"].report()
                assert(observed.en_index==0 and observed.de_index==index and observed.de_locale=="en")
                p.locale="de"
              end
              return p
            end
            game.remove_offline_players=function(indices)
              assert(#indices==1 and indices[1]==de.index and not de.connected)
              local index=indices[1]
              if opponent=="removal-player-retained" then
                for _,node in pairs(de.gui.screen) do invalidate(node) end
              elseif opponent=="removal-root-retained" then
                invalidate(de.gui.screen[root_name].mir_library_filters.mir_library_query)
                de.valid=false;game.players[index]=nil
              elseif opponent=="removal-query-retained" then
                de.gui.screen[root_name].valid=false
                de.valid=false;game.players[index]=nil
              else
                for _,node in pairs(de.gui.screen) do invalidate(node) end
                de.valid=false;game.players[index]=nil
              end
              if opponent~="removal-no-event" then callbacks.events[7]({player_index=index}) end
              connected()
            end
            forces.player.reset_technology_effects=function()
              resets=resets+1
              if opponent~="missing-reset-event" then callbacks.events[6]({force=forces.player}) end
              if resets==1 then
                if opponent=="native-effect-change" then forces.player.recipes["stone-wall"].productivity_bonus=.3 end
                if opponent=="foreign-queue-change" then forces["mir5-migration-origin-f200-110-foreign"].research_progress=.43 end
                if opponent=="replace-query" then
                  local old=query(en);local next=element("textfield","mir_library_query");next.text=old.text
                  en.gui.screen[root_name].mir_library_filters.mir_library_query=next
                end
                if opponent=="lose-query-focus" then en.focused=nil end
              elseif resets==2 then
                if opponent=="steal-other-focus" then en.opened={} end
                if opponent=="lose-other-focus" then en.focused=nil end
              end
            end
            local base=base_override or (target=="f200" and "2.0.77" or "2.1.23")
            local active={base=base,["more-infinite-research"]=package_version or (target=="f200" and "5.0.20000" or "5.0.21000"),
              [historical.fixture]=target=="f200" and "0.3.0" or "0.4.0",
              ["mir-fixture-mir5-active-mods-observer"]="0.1.0",
              ["mir-fixture-mir5-library-native-input"]=input_observer_version or "0.3.0"}
            if helper_free then active[historical.fixture]=nil end
            local env;env={game=game,storage=store,settings={startup={}},defines={events=events,gui_type={custom=99},controllers={character=7,cutscene=11}},log=function(message)logs[#logs+1]=message end,
              helpers={table_to_json=function(value)return settings_api and fingerprint(value) or "{}"end},
              require=function(name)
                if name=="legacy-settings-search" then return assert(loadfile(settings_probe_path,"t",env))() end
                if name=="support-exports" then return assert(loadfile(support_path,"t",env))() end
                assert(name==(helper_free and "catalogue"
                  or "__mir-fixture-mir5-migration-origin-f200-110-source__/catalogue"));return historical
              end,
              remote={add_interface=function(name,value)interfaces[name]=value end,
                call=function(name,method,index,options)
                  assert(name=="more-infinite-research-browser" and method=="open");calls=calls+1;build(game.players[index],options);return true
                end}}
            local function parse()
              callbacks={events={}}
              env.script={active_mods=active,on_init=function(fn)callbacks.init=fn end,on_load=function(fn)callbacks.load=fn end,
                on_event=function(event,fn)callbacks.events[event]=fn end}
              setmetatable(env,{__index=_G});assert(loadfile(observer_path,"t",env))()
            end
            local function api()return interfaces["mir5-library-native-input"]end
            local function step(name)
              local value=api().advance(name);trace[#trace+1]=value;return value
            end
            local function click(p,node)
              p.focused=node
              if opponent~="missing-click-event" then callbacks.events[3]({player_index=p.index,element=node}) end
            end
            local function type_text(p,text)
              if not p.focused or not p.focused.valid then return end
              p.focused.text=p.focused.text..text
              callbacks.events[2]({player_index=p.index,element=p.focused})
            end
            local function key_close(p)
              local root=p.gui.screen[root_name]
              p.remembered_location={x=root.location.x,y=root.location.y}
              memory[p.index].search=query(p).text
              if opponent~="root-not-retired" then invalidate(root) end
              p.gui.screen[root_name]=nil;p.opened=nil;p.focused=nil
              local event_element=root
              if opponent=="invalid-close-element" then event_element={valid=false}
              elseif opponent=="absent-close-element" then event_element=nil
              elseif opponent=="wrong-close-element" then event_element=element("frame","unrelated") end
              if opponent~="missing-close-event" then callbacks.events[5]({
                player_index=opponent=="wrong-close-player" and de.index or p.index,
                gui_type=opponent=="wrong-close-type" and 1 or 99,element=event_element}) end
              if opponent=="duplicate-close-event" then callbacks.events[5]({player_index=p.index,gui_type=99,element=root}) end
            end
            local witness_before,witness_after,witness_wrong,witness_parent_hidden,witness_parent_disabled,witness_parent_invalid,foreign_witness,readonly_witness
            local readonly_report,readonly_load,cold_calls_before,cold_calls_after,initial_report,missing_query_report,missing_query_readonly,opened_getter_report,opened_getter_readonly
            local ok,message=pcall(function()
              parse()
              if opponent=="wrong-initial-credit" then forces.player.technologies[ids[1]].level=1 end
              if opponent=="preexisting-player" then game.players[9]={} end
              if opponent=="extra-mod" then active.extra="1.0.0" end
              if opponent=="helperfree-historical-controller" then active[historical.fixture]="0.3.0" end
              if opponent=="helperfree-missing-active-observer" then active["mir-fixture-mir5-active-mods-observer"]=nil end
              if opponent=="helperfree-wrong-engine" then active.base=target=="f200" and "2.0.78" or "2.1.24" end
              if opponent=="helperfree-lost-row" then forces.player.technologies["recipe-prod-research_plastic-1"].level=1 end
              if opponent=="helperfree-lost-recipe" then forces.player.recipes["plastic-bar"].productivity_bonus=0 end
              if opponent=="helperfree-lost-foreign-work" then forces["mir5-migration-origin-f200-110-foreign"].research_progress=0 end
              if opponent=="helperfree-wrong-foreign-queue" then forces["mir5-migration-origin-f200-110-foreign"].research_queue={} end
              if opponent=="helperfree-lost-detached-work" then forces["mir5-migration-origin-f200-110-detached"].technologies[gear].saved_progress=0 end
              if opponent=="helperfree-wrong-battery" then forces.player.worker_robots_battery_modifier=0 end
              if opponent=="helperfree-unrelated-cannon-bonus" then forces.player.get_gun_speed_modifier=function()return .25 end end
              if opponent=="startup-credit-enabled-until-configuration" or opponent=="startup-credit-still-enabled" then
                forces.player.technologies[ids[1]].enabled=true
              elseif opponent=="startup-credit-level-lost" then
                forces.player.technologies[ids[1]].level=1
              elseif opponent=="startup-credit-effect-lost" then
                forces.player.recipes["speed-module"].productivity_bonus=.1
              end
              callbacks.init()
              if callbacks.events[8] then
                if opponent=="startup-baseline-early-report" then api().report() end
                if opponent=="startup-credit-enabled-until-configuration" then
                  -- Independent lifecycle model: the product reconciles before
                  -- the first game tick. The observer may not perform this write.
                  forces.player.technologies[ids[1]].enabled=false
                end
                local function native_fingerprint()
                  local rows={}
                  for name,force in pairs(forces) do
                    rows[name]={force.technologies,force.recipes,force.research_queue,force.research_progress,
                      force.manual_mining_speed_modifier,force.worker_robots_battery_modifier}
                  end
                  return fingerprint(rows)
                end
                local before_tick=native_fingerprint()
                callbacks.events[8]({tick=game.tick})
                assert(native_fingerprint()==before_tick,"observer changed native startup state")
                assert(callbacks.events[8]==nil,"baseline observer stayed subscribed")
              end
              local before=fingerprint(store);initial_report=api().report();api().report();readonly_report=before==fingerprint(store)
              if input_observer_version=="0.4.1" or input_observer_version=="0.4.2" or input_observer_version=="0.4.3" or input_observer_version=="0.4.4" or input_observer_version=="0.4.5" or input_observer_version=="0.4.6" or input_observer_version=="0.4.7" or input_observer_version=="0.4.8" then return end
              en=join(0,"en");de=join(2,"de")
              if opponent=="duplicate-initial-join" then join(0,"en") end
              if opponent=="out-of-order" then step("prefix");return end
              if opponent=="settings-unsolicited" then step("settings-api-start");return end
              if settings_api then
                step("settings-api-start")
                if opponent=="settings-skipped" then step("inspect") end
                for index=1,14 do
                  step("settings-api-prepare")
                  if opponent=="settings-midload" and index==1 then parse();callbacks.load() end
                  if opponent~="settings-too-early" then game.tick=game.tick+30 end
                  step("settings-api-check")
                end
                if opponent=="settings-repeated" then step("settings-api-start") end
              end
              step("inspect")
              if opponent=="join-during-input" then join(2,"de") end
              if opponent=="observe-missing-query" then
                local filters=en.gui.screen[root_name].mir_library_filters;local saved=filters.mir_library_query
                filters.mir_library_query=nil;local before=fingerprint(store);missing_query_report=api().report()
                missing_query_readonly=before==fingerprint(store);filters.mir_library_query=saved
              end
              if opponent=="observe-opened-getter-error" then
                local saved=en.opened;en.opened=nil
                setmetatable(en,{__index=function(_,key)if key=="opened" then error("fixture opened getter") end end})
                local before=fingerprint(store);opened_getter_report=api().report()
                opened_getter_readonly=before==fingerprint(store);setmetatable(en,nil);en.opened=saved
              end
              if opponent=="settled-before-drag" or opponent=="pre-drag-event-only" then
                local root=en.gui.screen[root_name];root.location={x=265,y=24}
                callbacks.events[4]({player_index=en.index,element=root})
              end
              local before_witness=fingerprint(store);witness_before=api().report();readonly_witness=before_witness==fingerprint(store)
              click(en,query(en));witness_after=api().report()
              local saved=query(en);local replacement=element("textfield","replacement")
              if authored_page then replacement.parent=en.gui.screen[root_name].mir_library_filters;replacement.get_mod=function()return "more-infinite-research" end end
              en.gui.screen[root_name].mir_library_filters.mir_library_query=replacement
              witness_wrong=api().report();en.gui.screen[root_name].mir_library_filters.mir_library_query=saved
              local filter=en.gui.screen[root_name].mir_library_filters
              filter.visible=false;witness_parent_hidden=api().report();filter.visible=true
              filter.enabled=false;witness_parent_disabled=api().report();filter.enabled=true
              filter.valid=false;witness_parent_invalid=api().report();filter.valid=true
              type_text(en,"ge");step("prefix")
              if opponent~="short-refresh" then game.tick=game.tick+60 end
              step("refresh");type_text(en,"ars");step("suffix")
              local root=en.gui.screen[root_name];root.location={x=root.location.x-30,y=root.location.y}
              if opponent=="wrong-drag-x" then root.location.x=root.location.x+1 end
              if opponent=="wrong-drag-y" then root.location.y=root.location.y+1 end
              if opponent~="missing-drag-event" and opponent~="pre-drag-event-only" then callbacks.events[4]({player_index=en.index,element=root}) end
              if opponent=="multiple-drag-events" then callbacks.events[4]({player_index=en.index,element=root}) end
              if opponent=="unarmed-close-event" then callbacks.events[5]({player_index=en.index,gui_type=99,element={valid=false}}) end
               if opponent=="opened-nil" then en.opened=nil
               elseif opponent=="opened-foreign" then
                 local foreign=element("frame","foreign-opened");foreign.get_mod=function()return "fixture"end;en.opened=foreign
               end
              step("drag");key_close(en);step("escape");key_close(en);step("inventory")
              local other=en.gui.screen.mir5_input_other.mir5_input_other_query
              click(en,other);foreign_witness=api().report();type_text(en,"focus");step("foreign-prefix");game.tick=game.tick+60
              step("foreign-refresh");type_text(en," kept");step("foreign-suffix")
              if opponent~="remove-connected" then de.connected=false;connected() end
              step("remove-de");de=join(opponent=="removed-index-reused" and 2 or (opponent=="replacement-index-reuses-en" and 1 or 3),"de");step("replacement");game.tick=game.tick+60;step("save")
              en.connected=false;de.connected=false;connected()
              for _,p in pairs(game.players) do for _,node in pairs(p.gui.screen) do invalidate(node) end;p.gui.screen=element("screen","screen") end
              parse();before=fingerprint(store);callbacks.load();readonly_load=before==fingerprint(store)
              -- Native-shaped MIR join restoration, not an observer open call.
              build(en,memory[en.index]);build(de,memory[de.index]);join(opponent=="changed-restart-index" and 4 or 0,"en")
              if opponent=="duplicate-restart-role" then join(0,"en") end
              join(opponent=="removed-index-reused" and 2 or 3,"de")
              if opponent=="cold-lost-query" then query(en).text="wrong" end
              if opponent=="cold-lost-location" then en.gui.screen[root_name].location={x=999,y=100} end
              cold_calls_before=calls
              step("restart");cold_calls_after=calls
              game.tick=game.tick+60;step("complete-save")
            end)
            return {ok=ok,message=tostring(message),trace=trace,saves=game.saves,logs=logs,readonly_report=readonly_report,
              witness_before=witness_before,witness_after=witness_after,witness_wrong=witness_wrong,readonly_witness=readonly_witness,
              witness_parent_hidden=witness_parent_hidden,witness_parent_disabled=witness_parent_disabled,witness_parent_invalid=witness_parent_invalid,foreign_witness=foreign_witness,
              initial_report=initial_report,missing_query_report=missing_query_report,missing_query_readonly=missing_query_readonly,
              opened_getter_report=opened_getter_report,opened_getter_readonly=opened_getter_readonly,
              readonly_load=readonly_load,resets=resets,calls=calls,cold_calls_before=cold_calls_before,cold_calls_after=cold_calls_after,
              final=store[key] and store[key].native~=nil and api().report() or nil,storage_initialized=store[key]~=nil,
              native_input_evidence=false,final_calls=calls}
          end
        ''')

    def run_case(self, target="f210", opponent=None, package_version=None, input_observer_version=None,
                 layout_width=None, layout_columns=None, base_override=None):
        return plain(self.lua.globals().run_input_observer(target, opponent, package_version,
            input_observer_version, layout_width, layout_columns, base_override))

    def test_imported_probe_and_actual_event_observer_keep_the_declared_finite_sequence(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                result = self.run_case(target)
                self.assertTrue(result["ok"], result["message"])
                self.assertTrue(result["readonly_report"])
                self.assertTrue(result["readonly_load"])
                self.assertFalse(result["native_input_evidence"])
                self.assertEqual(result["resets"], 2)
                self.assertEqual(result["saves"], ["mir5-library-native-input-restart", "mir5-library-native-input-complete"])
                final = result["final"]
                self.assertEqual((final["phase"], final["actual_joins"], final["private_queries"]), ("delivered", 5, 48))
                self.assertEqual((final["actual_library_closed_events"], final["actual_drag_events"], final["actual_removed_events"]), (2, 1, 1))
                self.assertEqual(
                    final["removal_observation"],
                    {"removed_events": 1, "remaining_player_valid": False,
                     "retained_de_root_valid": False, "retained_de_query_valid": False},
                )
                self.assertTrue(final["imported_earnings"])
                self.assertFalse(final["fixture_seeds_credit"])
                self.assertTrue(final["load_observed"])
                self.assertEqual(final["en_geometry"]["location"], {"x": 170, "y": 100})

    def test_list_pane_path_rejects_malformed_or_foreign_container(self):
        result = self.run_case(opponent="list-pane")
        self.assertTrue(result["ok"], result["message"])
        for opponent in ("bad-list-pane", "foreign-list-pane"):
            result = self.run_case(opponent=opponent)
            self.assertFalse(result["ok"])
            self.assertIn("native research list pane is malformed or foreign", result["message"])

    def test_research_page_path_and_malformed_page_refusal(self):
        result = self.run_case(opponent="new-page")
        self.assertTrue(result["ok"], result["message"])
        for opponent in ("bad-page", "foreign-page", "bad-filter-grid"):
            with self.assertRaisesRegex(Exception, "research page is malformed or foreign" if opponent in ("bad-page", "foreign-page") else "authored research filter grid is malformed"):
                self.run_case(opponent=opponent)
        result = self.run_case(opponent="bad-filter-field")
        self.assertFalse(result["ok"])
        self.assertIn("authored research filter field is malformed", result["message"])

    def test_501_f210_observer_accepts_only_its_exact_candidate_identity(self):
        accepted = self.run_case("f210", package_version="5.0.21001", input_observer_version="0.3.2")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertEqual(accepted["final"]["phase"], "delivered")
        for target, package_version, observer_version in (
            ("f210", "5.0.21000", "0.3.2"),
            ("f210", "5.0.21002", "0.3.2"),
            ("f200", "5.0.20001", "0.3.2"),
            ("f210", "5.0.21001", "0.3.0"),
        ):
            with self.subTest(target=target, package_version=package_version, observer_version=observer_version):
                rejected = self.run_case(
                    target, package_version=package_version, input_observer_version=observer_version
                )
                self.assertFalse(rejected["ok"])
                self.assertIn("imported native target differs", rejected["message"])

    def test_503_f200_observer_accepts_removed_player_index_reuse(self):
        # Factorio 2.0 runtime-api.json LuaPlayer.index permits reuse after removal.
        accepted = self.run_case("f200", "removed-index-reused", "5.0.20001", "0.3.3")
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertFalse(accepted["native_input_evidence"])
        self.assertEqual(accepted["final"]["actual_joins"], 5)
        self.assertEqual(accepted["final"]["removed_index"], accepted["final"]["de_index"])

    def test_503_f210_observer_accepts_removed_player_index_reuse(self):
        accepted = self.run_case(
            "f210", "removed-index-reused", "5.0.21001", "0.3.3"
        )
        self.assertTrue(accepted["ok"], accepted["message"])
        self.assertFalse(accepted["native_input_evidence"])
        self.assertEqual(accepted["final"]["actual_joins"], 5)
        self.assertEqual(
            accepted["final"]["removed_index"], accepted["final"]["de_index"]
        )

        # Older observer identities still reject the same collision.
        for target, package_version, observer_version in (
            ("f210", "5.0.21001", "0.3.2"),
            ("f200", "5.0.20000", "0.3.0"),
        ):
            with self.subTest(target=target, observer_version=observer_version):
                rejected = self.run_case(
                    target, "removed-index-reused", package_version, observer_version
                )
                self.assertFalse(rejected["ok"])
                self.assertFalse(rejected["native_input_evidence"])

    def test_503_f200_reuse_keeps_removal_and_identity_guards(self):
        for opponent in ("removal-no-event", "removal-player-retained", "removal-root-retained",
                         "removal-query-retained", "locale-never-ready", "unexpected-client-name",
                         "replacement-index-reuses-en", "changed-restart-index", "duplicate-restart-role",
                         "private-listed", "extra-mod", "missing-click-event", "native-effect-change"):
            with self.subTest(opponent=opponent):
                rejected = self.run_case("f200", opponent, "5.0.20001", "0.3.3")
                self.assertFalse(rejected["ok"], rejected["message"])
                self.assertFalse(rejected["native_input_evidence"])

    def test_503_observer_still_requires_exact_501_candidate_identity(self):
        for target, package_version in (
            ("f200", "5.0.20000"),
            ("f200", "5.0.20002"),
            ("f210", "5.0.21000"),
            ("f210", "5.0.21002"),
        ):
            with self.subTest(target=target, package_version=package_version):
                rejected = self.run_case(
                    target, package_version=package_version, input_observer_version="0.3.3"
                )
                self.assertFalse(rejected["ok"])
                self.assertIn("imported native target differs", rejected["message"])

    def test_remove_de_records_each_native_operand_before_the_unchanged_compound_refusal(self):
        cases = {
            "removal-no-event": {"removed_events": 0, "remaining_player_valid": False,
                                 "retained_de_root_valid": False, "retained_de_query_valid": False},
            "removal-player-retained": {"removed_events": 1, "remaining_player_valid": True,
                                         "retained_de_root_valid": False, "retained_de_query_valid": False},
            "removal-root-retained": {"removed_events": 1, "remaining_player_valid": False,
                                      "retained_de_root_valid": True, "retained_de_query_valid": False},
            "removal-query-retained": {"removed_events": 1, "remaining_player_valid": False,
                                       "retained_de_root_valid": False, "retained_de_query_valid": True},
        }
        for target in ("f200", "f210"):
            for opponent, expected in cases.items():
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertIn("actual offline player/root removal differs:", result["message"])
                    self.assertEqual(result["final"]["phase"], "removing-de")
                    self.assertEqual(result["final"]["removal_observation"], expected)
                    line = result["logs"][-1]
                    self.assertEqual(
                        line,
                        "[MIR5_LIBRARY_NATIVE_INPUT_REMOVE_DE] "
                        f"removed_events={expected['removed_events']} "
                        f"remaining_player_valid={str(expected['remaining_player_valid']).lower()} "
                        f"retained_de_root_valid={str(expected['retained_de_root_valid']).lower()} "
                        f"retained_de_query_valid={str(expected['retained_de_query_valid']).lower()}",
                    )

    def test_034_is_exactly_scoped_and_preserves_removed_index_reuse(self):
        for target, package, wrong in (("f200", "5.0.20001", "5.0.20000"), ("f210", "5.0.21001", "5.0.21000")):
            with self.subTest(target=target):
                directory = ROOT / "tests/fixtures/library-native-input"
                old = json.loads((directory / f"info-input-identity-{target}-033.json").read_text(encoding="utf-8"))
                new = json.loads((directory / f"info-input-identity-{target}-034.json").read_text(encoding="utf-8"))
                self.assertEqual(new.pop("version"), "0.3.4")
                self.assertEqual(old.pop("version"), "0.3.3")
                self.assertEqual(new, old)
                accepted = self.run_case(target, "removed-index-reused", package, "0.3.4")
                self.assertTrue(accepted["ok"], accepted["message"])
                rejected = self.run_case(target, package_version=wrong, input_observer_version="0.3.4")
                self.assertFalse(rejected["ok"])
                self.assertIn("imported native target differs", rejected["message"])

    def test_action_witness_is_readonly_tracks_native_click_and_retained_identity(self):
        for target, package in (("f200", "5.0.20001"), ("f210", "5.0.21001")):
            with self.subTest(target=target):
                result = self.run_case(target, package_version=package, input_observer_version="0.3.4")
                self.assertTrue(result["ok"], result["message"])
                self.assertTrue(result["readonly_witness"])
                before, after, wrong = (result[k] for k in ("witness_before", "witness_after", "witness_wrong"))
                self.assertEqual((before["actual_query_clicks"], after["actual_query_clicks"], after["actual_other_clicks"]), (0, 1, 0))
                self.assertTrue(after["en_library_target"]["root_same"])
                self.assertTrue(after["en_library_target"]["query_same"])
                self.assertFalse(wrong["en_library_target"]["query_same"])
                for field in ("root_valid", "parent_valid", "query_valid", "root_visible", "parent_visible", "query_visible", "root_enabled", "parent_enabled", "query_enabled", "opened_is_root"):
                    self.assertTrue(after["en_library_target"][field], field)
                self.assertEqual(after["en_library_target"]["query_type"], "textfield")
                self.assertEqual(after["en_library_target"]["root_player_index"], 0)
                for case, field in (("witness_parent_hidden", "parent_visible"), ("witness_parent_disabled", "parent_enabled"), ("witness_parent_invalid", "parent_valid")):
                    self.assertFalse(result[case]["en_library_target"][field])
                foreign = result["foreign_witness"]["en_foreign_target"]
                self.assertTrue(foreign["parent_valid"] and foreign["parent_visible"] and foreign["parent_enabled"])

    def test_508_input_binding_preserves_lifecycle_and_rejects_old_layout(self):
        for target, version in (("f200", "5.0.20008"), ("f210", "5.0.21008")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-input-508-{target}.json").read_text())
                self.assertEqual(metadata["version"], "0.3.6")
                self.assertEqual(metadata["dependencies"][-1], f"~ more-infinite-research = {version}")
                result = self.run_case(target, "new-page", version, "0.3.6")
                self.assertTrue(result["ok"], result["message"])
                self.assertEqual((result["final"]["phase"], result["final"]["actual_joins"]), ("delivered", 5))
                for opponent in ("native-effect-change", "replacement-index-reuses-en"):
                    self.assertFalse(self.run_case(target, opponent, version, "0.3.6")["ok"], opponent)
                for opponent, message in (
                    ("old-layout", "authored research page is absent"),
                    ("bad-filter-grid", "authored research filter grid is malformed"),
                    ("bad-filter-field", "authored research filter field is malformed"),
                    ("foreign-query", "authored research query is malformed or foreign"),
                    ("wrong-query-parent", "authored research query is malformed or foreign"),
                    ("bad-query-type", "authored research query is malformed or foreign"),
                    ("foreign-field", "authored research filter field is foreign"),
                    ("wrong-field-parent", "authored research filter field is foreign"),
                ):
                    with self.subTest(opponent=opponent):
                        try:
                            bad = self.run_case(target, opponent, version, "0.3.6")
                        except Exception as exc:
                            self.assertIn(message, str(exc))
                        else:
                            self.assertFalse(bad["ok"], opponent)
                            self.assertIn(message, bad["message"])
                self.assertFalse(self.run_case(target, package_version=version.replace("008", "007"), input_observer_version="0.3.6")["ok"])

    def test_509_binding_retains_exact_paid_lifecycle_and_rejects_mismatched_identity(self):
        for target, version in (("f200", "5.0.20009"), ("f210", "5.0.21009")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-input-509-{target}.json").read_text())
                previous = json.loads((FIXTURE / f"info-input-508-{target}.json").read_text())
                expected = dict(previous, version="0.3.7", dependencies=[previous["dependencies"][0],
                                f"~ more-infinite-research = {version}"])
                self.assertEqual(metadata, expected)
                for opponent in ("new-page", "removed-index-reused"):
                    result = self.run_case(target, opponent, version, "0.3.7")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    self.assertEqual((final["phase"], final["actual_joins"], final["private_queries"]),
                                     ("delivered", 5, 48))
                    self.assertEqual((final["actual_library_closed_events"], final["actual_removed_events"]), (2, 1))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                for opponent, message in (
                    ("old-layout", "authored research page is absent"),
                    ("bad-filter-grid", "authored research filter grid is malformed"),
                    ("bad-filter-field", "authored research filter field is malformed"),
                    ("foreign-query", "authored research query is malformed or foreign"),
                    ("wrong-query-parent", "authored research query is malformed or foreign"),
                    ("bad-query-type", "authored research query is malformed or foreign"),
                    ("foreign-field", "authored research filter field is foreign"),
                    ("wrong-field-parent", "authored research filter field is foreign"),
                ):
                    with self.subTest(opponent=opponent):
                        try:
                            result = self.run_case(target, opponent, version, "0.3.7")
                        except Exception as exc:
                            self.assertIn(message, str(exc))
                        else:
                            self.assertFalse(result["ok"], opponent)
                            self.assertIn(message, result["message"])
                for opponent in ("native-effect-change", "replacement-index-reuses-en"):
                    self.assertFalse(self.run_case(target, opponent, version, "0.3.7")["ok"], opponent)
                old_version = version[:-1] + "8"
                self.assertFalse(self.run_case(target, "new-page", old_version, "0.3.7")["ok"])
                self.assertFalse(self.run_case(target, "new-page", version, "0.3.6")["ok"])

    def test_510_binding_retains_exact_paid_lifecycle_and_rejects_mismatched_identity(self):
        for target, version in (("f200", "5.0.20010"), ("f210", "5.0.21010")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-input-510-{target}.json").read_text())
                previous = json.loads((FIXTURE / f"info-input-509-{target}.json").read_text())
                expected = dict(previous, version="0.3.8", dependencies=[previous["dependencies"][0],
                                f"~ more-infinite-research = {version}"])
                self.assertEqual(metadata, expected)
                for opponent in ("new-page", "removed-index-reused"):
                    result = self.run_case(target, opponent, version, "0.3.8")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    self.assertEqual((final["phase"], final["actual_joins"], final["private_queries"]),
                                     ("delivered", 5, 48))
                    self.assertEqual((final["actual_library_closed_events"], final["actual_removed_events"]), (2, 1))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                for opponent, message in (
                    ("old-layout", "authored research page is absent"),
                    ("bad-filter-grid", "authored research filter grid is malformed"),
                    ("bad-filter-field", "authored research filter field is malformed"),
                    ("foreign-query", "authored research query is malformed or foreign"),
                    ("wrong-query-parent", "authored research query is malformed or foreign"),
                    ("bad-query-type", "authored research query is malformed or foreign"),
                    ("foreign-field", "authored research filter field is foreign"),
                    ("wrong-field-parent", "authored research filter field is foreign"),
                ):
                    with self.subTest(opponent=opponent):
                        try:
                            result = self.run_case(target, opponent, version, "0.3.8")
                        except Exception as exc:
                            self.assertIn(message, str(exc))
                        else:
                            self.assertFalse(result["ok"], opponent)
                            self.assertIn(message, result["message"])
                for opponent in ("native-effect-change", "replacement-index-reuses-en", "helperfree-lost-foreign-work",
                                 "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work",
                                 "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-wrong-battery",
                                 "startup-credit-effect-lost", "missing-click-event", "changed-restart-index",
                                 "helperfree-wrong-engine", "helperfree-historical-controller", "extra-mod"):
                    self.assertFalse(self.run_case(target, opponent, version, "0.3.8")["ok"], opponent)
                old_version = version[:-2] + "09"
                self.assertFalse(self.run_case(target, "new-page", old_version, "0.3.8")["ok"])
                self.assertFalse(self.run_case(target, "new-page", version, "0.3.7")["ok"])
                other = "5.0.21010" if target == "f200" else "5.0.20010"
                self.assertFalse(self.run_case(target, "new-page", other, "0.3.8")["ok"])

    def test_511_binding_retains_exact_paid_lifecycle_and_rejects_mismatched_identity(self):
        for target, version in (("f200", "5.0.20011"), ("f210", "5.0.21011")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-input-511-{target}.json").read_text())
                previous = json.loads((FIXTURE / f"info-input-510-{target}.json").read_text())
                expected = dict(previous, version="0.3.9", dependencies=[previous["dependencies"][0],
                                f"~ more-infinite-research = {version}"])
                self.assertEqual(metadata, expected)
                for opponent in ("new-page", "removed-index-reused"):
                    result = self.run_case(target, opponent, version, "0.3.9")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    self.assertEqual((final["phase"], final["actual_joins"], final["private_queries"]),
                                     ("delivered", 5, 48))
                    self.assertEqual((final["actual_library_closed_events"], final["actual_removed_events"]), (2, 1))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                for opponent, message in (
                    ("old-layout", "authored research page is absent"),
                    ("bad-filter-grid", "authored research filter grid is malformed"),
                    ("bad-filter-field", "authored research filter field is malformed"),
                    ("foreign-query", "authored research query is malformed or foreign"),
                    ("wrong-query-parent", "authored research query is malformed or foreign"),
                    ("bad-query-type", "authored research query is malformed or foreign"),
                    ("foreign-field", "authored research filter field is foreign"),
                    ("wrong-field-parent", "authored research filter field is foreign"),
                ):
                    with self.subTest(opponent=opponent):
                        try:
                            result = self.run_case(target, opponent, version, "0.3.9")
                        except Exception as exc:
                            self.assertIn(message, str(exc))
                        else:
                            self.assertFalse(result["ok"], opponent)
                            self.assertIn(message, result["message"])
                for opponent in ("native-effect-change", "replacement-index-reuses-en", "helperfree-lost-foreign-work",
                                 "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work",
                                 "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-wrong-battery",
                                 "startup-credit-effect-lost", "missing-click-event", "changed-restart-index",
                                 "helperfree-wrong-engine", "helperfree-historical-controller", "extra-mod"):
                    self.assertFalse(self.run_case(target, opponent, version, "0.3.9")["ok"], opponent)
                old_version = version[:-2] + "10"
                self.assertFalse(self.run_case(target, "new-page", old_version, "0.3.9")["ok"])
                self.assertFalse(self.run_case(target, "new-page", version, "0.3.8")["ok"])
                other = "5.0.21011" if target == "f200" else "5.0.20011"
                self.assertFalse(self.run_case(target, "new-page", other, "0.3.9")["ok"])

    def test_current_034_keeps_imported_lifecycle_and_reused_slot_on_exact_507(self):
        for target, version in (("f200", "5.0.20007"), ("f210", "5.0.21007")):
            for opponent in (None, "removed-index-reused"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.3.4")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertFalse(result["native_input_evidence"])
                    self.assertTrue(result["readonly_report"])
                    self.assertTrue(result["readonly_load"])
                    self.assertEqual(result["resets"], 2)
                    final = result["final"]
                    self.assertEqual((final["phase"], final["actual_joins"], final["private_queries"]),
                                     ("delivered", 5, 48))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(final["original_preservation_fixture_required"])
                    if opponent:
                        self.assertEqual(final["removed_index"], final["de_index"])
            for opponent in ("missing-click-event", "removal-no-event", "replacement-index-reuses-en",
                             "changed-restart-index", "native-effect-change", "extra-mod"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.3.4")
                    self.assertFalse(result["ok"])

    def test_current_507_does_not_admit_another_candidate_or_an_old_observer(self):
        for target, version, observer in (
            ("f200", "5.0.20008", "0.3.4"), ("f210", "5.0.21008", "0.3.4"),
            ("f200", "5.0.21007", "0.3.4"), ("f210", "5.0.20007", "0.3.4"),
            ("f200", "5.0.20007", "0.3.3"), ("f210", "5.0.21007", "0.3.3"),
        ):
            with self.subTest(target=target, version=version, observer=observer):
                result = self.run_case(target, package_version=version, input_observer_version=observer)
                self.assertFalse(result["ok"])
                self.assertIn("imported native target differs", result["message"])

    def test_current_baseline_waits_for_configuration_without_waiving_preservation(self):
        for target, version in (("f200", "5.0.20007"), ("f210", "5.0.21007")):
            with self.subTest(target=target):
                result = self.run_case(target, "startup-credit-enabled-until-configuration", version, "0.3.4")
                self.assertTrue(result["ok"], result["message"])
                for opponent, message in (
                    ("startup-credit-still-enabled", "imported credit baseline differs"),
                    ("startup-credit-level-lost", "imported credit baseline differs"),
                    ("startup-credit-effect-lost", "actual imported module effect differs"),
                    ("startup-baseline-early-report", "imported baseline is not ready"),
                ):
                    bad = self.run_case(target, opponent, version, "0.3.4")
                    self.assertFalse(bad["ok"], opponent)
                    self.assertIn(message, bad["message"])

    def test_current_fixture_metadata_pins_only_the_selected_507_engine_and_identity(self):
        historical_name = "mir-fixture-mir5-migration-origin-f200-110-source"
        for target, base, version, historical_version in (
            ("f200", "2.0.77", "5.0.20007", "0.3.0"),
            ("f210", "2.1.23", "5.0.21007", "0.4.0"),
        ):
            with self.subTest(target=target):
                observer = json.loads((FIXTURE / f"info-input-current-{target}.json").read_text())
                self.assertEqual((observer["name"], observer["version"], observer["factorio_version"]),
                                 ("mir-fixture-mir5-library-native-input", "0.3.5", base.rsplit(".", 1)[0]))
                self.assertEqual(observer["dependencies"], [f"base = {base}",
                                 f"~ more-infinite-research = {version}"])
                historical = json.loads((ROOT / "tests/fixtures/migration-origins/f200-110-successor" /
                                         f"info-{target}-source-defaults-current.json").read_text())
                self.assertEqual((historical["name"], historical["version"], historical["factorio_version"]),
                                 (historical_name, historical_version, base.rsplit(".", 1)[0]))
                self.assertEqual(historical["dependencies"], [f"base = {base}",
                                 f"more-infinite-research = {version}"])

    def test_helperfree_catalogue_is_the_unchanged_historical_test_data(self):
        # Git may check text out with CRLF; native archives still use raw Git bytes.
        original = (ROOT / "tests/fixtures/migration-origins/f200-110-successor/catalogue.lua").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(original).hexdigest().upper(),
                         "39BC46FC931CD178756FC47E499744C92A58D4C725B62403B06254F57A7FFA26")
        self.assertEqual((FIXTURE / "catalogue.lua").read_bytes().replace(b"\r\n", b"\n"), original)

    def test_helperfree_input_retains_the_full_existing_lifecycle_without_a_migration_controller(self):
        for target, version in (("f200", "5.0.20007"), ("f210", "5.0.21007")):
            for opponent in (None, "replacement-index-reused", "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.3.5")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertTrue(result["readonly_report"])
                    self.assertTrue(result["readonly_load"])
                    self.assertEqual((result["final"]["phase"], result["final"]["actual_joins"],
                                      result["final"]["private_queries"]), ("delivered", 5, 48))
                    self.assertEqual(result["resets"], 2)
                    self.assertFalse(result["final"]["fixture_seeds_credit"])
                    self.assertFalse(result["final"]["original_preservation_fixture_required"])

    def test_current_support_attachment_preserves_the_independent_paid_world(self):
        for target, version in (("f200", "5.0.20007"), ("f210", "5.0.21007")):
            metadata = json.loads((FIXTURE / f"info-exports-current-{target}.json").read_text())
            self.assertEqual((metadata["version"], metadata["dependencies"]),
                             ("0.4.1", [f"base = {'2.0.77' if target == 'f200' else '2.1.23'}", f"~ more-infinite-research = {version}"]))
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.4.1")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                                      result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent, message in (
                    ("helperfree-historical-controller", "unexpected export observer closure"),
                    ("helperfree-missing-active-observer", "missing export observer closure"),
                    ("helperfree-wrong-engine", "exact engine target differs"),
                    ("helperfree-lost-row", "helper-free historical row differs"),
                    ("helperfree-lost-recipe", "helper-free historical recipe differs"),
                    ("helperfree-lost-foreign-work", "helper-free foreign work differs"),
                    ("helperfree-wrong-foreign-queue", "helper-free foreign work differs"),
                    ("helperfree-lost-detached-work", "helper-free detached work differs"),
                    ("helperfree-wrong-battery", "helper-free native aggregate differs"),
                    ("preexisting-player", "protected headless source must have no existing players"),
                    ("extra-mod", "unexpected export observer closure"),
                    ("startup-baseline-early-report", "imported baseline is not ready"),
                    ("startup-credit-still-enabled", "imported credit baseline differs"),
                    ("startup-credit-level-lost", "imported credit baseline differs"),
                    ("startup-credit-effect-lost", "actual imported module effect differs")):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.4.1")
                    self.assertFalse(result["ok"], result["message"])
                    self.assertIn(message, result["message"])
            result = self.run_case(target, package_version="5.0.20000" if target=="f200" else "5.0.21000", input_observer_version="0.4.1")
            self.assertFalse(result["ok"], result["message"])

    def test_510_support_attachment_preserves_imported_world_and_exact_closure(self):
        for target, version, other in (("f200", "5.0.20010", "5.0.21010"),
                                       ("f210", "5.0.21010", "5.0.20010")):
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.4.3")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                                      result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer", "helperfree-wrong-engine",
                             "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                             "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                             "preexisting-player", "extra-mod", "startup-baseline-early-report", "startup-credit-still-enabled",
                             "startup-credit-level-lost", "startup-credit-effect-lost"):
                with self.subTest(target=target, opponent=opponent):
                    self.assertFalse(self.run_case(target, opponent, version, "0.4.3")["ok"])
            for wrong in (version[:-2] + "08", version[:-2] + "09", other):
                with self.subTest(target=target, version=wrong):
                    self.assertFalse(self.run_case(target, package_version=wrong, input_observer_version="0.4.3")["ok"])
            self.assertFalse(self.run_case(target, package_version=version, input_observer_version="0.4.2")["ok"])

    def test_511_support_attachment_preserves_imported_world_and_exact_closure(self):
        for target, version, other in (("f200", "5.0.20011", "5.0.21011"),
                                       ("f210", "5.0.21011", "5.0.20011")):
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.4.4")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                                      result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer", "helperfree-wrong-engine",
                             "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                             "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                             "preexisting-player", "extra-mod", "startup-baseline-early-report", "startup-credit-still-enabled",
                             "startup-credit-level-lost", "startup-credit-effect-lost"):
                with self.subTest(target=target, opponent=opponent):
                    self.assertFalse(self.run_case(target, opponent, version, "0.4.4")["ok"])
            for wrong in (version[:-2] + "10", version[:-2] + "10", other):
                with self.subTest(target=target, version=wrong):
                    self.assertFalse(self.run_case(target, package_version=wrong, input_observer_version="0.4.4")["ok"])
            self.assertFalse(self.run_case(target, package_version=version, input_observer_version="0.4.3")["ok"])

    def test_helperfree_input_rejects_wrong_inputs_and_lost_paid_or_foreign_state(self):
        for target, version in (("f200", "5.0.20007"), ("f210", "5.0.21007")):
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer", "helperfree-wrong-engine",
                             "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                             "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                             "wrong-initial-credit", "preexisting-player", "extra-mod", "startup-baseline-early-report",
                             "startup-credit-still-enabled", "startup-credit-level-lost", "startup-credit-effect-lost",
                             "missing-click-event", "removal-no-event", "replacement-index-reuses-en",
                             "changed-restart-index", "native-effect-change"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, version, "0.3.5")
                    self.assertFalse(result["ok"], opponent)
            for wrong in ("5.0.20008", "5.0.21008", "5.0.20001", "5.0.21001",
                          "5.0.21007" if target=="f200" else "5.0.20007"):
                with self.subTest(target=target, version=wrong):
                    result = self.run_case(target, package_version=wrong, input_observer_version="0.3.5")
                    self.assertFalse(result["ok"])
                    self.assertIn("imported native target differs", result["message"])

    def test_readonly_reports_expose_actual_library_and_foreign_input_state(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                result = self.run_case(target)
                self.assertTrue(result["ok"], result["message"])
                self.assertTrue(result["readonly_report"])
                self.assertTrue(result["readonly_load"])
                self.assertIs(result["initial_report"]["en_input"], False)
                self.assertIs(result["initial_report"]["de_input"], False)
                self.assertEqual((result["initial_report"]["en_controller_type"], result["initial_report"]["de_controller_type"]), (False, False))
                self.assertEqual(result["initial_report"]["controller_constants"], {"character": 7, "cutscene": 11})
                phases = {row["phase"]: row for row in result["trace"]}
                initial = phases["text-prefix"]
                self.assertEqual(initial["en_input"], {"library_open": True, "library_query": "", "foreign_open": False, "foreign_query": False,
                                                       "opened_kind": "table", "opened_is_library_root": True})
                self.assertEqual((initial["en_controller_type"], initial["de_controller_type"]), (7, 11))
                self.assertEqual(initial["controller_constants"], {"character": 7, "cutscene": 11})
                self.assertEqual(initial["de_input"]["library_query"], "recipe-prod-research_mining_drill-1")
                self.assertEqual((initial["de_input"]["opened_kind"], initial["de_input"]["opened_is_library_root"]), ("table", True))
                self.assertEqual(phases["prefix-refresh"]["en_input"]["library_query"], "ge")
                self.assertEqual(phases["drag"]["en_input"]["library_query"], "gears")
                foreign = phases["foreign-prefix"]["en_input"]
                self.assertEqual(foreign, {"library_open": False, "library_query": False, "foreign_open": True, "foreign_query": "",
                                           "opened_kind": "table", "opened_is_library_root": False})
                self.assertEqual(phases["foreign-refresh"]["en_input"]["foreign_query"], "focus")
                self.assertEqual(phases["foreign-suffix"]["en_input"]["foreign_query"], "focus")
                restored = phases["disconnect-de"]["en_input"]
                self.assertEqual(restored, {"library_open": True, "library_query": "gears", "foreign_open": False, "foreign_query": False,
                                            "opened_kind": "table", "opened_is_library_root": True})

    def test_inspect_opened_snapshots_are_transient_readonly_observations(self):
        expected_private_query = "mir-legacy-cannon-credit-rocket-shooting-speed"
        expected_input = lambda query: {
            "library_open": True,
            "library_query": query,
            "foreign_open": False,
            "foreign_query": False,
            "opened_kind": "table",
            "opened_is_library_root": True,
        }
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                result = self.run_case(target)
                self.assertTrue(result["ok"], result["message"])
                inspect = next(row for row in result["trace"] if row["phase"] == "text-prefix")
                snapshots = inspect["inspect_opened_snapshots"]
                self.assertEqual(
                    snapshots,
                    {
                        "after_exclusion_probe": {"tick": 0, "en_input": expected_input(expected_private_query), "de_input": expected_input(expected_private_query), "en_controller_type": 7, "de_controller_type": 11},
                        "after_final_open_en": {"tick": 0, "en_input": expected_input(""), "de_input": expected_input(expected_private_query), "en_controller_type": 7, "de_controller_type": 11},
                        "after_final_open_de": {"tick": 0, "en_input": expected_input(""), "de_input": expected_input("recipe-prod-research_mining_drill-1"), "en_controller_type": 7, "de_controller_type": 11},
                    },
                )
                self.assertEqual((inspect["en_controller_type"], inspect["de_controller_type"]), (7, 11))
                invalid = self.run_case(target, "controller-type-non-scalar")
                self.assertTrue(invalid["ok"], invalid["message"])
                invalid_inspect = next(row for row in invalid["trace"] if row["phase"] == "text-prefix")
                self.assertTrue(all(row["en_controller_type"] == 7 and row["de_controller_type"] is False
                                    for row in invalid_inspect["inspect_opened_snapshots"].values()))
                self.assertEqual((invalid_inspect["en_controller_type"], invalid_inspect["de_controller_type"]), (7, False))
                self.assertIs(result["final"]["inspect_opened_snapshots"], False)
                self.assertEqual((result["final"]["private_queries"], result["calls"]), (48, 69))

    def test_report_distinguishes_missing_textfield_and_foreign_open_identity(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                missing = self.run_case(target, "observe-missing-query")
                self.assertTrue(missing["ok"], missing["message"])
                self.assertTrue(missing["missing_query_readonly"])
                self.assertIs(missing["missing_query_report"]["en_input"]["library_query"], False)
                self.assertIs(missing["missing_query_report"]["en_input"]["library_open"], True)
                self.assertEqual((missing["missing_query_report"]["en_input"]["opened_kind"],
                                  missing["missing_query_report"]["en_input"]["opened_is_library_root"]), ("table", True))
                getter = self.run_case(target, "observe-opened-getter-error")
                self.assertTrue(getter["ok"], getter["message"])
                self.assertTrue(getter["opened_getter_readonly"])
                self.assertEqual((getter["opened_getter_report"]["en_input"]["opened_kind"],
                                  getter["opened_getter_report"]["en_input"]["opened_is_library_root"]),
                                 ("getter-error", False))
                stolen = self.run_case(target, "steal-other-focus")
                self.assertFalse(stolen["ok"], stolen["message"])
                self.assertIs(stolen["final"]["en_input"]["foreign_open"], False)
                self.assertEqual(stolen["final"]["en_input"]["foreign_query"], "focus")

    def test_drag_uses_the_last_observed_location_and_requires_new_events(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                result = self.run_case(target, "settled-before-drag")
                self.assertTrue(result["ok"], result["message"])
                final = result["final"]
                self.assertEqual(final["initial_location"], {"x": 200, "y": 100})
                self.assertEqual(final["drag_baseline"], {"x": 265, "y": 24})
                self.assertEqual(final["drag_events_before"], 1)
                self.assertEqual(final["actual_drag_events"], 2)
                self.assertEqual(final["en_geometry"]["location"], {"x": 235, "y": 24})
                self.assertTrue(result["readonly_report"])
                multiple = self.run_case(target, "multiple-drag-events")
                self.assertTrue(multiple["ok"], multiple["message"])
                self.assertEqual(multiple["final"]["drag_events_before"], 0)
                self.assertEqual(multiple["final"]["actual_drag_events"], 2)
                self.assertEqual(multiple["final"]["en_geometry"]["location"], {"x": 170, "y": 100})
                for opponent in ("pre-drag-event-only", "wrong-drag-x", "wrong-drag-y"):
                    with self.subTest(opponent=opponent):
                        rejected = self.run_case(target, opponent)
                        self.assertFalse(rejected["ok"], rejected["message"])
                        self.assertIn("actual native drag differs: baseline=", rejected["message"])
                        self.assertEqual(rejected["final"]["phase"], "drag")
                        self.assertEqual(rejected["saves"], {})

    def test_custom_close_observes_retired_elements_without_losing_event_requirement(self):
        for target in ("f200", "f210"):
            for opponent in ("invalid-close-element", "absent-close-element", "duplicate-close-event", "unarmed-close-event"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual(result["final"]["actual_library_closed_events"], 2)
                    observations = result["final"]["actual_library_close_observations"]
                    self.assertEqual([row["ordinal"] for row in observations], [1, 2])
                    self.assertTrue(all(row["accepted"] for row in observations))
                    if opponent in ("invalid-close-element", "absent-close-element"):
                        self.assertTrue(all(not row["element_valid"] for row in observations))
            for opponent in ("missing-close-event", "wrong-close-player", "wrong-close-type", "wrong-close-element", "root-not-retired"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertIn("actual key did not retire", result["message"])
                    self.assertEqual(result["saves"], {})

    def test_armed_close_retains_raw_scalars_before_player_phase_and_custom_type_filters(self):
        for target in ("f200", "f210"):
            for opponent, actual_player, actual_name, actual_type in (
                ("wrong-close-type", 0, "MIR5English", 1),
                ("wrong-close-player", 2, "MIR5Deutsch", 99),
            ):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertEqual(result["final"]["phase"], "escape")
                    self.assertEqual(result["final"]["close_expected"], {"phase": "escape", "player_index": 0, "ordinal": 1})
                    observations = result["final"]["actual_library_close_observations"]
                    self.assertEqual(len(observations), 1)
                    row = observations[0]
                    self.assertEqual(
                        (row["phase"], row["armed_phase"], row["player_index"], row["player_lookup_ok"], row["player_name"], row["armed_player_index"], row["ordinal"]),
                        ("escape", "escape", actual_player, True, actual_name, 0, 1),
                    )
                    self.assertIsInstance(row["tick"], int)
                    self.assertEqual((row["gui_type"], row["expected_gui_type"], row["element_type"], row["element_name"]),
                                     (actual_type, 99, "table", "mir_research_browser"))
                    self.assertTrue(row["element_present"])
                    self.assertFalse(row["accepted"])

    def test_arm_close_retains_safe_opened_scalars_when_ownership_is_absent(self):
        expected = {
            "opened-nil": (("opened_type=nil", "opened_is_root=false", "opened_name=<absent>", "opened_mod=<absent>"),
                           ("nil", False)),
            "opened-foreign": (("opened_type=table", "opened_is_root=false", "opened_name=foreign-opened", "opened_mod=fixture"),
                               ("table", False)),
        }
        for target in ("f200", "f210"):
            for opponent, (scalars, report_state) in expected.items():
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertIn("declared key close has no owned opened Library:", result["message"])
                    for scalar in scalars:
                        self.assertIn(scalar, result["message"])
                    self.assertEqual((result["final"]["en_input"]["opened_kind"],
                                      result["final"]["en_input"]["opened_is_library_root"]), report_state)
                    self.assertEqual(result["final"]["phase"], "escape")
                    self.assertEqual(result["final"]["actual_library_closed_events"], 0)
                    self.assertEqual(result["saves"], {})

    def test_observer_rejects_missing_native_events_mutations_and_lost_cold_views(self):
        opponents = ("wrong-initial-credit", "preexisting-player", "extra-mod", "out-of-order", "private-listed", "empty-ordinary", "foreign-library-root",
                     "missing-click-event", "missing-reset-event", "native-effect-change", "foreign-queue-change", "replace-query",
                     "lose-query-focus", "short-refresh", "missing-drag-event", "root-not-retired", "missing-close-event",
                     "steal-other-focus", "lose-other-focus", "remove-connected", "removal-no-event", "cold-lost-query", "cold-lost-location")
        for target in ("f200", "f210"):
            for opponent in opponents:
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertFalse(result["native_input_evidence"])
                    if opponent in ("private-listed", "empty-ordinary", "foreign-library-root"):
                        self.assertFalse(result["final"]["readonly_imported_probe"])
                    if opponent.startswith("cold-"):
                        self.assertEqual(result["cold_calls_before"], result["final_calls"])
        source = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        for forbidden in ("script.raise_event", "game.create_player", "__more-infinite-research__", "storage.mir", "technology.level ="):
            self.assertNotIn(forbidden, source)

    def test_join_identity_survives_pending_german_locale_with_zero_english_index(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                result = self.run_case(target, "pending-locale")
                self.assertTrue(result["ok"], result["message"])
                self.assertIs(type(result["final"]["en_index"]), int)
                self.assertEqual(result["final"]["en_index"], 0)
                self.assertEqual(result["final"]["actual_joins"], 5)

    def test_pending_locale_and_unknown_name_cannot_pass_inspection(self):
        for target in ("f200", "f210"):
            for opponent in ("locale-never-ready", "unexpected-client-name"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertEqual(result["final"]["private_queries"], 0)

    def test_join_phase_and_retained_identity_are_required(self):
        for target in ("f200", "f210"):
            for opponent in ("duplicate-initial-join", "join-during-input", "removed-index-reused", "replacement-index-reuses-en",
                             "changed-restart-index", "duplicate-restart-role"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent)
                    self.assertFalse(result["ok"], result["message"])

    def test_513_export_attachment_preserves_actual_imported_frame_and_exact_closure(self):
        for target, player, other in (("f200", "5.0.20013", "5.0.21013"),
                                      ("f210", "5.0.21013", "5.0.20013")):
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.4.6")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                        result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer",
                "helperfree-wrong-engine", "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                "preexisting-player", "extra-mod", "startup-baseline-early-report", "startup-credit-still-enabled",
                "startup-credit-level-lost", "startup-credit-effect-lost"):
                with self.subTest(target=target, opponent=opponent):
                    self.assertFalse(self.run_case(target, opponent, player, "0.4.6")["ok"])
            for wrong in (player[:-2] + "12", player[:-2] + "14", other):
                with self.subTest(target=target, player=wrong):
                    self.assertFalse(self.run_case(target, package_version=wrong, input_observer_version="0.4.6")["ok"])
            self.assertFalse(self.run_case(target, package_version=player, input_observer_version="0.4.4")["ok"])



    def test_513_input_rejects_wrong_tuples_and_retains_strict_state_peer_and_hierarchy_guards(self):
        opponents = ("settings-skipped", "settings-too-early", "settings-repeated", "settings-unbounded",
            "settings-unfiltered", "settings-wrong-scope", "settings-peer-query", "settings-peer-list",
            "settings-midload", "settings-native-mutation", "native-effect-change", "replacement-index-reuses-en",
            "helperfree-lost-foreign-work", "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work",
            "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-wrong-battery", "startup-credit-effect-lost",
            "missing-click-event", "changed-restart-index", "helperfree-wrong-engine",
            "helperfree-historical-controller", "extra-mod", "old-layout", "bad-filter-grid", "bad-filter-field",
            "foreign-query", "wrong-query-parent", "bad-query-type", "foreign-field", "wrong-field-parent")
        hierarchy_errors = {"old-layout": "authored research page is absent",
            "bad-filter-grid": "authored research filter grid is malformed",
            "bad-filter-field": "authored research filter field is malformed",
            "foreign-query": "authored research query is malformed or foreign",
            "wrong-query-parent": "authored research query is malformed or foreign",
            "bad-query-type": "authored research query is malformed or foreign",
            "foreign-field": "authored research filter field is foreign",
            "wrong-field-parent": "authored research filter field is foreign"}
        for target, player, other in (("f200", "5.0.20013", "5.0.21013"),
                                      ("f210", "5.0.21013", "5.0.20013")):
            for opponent in opponents:
                with self.subTest(target=target, opponent=opponent):
                    try:
                        result = self.run_case(target, opponent, player, "0.3.12")
                    except Exception as exc:
                        self.assertIn(opponent, hierarchy_errors)
                        self.assertIn(hierarchy_errors[opponent], str(exc))
                    else:
                        self.assertFalse(result["ok"], opponent)
                        if opponent in hierarchy_errors:
                            self.assertIn(hierarchy_errors[opponent], result["message"])
            for wrong_player, wrong_observer in ((player[:-2] + "12", "0.3.12"),
                (player[:-2] + "14", "0.3.12"), (other, "0.3.12"), (player, "0.3.11"), (player, "0.3.13")):
                with self.subTest(target=target, player=wrong_player, observer=wrong_observer):
                    self.assertFalse(self.run_case(target, package_version=wrong_player,
                        input_observer_version=wrong_observer)["ok"])



    def test_513_metadata_has_only_exact_next_release_tuples(self):
        for target, base, player in (("f200", "2.0.77", "5.0.20013"),
                                     ("f210", "2.1.23", "5.0.21013")):
            for kind, old_kind, version in (("input-513-settings-api", "input-512-settings-api", "0.3.12"),
                                            ("exports-513", "exports-512", "0.4.6")):
                with self.subTest(target=target, kind=kind):
                    previous = json.loads((FIXTURE / f"info-{old_kind}-{target}.json").read_text())
                    current = json.loads((FIXTURE / f"info-{kind}-{target}.json").read_text())
                    self.assertEqual(current, dict(previous, version=version,
                        dependencies=[f"base = {base}", f"~ more-infinite-research = {player}"]))



    def test_513_responsive_grid_requires_exact_observed_width_and_columns(self):
        for target, player in (("f200", "5.0.20013"), ("f210", "5.0.21013")):
            for width, columns in ((1, 1), (439, 1), (440, 2), (619, 2),
                                   (620, 3), (959, 3), (960, 5), (1200, 5)):
                with self.subTest(target=target, width=width, columns=columns):
                    result = self.run_case(target, package_version=player,
                        input_observer_version="0.3.12", layout_width=width, layout_columns=columns)
                    self.assertTrue(result["ok"], result["message"])
                for wrong in (0, 1, 2, 3, 4, 5, 6):
                    if wrong == columns:
                        continue
                    with self.subTest(target=target, width=width, wrong_columns=wrong):
                        with self.assertRaisesRegex(Exception, "authored research filter grid is malformed"):
                            self.run_case(target, package_version=player, input_observer_version="0.3.12",
                                layout_width=width, layout_columns=wrong)
            for opponent, width in (("missing-layout-width", 1000), ("mismatched-layout-width", 1000),
                (None, 0), (None, -1), (None, 620.5), (None, "620"), (None, float("inf")), (None, float("nan"))):
                with self.subTest(target=target, opponent=opponent, width=width):
                    with self.assertRaisesRegex(Exception, "authored research frame width is malformed"):
                        self.run_case(target, opponent, player, "0.3.12", layout_width=width)



    def test_513_runs_all_fourteen_settings_pairs_then_full_input_lifecycle(self):
        stages = ["research", "settings-options-baseline", "settings-options-repair",
                  "settings-options-retained-default", "settings-options-no-match",
                  "restore-settings-options-empty", "restore-research"]
        for target, player in (("f200", "5.0.20013"), ("f210", "5.0.21013")):
            for opponent in (None, "removed-index-reused"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.3.12")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    search = final["legacy_settings_search"]
                    self.assertTrue(search["completed"])
                    self.assertEqual(len(search["observations"]), 14)
                    for role in ("en", "de"):
                        rows = [row for row in search["observations"] if row["role"] == role]
                        self.assertEqual([row["stage"] for row in rows], stages)
                        self.assertEqual(rows[1]["observation"]["selected_tab"], 3)
                        self.assertLess(rows[2]["observation"]["list_count"], rows[1]["observation"]["list_count"])
                        self.assertEqual(rows[3]["observation"]["settings_text"], "default")
                        self.assertEqual(rows[4]["observation"]["settings_text"], "x" * 160)
                        self.assertEqual(rows[4]["observation"]["list_count"], 0)
                        self.assertEqual(rows[6]["observation"]["settings_text"], "")
                        self.assertEqual(rows[6]["observation"]["research_text"],
                            "recipe-prod-research_gears-1" if role == "en" else "recipe-prod-research_mining_drill-1")
                    self.assertEqual((final["phase"], final["private_queries"], final["actual_joins"],
                        final["requested_native_resets"], final["actual_removed_events"],
                        final["actual_library_closed_events"]), ("delivered", 48, 5, 2, 1, 2))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                    self.assertTrue(result["readonly_report"])
                    self.assertFalse(result["native_input_evidence"])


    def test_514_export_attachment_preserves_actual_imported_frame_and_exact_closure(self):
        for target, player, other in (("f200", "5.0.20014", "5.0.21014"),
                                      ("f210", "5.0.21014", "5.0.20014")):
            for opponent in (None, "startup-credit-enabled-until-configuration", "helperfree-unrelated-cannon-bonus"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.4.7")
                    self.assertTrue(result["ok"], result["message"])
                    self.assertEqual((result["initial_report"]["case"], result["initial_report"]["phase"],
                        result["initial_report"]["actual_joins"]), ("library-support-exports", "ready", 0))
                    self.assertFalse(result["initial_report"]["original_preservation_fixture_required"])
                    self.assertTrue(result["readonly_report"])
            for opponent in ("helperfree-historical-controller", "helperfree-missing-active-observer",
                "helperfree-wrong-engine", "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-lost-foreign-work",
                "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work", "helperfree-wrong-battery",
                "preexisting-player", "extra-mod", "startup-baseline-early-report", "startup-credit-still-enabled",
                "startup-credit-level-lost", "startup-credit-effect-lost"):
                with self.subTest(target=target, opponent=opponent):
                    self.assertFalse(self.run_case(target, opponent, player, "0.4.7")["ok"])
            for wrong in (player[:-2] + "13", player[:-2] + "15", other):
                with self.subTest(target=target, player=wrong):
                    self.assertFalse(self.run_case(target, package_version=wrong, input_observer_version="0.4.7")["ok"])
            self.assertFalse(self.run_case(target, package_version=player, input_observer_version="0.4.6")["ok"])



    def test_514_input_rejects_wrong_tuples_and_retains_strict_state_peer_and_hierarchy_guards(self):
        opponents = ("settings-skipped", "settings-too-early", "settings-repeated", "settings-unbounded",
            "settings-unfiltered", "settings-wrong-scope", "settings-peer-query", "settings-peer-list",
            "settings-midload", "settings-native-mutation", "native-effect-change", "replacement-index-reuses-en",
            "helperfree-lost-foreign-work", "helperfree-wrong-foreign-queue", "helperfree-lost-detached-work",
            "helperfree-lost-row", "helperfree-lost-recipe", "helperfree-wrong-battery", "startup-credit-effect-lost",
            "missing-click-event", "changed-restart-index", "helperfree-wrong-engine",
            "helperfree-historical-controller", "extra-mod", "old-layout", "bad-filter-grid", "bad-filter-field",
            "foreign-query", "wrong-query-parent", "bad-query-type", "foreign-field", "wrong-field-parent")
        hierarchy_errors = {"old-layout": "authored research page is absent",
            "bad-filter-grid": "authored research filter grid is malformed",
            "bad-filter-field": "authored research filter field is malformed",
            "foreign-query": "authored research query is malformed or foreign",
            "wrong-query-parent": "authored research query is malformed or foreign",
            "bad-query-type": "authored research query is malformed or foreign",
            "foreign-field": "authored research filter field is foreign",
            "wrong-field-parent": "authored research filter field is foreign"}
        for target, player, other in (("f200", "5.0.20014", "5.0.21014"),
                                      ("f210", "5.0.21014", "5.0.20014")):
            for opponent in opponents:
                with self.subTest(target=target, opponent=opponent):
                    try:
                        result = self.run_case(target, opponent, player, "0.3.13")
                    except Exception as exc:
                        self.assertIn(opponent, hierarchy_errors)
                        self.assertIn(hierarchy_errors[opponent], str(exc))
                    else:
                        self.assertFalse(result["ok"], opponent)
                        if opponent in hierarchy_errors:
                            self.assertIn(hierarchy_errors[opponent], result["message"])
            for wrong_player, wrong_observer in ((player[:-2] + "13", "0.3.13"),
                (player[:-2] + "15", "0.3.13"), (other, "0.3.13"), (player, "0.3.12"), (player, "0.3.14")):
                with self.subTest(target=target, player=wrong_player, observer=wrong_observer):
                    self.assertFalse(self.run_case(target, package_version=wrong_player,
                        input_observer_version=wrong_observer)["ok"])



    def test_514_metadata_has_only_exact_next_release_tuples(self):
        for target, base, player in (("f200", "2.0.77", "5.0.20014"),
                                     ("f210", "2.1.23", "5.0.21014")):
            for kind, old_kind, version in (("input-514-settings-api", "input-513-settings-api", "0.3.13"),
                                            ("exports-514", "exports-513", "0.4.7")):
                with self.subTest(target=target, kind=kind):
                    previous = json.loads((FIXTURE / f"info-{old_kind}-{target}.json").read_text())
                    current = json.loads((FIXTURE / f"info-{kind}-{target}.json").read_text())
                    self.assertEqual(current, dict(previous, version=version,
                        dependencies=[f"base = {base}", f"~ more-infinite-research = {player}"]))
        read_legacy_settings_probe(ROOT)



    def test_514_responsive_grid_requires_exact_observed_width_and_columns(self):
        for target, player in (("f200", "5.0.20014"), ("f210", "5.0.21014")):
            for width, columns in ((1, 1), (439, 1), (440, 2), (619, 2),
                                   (620, 3), (959, 3), (960, 5), (1200, 5)):
                with self.subTest(target=target, width=width, columns=columns):
                    result = self.run_case(target, package_version=player,
                        input_observer_version="0.3.13", layout_width=width, layout_columns=columns)
                    self.assertTrue(result["ok"], result["message"])
                for wrong in (0, 1, 2, 3, 4, 5, 6):
                    if wrong == columns:
                        continue
                    with self.subTest(target=target, width=width, wrong_columns=wrong):
                        with self.assertRaisesRegex(Exception, "authored research filter grid is malformed"):
                            self.run_case(target, package_version=player, input_observer_version="0.3.13",
                                layout_width=width, layout_columns=wrong)
            for opponent, width in (("missing-layout-width", 1000), ("mismatched-layout-width", 1000),
                (None, 0), (None, -1), (None, 620.5), (None, "620"), (None, float("inf")), (None, float("nan"))):
                with self.subTest(target=target, opponent=opponent, width=width):
                    with self.assertRaisesRegex(Exception, "authored research frame width is malformed"):
                        self.run_case(target, opponent, player, "0.3.13", layout_width=width)



    def test_514_runs_all_fourteen_settings_pairs_then_full_input_lifecycle(self):
        stages = ["research", "settings-options-baseline", "settings-options-repair",
                  "settings-options-retained-default", "settings-options-no-match",
                  "restore-settings-options-empty", "restore-research"]
        for target, player in (("f200", "5.0.20014"), ("f210", "5.0.21014")):
            for opponent in (None, "removed-index-reused"):
                with self.subTest(target=target, opponent=opponent):
                    result = self.run_case(target, opponent, player, "0.3.13")
                    self.assertTrue(result["ok"], result["message"])
                    final = result["final"]
                    search = final["legacy_settings_search"]
                    self.assertTrue(search["completed"])
                    self.assertEqual(len(search["observations"]), 14)
                    for role in ("en", "de"):
                        rows = [row for row in search["observations"] if row["role"] == role]
                        self.assertEqual([row["stage"] for row in rows], stages)
                        self.assertEqual(rows[1]["observation"]["selected_tab"], 3)
                        self.assertLess(rows[2]["observation"]["list_count"], rows[1]["observation"]["list_count"])
                        self.assertEqual(rows[3]["observation"]["settings_text"], "default")
                        self.assertEqual(rows[4]["observation"]["settings_text"], "x" * 160)
                        self.assertEqual(rows[4]["observation"]["list_count"], 0)
                        self.assertEqual(rows[6]["observation"]["settings_text"], "")
                        self.assertEqual(rows[6]["observation"]["research_text"],
                            "recipe-prod-research_gears-1" if role == "en" else "recipe-prod-research_mining_drill-1")
                    self.assertEqual((final["phase"], final["private_queries"], final["actual_joins"],
                        final["requested_native_resets"], final["actual_removed_events"],
                        final["actual_library_closed_events"]), ("delivered", 48, 5, 2, 1, 2))
                    self.assertTrue(final["imported_earnings"])
                    self.assertFalse(final["fixture_seeds_credit"])
                    self.assertTrue(result["readonly_load"])
                    self.assertTrue(result["readonly_report"])
                    self.assertFalse(result["native_input_evidence"])


    def test_517_f210_settings_observer_has_exact_metadata_and_full_input_lifecycle(self):
        metadata = {
            "input-517-settings-api": ("input-514-settings-api", "0.3.14"),
            "exports-517": ("exports-514", "0.4.8"),
        }
        for kind, (previous_kind, version) in metadata.items():
            with self.subTest(kind=kind):
                previous = json.loads((FIXTURE / f"info-{previous_kind}-f210.json").read_text())
                current = json.loads((FIXTURE / f"info-{kind}-f210.json").read_text())
                self.assertEqual(current, dict(previous, version=version,
                    dependencies=["base = 2.1.24", "~ more-infinite-research = " + MIR_517_F210]))
        stages = ["research", "settings-options-baseline", "settings-options-repair",
                  "settings-options-retained-default", "settings-options-no-match",
                  "restore-settings-options-empty", "restore-research"]
        result = self.run_case("f210", package_version=MIR_517_F210, input_observer_version="0.3.14",
            layout_width=1000, layout_columns=5, base_override="2.1.24")
        self.assertTrue(result["ok"], result["message"])
        self.assertTrue(result["storage_initialized"])
        final = result["final"]
        search = final["legacy_settings_search"]
        self.assertTrue(search["completed"])
        self.assertEqual(len(search["observations"]), 14)
        for role in ("en", "de"):
            rows = [row for row in search["observations"] if row["role"] == role]
            self.assertEqual([row["stage"] for row in rows], stages)
            self.assertEqual(rows[1]["observation"]["selected_tab"], 3)
            self.assertLess(rows[2]["observation"]["list_count"], rows[1]["observation"]["list_count"])
            self.assertEqual(rows[3]["observation"]["settings_text"], "default")
            self.assertEqual(rows[4]["observation"]["settings_text"], "x" * 160)
            self.assertEqual(rows[4]["observation"]["list_count"], 0)
            self.assertEqual(rows[6]["observation"]["settings_text"], "")
            self.assertEqual(rows[6]["observation"]["research_text"],
                "recipe-prod-research_gears-1" if role == "en" else "recipe-prod-research_mining_drill-1")
        self.assertEqual((final["phase"], final["private_queries"], final["actual_joins"],
            final["requested_native_resets"], final["actual_removed_events"],
            final["actual_library_closed_events"]), ("delivered", 48, 5, 2, 1, 2))
        self.assertTrue(final["imported_earnings"])
        self.assertFalse(final["fixture_seeds_credit"])
        self.assertTrue(result["readonly_load"])
        self.assertTrue(result["readonly_report"])
        self.assertFalse(result["native_input_evidence"])


    def test_517_f210_input_rejects_tuple_and_closure_before_state_write(self):
        for target, opponent, base, player, observer in (
            ("f210", "extra-mod", "2.1.24", MIR_517_F210, "0.3.14"),
            ("f210", "helperfree-missing-active-observer", "2.1.24", MIR_517_F210, "0.3.14"),
            ("f210", None, "2.1.23", MIR_517_F210, "0.3.14"),
            ("f210", None, "2.1.25", MIR_517_F210, "0.3.14"),
            ("f210", None, "2.1.24", SHARED.alias_for("5.0.16", "f210").distribution_version, "0.3.14"),
            ("f210", None, "2.1.24", SHARED.alias_for("5.0.18", "f210").distribution_version, "0.3.14"),
            ("f210", None, "2.1.24", MIR_517_F210, "0.3.13"),
            ("f210", None, "2.1.24", MIR_517_F210, "0.3.15"),
            ("f200", None, "2.1.24", MIR_517_F200, "0.3.14"),
            ("f200", None, "2.0.77", MIR_517_F200, "0.3.14"),
        ):
            with self.subTest(target=target, opponent=opponent, base=base, player=player, observer=observer):
                result = self.run_case(target, opponent, player, observer, base_override=base)
                self.assertFalse(result["ok"], result["message"])
                self.assertFalse(result["storage_initialized"], result["message"])
        for width, columns in ((1, 1), (440, 2), (620, 3), (960, 5)):
            with self.subTest(width=width, columns=columns):
                result = self.run_case("f210", package_version=MIR_517_F210,
                    input_observer_version="0.3.14", layout_width=width, layout_columns=columns,
                    base_override="2.1.24")
                self.assertTrue(result["ok"], result["message"])
            with self.subTest(width=width, wrong_columns=columns + 1):
                with self.assertRaisesRegex(Exception, "authored research filter grid is malformed"):
                    self.run_case("f210", package_version=MIR_517_F210,
                        input_observer_version="0.3.14", layout_width=width, layout_columns=columns + 1,
                        base_override="2.1.24")




    def test_533_settings_observer_keeps_the_exact_desktop_tuple(self):
        desktop = json.loads((FIXTURE / "info-input-533-desktop-f210.json").read_text())
        metadata = json.loads((FIXTURE / "info-input-533-settings-api-f210.json").read_text())
        self.assertEqual(metadata, dict(desktop, version="0.3.18"))
        player = SHARED.alias_for("5.0.33", "f210").distribution_version
        result = self.run_case("f210", package_version=player, input_observer_version="0.3.18",
                               layout_width=700, layout_columns=3, base_override="2.1.24")
        self.assertTrue(result["ok"], result["message"])
        search = result["final"]["legacy_settings_search"]
        self.assertTrue(search["completed"])
        self.assertEqual(len(search["observations"]), 14)
        for wrong_base, wrong_player in (("2.1.25", player), ("2.1.24", "5.0.21032")):
            with self.subTest(base=wrong_base, player=wrong_player):
                rejected = self.run_case("f210", package_version=wrong_player,
                                         input_observer_version="0.3.18", base_override=wrong_base)
                self.assertFalse(rejected["ok"], rejected["message"])
                self.assertFalse(rejected["storage_initialized"], rejected["message"])

    def test_533_input_observer_keeps_the_full_lifecycle_for_exact_candidate_tuples(self):
        for target, base, wrong_base, observer, profile in (
            ("f200", "2.0.77", "2.0.78", "0.3.15", "f200"),
            ("f210", "2.1.25", "2.1.24", "0.3.15", "f210"),
            ("f210", "2.1.24", "2.1.25", "0.3.16", "desktop-f210"),
        ):
            current = SHARED.alias_for("5.0.33", target).distribution_version
            prior = SHARED.alias_for("5.0.32", target).distribution_version
            with self.subTest(target=target, observer=observer):
                metadata = json.loads((FIXTURE / f"info-input-533-{profile}.json").read_text())
                self.assertEqual(metadata["version"], observer)
                self.assertEqual(metadata["factorio_version"], base.rsplit(".", 1)[0])
                self.assertEqual(metadata["dependencies"], [f"base = {base}", f"~ more-infinite-research = {current}"])
                result = self.run_case(target, package_version=current, input_observer_version=observer,
                    layout_width=700, layout_columns=3, base_override=base)
                self.assertTrue(result["ok"], result["message"])
                final = result["final"]
                self.assertEqual((final["phase"], final["private_queries"], final["actual_joins"],
                    final["requested_native_resets"], final["actual_removed_events"],
                    final["actual_library_closed_events"]), ("delivered", 48, 5, 2, 1, 2))
                self.assertTrue(final["imported_earnings"])
                self.assertFalse(result["native_input_evidence"])
            for engine, package, opponent in ((wrong_base, current, None), (base, prior, None),
                                               (base, current, "extra-mod"),
                                               (base, current, "helperfree-missing-active-observer")):
                with self.subTest(target=target, engine=engine, package=package, observer=observer, opponent=opponent):
                    result = self.run_case(target, opponent, package, observer, base_override=engine)
                    self.assertFalse(result["ok"], result["message"])
                    self.assertFalse(result["storage_initialized"], result["message"])


class LibrarySupportExportObserverControls(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().support_path = (FIXTURE / "support-exports.lua").as_posix()
        self.lua.globals().fingerprint = lambda value: json.dumps(plain(value), sort_keys=True)
        self.lua.execute(r'''
          function run_export_observer(target,opponent,qualified,layout,override_base,override_mir,override_observer,initial_only)
            local key="mir5_library_native_input"
            local base=override_base or (target=="f200"and"2.0.77"or"2.1.23")
            local mir=override_mir or (target=="f200"and(qualified and(qualified=="510" and "5.0.20010" or (qualified=="508" and "5.0.20008" or "5.0.20007"))or"5.0.20000")or(qualified and(qualified=="510" and "5.0.21010" or (qualified=="508" and "5.0.21008" or "5.0.21007"))or"5.0.21000"))
            if qualified=="511" and not override_mir then mir=target=="f200" and "5.0.20011" or "5.0.21011" end
            if qualified=="512" and not override_mir then mir=target=="f200" and "5.0.20012" or "5.0.21012" end
            if qualified=="513" and not override_mir then mir=target=="f200" and "5.0.20013" or "5.0.21013" end
            if qualified=="514" and not override_mir then mir=target=="f200" and "5.0.20014" or "5.0.21014" end
            if qualified=="517" and not override_mir then mir="5.0.21017" end
            local original="mir-fixture-mir5-migration-origin-f200-110-source"
            local fixture=target=="f200"and"0.3.0"or"0.4.0"
            local callbacks,interfaces,store,players,decoded={},{},{},{},{}
            local native,logs,saves,write_calls=1,0,0,0
            local env={storage=store,settings={startup={disabled={value=false},zero={value=0},normal={value=15}}}}
            env._G=env;setmetatable(env,{__index=_G})
            local game={players={},connected_players={},forces={player={}},tick=0}
            env.game=game
            function game.get_player(index)assert(index~=nil);return players[index]end
            function game.server_save(name)assert(name=="mir5-library-support-exports-restart"or name=="mir5-native-complete");saves=saves+1 end
            local function node(parent,spec,mod)
              local value={valid=true,type=spec.type,name=spec.name,parent=parent,tags=spec.tags or{},children={},style={},
                location={x=140,y=16},text=spec.text,read_only=spec.read_only}
              if parent then parent[spec.name]=value;parent.children[#parent.children+1]=value end
              function value.get_mod()return mod end
              function value.add(s)return node(value,s,mod)end
              function value.destroy()
                value.valid=false
                for _,child in ipairs(value.children)do if child.valid then child.destroy()end end
                if parent and parent[value.name]==value then parent[value.name]=nil end
              end
              return value
            end
            local function player(index,locale)
              local p={index=index,locale=locale,name=locale=="en"and"MIR5English"or"MIR5Deutsch",valid=true,connected=true,force=game.forces.player,
                display_scale=1,display_resolution={width=1280,height=720},gui={screen=node(nil,{type="screen",name="screen"},"fixture")}}
              players[index]=p;return p
            end
            local function browser(index,options)
              local p=players[index];local root=p.gui.screen.mir_research_browser
              if not root then
                root=node(p.gui.screen,{type="frame",name="mir_research_browser",tags={["more-infinite-research.library-root.v1"]=true}},"more-infinite-research")
                local tabs=node(root,{type="tabbed-pane",name="mir_library_tabs"},"more-infinite-research")
                local settings=node(tabs,{type="flow",name="mir_library_settings_content"},"more-infinite-research")
                local toolbar=node(settings,{type="flow",name="mir_library_settings_toolbar"},"more-infinite-research")
                for _,name in ipairs({"settings","compact"})do node(toolbar,{type="button",name="mir_library_export_"..name},"more-infinite-research")end
                local help=node(tabs,{type="flow",name="mir_library_help_content"},"more-infinite-research")
                if layout then
                  local panes=node(help,{type="flow",name="mir_library_help_panes"},layout=="foreign-panes"and"fixture"or"more-infinite-research")
                  if layout~="missing-panel"then
                    local panel=node(panes,{type="flow",name="mir_library_report_panel"},layout=="foreign-panel"and"fixture"or"more-infinite-research")
                    if layout=="wrong-parent"then panel.parent=help end
                    node(panel,{type="text-box",name="mir_library_report_preview"},"more-infinite-research")
                    if layout~="flat-decoy"then node(panel,{type="button",name="mir_library_export_diagnostics"},"more-infinite-research")end
                  end
                  -- A matching flat control must not bypass malformed/new panes.
                  if layout~="authored"then node(help,{type="button",name="mir_library_export_diagnostics"},"more-infinite-research")end
                else
                  node(help,{type="button",name="mir_library_export_diagnostics"},"more-infinite-research")
                end
              end
              root.mir_library_tabs.selected_tab_index=options.tab=="help"and 4 or 3
              return true
            end
            env.helpers={table_to_json=function()return"host-only projection"end,decode_string=function(x)return x end,
              json_to_table=function(x)return decoded[x]end,write_file=function()write_calls=write_calls+1;error("observer must not write export files")end}
            env.remote={add_interface=function(n,m)interfaces[n]=m end,call=function(n,method,...)
              if n=="more-infinite-research-browser"then return browser(...)end
              assert(n=="more-infinite-research-settings"and method=="validate_string")
              return{valid=opponent~="invalid-profile",recognized=2,invalid=0,unknown=0}
            end}
            env.log=function()logs=logs+1 end
            env.defines={events={on_player_joined_game=1,on_gui_click=2,on_console_command=3,on_tick=4}}
            env.script={active_mods={base=base,["more-infinite-research"]=mir,[original]=fixture,
              ["mir-fixture-mir5-active-mods-observer"]="0.1.0",["mir-fixture-mir5-library-native-input"]=override_observer or (qualified and(qualified=="510" and "0.4.3" or (qualified=="508" and "0.4.2" or "0.4.1"))or"0.4.0")},
              on_init=function(f)callbacks.init=f end,on_load=function(f)callbacks.load=f end,
              on_event=function(id,f)callbacks[id]=f end}
            if opponent=="extra-mod" then env.script.active_mods.extra="1.0.0" end
            if opponent=="missing-active-observer" then env.script.active_mods["mir-fixture-mir5-active-mods-observer"]=nil end
            if qualified then env.script.active_mods[original]=nil end
            if qualified=="511" and not override_observer then env.script.active_mods["mir-fixture-mir5-library-native-input"]="0.4.4" end
            if qualified=="512" and not override_observer then env.script.active_mods["mir-fixture-mir5-library-native-input"]="0.4.5" end
            if qualified=="513" and not override_observer then env.script.active_mods["mir-fixture-mir5-library-native-input"]="0.4.6" end
            if qualified=="514" and not override_observer then env.script.active_mods["mir-fixture-mir5-library-native-input"]="0.4.7" end
            if qualified=="517" and not override_observer then env.script.active_mods["mir-fixture-mir5-library-native-input"]="0.4.8" end
            local context={key=key,interface="mir5-library-native-input",historical_fixture=original,qualified_input=qualified==true or qualified=="508" or qualified=="510" or qualified=="511" or qualified=="512" or qualified=="513" or qualified=="514" or qualified=="517",current_508=qualified=="508" or qualified=="510" or qualified=="511" or qualified=="512" or qualified=="513" or qualified=="514" or qualified=="517",current_510=qualified=="510",current_511=qualified=="511",current_512=qualified=="512",current_513=qualified=="513",current_514=qualified=="514",current_517=qualified=="517",
              world=function()return{serial=native}end,
              assert_world=function()assert(store[key].native.serial==native,"protected native state changed")end,
              imported=function()assert(native==1,"actual imported credit changed")end}
            local function register()
              assert(loadfile(support_path,"t",env))().register(context)
              return interfaces[context.interface]
            end
            local api=register();local initialized,init_error=pcall(callbacks.init)
            if initial_only then return initialized,store[key]~=nil,tostring(init_error) end
            assert(initialized,init_error)
            if qualified then
              assert(store[key].native==nil and not pcall(api.report),"early support baseline was admitted")
              callbacks[4]({tick=1});assert(callbacks[4]==nil,"support baseline kept its tick handler")
            end
            assert(api.report().phase=="ready" and api.report().original_preservation_fixture_required~=(qualified==true or qualified=="508" or qualified=="510" or qualified=="511" or qualified=="512" or qualified=="513" or qualified=="514" or qualified=="517"))
            local en,de=player(0,"en"),player(2,"de")
            game.players,game.connected_players={[0]=en,[2]=de},{en,de}
            local function joined(index)
              local p=players[index]
              if p==de and (opponent=="pending-locale"or opponent=="locale-never-ready")then p.locale="en"end
              if p==de and opponent=="unexpected-client-name"then p.name="UnexpectedDeutsch"end
              callbacks[1]({player_index=index})
              if p==de and opponent=="pending-locale"then
                assert(api.report().geometry.de.index==2 and api.report().geometry.de.locale=="en")
                p.locale="de"
              end
            end
            if opponent=="reverse-role-order"then
              joined(2);joined(0)
            else joined(0);joined(2)end
            if opponent=="duplicate-initial-join"then joined(0)end
            local sequence={"en-full","en-compact","en-diagnostics","de-full","de-compact","de-diagnostics",
              "en-foreign","en-full-before-failure","en-settings-failure","en-diagnostics-before-failure",
              "en-diagnostics-failure","de-rejoin-full","en-restart-full"}
            for index,action in ipairs(sequence)do
              if action=="en-foreign"then en.gui.screen.mir_research_browser.destroy()end -- Host simulation of a separately required actual key.
              if index==1 and opponent=="early-server-commands"then
                callbacks[3]({command="mir-settings-export"});callbacks[3]({command="mir-diagnostics-export"})
              end
              if index==5 and opponent=="early-rejoin"then joined(2)end
              if action=="de-rejoin-full"and opponent~="missing-rejoin"and opponent~="duplicate-initial-join"and opponent~="early-rejoin"then
                joined(opponent=="wrong-role-rejoin"and 0 or 2)
                if opponent=="duplicate-rejoin"then joined(2)end
              end
              if action=="en-restart-full"then
                if opponent~="early-server-commands"then
                  callbacks[3]({command="mir-settings-export",player_index=opponent=="zero-server-index"and 0 or nil})
                  callbacks[3]({command=opponent=="duplicate-settings-command"and"mir-settings-export"or"mir-diagnostics-export"})
                end
                api.checkpoint()
                if opponent=="missing-restart"then store[key].phase="ready"else
                  api=register();local saved=env.game;env.game=setmetatable({},{__index=function()error("on_load game access")end})
                  local before=fingerprint(store);callbacks.load();assert(fingerprint(store)==before);env.game=saved
                  if opponent=="post-load-server-command"then callbacks[3]({command="mir-settings-export"})end
                  if opponent=="reverse-role-order"then
                    joined(2);joined(0)
                  else
                    joined(0)
                    if opponent~="duplicate-rejoin"then joined(opponent=="duplicate-restart-role"and 0 or 2)end
                  end
                end
              end
              api.prepare(action)
              local p=action:sub(1,2)=="en"and en or de
              local root=p.gui.screen.mir_research_browser
              local button,content,kind
              if action=="en-foreign"then button=p.gui.screen.mir_export_foreign.mir_library_export_settings
              else
                local help=action:find("diagnostics",1,true)~=nil
                content=root.mir_library_tabs[help and"mir_library_help_content"or"mir_library_settings_content"]
                if help and layout then content=content.mir_library_help_panes.mir_library_report_panel end
                kind=help and"diagnostics"or(action:find("compact",1,true)and"compact"or"full")
                button=(help and content or content.mir_library_settings_toolbar)["mir_library_export_"..(kind=="full"and"settings"or kind)]
                local old=content.mir_library_export_profile
                if old and opponent~="stale-preview"then old.destroy()end
                if action~="en-settings-failure"and action~="en-diagnostics-failure"then
                  local token=p.locale.."-"..index
                  local values=kind=="compact"and{}or{disabled=false,zero=0,normal=15}
                  if opponent=="false-zero"then values.zero=false end
                  decoded[token]={metadata={exported_by=opponent=="wrong-user"and"other"or p.name,mir_version=mir},settings=values}
                  node(content,{type="text-box",name="mir_library_export_profile",text="MIRSET1:"..token,read_only=opponent~="editable"},"more-infinite-research")
                end
              end
              if opponent=="native-mutation"then native=2 end
              if opponent=="setting-mutation"then env.settings.startup.zero.value=1 end
              if opponent~="missing-click"then callbacks[2]({element=button,player_index=opponent=="wrong-player"and 3 or p.index})end
              if opponent=="duplicate-click"then callbacks[2]({element=button,player_index=p.index})end
              api.check(action)
            end
            local before=fingerprint(store);local result=api.report();local first_tick=result.tick
            game.tick=game.tick+1
            local second=api.report();assert(fingerprint(store)==before)
            assert(type(first_tick)=="number" and type(second.tick)=="number" and second.tick==first_tick+1)
            assert(result.phase=="completed"and result.actual_clicks==13 and result.actual_joins==5 and saves==2 and logs==13 and write_calls==0)
            assert(result.server_commands==2 and result.server_command_counts["mir-settings-export"]==1
              and result.server_command_counts["mir-diagnostics-export"]==1)
            assert(result.joins_by_phase.initial.en==1 and result.joins_by_phase.initial.de==1
              and result.joins_by_phase.rejoin.en==0 and result.joins_by_phase.rejoin.de==1
              and result.joins_by_phase.restart.en==1 and result.joins_by_phase.restart.de==1)
            if opponent=="report-clock" then return first_tick,second.tick end
            return result.actual_clicks,result.actual_joins,saves,write_calls
          end
        ''')

    def test_export_sequence_uses_real_event_observations_and_read_only_restart_contract(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                self.assertEqual(self.lua.globals().run_export_observer(target, ""), (13, 5, 2, 0))

    def test_current_support_keeps_the_full_protocol_and_negative_controls(self):
        for target in ("f200", "f210"):
            self.assertEqual(self.lua.globals().run_export_observer(target, "", True), (13, 5, 2, 0))
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                             "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation",
                             "missing-rejoin", "missing-restart", "duplicate-settings-command", "early-server-commands",
                             "post-load-server-command", "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin",
                             "duplicate-restart-role", "early-rejoin", "zero-server-index"):
                with self.subTest(target=target, opponent=opponent):
                    with self.assertRaises(Exception):
                        self.lua.globals().run_export_observer(target, opponent, True)

    def test_authored_debug_panes_preserve_export_protocol_and_earlier_flat_packages(self):
        for target in ("f200", "f210"):
            for qualified in (False, True):
                with self.subTest(target=target, qualified=qualified):
                    run = self.lua.globals().run_export_observer
                    self.assertEqual(run(target, "", qualified, "authored"), (13, 5, 2, 0))
                    self.assertEqual(run(target, "", qualified), (13, 5, 2, 0))
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                             "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation",
                             "missing-rejoin", "missing-restart"):
                with self.subTest(target=target, opponent=opponent):
                    with self.assertRaises(Exception):
                        self.lua.globals().run_export_observer(target, opponent, True, "authored")

    def test_authored_debug_export_rejects_foreign_or_malformed_parent_paths_and_flat_decoys(self):
        for target in ("f200", "f210"):
            for layout in ("foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                with self.subTest(target=target, layout=layout):
                    with self.assertRaisesRegex(Exception, "native diagnostics container differs"):
                        self.lua.globals().run_export_observer(target, "", True, layout)
            with self.assertRaisesRegex(Exception, "actual export button absent"):
                self.lua.globals().run_export_observer(target, "", True, "flat-decoy")

    def test_508_export_requires_nested_panel_and_exact_identity(self):
        for target, version in (("f200", "5.0.20008"), ("f210", "5.0.21008")):
            metadata = json.loads((FIXTURE / f"info-exports-508-{target}.json").read_text())
            self.assertEqual((metadata["version"], metadata["dependencies"][-1]), ("0.4.2", f"~ more-infinite-research = {version}"))
            run = self.lua.globals().run_export_observer
            self.assertEqual(run(target, "", "508", "authored"), (13, 5, 2, 0))
            for layout, message in ((None, "native diagnostics container differs"),
                                    ("flat-decoy", "actual export button absent"),
                                    ("foreign-panes", "native diagnostics container differs"),
                                    ("foreign-panel", "native diagnostics container differs"),
                                    ("missing-panel", "native diagnostics container differs"),
                                    ("wrong-parent", "native diagnostics container differs")):
                with self.subTest(target=target, layout=layout), self.assertRaisesRegex(Exception, message):
                    run(target, "", "508", layout)

    def test_510_export_retains_protocol_and_rejects_opposing_tuples(self):
        for target, base, version, other in (("f200", "2.0.77", "5.0.20010", "5.0.21010"),
                                              ("f210", "2.1.23", "5.0.21010", "5.0.20010")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-exports-510-{target}.json").read_text())
                previous = json.loads((FIXTURE / f"info-exports-508-{target}.json").read_text())
                self.assertEqual(metadata, dict(previous, version="0.4.3", dependencies=[f"base = {base}",
                                                f"~ more-infinite-research = {version}"]))
                run = self.lua.globals().run_export_observer
                self.assertEqual(run(target, "", "510", "authored"), (13, 5, 2, 0))
                for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                                 "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation",
                                 "missing-rejoin", "missing-restart", "duplicate-settings-command", "early-server-commands",
                                 "post-load-server-command", "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin",
                                 "duplicate-restart-role", "early-rejoin", "zero-server-index"):
                    with self.subTest(opponent=opponent), self.assertRaises(Exception):
                        run(target, opponent, "510", "authored")
                for layout in (None, "flat-decoy", "foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                    with self.subTest(layout=layout), self.assertRaises(Exception):
                        run(target, "", "510", layout)
                for wrong_base, wrong_mir, wrong_observer in ((base, version[:-2] + "08", "0.4.3"),
                                                               (base, other, "0.4.3"),
                                                               ("2.0.78", version, "0.4.3"),
                                                               (base, version, "0.4.2")):
                    with self.subTest(base=wrong_base, mir=wrong_mir, observer=wrong_observer), self.assertRaises(Exception):
                        run(target, "", "510", "authored", wrong_base, wrong_mir, wrong_observer)
                with self.assertRaises(Exception):
                    run(target, "", "508", "authored", base, version, "0.4.2")

    def test_511_export_retains_protocol_and_rejects_opposing_tuples(self):
        for target, base, version, other in (("f200", "2.0.77", "5.0.20011", "5.0.21011"),
                                              ("f210", "2.1.23", "5.0.21011", "5.0.20011")):
            with self.subTest(target=target):
                metadata = json.loads((FIXTURE / f"info-exports-511-{target}.json").read_text())
                previous = json.loads((FIXTURE / f"info-exports-510-{target}.json").read_text())
                self.assertEqual(metadata, dict(previous, version="0.4.4", dependencies=[f"base = {base}",
                                                f"~ more-infinite-research = {version}"]))
                run = self.lua.globals().run_export_observer
                self.assertEqual(run(target, "", "511", "authored"), (13, 5, 2, 0))
                for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                                 "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation",
                                 "missing-rejoin", "missing-restart", "duplicate-settings-command", "early-server-commands",
                                 "post-load-server-command", "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin",
                                 "duplicate-restart-role", "early-rejoin", "zero-server-index"):
                    with self.subTest(opponent=opponent), self.assertRaises(Exception):
                        run(target, opponent, "511", "authored")
                for layout in (None, "flat-decoy", "foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                    with self.subTest(layout=layout), self.assertRaises(Exception):
                        run(target, "", "511", layout)
                for wrong_base, wrong_mir, wrong_observer in ((base, version[:-2] + "10", "0.4.4"),
                                                               (base, other, "0.4.4"),
                                                               ("2.0.78", version, "0.4.4"),
                                                               (base, version, "0.4.3")):
                    with self.subTest(base=wrong_base, mir=wrong_mir, observer=wrong_observer), self.assertRaises(Exception):
                        run(target, "", "511", "authored", wrong_base, wrong_mir, wrong_observer)
                with self.assertRaises(Exception):
                    run(target, "", "510", "authored", base, version, "0.4.3")

    def test_512_export_retains_every_action_and_strict_tuple_lifecycle_and_value_guards(self):
        run = self.lua.globals().run_export_observer
        for target, base, player, other in (("f200", "2.0.77", "5.0.20012", "5.0.21012"),
                                           ("f210", "2.1.23", "5.0.21012", "5.0.20012")):
            with self.subTest(target=target):
                self.assertEqual(run(target, "", "512", "authored"), (13, 5, 2, 0))
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation", "missing-rejoin",
                "missing-restart", "duplicate-settings-command", "early-server-commands", "post-load-server-command",
                "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin", "duplicate-restart-role", "early-rejoin",
                "zero-server-index"):
                with self.subTest(target=target, opponent=opponent), self.assertRaises(Exception):
                    run(target, opponent, "512", "authored")
            for layout in (None, "flat-decoy", "foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                with self.subTest(target=target, layout=layout), self.assertRaises(Exception):
                    run(target, "", "512", layout)
            for wrong_base, wrong_player, wrong_observer in ((base, player[:-2] + "11", "0.4.5"),
                (base, player[:-2] + "13", "0.4.5"), (base, other, "0.4.5"), ("2.0.78", player, "0.4.5"),
                (base, player, "0.4.4"), (base, player, "0.4.6")):
                with self.subTest(target=target, base=wrong_base, player=wrong_player,
                    observer=wrong_observer), self.assertRaises(Exception):
                    run(target, "", "512", "authored", wrong_base, wrong_player, wrong_observer)

    def test_export_report_tick_is_monotonic_and_read_only(self):
        for target in ("f200", "f210"):
            for qualified in (False, True):
                with self.subTest(target=target, qualified=qualified):
                    self.assertEqual(self.lua.globals().run_export_observer(target, "report-clock", qualified), (0, 1))

    def test_initial_and_restart_roles_can_arrive_in_either_order(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                self.assertEqual(self.lua.globals().run_export_observer(target, "reverse-role-order"), (13, 5, 2, 0))

    def test_named_export_client_can_join_before_its_locale_is_ready(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                self.assertEqual(self.lua.globals().run_export_observer(target, "pending-locale"), (13, 5, 2, 0))

    def test_export_pair_requires_ready_locales_and_declared_names(self):
        for target in ("f200", "f210"):
            for opponent in ("locale-never-ready", "unexpected-client-name"):
                with self.subTest(target=target, opponent=opponent):
                    with self.assertRaises(Exception):
                        self.lua.globals().run_export_observer(target, opponent)

    def test_missing_clicks_wrong_player_values_mutation_and_missing_lifecycle_are_rejected(self):
        for target in ("f200", "f210"):
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                             "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation", "missing-rejoin", "missing-restart"):
                with self.subTest(target=target, opponent=opponent):
                    with self.assertRaises(Exception):
                        self.lua.globals().run_export_observer(target, opponent)

    def test_distinct_server_commands_and_exact_client_role_phases_are_required(self):
        for target in ("f200", "f210"):
            for opponent in ("duplicate-settings-command", "early-server-commands", "post-load-server-command",
                             "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin",
                             "duplicate-restart-role", "early-rejoin"):
                with self.subTest(target=target, opponent=opponent):
                    with self.assertRaises(Exception):
                        self.lua.globals().run_export_observer(target, opponent)

    def test_zero_player_index_cannot_impersonate_absent_server_event_origin(self):
        for target in ("f200", "f210"):
            with self.subTest(target=target):
                with self.assertRaises(Exception):
                    self.lua.globals().run_export_observer(target, "zero-server-index")

    def test_513_export_retains_every_action_and_strict_tuple_lifecycle_and_value_guards(self):
        run = self.lua.globals().run_export_observer
        for target, base, player, other in (("f200", "2.0.77", "5.0.20013", "5.0.21013"),
                                           ("f210", "2.1.23", "5.0.21013", "5.0.20013")):
            with self.subTest(target=target):
                self.assertEqual(run(target, "", "513", "authored"), (13, 5, 2, 0))
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation", "missing-rejoin",
                "missing-restart", "duplicate-settings-command", "early-server-commands", "post-load-server-command",
                "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin", "duplicate-restart-role", "early-rejoin",
                "zero-server-index"):
                with self.subTest(target=target, opponent=opponent), self.assertRaises(Exception):
                    run(target, opponent, "513", "authored")
            for layout in (None, "flat-decoy", "foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                with self.subTest(target=target, layout=layout), self.assertRaises(Exception):
                    run(target, "", "513", layout)
            for wrong_base, wrong_player, wrong_observer in ((base, player[:-2] + "12", "0.4.6"),
                (base, player[:-2] + "14", "0.4.6"), (base, other, "0.4.6"), ("2.0.78", player, "0.4.6"),
                (base, player, "0.4.5"), (base, player, "0.4.7")):
                with self.subTest(target=target, base=wrong_base, player=wrong_player,
                    observer=wrong_observer), self.assertRaises(Exception):
                    run(target, "", "513", "authored", wrong_base, wrong_player, wrong_observer)


    def test_514_export_retains_every_action_and_strict_tuple_lifecycle_and_value_guards(self):
        run = self.lua.globals().run_export_observer
        for target, base, player, other in (("f200", "2.0.77", "5.0.20014", "5.0.21014"),
                                           ("f210", "2.1.23", "5.0.21014", "5.0.20014")):
            with self.subTest(target=target):
                self.assertEqual(run(target, "", "514", "authored"), (13, 5, 2, 0))
            for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
                "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation", "missing-rejoin",
                "missing-restart", "duplicate-settings-command", "early-server-commands", "post-load-server-command",
                "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin", "duplicate-restart-role", "early-rejoin",
                "zero-server-index"):
                with self.subTest(target=target, opponent=opponent), self.assertRaises(Exception):
                    run(target, opponent, "514", "authored")
            for layout in (None, "flat-decoy", "foreign-panes", "foreign-panel", "missing-panel", "wrong-parent"):
                with self.subTest(target=target, layout=layout), self.assertRaises(Exception):
                    run(target, "", "514", layout)
            for wrong_base, wrong_player, wrong_observer in ((base, player[:-2] + "13", "0.4.7"),
                (base, player[:-2] + "15", "0.4.7"), (base, other, "0.4.7"), ("2.0.78" if target == "f200" else "2.1.24", player, "0.4.7"),
                (base, player, "0.4.6"), (base, player, "0.4.8")):
                with self.subTest(target=target, base=wrong_base, player=wrong_player,
                    observer=wrong_observer), self.assertRaises(Exception):
                    run(target, "", "514", "authored", wrong_base, wrong_player, wrong_observer)


    def test_517_f210_export_retains_full_protocol_and_rejects_tuple_before_state_write(self):
        run = self.lua.globals().run_export_observer
        self.assertEqual(run("f210", "", "517", "authored", "2.1.24"), (13, 5, 2, 0))
        for opponent in ("missing-click", "duplicate-click", "wrong-player", "invalid-profile", "false-zero",
            "wrong-user", "editable", "stale-preview", "native-mutation", "setting-mutation", "missing-rejoin",
            "missing-restart", "duplicate-settings-command", "early-server-commands", "post-load-server-command",
            "wrong-role-rejoin", "duplicate-initial-join", "duplicate-rejoin", "duplicate-restart-role", "early-rejoin",
            "zero-server-index"):
            with self.subTest(opponent=opponent), self.assertRaises(Exception):
                run("f210", opponent, "517", "authored", "2.1.24")
        for target, opponent, base, player, observer in (
            ("f210", "extra-mod", "2.1.24", MIR_517_F210, "0.4.8"),
            ("f210", "missing-active-observer", "2.1.24", MIR_517_F210, "0.4.8"),
            ("f210", "", "2.1.23", MIR_517_F210, "0.4.8"),
            ("f210", "", "2.1.25", MIR_517_F210, "0.4.8"),
            ("f210", "", "2.1.24", SHARED.alias_for("5.0.16", "f210").distribution_version, "0.4.8"),
            ("f210", "", "2.1.24", SHARED.alias_for("5.0.18", "f210").distribution_version, "0.4.8"),
            ("f210", "", "2.1.24", MIR_517_F210, "0.4.7"),
            ("f210", "", "2.1.24", MIR_517_F210, "0.4.9"),
            ("f200", "", "2.0.77", "5.0.20007", "0.4.8"),
        ):
            with self.subTest(target=target, opponent=opponent, base=base, player=player, observer=observer):
                initialized, state_written, message = run(target, opponent, "517", "authored", base,
                    player, observer, True)
                self.assertFalse(initialized, message)
                self.assertFalse(state_written, message)
                if base != "2.1.24":
                    self.assertIn("exact engine target differs", message)




if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    sys.exit(0 if result.wasSuccessful() else 1)
