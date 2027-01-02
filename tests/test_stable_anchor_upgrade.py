"""Exact input selection for the bounded ordinary stable patch anchor.

This is a host-only independent tuple/projection check, not a Factorio pass.
"""
import json
import os
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/stable-anchor-upgrade"
NAME = "mir-fixture-mir5-stable-anchor-upgrade"
MIR = "more-infinite-research"
FACTS = {
    "f100": ("1.0.0", "E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B",
             "C8BE140C777E1B8292D22AA25B59146E9272106A538995F340CC5BEE84CF6F5B",
             "003AB89F9C669FB6F2E7AB897C93EEB56B07EC78E8494719AAE1B9B61695A2D4"),
    "f110": ("1.1.110", "5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104",
             "9E5A176AEC521481B4B0CF1653225F58C3EB70C20BB2D62FC15489C5561B4797",
             "35BE59E13BDFDE395DA5B862303D9830F0A2F7268DD81F655DB7F4345622CFA6"),
    "f200": ("2.0.77", "C9AC91D318BDBCCE5AFAAC30D48F4B71DC38AF257712A5D4D4C4FEB625737198",
             "CBA44848811453E9D38B21BA41A99DD1CF895E518FF407C1CCA344EDE263903E",
             "7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B"),
    "f210": ("2.1.26", "41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D",
             "15BE14DCF6BF19A123CC5A663E99D3AF1D8F5AAACD3CEB46A05CA92B8879C7E2",
             "CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426"),
}
SAME_ACTOR_FACTS = {
    "f100-5960": ("1.0.0", "E4BB738FA201F3199AB150F9D782C938643CFD7DC5252D56275A4569750D589B",
             "003AB89F9C669FB6F2E7AB897C93EEB56B07EC78E8494719AAE1B9B61695A2D4", "0.9.0"),
    "f110-5960": ("1.1.110", "5E92C6FED40EB6EB5CBA607CBFE40880F5314EF08837265A0C8CB266CE642104",
             "35BE59E13BDFDE395DA5B862303D9830F0A2F7268DD81F655DB7F4345622CFA6", "0.10.0"),
    "f200-5960": ("2.0.77", "09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3",
             "7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B", "0.11.0"),
    "f210-5960": ("2.1.26", "41DB83B32D0818EA8B6097566ADE48E86DD7248B7E4995D3EDDEF9AE1CB3927D",
             "CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426", "0.12.0"),
    "f210-5960-2125": ("2.1.25", "63787C3E163C6CB78BA3886C2ED27C4605A357A02D18822C547110E16EFF2544",
                       "CA7C588EB21A04B0915C5107FAE3F6A0303A75877AEC29072DE85383FF60C426", "0.13.0"),
}

F100_ROLLING_PAIR = {
    "target": "f100", "projection": "f100-6566", "engine": "1.0.0",
    "engine_sha": "99F1CE207A04296EF7D797E4A98AA98DDE4F02EE653C9DF736AC33A676FD4F70",
    "source_mir": "5.0.10065",
    "source_sha": "2C2B53920B6B391AF23442B1599AA8616B9C241B01D88383F19C39741D62DD6A",
    "successor_mir": "5.0.10066",
    "candidate_sha": "13807D7C03C4B629C997202855CB3B30D580E78CDD6FB1559476B846C623359A",
    "fixture_version": "0.14.0", "historical_fixture": "0.9.0",
    "fixture_sha": "B40403A8DB56E7FCA76730D421367766CFB5B4DF03D6FD9BDC74C4CFF4C142A3",
}
F110_ROLLING_PAIR = {
    "target": "f110", "projection": "f110-6566", "engine": "1.1.110",
    "engine_sha": "B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1",
    "source_mir": "5.0.11065",
    "source_sha": "B78C97CACA2F039AAF33CE8A08AD6AD10B6BA5FD989B8217AC09EE516BF5944A",
    "successor_mir": "5.0.11066",
    "candidate_sha": "8CD59DAD686FA331F103F55C149413960F3AD3A7334268992939175AFDC52422",
    "fixture_version": "0.15.0", "historical_fixture": "0.10.0",
    "fixture_sha": "3D3ABCADDE07657096F824C9AE7A7CA12B34236BFE404563761560EEC362FDDF",
}
F200_ROLLING_PAIR = {
    "target": "f200", "projection": "f200-6566", "engine": "2.0.77",
    "engine_sha": "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B",
    "source_mir": "5.0.20065",
    "source_sha": "5FEF0EA01C97D89195517D0E0B7EC64DDAE36A809324F2D3D97823CF14657712",
    "successor_mir": "5.0.20066",
    "candidate_sha": "869D55B6A4A4CE7A82EA2736C4765F568B9A15DD4954106AFB145034C45366D8",
    "fixture_version": "0.16.0", "historical_fixture": "0.11.0",
    "fixture_sha": "2FD020B3ED1D77923F96B08EDD3CD414AC9F8DEDC8F69E9B9ADE8D2B8C18AC8F",
}
F210_ROLLING_PAIR = {
    "target": "f210", "projection": "f210-6566", "engine": "2.1.28",
    "engine_sha": "2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56",
    "source_mir": "5.0.21065",
    "source_sha": "3F193162F2F4F328E887012179DE5445AAEA9A385E6B27B26B4EAEAE8CCA629B",
    "successor_mir": "5.0.21066",
    "candidate_sha": "9C77481101D340CE613E27ECF4A945B73E4697C7EC659A4D0938AD825799D601",
    "fixture_version": "0.17.0", "historical_fixture": "0.12.0",
    "fixture_sha": "0FBCC3FA8E58AE31E66759A41B90CDA5FCCD9075E6B7ADF026996E319F65D11F",
}
ROLLING_PAIRS = (F100_ROLLING_PAIR, F110_ROLLING_PAIR, F200_ROLLING_PAIR, F210_ROLLING_PAIR)
MINOR_PAID_MINING_FACT = {
    "target": "f210",
    "projection": "f210-5064-510",
    "engine": "2.1.28",
    "engine_sha": "2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56",
    "source_mir": "5.0.21064",
    "source_sha": "1ED308D6D5A24D6F5DFCD492C610B4C9050B8C3CE757F7F94F921305D8DA3E7D",
    "successor_mir": "5.1.21000",
    "fixture_version": "0.14.0",
}
PATCH_67_PAIRS = (
    {
        "target": "f100", "projection": "f100-6667", "engine": "1.0.0",
        "engine_sha": "99F1CE207A04296EF7D797E4A98AA98DDE4F02EE653C9DF736AC33A676FD4F70",
        "source_mir": "5.0.10066",
        "source_sha": "09B4EF48086B00091931F09FCEDBB2F044FFC15D7BBA336ABEF83C9F5A3B4153",
        "successor_mir": "5.0.10067",
        "candidate_sha": "75CB5B0690323025DF46761950E009DB4708ED5B1BB3D769723419651E93019E",
        "fixture_version": "0.18.0", "historical_fixture": "0.14.0",
        "fixture_sha": "4F41C460698DA602CD583F0ADB3626294009FA4175B1B1FC52C263C9486953B9",
    },
    {
        "target": "f110", "projection": "f110-6667", "engine": "1.1.110",
        "engine_sha": "B7B4B834FCA2E32AFA9D3476EB42CC09B02F1205BE97F688DC6FC6ACE7BA8FE1",
        "source_mir": "5.0.11066",
        "source_sha": "A68339FA3600CF5D0C53EB24A4010F9C08F6FDEA7B0ADDAEA4ACAA652EDF0448",
        "successor_mir": "5.0.11067",
        "candidate_sha": "78424F3CC36EDF434894D46C44B171B3D0AAA0CF99FE586E8740645DB8CD3C13",
        "fixture_version": "0.19.0", "historical_fixture": "0.15.0",
        "fixture_sha": "8243940003BE31F1C672BAB9483F43AA2219AA27BDD13A66A3C851B5DA1BCCEF",
    },
    {
        "target": "f200", "projection": "f200-6667", "engine": "2.0.77",
        "engine_sha": "D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B",
        "source_mir": "5.0.20066",
        "source_sha": "FBF799314435AE0102BB0AA256A59FB3E72BC52B14A75B48613FC22C6C1C48A7",
        "successor_mir": "5.0.20067",
        "candidate_sha": "7CF9CDE7F6DF66E4FF8A335664A7B18E82FDCBB24561FE52AC5FA6E71E524476",
        "fixture_version": "0.20.0", "historical_fixture": "0.16.0",
        "fixture_sha": "3CBDD9070D9A5BEC2B43929C48BBCA0CF8C37F53C6846B9C80F503F066F53F06",
    },
    {
        "target": "f210", "projection": "f210-6667", "engine": "2.1.28",
        "engine_sha": "2903BC4C02F4FE2E00098156B4C6BF63DEABD33B61768EB3ECA3239BED3ADA56",
        "source_mir": "5.0.21066",
        "source_sha": "8728D8A784FDF335281B7B3CC390560116E8299D27E5EA657A3B145BE04DAAB8",
        "successor_mir": "5.0.21067",
        "candidate_sha": "19B6FB5E6C7C4415D910131F922CDE781DBE8838D6FE5015AC347C4CAF9C0A6E",
        "fixture_version": "0.21.0", "historical_fixture": "0.17.0",
        "fixture_sha": "2747833BD131E36811D2152D15AFBD5EB3F853BF456491CFE5854BD27E37C624",
    },
)
SHARED_ROLLING_BLOBS = {
    "control.lua": "e33a2c04d84ddef37cb800fac0042493960bc1c3",
    "settings-updates.lua": "9dc102f2284be54351052d99ce5f7279cfd2985c",
    "data-final-fixes.lua": "51622a0917139d13c3a7a6d5eec12357e9885b78",
}


class StableAnchorSelectionTests(unittest.TestCase):
    def test_runner_admits_only_exact_role_and_observes_payment_witness(self):
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-StableAnchorSelection','Assert-StableAnchorWitness')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw 'stable anchor function absent'}
 Invoke-Expression $node[0].Extent.Text
}
foreach($target in @('f100','f110','f200','f210')){
 foreach($role in @('source','successor')){
  $next=$role-ceq'successor'
  $file=Join-Path $env:MIR_TEST_PROFILES ("stable-anchor-upgrade-$target-$role.json")
  $p=Get-Content -LiteralPath $file -Raw|ConvertFrom-Json -AsHashtable
  $actor=$p.mods[2];$mir=$p.mods[1]
  $fixtureZip=$actor.name+'_'+$actor.version+'.zip';$mirZip=$mir.name+'_'+$mir.version+'.zip';$hash=$p.archive_sha256[$mirZip]
  $p.archive_sha256[$fixtureZip]='C'*64
  $input=if($next){'protected.zip'}else{''};$sha=if($next){'D'*64}else{''}
  $selection=Get-StableAnchorSelection $p $hash $input $sha 1 $false
  if($selection.role-cne$role-or$selection.target-cne$target-or$selection.legacy-ne($target-in@('f100','f110'))-or$selection.mir-cne$mir.version-or$selection.fixture_version-cne$actor.version){throw 'wrong admitted anchor'}
  foreach($opponent in @('roster','hash','fixture-hash','engine','role','target','mode','count','input','settings')){
   $bad=($p|ConvertTo-Json -Depth 12)|ConvertFrom-Json -AsHashtable;$badHash=$hash;$badInput=$input;$badSha=$sha;$badCount=1;$badMode=$false
   switch($opponent){
    roster {$bad.mods[0].version='1.0.1'}
    hash {$badHash='A'*64}
    fixture-hash {$bad.archive_sha256.Remove($fixtureZip)}
    engine {$bad.engine.version='0.0.0'}
    role {$bad.stage='other'}
    target {$bad.target=$target.ToUpperInvariant()}
    mode {$badMode=$true}
    count {$badCount=2}
    input {if($next){$badInput='';$badSha=''}else{$badInput='protected.zip';$badSha='D'*64}}
    settings {$bad.settings_mode='File'}
   }
   $refused=$false;try{Get-StableAnchorSelection $bad $badHash $badInput $badSha $badCount $badMode|Out-Null}catch{$refused=$true}
   if(-not$refused){throw "stable anchor selection accepted $target $role $opponent"}
  }
  foreach($phase in @('initial','reload')){
   $w=@{case='stable-anchor-upgrade';stage=$phase;target=$target;role=$role;mir=$selection.mir;fixture_version=$selection.fixture_version;
    actual_source_completions=1;actual_successor_completions=[int]$next;source_readback_before_successor_lab=$next;source_paid_units=8;
    partial_paid_units=4.0;successor_paid_units=if($next){12}else{0};level=if($next){3}else{2};next_price=if($next){32}else{16};
    startup_settings_checked=7;on_load_read_only=$phase-ceq'reload';mining_baseline=1;mining_bonus=if($next){1.1}else{1.05};
    foreign_saved_progress=.27;foreign_saved_progress_origin='fixture-seeded';foreign_enabled=$false;foreign_visible=$false;
    foreign_queue='braking-force-1';foreign_queue_progress=.42;queue=if($next){'braking-force-1'}else{'recipe-prod-research_character_mining_speed-1,braking-force-1'};
    current_progress=if($next){0}else{.25}}
   $representation=if($target-ceq'f210'){'count-excludes-stored'}else{'tool-stack'}
   foreach($pack in 'military-science-pack','utility-science-pack'){
    $w["first_${pack}_remaining"]=24;$w["source_${pack}_remaining"]=20;$w["source_${pack}_representation"]=$representation
    if($next){$w["successor_${pack}_remaining"]=20;$w["successor_${pack}_representation"]=$representation}
   }
   Assert-StableAnchorWitness ([pscustomobject]$w) $selection $phase
   foreach($key in @('partial_paid_units','mining_bonus','foreign_queue_progress','current_progress','source_military-science-pack_remaining','on_load_read_only')){
    $bad=$w.Clone();$bad[$key]=if($key-ceq'on_load_read_only'){-not$w[$key]}else{999}
    $refused=$false;try{Assert-StableAnchorWitness ([pscustomobject]$bad) $selection $phase}catch{$refused=$true}
    if(-not$refused){throw "stable anchor accepted incorrect $key"}
   }
  }
 }
}
'''
        result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / "tools/Invoke-NativeFixture.ps1"),
                                         MIR_TEST_PROFILES=str(ROOT / "tests/profiles")),
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_single_shared_actor_and_five_member_projections(self):
        self.assertEqual({p.name for p in FIXTURE.glob("*.lua")},
                         {"control.lua", "settings-updates.lua", "data-final-fixes.lua"})
        expected_roles = ({f"{target}-{stage}" for target in FACTS for stage in ("source", "successor")}
                          | set(SAME_ACTOR_FACTS)
                          | {case["projection"] for case in (*ROLLING_PAIRS, *PATCH_67_PAIRS)}
                          | {MINOR_PAID_MINING_FACT["projection"]})
        self.assertEqual({p.name for p in FIXTURE.iterdir() if p.is_dir()}, expected_roles)
        for p in FIXTURE.iterdir():
            if p.is_dir():
                with self.subTest(projection=p.name):
                    self.assertEqual({member.name for member in p.iterdir()}, {"info.json", "plan.lua"})

    def test_exact_public_and_private_engine_and_stage_pairs(self):
        versions = set()
        for index, (target, (engine, engine_sha, public_sha, private_sha)) in enumerate(FACTS.items()):
            previous = f"0.{index * 2 + 1}.0"
            old_mir = f"5.0.{target[1:]}58"
            for stage_index, (stage, patch, archive_sha) in enumerate(
                    (("source", "58", public_sha), ("successor", "59", private_sha))):
                with self.subTest(target=target, stage=stage):
                    name = f"{target}-{stage}"
                    version = f"0.{index * 2 + stage_index + 1}.0"
                    mir = f"5.0.{target[1:]}{patch}"
                    line = ".".join(engine.split(".")[:2])
                    info = json.loads((FIXTURE / name / "info.json").read_text(encoding="utf-8"))
                    profile = json.loads((ROOT / f"tests/profiles/stable-anchor-upgrade-{name}.json").read_text(encoding="utf-8"))
                    self.assertEqual((info["name"], info["version"], info["factorio_version"]), (NAME, version, line))
                    self.assertEqual(info["dependencies"], [f"base = {engine}", f"{MIR} = {mir}"])
                    self.assertEqual((profile["schema"], profile["kind"], profile["target"], profile["stage"],
                                      profile["factorio_line"], profile["settings_mode"]),
                                     (1, "stable-anchor-upgrade", target, stage, line, "Defaults"))
                    self.assertEqual(profile["engine"], {"version": engine, "sha256": engine_sha})
                    self.assertEqual(profile["mods"], [{"name": n, "version": v, "enabled": True}
                                                       for n, v in (("base", engine), (MIR, mir), (NAME, version))])
                    self.assertEqual(profile["archive_sha256"], {f"{MIR}_{mir}.zip": archive_sha})
                    self.assertRegex(archive_sha, r"^[0-9A-F]{64}$")
                    self.assertRegex(engine_sha, r"^[0-9A-F]{64}$")
                    expected_plan = (f'return {{target="{target}",role="{stage}",engine="{engine}",mir="{mir}",source_mir="{old_mir}",\n'
                                     f'  fixture="{NAME}",version="{version}",prior="{previous}",legacy={str(index < 2).lower()}}}\n')
                    self.assertEqual((FIXTURE / name / "plan.lua").read_text(encoding="utf-8"), expected_plan)
                    self.assertNotIn(version, versions)
                    versions.add(version)
        self.assertEqual(len(versions), 8)

    def test_same_actor_5960_projection_pins_the_origin_and_defers_only_candidate_materialization(self):
        versions = set()
        for projection, (engine, engine_sha, source_sha, version) in SAME_ACTOR_FACTS.items():
            target = projection.split("-", 1)[0]
            with self.subTest(projection=projection):
                line = ".".join(engine.split(".")[:2])
                origin, successor = f"5.0.{target[1:]}59", f"5.0.{target[1:]}60"
                directory = FIXTURE / projection
                info = json.loads((directory / "info.json").read_text(encoding="utf-8"))
                self.assertEqual((info["name"], info["version"], info["factorio_version"]), (NAME, version, line))
                self.assertEqual(info["dependencies"], [f"base = {engine}", "(?) more-infinite-research"])
                expected_plan = (f'return {{target="{target}",engine="{engine}",source_mir="{origin}",successor_mir="{successor}",\n'
                                 f'  source_archive_sha256="{source_sha}",\n'
                                 f'  fixture="{NAME}",version="{version}",prior="{version}",same_actor=true,legacy={str(target in {"f100", "f110"}).lower()}}}\n')
                self.assertEqual((directory / "plan.lua").read_text(encoding="utf-8"), expected_plan)
                self.assertRegex(source_sha, r"^[0-9A-F]{64}$")
                self.assertRegex(engine_sha, r"^[0-9A-F]{64}$")
                self.assertNotIn(version, versions)
                versions.add(version)
        self.assertEqual(len(versions), 5)
        control = (FIXTURE / "control.lua").read_text(encoding="utf-8")
        self.assertIn("if plan.same_actor then", control)
        self.assertIn("same actor changed across the stable patch", control)
        self.assertIn("state.mir==plan.source_mir", control)

    def test_minor_paid_mining_projection_pins_the_private_first_minor_route(self):
        facts = MINOR_PAID_MINING_FACT
        directory = FIXTURE / facts["projection"]
        info = json.loads((directory / "info.json").read_text(encoding="utf-8"))
        self.assertEqual((info["name"], info["version"], info["factorio_version"]),
                         (NAME, facts["fixture_version"], "2.1"))
        self.assertEqual(info["dependencies"], [f"base = {facts['engine']}", "(?) more-infinite-research"])
        expected_plan = (f'return {{target="{facts["target"]}",engine="{facts["engine"]}",'
                         f'source_mir="{facts["source_mir"]}",successor_mir="{facts["successor_mir"]}",\n'
                         f'  source_archive_sha256="{facts["source_sha"]}",\n'
                         f'  fixture="{NAME}",version="{facts["fixture_version"]}",prior="{facts["fixture_version"]}",'
                         'same_actor=true,minor_paid_mining=true,legacy=false}\n')
        self.assertEqual((directory / "plan.lua").read_text(encoding="utf-8"), expected_plan)
        self.assertRegex(facts["engine_sha"], r"^[0-9A-F]{64}$")
        self.assertRegex(facts["source_sha"], r"^[0-9A-F]{64}$")

    def test_6667_profiles_and_portable_observer_bytes_match_the_exact_inputs(self):
        shared = {name: subprocess.check_output(["git", "-C", str(ROOT), "cat-file", "blob", oid])
                  for name, oid in SHARED_ROLLING_BLOBS.items()}
        for case in PATCH_67_PAIRS:
            projection, version = case["projection"], case["fixture_version"]
            directory = FIXTURE / projection
            with self.subTest(target=case["target"]):
                info = json.loads((directory / "info.json").read_bytes())
                self.assertEqual((NAME, version, f"base = {case['engine']}", "(?) more-infinite-research"),
                                 (info["name"], info["version"], *info["dependencies"]))
                self.assertIn("mir_only=true", (directory / "plan.lua").read_text(encoding="utf-8"))
                members = {name: (directory / name).read_bytes() for name in ("info.json", "plan.lua")}
                members.update(shared)
                # Both coordinating platforms can produce the same bytes
                # independent of their compression library versions.
                archive = BytesIO()
                root = f"{NAME}_{version}"
                with ZipFile(archive, "w") as package:
                    for member, body in members.items():
                        entry = ZipInfo(f"{root}/{member}", (2026, 12, 31, 0, 0, 0))
                        entry.create_system = 3
                        entry.external_attr = 0o100644 << 16
                        package.writestr(entry, body, compress_type=ZIP_STORED)
                self.assertEqual(case["fixture_sha"], sha256(archive.getvalue()).hexdigest().upper())
                with ZipFile(archive) as package:
                    self.assertEqual({f"{root}/{member}": body for member, body in members.items()},
                                     {name: package.read(name) for name in package.namelist()})

    def test_runner_materializes_only_exact_same_actor_pairs(self):
        cases = [dict(MINOR_PAID_MINING_FACT, route="minor-paid-mining", candidate_sha=None)]
        for projection, (engine, engine_sha, source_sha, version) in SAME_ACTOR_FACTS.items():
            target = projection.split("-", 1)[0]
            cases.append({"target": target, "projection": projection, "engine": engine,
                          "engine_sha": engine_sha, "source_sha": source_sha,
                          "fixture_version": version, "source_mir": f"5.0.{target[1:]}59",
                          "successor_mir": f"5.0.{target[1:]}60", "candidate_sha": None})
        public_66 = {case["target"]: case["source_sha"] for case in PATCH_67_PAIRS}
        cases.extend(dict(case, public_candidate_sha=public_66[case["target"]]) for case in ROLLING_PAIRS)
        cases.extend(PATCH_67_PAIRS)
        script = r'''
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_RUNNER,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'runner parse failed'}
foreach($name in @('Assert-Fixture','Get-StableAnchorSelection','Test-StableAnchorRelativePath','Assert-StableAnchorSameActorProjection')){
 $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
 if($node.Count-ne1){throw 'same-actor stable anchor function absent'}
 Invoke-Expression $node[0].Extent.Text
}
$fixture='mir-fixture-mir5-stable-anchor-upgrade'
foreach($case in (ConvertFrom-Json $env:MIR_TEST_SAME_ACTORS -AsHashtable)){
 foreach($role in @('source','successor')){
  $successor=$role-ceq'successor';$mir=if($successor){$case.successor_mir}else{$case.source_mir}
  $pinned=[bool]$case.candidate_sha
  $candidate=if($pinned){$case.candidate_sha}else{'B'*64}
  $fixtureHash=if($pinned){$case.fixture_sha}else{'C'*64}
  $anchor=@{same_actor=$true;origin_mir=$case.source_mir;origin_archive_sha256=$case.source_sha;successor_mir=$case.successor_mir;successor_archive_sha256=$candidate;fixture_name=$fixture;fixture_version=$case.fixture_version;fixture_archive_sha256=$fixtureHash}
  if($case.Contains('route')){$anchor.route=$case.route}
  $p=@{schema=1;kind='stable-anchor-upgrade';stage=$role;target=$case.target;factorio_line=($case.engine -replace '[.]\d+$','');settings_mode='Defaults';engine=@{version=$case.engine;sha256=$case.engine_sha};release_anchor=$anchor;mods=@(@{name='base';version=$case.engine;enabled=$true},@{name='more-infinite-research';version=$mir;enabled=$true},@{name=$fixture;version=$case.fixture_version;enabled=$true});archive_sha256=@{}}
  $p.archive_sha256['more-infinite-research_'+$mir+'.zip']=if($successor){$candidate}else{$case.source_sha};$p.archive_sha256[$fixture+'_'+$case.fixture_version+'.zip']=$fixtureHash
  if($pinned){
   $file=Join-Path $env:MIR_TEST_PROFILES ("stable-anchor-upgrade-"+$case.projection+"-"+$role+".json")
   $p=Get-Content -LiteralPath $file -Raw|ConvertFrom-Json -AsHashtable
   if($p.release_anchor.successor_archive_sha256-cne$candidate-or$p.release_anchor.fixture_archive_sha256-cne$fixtureHash){throw 'profile changed a pinned candidate or actor'}
  }
  $input=if($successor){'protected.zip'}else{''};$inputSha=if($successor){'D'*64}else{''};$selectedHash=$p.archive_sha256['more-infinite-research_'+$mir+'.zip']
  $selection=Get-StableAnchorSelection $p $selectedHash $input $inputSha 1 $false
  if(-not $selection.same_actor -or $selection.mir-cne$mir -or $selection.legacy-ne($case.target-in@('f100','f110')) -or $selection.fixture_version-cne$case.fixture_version -or $selection.engine_sha256-cne$case.engine_sha -or $selection.projection-cne$case.projection){throw 'wrong same-actor admission'}
  $projected=Join-Path $env:MIR_TEST_REPO ('build/actor/'+$case.projection)
  if($case.Contains('public_candidate_sha')){
   $public=($p|ConvertTo-Json -Depth 12)|ConvertFrom-Json -AsHashtable
   $public.release_anchor.successor_archive_sha256=$case.public_candidate_sha
   $publicHash=$selectedHash
   if($successor){
    $publicHash=$case.public_candidate_sha
    $public.archive_sha256['more-infinite-research_'+$mir+'.zip']=$publicHash
   }
   $publicSelection=Get-StableAnchorSelection $public $publicHash $input $inputSha 1 $false
   if($publicSelection.projection-cne$case.projection-or$publicSelection.successor_archive_sha256-cne$case.public_candidate_sha){throw 'public 5.0.66 selection drifted'}
  }
  $binding=[pscustomobject]@{source=$projected;sha256=$fixtureHash}
  Assert-StableAnchorSameActorProjection -Repo $env:MIR_TEST_REPO -Fixture $binding -Selection $selection
  $member=Join-Path $projected 'plan.lua';$body=[IO.File]::ReadAllBytes($member)
  [IO.File]::AppendAllText($member,"`n-- changed projection")
  $refused=$false;try{Assert-StableAnchorSameActorProjection -Repo $env:MIR_TEST_REPO -Fixture $binding -Selection $selection}catch{$refused=$_.Exception.Message.Contains('projected raw member differs')}
  [IO.File]::WriteAllBytes($member,$body)
  if(-not$refused){throw 'same-actor accepted changed raw projection'}
  $member=Join-Path $projected 'control.lua';$body=[IO.File]::ReadAllBytes($member)
  $otherControl=if($pinned){$env:MIR_TEST_HISTORICAL_CONTROL}else{Join-Path $env:MIR_TEST_REPO 'tests/fixtures/stable-anchor-upgrade/control.lua'}
  [IO.File]::Copy($otherControl,$member,$true)
  $refused=$false;try{Assert-StableAnchorSameActorProjection -Repo $env:MIR_TEST_REPO -Fixture $binding -Selection $selection}catch{$refused=$_.Exception.Message.EndsWith('projected raw member differs: control.lua')}
  [IO.File]::WriteAllBytes($member,$body)
  if(-not$refused){throw "same-actor accepted the other cohort control for $($case.projection)"}
  $opponents=@('origin-hash','fixture-hash','engine-hash','same-actor','fixture-version','mir','archive','input')
  if($successor-or$pinned){$opponents+=@('candidate-hash')}
  if($case.Contains('route')){
   if($selection.route-cne$case.route){throw 'wrong paid mining route'}
   $opponents+=@('unknown-route','missing-route','source-mir','successor-mir','target')
  }else{
   if($selection.route-cne''){throw 'patch pair entered a minor route'}
   $opponents+=@('unknown-route','minor-route')
  }
  if($pinned){$opponents+=@('coherent-wrong-fixture','other-candidate-version')}
  if($case.projection.EndsWith('-6667')){$opponents+=@('coherent-fixture-hash','coherent-candidate-hash')}
  if($case.engine-ceq'2.1.25'){$opponents+=@('older-fixture')}
  foreach($opponent in $opponents){
   $bad=($p|ConvertTo-Json -Depth 12)|ConvertFrom-Json -AsHashtable;$badHash=$selectedHash;$badInput=$input;$badInputSha=$inputSha
   switch($opponent){
    origin-hash {$bad.release_anchor.origin_archive_sha256='A'*64}
    candidate-hash {$bad.release_anchor.successor_archive_sha256='A'*64}
    fixture-hash {$bad.release_anchor.fixture_archive_sha256='A'*64}
    engine-hash {$bad.engine.sha256='A'*64}
    same-actor {$bad.release_anchor.same_actor=$false}
    fixture-version {$bad.release_anchor.fixture_version='0.99.0'}
    unknown-route {$bad.release_anchor.route='another-route'}
    missing-route {$bad.release_anchor.Remove('route')}
    minor-route {$bad.release_anchor.route='minor-paid-mining'}
    source-mir {$bad.release_anchor.origin_mir='5.0.99999'}
    successor-mir {$bad.release_anchor.successor_mir='5.1.99999'}
    target {$bad.target='f200'}
    coherent-wrong-fixture {
     $olderVersion=$case.historical_fixture
     $bad.release_anchor.fixture_version=$olderVersion
     $bad.mods[2].version=$olderVersion
     $bad.archive_sha256.Remove($fixture+'_'+$case.fixture_version+'.zip')
     $bad.archive_sha256[$fixture+'_'+$olderVersion+'.zip']=$fixtureHash
    }
    other-candidate-version {
     $suffix=if($case.successor_mir.EndsWith('66')){'67'}else{'66'}
     $bad.release_anchor.successor_mir=$case.successor_mir -replace '(66|67)$',$suffix
    }
    coherent-fixture-hash {
     $bad.release_anchor.fixture_archive_sha256='A'*64
     $bad.archive_sha256[$fixture+'_'+$case.fixture_version+'.zip']='A'*64
    }
    coherent-candidate-hash {
     $bad.release_anchor.successor_archive_sha256='A'*64
     if($successor){$bad.archive_sha256['more-infinite-research_'+$mir+'.zip']='A'*64;$badHash='A'*64}
    }
    older-fixture {
     $bad.release_anchor.fixture_version='0.12.0'
     $bad.mods[2].version='0.12.0'
     $bad.archive_sha256.Remove($fixture+'_0.13.0.zip')
     $bad.archive_sha256[$fixture+'_0.12.0.zip']=$fixtureHash
    }
    mir {$bad.mods[1].version='5.0.99999'}
    archive {$badHash='A'*64}
    input {if($successor){$badInput='';$badInputSha=''}else{$badInput='protected.zip';$badInputSha='D'*64}}
   }
   $refused=$false;try{Get-StableAnchorSelection $bad $badHash $badInput $badInputSha 1 $false|Out-Null}catch{$refused=$true}
   if(-not$refused){throw "same-actor stable anchor accepted $($case.target) $role $opponent"}
  }
 }
}
'''
        with tempfile.TemporaryDirectory(prefix="mir-stable-anchor-projection-") as work:
            repo = Path(work) / "repo"
            canonical = repo / "tests/fixtures/stable-anchor-upgrade"
            historical_control = Path(work) / "historical-control.lua"
            historical_control.write_bytes(subprocess.check_output([
                "git", "-C", str(ROOT), "cat-file", "blob", "ebbf95e6c071df52f1e6fb2f027b1eabf0150a13",
            ]))
            shutil.copytree(FIXTURE, canonical)
            for name, oid in SHARED_ROLLING_BLOBS.items():
                (canonical / name).write_bytes(subprocess.check_output([
                    "git", "-C", str(ROOT), "cat-file", "blob", oid,
                ]))
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "core.autocrlf", "false"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "fixture@example.invalid"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "MIR fixture"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "tests/fixtures/stable-anchor-upgrade"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-qm", "exact fixture source"], check=True)
            for case in cases:
                projection = repo / "build/actor" / case["projection"]
                projection.mkdir(parents=True)
                for name in ("info.json", "plan.lua", "control.lua", "settings-updates.lua", "data-final-fixes.lua"):
                    parent = canonical / case["projection"] if name in ("info.json", "plan.lua") else canonical
                    body = historical_control if name == "control.lua" and not case["candidate_sha"] else parent / name
                    shutil.copyfile(body, projection / name)
            result = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", script],
                                    env=dict(os.environ, MIR_TEST_RUNNER=str(ROOT / "tools/Invoke-NativeFixture.ps1"),
                                             MIR_TEST_REPO=str(repo), MIR_TEST_SAME_ACTORS=json.dumps(cases),
                                             MIR_TEST_PROFILES=str(ROOT / "tests/profiles"),
                                             MIR_TEST_HISTORICAL_CONTROL=str(historical_control)),
                                    text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
