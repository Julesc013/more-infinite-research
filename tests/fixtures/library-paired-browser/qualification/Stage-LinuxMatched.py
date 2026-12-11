"""Prepare an exact private F200 .60 matched Linux Library cohort; never launch."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import zipfile

PRIOR = Path("/home/shared/Projects/Factorio/MIR/.task-builds/linux-write-storage-gunmetal-r01/build/w/library-paired-gunmetal-r01/build/p/library-current-matched-gunmetal-r01")
PRIOR_FIXED = PRIOR.with_name("mir533-family-selector-scored-gunmetal-r01")
FIXED = Path("/home/jules/.local/state/mir/qualification/mir523-editor-cold-r02/checkout/build/p/mir-library-fixed-restart-controls-gunmetal-r01")
BASELINE = "F3943EB4D69CCDAC41BD9F922AD03A5C78F34F22D8E7FA5A88A7A658AB1010B7"
ENGINE = "09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3"
CANDIDATE = "D168AF32E49BA4B60623908438A504671B851BE7C5003DBB3E9A97391F49283A"
SOURCE = "62c45cc650802f60f77ac7633bdc9771ec2c21ae"
TREE = "82c05f2d1e30ebcc0bf3e6927aca77458f8b02da"
CANDIDATE_PATH = Path("/mnt/files/mir5-native/mir560-candidate-freeze-r01/frozen/more-infinite-research_5.0.20060.zip")
INVENTORY = CANDIDATE_PATH.with_name("MIR5ReleaseAssetInventoryV1.json")
INVENTORY_SHA = "3FE2E81BA626B838A29A2ED6AC5D7B8FECC8494C70ABEC3EC0CF745762669098"
FIXED_SAVE = PRIOR_FIXED / "fixed-restart.zip"
FIXED_SAVE_SHA = "41787E53D918ED07A78566405FCCEA0A151330683631EB077E06183E3FC1C225"
FIXED_ACTOR = {"path": str(PRIOR_FIXED / "fixtures/paired/control.lua"),
               "sha256": "3F9AD27243E20A4F93877D3CFFEA7DBB4D0A18DFDB69D8D803F63BDC2D34CE18"}
PRIOR_ACTOR_OWNER = {"path": str(PRIOR_FIXED / "Invoke-MultiplayerSession.ps1"),
                     "sha256": "51EE326720F8F957FB7B4DDF61A83E5430DFB5DAD6EFBAC2751C41086967C018"}
PLACEMENT_BASIS = {
    "isolated_client_review": "https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7443859181",
    "actual_diagnostic": "https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7444536759",
    "full_prior_kit": "https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7447752251",
    "independent_full_kit_review": "https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7447768225",
    "actual_full_result": "https://github.com/Julesc013/more-infinite-research/issues/446#issuecomment-7449275652",
}
PRIOR_INPUT = "8AF88A9A95FC8497096DC10AA8BDBFC114FF1478F49CE743551271E9F4CD50F7"
PRIOR_OWNER = "BC8AF7C8B35937441708F94E5A1A18A3E64478A060EA5A70BAF9FE4533CABD99"
SERVER_ALLOCATOR = {"path": "/usr/lib/x86_64-linux-gnu/libjemalloc.so.2",
                    "sha256": "51952FFE97354B56197C9B765582023D435CFBE1930B0C03B778BDB5FAA1FFF5",
                    "bytes": 843416, "scope": "all-six"}
SERVER_EXECUTION_BASIS = {
    "archive": "/mnt/files/mir5-native/mir538-aa-search-fix-jules-r02/verified-warmup-and-fixture-refusal.zip",
    "member": "dispatch-results/01-warmup-published-thread.tsv",
    "sha256": "7AC6B338DD22A6C0CB6210DB6522EF9F6CE49067EAA856CDC0051DCF4E13478B",
    "actual_pid_tid": 3519022,
}
RESERVE = 3 * 2**30
STAGE_PEAK = 64 * 2**20
TERMINAL_PEAK = 64 * 2**20
RETAINED_CASE_PEAK = 64 * 2**20
JOB = "mir560-f200-library-matched-jules-r02"
SPOOL = Path.home() / ".local/state/mir/cap523-native-dispatch-spool-r01/state"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest().upper()


def pin(path):
    path = Path(path)
    return {"path": str(path), "sha256": sha(path), "bytes": path.stat().st_size}


def check(path, expected):
    require(Path(path).is_file() and sha(path) == expected, f"pinned input differs: {path}")


def write(path, body):
    with path.open("x", encoding="utf8", newline="\n") as stream:
        if isinstance(body, str):
            stream.write(body)
        else:
            json.dump(body, stream, indent=2, allow_nan=False)
            stream.write("\n")
    return pin(path)


def replace_once(text, old, new):
    require(text.count(old) == 1, "retained controller declaration differs: " + old[:100])
    return text.replace(old, new)


def controller(body):
    body = replace_once(body, "'agents'", "'jules'")
    body = replace_once(body, "git -C $repo status --porcelain --untracked-files=no", "git -C $repo status --porcelain")
    body = replace_once(body, "  checkout = $repo", "  checkout = $packet.display_checkout")
    body = replace_once(body, ". $packet.archive_helpers.path", """. $packet.archive_helpers.path
. (Join-Path $repo 'tools/lib/compatibility/NativeArchiveLease.ps1')
Assert-Pair ($packet.server_allocator_helper.path -ceq (Join-Path $repo 'tools/lib/validation/LinuxLibraryServerAllocator.ps1')) 'allocator helper path differs'
Require-Hash $packet.server_allocator_helper.path $packet.server_allocator_helper.sha256
. $packet.server_allocator_helper.path
Require-Hash $packet.calibration_restart.path $packet.calibration_restart.sha256
Require-Hash $packet.fixed_first_open_actor.path $packet.fixed_first_open_actor.sha256
Require-Hash $packet.prior_actor_owner.path $packet.prior_actor_owner.sha256
Require-Hash $packet.placement.path $packet.placement.sha256
Require-Hash $packet.candidate_inventory.path $packet.candidate_inventory.sha256
$allocator=Get-MIRLinuxLibraryServerAllocatorBinding -Descriptor $packet.server_allocator -FixtureCase library-paired-browser -EngineSha256 $packet.engine_sha256 -PrivateDisplays $true -CollectMemory $true -CollectLifetimePeaks $true
Assert-Pair ($allocator.scope -ceq 'all-six') 'prior process-local allocator scope differs'
Assert-Pair ($env:LP_NUM_THREADS -ceq '1') 'one software-renderer worker required'""")
    body = replace_once(body, "if ($CheckOnly) {\n", """if ($CheckOnly) {
  foreach ($arm in @('published','candidate')) {
    $selection= & (Join-Path $repo 'tools/Invoke-MultiplayerFixture.ps1') -FixtureCase library-paired-browser -ValidateSelectionOnly -FactorioBin $packet.engine -ProfilePath $packet.profiles[$arm].path -ExpectedMIRArchiveSha256 $packet[$arm].sha256 -RepoRoot $repo
    Assert-Pair ($selection.status -ceq 'validated-selection-only') 'exact arm selection refused'
  }
""")
    body = replace_once(body, "$journal = [Collections.Generic.List[object]]::new()", "$lease = $null")
    start = body.index("  Use-LibraryLock {\n")
    stop = body.index("  foreach ($case", start)
    body = body[:start] + """  $sources = @(foreach ($input in $ownedInputs) {
    @{file_name=(Split-Path -Leaf $input.path);source_path=$input.path;sha256=$input.sha256}
  })
  $lease = Start-MIRNativeArchiveLease -LibraryDirectory $library -OutputRoot $packet.archive_stage -ArchiveSources $sources -MoveStagedArchives
""" + body[stop:]
    body = replace_once(body, "    Assert-MIRLibraryIdle -WaitMilliseconds 0\n", "")
    body = replace_once(body, "      RepoRoot=$repo\n", "      RepoRoot=$repo; LibraryLock=$lease.library_lock\n")
    body = replace_once(body, "    $outcome = & (Join-Path $repo 'tools/Invoke-MultiplayerFixture.ps1') @arguments", """    if ($case.phase -ceq 'control') {
      $arguments.CalibrationRestartSave=$packet.calibration_restart.path
      $arguments.CalibrationRestartSha256=$packet.calibration_restart.sha256
    }
    $arguments.LinuxServerAllocator=$allocator
    $placementRoot=Join-Path $executionRoot $case.id
    $null=New-Item -ItemType Directory -Path $placementRoot
    $stop=Join-Path $placementRoot 'stop'
    $ready=Join-Path $placementRoot 'ready'
    $placement=Join-Path $placementRoot 'placement.json'
    $monitor=Start-Process -FilePath $packet.python -ArgumentList @('-B',$packet.placement.path,'--owner',[string]$PID,'--session',(Join-Path $packet.data "$($case.id)/session"),'--engine',$packet.engine,'--stop',$stop,'--ready',$ready,'--result',$placement,'--placement-mode','prior-rank1','--server-allocator',$allocator.path,'--allocator-sha256',$allocator.sha256,'--allocator-bytes',[string]$allocator.bytes,'--allocator-scope',$allocator.scope) -PassThru
    try {
      $deadline=[DateTime]::UtcNow.AddSeconds(10)
      while (-not (Test-Path -LiteralPath $ready)) {
        Assert-Pair (-not $monitor.HasExited -and [DateTime]::UtcNow -lt $deadline) 'placement watcher did not become ready'
        Start-Sleep -Milliseconds 25
      }
      $outcome = & (Join-Path $repo 'tools/Invoke-MultiplayerFixture.ps1') @arguments
    } finally {
      [IO.File]::WriteAllText($stop,'stop')
      Assert-Pair ($monitor.WaitForExit(10000)) 'placement watcher did not close'
    }
    Assert-Pair ($monitor.ExitCode -eq 0 -and (Get-Content -LiteralPath $placement -Raw | ConvertFrom-Json).status -ceq 'passed') 'actual role-specific native update placement/allocator gate failed'""")
    body = replace_once(body, "    $session = Join-Path $packet.data \"$($case.id)/session\"", '''    # Each completed case remains available for independent scoring. Account for
    # its actual retained allocation before allowing the next full native case.
    $retention=@(); [int64]$retainedBytes=0
    foreach($phase in @('preparation','session')){
      $storage=Get-Content -LiteralPath $layout[$phase].path -Raw|ConvertFrom-Json -AsHashtable
      foreach($role in @('control','data')){
        $row=@($storage.roots|Where-Object role -CEQ $role)[0]
        $used=Get-MIRLinuxWriteUsage -Path $row.path -Role $role
        $retainedBytes += [int64][Math]::Max($used.usage.bytes,$used.usage.allocated_bytes)
        $retention+=@{phase=$phase;role=$role;usage=$used.usage;path=$row.path}
      }
    }
    Write-Json (Join-Path $placementRoot 'retention.json') @{case=$case.id;retained_bytes=$retainedBytes;limit_bytes=$packet.storage_basis.retained_case_peak_bytes;roots=$retention}
    Assert-Pair ($retainedBytes-le [int64]$packet.storage_basis.retained_case_peak_bytes) 'completed Library case exceeds retained allocation'
    $session = Join-Path $packet.data "$($case.id)/session"''')
    body = replace_once(body, "    & $packet.python -B $measure case", """    if ($case.phase -ceq 'control') {
      $closed = Get-Content -LiteralPath (Join-Path $session 'session.json') -Raw | ConvertFrom-Json -AsHashtable
      Assert-Pair ($closed.restart_save_sha256 -ceq $packet.calibration_restart.sha256 -and
        $closed.calibration_restart.input_sha256 -ceq $packet.calibration_restart.sha256) 'fixed published restart differed'
    }
    & $packet.python -B $measure case""")
    body = replace_once(body, "  if ($LASTEXITCODE -ne 0) { throw 'Linux comparison evidence did not close' }", """  if ($LASTEXITCODE -ne 0) { throw 'Linux comparison evidence did not close' }
  $comparison=Get-Content -LiteralPath (Join-Path $executionRoot 'comparison.json') -Raw | ConvertFrom-Json -AsHashtable
  Assert-Pair ($comparison.status -ceq 'within-declared-limits' -and $comparison.comparisons.Count -eq 32 -and $comparison.growth.Count -eq 6) 'declared Library performance criteria failed'
  $terminalBytes=[int64](Get-ChildItem -LiteralPath $executionRoot -Recurse -Force -File | Measure-Object Length -Sum).Sum
  Assert-Pair ($terminalBytes+2MB-le [int64]$packet.storage_basis.terminal_peak_new_bytes) 'Library terminal evidence exceeds admitted peak'
  Require-Hash $packet.calibration_restart.path $packet.calibration_restart.sha256""")
    body = replace_once(body, """    $restoration = @(Use-LibraryLock {
      foreach ($item in $journal) { Restore-Owned $item }
      foreach ($item in $before) { Assert-State $item 'shared library readback' }
    })""", """    if ($null -ne $lease) { $restoration = @(Complete-MIRNativeArchiveLease -Lease $lease) }
    foreach ($item in $before) { Assert-State $item 'shared library readback' }""")
    return body


def mount(root):
    root = Path(root)
    while not root.exists():
        root = root.parent
    out = subprocess.check_output(["findmnt", "-J", "-T", str(root), "-o", "ID,MAJ:MIN,TARGET,FSTYPE"], text=True)
    item, = json.loads(out)["filesystems"]
    return dict(mount_id=int(item["id"]), device=item["maj:min"], mount_point=item["target"], filesystem_type=item["fstype"])


def storage_plan(output, data, library, phase, reserve):
    budgets = {"preparation": (8, 96, 8), "session": (16, 480, 8)}[phase]
    roots = [{"role": role, "path": str(path), "peak_new_bytes": budget * 2**20,
              "reserve_bytes": reserve, **mount(path)}
             for role, path, budget in zip(("control", "data", "library"), (output, data, library), budgets)]
    return {"schema": 1, "execution_account": "jules", "roots": roots}


def fixed_first_open_actor(canonical):
    # Exact retained prior actor, not a new timing action or editable second fixture.
    # Refuse if anything except the known three fixed-tick lines differs.
    anchor = b'    if state.phase == "awaiting-clients" then\n      start_initial(state)\n'
    require(canonical.count(anchor) == 1, "canonical paired first-open boundary differs")
    fixed = canonical.replace(anchor, b'    if state.phase == "awaiting-clients" then\n'
        b'      if game.tick < 6000 then return end\n'
        b'      if game.tick ~= 6000 then fail("clients were not ready at the fixed first-open tick") end\n'
        b'      log("[MIR5_LIBRARY_FIXED_FIRST_OPEN_TICK] " .. tostring(game.tick))\n'
        b'      start_initial(state)\n')
    check(FIXED_ACTOR["path"], FIXED_ACTOR["sha256"])
    require(fixed == Path(FIXED_ACTOR["path"]).read_bytes(), "retained fixed-first-open actor has other differences")
    return fixed


def project_fixture(repo, stage, packet, role, validate_only=False):
    item = packet["fixtures"][role]
    archived = Path(item["archive"]["path"])
    check(archived, item["archive"]["sha256"])
    root = stage / "fixtures" / role
    if not validate_only:
        root.mkdir(parents=True, exist_ok=False)
    fixture = repo / "tests/fixtures/library-paired-browser"
    destination = stage / "archives" / archived.name
    with zipfile.ZipFile(archived) as old:
        members = old.infolist()
        mapping = {}
        for member in members:
            name = Path(member.filename).name
            body = old.read(member)
            if role == "paired":
                replacement = (fixture / name).read_bytes()
                require(name == "candidate-archives.lua" or replacement == body, f"paired workload changed: {name}")
                if name == "control.lua":
                    replacement = fixed_first_open_actor(replacement)
                body = replacement
            elif role == "arm-mir5":
                replacement = (fixture / "arm-mir5" / ("info-560.json" if name == "info.json" else "settings-updates-retained.lua")).read_bytes()
                require(name == "info.json" or replacement == body, "candidate selector settings differ")
                body = replacement
            elif role == "arm-published":
                require((fixture / "arm-published" / ("info.json" if name == "info.json" else "settings-updates-retained.lua")).read_bytes() == body, "published selector changed")
            mapping[member.filename] = body
            if not validate_only:
                with (root / name).open("xb") as stream:
                    stream.write(body)
        if validate_only:
            return None
        if role == "arm-published":
            shutil.copyfile(archived, destination)
        elif role != "observer":
            with zipfile.ZipFile(destination, "x", compression=zipfile.ZIP_DEFLATED) as output:
                for member in members:
                    output.writestr(copy.copy(member), mapping[member.filename])
        else:
            destination = archived
    return {"source": str(root), "archive": pin(destination)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--terminal", required=True, type=Path)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    stage = repo / "build/p" / JOB
    require(subprocess.check_output(["id", "-un"], text=True).strip() == "jules", "wrong native execution account")
    require(args.data == Path.home() / ".local/state/mir/native-data" / JOB and args.terminal == Path.home() / ".local/state/mir/native-dispatch-results" / JOB, "unadmitted output locator")
    require(all(p.resolve() == p for p in (stage, args.data, args.terminal)), "output path identity differs")
    require(mount(args.data)["filesystem_type"] == "ext4", "private display requires native Unix socket and permission semantics")
    require(subprocess.check_output(["systemctl", "--user", "show", "mir-native.service", "-p", "MainPID", "--value"], text=True).strip() == "0", "native service active")
    require(not any((SPOOL / (name + ".json")).exists() for name in ("pending", "running", "intent", "hold")), "functional dispatcher not idle")
    other = Path("/sys/fs/cgroup/user.slice/user-1001.slice/user@1001.service/app.slice/mir-native.service/cgroup.procs")
    require(not other.exists() or not other.read_text().strip(), "another account owns native execution")
    for name in ("factorio", "Xtigervnc"):
        require(subprocess.run(["pgrep", "-x", name], capture_output=True).returncode == 1, f"existing process: {name}")
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    require(not subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain"], text=True), "dirty runner")
    for revision in (head, SOURCE):
        require(subprocess.check_output(["git", "-C", str(repo), "rev-parse", revision + ":source"], text=True).strip() == TREE, "candidate player tree differs")
    require(all(not p.exists() for p in (stage, args.data, args.terminal)), "owned output already exists")
    check(PRIOR / "inputs.json", PRIOR_INPUT)
    check(PRIOR / "Invoke-LibraryMatched-Linux.ps1", PRIOR_OWNER)
    packet = json.loads((PRIOR / "inputs.json").read_bytes())
    old = copy.deepcopy(packet)
    for key, expected in (("published", BASELINE), ("engine", ENGINE)):
        path = packet[key]["path"] if key == "published" else packet[key]
        check(path, expected)
    check(CANDIDATE_PATH, CANDIDATE)
    allocator_path = Path(SERVER_ALLOCATOR["path"])
    require(allocator_path.resolve(strict=True) == allocator_path and
            pin(allocator_path) == {key: SERVER_ALLOCATOR[key] for key in ("path", "sha256", "bytes")}, "admitted actor allocator differs")
    check(PRIOR_ACTOR_OWNER["path"], PRIOR_ACTOR_OWNER["sha256"])
    require(not any(os.environ.get(name) for name in ("LD_PRELOAD", "MALLOC_CONF", "GLIBC_TUNABLES")),
            "inherited allocator control would change the declared cohort")
    with zipfile.ZipFile(SERVER_EXECUTION_BASIS["archive"]) as archive:
        actual_thread_trace = archive.read(SERVER_EXECUTION_BASIS["member"])
    require(hashlib.sha256(actual_thread_trace).hexdigest().upper() == SERVER_EXECUTION_BASIS["sha256"],
            "prior actual server thread observation differs")
    check(INVENTORY, INVENTORY_SHA)
    inventory = json.loads(INVENTORY.read_bytes())
    require(inventory["source"]["commit"] == SOURCE and inventory["source"]["source_tree"] == TREE and inventory["release"]["tag"] == "v5.0.60", "frozen inventory/source relation differs")
    candidate_rows = [row for row in inventory["assets"] if row["target"] == "f200"]
    require(len(candidate_rows) == 1 and candidate_rows[0]["name"] == CANDIDATE_PATH.name and candidate_rows[0]["version"] == "5.0.20060" and candidate_rows[0]["info"]["version"] == "5.0.20060" and candidate_rows[0]["bytes"] == CANDIDATE_PATH.stat().st_size and candidate_rows[0]["archive_sha256"].upper() == CANDIDATE, "frozen F200 asset relation differs")
    require(FIXED_SAVE.stat().st_size == 946031, "fixed restart size differs")
    check(FIXED_SAVE, FIXED_SAVE_SHA)
    for program in packet["readers"].values():
        check(program["path"], program["sha256"])
    for item in packet["fixtures"].values():
        check(item["archive"]["path"], item["archive"]["sha256"])
    check(packet["archive_helpers"]["path"], packet["archive_helpers"]["sha256"])
    for role in packet["fixtures"]:
        project_fixture(repo, stage, packet, role, validate_only=True)
    for item in packet["profiles"].values():
        check(item["path"], item["sha256"])
    owner = controller((PRIOR / "Invoke-LibraryMatched-Linux.ps1").read_text())
    # One case is admitted at a time. Each completed case is hard-bounded by
    # the retained-case limit before another can start (previous real arms
    # used <32 MiB; the earlier forecast was 48 MiB). Reserve the full peak of
    # one complete case AND every possible retained completed case separately.
    case_peaks = {}
    for case in packet["schedule"]:
        output = repo / "build/tmp" / (JOB + "-" + case["id"])
        case_peak = {}
        for phase in ("preparation", "session"):
            plan = storage_plan(output / phase, args.data / case["id"] / phase, packet["library"], phase, RESERVE)
            for item in plan["roots"]:
                point = item["mount_point"]
                case_peak[point] = case_peak.get(point, 0) + item["peak_new_bytes"]
        for point, peak in case_peak.items():
            case_peaks[point] = max(case_peaks.get(point, 0), peak)
    aggregate = dict(case_peaks)
    for point in {mount(args.data)["mount_point"], mount(stage)["mount_point"]}:
        aggregate[point] = aggregate.get(point, 0) + len(packet["schedule"])*RETAINED_CASE_PEAK
    for point, peak in ((mount(stage)["mount_point"], STAGE_PEAK), (mount(args.terminal)["mount_point"], TERMINAL_PEAK)):
        aggregate[point] = aggregate.get(point, 0) + peak
    require(all(shutil.disk_usage(point).free >= needed + RESERVE for point, needed in aggregate.items()), "full retained cohort exceeds free space")
    for locale in ("en", "de"):
        display_plan = json.loads((FIXED / f"display-{locale}.json").read_bytes())
        for key in ("xtigervnc", "xauth", "probe_display"):
            check(display_plan[key]["path"], display_plan[key]["sha256"])
    if args.validate_only:
        print(json.dumps({"status": "validated-input-pins", "head": head, "aggregate_bytes": aggregate, "native": False}))
        return
    stage.mkdir(parents=True, exist_ok=False)
    (stage / "archives").mkdir()
    (stage / "build/p").mkdir(parents=True)
    packet["source"] = packet["fixture_source_commit"] = head
    packet["runner"] = str(repo)
    packet["candidate_source"] = SOURCE
    packet["candidate_player_tree"] = TREE
    packet["candidate_inventory_sha256"] = INVENTORY_SHA
    packet["candidate_inventory"] = pin(INVENTORY)
    packet["data"] = str(args.data)
    packet["prior_storage_basis"] = old["storage_basis"]
    packet["storage_basis"] = {"planned_retained_bytes": aggregate, "one_active_case_peak_bytes": case_peaks, "retained_case_peak_bytes": RETAINED_CASE_PEAK, "disk_reserve_bytes": RESERVE, "stage_peak_new_bytes": STAGE_PEAK, "terminal_peak_new_bytes": TERMINAL_PEAK, "terminal_root": str(args.terminal)}
    packet["archive_stage"] = str(stage / "archives")
    packet["display_checkout"] = str(stage)
    packet["calibration_restart"] = pin(FIXED_SAVE)
    packet["fixed_first_open_actor"] = pin(FIXED_ACTOR["path"])
    packet["prior_actor_owner"] = pin(PRIOR_ACTOR_OWNER["path"])
    packet["placement_basis"] = PLACEMENT_BASIS
    packet["renderer_threads"] = 1
    packet["server_allocator"] = SERVER_ALLOCATOR
    packet["server_allocator_helper"] = pin(repo / "tools/lib/validation/LinuxLibraryServerAllocator.ps1")
    packet["owned_process_stat_reader"] = pin(repo / "tools/lib/validation/OwnedProcessMemorySampler.ps1")
    packet["server_execution_basis"] = SERVER_EXECUTION_BASIS
    packet["placement"] = pin(repo / "tests/fixtures/library-paired-browser/qualification/Observe-LinuxPlacement.py")
    packet["display_cli"] = str(repo / "tools/Invoke-LibraryLinuxDisplay.py")
    packet["display_cli_sha256"] = sha(packet["display_cli"])
    candidates = list((repo / "tools").rglob("LinuxLibraryDisplay.py"))
    require(len(candidates) == 1, "canonical display module not unique")
    packet["display_module_sha256"] = sha(candidates[0])
    for locale in ("en", "de"):
        plan = json.loads((FIXED / f"display-{locale}.json").read_bytes())
        for key in ("xtigervnc", "xauth", "probe_display"):
            check(plan[key]["path"], plan[key]["sha256"])
        role_root = stage / "build/p" / ("display-template-" + locale)
        role_root.mkdir()
        plan["role_root"] = str(role_root)
        packet["displays"][locale] = {"locale": locale, **write(stage / f"display-{locale}.json", plan)}
    packet["fixtures"] = {role: project_fixture(repo, stage, old, role) for role in old["fixtures"]}
    candidate = stage / "archives" / CANDIDATE_PATH.name
    shutil.copyfile(CANDIDATE_PATH, candidate)
    packet["candidate"] = pin(candidate)
    for arm in ("published", "candidate"):
        profile = json.loads(Path(old["profiles"][arm]["path"]).read_bytes())
        profile["mods"][2]["version"] = "4.7.20002" if arm == "published" else "5.0.20060"
        role = "arm-published" if arm == "published" else "arm-mir5"
        archives = [packet[arm], *(packet["fixtures"][r]["archive"] for r in ("paired", "observer", role))]
        profile["archive_sha256"] = {Path(item["path"]).name: item["sha256"] for item in archives}
        profile["scope"] = "Private .60 matched comparison, not a release or timing result."
        packet["profiles"][arm] = write(stage / f"profile-{arm}.json", profile)
    for case in packet["schedule"]:
        ident = case["id"]
        output = repo / "build/tmp" / (JOB + "-" + ident)
        packet["stages"][ident] = {"output": str(output)}
        for phase in ("preparation", "session"):
            plan = storage_plan(output / phase, args.data / ident / phase, packet["library"], phase, RESERVE)
            packet["stages"][ident][phase] = write(stage / f"{ident}-{phase}-storage.json", plan)
    controller_pin = write(stage / "Invoke-LibraryMatched-Linux.ps1", owner)
    packet_pin = write(stage / "inputs.json", packet)
    exit_reader = PRIOR / "Record-MIRGunmetalNativeExit.sh"
    check(exit_reader, "08EF4FADC5C918B564DEB4CEC2E8CA6BA2E088642AB1C80BA38BDEE7F30E1890")
    policy = write(stage / "timing-packet.json", {
        "kind": "MIRLibraryMatchedTimingV1", "inputs": packet_pin, "controller": controller_pin,
        "exit_reader": pin(exit_reader), "terminal": str(args.terminal), "data": str(args.data),
        "account": "jules", "controller_cpus": [0, 4], "actor_cpus": {"server": [1, 5], "client-en": [2, 6], "client-de": [3, 7]},
        "named_gameupdate_pool": {"server": 1, "client-en": 10, "client-de": 10},
        "measured_update_placement": {"server": "all threads on physical pair 1,5 from exec; actual process-main progress",
                                      "client-en": "lowest numeric GameUpdate TID alone on 2, renderer on 0, other threads on 6",
                                      "client-de": "lowest numeric GameUpdate TID alone on 3, renderer on 4, other threads on 7"},
        "server_execution_basis": SERVER_EXECUTION_BASIS,
        "placement_basis": PLACEMENT_BASIS,
        "fixed_first_open_actor": packet["fixed_first_open_actor"],
        "calibration_restart": packet["calibration_restart"],
        "prior_actor_owner": packet["prior_actor_owner"],
        "client_startup_cpus": list(range(8)),
        "server_allocator": SERVER_ALLOCATOR,
        "server_allocator_helper": packet["server_allocator_helper"],
        "owned_process_stat_reader": packet["owned_process_stat_reader"],
        "allocator_scope": "all six native server/client lifetimes; stock helper and display environments",
        "renderer_threads": 1, "exclusive": True, "native": False,
    })
    q = shlex.quote
    launch_inputs = (policy, controller_pin, packet_pin, pin(exit_reader), SERVER_ALLOCATOR,
                     packet["server_allocator_helper"], packet["owned_process_stat_reader"],
                     packet["fixed_first_open_actor"], packet["calibration_restart"], packet["prior_actor_owner"])
    hashes = "\n".join(item["sha256"] + "  " + item["path"] for item in launch_inputs)
    launch = """#!/usr/bin/bash
set -euo pipefail
test "$(id -un)" = jules
test "$(systemctl --user show mir-native.service -p MainPID --value)" = 0
other='/sys/fs/cgroup/user.slice/user-1001.slice/user@1001.service/app.slice/mir-native.service/cgroup.procs'
if [[ -e "$other" ]] && {{ [[ ! -r "$other" ]] || grep -q . "$other"; }}; then exit 1; fi
test -z "$(ps -C factorio,pwsh,lua,luac,Xtigervnc -o pid=)"
for label in pending running intent hold; do test ! -e "$HOME/.local/state/mir/cap523-native-dispatch-spool-r01/state/$label.json"; done
for version in 2.0 2.1; do
  library="/home/shared/Projects/Factorio/MIR/testmods/$version"
  test ! -e "$library/.mir-active-profile.json" && test ! -e "$library/.mir-library-preview-archive.json"
  test -f "$library/.mir-library.lock"
  flock -n "$library/.mir-library.lock" /bin/true
done
test ! -e {data} && test ! -e {terminal}
sha256sum --check --strict - <<'CHECKS'
{hashes}
CHECKS
exec /usr/bin/systemd-run --user --unit=mir-native --collect --property=Type=exec --property=MemoryMax=infinity --property=TasksMax=256 --property=RuntimeMaxSec=14400 --property=TimeoutStopSec=15 --property=KillMode=control-group --setenv=MIR_NATIVE_USE_HOST_MEMORY=1 --setenv=LP_NUM_THREADS=1 {stop_post} /usr/bin/taskset -c 0,4 /usr/bin/pwsh -NoProfile -NonInteractive -File {controller} -InputPath {inputs} -InputSha256 {input_hash} -TerminalRoot {terminal} -DispatchPacketSha256 {policy_hash}
""".format(data=q(str(args.data)), terminal=q(str(args.terminal)), hashes=hashes,
           stop_post=q("--property=ExecStopPost=/usr/bin/bash " + str(exit_reader) + " " + policy["sha256"]),
           controller=q(controller_pin["path"]), inputs=q(packet_pin["path"]), input_hash=packet_pin["sha256"],
           policy_hash=policy["sha256"])
    launcher = write(stage / "Launch-Timing.sh", launch)
    require(sum(p.stat().st_size for p in stage.rglob("*") if p.is_file()) <= STAGE_PEAK, "retained staging exceeded its admitted peak")
    print(json.dumps({"controller": controller_pin, "inputs": packet_pin, "policy": policy, "launcher": launcher, "terminal": str(args.terminal),
                      "account": "jules", "affinity": [0, 4], "renderer_threads": 1, "native": False,
                      "required": "review exact generated packet and arm selection; use sole governed timing lane; do not run alongside functional work"}, indent=2))


if __name__ == "__main__":
    main()
