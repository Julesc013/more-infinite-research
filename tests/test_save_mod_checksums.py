"""Independent controls for the supported Factorio save configurations."""

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from read_mod_settings_dat import decode
from read_save_mod_checksums import inspect_save, read_saved_startup, verify_save, verify_save_log
from build_worker_storage_preparation import build


HEADER = bytes.fromhex("020000004d000000") + b"\x00\x00\x08freeplay"
BASE = b"\x04base\x02\x00\x4d" + bytes.fromhex("869c0570")
MIR = b"\x16more-infinite-research\x04\x07\xff\x22\x4e" + bytes.fromhex("d58d411b")
FIXTURE = b"\x06editor\x00\x01\x00"
STOCK = b"\0\0\0\0"
EDITED = bytes.fromhex("61621eff")
SE = b"\x11space-exploration\x00\x07\x39" + bytes.fromhex("01020304")
WITNESS = {
    "base": {"version": "2.0.77", "data_checksum": 1879415942},
    "more-infinite-research": {"version": "4.7.20002", "data_checksum": 457280981},
    "editor": {"version": "0.1.0", "data_checksum": 0},
}
STARTUP_LOG = (
    b"   0.000 2026-11-30 15:52:27; Factorio 2.0.77 (build 84539, win64, steam, space-age)\n"
    b"   0.495 Loading mod settings more-infinite-research 4.7.20002 (settings.lua)\n"
    b"   0.501 Loading mod core 0.0.0 (data.lua)\n"
    b"   0.586 Loading mod base 2.0.77 (data.lua)\n"
    b"   0.986 Loading mod more-infinite-research 4.7.20002 (data.lua)\n"
    b"   1.137 Loading mod more-infinite-research 4.7.20002 (data-updates.lua)\n"
    b"   2.892 Checksum of base: 1879415942\n"
    b"   2.892 Checksum of more-infinite-research: 457280981\n"
    b"   2.892 Checksum of editor: 0\n"
)
PREPARATION_LOG_ROW = b"   2.917 Checksum of mir-worker-storage-preparation: 0\n"
SAVED_STARTUP = (
    b"\x05\x00\x02\0\0\0"
    b"\x00\x03cap\x05\x00\x01\0\0\0\x00\x05value\x06\x00" + struct.pack("<q", 10)
    + b"\x00\x05label\x05\x00\x01\0\0\0\x00\x05value\x03\0\0\0"
)


class SaveModChecksumControls(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "protected.zip"

    def write_map(self, data, second_chunk=False):
        with zipfile.ZipFile(self.path, "w") as archive:
            archive.writestr("protected/level.dat0", zlib.compress(data))
            if second_chunk:
                archive.writestr("another/level.dat0", zlib.compress(data))

    def test_py_coal_preparation_requires_exact_profile_and_restricts_formula(self):
        versions = {"base": "2.0.77", "more-infinite-research": "4.7.20002",
                    "pycoalprocessing": "3.0.44", "pycoalprocessinggraphics": "3.0.9",
                    "pypostprocessing": "3.0.42"}
        def proof(selection):
            return {"engine": "2.0.77", "save_sha256": "abc", "factorio_log_sha256": "def",
                    "mods": {name: {"version": version} for name, version in selection.items()}}
        quotes = self.path.with_name("quotes.json")
        quotes.write_text(json.dumps([{"force": 1, "id": "recipe-prod-research_low_density_structure-1",
                                       "level": 16, "terms": [128, 3600, "automation-science-pack", 1]}]))
        output = self.path.with_name("py-helper")
        with patch("build_worker_storage_preparation.verify_save_log", return_value=proof(versions)):
            result = build(self.path, None, output, factorio_log=self.path, recipe_work=quotes)
        with zipfile.ZipFile(result["archive"]) as package:
            root = "mir-worker-storage-preparation_0.1.0"
            info = json.loads(package.read(f"{root}/info.json"))
            self.assertIn("pycoalprocessing = 3.0.44", info["dependencies"])
            self.assertIn(b"recipe-prod-research_low_density_structure-1", package.read(f"{root}/data.lua"))
            self.assertIn(b'["pypostprocessing"] = "3.0.42"', package.read(f"{root}/profile.lua"))
        for change in ({"pycoalprocessing": "3.0.45"}, {"pycoalprocessinggraphics": "3.0.8"},
                       {"pypostprocessing": "3.0.41"}, {"space-exploration": "0.7.56"}):
            with self.subTest(change=change), patch("build_worker_storage_preparation.inspect_save", return_value=proof(versions | change)):
                with self.assertRaisesRegex(ValueError, "exact Py Coal"):
                    build(self.path, None, self.path.with_name("refused"), verify_at_startup=True)
        with patch("build_worker_storage_preparation.verify_save_log", return_value=proof(versions)):
            with self.assertRaisesRegex(ValueError, "previous-formula.*only for Space Exploration"):
                build(self.path, None, self.path.with_name("refused"), "675*1.5^(L-4)", factorio_log=self.path)

    def test_exact_roster_with_large_version_component(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK)
        result = verify_save(self.path, WITNESS)
        self.assertEqual(result["mods"], WITNESS)
        self.assertEqual(result["save_sha256"], sha256(self.path.read_bytes()).hexdigest())

    def test_list_saved_mods_without_startup_log(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK)
        original = self.path.read_bytes()
        command = [sys.executable, "-B", str(ROOT / "tools/read_save_mod_checksums.py"),
                   str(self.path), "--list-saved-mods"]
        result = subprocess.run(command, check=True, capture_output=True, timeout=15)
        self.assertEqual(json.loads(result.stdout), {
            "engine": "2.0.77",
            "evidence": "saved-mod-roster-only",
            "mods": WITNESS,
            "save_sha256": sha256(original).hexdigest(),
        })
        self.assertEqual(self.path.read_bytes(), original)

    def test_factorio_21_save_verifies_matching_roster_and_recovers_startup_settings(self):
        for patch, revision in ((23, 2), (24, 1), (25, 10), (26, 9)):
            with self.subTest(patch=patch):
                engine = f"2.1.{patch}"
                header = struct.pack("<4H", 2, 1, patch, revision) + HEADER[8:]
                base = b"\x04base" + bytes((2, 1, patch)) + bytes.fromhex("869c0570")
                self.write_map(header + b"\x03" + base + MIR + FIXTURE + STOCK + STOCK + SAVED_STARTUP)
                original = self.path.read_bytes()
                roster = WITNESS | {"base": {"version": engine, "data_checksum": 1879415942}}
                expected = {"engine": engine, "mods": roster, "save_sha256": sha256(original).hexdigest()}
                self.assertEqual(verify_save(self.path, roster), expected)
                self.assertEqual(inspect_save(self.path), expected | {"evidence": "saved-mod-roster-only"})

                log = self.path.with_name("startup.log")
                log.write_bytes(STARTUP_LOG.replace(b"2.0.77", engine.encode("ascii")))
                self.assertEqual(verify_save_log(self.path, log), expected | {
                    "factorio_log_sha256": sha256(log.read_bytes()).hexdigest(),
                })
                output = self.path.with_name(f"recovered-{patch}.dat")
                record = read_saved_startup(self.path, output)
                if patch == 23:
                    self.assertNotIn("settings_format", record)
                else:
                    self.assertEqual(record["settings_format"], "2.1.23")
                self.assertEqual(decode(output.read_bytes()), {
                    "engine": "2.1.23", "startup": {"cap": 10, "label": ""},
                })
                self.assertEqual(self.path.read_bytes(), original)

    def test_factorio_21_witness_must_match_patch_and_map_revision_must_be_known(self):
        base = b"\x04base\x02\x01\x18" + bytes.fromhex("869c0570")
        body = HEADER[8:] + b"\x03" + base + MIR + FIXTURE + STOCK
        self.write_map(struct.pack("<4H", 2, 1, 24, 1) + body)
        log = self.path.with_name("startup.log")
        log.write_bytes(STARTUP_LOG.replace(b"2.0.77", b"2.1.25"))
        with self.assertRaisesRegex(ValueError, "save requires Factorio 2.1.24 but witness used 2.1.25"):
            verify_save_log(self.path, log)

        output = self.path.with_name("recovered.dat")
        for patch, revision in ((23, 1), (24, 0), (26, 8), (26, 10)):
            with self.subTest(patch=patch, revision=revision):
                self.write_map(struct.pack("<4H", 2, 1, patch, revision) + body)
                with self.assertRaisesRegex(ValueError, "unsupported Factorio map version"):
                    read_saved_startup(self.path, output)
                self.assertFalse(output.exists())

    def test_factorio_21_witness_does_not_authorize_the_factorio_20_preparation_helper(self):
        header = struct.pack("<4H", 2, 1, 24, 1) + HEADER[8:]
        base = b"\x04base\x02\x01\x18" + bytes.fromhex("869c0570")
        self.write_map(header + b"\x03" + base + MIR + SE + STOCK)
        original = self.path.read_bytes()
        witness = self.path.with_name("witness.json")
        witness.write_text(json.dumps({
            "base": {"version": "2.1.24", "data_checksum": 1879415942},
            "more-infinite-research": WITNESS["more-infinite-research"],
            "space-exploration": {"version": "0.7.57", "data_checksum": 67305985},
        }), encoding="utf-8")
        output = self.path.with_name("preparation")
        with self.assertRaisesRegex(ValueError, "predecessor on Factorio 2.0.77"):
            build(self.path, witness, output)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse(output.exists())

    def test_bobtech_preparation_helper_builds_explicit_old_and_current_quote_phases(self):
        official = ("base", "elevated-rails", "quality", "space-age", "recycler")
        engine = "2.1.25"
        versions = dict.fromkeys(official, engine) | {
            "more-infinite-research": "5.0.21045", "bobtech": "2.1.0", "editor": "0.1.0"}
        original = b"protected-old-bobtech"
        self.path.write_bytes(original)

        def proof(selection):
            return {"engine": engine, "mods": {name: {"version": version, "data_checksum": index}
                    for index, (name, version) in enumerate(selection.items(), 1)},
                    "save_sha256": sha256(original).hexdigest(), "factorio_log_sha256": "1" * 64}

        root = "mir-worker-storage-preparation_0.1.0"
        with patch("build_worker_storage_preparation.inspect_save", return_value=proof(versions)):
            captured = build(self.path, None, self.path.with_name("bobtech-capture"), verify_at_startup=True)
        with zipfile.ZipFile(captured["archive"]) as package:
            self.assertNotIn(f"{root}/data.lua", package.namelist())
            self.assertIn(f"{root}/compatibility/bob_core_selection.lua", package.namelist())
            info = json.loads(package.read(f"{root}/info.json"))
            self.assertEqual("2.1", info["factorio_version"])
            self.assertIn("more-infinite-research >= 5.0.21045", info["dependencies"])
            self.assertIn("bobtech = 2.1.0", info["dependencies"])
        quote_path = self.path.with_name("q114-quotes.json")
        old = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack",
               "production-science-pack", "military-science-pack", "utility-science-pack",
               "space-science-pack", "agricultural-science-pack", "metallurgic-science-pack",
               "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack"]
        quote_path.write_text(json.dumps([{
            "force": 1, "id": "recipe-prod-research_science_pack_productivity-1", "level": 2,
            "terms": [16000, 7200] + [entry for pack in old for entry in (pack, 1)],
            "count": 2, "formula": "8000*2^(L-1)", "ignore_price": False, "multiplier": 1}]))
        rows = {}
        with patch("build_worker_storage_preparation.verify_save_log", return_value=proof(versions)) as verifier:
            for phase in ("old", "current"):
                built = build(self.path, None, self.path.with_name("bobtech-" + phase),
                              factorio_log=self.path, recipe_work=quote_path, q114_phase=phase)
                with zipfile.ZipFile(built["archive"]) as package:
                    version = "0.1.0" if phase == "old" else "0.1.1"
                    phase_root = f"mir-worker-storage-preparation_{version}"
                    self.assertEqual(f"{phase_root}.zip", Path(built["archive"]).name)
                    self.assertEqual(version, json.loads(package.read(f"{phase_root}/info.json"))["version"])
                    body = package.read(f"{phase_root}/data.lua").decode()
                    self.assertIn(f'q114_phase="{phase}",quotes=', body)
                    self.assertIn('== "f210"', body)
                    self.assertIn("count=2", body)
                    rows[phase] = body.replace(f'q114_phase="{phase}"', 'q114_phase="phase"')
                verifier.assert_called_with(self.path, self.path, with_preparation=True)
            self.assertEqual(rows["old"], rows["current"])
            quote_path.write_text("[]")
            for phase, version in (("old", "0.1.0"), ("current", "0.1.1")):
                built = build(self.path, None, self.path.with_name("bobtech-empty-" + phase),
                              factorio_log=self.path, recipe_work=quote_path, q114_phase=phase)
                with zipfile.ZipFile(built["archive"]) as package:
                    body = package.read(f"mir-worker-storage-preparation_{version}/data.lua").decode()
                    self.assertIn(f'q114_phase="{phase}",quotes={{}}', body)
            with self.assertRaisesRegex(ValueError, "explicit old/current"):
                build(self.path, None, self.path.with_name("refused"), factorio_log=self.path, recipe_work=quote_path)
            with self.assertRaisesRegex(ValueError, "requires the verified old quote"):
                build(self.path, None, self.path.with_name("refused"), factorio_log=self.path, q114_phase="old")
        for change in ({"more-infinite-research": "5.0.21046"}, {"bobtech": ""}, {"quality": "2.1.24"},
                       {"angelssmelting": "2.1.0"}, {"Krastorio2": "2.1.0"},
                       {"space-exploration": "0.7.0"}, {"Krastorio2-spaced-out": "2.0.0"},
                       {"pycoalprocessing": "3.0.0"}, dict.fromkeys(
                           ("boblibrary", "bobores", "bobplates", "bobelectronics"), "2.1.0")):
            with self.subTest(change=change), patch("build_worker_storage_preparation.verify_save_log",
                    return_value=proof(versions | change)):
                with self.assertRaisesRegex(ValueError, "exact MIR5 F210 predecessor"):
                    build(self.path, None, self.path.with_name("refused"), factorio_log=self.path,
                          recipe_work=quote_path, q114_phase="old")
        self.assertEqual(original, self.path.read_bytes())
        self.assertFalse(self.path.with_name("refused").exists())

    def test_fixed_credit_removal_preparation_builds_only_for_the_exact_f200_source(self):
        original = b"protected-fixed-credit-removal"
        self.path.write_bytes(original)
        versions = {
            "base": "2.0.77", "elevated-rails": "2.0.77", "quality": "2.0.77", "space-age": "2.0.77",
            "more-infinite-research": "5.1.20047", "editor": "0.1.0",
        }

        def proof(selection):
            return {"engine": "2.0.77", "save_sha256": sha256(original).hexdigest(),
                    "mods": {name: {"version": value, "data_checksum": index}
                             for index, (name, value) in enumerate(selection.items(), 1)}}

        output = self.path.with_name("fixed-credit-removal-helper")
        with patch("build_worker_storage_preparation.inspect_save", return_value=proof(versions)):
            result = build(self.path, None, output, verify_at_startup=True, fixed_credit_removal=True)
        root = "mir-worker-storage-preparation_0.1.2"
        with zipfile.ZipFile(result["archive"]) as package:
            info = json.loads(package.read(f"{root}/info.json"))
            self.assertEqual("2.0", info["factorio_version"])
            self.assertCountEqual(info["dependencies"], [
                "base = 2.0.77", "elevated-rails = 2.0.77", "quality = 2.0.77",
                "more-infinite-research >= 5.1.20047", "? space-age = 2.0.77",
            ])
            self.assertIn(f"{root}/research/native_credit_definitions.lua", package.namelist())
            self.assertEqual(b'log("[MIR fixed credit preparation] selected")\n', package.read(f"{root}/data.lua"))
            self.assertIn(b"prepare-fixed-removal", package.read(f"{root}/control.lua"))
            self.assertIn(b'["editor"] = "0.1.0"', package.read(f"{root}/profile.lua"))
        refused = self.path.with_name("fixed-credit-removal-refused")
        invalid = (
            versions | {"more-infinite-research": "5.0.21047"},
            versions | {"base": "2.0.76"},
            versions | {"space-exploration": "0.7.57"},
            versions | {"more-infinite-research": "5.65536.20047"},
            {name: value for name, value in versions.items() if name != "space-age"},
        )
        for selection in invalid:
            with self.subTest(selection=selection), patch("build_worker_storage_preparation.inspect_save",
                    return_value=proof(selection)):
                with self.assertRaisesRegex(ValueError, "exact MIR5 F200"):
                    build(self.path, None, refused, verify_at_startup=True, fixed_credit_removal=True)
        with self.assertRaisesRegex(ValueError, "cannot combine"):
            build(self.path, None, refused, "1.5^L", verify_at_startup=True, fixed_credit_removal=True)
        self.assertEqual(original, self.path.read_bytes())
        self.assertFalse(refused.exists())

    def test_factorio_21_preparation_builder_pins_the_official_space_age_predecessor(self):
        official = ("base", "elevated-rails", "quality", "space-age", "recycler")
        witness_path = self.path.with_name("witness.json")
        for patch, revision in ((23, 2), (24, 1), (25, 10), (26, 9)):
            with self.subTest(patch=patch):
                engine = f"2.1.{patch}"
                versions = dict.fromkeys(official, engine) | {
                    "more-infinite-research": "4.7.21003", "editor": "0.1.0",
                }

                def write_predecessor(versions):
                    rows = bytearray()
                    witness = {}
                    for index, (name, version) in enumerate(versions.items(), start=1):
                        rows.extend(bytes((len(name),)) + name.encode("ascii"))
                        for component in map(int, version.split(".")):
                            rows.extend(bytes((component,)) if component < 255 else b"\xff" + struct.pack("<H", component))
                        rows.extend(struct.pack("<I", index))
                        witness[name] = {"version": version, "data_checksum": index}
                    header = struct.pack("<4H", 2, 1, patch, revision) + HEADER[8:]
                    self.write_map(header + bytes((len(versions),)) + rows)
                    witness_path.write_text(json.dumps(witness), encoding="utf-8")

                write_predecessor(versions)
                original = self.path.read_bytes()
                output = self.path.with_name(f"prepared-{patch}")
                record = build(self.path, witness_path, output)
                self.assertEqual(record["original_save_sha256"], sha256(original).hexdigest())
                with zipfile.ZipFile(record["archive"]) as package:
                    root = "mir-worker-storage-preparation_0.1.0"
                    info = json.loads(package.read(f"{root}/info.json"))
                    self.assertEqual(info["factorio_version"], "2.1")
                    self.assertCountEqual(info["dependencies"], [
                        *(f"{name} >= {engine}" for name in official), "more-infinite-research >= 4.7.21003",
                    ])
                    profile = package.read(f"{root}/profile.lua")
                    self.assertIn(b'["editor"] = "0.1.0"', profile)
                    for name in official:
                        self.assertIn(f'["{name}"] = "{engine}"'.encode(), profile)
                    contract = "research/worker_storage_contract.lua"
                    self.assertEqual(package.read(f"{root}/{contract}"), (ROOT / "source" / contract).read_bytes())
                    self.assertNotIn(f"{root}/data.lua", package.namelist())
                self.assertEqual(self.path.read_bytes(), original)

                refused = self.path.with_name(f"refused-{patch}")
                with self.assertRaisesRegex(ValueError, "previous-formula.*only for Space Exploration"):
                    build(self.path, witness_path, refused, "675*1.5^(L-4)")
                for change in ({"quality": "2.1.24" if patch == 23 else "2.1.23"}, {"space-exploration": "0.7.57"}):
                    write_predecessor(versions | change)
                    with self.assertRaisesRegex(ValueError, "synchronized official Space Age mods"):
                        build(self.path, witness_path, refused)
                self.assertFalse(refused.exists())

    def test_saved_roster_refuses_ambiguous_or_incomplete_mod_table(self):
        for suffix, message in (
            (b"\x03" + BASE + MIR + FIXTURE + STOCK + b"\x01" + BASE, "ambiguous"),
            (b"\xff" + BASE, "row count"),
            (b"\x03" + BASE + MIR + FIXTURE + b"\0", "truncated"),
        ):
            with self.subTest(message=message):
                self.write_map(HEADER + suffix)
                with self.assertRaisesRegex(ValueError, message):
                    inspect_save(self.path)

    def test_write_saved_startup_keeps_original_and_existing_output(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK + STOCK + SAVED_STARTUP)
        original = self.path.read_bytes()
        output = self.path.with_name("recovered.dat")
        command = [sys.executable, "-B", str(ROOT / "tools/read_save_mod_checksums.py"),
                   str(self.path), "--write-saved-startup", str(output)]
        result = subprocess.run(command, check=True, capture_output=True, timeout=15)
        evidence = json.loads(result.stdout)
        content = output.read_bytes()
        self.assertEqual(decode(content), {"engine": "2.0.77", "startup": {"cap": 10, "label": ""}})
        self.assertEqual(evidence["evidence"], "saved-startup-settings-only")
        self.assertEqual(evidence["settings_sha256"], sha256(content).hexdigest())
        self.assertEqual(evidence["save_sha256"], sha256(original).hexdigest())
        with self.assertRaises(FileExistsError):
            read_saved_startup(self.path, output)
        self.assertEqual(output.read_bytes(), content)
        self.assertEqual(self.path.read_bytes(), original)

    def test_write_saved_startup_refuses_incomplete_settings(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK + STOCK + SAVED_STARTUP[:-1])
        output = self.path.with_name("recovered.dat")
        with self.assertRaisesRegex(ValueError, "truncated"):
            read_saved_startup(self.path, output)
        self.assertFalse(output.exists())

    def test_same_version_with_different_data_checksum_refuses(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + EDITED)
        with self.assertRaisesRegex(ValueError, "differs from witness for editor"):
            verify_save(self.path, WITNESS)
        altered = dict(WITNESS, editor={"version": "0.1.0", "data_checksum": 4280181345})
        self.assertEqual(verify_save(self.path, altered)["mods"], altered)

    def test_truncated_table_refuses(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + b"\0")
        with self.assertRaisesRegex(ValueError, "truncated"):
            verify_save(self.path, WITNESS)

    def test_different_engine_refuses(self):
        self.write_map(b"\x03" + HEADER[1:] + b"\x03" + BASE + MIR + FIXTURE + STOCK)
        with self.assertRaisesRegex(ValueError, "map version"):
            verify_save(self.path, WITNESS)

    def test_multiple_root_chunks_refuse(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK, second_chunk=True)
        with self.assertRaisesRegex(ValueError, "one root"):
            verify_save(self.path, WITNESS)

    def test_log_matches_saved_checksums_before_and_after_enabling_preparation(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK)
        log = self.path.with_name("factorio-current.log")
        log.write_bytes(STARTUP_LOG)
        result = verify_save_log(self.path, log)
        self.assertEqual(result["mods"], WITNESS)
        self.assertEqual(result["factorio_log_sha256"], sha256(STARTUP_LOG).hexdigest())
        with self.assertRaisesRegex(ValueError, "preparation mode"):
            verify_save_log(self.path, log, with_preparation=True)
        log.write_bytes(STARTUP_LOG + PREPARATION_LOG_ROW)
        with self.assertRaisesRegex(ValueError, "different row count"):
            verify_save_log(self.path, log)
        self.assertEqual(verify_save_log(self.path, log, with_preparation=True)["mods"], WITNESS)

    def test_log_rejects_changed_checksums_versions_and_incomplete_startup(self):
        self.write_map(HEADER + b"\x03" + BASE + MIR + FIXTURE + STOCK)
        log = self.path.with_name("factorio-current.log")
        cases = (
            (STARTUP_LOG.replace(b"Checksum of editor: 0", b"Checksum of editor: 4280181345"),
             "differs from witness for editor"),
            (STARTUP_LOG.replace(b"4.7.20002", b"4.7.20003"), "differs from witness for more-infinite-research"),
            (STARTUP_LOG.replace(b"4.7.20002 (settings.lua)", b"4.7.20003 (settings.lua)"),
             "conflicting loaded mod versions in log for more-infinite-research"),
            (STARTUP_LOG.replace(b"Checksum of editor: 0", b"Checksum of injected: 0"),
             "differs from witness for editor, injected"),
            (STARTUP_LOG.replace(b"   2.892 Checksum of base:",
                                 b"   1.141 Loading mod injected 1.0.0 (data.lua)\n"
                                 b"   2.892 Checksum of base:"),
             "unmatched loaded mod versions: injected"),
            (STARTUP_LOG.rpartition(b"   2.892")[0], "different row count"),
            (STARTUP_LOG.replace(b"Factorio 2.0.77", b"Factorio 2.0.78"),
             "save requires Factorio 2.0.77 but witness used 2.0.78"),
            (STARTUP_LOG + STARTUP_LOG, "one Factorio startup"),
            (STARTUP_LOG + b"   2.892 Checksum of editor: 0\n", "duplicate or invalid"),
        )
        for contents, message in cases:
            with self.subTest(message=message):
                log.write_bytes(contents)
                with self.assertRaisesRegex(ValueError, message):
                    verify_save_log(self.path, log)

    def test_archive_crc_cli_accepts_valid_and_refuses_corrupt_members(self):
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("package/info.json", b"original member bytes")
        valid = self.path.read_bytes()
        command = [sys.executable, "-B", str(ROOT / "tools/read_save_mod_checksums.py"),
                   str(self.path), "--verify-archive"]
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "evidence": "archive-zip-crc", "archive_sha256": sha256(valid).hexdigest()})
        self.path.write_bytes(valid.replace(b"original member bytes", b"original member byteX", 1))
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CRC check", result.stderr)
        self.path.write_bytes(b"not a ZIP")
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout.strip())

    def test_preparation_builder_checks_the_original_and_keeps_it_untouched(self):
        witness = dict(WITNESS)
        witness["space-exploration"] = {"version": "0.7.57", "data_checksum": 67305985}
        witness_path = self.path.with_name("witness.json")
        witness_path.write_text(json.dumps(witness), encoding="utf-8")
        output = self.path.parent / "prepared"
        self.write_map(HEADER + b"\x04" + BASE + MIR + FIXTURE + EDITED + SE)
        with self.assertRaisesRegex(ValueError, "differs from witness for editor"):
            build(self.path, witness_path, output)
        self.assertFalse(output.exists())

        self.write_map(HEADER + b"\x04" + BASE + MIR + FIXTURE + STOCK + SE)
        original = self.path.read_bytes()
        first = build(self.path, witness_path, output)
        second = build(self.path, witness_path, self.path.parent / "repeat")
        self.assertEqual(first["archive_sha256"], second["archive_sha256"])
        log = self.path.with_name("factorio-current.log")
        log.write_bytes(STARTUP_LOG + b"   2.892 Checksum of space-exploration: 67305985\n")
        from_log = build(self.path, None, self.path.parent / "from-log", factorio_log=log)
        self.assertEqual(first["archive_sha256"], from_log["archive_sha256"])
        self.assertEqual(from_log["factorio_log_sha256"], sha256(log.read_bytes()).hexdigest())
        staged = build(self.path, None, self.path.parent / "staged", verify_at_startup=True)
        self.assertEqual(staged["archive_sha256"], first["archive_sha256"])
        self.assertEqual(staged["evidence"], "pending-live-startup")
        self.assertNotIn("factorio_log_sha256", staged)
        with self.assertRaisesRegex(ValueError, "verified predecessor"):
            build(self.path, None, self.path.parent / "unverified-price", "1350", verify_at_startup=True)
        self.assertEqual(first["original_save_sha256"], sha256(original).hexdigest())
        with zipfile.ZipFile(first["archive"]) as package:
            root = "mir-worker-storage-preparation_0.1.0"
            self.assertIn(b'["space-exploration"] = "0.7.57"', package.read(f"{root}/profile.lua"))
            self.assertEqual(package.read(f"{root}/LICENSE"), (ROOT / "source/LICENSE").read_bytes())
            self.assertEqual(package.read(f"{root}/control.lua"),
                             (ROOT / "tools/worker_storage_preparation.lua").read_text(encoding="utf-8").encode())
            self.assertEqual(package.read(f"{root}/research/worker_storage_checkpoint.lua"),
                             (ROOT / "source/research/worker_storage_checkpoint.lua").read_bytes())
            self.assertEqual(package.read(f"{root}/research/native_research_queue.lua"),
                             (ROOT / "source/research/native_research_queue.lua").read_bytes())
            self.assertEqual(package.read(f"{root}/research/native_credit_contracts.lua"),
                             (ROOT / "source/research/native_credit_contracts.lua").read_bytes())
            self.assertNotIn(f"{root}/data.lua", package.namelist())
        priced = build(self.path, witness_path, self.path.parent / "priced", "1350*1.5^(L-4)")
        with zipfile.ZipFile(priced["archive"]) as package:
            script = package.read(f"{root}/data.lua")
            self.assertIn(b'formula="1350*1.5^(L-4)"', script)
            self.assertIn(b'type="mod-data"', script)
            self.assertIn(b'require("research.worker_storage_checkpoint")', script)
            self.assertIn(b'checkpoint.decode_worker_version(mods["more-infinite-research"]) == "f200"', script)
        with self.assertRaisesRegex(ValueError, "formula"):
            build(self.path, witness_path, self.path.parent / "invalid", "113\n")
        with self.assertRaises(FileExistsError):
            build(self.path, witness_path, output)
        self.assertEqual(self.path.read_bytes(), original)

    def test_local_preparation_validates_before_capturing_and_cleans_staged_inputs(self):
        pwsh = shutil.which("pwsh")
        if not pwsh:
            self.skipTest("PowerShell 7 is unavailable")
        self.write_map(HEADER + b"\x03" + BASE + MIR + SE + STOCK + SAVED_STARTUP)
        original = self.path.read_bytes()
        root = self.path.parent
        ps_library = root / "tools/lib/validation"
        ps_library.mkdir(parents=True)
        for name in ("tools/read_save_mod_checksums.py", "tools/read_mod_settings_dat.py", "tools/write_mod_settings_dat.py",
                     "tools/build_worker_storage_preparation.py", "tools/worker_storage_preparation.lua", "source/LICENSE",
                     "source/compatibility/bob_core_selection.lua",
                     "source/research/worker_storage_checkpoint.lua", "source/research/worker_storage_contract.lua",
                     "source/research/native_research_queue.lua", "source/research/native_credit_contracts.lua"):
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        bad_log = STARTUP_LOG.replace(b"Checksum of editor: 0", b"Checksum of space-exploration: 67305986")
        (root / "wrong-checksum.log").write_bytes(bad_log + PREPARATION_LOG_ROW + b"   3.000 Starting RCON interface\n")
        (root / "matching-checksum.log").write_bytes(
            (root / "wrong-checksum.log").read_bytes().replace(b"67305986", b"67305985"))
        helper = b"mir-worker-storage-preparation"
        helper_row = bytes((len(helper),)) + helper + b"\x00\x01\x00" + bytes(4)
        prepared_header = HEADER + b"\x04" + BASE + MIR + SE + helper_row + STOCK
        changed_startup = SAVED_STARTUP.replace(struct.pack("<q", 10), struct.pack("<q", 11), 1)
        for filename, startup in (("sample-prepared.zip", SAVED_STARTUP),
                                  ("changed-startup.zip", changed_startup)):
            with zipfile.ZipFile(root / filename, "w") as archive:
                archive.writestr("prepared/level.dat0", zlib.compress(prepared_header + startup))
                archive.writestr("prepared/script.dat", b"fixture script state")
        successor_mir = b"\x16more-infinite-research\x05\x00\xff\x41\x4e" + bytes.fromhex("d58d411b")
        successor_header = HEADER + b"\x04" + BASE + successor_mir + SE + helper_row + STOCK
        with zipfile.ZipFile(root / "sample-successor.zip", "w") as archive:
            archive.writestr("successor/level.dat0", zlib.compress(successor_header + SAVED_STARTUP))
            archive.writestr("successor/script.dat", b"fixture script state")
        candidate = root / "more-infinite-research_5.0.20033.zip"
        with zipfile.ZipFile(candidate, "w") as archive:
            archive.writestr("more-infinite-research_5.0.20033/info.json", json.dumps({
                "name": "more-infinite-research", "version": "5.0.20033", "factorio_version": "2.0"}))
        candidate_hash = sha256(candidate.read_bytes()).hexdigest()
        (root / "successor.log").write_bytes(
            (root / "matching-checksum.log").read_bytes().replace(b"4.7.20002", b"5.0.20033")
            + b"   3.001 Hosting game at IP ADDR:({127.0.0.1:12345})\n")
        # Use local fixture archives and replace only their size/hash pins in
        # a temporary copy of the command. Production never accepts test pins.
        se_tool_text = (ROOT / "tools/Invoke-MIRLegacyPreparation.ps1").read_text(encoding="utf-8")
        se_archives = {}
        for patch in (51, 59, 62):
            version = f"5.0.200{patch}"
            name = f"more-infinite-research_{version}"
            package = root / f"{name}.zip"
            with zipfile.ZipFile(package, "w") as archive:
                archive.writestr(f"{name}/info.json", json.dumps({
                    "name": "more-infinite-research", "version": version, "factorio_version": "2.0"}))
            digest = sha256(package.read_bytes()).hexdigest().upper()
            se_archives[patch] = (package, digest)
            if patch != 62:
                pattern = rf"(Version='{version}';Tag='v5\.0\.{patch}';)Bytes=\d+;Sha256='[A-F0-9]{{64}}'"
                se_tool_text, count = re.subn(pattern, rf"\g<1>Bytes={package.stat().st_size};Sha256='{digest}'", se_tool_text)
                self.assertEqual(count, 1)
            mir_row = successor_mir.replace(struct.pack("<H", 20033), struct.pack("<H", 20000 + patch))
            with zipfile.ZipFile(root / f"se-{version}.zip", "w") as archive:
                archive.writestr("successor/level.dat0", zlib.compress(
                    HEADER + b"\x04" + BASE + mir_row + SE + helper_row + STOCK + SAVED_STARTUP))
                archive.writestr("successor/script.dat", version)
            (root / f"se-{version}.log").write_bytes(
                (root / "successor.log").read_bytes().replace(b"5.0.20033", version.encode("ascii")))
        se_tool = root / "tools/Invoke-MIRLegacyPreparation.ps1"
        se_tool.write_text(se_tool_text, encoding="utf-8")
        # Independent F210 predecessor and both distinct native successor
        # rosters. The child double supplies files/logs, not candidate logic.
        q_versions = dict.fromkeys(("base", "elevated-rails", "quality", "space-age", "recycler"), "2.1.23") | {
            "more-infinite-research": "5.0.21045", "bobtech": "2.1.0", "editor": "0.1.0"}
        q_witness = {name: (version, index) for index, (name, version) in enumerate(q_versions.items(), 1)}
        q_capture = q_witness | {"mir-worker-storage-preparation": ("0.1.0", 0)}
        q_old = q_capture | {"more-infinite-research": ("5.0.21046", 81), "mir-worker-storage-preparation": ("0.1.0", 13)}
        q_current = q_old | {"mir-worker-storage-preparation": ("0.1.1", 14)}

        def write_q_save(filename, witness):
            rows = bytearray()
            for name, (version, checksum) in witness.items():
                rows.extend(bytes((len(name),)) + name.encode("ascii"))
                for number in map(int, version.split(".")):
                    rows.extend(bytes((number,)) if number < 255 else b"\xff" + struct.pack("<H", number))
                rows.extend(struct.pack("<I", checksum))
            header = struct.pack("<4H", 2, 1, 23, 2) + HEADER[8:]
            with zipfile.ZipFile(root / filename, "w") as archive:
                archive.writestr("q114/level.dat0", zlib.compress(header + bytes((len(witness),)) + rows + STOCK + SAVED_STARTUP))
                archive.writestr("q114/script.dat", filename.encode("ascii"))

        def write_q_log(filename, witness, marker="", script_only=False):
            lines = ["0.000 2026-12-05; Factorio 2.1.23 (build 1, linux64, headless, space-age)"]
            lines.extend(f"1.000 Loading mod {name} {version} (data.lua)" for name, (version, _) in witness.items()
                         if not (script_only and name == "mir-worker-storage-preparation"))
            lines.extend(f"2.000 Checksum of {name}: {checksum}" for name, (_, checksum) in witness.items())
            lines.extend([marker, "3.000 Starting RCON interface", "3.001 Hosting game at IP ADDR:({127.0.0.1:12345})"])
            (root / filename).write_text("\n".join(lines) + "\n", encoding="ascii")

        write_q_save("q114-protected.zip", q_witness)
        write_q_save("q114-captured.zip", q_capture)
        write_q_save("q114-old.zip", q_old)
        write_q_save("q114-current.zip", q_current)
        write_q_save("q114-wrong-roster.zip", q_current | {"mir-worker-storage-preparation": ("0.1.0", 14)})
        write_q_log("q114-capture.log", q_capture, script_only=True)
        write_q_log("q114-old.log", q_old, "[MIR BobTech preparation] Old-contract handoff verified and frozen.")
        write_q_log("q114-current.log", q_current, "[MIR BobTech preparation] Current-contract handoff verified.")
        write_q_log("q114-cold.log", q_current)
        q_candidate = root / "more-infinite-research_5.0.21046.zip"
        with zipfile.ZipFile(q_candidate, "w") as archive:
            archive.writestr("more-infinite-research_5.0.21046/info.json", json.dumps({
                "name": "more-infinite-research", "version": "5.0.21046", "factorio_version": "2.1"}))
        q_candidate_hash = sha256(q_candidate.read_bytes()).hexdigest()
        q_original = (root / "q114-protected.zip").read_bytes()
        q_packs = ["automation-science-pack", "logistic-science-pack", "chemical-science-pack", "production-science-pack",
                   "military-science-pack", "utility-science-pack", "space-science-pack", "agricultural-science-pack",
                   "metallurgic-science-pack", "electromagnetic-science-pack", "cryogenic-science-pack", "promethium-science-pack"]
        (root / "q114-quotes.json").write_text(json.dumps([{
            "force": 1, "id": "recipe-prod-research_science_pack_productivity-1", "level": 2,
            "terms": [16000, 7200] + [entry for pack in q_packs for entry in (pack, 1)],
            "count": 2, "formula": "8000*2^(L-1)", "ignore_price": False, "multiplier": 1}]), encoding="utf-8")
        prepared_bytes = (root / "sample-prepared.zip").read_bytes()
        (root / "corrupt-save.zip").write_bytes(prepared_bytes.replace(b"fixture script state", b"fixture script statu", 1))
        with zipfile.ZipFile(root / "missing-script.zip", "w") as archive:
            archive.writestr("prepared/level.dat0", zlib.compress(prepared_header + SAVED_STARTUP))
        (ps_library / "LoopbackRcon.ps1").write_text(r"""
function Invoke-MIRLoopbackRconCommands($Port,$Password,$Commands) {
    if($Commands.Count -ne 1 -or $Commands[0] -cnotin @('/mir-prepare-legacy-worker prepare','/save mir-prepared','/save mir-old-phase','/save mir-upgraded','/save mir-recovered')){
        throw 'unexpected preparation command'
    }
    if($env:MIR_TEST_RCON_LOG){
        Add-Content -LiteralPath $env:MIR_TEST_RCON_LOG -Value $Commands[0]
    }
}
""", encoding="utf-8")
        engine_root = root / "engine"
        engine = engine_root / "bin/x64/factorio"
        engine.parent.mkdir(parents=True)
        engine.touch()
        q_engine = engine.with_name("factorio21")
        q_engine.touch()
        (engine_root / "data").mkdir()
        (engine_root / "data/server-settings.example.json").write_text("{}", encoding="utf-8")
        (ps_library / "DirectLibraryStartupMeasurement.ps1").write_text(r"""
function Get-MIRImmutableInputSha256($Path) {
    $directory=Split-Path -Parent $Path
    if ((Split-Path -Leaf $directory) -ceq 'tampered-helper' -and
        (Split-Path -Leaf $Path) -like 'mir-worker-storage-preparation_0.1.0.zip*') {
        [IO.File]::WriteAllText($Path, 'corrupted staged copy')
    }
    if ((Split-Path -Leaf $directory) -ceq 'helper-race' -and
        (Split-Path -Leaf $Path) -like 'mir-worker-storage-preparation_0.1.0.zip.*.tmp') {
        [IO.File]::WriteAllText((Join-Path $directory 'mir-worker-storage-preparation_0.1.0.zip'),
            'archive owned by another caller')
    }
    (Get-FileHash -LiteralPath $Path).Hash
}
function Get-MIRDirectLibraryStartupEngineIdentity($FactorioBin,$EngineDataDirectory) {
    @{base_version=if((Split-Path -Leaf $FactorioBin) -ceq 'factorio21'){'2.1.23'}else{'2.0.77'}}
}
function New-MIRNativeProbeResourceContext($RepoRoot,$OutputRoot,[switch]$UseExactOutputRoot,
    $ExpectedPeakMemoryMiB,$MaxNewOutputMiB,$LibraryRoot,$LinuxStoragePlanPath,$LinuxStoragePlanSha256) {
    switch (Split-Path -Leaf $LibraryRoot) {
        'missing' { throw 'test memory refusal' }
        'memory' { throw 'test memory refusal' }
        'busy' {
            $script:testLibraryLease=[IO.File]::Open((Join-Path $LibraryRoot '.mir-library.lock'),
                'OpenOrCreate','ReadWrite','None')
        }
        'occupied' {
            [void][IO.Directory]::CreateDirectory($OutputRoot)
            Set-Content -LiteralPath (Join-Path $OutputRoot 'protected-copy.zip') -Value 'other owner'
        }
        'late-occupied' {
            [void][IO.Directory]::CreateDirectory($OutputRoot)
            [IO.File]::WriteAllText((Join-Path $OutputRoot 'server.json'), 'previous owner')
        }
    }
    @{root=$OutputRoot;policy=@{}}
}
function Get-MIRDirectLibraryStartupArchiveHashes($LibraryDirectory,$EngineDataDirectory,$BaseRows,$MirArchive) {
    if ((Split-Path -Leaf $LibraryDirectory) -ceq 'missing') {
        throw 'test required archive missing'
    }
    if((Split-Path -Leaf $LibraryDirectory) -like 'q114-*'){
        $leaf='more-infinite-research_5.0.21045.zip'
        return @{$leaf=(Get-FileHash -LiteralPath (Join-Path $LibraryDirectory $leaf)).Hash}
    }
    @{}
}
function Assert-MIRLibraryIdle {
    $selection=Split-Path -Leaf $library
    if ($selection -ceq 'active-engine' -or ($selection -ceq 'engine-started-during-staging' -and $null-ne$package)) {
        if (Test-Path -LiteralPath (Join-Path $library 'mir-worker-storage-preparation_0.1.0.zip')) {
            throw 'The running engine could see the temporary helper.'
        }
        throw '[mir-library-factorio-active] Wait for the existing client to exit.'
    }
}
function New-MIRDirectLibraryStartupConfig($Path,$EngineDataDirectory,$WriteDataDirectory) {}
function Start-MIRLibraryActivation($LibraryDirectory,$EngineDataDirectory,$ProfilePath,$ArchiveHashes,
    $SettingsMode,$SettingsPath,$SettingsSha256,$LibraryLock) {
    Assert-MIRLibraryIdle
    $control=Join-Path $LibraryDirectory 'mod-list.json'
    $before=if(Test-Path -LiteralPath $control){[IO.File]::ReadAllText($control)}else{$null}
    if((Split-Path -Leaf $LibraryDirectory) -like 'upgrade-*' -or (Split-Path -Leaf $LibraryDirectory) -like 'q114-*'){[IO.File]::WriteAllText($control,'active profile')}
    @{control=$control;before=$before}
}
function Add-MIRNativeProbeLibraryActivation($Context,$Activation) {}
function Assert-MIRLibraryLaunch($Activation,$FactorioBin,$Arguments,$WriteStoragePolicy) {}
function Write-MIRNativeProbeResult($Context,$Record) {}
function Complete-MIRLibraryActivation($Activation) {
    if($null-ne$Activation.before){[IO.File]::WriteAllText($Activation.control,$Activation.before)}
    Set-Content -LiteralPath (Join-Path $ctx.root 'library-restored.txt') -Value 'restored'
}
function Invoke-MIRNativeProbeFactorioProcess($Context,$FilePath,$Arguments,$TimeoutSeconds,$CompletionPredicate) {
    $phase=Split-Path -Leaf (Split-Path -Parent $Arguments[1])
    $case=Split-Path -Leaf $library
    if($case -like 'upgrade-se-*' -and $phase -cne 'prepare'){
        $directory=Join-Path $Context.root $phase
        $selection=Get-Content -Raw -LiteralPath (Join-Path $directory 'profile.json') | ConvertFrom-Json -AsHashtable
        $version=if($phase -clike 'recovery-*'){$phase.Substring(9)}elseif($case -ceq 'upgrade-se-old'){'5.0.20051'}else{'5.0.20062'}
        $expectedInput=if($phase -cin @('cold1','cold2')){"se-$version.zip"}else{
            switch($version){
                '5.0.20051'{'sample-prepared.zip'}
                '5.0.20059'{'se-5.0.20051.zip'}
                '5.0.20062'{'se-5.0.20059.zip'}
            }
        }
        $inputSave=$Arguments[[Array]::IndexOf($Arguments,'--start-server')+1]
        if((Get-FileHash -LiteralPath $inputSave).Hash -cne (Get-FileHash -LiteralPath (Join-Path $repo $expectedInput)).Hash){
            throw 'Incorrect historical handoff input'
        }
        $mirArchive="more-infinite-research_$version.zip"
        $helperArchive='mir-worker-storage-preparation_0.1.0.zip'
        if(($selection.mods | Where-Object name -CEQ 'more-infinite-research').version -cne $version -or
           ($selection.mods | Where-Object name -CEQ 'space-exploration').version -cne '0.7.57' -or
           ($selection.mods | Where-Object name -CEQ 'mir-worker-storage-preparation').version -cne '0.1.0' -or
           $selection.archive_sha256.Count -ne 2 -or
           $selection.archive_sha256[$mirArchive] -cne (Get-FileHash -LiteralPath (Join-Path $library $mirArchive)).Hash -or
           $selection.archive_sha256[$helperArchive] -cne (Get-FileHash -LiteralPath (Join-Path $library $helperArchive)).Hash){
            throw 'Incorrect historical handoff profile'
        }
        $logFile=Join-Path $directory 'factorio-current.log'
        [IO.File]::Copy((Join-Path $repo "se-$version.log"),$logFile,$false)
        if($phase -cin @('cold1','cold2')){
            if(-not (& $CompletionPredicate)){throw 'Recovery cold load was not observed'}
            return
        }
        if(& $CompletionPredicate){throw 'Recovery accepted before saving'}
        $saveName=if($phase -ceq 'upgrade'){'mir-upgraded'}else{'mir-recovered'}
        $save=Join-Path $directory "saves/$saveName.zip"
        [IO.File]::Copy((Join-Path $repo "se-$version.zip"),$save,$false)
        $target=(Join-Path (Split-Path -Parent $save) $saveName).Replace('\','/')
        Add-Content -LiteralPath $logFile -Value "   3.040 Info AppManager.cpp:416: Saving game as $target"
        if(& $CompletionPredicate){throw 'Recovery accepted before the save finished'}
        Add-Content -LiteralPath $logFile -Value '   3.050 Info AppManagerStates.cpp:2111: Saving finished'
        if(-not (& $CompletionPredicate)){throw 'Recovery save was not observed'}
        return
    }
    if($case -like 'q114-*'){
        $directory=Join-Path $Context.root $phase
        $selection=Get-Content -Raw -LiteralPath (Join-Path $directory 'profile.json') | ConvertFrom-Json -AsHashtable
        $helperVersion=if($phase -cin @('prepare','old-phase')){'0.1.0'}else{'0.1.1'}
        $mir=if($phase -ceq 'prepare'){'5.0.21045'}else{'5.0.21046'}
        $mirLeaf="more-infinite-research_$mir.zip"
        $helperLeaf="mir-worker-storage-preparation_$helperVersion.zip"
        if(($selection.mods | Where-Object name -CEQ 'more-infinite-research').version -cne $mir -or
           ($selection.mods | Where-Object name -CEQ 'mir-worker-storage-preparation').version -cne $helperVersion -or
           $selection.archive_sha256.Count -ne 2 -or
           $selection.archive_sha256[$mirLeaf] -cne (Get-FileHash -LiteralPath (Join-Path $library $mirLeaf)).Hash -or
           $selection.archive_sha256[$helperLeaf] -cne (Get-FileHash -LiteralPath (Join-Path $library $helperLeaf)).Hash){
            throw 'incorrect phase profile'
        }
        if($helperVersion -ceq '0.1.1' -and (Test-Path -LiteralPath (Join-Path $library 'mir-worker-storage-preparation_0.1.0.zip'))){
            throw 'old helper still installed during current phase'
        }
        $input= $Arguments[[Array]::IndexOf($Arguments,'--start-server')+1]
        $fixtureInput=switch($phase){
            'prepare'{'q114-protected.zip'}
            'old-phase'{'q114-captured.zip'}
            'upgrade'{'q114-old.zip'}
            default{'q114-current.zip'}
        }
        if((Get-FileHash -LiteralPath $input).Hash -cne (Get-FileHash -LiteralPath (Join-Path $repo $fixtureInput)).Hash){
            throw 'incorrect phase input'
        }
        $logFile=Join-Path $directory 'factorio-current.log'
        $fixtureLog=switch($phase){'prepare'{'q114-capture.log'} 'old-phase'{'q114-old.log'} 'upgrade'{'q114-current.log'} default{'q114-cold.log'}}
        [IO.File]::Copy((Join-Path $repo $fixtureLog),$logFile,$false)
        if(($phase -ceq 'old-phase' -and $case -ceq 'q114-missing-old-marker') -or
           ($phase -ceq 'upgrade' -and $case -ceq 'q114-missing-current-marker')){
            $text=[IO.File]::ReadAllText($logFile) -replace '(?m)^\[MIR BobTech preparation\].*\r?\n',''
            [IO.File]::WriteAllText($logFile,$text)
            if(& $CompletionPredicate){throw 'missing phase marker accepted'}
            throw 'test required phase marker missing'
        }
        if($phase -cin @('cold1','cold2')){
            if(-not (& $CompletionPredicate)){throw 'BobTech cold load not accepted'}
            if($phase -ceq 'cold2'){
                if($case -ceq 'q114-tampered-helper'){
                    [IO.File]::WriteAllText((Join-Path $library $helperLeaf),'changed helper')
                }
                if($case -ceq 'q114-changed-delivery'){
                    [IO.File]::WriteAllText((Join-Path $Context.root "successor-helper/$helperLeaf"),'changed delivered helper')
                }
            }
            return
        }
        if($phase -ceq 'prepare'){
            if(& $CompletionPredicate){throw 'BobTech capture ended before command'}
            $quoteDir=Join-Path $directory 'script-output'
            [void][IO.Directory]::CreateDirectory($quoteDir)
            $quote=if($case -ceq 'q114-empty'){'[]'}else{[IO.File]::ReadAllText((Join-Path $repo 'q114-quotes.json'))}
            Set-Content -LiteralPath (Join-Path $quoteDir 'mir-prepared-recipe-work.json') -Value $quote
            Add-Content -LiteralPath $logFile -Value 'BobTech science terms recorded.'
        }
        if(& $CompletionPredicate){throw 'BobTech phase ended before save'}
        $fixtureSave=switch($phase){'prepare'{'q114-captured.zip'} 'old-phase'{'q114-old.zip'} default{
            if($case -ceq 'q114-wrong-roster'){'q114-wrong-roster.zip'}else{'q114-current.zip'}
        }}
        $saveName=switch($phase){'prepare'{'mir-prepared'} 'old-phase'{'mir-old-phase'} default{'mir-upgraded'}}
        $save=Join-Path $directory "saves/$saveName.zip"
        [IO.File]::Copy((Join-Path $repo $fixtureSave),$save,$false)
        $target=(Join-Path (Split-Path -Parent $save) $saveName).Replace('\','/')
        Add-Content -LiteralPath $logFile -Value "   3.040 Info AppManager.cpp:416: Saving game as $target"
        if(& $CompletionPredicate){throw 'BobTech accepted incomplete save'}
        Add-Content -LiteralPath $logFile -Value '   3.050 Info AppManagerStates.cpp:2111: Saving finished'
        if(-not (& $CompletionPredicate)){throw 'BobTech phase save not accepted'}
        return
    }
    if($phase -cin @('upgrade','cold1','cold2')){
        $logFile=Join-Path $Context.root "$phase/factorio-current.log"
        [IO.File]::Copy((Join-Path $repo 'successor.log'),$logFile,$false)
        if($phase -ceq 'cold2' -and (Split-Path -Leaf $library) -ceq 'upgrade-no-host'){
            $text=[IO.File]::ReadAllText($logFile).Replace('Hosting game at IP ADDR:','not hosting:')
            [IO.File]::WriteAllText($logFile,$text)
            if(& $CompletionPredicate){throw 'RCON alone falsely accepted a cold load'}
            throw 'test no loaded game'
        }
        if($phase -ceq 'upgrade'){
            if((Split-Path -Leaf $library) -ceq 'upgrade-playable'){
                Add-Content -LiteralPath $logFile -Value '[MIR migration] incomplete historical research'
            }
            if(& $CompletionPredicate){throw 'Upgrade ended before saving'}
            $save=Join-Path $Context.root 'upgrade/saves/mir-upgraded.zip'
            [IO.File]::Copy((Join-Path $repo 'sample-successor.zip'),$save,$false)
            $target=(Join-Path (Split-Path -Parent $save) 'mir-upgraded').Replace('\','/')
            Add-Content -LiteralPath $logFile -Value "   3.040 Info AppManager.cpp:416: Saving game as $target`n   3.050 Info AppManagerStates.cpp:2111: Saving finished"
            if(-not (& $CompletionPredicate)){throw 'Upgrade save not accepted'}
        } else {
            if((Split-Path -Leaf $library) -ceq 'upgrade-bad-cold' -and $phase -ceq 'cold2'){
                Add-Content -LiteralPath $logFile -Value '   4.000 Checksum of base: 0'
            }
            if($phase -ceq 'cold2'){
                switch (Split-Path -Leaf $library) {
                    'upgrade-extra-mod' { Add-Content -LiteralPath $logFile -Value '   4.000 Checksum of extra: 123' }
                    'upgrade-wrong-version' {
                        $text=[IO.File]::ReadAllText($logFile).Replace('5.0.20033','5.0.20032')
                        [IO.File]::WriteAllText($logFile,$text)
                    }
                    'upgrade-wrong-engine' {
                        $text=[IO.File]::ReadAllText($logFile).Replace('Factorio 2.0.77','Factorio 2.0.78')
                        [IO.File]::WriteAllText($logFile,$text)
                    }
                    'upgrade-tampered-helper' {
                        [IO.File]::WriteAllText((Join-Path $library 'mir-worker-storage-preparation_0.1.0.zip'),'changed helper')
                    }
                }
            }
            if(-not (& $CompletionPredicate)){throw 'Cold load not accepted'}
            if($phase -ceq 'cold2' -and (Split-Path -Leaf $library) -ceq 'upgrade-playable-cold'){
                Add-Content -LiteralPath $logFile -Value '[MIR migration] incomplete historical research'
            }
        }
        return
    }
    if ((Get-FileHash -LiteralPath $working).Hash -cne $saveHash) { throw 'Missing protected working copy' }
    if ('--start-server' -cnotin $Arguments -or '--benchmark' -cin $Arguments) { throw 'Expected one live server launch' }
    $logFile=Join-Path $Context.root 'prepare/factorio-current.log'
    if((Split-Path -Leaf $library) -ceq 'checksum'){
        [IO.File]::Copy((Join-Path $repo 'wrong-checksum.log'),$logFile,$false)
        $null=& $CompletionPredicate
        throw 'Expected checksum refusal before RCON'
    }
    $case=Split-Path -Leaf $library
    if($case -cin @('verified','verified-quotes','bad-quotes','missing-quotes','matching-helper','changed-startup','corrupt-save','missing-script') -or $case -like 'upgrade-*'){
        [IO.File]::Copy((Join-Path $repo 'matching-checksum.log'),$logFile,$false)
        $stream=[IO.File]::Open($logFile,[IO.FileMode]::Append,[IO.FileAccess]::Write,[IO.FileShare]::ReadWrite)
        $writer=[IO.StreamWriter]::new($stream)
        try {
            if(& $CompletionPredicate){throw 'Preparation ended before capture'}
            if($case -ceq 'verified'){
                $writer.WriteLine('   3.010 Info AppManagerStates.cpp:2111: Saving finished')
            }
            $writer.WriteLine('Worker research recorded.')
            $writer.Flush()
            if(& $CompletionPredicate){throw 'Preparation ended before saving'}
            $sample=switch($case){
                'changed-startup'{'changed-startup.zip'}
                'corrupt-save'{'corrupt-save.zip'}
                'missing-script'{'missing-script.zip'}
                default{'sample-prepared.zip'}
            }
            $preparedPath=Join-Path $Context.root 'prepare/saves/mir-prepared.zip'
            [IO.File]::Copy((Join-Path $repo $sample),$preparedPath,$false)
            if($case -cne 'missing-quotes'){
                $quoteDir=Join-Path $Context.root 'prepare/script-output'
                [void][IO.Directory]::CreateDirectory($quoteDir)
                $quote='[]'
                if($case -cin @('verified-quotes','bad-quotes')){
                    $quote='[{"force":1,"id":"recipe-prod-research_low_density_structure-1","level":16,"terms":[128,3600,"automation-science-pack",1]}]'
                }
                if($case -ceq 'bad-quotes'){$quote=$quote.Replace('128','0')}
                Set-Content -LiteralPath (Join-Path $quoteDir 'mir-prepared-recipe-work.json') -Value $quote
            }
            if($case -ceq 'verified'){
                if(& $CompletionPredicate){throw 'An earlier save completion ended preparation'}
                $otherSave=Join-Path $Context.root 'other/saves/mir-prepared'
                $writer.WriteLine("   3.020 Info AppManager.cpp:416: Saving game as $otherSave")
                $writer.WriteLine('   3.030 Info AppManagerStates.cpp:2111: Saving finished')
                $writer.Flush()
                if(& $CompletionPredicate){throw 'A different save completion ended preparation'}
            }
            $saveName=[IO.Path]::GetFileNameWithoutExtension($preparedPath)
            $saveTarget=(Join-Path (Split-Path -Parent $preparedPath) $saveName).Replace('\','/')
            $writer.WriteLine("   3.040 Info AppManager.cpp:416: Saving game as $saveTarget")
            $writer.Flush()
            if(& $CompletionPredicate){throw 'Preparation ended before the requested save finished'}
            $writer.WriteLine('   3.050 Info AppManagerStates.cpp:2111: Saving finished')
            $writer.Flush()
            if(-not (& $CompletionPredicate)){throw 'Closed preparation was not accepted'}
        } finally {
            $writer.Dispose()
        }
        return
    }
    Set-Content -LiteralPath $logFile -Value 'native refusal'
    throw 'test native refusal'
}
""", encoding="utf-8")
        for case in ("missing", "memory", "busy", "active-engine", "engine-started-during-staging",
                     "refused", "checksum", "occupied", "late-occupied",
                     "tampered-helper", "foreign-helper", "helper-race", "matching-helper", "verified",
                     "changed-startup", "verified-quotes", "missing-quotes", "bad-quotes", "corrupt-save", "missing-script", "upgrade-success", "upgrade-bad-cold", "upgrade-no-host",
                     "upgrade-extra-mod", "upgrade-wrong-version", "upgrade-wrong-engine", "upgrade-tampered-helper",
                     "upgrade-playable", "upgrade-playable-cold"):
            with self.subTest(case=case):
                archives = root / case
                archives.mkdir()
                foreign = archives / "mir-worker-storage-preparation_0.1.0.zip"
                if case == "foreign-helper":
                    foreign.write_bytes(b"archive owned by another caller")
                if case == "matching-helper":
                    build(self.path, None, archives, verify_at_startup=True)
                    matching_bytes = foreign.read_bytes()
                output = root / f"output-{case}"
                command = [pwsh, "-NoProfile", "-File", str(ROOT / "tools/Invoke-MIRLegacyPreparation.ps1"),
                           "-OriginalSave", str(self.path), "-FactorioBin", str(engine),
                           "-ArchiveLibrary", str(archives), "-OutputRoot", str(output),
                           "-RepoRoot", str(root)]
                if case.startswith("upgrade-"):
                    (archives / "mod-list.json").write_text("original controls", encoding="utf-8")
                    command.extend(["-UpgradeArchive", str(candidate), "-UpgradeArchiveSha256", candidate_hash])
                environment = None
                if sys.platform == "linux" and case == "verified":
                    # Exercise the documented default on a Linux PATH with no python alias.
                    python_bin = root / "python-bin"
                    python_bin.mkdir()
                    (python_bin / "python3").symlink_to(sys.executable)
                    environment = dict(os.environ, PATH=str(python_bin))
                else:
                    command.extend(["-Python", sys.executable])
                result = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=30)
                self.assertEqual(original, self.path.read_bytes())
                if case.startswith("upgrade-"):
                    successor = output / "upgrade/saves/mir-upgraded.zip"
                    self.assertTrue((output / "prepare/saves/mir-prepared.zip").is_file(), result.stderr)
                    if case == "upgrade-playable":
                        self.assertFalse(successor.exists(), result.stderr)
                    else:
                        self.assertTrue(successor.is_file(), result.stderr)
                        self.assertEqual(successor.read_bytes(), (root / "sample-successor.zip").read_bytes())
                    self.assertTrue((output / "library-restored.txt").is_file())
                    expected_files = [".mir-library.lock", "mod-list.json"]
                    if case == "upgrade-tampered-helper":
                        self.assertEqual(foreign.read_bytes(), b"changed helper")
                        expected_files.append(foreign.name)
                    self.assertEqual(sorted(expected_files), sorted(path.name for path in archives.iterdir()))
                    self.assertEqual((archives / "mod-list.json").read_text(), "original controls")
                    if case == "upgrade-success":
                        self.assertEqual(result.returncode, 0, result.stderr)
                        receipt = json.loads(result.stdout)
                        self.assertEqual(receipt["status"], "upgraded")
                        self.assertEqual(receipt["cold_loads"], 2)
                    else:
                        self.assertNotEqual(result.returncode, 0)
                        expected_reason = {
                            "upgrade-bad-cold": "duplicate or invalid mod checksum",
                            "upgrade-no-host": "no loaded game",
                            "upgrade-extra-mod": "different row count",
                            "upgrade-wrong-version": "differs from witness for more-infinite-research",
                            "upgrade-wrong-engine": "save requires Factorio 2.0.77 but witness used 2.0.78",
                            "upgrade-tampered-helper": "changed before cleanup",
                            "upgrade-playable": "Exact recovery could not verify the upgrade",
                            "upgrade-playable-cold": "Exact recovery could not verify the upgrade",
                        }
                        self.assertIn(expected_reason[case], result.stderr)
                        self.assertNotIn('"status":"upgraded"', result.stdout)
                        self.assertTrue((output / "successor-helper/mir-worker-storage-preparation_0.1.0.zip").is_file())
                    continue
                if case in ("verified", "verified-quotes", "matching-helper"):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    receipt = json.loads(result.stdout)
                    self.assertEqual(receipt["status"], "prepared")
                    self.assertEqual(Path(receipt["prepared_save"]).read_bytes(), (root / "sample-prepared.zip").read_bytes())
                    self.assertTrue(Path(receipt["archive"]).is_file())
                    self.assertFalse((output / "protected-copy.zip").exists())
                    expected_files = [".mir-library.lock"]
                    if case == "verified-quotes":
                        self.assertFalse((output / foreign.name).exists())
                        with zipfile.ZipFile(receipt["archive"]) as package:
                            script = package.read(f"{Path(foreign.name).stem}/data.lua")
                            self.assertIn(b'name="mir-prepared-recipe-work"', script)
                            self.assertIn(b'level=16,terms={128,3600,"automation-science-pack",1}', script)
                        self.assertEqual(receipt["archive_sha256"], sha256(Path(receipt["archive"]).read_bytes()).hexdigest().upper())
                    else:
                        with zipfile.ZipFile(receipt["archive"]) as package:
                            self.assertNotIn(f"{Path(foreign.name).stem}/data.lua", package.namelist())
                    if case == "matching-helper":
                        self.assertEqual(foreign.read_bytes(), matching_bytes)
                        expected_files.append(foreign.name)
                    self.assertEqual(expected_files, sorted(path.name for path in archives.iterdir()))
                    continue
                self.assertNotEqual(0, result.returncode)
                if case in ("bad-quotes", "missing-quotes", "corrupt-save", "missing-script"):
                    expected = {"bad-quotes": "invalid prepared recipe research identity or terms",
                                "missing-quotes": "The preparation run did not export recipe work",
                                "corrupt-save": "Prepared save ZIP failed its CRC check for 'prepared/script.dat'",
                                "missing-script": "Prepared save ZIP requires one nonempty 'prepared/script.dat'"}
                    self.assertIn(expected[case], result.stderr)
                    self.assertFalse(result.stdout.strip())
                    self.assertFalse((output / "protected-copy.zip").exists())
                    self.assertFalse((output / foreign.name).exists())
                    self.assertEqual([".mir-library.lock"], [path.name for path in archives.iterdir()])
                    continue
                if case in ("missing", "memory"):
                    expected = "test required archive missing" if case == "missing" else "test memory refusal"
                    self.assertIn(expected, result.stderr)
                    self.assertFalse(output.exists())
                    self.assertEqual([], list(archives.iterdir()))
                    continue
                if case == "busy":
                    self.assertIn(".mir-library.lock", result.stderr)
                    self.assertFalse(output.exists())
                    self.assertEqual([".mir-library.lock"], [path.name for path in archives.iterdir()])
                    continue
                working = output / "protected-copy.zip"
                if case in ("active-engine", "engine-started-during-staging"):
                    self.assertIn("[mir-library-factorio-active]", result.stderr)
                    self.assertFalse(working.exists())
                    self.assertFalse((output / foreign.name).exists())
                    self.assertFalse((output / "prepare").exists())
                    if case == "active-engine":
                        self.assertFalse(output.exists())
                    self.assertEqual([".mir-library.lock"], [path.name for path in archives.iterdir()])
                    continue
                if case == "occupied":
                    self.assertEqual("other owner", working.read_text().strip())
                    self.assertEqual([working], list(output.iterdir()))
                    continue
                if case == "late-occupied":
                    foreign_result = output / "server.json"
                    self.assertEqual(b"previous owner", foreign_result.read_bytes())
                    self.assertEqual([foreign_result], list(output.iterdir()))
                    self.assertIn("[mir-native-probe-exact-output-not-empty]", result.stderr)
                    self.assertEqual([".mir-library.lock"], [path.name for path in archives.iterdir()])
                    continue
                if case in ("tampered-helper", "foreign-helper", "helper-race"):
                    expected_files = [".mir-library.lock"]
                    if case in ("foreign-helper", "helper-race"):
                        self.assertEqual(foreign.read_bytes(), b"archive owned by another caller")
                        expected_files.append(foreign.name)
                        if case == "foreign-helper":
                            self.assertIn("different preparation helper already occupies", result.stderr)
                    else:
                        self.assertFalse(foreign.exists(), "Corrupt copy reached the library's live ZIP filename")
                        self.assertIn("staged preparation helper changed", result.stderr)
                    self.assertEqual(expected_files, sorted(path.name for path in archives.iterdir()))
                    self.assertFalse(working.exists())
                    self.assertFalse((output / "prepare").exists())
                    self.assertFalse(list(output.glob("mir-worker-storage-preparation_*.zip")))
                    continue
                self.assertTrue((output / "recovered-startup.dat").is_file(), result.stderr)
                if case == "changed-startup":
                    self.assertIn("The prepared save changed the predecessor startup settings", result.stderr)
                    self.assertTrue((output / "library-restored.txt").is_file())
                    self.assertFalse(working.exists())
                    self.assertFalse(list(output.glob("mir-worker-storage-preparation_*.zip")))
                    self.assertEqual([".mir-library.lock"], [path.name for path in archives.iterdir()])
                    continue
                expected = "test native refusal" if case == "refused" else "did not load the verified predecessor"
                self.assertIn(expected, result.stderr)
                self.assertFalse(working.exists())
                log = output / "prepare/factorio-current.log"
                self.assertIn("native refusal" if case == "refused" else "67305986", log.read_text())
                self.assertTrue((output / "library-restored.txt").is_file())
                self.assertFalse(list(output.glob("mir-worker-storage-preparation_*.zip")))
                self.assertFalse(list(archives.glob("mir-worker-storage-preparation_*.zip")))

        old_receipt = None
        for case, patch, bridges in (("old", 51, []), ("staged", 62, [51, 59]), ("resume", 62, [59]),
                                     ("bad-receipt", 62, []), ("bad-bridge", 62, [51])):
            with self.subTest(case=f"se-{case}"):
                archives = root / f"upgrade-se-{case}"
                archives.mkdir()
                output = root / f"se-output-{case}"
                source = self.path
                resume_args = []
                before = {}
                if case in ("resume", "bad-receipt"):
                    self.assertIsNotNone(old_receipt)
                    source = Path(old_receipt["successor_save"])
                    receipt_path = root / f"se-{case}-prior.json"
                    receipt = old_receipt if case == "resume" else old_receipt | {"successor_sha256": "B" * 64}
                    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
                    resume_args = ["-PreparedRecoveryReceipt", str(receipt_path)]
                    if case == "resume":
                        helper = Path(old_receipt["archive"])
                        before[helper.name] = helper.read_bytes()
                if patch == 62 and case not in ("resume", "bad-receipt"):
                    package, _ = se_archives[51]
                    before[package.name] = package.read_bytes()
                if patch == 62:
                    package, _ = se_archives[59]
                    before[package.name] = b"wrong archive" if case == "bad-bridge" else package.read_bytes()
                for leaf, body in before.items():
                    (archives / leaf).write_bytes(body)
                source_bytes = source.read_bytes()
                package, digest = se_archives[patch]
                commands_log = output / "rcon-commands.txt"
                command = [pwsh, "-NoProfile", "-File", str(se_tool), "-OriginalSave", str(source),
                           "-FactorioBin", str(engine), "-ArchiveLibrary", str(archives), "-OutputRoot", str(output),
                           "-RepoRoot", str(root), "-Python", sys.executable, "-UpgradeArchive", str(package),
                           "-UpgradeArchiveSha256", digest, *resume_args]
                result = subprocess.run(command, env=dict(os.environ, MIR_TEST_RCON_LOG=str(commands_log)),
                                        capture_output=True, text=True, timeout=45)
                self.assertEqual(source.read_bytes(), source_bytes)
                self.assertFalse((output / "protected-copy.zip").exists())
                self.assertEqual({leaf: (archives / leaf).read_bytes() for leaf in before}, before)
                if case in ("bad-bridge", "bad-receipt"):
                    self.assertNotEqual(result.returncode, 0)
                    expected = ("differs from the verified" if case == "bad-bridge" else
                                "receipt must identify the exact saved 5.0.20051 successor")
                    self.assertIn(expected, result.stderr)
                    if case == "bad-bridge":
                        self.assertIn("more-infinite-research_5.0.20059.zip", result.stderr)
                    self.assertFalse((output / "upgrade").exists())
                    self.assertFalse((output / "recovery-5.0.20059").exists())
                    continue
                self.assertEqual(result.returncode, 0, result.stderr)
                receipt = json.loads(result.stdout)
                self.assertEqual(receipt["status"], "upgraded")
                self.assertEqual(receipt["cold_loads"], 2)
                self.assertEqual(receipt["candidate_sha256"], digest)
                self.assertEqual(receipt["original_sha256"], sha256(source_bytes).hexdigest().upper())
                handoffs = receipt.get("recovery_handoffs", [])
                self.assertEqual([item["version"] for item in handoffs], [f"5.0.200{value}" for value in bridges])
                self.assertEqual([item["archive_sha256"] for item in handoffs], [se_archives[value][1] for value in bridges])
                self.assertEqual([item["input_sha256"] for item in handoffs],
                                 ([receipt["prepared_sha256"]] + [item["save_sha256"] for item in handoffs])[:len(handoffs)])
                prepares = [] if case == "resume" else ["/mir-prepare-legacy-worker prepare", "/save mir-prepared"]
                self.assertEqual(commands_log.read_text().splitlines(), prepares + ["/save mir-recovered"] * len(bridges) + ["/save mir-upgraded"])
                if case == "old":
                    old_receipt = receipt

        for case in ("q114-success", "q114-empty", "q114-missing-old-marker", "q114-missing-current-marker",
                     "q114-wrong-roster", "q114-tampered-helper", "q114-changed-delivery", "q114-occupied-current"):
            with self.subTest(case=case):
                archives = root / case
                archives.mkdir()
                predecessor = archives / "more-infinite-research_5.0.21045.zip"
                predecessor.write_bytes(b"protected predecessor archive")
                control = archives / "mod-list.json"
                control.write_text("original controls", encoding="utf-8")
                installed_current = archives / "mir-worker-storage-preparation_0.1.1.zip"
                if case == "q114-occupied-current":
                    installed_current.write_bytes(b"archive owned by another caller")
                output = root / f"output-{case}"
                commands_log = output / "rcon-commands.txt"
                command = [pwsh, "-NoProfile", "-File", str(ROOT / "tools/Invoke-MIRLegacyPreparation.ps1"),
                           "-OriginalSave", str(root / "q114-protected.zip"), "-FactorioBin", str(q_engine),
                           "-ArchiveLibrary", str(archives), "-OutputRoot", str(output), "-RepoRoot", str(root),
                           "-Python", sys.executable, "-UpgradeArchive", str(q_candidate), "-UpgradeArchiveSha256", q_candidate_hash]
                result = subprocess.run(command, env=dict(os.environ, MIR_TEST_RCON_LOG=str(commands_log)),
                                        capture_output=True, text=True, timeout=45)
                self.assertEqual(q_original, (root / "q114-protected.zip").read_bytes())
                self.assertEqual(q_candidate_hash, sha256(q_candidate.read_bytes()).hexdigest())
                self.assertEqual(predecessor.read_bytes(), b"protected predecessor archive")
                self.assertEqual(control.read_text(), "original controls")
                self.assertFalse((output / "protected-copy.zip").exists())
                self.assertFalse((archives / q_candidate.name).exists())
                self.assertFalse((archives / "mir-worker-storage-preparation_0.1.0.zip").exists())
                if case == "q114-occupied-current":
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("current-contract helper filename is occupied", result.stderr)
                    self.assertEqual(installed_current.read_bytes(), b"archive owned by another caller")
                    self.assertFalse(commands_log.exists())
                    self.assertFalse((output / "prepare").exists())
                    continue
                prepared = output / "prepare/saves/mir-prepared.zip"
                old_save = output / "old-phase/saves/mir-old-phase.zip"
                old_helper = output / "old-phase-helper/mir-worker-storage-preparation_0.1.0.zip"
                capture_helper = output / "mir-worker-storage-preparation_0.1.0.zip"
                final_save = output / "upgrade/saves/mir-upgraded.zip"
                final_helper = output / "successor-helper/mir-worker-storage-preparation_0.1.1.zip"
                self.assertEqual(prepared.read_bytes(), (root / "q114-captured.zip").read_bytes(), result.stderr)
                self.assertTrue((output / "library-restored.txt").is_file())
                self.assertTrue(final_helper.is_file())
                expected = ["/mir-prepare-legacy-worker prepare", "/save mir-prepared", "/save mir-old-phase", "/save mir-upgraded"]
                if case == "q114-missing-old-marker":
                    expected = expected[:2]
                elif case == "q114-missing-current-marker":
                    expected = expected[:3]
                self.assertEqual(commands_log.read_text().splitlines(), expected, result.stderr)
                if case in ("q114-success", "q114-empty"):
                    self.assertEqual(result.returncode, 0, result.stderr)
                    receipt = json.loads(result.stdout)
                    self.assertEqual(receipt["status"], "upgraded")
                    self.assertEqual(receipt["q114_phases"], ["old", "current"])
                    self.assertEqual(receipt["cold_loads"], 2)
                    self.assertEqual(receipt["old_phase_sha256"], sha256((root / "q114-old.zip").read_bytes()).hexdigest().upper())
                    self.assertEqual(receipt["successor_sha256"], sha256(final_save.read_bytes()).hexdigest().upper())
                    self.assertEqual(Path(receipt["archive"]), final_helper)
                    self.assertEqual(receipt["archive_sha256"], sha256(final_helper.read_bytes()).hexdigest().upper())
                    self.assertEqual(final_save.read_bytes(), (root / "q114-current.zip").read_bytes())
                    self.assertFalse(old_save.exists())
                    self.assertFalse(old_helper.exists())
                    self.assertFalse(capture_helper.exists())
                    with zipfile.ZipFile(final_helper) as package:
                        marker = package.read("mir-worker-storage-preparation_0.1.1/data.lua")
                        self.assertIn(b'q114_phase="current",quotes=', marker)
                        self.assertIn(b'quotes={}' if case == "q114-empty" else b'count=2', marker)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(result.stdout.strip())
                    reason = {"q114-missing-old-marker": "required phase marker missing",
                              "q114-missing-current-marker": "required phase marker missing",
                              "q114-wrong-roster": "successor roster changed mir-worker-storage-preparation",
                              "q114-tampered-helper": "changed before cleanup",
                              "q114-changed-delivery": "delivered helper or recovered settings changed"}[case]
                    self.assertIn(reason, result.stderr)
                    self.assertTrue(capture_helper.is_file())
                    self.assertTrue(old_helper.is_file())
                    if case != "q114-missing-old-marker":
                        self.assertEqual(old_save.read_bytes(), (root / "q114-old.zip").read_bytes())
                    if case in ("q114-missing-old-marker", "q114-missing-current-marker"):
                        self.assertFalse(final_save.exists())
                    self.assertEqual((output / "cold2").exists(), case in ("q114-tampered-helper", "q114-changed-delivery"))
                if case == "q114-tampered-helper":
                    self.assertEqual(installed_current.read_bytes(), b"changed helper")
                else:
                    self.assertFalse(installed_current.exists())


if __name__ == "__main__":
    unittest.main()
