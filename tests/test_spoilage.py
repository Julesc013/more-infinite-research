"""Pure Lua 5.2 controls for MIR5 spoilage contribution ownership, not native evidence."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SpoilageTests(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.globals().player_root = (ROOT / "source").as_posix()
        self.lua.execute(r'''
          package.path = player_root .. "/?.lua;" .. player_root .. "/?/init.lua"
          package.cpath = ""
          spoilage = require("runtime.spoilage")
          contribution = require("runtime.spoilage_contribution")

          function close(left, right)
            return math.abs(left - right) < .0000001
          end

          function technology(level)
            return {level = level}
          end

          function force(name, level)
            local technologies = {}
            if level ~= nil then
              technologies[spoilage.technology_name] = technology(level)
            end
            return {valid = true, name = name, technologies = technologies}
          end

          function mock_game(value, forces)
            local raw = {spoil_time_modifier = value}
            local settings = setmetatable({writes = 0}, {
              __index = function(_, key) return raw[key] end,
              __newindex = function(self, key, replacement)
                if key == "spoil_time_modifier" then
                  raw[key] = replacement
                  rawset(self, "writes", self.writes + 1)
                else
                  rawset(self, key, replacement)
                end
              end
            })
            return {forces = forces, difficulty_settings = settings}, settings
          end
        ''')

    def test_space_age_removal_fixture_shortens_only_the_named_active_price(self):
        fixture = ROOT / "tests/fixtures/scripted-effects-space-age-removal"
        self.lua.globals().fixture_data = (fixture / "data-final-fixes.lua").read_text(encoding="utf-8")
        self.lua.execute(r'''
          local name=spoilage.technology_name
          local function original(formula)
            return {name=name,level=1,max_level="infinite",upgrade=true,unit={count_formula=formula,time=120,
              ingredients={{"automation-science-pack",1},{"logistic-science-pack",1},{"chemical-science-pack",1},
                {"production-science-pack",1},{"space-science-pack",1},{"agricultural-science-pack",1},{"cryogenic-science-pack",1}}},
                effects={{type="nothing",effect_description="independent sentinel"}}}
          end
          mods={["space-age"]="2.0.77"}
          local row=original("50000*1.5^(L-1)")
          local breeding="recipe-prod-research_breeding-1"
          local paid={name=breeding,unit={count_formula="8000*2^(L-1)",time=60,ingredients={
            {"automation-science-pack",1},{"logistic-science-pack",1},{"chemical-science-pack",1},
            {"production-science-pack",1},{"agricultural-science-pack",1},{"cryogenic-science-pack",1}}}}
          data={raw={technology={[name]=row,[breeding]=paid}}}
          assert(load(fixture_data))()
          assert(row.unit.count==1 and row.unit.count_formula==nil and row.unit.time==1)
          assert(#row.unit.ingredients==7 and row.effects[1].effect_description=="independent sentinel")
          assert(data.raw.technology[breeding]==paid and paid.unit.count_formula=="8000*2^(L-1)"
            and paid.unit.count==nil and paid.unit.time==60 and #paid.unit.ingredients==6)
          data.raw.technology[name]=original("50001*1.5^(L-1)")
          assert(not pcall(assert(load(fixture_data))))
          mods={};data.raw.technology={};assert(load(fixture_data))();assert(next(data.raw.technology)==nil)
          data.raw.technology[name]=original("50000*1.5^(L-1)")
          assert(not pcall(assert(load(fixture_data))))
        ''')
        self.lua.execute("assert(load(...))", (fixture / "control.lua").read_text(encoding="utf-8"))

    def test_paid_breeding_fixture_requires_native_debit_not_progress_or_pack_count_alone(self):
        fixture = ROOT / "tests/fixtures/scripted-effects-space-age-removal/control.lua"
        self.lua.globals().fixture_control = fixture.read_text(encoding="utf-8")
        self.lua.execute(r'''
          local packs={"automation-science-pack","logistic-science-pack","chemical-science-pack",
            "production-science-pack","agricultural-science-pack","cryogenic-science-pack"}
          local input,before,items={},{},{}
          for i,name in ipairs(packs) do
            input[i]={valid_for_read=true,name=name,is_tool=true,quality={name="normal"},count=2,durability=1}
            before[name]=2;items[name]={type="tool",get_durability=function() return 1 end}
          end
          prototypes={item=items};defines={events={on_research_finished=1,on_tick=2},inventory={lab_input=1}}
          local tick,observation
          script={on_init=function()end,on_load=function()end,on_configuration_changed=function()end,
            on_event=function(id,fn) if id==2 then tick=fn end end}
          helpers={table_to_json=function(value) observation=value;return "observation" end};log=function()end
          assert(load(fixture_control))()
          local f={current_research={name="recipe-prod-research_breeding-1"},research_progress=0,
            laboratory_speed_modifier=64,laboratory_productivity_bonus=0}
          local lab={get_inventory=function()return input end,energy=0,status=3,disabled_by_script=false}
          local s={phase="paid-opponent-lab",started=0,deadline=600,paid_before=before,speed_before=0,lab=lab}
          storage={mir5_space_age_spoilage_removal=s};game={tick=1,forces={player=f}}
          tick();assert(lab.energy==100000000 and s.paid_payment==nil)
          f.research_progress=.5/8000;game.tick=2
          local ok,reason=pcall(tick)
          assert(not ok and reason:find("native science payment differs",1,true) and s.paid_payment==nil)
          for i=1,5 do input[i].durability=.5 end
          ok,reason=pcall(tick)
          assert(not ok and reason:find("cryogenic-science-pack",1,true) and s.paid_payment==nil)
          f.research_progress=0;game.tick=601
          ok,reason=pcall(tick)
          assert(not ok and reason:find("payment timeout",1,true) and observation.lab_status==3
            and observation.progress==0 and observation.science["automation-science-pack"]==1.5
            and s.paid_payment==nil)
        ''')

    def test_versioned_removal_fixture_requires_exact_source_and_candidate_version(self):
        fixture = ROOT / "tests/fixtures/scripted-effects-space-age-removal"
        self.lua.globals().fixture_control = (fixture / "control.lua").read_text(encoding="utf-8")
        self.lua.execute(r'''
          local MIR,FIXTURE,SA="more-infinite-research","mir-fixture-mir5-scripted-effects-space-age-removal","space-age"
          local SOURCE,TARGET,FIRST,NEXT="5.0.20058","5.0.20059","0.1.8","0.1.9"
          local callbacks={};defines={events={on_research_finished=1,on_tick=2}}
          script={on_init=function(f)callbacks.init=f end,on_load=function()end,
            on_configuration_changed=function(f)callbacks.config=f end,on_event=function()end}
          settings={startup={["ips-enable-research_spoilage_preservation"]={value=true},
            ["ips-effect-per-level-research_spoilage_preservation"]={value=1}}}
          local function active(mir,fixture,sa)
            script.active_mods={base="2.0.77",["elevated-rails"]="2.0.77",quality="2.0.77",[MIR]=mir,[FIXTURE]=fixture}
            if sa then script.active_mods[SA]="2.0.77" end
          end
          assert(load(fixture_control))()
          local advance
          for i=1,50 do local name,value=debug.getupvalue(callbacks.config,i)
            if name=="advance_versions" then advance=value;break end
          end
          assert(type(advance)=="function")
          storage={};active(SOURCE,FIRST,true);callbacks.init()
          local s=storage.mir5_space_age_spoilage_removal
          assert(s and s.mir_version==SOURCE and s.fixture_version==FIRST)
          storage={};active(TARGET,FIRST,true);assert(not pcall(callbacks.init));assert(next(storage)==nil)
          storage={};active(SOURCE,NEXT,true);assert(not pcall(callbacks.init));assert(next(storage)==nil)
          storage={};active(SOURCE,"0.1.4",true);assert(not pcall(callbacks.init));assert(next(storage)==nil)
          s.phase="source-complete";active(SOURCE,FIRST,true)
          advance(s,{["mir-worker-storage-preparation"]={new_version="0.1.2"}})
          local remove={[SA]={old_version="2.0.77"},[MIR]={old_version=SOURCE,new_version=TARGET}}
          active(TARGET,FIRST,false);advance(s,remove);assert(s.mir_version==TARGET and s.fixture_version==FIRST)
          s.phase="absent-complete";active(TARGET,FIRST,true);advance(s,{[SA]={new_version="2.0.77"}})
          s.phase="return-complete";active(TARGET,NEXT,true)
          advance(s,{[FIXTURE]={old_version=FIRST,new_version=NEXT},["mir-worker-storage-preparation"]={old_version="0.1.2"}})
          assert(s.mir_version==TARGET and s.fixture_version==NEXT)
          local function state(phase) return {phase=phase or "source-complete",mir_version=SOURCE,fixture_version=FIRST} end
          local function refuses(changes,mir,fixture,phase)
            local before=state(phase);active(mir or TARGET,fixture or FIRST,false)
            assert(not pcall(advance,before,changes));assert(before.mir_version==SOURCE and before.fixture_version==FIRST)
          end
          refuses({[SA]={old_version="2.0.77"}})
          refuses({[MIR]={old_version=SOURCE,new_version=TARGET}})
          refuses({[SA]={old_version="2.0.77"},[MIR]={old_version="5.0.20046",new_version=TARGET}})
          refuses({[SA]={old_version="2.0.77"},[MIR]={old_version=SOURCE,new_version="5.0.20048"}})
          refuses({[SA]={old_version="2.0.77"},[MIR]={old_version=SOURCE,new_version=TARGET},foreign={new_version="1.0.0"}})
          refuses(remove,SOURCE,FIRST)
          refuses(remove,TARGET,NEXT)
          refuses(remove,TARGET,FIRST,"return-complete")
          refuses({[FIXTURE]={old_version=FIRST,new_version=NEXT}},SOURCE,NEXT,"pending")
          refuses({[FIXTURE]={old_version=FIRST,new_version="0.1.5"}},SOURCE,"0.1.5")
          local paid=state();active(SOURCE,NEXT,true);advance(paid,{[FIXTURE]={old_version=FIRST,new_version=NEXT}})
          assert(paid.mir_version==SOURCE and paid.fixture_version==NEXT)
          -- This checks only the fixture's version binding. Actual invested-row
          -- removal must still be refused by MIR before the actor can run.
          paid.phase="paid-opponent-complete";active(TARGET,NEXT,false);advance(paid,remove)
          assert(paid.mir_version==TARGET and paid.fixture_version==NEXT)
        ''')

    def test_versioned_controller_projects_one_exact_profile_per_named_leg(self):
        controller = ROOT / "tests/fixtures/scripted-effects-space-age-removal/Invoke-VersionedTransition.ps1"
        script = r'''
          $ErrorActionPreference='Stop';Set-StrictMode -Version Latest
          $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($env:MIR_TEST_CONTROLLER,[ref]$tokens,[ref]$errors)
          if($errors.Count){throw $errors[0].Message}
          foreach($name in @('Write-Profile','Leg-Args','Assert-ResultLayout')){
            $node=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.FunctionDefinitionAst]-and$n.Name-ceq$name},$true))
            if($node.Count-ne1){throw 'controller function missing'};Invoke-Expression $node[0].Extent.Text
          }
          function Require([bool]$v,[string]$m){if(-not$v){throw $m}}
          function Sha([string]$path){(Get-FileHash -LiteralPath $path).Hash}
          # Read-only admission accepts a not-yet-created job. The dispatcher
          # launcher creates just its parent, not any of the thirteen data roots.
          $dispatch=Join-Path $env:MIR_TEST_ROOT 'native-dispatch-results'
          $job=Join-Path $dispatch 'planned'
          $resultPath=Join-Path $job 'result.json'
          $data=Join-Path $job 'data'
          $paths=@(1..13|ForEach-Object{Join-Path $data ('role-'+$_)})
          function Layout-Refuses($result,$roles,[bool]$execution){
            $refused=$false;try{Assert-ResultLayout $result $roles $execution}catch{$refused=$true}
            Require $refused 'invalid dispatcher result layout admitted'
          }
          Assert-ResultLayout $resultPath $paths $false
          Require (-not(Test-Path -LiteralPath $job)) 'ValidateOnly created result root'
          Layout-Refuses $resultPath $paths $true
          Layout-Refuses (Join-Path $job 'other.json') $paths $false
          Layout-Refuses (Join-Path $env:MIR_TEST_ROOT 'result.json') $paths $false
          Layout-Refuses $resultPath $paths[0..11] $false
          Layout-Refuses $resultPath @($paths[0..11]+(Join-Path $job 'outside-data')) $false
          Layout-Refuses $resultPath @($paths[0..11]+(Join-Path $paths[12] 'nested')) $false
          [IO.Directory]::CreateDirectory($job)|Out-Null
          Assert-ResultLayout $resultPath $paths $true
          [IO.File]::WriteAllText($resultPath,'prior aggregate')
          Layout-Refuses $resultPath $paths $true
          Require ((Get-Content -LiteralPath $resultPath -Raw)-ceq'prior aggregate') 'prior aggregate changed'
          $other=Join-Path $dispatch 'occupied';$otherData=Join-Path $other 'data'
          [IO.Directory]::CreateDirectory($otherData)|Out-Null
          Layout-Refuses (Join-Path $other 'result.json') @(1..13|ForEach-Object{Join-Path $otherData ('role-'+$_)}) $true
          # Actual controller admission, independently pinning the private
          # candidate rather than trusting its published-version label.
          $gate=@($ast.FindAll({param($n)$n-is[Management.Automation.Language.CommandAst]-and
            $n.GetCommandName()-ceq'Require'-and$n.Extent.Text.Contains('wrong public predecessor or frozen successor')},$true))
          Require ($gate.Count-eq1) 'controller identity gate missing'
          $p=@{predecessor=@{version='5.0.20058';sha256='CBA44848811453E9D38B21BA41A99DD1CF895E518FF407C1CCA344EDE263903E'};
            candidate=@{version='5.0.20059';bytes=1419346;sha256='7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B'}}
          Invoke-Expression $gate[0].Extent.Text
          foreach($opponent in @(
            @{version='5.0.20059';bytes=1419346;sha256='CBA44848811453E9D38B21BA41A99DD1CF895E518FF407C1CCA344EDE263903E'},
            @{version='5.0.20048';bytes=1419346;sha256='09AD43197C136D1FB96127F1295C78A6F8F2861A17A35B197AF91109C0E5CC5C'},
            @{version='5.0.20059';bytes=1419347;sha256='7271136FCA0F57265959DF027078A6E3EFFD6836A77938C65189CA9327DD611B'})){
            $p.candidate=$opponent;$refused=$false
            try{Invoke-Expression $gate[0].Extent.Text}catch{$refused=$_.Exception.Message-ceq'wrong public predecessor or frozen successor'}
            Require $refused 'wrong candidate identity admitted'
          }
          $MIR_MOD='more-infinite-research';$FIXTURE_MOD='mir-fixture-mir5-scripted-effects-space-age-removal';$HELPER_MOD='mir-worker-storage-preparation'
          $root=$env:MIR_TEST_ROOT;$sourcePath=Join-Path $root 'source-template.json'
          $source=@{path='more-infinite-research_5.0.20058.zip';version='5.0.20058';sha256=('A'*64)}
          $target=@{path='more-infinite-research_5.0.20059.zip';version='5.0.20059';sha256=('B'*64)}
          $first=@{source='fixture-018';archive=@{path=($FIXTURE_MOD+'_0.1.8.zip');version='0.1.8';sha256=('C'*64)}}
          $next=@{source='fixture-019';archive=@{path=($FIXTURE_MOD+'_0.1.9.zip');version='0.1.9';sha256=('D'*64)}}
          $helper=@{path=($HELPER_MOD+'_0.1.2.zip');sha256=('E'*64)}
          $profile=@{schema=1;kind='scripted-effects-space-age-removal-unbound';target='f200';factorio_line='2.0';settings_mode='Defaults';engine=@{version='2.0.77';sha256=('F'*64)};
            mods=@(@{name='base';version='2.0.77';enabled=$true},@{name='space-age';version='2.0.77';enabled=$true},@{name=$MIR_MOD;version='5.0.20058';enabled=$true},@{name=$FIXTURE_MOD;version='0.1.8';enabled=$true});
            archive_sha256=@{($source.path)=$source.sha256;($first.archive.path)=$first.archive.sha256}}
          [IO.File]::WriteAllText($sourcePath,($profile|ConvertTo-Json -Depth 12));$original=Sha $sourcePath
          $p=@{source_profile=@{path=$sourcePath};repo='repo';library='library';engine=@{path='engine'};legs=@{}}
          $save=Join-Path $root 'protected.zip';[IO.File]::WriteAllBytes($save,[byte[]]@(1,2,3));$protected=@{path=$save;sha256=Sha $save}
          $settingsFile=Join-Path $root 'recovered-startup.dat';[IO.File]::WriteAllBytes($settingsFile,[byte[]]@(2,0,0,0,77,0,0,0,0));$settings=@{path=$settingsFile;sha256=Sha $settingsFile}
          $matrix=@(
            @('source',$source,$first,$null,$true,'5.0.20058','0.1.8','A','C'),
            @('absence',$target,$first,$helper,$false,'5.0.20059','0.1.8','B','C'),
            @('return',$target,$first,$helper,$true,'5.0.20059','0.1.8','B','C'),
            @('helper-free',$target,$next,$null,$true,'5.0.20059','0.1.9','B','D'),
            @('paid-source',$source,$next,$null,$true,'5.0.20058','0.1.9','A','D'),
            @('opposition',$target,$next,$helper,$false,'5.0.20059','0.1.9','B','D'))
          foreach($case in $matrix){
            $role,$archive,$fixture,$h,$sa,$mirVersion,$fixtureVersion,$mirHash,$fixtureHash=$case
            $selectedSettings=if($role-ceq'source'){$null}else{$settings}
            $path=Write-Profile $role $archive $fixture $h $sa $root $selectedSettings
            $actual=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json -AsHashtable
            $mods=@{};foreach($row in $actual.mods){$mods[$row.name]=$row}
            Require ($mods[$MIR_MOD].version-ceq$mirVersion-and$mods[$FIXTURE_MOD].version-ceq$fixtureVersion-and$mods['space-age'].enabled-eq$sa) "wrong role selection $role"
            Require ($actual.archive_sha256[($MIR_MOD+'_'+$mirVersion+'.zip')]-ceq($mirHash*64)-and$actual.archive_sha256[($FIXTURE_MOD+'_'+$fixtureVersion+'.zip')]-ceq($fixtureHash*64)) "wrong role archive authority $role"
            Require ($actual.archive_sha256.Count-eq$(if($h){3}else{2})-and$mods.ContainsKey($HELPER_MOD)-eq($null-ne$h)) "extra or absent helper $role"
            if($h){Require ($actual.archive_sha256[($HELPER_MOD+'_0.1.2.zip')]-ceq('E'*64)) 'wrong helper hash'}
            if($selectedSettings){Require ($actual.kind-ceq'scripted-effects-space-age-removal-protected'-and$actual.settings_mode-ceq'File'-and$actual.settings_sha256-ceq$settings.sha256) "wrong recovered settings $role"}
            else{Require ($actual.settings_mode-ceq'Defaults'-and-not$actual.ContainsKey('settings_sha256')) 'fresh source settings changed'}
            $p.legs[$role]=@{control=('control-'+$role);storage=@{path=('storage-'+$role);sha256=('F'*64)}}
            $argsForLeg=Leg-Args $role $archive $fixture $path @{library_lock='mock-owned-lock'} $(if($role-ceq'source'){$null}else{$protected}) $selectedSettings
            Require ($argsForLeg.ExpectedMIRArchiveSha256-ceq($mirHash*64)-and$argsForLeg.ProfilePath-ceq$path-and$argsForLeg.FixtureSources[0]-ceq$fixture.source-and$argsForLeg.Headless) "wrong native arguments $role"
            Require ($argsForLeg.ContainsKey('InputSavePath')-eq($role-cne'source')) "wrong protected input binding $role"
            Require ($argsForLeg.ContainsKey('SettingsPath')-eq($role-cne'source')) "wrong settings binding $role"
            if($selectedSettings){Require ($argsForLeg.SettingsPath-ceq$settings.path-and$argsForLeg.SettingsSha256-ceq$settings.sha256) 'settings input differs'}
          }
          foreach($pair in @(@($protected,$null),@($null,$settings),@($protected,@{path=$settingsFile;sha256=('A'*64)}))){
            $refused=$false;try{Leg-Args 'absence' $target $first $path @{library_lock='mock-owned-lock'} $pair[0] $pair[1]|Out-Null}catch{$refused=$true}
            Require $refused 'unsafe settings/protected pairing admitted'
          }
          Require ((Sha $sourcePath)-ceq$original) 'source profile mutated'
        '''
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(["pwsh", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
                text=True, capture_output=True, check=False, env=dict(os.environ,
                    MIR_TEST_CONTROLLER=str(controller), MIR_TEST_ROOT=root))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_highest_eligible_level_is_global_not_per_force_or_enemy(self):
        self.lua.execute('''
          local game, difficulty = mock_game(2, {
            alpha = force("alpha", 3), beta = force("beta", 5),
            enemy = force("enemy", 99), neutral = force("neutral", 70)
          })
          local state, facts = spoilage.reconcile(game, {
            enabled = true, per_level_percent = 10
          }, nil)
          -- completed levels are 2 and 4; enemies and neutral do not contribute.
          assert(facts.active and facts.effective_level == 4)
          assert(close(difficulty.spoil_time_modifier, 2 * (1.1 ^ 4)))
          assert(close(state.baseline, 2) and close(state.applied_multiplier, 1.1 ^ 4))
          assert(close(state.last_applied_value, difficulty.spoil_time_modifier))
        ''')

    def test_external_global_write_is_rebased_but_reported_as_ambiguous(self):
        self.lua.execute('''
          local game, difficulty = mock_game(3, {alpha = force("alpha", 3)})
          local state, first = spoilage.reconcile(game, {
            enabled = true, per_level_percent = 10
          }, nil)
          assert(not first.external_write_ambiguous and close(difficulty.spoil_time_modifier, 3.63))

          -- This is an opponent write to the shared native aggregate. MIR can
          -- preserve the observed value through its own old multiplier, but
          -- cannot attribute who wrote it or reconstruct independent offsets.
          difficulty.spoil_time_modifier = 10
          local rebased, facts = spoilage.reconcile(game, {
            enabled = true, per_level_percent = 10
          }, state)
          assert(facts.external_write_ambiguous and close(rebased.baseline, 10 / 1.21))
          assert(close(difficulty.spoil_time_modifier, 10))
          assert(close(rebased.last_applied_value, 10) and close(rebased.applied_multiplier, 1.21))
        ''')

    def test_disable_restores_once_then_readdition_captures_new_baseline(self):
        self.lua.execute('''
          local game, difficulty = mock_game(4, {alpha = force("alpha", 2)})
          local state = spoilage.reconcile(game, {enabled = true, per_level_percent = 10}, nil)
          assert(close(difficulty.spoil_time_modifier, 4.4))
          local writes_before_disable = difficulty.writes

          local cleared, stopped = spoilage.reconcile(game, {enabled = false}, state)
          assert(cleared == nil and stopped.restored and not stopped.active)
          assert(close(difficulty.spoil_time_modifier, 4) and difficulty.writes == writes_before_disable + 1)
          local writes_after_restore = difficulty.writes
          local still_empty, again = spoilage.reconcile(game, {enabled = false}, cleared)
          assert(still_empty == nil and not again.restored and not again.active)
          assert(difficulty.writes == writes_after_restore)

          difficulty.spoil_time_modifier = 8
          local reapplied, active = spoilage.reconcile(game, {enabled = true, per_level_percent = 10}, nil)
          assert(active.active and close(reapplied.baseline, 8))
          assert(close(difficulty.spoil_time_modifier, 8.8))
        ''')

    def test_disable_never_overwrites_an_observed_foreign_value(self):
        self.lua.execute('''
          local game, difficulty = mock_game(5, {alpha = force("alpha", 2)})
          local state = spoilage.reconcile(game, {enabled = true, per_level_percent = 10}, nil)
          difficulty.spoil_time_modifier = 17
          local writes = difficulty.writes
          local cleared, stopped = spoilage.reconcile(game, {enabled = false}, state)
          assert(cleared == nil and stopped.external_write_ambiguous and not stopped.restored)
          assert(difficulty.spoil_time_modifier == 17 and difficulty.writes == writes)
        ''')

    def test_unavailable_removal_property_retains_state_for_real_active_readdition(self):
        self.lua.execute('''
          local active_game, active_difficulty = mock_game(4, {alpha = force("alpha", 2)})
          local state = spoilage.reconcile(active_game, {enabled = true, per_level_percent = 10}, nil)
          assert(close(active_difficulty.spoil_time_modifier, 4.4))

          local unavailable = setmetatable({}, {
            __index = function(_, key)
              if key == "spoil_time_modifier" then error("Space Age native property is absent") end
            end,
            __newindex = function(_, key)
              error("unavailable native property was written: " .. tostring(key))
            end
          })
          local retained, removed = contribution.try_retire(
            {difficulty_settings = unavailable}, state, "space-age-removed")
          assert(retained == state and removed.unavailable_native_property and not removed.restored)

          -- Re-addition uses the actual active reconcile path. A changed
          -- native value is rebased, not overwritten from stale state.
          local readded_game, readded_difficulty = mock_game(7, {alpha = force("alpha", 2)})
          local reapplied, facts = spoilage.reconcile(readded_game,
            {enabled = true, per_level_percent = 10}, retained)
          assert(facts.active and facts.external_write_ambiguous)
          assert(close(reapplied.baseline, 7 / 1.1) and close(readded_difficulty.spoil_time_modifier, 7))
        ''')

    def test_known_published_bucket_shape_has_no_schema_and_remains_usable(self):
        self.lua.execute('''
          local game, difficulty = mock_game(2.42, {alpha = force("alpha", 3)})
          -- Exact known 4.7 contribution fields: no schema/version wrapper.
          local old_bucket = {
            baseline = 2, effective_level = 2, applied_multiplier = 1.21,
            last_applied_value = 2.42
          }
          local state, facts = spoilage.reconcile(game, {
            enabled = true, per_level_percent = 10
          }, old_bucket)
          assert(state == old_bucket and state.schema == nil and facts.active)
          assert(close(difficulty.spoil_time_modifier, 2.42))
          assert(state.effective_level == 2 and close(state.applied_multiplier, 1.21))
        ''')

    def test_published_modifier_clamps_and_retirement_tolerance_remain_explicit(self):
        self.lua.execute('''
          -- All four retained published source variants clamp to .01..100
          -- and use a 1e-6 comparison; this is default 1% research, not a new
          -- foreign-contribution attribution rule.
          local game, difficulty = mock_game(99, {alpha = force("alpha", 100)})
          local state = spoilage.reconcile(game, {enabled=true,per_level_percent=1}, nil)
          assert(difficulty.spoil_time_modifier==100 and state.baseline==99,
            "published upper modifier clamp or original baseline was lost")
          assert(close(state.applied_multiplier,100/99))
          local writes = difficulty.writes
          local cleared, stopped = spoilage.reconcile(game, {enabled=false}, state)
          assert(cleared==nil and stopped.restored and difficulty.spoil_time_modifier==99
            and difficulty.writes==writes+1,
            "a clamped contribution must restore its original baseline once")

          game, difficulty = mock_game(.01, {alpha = force("alpha", 2)})
          local old_bucket = {baseline=.01,applied_multiplier=1.01,last_applied_value=.0101}
          local rebased, facts = spoilage.reconcile(game,
            {enabled=true,per_level_percent=1}, old_bucket)
          assert(rebased==old_bucket and facts.external_write_ambiguous
            and rebased.baseline==.01 and close(difficulty.spoil_time_modifier,.0101),
            "published lower rebase clamp was lost")

          assert(contribution.nearly_equal(1e-6,2e-6)
            and not contribution.nearly_equal(1e-6,4e-6),
            "published inclusive 1e-6 comparison changed")
          for _, delta in ipairs{.5e-6,-.5e-6,2e-6,-2e-6} do
            local current = 2.02+delta
            game, difficulty = mock_game(current, {alpha = force("alpha", 2)})
            old_bucket = {baseline=2,applied_multiplier=1.01,last_applied_value=2.02}
            writes = difficulty.writes
            cleared, stopped = spoilage.reconcile(game, {enabled=false}, old_bucket)
            assert(cleared==nil and not stopped.active)
            if math.abs(delta)<1e-6 then
              assert(stopped.restored and not stopped.external_write_ambiguous
                and difficulty.spoil_time_modifier==2 and difficulty.writes==writes+1,
                "published near-own value should restore once")
            else
              assert(not stopped.restored and stopped.external_write_ambiguous
                and difficulty.spoil_time_modifier==current and difficulty.writes==writes,
                "an observed foreign value outside tolerance must stay untouched")
            end
          end
        ''')

    def test_source_has_no_registration_settings_storage_or_retired_runtime_imports(self):
        source = (ROOT / "source/runtime/spoilage.lua").read_text(encoding="utf-8")
        self.assertEqual(source.count("require("), 1)
        self.assertIn('require("runtime.spoilage_contribution")', source)
        self.assertNotIn("script.on_", source)
        self.assertNotIn("storage.", source)
        self.assertNotIn("prototypes.mir", source)
        self.assertNotIn("Generator", source)
        contribution = (ROOT / "source/runtime/spoilage_contribution.lua").read_text(encoding="utf-8")
        self.assertNotIn("require(", contribution)
        self.assertNotIn("script.on_", contribution)
        self.assertNotIn("storage.", contribution)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lua-runtime-dir", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lua_runtime_dir.resolve(strict=True)))
    from lupa.lua52 import LuaRuntime
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(SpoilageTests))
    sys.exit(0 if result.wasSuccessful() else 1)
