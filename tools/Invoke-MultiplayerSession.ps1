# Shared guarded process lifecycle for the explicit private Library scenarios.
# It runs only under the governed native-probe parent. The parent prepares and
# validates the selected library, configs, and player-data files before calling
# this script. Spec fields: engine, engine_sha256, archive_library, workroot,
# seed_save, seed_sha256, server_config, server_settings, server_write_data,
# port, rcon_port, rcon_password, loopback_rcon, clients, expected_screenshots. Screenshot
# entries are absolute client write-data patterns: availability/initial/settled/rejoin/restart-*.png
# for each locale.
[CmdletBinding()]
param(
  [Parameter(Mandatory, ParameterSetName='session')][string]$SpecPath,
  [Parameter(ParameterSetName='session')][ValidatePattern('^[A-Fa-f0-9]{64}$')][string]$ExpectedSpecSha256,
  [Parameter(Mandatory, ParameterSetName='selfcheck')][switch]$SelfCheck,
  [Parameter(Mandatory, ParameterSetName='selfcheck')][string]$CheckFile,
  [Parameter(Mandatory, ParameterSetName='selfcheck')][string]$CheckDirectory,
  [Parameter(Mandatory, ParameterSetName='rconselfcheck')][switch]$RconSelfCheck,
  [Parameter(Mandatory, ParameterSetName='rconselfcheck')][int]$RconCheckPort,
  [Parameter(Mandatory, ParameterSetName='rconselfcheck')][string]$RconCheckPassword
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot 'lib/validation/OwnedProcessMemorySampler.ps1')
. (Join-Path $PSScriptRoot 'lib/validation/LinuxLibraryServerAllocator.ps1')
$loopbackRconHelper=(Join-Path $PSScriptRoot 'lib/validation/LoopbackRcon.ps1')

function Assert-Session([bool]$Condition, [string]$Message) {
  if (-not $Condition) { throw "[mir5-multiplayer-session] $Message" }
}
function Get-SessionHash([string]$Path) {
  (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant()
}
function Set-PairedBrowserCalibrationRestart([string]$RestartPath,[string]$GeneratedSha256,[hashtable]$Calibration) {
  $anchor=Resolve-BuildInput $Calibration.path 'Leaf' 'calibration restart input'
  Assert-Session (Test-SaveReady $anchor) 'calibration restart is not a readable save'
  Assert-Session ((Get-SessionHash $anchor) -ceq $Calibration.sha256) 'calibration restart input hash differs'
  Assert-Session ((Get-SessionHash $RestartPath) -ceq $GeneratedSha256) 'generated restart changed before calibration'
  $generated=Join-Path (Split-Path -Parent $RestartPath) 'calibration-generated-restart.zip'
  [IO.File]::Move($RestartPath,$generated,$false)
  [IO.File]::Copy($anchor,$RestartPath,$false)
  Assert-Session ((Get-SessionHash $generated) -ceq $GeneratedSha256 -and (Get-SessionHash $RestartPath) -ceq $Calibration.sha256) 'calibration restart copies differ'
  return [ordered]@{generated_save=$generated;generated_sha256=$GeneratedSha256;input_sha256=$Calibration.sha256}
}
function Get-ProcessMemoryObservationOptIn([hashtable]$Spec,[string]$FixtureCase) {
  $collect = $false
  if ($Spec.ContainsKey('process_memory_observations')) {
    Assert-Session ($Spec.process_memory_observations -is [bool]) 'process memory observation flag must be Boolean'
    $collect = [bool]$Spec.process_memory_observations
  }
  Assert-Session (-not $collect -or $FixtureCase -cin @('library-multiplayer','library-paired-browser')) 'process memory observations require a named Library fixture'
  return $collect
}
function Get-ProcessLifetimePeakOptIn([hashtable]$Spec,[string]$FixtureCase,[bool]$CollectMemory) {
  if (-not $Spec.ContainsKey('process_memory_lifetime_peaks')) { return $false }
  Assert-Session ($Spec.process_memory_lifetime_peaks -is [bool]) 'process lifetime peak flag must be Boolean'
  $requested = [bool]$Spec.process_memory_lifetime_peaks
  Assert-Session (-not $requested -or ($CollectMemory -and
    $FixtureCase -cin @('library-multiplayer','library-paired-browser'))) 'process lifetime peaks require opted-in Library memory observations'
  return $requested
}
function Test-Within([string]$Root, [string]$Path) {
  $relative = [IO.Path]::GetRelativePath($Root, $Path)
  return $relative -ne '..' -and -not $relative.StartsWith('..' + [IO.Path]::DirectorySeparatorChar) -and -not [IO.Path]::IsPathRooted($relative)
}
function Assert-NoReparse([string]$Path) {
  $item = Get-Item -LiteralPath $Path -Force
  while ($null -ne $item) {
    Assert-Session (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) "reparse point is not allowed: $($item.FullName)"
    $item = if ($item -is [IO.DirectoryInfo]) { $item.Parent } else { $item.Directory }
  }
}
function Resolve-Existing([string]$Path, [ValidateSet('Leaf','Container')][string]$Type, [string]$Label) {
  Assert-Session (-not [string]::IsNullOrWhiteSpace($Path) -and (Test-Path -LiteralPath $Path -PathType $Type)) "$Label is absent or has the wrong type"
  $resolved = (Resolve-Path -LiteralPath $Path).Path
  Assert-NoReparse $resolved
  return $resolved
}
function Resolve-BuildInput([string]$Path, [ValidateSet('Leaf','Container')][string]$Type, [string]$Label) {
  $resolved = Resolve-Existing $Path $Type $Label
  Assert-Session (Test-Within $buildRoot $resolved) "$Label is outside checkout build"
  return $resolved
}
function Resolve-PrivateDisplayCli([string]$Path) {
  # A historical caller may stage its admitted CLI beneath this session's
  # checkout build.  The current Linux route instead authenticates the
  # canonical repository CLI while its runtime checkout is the owned session
  # output root.  Do not admit another external executable merely because it
  # has a supplied digest.
  $resolved = Resolve-Existing $Path 'Leaf' 'private display CLI'
  if (Test-Within (Join-Path $repoRoot 'build') $resolved) { return $resolved }
  $canonical = Resolve-Existing (Join-Path $repoRoot 'tools/Invoke-LibraryLinuxDisplay.py') 'Leaf' 'canonical private display CLI'
  Assert-Session ($resolved -ceq $canonical) 'private display CLI is neither checkout build input nor canonical CLI'
  return $resolved
}
function Assert-PrivateDisplayProgramPins {
  $cli = Resolve-PrivateDisplayCli ([string]$linuxPrivateDisplays.display_cli)
  Assert-Session ((Get-SessionHash $cli) -ceq ([string]$linuxPrivateDisplays.display_cli_sha256).ToUpperInvariant()) 'private display CLI hash differs'
  $module = Resolve-Existing (Join-Path (Split-Path -Parent $cli) 'lib/validation/LinuxLibraryDisplay.py') 'Leaf' 'private display module'
  Assert-Session ((Get-SessionHash $module) -ceq ([string]$linuxPrivateDisplays.display_module_sha256).ToUpperInvariant()) 'private display module hash differs'
  return $cli
}
function Resolve-BuildOutput([string]$Path, [string]$Label) {
  Assert-Session (-not [string]::IsNullOrWhiteSpace($Path)) "$Label is absent"
  $full = [IO.Path]::GetFullPath($Path)
  Assert-Session (Test-Within $buildRoot $full) "$Label is outside checkout build"
  $parent = [IO.Path]::GetDirectoryName($full)
  while (-not (Test-Path -LiteralPath $parent)) {
    $next = [IO.Path]::GetDirectoryName($parent)
    Assert-Session ($next -ne $parent) "$Label has no existing parent"
    $parent = $next
  }
  [void](Resolve-BuildInput $parent 'Container' "$Label parent")
  return $full
}
function Assert-Under([string]$Root, [string]$Path, [string]$Label) {
  Assert-Session (Test-Within $Root $Path) "$Label is outside its declared root"
}
function Get-LinuxSessionWritePaths([hashtable]$Spec, [string]$SpecPath, [string]$Library) {
  $binding=$Spec.linux_write_storage
  Assert-Session ($IsLinux -and $Spec.ContainsKey('linux_private_displays') -and
    $binding -is [System.Collections.IDictionary] -and $binding.Count -eq 4) 'Linux session write binding differs'
  $sessionControl=Split-Path -Parent $SpecPath
  $preparationControl=Join-Path (Split-Path -Parent $sessionControl) 'preparation'
  $session=Read-MIRLinuxWriteStorage -Path $binding.session_plan -Sha256 $binding.session_sha256 -ControlRoot $sessionControl -LibraryRoot $Library -MaxNewOutputBytes 512MB -ActiveJobRoots
  $preparation=Read-MIRLinuxWriteStorage -Path $binding.preparation_plan -Sha256 $binding.preparation_sha256 -ControlRoot $preparationControl -LibraryRoot $Library -MaxNewOutputBytes 128MB -ActiveJobRoots
  $sessionRoot=($session.roots | Where-Object role -CEQ 'data').path
  $preparationRoot=($preparation.roots | Where-Object role -CEQ 'data').path
  Assert-Session (-not (Test-Within $sessionRoot $preparationRoot) -and
    -not (Test-Within $preparationRoot $sessionRoot)) 'preparation and session data roots must be disjoint'
  $seed=Join-Path $preparationRoot 'write-data/saves/seed.zip'
  Assert-Session ([string]$Spec.workroot -ceq $sessionRoot -and [string]$Spec.seed_save -ceq $seed) 'Linux session write or seed path differs'
  return [pscustomobject]@{root=$sessionRoot;seed=$seed}
}
function Test-SaveReady([string]$Path) {
  $stream = $null; $zip = $null
  try {
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None)
    $zip = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Read)
    return $zip.Entries.Count -gt 0
  } catch { return $false }
  finally {
    if ($null -ne $zip) { $zip.Dispose() }
    if ($null -ne $stream) { $stream.Dispose() }
  }
}
function Test-Png1280x720([string]$Path) {
  $stream = $null
  try {
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::None)
    if ($stream.Length -lt 36) { return $false }
    $bytes = [byte[]]::new(24); $read = $stream.Read($bytes, 0, $bytes.Length)
    if ($read -ne 24 -or (@($bytes[0..7]) -join ',') -cne '137,80,78,71,13,10,26,10') { return $false }
    if ([Text.Encoding]::ASCII.GetString($bytes, 12, 4) -cne 'IHDR') { return $false }
    $width = [int]$bytes[16] * 16777216 + [int]$bytes[17] * 65536 + [int]$bytes[18] * 256 + [int]$bytes[19]
    $height = [int]$bytes[20] * 16777216 + [int]$bytes[21] * 65536 + [int]$bytes[22] * 256 + [int]$bytes[23]
    # A complete native PNG ends with the zero-length IEND chunk and its CRC.
    $stream.Seek(-12, [IO.SeekOrigin]::End) | Out-Null
    $iend = [byte[]]::new(12)
    return $width -eq 1280 -and $height -eq 720 -and $stream.Read($iend, 0, $iend.Length) -eq 12 -and
      (@($iend) -join ',') -ceq '0,0,0,0,73,69,78,68,174,66,96,130'
  } catch { return $false }
  finally { if ($null -ne $stream) { $stream.Dispose() } }
}
function Assert-NoFatal([string]$Text, [string]$Label) {
  $fatal = [regex]::Match($Text, '(?im)^\s*\d+[.]\d+\s+Error\b|^Error while running event\b|\bException at tick\b|\bnon-recoverable error\b|^stack traceback:$|\bdesync(?:hronization)?\b')
  Assert-Session (-not $fatal.Success) "native fatal or desync in ${Label}: $($fatal.Value)"
}
function Close-ProcessMemoryObservation($Record) {
  if ($null -eq $processMemorySampler) { return }
  $property = $Record.PSObject.Properties['memory_observation']
  if ($null -ne $property -and $null -ne $property.Value) {
    Complete-MIROwnedProcessMemoryProcess -Sampler $processMemorySampler -Registration $property.Value
  }
}
function Complete-Record($Record) {
  if ($Record.closed) { return }
  Close-ProcessMemoryObservation $Record
  Assert-Session $Record.process.HasExited "cannot complete live process $($Record.name)"
  $Record.process.WaitForExit()
  $failure = $null
  try {
    foreach ($copy in @($Record.copy_tasks)) { $null = $copy.GetAwaiter().GetResult() }
  }
  catch { $failure = $_ }
  finally {
    foreach ($stream in @($Record.output_streams)) {
      try { $stream.Flush() } finally { $stream.Dispose() }
    }
  }
  $Record.exit_code = $Record.process.ExitCode
  $Record.process.Dispose()
  $Record.closed = $true
  if ($null -ne $failure) { throw $failure }
  Assert-NoFatal ((Read-LogText $Record.stdout) + [Environment]::NewLine + (Read-LogText $Record.stderr)) $Record.name
}
function Stop-Record($Record) {
  if ($null -eq $Record -or $Record.closed) { return }
  Close-ProcessMemoryObservation $Record
  $Record.expected_stop = $true
  if (-not $Record.process.HasExited) {
    try { $Record.process.Kill($true) } catch { $Record.process.Kill() }
  }
  Assert-Session $Record.process.WaitForExit(10000) "owned process did not stop: $($Record.name)"
  Complete-Record $Record
}
function Start-Native([string]$Name, [string[]]$Arguments, [AllowNull()][System.Collections.IDictionary]$Environment=$null, [switch]$VisibleClient) {
  $stdout = Resolve-BuildOutput (Join-Path $workroot ("phase-$Name.stdout.log")) "$Name stdout"
  $stderr = Resolve-BuildOutput (Join-Path $workroot ("phase-$Name.stderr.log")) "$Name stderr"
  Assert-Session (-not (Test-Path -LiteralPath $stdout) -and -not (Test-Path -LiteralPath $stderr)) "$Name output already exists"
  $start = [Diagnostics.ProcessStartInfo]::new()
  $start.UseShellExecute = $false
  $start.CreateNoWindow = $true
  $start.WindowStyle = if($VisibleClient){[Diagnostics.ProcessWindowStyle]::Normal}else{[Diagnostics.ProcessWindowStyle]::Hidden}
  $start.RedirectStandardOutput = $true
  $start.RedirectStandardError = $true
  if($null-ne$Environment){
    foreach($entry in $Environment.GetEnumerator()){
      Assert-Session ($entry.Key -is [string] -and $entry.Value -is [string]) "$Name environment differs"
      $start.Environment[[string]$entry.Key]=[string]$entry.Value
    }
  }
  if($null-ne$linuxServerAllocatorBinding){
    Set-MIRLinuxLibraryServerAllocatorEnvironment -Environment $start.Environment -Actor $Name -Descriptor $linuxServerAllocatorBinding
  }
  $preExecLaunch=$null
  if($null-ne$linuxServerAllocatorBinding){
    $preExecLaunch=Get-MIRLinuxLibraryServerAllocatorPreExecLaunch -Descriptor $linuxServerAllocatorBinding -Actor $Name
  }
  if($null-ne$preExecLaunch){
    $start.FileName=[string]$preExecLaunch.path
    foreach($argument in @($preExecLaunch.arguments)+@($engine)){[void]$start.ArgumentList.Add([string]$argument)}
  }else{
    $start.FileName=$engine
  }
  foreach ($argument in $Arguments) { [void]$start.ArgumentList.Add($argument) }
  $process = [Diagnostics.Process]::new(); $process.StartInfo = $start
  $streams = [Collections.Generic.List[IO.FileStream]]::new()
  $started = $false
  try {
    $started = $process.Start()
    Assert-Session $started "failed to start $Name"
    $postExecIdentity=$null
    if($null-ne$preExecLaunch){
      $postExecIdentity=Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity -Descriptor $linuxServerAllocatorBinding -Actor $Name -Process $process -Engine $engine
    }
    foreach ($path in @($stdout,$stderr)) {
      $streams.Add([IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::Read))
    }
    $copies = @(
      $process.StandardOutput.BaseStream.CopyToAsync($streams[0]),
      $process.StandardError.BaseStream.CopyToAsync($streams[1])
    )
    $record = [pscustomobject]@{
      name=$Name; process=$process; stdout=$stdout; stderr=$stderr
      copy_tasks=$copies; output_streams=$streams.ToArray(); expected_stop=$false; closed=$false; exit_code=$null
    }
    if($null-ne$postExecIdentity){$record | Add-Member -NotePropertyName allocator_pre_exec -NotePropertyValue $postExecIdentity}
    if ($null -ne $processMemorySampler) {
      $match = [regex]::Match($Name, '^(?:server-(initial|restart)|client-(initial|rejoin|restart)-(en|de))$')
      if (-not $match.Success) {
        Set-MIROwnedProcessMemoryIncomplete -Sampler $processMemorySampler -Reason 'record-name-contract'
      } else {
        $phase = if ($match.Groups[1].Success) { [string]$match.Groups[1].Value } else { [string]$match.Groups[2].Value }
        $role = if ($match.Groups[1].Success) { 'server' } else { 'client-' + [string]$match.Groups[3].Value }
        $registration = Register-MIROwnedProcessMemoryProcess -Sampler $processMemorySampler -Phase $phase -Role $role -Process $process
        $record | Add-Member -NotePropertyName memory_observation -NotePropertyValue $registration
      }
    }
    [void]$records.Add($record)
    return $record
  }
  catch {
    foreach ($stream in @($streams)) { $stream.Dispose() }
    if ($started -and -not $process.HasExited) {
      try { $process.Kill($true) } catch { $process.Kill() }
      [void]$process.WaitForExit(10000)
    }
    $process.Dispose()
    throw
  }
}
function Read-DisplayReady($Role) {
  $ready=Resolve-BuildInput ([string]$Role.ready) 'Leaf' ('display '+[string]$Role.role+' ready receipt')
  $value=Get-Content -LiteralPath $ready -Raw|ConvertFrom-Json -AsHashtable
  $geometry=if($value-is[System.Collections.IDictionary]-and$value.Contains('geometry')){@($value['geometry'])}else{@()}
  Assert-Session ($value -is [System.Collections.IDictionary] -and $value.Count -eq 9 -and $value.kind -ceq 'MIRLinuxLibraryDisplayReadyV1' -and $value.role -ceq [string]$Role.role -and $value.display -ceq [string]$Role.display -and $geometry.Count -eq 2 -and $geometry[0] -is [Int64] -and $geometry[1] -is [Int64] -and $geometry[0] -eq 1280 -and $geometry[1] -eq 720 -and $value.factorio_processes -eq 0) 'private display ready receipt differs'
  foreach($field in @('display_identity','display_binding','viewer_binding','authority_device_inode')){Assert-Session ($value.Contains($field)) "private display ready receipt lacks $field"}
  return $value
}
function Assert-PrivateDisplayChildIdentity($Process,$Identity) {
  Assert-Session ($null-ne$Process-and$null-ne$Identity-and$Identity.id -is [Int32] -and $Identity.start_utc_ticks -is [Int64]) 'private display child identity is absent'
  Assert-Session (-not$Process.HasExited-and$Process.Id -eq [int]$Identity.id-and$Process.StartTime.ToUniversalTime().Ticks -eq [Int64]$Identity.start_utc_ticks) 'private display child identity changed'
}
function Get-PrivateDisplayProbePythonPin {
  Assert-Session ($linuxPrivateDisplays.Contains('probe_display')-and$linuxPrivateDisplays.Contains('probe_display_sha256')) 'private display probe binding is absent'
  $probe=Resolve-Existing ([string]$linuxPrivateDisplays.probe_display) 'Leaf' 'private display probe'
  Assert-Session ((Get-SessionHash $probe)-ceq([string]$linuxPrivateDisplays.probe_display_sha256).ToUpperInvariant()) 'private display probe changed'
  try{$text=[Text.UTF8Encoding]::new($false,$true).GetString([IO.File]::ReadAllBytes($probe))}catch{throw '[mir5-multiplayer-session] private display probe text differs'}
  $python=Resolve-Existing ([string]$linuxPrivateDisplays.python) 'Leaf' 'private display Python'
  $matches=@([regex]::Matches($text,'(?m)^\s*["''](?<path>[^"'']+)["'']\s*:\s*["''](?<hash>[A-F0-9]{64})["'']\s*,?\s*$')|Where-Object {$_.Groups['path'].Value-ceq$python})
  Assert-Session ($matches.Count-eq1) 'private display Python pin differs'
  return [string]$matches[0].Groups['hash'].Value
}
function Assert-PrivateDisplayInterpreterPin {
  $python=Resolve-Existing ([string]$linuxPrivateDisplays.python) 'Leaf' 'private display Python'
  Assert-Session ((Get-SessionHash $python)-ceq(Get-PrivateDisplayProbePythonPin)) 'private display Python changed'
  return $python
}
function Assert-PrivateDisplayContinuity($Display) {
  Assert-Session ($null-ne$Display-and$null-ne$Display.ready-and$linuxPrivateDisplays.Contains('probe_display')-and$linuxPrivateDisplays.Contains('probe_display_sha256')) 'private display continuity binding is absent'
  $probe=[string]$linuxPrivateDisplays.probe_display;$expected=[string]$linuxPrivateDisplays.probe_display_sha256
  Assert-Session ($expected-cmatch'^[A-Fa-f0-9]{64}'-and(Get-SessionHash $probe)-ceq$expected.ToUpperInvariant()) 'private display probe changed before client start'
  # The qualified helper is evaluated from its one verified source buffer. It
  # supplies only read-only binding checks; it never performs host-idle policy,
  # starts X, or opens a network listener.  This parent repeats the retained
  # PID/start/session/socket/viewer/authority proof immediately before every
  # Factorio client, rather than trusting a ready receipt by presence alone.
  $code=@'
import hashlib,json,os,stat,sys,types
probe_path,expected,ready_path,authority=sys.argv[1:5]
raw=open(probe_path,'rb').read()
if hashlib.sha256(raw).hexdigest().upper()!=expected: raise RuntimeError('probe hash differs')
sys.dont_write_bytecode=True
module=types.ModuleType('mir_display_probe');exec(compile(raw,probe_path,'exec'),module.__dict__)
python_path=os.path.realpath(sys.executable)
python_hash=hashlib.sha256(open(python_path,'rb').read()).hexdigest().upper()
if getattr(module,'PINS',{}).get(python_path)!=python_hash: raise RuntimeError('probe Python pin differs')
ready_raw=open(ready_path,'rb').read()
ready=json.loads(ready_raw.decode('utf-8'))
identity=ready['display_identity'];pid=int(identity['pid'])
tail=open('/proc/%d/stat'%pid,encoding='utf-8').read().rsplit(')',1)[1].split()
observed={'pid':pid,'session_id':int(tail[3]),'start_ticks':int(tail[19])}
if observed!=identity: raise RuntimeError('display identity differs')
class Server:
  def __init__(self,pid): self.pid=pid
  def poll(self): return None
server=Server(pid)
display=module.display_binding(server,module.Path('/tmp/.X11-unix/X'+str(ready['display'])[1:]),module.Path('/tmp/.X'+str(ready['display'])[1:]+'-lock'))
viewer=module.viewer_binding(server,module.Path(os.path.join(os.path.dirname(authority),'runtime','viewer.sock')))
module.no_network_sockets(pid)
info=os.lstat(authority)
if not(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o600 and [info.st_dev,info.st_ino]==ready['authority_device_inode']): raise RuntimeError('authority identity differs')
def json_binding(value):
  if value is None or type(value) in (str,int,bool): return value
  if type(value) in (list,tuple): return [json_binding(item) for item in value]
  if type(value) is dict:
    if any(type(key) is not str for key in value): raise RuntimeError('binding JSON key differs')
    return {key:json_binding(item) for key,item in value.items()}
  raise RuntimeError('binding JSON value differs')
def same_json(left,right):
  if type(left) is not type(right): return False
  if type(left) is dict:
    return left.keys()==right.keys() and all(same_json(left[key],right[key]) for key in left)
  if type(left) is list:
    return len(left)==len(right) and all(same_json(a,b) for a,b in zip(left,right))
  return left==right
if not same_json(json_binding(display),ready['display_binding']) or not same_json(json_binding(viewer),ready['viewer_binding']): raise RuntimeError('display binding differs')
print(json.dumps({'status':'verified','ready_sha256':hashlib.sha256(ready_raw).hexdigest().upper(),'identity':observed},sort_keys=True))
'@
  $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName=[string]$linuxPrivateDisplays.python;$start.UseShellExecute=$false;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
  foreach($argument in @('-c',$code,$probe,$expected,[string]$Display.role.ready,[string]$Display.role.authority)){$null=$start.ArgumentList.Add($argument)}
  $process=[Diagnostics.Process]::new();$process.StartInfo=$start
  Assert-Session ($process.Start()) 'private display continuity probe did not start'
  try{
    $stdout=$process.StandardOutput.ReadToEnd();$stderr=$process.StandardError.ReadToEnd();$process.WaitForExit()
    $utf8=[Text.UTF8Encoding]::new($false);$stdoutBytes=$utf8.GetByteCount($stdout);$stderrBytes=$utf8.GetByteCount($stderr)
    if($process.ExitCode-ne0-or$stdoutBytes-gt32KB-or$stderrBytes-gt8KB){
      $detail=if($stderrBytes-gt8KB){'stderr exceeds 8192 bytes'}elseif([string]::IsNullOrWhiteSpace($stderr)){'(none)'}else{$stderr.Trim()}
      Assert-Session $false ('private display continuity probe refused: exit='+$process.ExitCode+'; stdout_bytes='+$stdoutBytes+'; stderr_bytes='+$stderrBytes+'; stderr='+$detail)
    }
    $value=$stdout.Trim()|ConvertFrom-Json -AsHashtable
    Assert-Session ($value-is[Collections.IDictionary]-and$value.Keys.Count-eq3-and$value.status-ceq'verified'-and$value.ready_sha256-ceq(Get-SessionHash ([string]$Display.role.ready))-and$value.identity-is[Collections.IDictionary]-and$value.identity.Keys.Count-eq3) 'private display continuity receipt differs'
    foreach($name in @('pid','start_ticks','session_id')){Assert-Session ($value.identity[$name]-is[Int64]-and$value.identity[$name]-eq[Int64]$Display.ready.display_identity[$name]) 'private display continuity identity differs'}
  }finally{$process.Dispose()}
}
function Complete-PrivateDisplayOutput($Copies,$Streams) {
  $failure=$null
  foreach($copy in @($Copies)){try{$null=$copy.GetAwaiter().GetResult()}catch{if($null-eq$failure){$failure=$_}}}
  foreach($stream in @($Streams)){try{$stream.Dispose()}catch{if($null-eq$failure){$failure=$_}}}
  if($null-ne$failure){throw $failure}
}
function Stop-PrivateDisplayChild($Process,$Stdin,$Identity) {
  if($null-eq$Process-or$Process.HasExited){return $null}
  Assert-PrivateDisplayChildIdentity $Process $Identity
  $stdinFailure=$null
  try{
    if($null-ne$Stdin){$Stdin.WriteLine('stop');$Stdin.Close()}
  }catch{$stdinFailure=$_}
  if(-not$Process.WaitForExit(15000)){
    Assert-PrivateDisplayChildIdentity $Process $Identity
    try{$Process.Kill($true)}catch{$Process.Kill()}
    Assert-Session ($Process.WaitForExit(10000)) 'private display did not stop after identity-checked termination'
  }
  return $stdinFailure
}
function Start-PrivateDisplay($Role) {
  $stdout=Resolve-BuildOutput (Join-Path $workroot ('display-'+[string]$Role.locale+'.stdout.log')) 'private display stdout'
  $stderr=Resolve-BuildOutput (Join-Path $workroot ('display-'+[string]$Role.locale+'.stderr.log')) 'private display stderr'
  Assert-Session (-not(Test-Path -LiteralPath $stdout)-and-not(Test-Path -LiteralPath $stderr)) 'private display output already exists'
  $python=Assert-PrivateDisplayInterpreterPin
  $start=[Diagnostics.ProcessStartInfo]::new();$start.FileName=$python;$start.UseShellExecute=$false;$start.CreateNoWindow=$true
  $start.RedirectStandardInput=$true;$start.RedirectStandardOutput=$true;$start.RedirectStandardError=$true
  foreach($argument in @([string]$linuxPrivateDisplays.display_cli,'--module-sha256',[string]$linuxPrivateDisplays.display_module_sha256,'--mode','execute','--checkout',[string]$linuxPrivateDisplays.checkout,'--plan',[string]$Role.plan,'--plan-sha256',[string]$Role.plan_sha256)){$null=$start.ArgumentList.Add($argument)}
  $process=$null;$identity=$null
  $streams=[Collections.Generic.List[object]]::new();$copies=[Collections.Generic.List[object]]::new()
  $started=$false
  try{
    $process=[Diagnostics.Process]::new();$process.StartInfo=$start
    Assert-Session ($process.Start()) ('failed to start private display '+[string]$Role.role)
    $started=$true;$identity=[ordered]@{id=[int]$process.Id;start_utc_ticks=[Int64]$process.StartTime.ToUniversalTime().Ticks}
    $streams.Add([IO.File]::Open($stdout,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read))
    $streams.Add([IO.File]::Open($stderr,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read))
    $copies.Add($process.StandardOutput.BaseStream.CopyToAsync($streams[0]))
    $copies.Add($process.StandardError.BaseStream.CopyToAsync($streams[1]))
    $until=[DateTime]::UtcNow.AddSeconds(30);$ready=$null
    while([DateTime]::UtcNow-lt$until){
      if(Test-Path -LiteralPath ([string]$Role.ready) -PathType Leaf){$ready=Read-DisplayReady $Role;break}
      Assert-Session (-not$process.HasExited) ('private display exited before ready: '+[string]$Role.role)
      Start-Sleep -Milliseconds 100
    }
    Assert-Session ($null-ne$ready) ('private display did not become ready: '+[string]$Role.role)
    return [pscustomobject]@{role=$Role;process=$process;identity=$identity;stdin=$process.StandardInput;stdout=$stdout;stderr=$stderr;streams=$streams.ToArray();copies=$copies.ToArray();ready=$ready;closed=$false}
  }catch{
    $primary=$_;$cleanup=@()
    if($started){try{$stdinFailure=Stop-PrivateDisplayChild $process $process.StandardInput $identity;if($null-ne$stdinFailure){$cleanup+=$stdinFailure.Exception.Message}}catch{$cleanup+= $_.Exception.Message}}
    try{Complete-PrivateDisplayOutput $copies.ToArray() $streams.ToArray()}catch{$cleanup+= $_.Exception.Message}
    if($null-ne$process){try{$process.Dispose()}catch{$cleanup+= $_.Exception.Message}}
    if($cleanup.Count){throw ('private display start failed: '+$primary.Exception.Message+'; cleanup: '+($cleanup-join' | '))}
    throw $primary
  }
}
function Stop-PrivateDisplay($Display) {
  if($null-eq$Display-or$Display.closed){return}
  $primary=$null;$cleanup=@();$outputsComplete=$false
  try{
    $stdinFailure=Stop-PrivateDisplayChild $Display.process $Display.stdin $Display.identity
    if($null-ne$stdinFailure){
      $stdinMessage=if($stdinFailure-is[Management.Automation.ErrorRecord]){$stdinFailure.Exception.Message}else{[string]$stdinFailure}
      Assert-Session $false ('private display stdin stop failed: '+$stdinMessage)
    }
    Complete-PrivateDisplayOutput $Display.copies $Display.streams
    $outputsComplete=$true
    Assert-Session ($Display.process.ExitCode-eq0) ('private display exit differs: '+[string]$Display.role.role)
    $result=Resolve-BuildInput ([string]$Display.role.result) 'Leaf' ('display '+[string]$Display.role.role+' result receipt')
    $value=Get-Content -LiteralPath $result -Raw|ConvertFrom-Json -AsHashtable
    $resultGeometry=if($value-is[Collections.IDictionary]-and$value.Contains('geometry')){@($value['geometry'])}else{@()}
    $readyGeometry=if($Display.ready-is[Collections.IDictionary]-and$Display.ready.Contains('geometry')){@($Display.ready['geometry'])}else{@()}
    $resultIdentity=if($value-is[Collections.IDictionary]-and$value.Contains('display_identity')){$value['display_identity']}else{$null}
    $readyIdentity=if($Display.ready-is[Collections.IDictionary]-and$Display.ready.Contains('display_identity')){$Display.ready['display_identity']}else{$null}
    Assert-Session ($value-is[Collections.IDictionary]-and$value.kind-ceq'MIRLinuxLibraryDisplayResultV1'-and$value.status-ceq'stop'-and$value.role-ceq[string]$Display.role.role-and$value.display-ceq[string]$Display.ready.display-and$resultGeometry.Count-eq2-and$readyGeometry.Count-eq2-and$resultGeometry[0]-is[Int64]-and$resultGeometry[1]-is[Int64]-and$resultGeometry[0]-eq$readyGeometry[0]-and$resultGeometry[1]-eq$readyGeometry[1]-and$resultIdentity-is[Collections.IDictionary]-and$readyIdentity-is[Collections.IDictionary]-and$resultIdentity.Keys.Count-eq3-and$readyIdentity.Keys.Count-eq3-and$resultIdentity.Contains('pid')-and$resultIdentity.Contains('start_ticks')-and$resultIdentity.Contains('session_id')-and$readyIdentity.Contains('pid')-and$readyIdentity.Contains('start_ticks')-and$readyIdentity.Contains('session_id')-and$resultIdentity.pid-is[Int64]-and$resultIdentity.start_ticks-is[Int64]-and$resultIdentity.session_id-is[Int64]-and$readyIdentity.pid-is[Int64]-and$readyIdentity.start_ticks-is[Int64]-and$readyIdentity.session_id-is[Int64]-and$resultIdentity.pid-eq$readyIdentity.pid-and$resultIdentity.start_ticks-eq$readyIdentity.start_ticks-and$resultIdentity.session_id-eq$readyIdentity.session_id-and$value.global_display_restored-eq$true-and$value.private_viewer_restored-eq$true-and$value.authority_removed-eq$true) 'private display restoration receipt differs'
    $Display.closed=$true
  }catch{$primary=$_
  }finally{
    if($null-ne$primary){try{$stdinFailure=Stop-PrivateDisplayChild $Display.process $Display.stdin $Display.identity;if($null-ne$stdinFailure){$cleanup+=$stdinFailure.Exception.Message}}catch{$cleanup+= $_.Exception.Message}}
    if(-not$outputsComplete){try{Complete-PrivateDisplayOutput $Display.copies $Display.streams}catch{$cleanup+= $_.Exception.Message}}
    try{$Display.process.Dispose()}catch{$cleanup+= $_.Exception.Message}
  }
  if($null-ne$primary){if($cleanup.Count){throw ('private display stop failed: '+$primary.Exception.Message+'; cleanup: '+($cleanup-join' | '))};throw $primary}
  if($cleanup.Count){throw ('private display stop cleanup failed: '+($cleanup-join' | '))}
}
function Read-LiveText {
  $parts = [Collections.Generic.List[string]]::new()
  foreach ($path in $liveLogs) {
    $text = Read-SharedText $path
    if ($null -ne $text) { $parts.Add($text) }
  }
  return ($parts -join [Environment]::NewLine)
}
function Read-SharedText([string]$Path) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
  $stream = $null; $reader = $null
  try {
    $stream = [IO.File]::Open($Path, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::ReadWrite)
    $reader = [IO.StreamReader]::new($stream, [Text.UTF8Encoding]::new($false), $true)
    return $reader.ReadToEnd()
  } catch [IO.IOException] { return $null }
  finally {
    if ($null -ne $reader) { $reader.Dispose() }
    elseif ($null -ne $stream) { $stream.Dispose() }
  }
}
function Read-LogText([string]$Path) {
  $text = Read-SharedText $Path
  if ($null -eq $text) { return '' }
  return $text
}
function Test-PairedBrowserBytePrefix([byte[]]$Prefix, [byte[]]$Value) {
  if ($Prefix.Length -gt $Value.Length) { return $false }
  for ($index = 0; $index -lt $Prefix.Length; $index++) {
    if ($Prefix[$index] -ne $Value[$index]) { return $false }
  }
  return $true
}
function Save-PairedBrowserServerPhaseLog([string]$Source, [ValidateSet('initial','restart')][string]$Phase, [string]$InitialLog = '') {
  $sourcePath = Resolve-BuildInput $Source 'Leaf' "paired Browser $Phase server log"
  $sourceItem = Get-Item -LiteralPath $sourcePath
  $maximumBytes = 8MB
  Assert-Session ($sourceItem.Length -le $maximumBytes) "paired Browser $Phase server log exceeds 8 MiB"
  $destination = Resolve-BuildOutput (Join-Path $workroot ("paired-browser-server-" + $Phase + ".factorio-current.log")) "paired Browser $Phase server log snapshot"
  Assert-Session (-not (Test-Path -LiteralPath $destination)) "paired Browser $Phase server log snapshot already exists"
  [byte[]]$sourceBytes = [IO.File]::ReadAllBytes($sourcePath)
  [byte[]]$phaseBytes = $sourceBytes
  if ($Phase -ceq 'restart' -and -not [string]::IsNullOrWhiteSpace($InitialLog)) {
    $initialPath = Resolve-BuildInput $InitialLog 'Leaf' 'paired Browser initial server log snapshot'
    [byte[]]$initialBytes = [IO.File]::ReadAllBytes($initialPath)
    Assert-Session ($initialBytes.Length -le $maximumBytes) 'paired Browser retained initial server log exceeds 8 MiB'
    if (Test-PairedBrowserBytePrefix $initialBytes $sourceBytes) {
      Assert-Session ($sourceBytes.Length -gt $initialBytes.Length) 'paired Browser restart server log has no post-initial bytes'
      $phaseBytes = [byte[]]::new($sourceBytes.Length - $initialBytes.Length)
      [Array]::Copy($sourceBytes, $initialBytes.Length, $phaseBytes, 0, $phaseBytes.Length)
    }
  }
  [IO.File]::WriteAllBytes($destination, $phaseBytes)
  $copied = Resolve-BuildInput $destination 'Leaf' "paired Browser $Phase server log snapshot"
  Assert-Session ((Get-Item -LiteralPath $copied).Length -eq $phaseBytes.Length) "paired Browser $Phase server log snapshot length differs"
  [byte[]]$copiedBytes = [IO.File]::ReadAllBytes($copied)
  Assert-Session (Test-PairedBrowserBytePrefix $phaseBytes $copiedBytes) "paired Browser $Phase server log snapshot bytes differ"
  return $copied
}
function Invoke-LoopbackRconKicks([int]$Port, [string]$Password) {
  $receipt=Invoke-MIRLoopbackRconCommands -Port $Port -Password $Password -AuthenticationRequestId 43101 -FirstCommandRequestId 43102 -Commands @('/kick MIR5English MIR5-rejoin-test','/kick MIR5Deutsch MIR5-rejoin-test')
  Assert-Session ($receipt.command_attempts-eq2-and$receipt.commands.Count-eq2-and$receipt.commands[0].request_id-eq43102-and$receipt.commands[1].request_id-eq43103-and@($receipt.commands|Where-Object {-not $_.complete}).Count-eq0) 'RCON kick receipt differs'
}
function Assert-Active {
  foreach ($record in $records) {
    if (-not $record.closed -and -not $record.expected_stop -and $record.process.HasExited) {
      Complete-Record $record
      throw "native process exited unexpectedly: $($record.name), code $($record.exit_code)"
    }
  }
  if ($null -ne $processMemorySampler) { Add-MIROwnedProcessMemorySample -Sampler $processMemorySampler }
  Assert-NoFatal (Read-LiveText) 'live native logs'
}
function Test-LibraryInteger([object]$Value) {
  return $Value -is [int] -or $Value -is [long]
}
function Get-LibraryWitnessTarget([hashtable]$Spec,[string]$EngineSha256) {
  $targets=@(
    [ordered]@{engine_sha256='D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B';base='2.0.77';mir='5.0.20000'},
    [ordered]@{engine_sha256='FE4A1DA30F322A0D0B8AEB3DF7276332222BAAA143E2352569B723E84B2B9060';base='2.1.23';mir='5.0.21000'},
    [ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$false},
    [ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21004';standalone_identity_discovery=$false},
    [ordered]@{engine_sha256='1CD21159CB48B92C7258407ECD9D52CFE900F276A52D4DDA9577DCDB27AFC0CF';base='2.1.24';mir='5.0.21017';standalone_identity_discovery=$false;linux_private_displays=$true},
    [ordered]@{engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38';base='2.1.23';mir='5.0.21000';standalone_identity_discovery=$true}
  )
  $requestedStandaloneIdentityDiscovery=$false
  if($Spec.ContainsKey('standalone_identity_discovery')){
    Assert-Session ($Spec.standalone_identity_discovery -is [bool] -and $Spec.standalone_identity_discovery) 'Library session standalone identity witness mode is malformed'
    $requestedStandaloneIdentityDiscovery=$true
  }
  Assert-Session ($Spec.ContainsKey('library_witness_target') -and $Spec.library_witness_target -is [System.Collections.IDictionary]) 'Library session witness target is absent or malformed'
  $provided=$Spec.library_witness_target
  Assert-Session ($provided.Count -eq 3 -and $provided.Contains('engine_sha256') -and $provided.Contains('base') -and $provided.Contains('mir') -and $provided.engine_sha256 -is [string] -and $provided.base -is [string] -and $provided.mir -is [string]) 'Library session witness target is absent or malformed'
  $matches=@($targets|Where-Object {
    $targetStandaloneIdentityDiscovery=($_.Contains('standalone_identity_discovery') -and $_.standalone_identity_discovery -eq $true)
    [string]$_.engine_sha256 -ceq $EngineSha256 -and [string]$_.mir -ceq [string]$provided.mir -and $targetStandaloneIdentityDiscovery -eq $requestedStandaloneIdentityDiscovery
  })
  Assert-Session ($matches.Count -eq 1) 'Library session engine does not admit a witness target'
  $expected=$matches[0]
  Assert-Session ($provided.engine_sha256 -ceq [string]$expected.engine_sha256 -and $provided.base -ceq [string]$expected.base -and $provided.mir -ceq [string]$expected.mir) 'Library session witness target differs from validated launch input'
  if($expected.mir-ceq'5.0.21004'){
    foreach($name in @('api_client_consumers','space_age_library','private_credit_checks','positive_private_state_checks')){
      Assert-Session (-not$Spec.ContainsKey($name)) 'current504 witness admits only the four-mod Base fixture'
    }
  }
  $expectsPrivateDisplays=$expected.Contains('linux_private_displays') -and $expected.linux_private_displays-eq$true
  Assert-Session ($expectsPrivateDisplays -eq $Spec.ContainsKey('linux_private_displays')) 'Library session private-display mode differs from its witness target'
  if($Spec.ContainsKey('space_age_library')){
    Assert-Session (
      $Spec.space_age_library -is [bool] -and $Spec.space_age_library -and
      -not $requestedStandaloneIdentityDiscovery -and
      $EngineSha256 -ceq '8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38' -and
      $Spec.ContainsKey('api_client_consumers') -and
      $Spec.api_client_consumers -is [bool] -and $Spec.api_client_consumers
    ) 'Space Age Library witness mode differs'
    $expected.space_age_library=$true
  }
  if($Spec.ContainsKey('private_credit_checks')){
    Assert-Session (
      $Spec.private_credit_checks -is [bool] -and $Spec.private_credit_checks -and
      -not $requestedStandaloneIdentityDiscovery -and
      $EngineSha256 -cin @('8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38','D3BCFCA4DBEE407D472013B745CE2445D34AF6F021AACC5753EE0DAC54B56B0B') -and
      $Spec.ContainsKey('api_client_consumers') -and
      $Spec.api_client_consumers -is [bool] -and $Spec.api_client_consumers
    ) 'Private-credit Library witness mode differs'
    $expected.private_credit_checks=$true
  }
  if($Spec.ContainsKey('positive_private_state_checks')){
    Assert-Session ($Spec.positive_private_state_checks -is [bool] -and $Spec.positive_private_state_checks -and $Spec.ContainsKey('private_credit_checks') -and $Spec.private_credit_checks -and -not $Spec.ContainsKey('space_age_library')) 'Positive-state Library witness mode differs'
    $expected.positive_private_state_checks=$true
  }
  return [pscustomobject]$expected
}
function Assert-LibraryPositiveWitness([object]$Witness,[object]$Target,[string]$Stage){
  $positive=$Witness.PSObject.Properties['positive_private_state']
  if($null-eq$Target.PSObject.Properties['positive_private_state_checks']){
    Assert-Session ($null-eq$positive) "$Stage unexpected positive-state witness"
    return
  }
  Assert-Session ($null-ne$positive -and $positive.Value-is[pscustomobject]) "$Stage positive-state witness absent"
  $value=$positive.Value
  $fields=@('ownership','imported_earnings','seeded_once','native','persisted_personal_hidden_checked','foreign_inspection_queries')
  Assert-Session (((@($value.PSObject.Properties.Name|Sort-Object)-join'|')-ceq(@($fields|Sort-Object)-join'|'))) "$Stage positive-state witness fields differ"
  Assert-Session ($value.ownership-is[string] -and $value.ownership-ceq'fixture-seeded-disposable-world') "$Stage positive-state ownership differs"
  Assert-LibraryWitnessBoolean $value 'imported_earnings' $false $Stage
  Assert-LibraryWitnessBoolean $value 'seeded_once' $true $Stage
  Assert-LibraryWitnessBoolean $value 'persisted_personal_hidden_checked' ($Stage-ceq'completed') $Stage
  Assert-LibraryWitnessInteger $value 'foreign_inspection_queries' $(if($Stage-ceq'completed'){44}else{0}) $Stage
  $native=$value.native
  Assert-Session ($native-is[pscustomobject] -and ((@($native.PSObject.Properties.Name|Sort-Object)-join'|')-ceq'cannon_speed|holders|module_productivity')) "$Stage positive native witness differs"
  $ids=@('mir-legacy-module-credit-speed-module','mir-legacy-module-credit-productivity-module','mir-legacy-module-credit-efficiency-module','mir-legacy-cannon-credit-rocket-shooting-speed')
  Assert-Session ($native.holders-is[pscustomobject] -and ((@($native.holders.PSObject.Properties.Name|Sort-Object)-join'|')-ceq(@($ids|Sort-Object)-join'|'))) "$Stage positive holder identities differ"
  for($index=0;$index-lt4;$index++){
    $holder=$native.holders.PSObject.Properties[$ids[$index]].Value
    Assert-Session ($holder-is[pscustomobject] -and ((@($holder.PSObject.Properties.Name|Sort-Object)-join'|')-ceq'enabled|level|researched|visible_when_disabled')) "$Stage positive holder fields differ"
    Assert-LibraryWitnessInteger $holder 'level' ($index+2) $Stage
    foreach($flag in @('researched','enabled','visible_when_disabled')){Assert-LibraryWitnessBoolean $holder $flag $false $Stage}
  }
  $recipes=@('speed-module','productivity-module','efficiency-module')
  Assert-Session ($native.module_productivity-is[pscustomobject] -and ((@($native.module_productivity.PSObject.Properties.Name|Sort-Object)-join'|')-ceq(@($recipes|Sort-Object)-join'|'))) "$Stage positive recipe identities differ"
  for($index=0;$index-lt3;$index++){
    $bonus=$native.module_productivity.PSObject.Properties[$recipes[$index]].Value
    Assert-Session ($bonus-is[double] -and [Math]::Abs($bonus-(($index+1)*0.01))-lt0.000001) "$Stage positive module effect differs"
  }
  Assert-Session ($native.cannon_speed-is[double] -and [Math]::Abs($native.cannon_speed-0.4)-lt0.000001) "$Stage positive cannon effect differs"
}
function Assert-LibraryWitnessIdentityMode([bool]$StandaloneIdentityDiscovery,[object]$LibraryWitnessTarget) {
  $identityTarget=$LibraryWitnessTarget.PSObject.Properties['standalone_identity_discovery']
  Assert-Session ($StandaloneIdentityDiscovery -eq ($null-ne$identityTarget -and $identityTarget.Value -eq $true)) 'Library session target and standalone identity mode differ'
}
function Assert-LibraryWitnessBoolean([object]$Witness, [string]$Field, [bool]$Expected, [string]$Stage) {
  $property = $Witness.PSObject.Properties[$Field]
  Assert-Session ($null -ne $property -and $property.Value -is [bool] -and $property.Value -eq $Expected) "$Stage Library witness $Field differs"
}
function Assert-LibraryWitnessInteger([object]$Witness, [string]$Field, [int]$Expected, [string]$Stage) {
  $property = $Witness.PSObject.Properties[$Field]
  Assert-Session ($null -ne $property -and (Test-LibraryInteger $property.Value) -and [int64]$property.Value -eq $Expected) "$Stage Library witness $Field differs"
}
function Assert-LibraryLiveRefresh([object]$Witness, [string]$Stage) {
  $property = $Witness.PSObject.Properties['live_refresh']
  Assert-Session ($null -ne $property -and $property.Value -is [pscustomobject]) "$Stage Library live refresh is absent or malformed"
  $live = $property.Value
  Assert-LibraryWitnessInteger $live 'real_lab_completions' 2 $Stage
  Assert-LibraryWitnessBoolean $live 'native_laboratory_completion_by_script' $false $Stage
  $started = $live.PSObject.Properties['native_research_started_events']
  Assert-Session ($null -ne $started -and (Test-LibraryInteger $started.Value) -and [int64]$started.Value -ge 2) "$Stage Library witness native_research_started_events differs"
  $queue = @($live.queue_lengths_observed)
  Assert-Session ($queue.Count -eq 3 -and (Test-LibraryInteger $queue[0]) -and [int64]$queue[0] -eq 2 -and (Test-LibraryInteger $queue[1]) -and [int64]$queue[1] -eq 1 -and (Test-LibraryInteger $queue[2]) -and [int64]$queue[2] -eq 0) "$Stage Library witness queue_lengths_observed differs"
  Assert-LibraryWitnessInteger $live 'native_research_cancelled_events' 1 $Stage
  Assert-LibraryWitnessInteger $live 'native_foreign_force_created_events' 1 $Stage
  Assert-LibraryWitnessInteger $live 'gear_level' 3 $Stage
  $productivity = $live.PSObject.Properties['gear_productivity']
  Assert-Session ($null -ne $productivity -and $productivity.Value -is [double] -and [Math]::Abs([double]$productivity.Value - 0.2) -le 0.0000001) "$Stage Library witness gear_productivity differs"
  Assert-LibraryWitnessInteger $live 'science_consumed_per_named_pack' 2 $Stage
  Assert-LibraryWitnessBoolean $live 'fixture_accelerates_gear_count_and_time_only' $true $Stage
  Assert-LibraryWitnessBoolean $live 'ordinary_tuning_qualified' $false $Stage
  Assert-LibraryWitnessBoolean $live 'root_and_query_identity_preserved' $true $Stage
  Assert-LibraryWitnessBoolean $live 'cross_force_view_state_preserved' $true $Stage
}
function Get-StageMarker([string]$Text, [string]$Stage, [int]$ExpectedJoins, [object]$ExpectedLibraryWitness) {
  Assert-Session ($Stage -cin @('ready','rejoin-ready','restart-ready','completed')) "unsupported stage: $Stage"
  $rows = [Collections.Generic.List[object]]::new()
  foreach ($match in [regex]::Matches($Text, ('\['+[regex]::Escape($markerPrefix)+'\] RESULT (\{[^\r\n]+\})'))) {
    try { $row = $match.Groups[1].Value | ConvertFrom-Json }
    catch { continue } # A FileShare.ReadWrite read can end during an appended marker.
    if ($row.case -ceq $fixtureCase -and $row.stage -ceq $Stage) { $rows.Add($row) }
  }
  if ($rows.Count -eq 0) { return $null }
  Assert-Session ($rows.Count -eq 1 -and $rows[0].status -ceq 'passed') "stage witness differs: $Stage"
  $witness = $rows[0].witnesses
  if($fixtureCase-ceq'library-multiplayer') {
    Assert-Session ($null -ne $ExpectedLibraryWitness) "$Stage Library witness target is absent"
    Assert-LibraryPositiveWitness $witness $ExpectedLibraryWitness $Stage
    Assert-LibraryWitnessInteger $witness 'actual_join_events' $ExpectedJoins $Stage
    Assert-LibraryWitnessBoolean $witness 'two_connected_clients_required' $true $Stage
    Assert-LibraryWitnessBoolean $witness 'distinct_personal_query_and_selection' $true $Stage
    Assert-LibraryWitnessBoolean $witness 'initial_native_snapshot_immutable' $true $Stage
    Assert-LibraryWitnessBoolean $witness 'initial_settled_without_reopen' ($Stage -cne 'ready') $Stage
    $settleTicks = $witness.PSObject.Properties['initial_settle_ticks']
    if ($Stage -ceq 'ready') {
      Assert-Session ($null -eq $settleTicks) "$Stage Library witness initial_settle_ticks must be omitted"
    } else {
      Assert-LibraryWitnessInteger $witness 'initial_settle_ticks' 60 $Stage
    }
    $base = $witness.PSObject.Properties['base_version']
    $mir = $witness.PSObject.Properties['mir_version']
    Assert-Session ($null -ne $base -and $base.Value -is [string] -and $base.Value -ceq [string]$ExpectedLibraryWitness.base -and $null -ne $mir -and $mir.Value -is [string] -and $mir.Value -ceq [string]$ExpectedLibraryWitness.mir) "$Stage Library witness version differs"
    $liveProperty = $witness.PSObject.Properties['live_refresh']
    Assert-Session ($null -ne $liveProperty -and $liveProperty.Value -is [pscustomobject]) "$Stage Library live refresh is absent or malformed"
    $live = $liveProperty.Value
    $spaceAgeTarget=$ExpectedLibraryWitness.PSObject.Properties['space_age_library']
    $spaceAgeWitness=$witness.PSObject.Properties['space_age_library']
    $casting=$live.PSObject.Properties['casting_gear_productivity']
    if($null -ne $spaceAgeTarget){
      Assert-Session ($spaceAgeTarget.Value -is [bool] -and $spaceAgeTarget.Value) "$Stage Space Age Library witness target differs"
      Assert-LibraryWitnessBoolean $witness 'space_age_library' $true $Stage
      if($Stage-ceq'ready'){
        Assert-Session ($null -ne $casting -and (Test-LibraryInteger $casting.Value) -and [int64]$casting.Value -eq 0) "$Stage Library casting_gear_productivity differs"
      }else{
        Assert-Session ($null -ne $casting -and $casting.Value -is [double] -and [Math]::Abs([double]$casting.Value - 0.2) -le 0.0000001) "$Stage Library casting_gear_productivity differs"
      }
    }else{
      Assert-Session ($null -eq $spaceAgeWitness -and $null -eq $casting) "$Stage Base Library witness includes Space Age fields"
    }
    $privateTarget=$ExpectedLibraryWitness.PSObject.Properties['private_credit_checks']
    $privateWitness=$witness.PSObject.Properties['private_credit_visibility']
    if($null -ne $privateTarget){
      Assert-Session ($privateTarget.Value -is [bool] -and $privateTarget.Value) "$Stage private-credit Library target differs"
    }
    if($null -ne $privateTarget -and $Stage -ceq 'completed'){
      Assert-Session ($null -ne $privateWitness -and $privateWitness.Value -is [pscustomobject]) "$Stage private-credit witness is absent or malformed"
      $private=$privateWitness.Value
      $fields=@('ids_checked','clients_checked','families_checked','private_selection_not_exposed','native_state_unchanged','personal_views_restored','before','after')
      Assert-Session (@($private.PSObject.Properties).Count -eq $fields.Count) "$Stage private-credit witness fields differ"
      foreach($field in $fields){
        Assert-Session (@($private.PSObject.Properties.Name) -ccontains $field) "$Stage private-credit witness lacks $field"
      }
      Assert-LibraryWitnessInteger $private 'ids_checked' 4 $Stage
      Assert-LibraryWitnessInteger $private 'clients_checked' 2 $Stage
      foreach($field in @('private_selection_not_exposed','native_state_unchanged','personal_views_restored')){
        Assert-LibraryWitnessBoolean $private $field $true $Stage
      }
      $families=@($private.families_checked)
      Assert-Session ($families.Count -eq 2 -and $families[0] -is [string] -and $families[0] -ceq 'all' -and $families[1] -is [string] -and $families[1] -ceq 'external') "$Stage private-credit family observations differ"
      $privateIds=@('mir-legacy-module-credit-speed-module','mir-legacy-module-credit-productivity-module','mir-legacy-module-credit-efficiency-module','mir-legacy-cannon-credit-rocket-shooting-speed')
      $snapshots=@{}
      foreach($snapshotName in @('before','after')){
        $snapshot=$private.PSObject.Properties[$snapshotName].Value
        Assert-Session ($snapshot -is [pscustomobject] -and @($snapshot.PSObject.Properties).Count -eq 4) "$Stage private-credit $snapshotName snapshot differs"
        foreach($id in $privateIds){
          Assert-Session (@($snapshot.PSObject.Properties.Name) -ccontains $id) "$Stage private-credit $snapshotName identity differs"
          $holder=$snapshot.PSObject.Properties[$id].Value
          Assert-Session ($holder -is [pscustomobject] -and @($holder.PSObject.Properties).Count -eq 4) "$Stage private-credit $snapshotName holder differs"
          foreach($field in @('level','researched','enabled','visible_when_disabled')){
            Assert-Session (@($holder.PSObject.Properties.Name) -ccontains $field) "$Stage private-credit $snapshotName holder lacks $field"
          }
          Assert-Session ((Test-LibraryInteger $holder.level) -and [int64]$holder.level -ge 1 -and [int64]$holder.level -le 4294967295) "$Stage private-credit $snapshotName level differs"
          foreach($field in @('researched','enabled','visible_when_disabled')){
            Assert-Session ($holder.PSObject.Properties[$field].Value -is [bool]) "$Stage private-credit $snapshotName $field is malformed"
          }
        }
        $snapshots[$snapshotName]=$snapshot
      }
      foreach($id in $privateIds){
        $before=$snapshots.before.PSObject.Properties[$id].Value
        $after=$snapshots.after.PSObject.Properties[$id].Value
        foreach($field in @('level','researched','enabled','visible_when_disabled')){
          Assert-Session ($before.PSObject.Properties[$field].Value -ceq $after.PSObject.Properties[$field].Value) "$Stage private-credit $id $field changed"
        }
      }
    }else{
      Assert-Session ($null -eq $privateWitness) "$Stage unexpected private-credit witness"
    }
    if($Stage-ceq'ready') {
      Assert-LibraryWitnessBoolean $live 'native_laboratory_completion_by_script' $false $Stage
      Assert-LibraryWitnessInteger $live 'science_consumed_per_named_pack' 2 $Stage
      Assert-LibraryWitnessBoolean $live 'fixture_accelerates_gear_count_and_time_only' $true $Stage
      Assert-LibraryWitnessBoolean $live 'ordinary_tuning_qualified' $false $Stage
      Assert-LibraryWitnessBoolean $live 'root_and_query_identity_preserved' $true $Stage
      Assert-LibraryWitnessBoolean $live 'cross_force_view_state_preserved' $true $Stage
      Assert-LibraryWitnessInteger $live 'gear_level' 1 $Stage
      $productivity = $live.PSObject.Properties['gear_productivity']
      Assert-Session ($null -ne $productivity -and (Test-LibraryInteger $productivity.Value) -and [int64]$productivity.Value -eq 0) 'ready Library gear_productivity differs'
      Assert-LibraryWitnessInteger $witness 'screenshot_calls' 0 $Stage
      Assert-LibraryWitnessBoolean $witness 'availability_terminal_labels_checked' $false $Stage
    } else {
      Assert-LibraryLiveRefresh $witness $Stage
      Assert-LibraryWitnessBoolean $witness 'first_open' $true $Stage
      Assert-LibraryWitnessBoolean $witness 'search' $true $Stage
      Assert-LibraryWitnessBoolean $witness 'refresh' $true $Stage
      $captures=if($Stage-ceq'rejoin-ready'){6}elseif($Stage-ceq'restart-ready'){8}else{10}
      Assert-LibraryWitnessInteger $witness 'screenshot_calls' $captures $Stage
      Assert-LibraryWitnessBoolean $witness 'availability_terminal_labels_checked' $true $Stage
      if($Stage-cne'rejoin-ready'){Assert-LibraryWitnessBoolean $witness 'reopen' $true $Stage}
    }
  } else {
    Assert-Session ($witness.actual_join_events -eq $ExpectedJoins) "$Stage witness join count differs"
    Assert-Session ($witness.two_connected_clients_required -eq $true) "$Stage witness lacks native two-client checks"
    foreach($field in @('runtime_owned_state_checked','physical_rates_checked','foreign_offsets_preserved')) {
      $expected=$Stage-cne'ready'
      Assert-Session ($witness.PSObject.Properties[$field] -and $witness.$field -eq $expected) "$Stage witness lacks scripted-effects $field"
    }
  }
  return $rows[0]
}
function Get-StandaloneIdentityDiscoveryMarker([string]$Text) {
  $rows=[Collections.Generic.List[object]]::new()
  foreach($match in [regex]::Matches($Text,'\[MIR5_LIBRARY_STANDALONE_IDENTITY\] (\{[^\r\n]+\})')){
    try{$row=$match.Groups[1].Value|ConvertFrom-Json}catch{continue}
    $rows.Add($row)
  }
  if($rows.Count-eq0){return $null}
  Assert-Session ($rows.Count-eq1) 'standalone identity discovery marker is duplicated'
  $row=$rows[0]
  Assert-Session ($row.case -ceq 'library-multiplayer' -and $row.stage -ceq 'identity-discovery' -and $row.status -ceq 'passed') 'standalone identity discovery marker identity differs'
  Assert-Session ((Test-LibraryInteger $row.ticks_after_last_join) -and [int64]$row.ticks_after_last_join -ge 120) 'standalone identity discovery wait differs'
  foreach($field in @('two_connected_clients_required','stop_before_initial_gui')){
    $property=$row.PSObject.Properties[$field]
    Assert-Session ($null-ne$property -and $property.Value -is [bool] -and $property.Value-eq$true) "standalone identity discovery $field differs"
  }
  $personalStateChecked=$row.PSObject.Properties['personal_state_checked']
  Assert-Session ($null-ne$personalStateChecked -and $personalStateChecked.Value -is [bool] -and $personalStateChecked.Value-eq$false) 'standalone identity discovery incorrectly claims a personal-state check'
  Assert-Session ((Test-LibraryInteger $row.shared_force_index) -and [int64]$row.shared_force_index -gt 0) 'standalone identity discovery force differs'
  Assert-Session ((Test-LibraryInteger $row.screenshot_calls) -and [int64]$row.screenshot_calls -eq 0) 'standalone identity discovery took a screenshot'
  $players=@($row.players)
  Assert-Session ($players.Count-eq2) 'standalone identity discovery player count differs'
  $indices=@();$names=@();$locales=@();$forces=@()
  foreach($player in $players){
    $nameBytes=if($player.name -is [string]){[Text.UTF8Encoding]::new($false).GetByteCount([string]$player.name)}else{0}
    Assert-Session ((Test-LibraryInteger $player.index) -and [int64]$player.index -gt 0 -and $player.name -is [string] -and $nameBytes -ge 1 -and $nameBytes -le 256 -and $player.name -notmatch '[\r\n]' -and $player.locale -in @('en','de') -and (Test-LibraryInteger $player.force_index)) 'standalone identity discovery player shape differs'
    $indices+=[int64]$player.index;$names+=[string]$player.name;$locales+=[string]$player.locale;$forces+=[int64]$player.force_index
  }
  Assert-Session ((@($indices|Select-Object -Unique)).Count-eq2 -and (@($names|Select-Object -Unique)).Count-eq2 -and ((@($locales|Sort-Object)-join ',') -ceq 'de,en') -and (@($forces|Select-Object -Unique).Count-eq1)) 'standalone identity discovery players are not distinct shared-force en/de clients'
  Assert-Session ([int64]$forces[0] -eq [int64]$row.shared_force_index) 'standalone identity discovery shared force differs'
  return $row
}
function Test-ApiClientNumber([object]$Value) {
  return $Value -is [int] -or $Value -is [long] -or $Value -is [double]
}
function Assert-ApiClientLoadMarker([object]$Row,[string]$Marker,[bool]$ExpectedResearched,[string]$Phase,[string]$Client) {
  $expected=@('stage','tick','reload_researched','reload_level','reload_manual_crafting_speed_modifier')
  $properties=@($Row.PSObject.Properties.Name)
  Assert-Session ($properties.Count -eq $expected.Count -and ((@($properties|Sort-Object)-join '|') -ceq (@($expected|Sort-Object)-join '|'))) "$Phase $Client $Marker marker shape differs"
  Assert-Session ($Row.stage -is [string] -and $Row.stage -ceq 'load') "$Phase $Client $Marker marker stage differs"
  Assert-Session ((Test-LibraryInteger $Row.tick) -and [int64]$Row.tick -ge 0) "$Phase $Client $Marker marker tick differs"
  Assert-Session ($Row.reload_researched -is [bool] -and $Row.reload_researched -eq $ExpectedResearched) "$Phase $Client $Marker marker researched state differs"
  Assert-Session ((Test-LibraryInteger $Row.reload_level) -and [int64]$Row.reload_level -eq 1) "$Phase $Client $Marker marker level differs"
  Assert-Session ((Test-ApiClientNumber $Row.reload_manual_crafting_speed_modifier) -and [Math]::Abs([double]$Row.reload_manual_crafting_speed_modifier - .05) -le .000001) "$Phase $Client $Marker marker modifier differs"
}
function Get-ApiClientLoadMarkers([string]$Text,[string]$Phase,[string]$Client) {
  $markers=@(
    [ordered]@{name='MIR5_API_ALPHA';researched=$true},
    [ordered]@{name='MIR5_API_BETA';researched=$false}
  )
  $result=[ordered]@{phase=$Phase;client=$Client}
  foreach($expected in $markers){
    $rows=[Collections.Generic.List[object]]::new()
    foreach($match in [regex]::Matches($Text,('\['+[regex]::Escape([string]$expected.name)+'\] RESULT (\{[^\r\n]+\})'))){
      try{$row=$match.Groups[1].Value|ConvertFrom-Json}catch{return $null}
      $rows.Add($row)
    }
    if($rows.Count -eq 0){return $null}
    Assert-Session ($rows.Count -eq 1) "$Phase $Client $($expected.name) marker count differs"
    Assert-ApiClientLoadMarker $rows[0] ([string]$expected.name) ([bool]$expected.researched) $Phase $Client
    $result[[string]$expected.name]=$rows[0]
  }
  [pscustomobject]$result
}
function Get-ClientLogDelta([string]$Before,[string]$Path) {
  $current=Read-LogText $Path
  if([string]::IsNullOrEmpty($current) -or $current -ceq $Before){return $null}
  if(-not [string]::IsNullOrEmpty($Before) -and $current.StartsWith($Before,[StringComparison]::Ordinal)){
    return $current.Substring($Before.Length)
  }
  return $current
}
function Assert-PairedBrowserInteger([object]$Value, [int]$Expected, [string]$Field, [string]$Stage) {
  Assert-Session ((Test-LibraryInteger $Value) -and [int64]$Value -eq $Expected) "$Stage paired Browser $Field differs"
}
function Assert-PairedBrowserBoolean([object]$Value, [bool]$Expected, [string]$Field, [string]$Stage) {
  Assert-Session ($Value -is [bool] -and $Value -eq $Expected) "$Stage paired Browser $Field differs"
}
function Get-PairedBrowserStageMarker([string]$Text, [string]$Stage, [string]$ExpectedArm) {
  $expectations = @{
    'ready' = @{ status='ready'; joins=0; actions=0; screenshots=0 }
    'first-open' = @{ status='observed'; joins=2; actions=2; screenshots=2 }
    'search' = @{ status='observed'; joins=2; actions=2; screenshots=6 }
    'refresh' = @{ status='observed'; joins=2; actions=2; screenshots=8 }
    'restart-ready' = @{ status='ready'; joins=2; actions=2; screenshots=8 }
    'reopen' = @{ status='observed'; joins=4; actions=2; screenshots=10 }
    'completed' = @{ status='passed'; joins=4; actions=2; screenshots=12 }
  }
  Assert-Session $expectations.ContainsKey($Stage) "unsupported paired Browser stage: $Stage"
  $rows = [Collections.Generic.List[object]]::new()
  $matches = [regex]::Matches($Text, '\[MIR5_LIBRARY_PAIRED_BROWSER\] ([^\r\n]+)(?:\r?\n|$)')
  foreach ($match in $matches) {
    $raw = $match.Groups[1].Value
    try { $row = $raw | ConvertFrom-Json }
    catch {
      $atEnd = $match.Index + $match.Length -eq $Text.Length
      if ($atEnd -and -not $Text.EndsWith("`n")) { continue }
      throw '[mir5-multiplayer-session] paired Browser marker is malformed'
    }
    Assert-Session (($row.schema -is [long] -or $row.schema -is [int]) -and [int64]$row.schema -eq 1 -and $row.case -ceq 'library-paired-browser') 'paired Browser marker identity differs'
    Assert-Session ($row.stage -is [string] -and $expectations.ContainsKey($row.stage)) 'paired Browser marker stage differs'
    if ($row.stage -ceq $Stage) { $rows.Add($row) }
  }
  if ($rows.Count -eq 0) { return $null }
  Assert-Session ($rows.Count -eq 1) "paired Browser marker is duplicated: $Stage"
  $row = $rows[0]
  $expected = $expectations[$Stage]
  Assert-Session ($row.status -is [string] -and $row.status -ceq $expected.status) "$Stage paired Browser status differs"
  Assert-Session ($row.arm -is [string] -and $row.arm -ceq $ExpectedArm) "$Stage paired Browser arm differs"
  Assert-Session ($row.requested_family -is [string] -and $row.requested_family -ceq 'all') "$Stage paired Browser requested family differs"
  $familyVerified = $Stage -cin @('first-open','search','refresh','reopen')
  Assert-PairedBrowserBoolean $row.native_family_verified $familyVerified 'native_family_verified' $Stage
  Assert-PairedBrowserInteger $row.join_events $expected.joins 'join_events' $Stage
  Assert-PairedBrowserInteger $row.action_call_count $expected.actions 'action_call_count' $Stage
  Assert-PairedBrowserInteger $row.screenshot_calls $expected.screenshots 'screenshot_calls' $Stage
  Assert-PairedBrowserBoolean $row.native_snapshot_unchanged $true 'native_snapshot_unchanged' $Stage
  Assert-PairedBrowserBoolean $row.profiler_observation_only $true 'profiler_observation_only' $Stage
  Assert-PairedBrowserBoolean $row.performance_acceptance $false 'performance_acceptance' $Stage
  return $row
}
function Wait-PairedBrowserClientCompletion([object[]]$Clients, [string]$ExpectedArm) {
  foreach ($client in $Clients) {
    $clientLogPath = $client.native_log_path
    # The host can finish a simulation tick before either client reaches it.
    # Observe each owned peer's completion before ending its memory window.
    [void](Wait-For ("paired Browser $($client.name) completed marker") {
      param($ignored)
      Get-PairedBrowserStageMarker (Read-LogText $clientLogPath) 'completed' $ExpectedArm
    })
  }
}
function Get-PairedBrowserProfilerMarkers([string]$Text, [string[]]$ExpectedActions) {
  $allowed = @('first_open','search','refresh','reopen')
  $rows = [Collections.Generic.List[object]]::new()
  foreach ($match in [regex]::Matches($Text, '\[MIR5_LIBRARY_PROFILE\] ([^\r\n]+)(?:\r?\n|$)')) {
    $raw = $match.Groups[1].Value
    $parsed = [regex]::Match($raw, '^(first_open|search|refresh|reopen)\s+.+$')
    Assert-Session $parsed.Success 'paired Browser profiler marker grammar differs'
    $rows.Add([pscustomobject]@{ action=[string]$parsed.Groups[1].Value; raw_line=$match.Value.TrimEnd("`r","`n") })
  }
  foreach ($action in $allowed) {
    $count = @($rows | Where-Object { $_.action -ceq $action }).Count
    $expected = if ($action -in $ExpectedActions) { 1 } else { 0 }
    Assert-Session ($count -eq $expected) "paired Browser profiler action differs: $action"
  }
  return @($rows)
}
function Wait-For([string]$Description, [scriptblock]$Predicate) {
  while ([DateTime]::UtcNow -lt $deadline) {
    Assert-Active
    $value = & $Predicate (Read-LiveText)
    if ($null -ne $value -and $value -ne $false) { return $value }
    $delayMilliseconds = 200
    if ($null -ne $processMemorySampler) {
      $delayMilliseconds = Get-MIROwnedProcessMemorySleepMilliseconds -Sampler $processMemorySampler -MaximumDelayMilliseconds $delayMilliseconds
    }
    Start-Sleep -Milliseconds $delayMilliseconds
  }
  throw "timed out waiting for $Description; native diagnostics are in $workroot"
}
function Find-Screenshots([string[]]$Stages) {
  $files = [Collections.Generic.List[string]]::new()
  $indices = @{}
  foreach ($expected in @($screenshotPatterns | Where-Object { $_.stage -in $Stages })) {
    $parent = [IO.Path]::GetDirectoryName($expected.path)
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) { return $null }
    # A wildcard such as first-open-*.png also matches the distinct
    # first-open-settled-1.png stage. Require this exact stage and one native
    # player index before counting; duplicate indexes still refuse below.
    $exactStage = '^' + [regex]::Escape($expected.stage) + '-[12][.]png$'
    $matches = @(Get-ChildItem -LiteralPath $parent -File | Where-Object { $_.Name -like $expected.leaf -and $_.Name -cmatch $exactStage })
    if ($matches.Count -ne 1) { return $null }
    $path = Resolve-BuildInput $matches[0].FullName 'Leaf' 'captured screenshot'
    if (-not (Test-Png1280x720 $path)) { return $null }
    $filenamePattern = if($fixtureCase -ceq 'library-paired-browser'){'^(first-open|first-open-settled|search|refresh|reopen|reopen-settled)-([12])[.]png$'}else{'^(availability|initial|settled|rejoin|restart)-([12])[.]png$'}
    $match = [regex]::Match($matches[0].Name, $filenamePattern)
    Assert-Session $match.Success 'captured screenshot filename differs'
    if ($indices.ContainsKey($expected.client) -and $indices[$expected.client] -ne $match.Groups[2].Value) {
      throw "screenshot player index changed for $($expected.client)"
    }
    $indices[$expected.client] = $match.Groups[2].Value
    $files.Add($path)
  }
  if (($fixtureCase -ceq 'library-multiplayer' -and $Stages.Count -eq 5) -or ($fixtureCase -ceq 'library-paired-browser' -and $Stages.Count -in @(4,6))) {
    Assert-Session ($indices.Count -eq 2 -and (@($indices.Values | Select-Object -Unique)).Count -eq 2) 'client screenshot player indexes are not distinct and stable'
  }
  return [pscustomobject]@{files=@($files);indexes=$indices}
}

$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$buildRoot = Resolve-Existing (Join-Path $repoRoot 'build') 'Container' 'checkout build'
if ($SelfCheck) {
  $file = Resolve-BuildInput $CheckFile 'Leaf' 'self-check build file'
  $directory = Resolve-BuildInput $CheckDirectory 'Container' 'self-check build directory'
  $candidate = Resolve-BuildOutput (Join-Path $directory 'mir5-multiplayer-self-check.output') 'self-check output'
  [pscustomobject]@{status='passed-nonnative-helper-self-check';file=$file;directory=$directory;output_candidate=$candidate}
  return
}
if ($RconSelfCheck) {
  Assert-Session ($RconCheckPort -gt 0 -and $RconCheckPort -le 65535) 'RCON self-check port is invalid'
  Assert-Session ($RconCheckPassword -cmatch '^[A-Fa-f0-9]{8}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{12}$') 'RCON self-check password must be a temporary GUID'
  $canonicalLoopbackRconHelper=(Resolve-Path -LiteralPath $loopbackRconHelper).Path
  $canonicalLoopbackRconRead=$null
  try {
    $canonicalLoopbackRconRead=[IO.File]::Open($canonicalLoopbackRconHelper,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
    . $canonicalLoopbackRconHelper
  } finally {
    if($null-ne$canonicalLoopbackRconRead){$canonicalLoopbackRconRead.Dispose()}
  }
  Invoke-LoopbackRconKicks $RconCheckPort $RconCheckPassword
  [pscustomobject]@{status='passed-nonnative-rcon-self-check';port=$RconCheckPort;commands=2}
  return
}
$specPath = Resolve-BuildInput $SpecPath 'Leaf' 'session spec'
if($ExpectedSpecSha256){
  $specBytes=[IO.File]::ReadAllBytes($specPath)
  $specSha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($specBytes))
  Assert-Session ($specSha256 -ceq $ExpectedSpecSha256.ToUpperInvariant()) 'session spec hash differs'
  $spec=[Text.UTF8Encoding]::new($false,$true).GetString($specBytes) | ConvertFrom-Json -AsHashtable
}else{
  $spec = Get-Content -LiteralPath $specPath -Raw | ConvertFrom-Json -AsHashtable
}
$fixtureCase=if($spec.ContainsKey('case')){[string]$spec.case}else{'library-multiplayer'}
Assert-Session ($fixtureCase-cin@('library-multiplayer','library-paired-browser','scripted-effects-multiplayer','library-row-identity-native')) 'unsupported multiplayer fixture case'
$rowIdentity=$fixtureCase -ceq 'library-row-identity-native'
if($rowIdentity){
  Assert-Session ($ExpectedSpecSha256 -and $spec.ContainsKey('row_identity_session_id') -and
    (Test-LibraryInteger $spec.row_identity_session_id)) 'Library row identity requires a pinned session and desktop identity'
  . (Join-Path $PSScriptRoot 'lib/validation/LibraryRowIdentityScenario.ps1')
  Assert-MIRLibraryRowIdentityDesktop $spec.row_identity_session_id
  $rowIdentityPins=Get-MIRLibraryRowIdentityPins
}else{
  Assert-Session (-not $spec.ContainsKey('row_identity_session_id')) 'unexpected Library row identity desktop binding'
}
$standaloneIdentityDiscovery=$false
if($spec.ContainsKey('standalone_identity_discovery')){
  Assert-Session ($fixtureCase-ceq'library-multiplayer' -and $spec.standalone_identity_discovery -is [bool] -and $spec.standalone_identity_discovery) 'standalone identity discovery mode differs'
  Assert-Session ($spec.ContainsKey('identity_discovery') -and $spec.identity_discovery -is [System.Collections.IDictionary]) 'standalone identity discovery binding is absent'
  $identityBinding=$spec.identity_discovery
  $expectedIdentity=[ordered]@{
    engine_sha256='8DC3979B88784C111D51EC942F04345554635A1B93B7BD7CF536A1E7E903DB38'
    mir_archive_sha256='C563CB5B96C9E64CB3373BDB60CF5C8B7D3C97E93EADB8F924443C703CDC024D'
    observer_archive_sha256='A15A7D628D66953D2E0C4D4FA288F47CBF9C5678327C7EB3D23ADB5DC78331C0'
    fixture_version='0.1.1';environmental_only=$true
  }
  Assert-Session ($identityBinding.Count-eq($expectedIdentity.Count+1)) 'standalone identity discovery binding shape differs'
  foreach($entry in $expectedIdentity.GetEnumerator()){
    Assert-Session ($identityBinding.Contains($entry.Key) -and $identityBinding[$entry.Key].GetType() -eq $entry.Value.GetType() -and $identityBinding[$entry.Key] -ceq $entry.Value) "standalone identity discovery binding differs: $($entry.Key)"
  }
  Assert-Session ($identityBinding.Contains('join_budget_seconds') -and (Test-LibraryInteger $identityBinding.join_budget_seconds) -and [int64]$identityBinding.join_budget_seconds -eq 180) 'standalone identity discovery binding differs: join_budget_seconds'
  $standaloneIdentityDiscovery=$true
}
$apiClientConsumers=$false
if($spec.ContainsKey('api_client_consumers')){
  Assert-Session ($fixtureCase-ceq'library-multiplayer' -and $spec.api_client_consumers -is [bool] -and $spec.api_client_consumers) 'API client consumer mode differs'
  $apiClientConsumers=$true
}
$spaceAgeLibrary=$false
if($spec.ContainsKey('space_age_library')){
  Assert-Session ($fixtureCase-ceq'library-multiplayer' -and $spec.space_age_library -is [bool] -and $spec.space_age_library -and $apiClientConsumers -and -not $standaloneIdentityDiscovery) 'Space Age Library mode differs'
  $spaceAgeLibrary=$true
}
if($spec.ContainsKey('private_credit_checks')){
  Assert-Session ($fixtureCase-ceq'library-multiplayer' -and $spec.private_credit_checks -is [bool] -and $spec.private_credit_checks -and $apiClientConsumers -and -not $standaloneIdentityDiscovery) 'Private-credit Library mode differs'
}
$collectProcessMemoryObservations = Get-ProcessMemoryObservationOptIn -Spec $spec -FixtureCase $fixtureCase
$collectProcessLifetimePeaks = Get-ProcessLifetimePeakOptIn -Spec $spec -FixtureCase $fixtureCase -CollectMemory $collectProcessMemoryObservations
$markerPrefix=switch($fixtureCase){'library-multiplayer'{'MIR5_LIBRARY_MULTIPLAYER'};'library-paired-browser'{'MIR5_LIBRARY_PAIRED_BROWSER'};default{'MIR5_SCRIPTED_EFFECTS_MULTIPLAYER'}}
$clientGraphics=@(if($fixtureCase-ceq'scripted-effects-multiplayer' -or $spaceAgeLibrary){'--force-graphics-preset';'low';'--video-memory-usage';'low'})
foreach ($field in @('engine','engine_sha256','archive_library','workroot','seed_save','seed_sha256','server_config','server_settings','server_write_data','port','rcon_port','rcon_password','loopback_rcon','clients','expected_screenshots')) {
  Assert-Session $spec.ContainsKey($field) "session spec lacks $field"
}
$engine = Resolve-Existing ([string]$spec.engine) 'Leaf' 'engine'
Assert-Session ([string]$spec.engine_sha256 -cmatch '^[A-Fa-f0-9]{64}$') 'engine hash is invalid'
$engineSha=Get-SessionHash $engine
Assert-Session ($engineSha -ceq ([string]$spec.engine_sha256).ToUpperInvariant()) 'engine hash differs'
Assert-Session (-not $rowIdentity -or ($engineSha -ceq $rowIdentityPins.engine -and
  $spec.seed_sha256 -ceq $rowIdentityPins.seed)) 'Library row identity engine or retained seed differs'
Assert-Session (-not $standaloneIdentityDiscovery -or $engineSha -ceq [string]$identityBinding.engine_sha256) 'standalone identity discovery engine differs'
$libraryWitnessTarget=$null
if($fixtureCase-ceq'library-multiplayer'){$libraryWitnessTarget=Get-LibraryWitnessTarget $spec $engineSha}
if($fixtureCase-ceq'library-multiplayer'){
  Assert-LibraryWitnessIdentityMode $standaloneIdentityDiscovery $libraryWitnessTarget
}
Assert-Session (-not $apiClientConsumers -or
  ($libraryWitnessTarget.base -ceq '2.1.23' -and $libraryWitnessTarget.mir -ceq '5.0.21000') -or
  ($libraryWitnessTarget.base -ceq '2.1.24' -and $libraryWitnessTarget.mir -ceq '5.0.21017' -and $spec.ContainsKey('linux_private_displays')) -or
  ($spec.ContainsKey('private_credit_checks') -and $spec.private_credit_checks -and
    $libraryWitnessTarget.base -ceq '2.0.77' -and $libraryWitnessTarget.mir -ceq '5.0.20000')) 'API client consumer target differs'
$library = Resolve-Existing ([string]$spec.archive_library) 'Container' 'archive library'
if($spec.ContainsKey('linux_write_storage')){
  Assert-Session ([bool]$ExpectedSpecSha256) 'Linux session write binding requires a pinned spec'
  . (Join-Path $PSScriptRoot 'lib/validation/NativeProbeCommon.ps1')
  . (Join-Path $PSScriptRoot 'lib/validation/ResourceGovernor.ps1')
  $writePaths=Get-LinuxSessionWritePaths -Spec $spec -SpecPath $specPath -Library $library
  # From here runtime artifacts are checked against the selected data root.
  # The control specification was already read from the checkout build.
  $buildRoot=$writePaths.root
  $seed=Resolve-Existing $writePaths.seed 'Leaf' 'seed save'
}else{
  $seed=Resolve-BuildInput ([string]$spec.seed_save) 'Leaf' 'seed save'
}
$workroot = Resolve-BuildInput ([string]$spec.workroot) 'Container' 'workroot'
Assert-Session ([string]$spec.seed_sha256 -cmatch '^[A-Fa-f0-9]{64}$') 'seed hash is invalid'
$seedHash = Get-SessionHash $seed
Assert-Session ($seedHash -ceq ([string]$spec.seed_sha256).ToUpperInvariant()) 'seed save hash differs'
$serverConfig = Resolve-BuildInput ([string]$spec.server_config) 'Leaf' 'server config'
$serverSettings = Resolve-BuildInput ([string]$spec.server_settings) 'Leaf' 'server settings'
$serverWriteData = Resolve-BuildInput ([string]$spec.server_write_data) 'Container' 'server write-data'
$serverPort=[int]$spec.port
Assert-Session ($serverPort -ge 1024 -and $serverPort -le 65535) 'server port must be an OS-assigned loopback user port'
$rconPort = [int]$spec.rcon_port
Assert-Session ($rconPort -ge 1024 -and $rconPort -le 65535) 'RCON port must be an OS-assigned loopback user port'
$rconPassword = [string]$spec.rcon_password
Assert-Session ($rconPassword -cmatch '^[A-Fa-f0-9]{8}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{4}-[A-Fa-f0-9]{12}$') 'RCON password must be a temporary GUID'
$loopbackBinding=$spec.loopback_rcon
Assert-Session ($loopbackBinding-is[System.Collections.IDictionary]-and$loopbackBinding.Keys.Count-eq3-and$loopbackBinding.Contains('path')-and$loopbackBinding.Contains('bytes')-and$loopbackBinding.Contains('sha256')) 'RCON helper binding differs'
$boundLoopbackHelper=Resolve-Existing ([string]$loopbackBinding.path) 'Leaf' 'RCON helper'
$expectedLoopbackHelper=(Resolve-Path -LiteralPath $loopbackRconHelper).Path
Assert-Session ($boundLoopbackHelper-ceq$expectedLoopbackHelper-and($loopbackBinding.bytes-is[int]-or$loopbackBinding.bytes-is[long])-and[string]$loopbackBinding.sha256-cmatch'^[A-Fa-f0-9]{64}$') 'RCON helper binding differs'
$boundLoopbackRconRead=$null
try {
  $boundLoopbackRconRead=[IO.File]::Open($expectedLoopbackHelper,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::Read)
  $loopbackRconSha=[Security.Cryptography.SHA256]::Create()
  try{$actualLoopbackRconSha=-join($loopbackRconSha.ComputeHash($boundLoopbackRconRead)|ForEach-Object {$_.ToString('X2')})}finally{$loopbackRconSha.Dispose()}
  Assert-Session ([int64]$loopbackBinding.bytes-eq$boundLoopbackRconRead.Length-and$actualLoopbackRconSha-ceq([string]$loopbackBinding.sha256).ToUpperInvariant()) 'RCON helper binding differs'
  . $expectedLoopbackHelper
} finally {
  if($null-ne$boundLoopbackRconRead){$boundLoopbackRconRead.Dispose()}
}
$settings = Get-Content -LiteralPath $serverSettings -Raw | ConvertFrom-Json -AsHashtable
Assert-Session ($settings.ContainsKey('require_user_verification') -and $settings.require_user_verification -eq $false) 'server settings must disable user verification'
$clients = @($spec.clients)
Assert-Session ($clients.Count -eq $(if($rowIdentity){1}else{2})) 'session client count differs'
$names = [Collections.Generic.List[string]]::new()
$configs = [Collections.Generic.List[string]]::new()
$writeData = [Collections.Generic.List[string]]::new()
$ports = [Collections.Generic.List[int]]::new()
foreach ($client in $clients) {
  foreach ($field in @('name','locale','config','write_data','port')) { Assert-Session $client.ContainsKey($field) "client spec lacks $field" }
  Assert-Session ([string]$client.name -cmatch '^[A-Za-z0-9_-]+$' -and -not $names.Contains([string]$client.name)) 'client names must be distinct literal identifiers'
  Assert-Session ([string]$client.locale -in @('en','de')) 'client locale must be en or de'
  $null = $names.Add([string]$client.name)
  $client.config = Resolve-BuildInput ([string]$client.config) 'Leaf' ("client $($client.name) config")
  $client.write_data = Resolve-BuildInput ([string]$client.write_data) 'Container' ("client $($client.name) write-data")
  Assert-Session (-not $configs.Contains([string]$client.config) -and -not $writeData.Contains([string]$client.write_data)) 'client configs and write-data must be distinct'
  $null = $configs.Add([string]$client.config); $null = $writeData.Add([string]$client.write_data)
  Assert-Session ([int]$client.port -ge 1024 -and [int]$client.port -le 65535 -and [int]$client.port -ne $serverPort -and -not $ports.Contains([int]$client.port)) 'client loopback user ports must be distinct from each other and server'
  $null = $ports.Add([int]$client.port)
}
if($rowIdentity){
  Assert-Session ($clients[0].locale -ceq 'en' -and $names[0] -ceq 'MIR5English' -and
    $settings.max_players -eq 1 -and @($spec.expected_screenshots).Count -eq 0) 'Library row identity requires one English client'
}else{
  Assert-Session (($clients.locale | Sort-Object) -join ',' -ceq 'de,en') 'two client locales must be en and de'
  if($standaloneIdentityDiscovery){
    Assert-Session ((@($names | Sort-Object) -join ',') -ceq 'standalone-de,standalone-en') 'standalone identity discovery client labels differ'
  }else{
    Assert-Session ((@($names | Sort-Object) -join ',') -ceq 'MIR5Deutsch,MIR5English') 'two client identities must be MIR5English and MIR5Deutsch'
  }
}
$linuxPrivateDisplays=$null
$linuxPairedBrowser = $IsLinux -and $fixtureCase -ceq 'library-paired-browser' -and
  $engineSha -ceq '09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3'
Assert-Session (-not $linuxPairedBrowser -or $spec.ContainsKey('linux_private_displays')) 'Linux paired Browser requires private displays'
$linuxServerAllocatorBinding=$null
if($spec.ContainsKey('linux_server_allocator')){
  Assert-Session ($ExpectedSpecSha256-and$linuxPairedBrowser-and$spec.linux_server_allocator-is[Collections.IDictionary]-and$spec.ContainsKey('linux_private_displays')-and$spec.linux_private_displays-is[Collections.IDictionary]) 'allocator control requires a pinned exact Linux paired spec'
  $linuxServerAllocatorBinding=Get-MIRLinuxLibraryServerAllocatorBinding -Descriptor $spec.linux_server_allocator -FixtureCase $fixtureCase -EngineSha256 $engineSha -PrivateDisplays $true -CollectMemory $collectProcessMemoryObservations -CollectLifetimePeaks $collectProcessLifetimePeaks
}

if($spec.ContainsKey('linux_private_displays')){
  Assert-Session ($linuxPairedBrowser -or
    ($fixtureCase-ceq'library-multiplayer'-and$apiClientConsumers-and-not$standaloneIdentityDiscovery)) 'private displays differ from the current Library route'
  Assert-Session ($spec.linux_private_displays-is[System.Collections.IDictionary]) 'private display binding differs'
  $linuxPrivateDisplays=$spec.linux_private_displays
  Assert-Session ($linuxPrivateDisplays.Keys.Count-eq8-and$linuxPrivateDisplays.Contains('python')-and$linuxPrivateDisplays.Contains('display_cli')-and$linuxPrivateDisplays.Contains('display_cli_sha256')-and$linuxPrivateDisplays.Contains('display_module_sha256')-and$linuxPrivateDisplays.Contains('checkout')-and$linuxPrivateDisplays.Contains('probe_display')-and$linuxPrivateDisplays.Contains('probe_display_sha256')-and$linuxPrivateDisplays.Contains('roles')) 'private display binding shape differs'
  foreach($field in @('python','display_cli','checkout')){Assert-Session ($linuxPrivateDisplays[$field]-is[string]-and-not[string]::IsNullOrWhiteSpace([string]$linuxPrivateDisplays[$field])) "private display binding differs: $field"}
  foreach($field in @('display_cli_sha256','display_module_sha256')){Assert-Session ($linuxPrivateDisplays[$field]-is[string]-and[string]$linuxPrivateDisplays[$field]-cmatch'^[A-Fa-f0-9]{64}$') "private display hash differs: $field"}
  $linuxPrivateDisplays.python=Resolve-Existing ([string]$linuxPrivateDisplays.python) 'Leaf' 'private display Python'
  $linuxPrivateDisplays.display_cli=Assert-PrivateDisplayProgramPins
  $linuxPrivateDisplays.checkout=Resolve-Existing ([string]$linuxPrivateDisplays.checkout) 'Container' 'private display checkout'
  $linuxPrivateDisplays.probe_display=Resolve-Existing ([string]$linuxPrivateDisplays.probe_display) 'Leaf' 'private display probe'
  Assert-Session ([string]$linuxPrivateDisplays.probe_display_sha256-cmatch'^[A-Fa-f0-9]{64}'-and(Get-SessionHash $linuxPrivateDisplays.probe_display)-ceq([string]$linuxPrivateDisplays.probe_display_sha256).ToUpperInvariant()-and[string]$linuxPrivateDisplays.probe_display_sha256-ceq'F2DF1A32CA48119010E5DBE42326B3ED46E13A01A08B487AFDF0CDA5B180B423') 'private display probe hash differs'
  Assert-Session ((Get-SessionHash $linuxPrivateDisplays.python)-ceq(Get-PrivateDisplayProbePythonPin)) 'private display Python hash differs'
  $roles=@($linuxPrivateDisplays.roles);Assert-Session ($roles.Count-eq2) 'private display role count differs'
  $roleLocales=[Collections.Generic.List[string]]::new()
  foreach($role in $roles){
    foreach($field in @('locale','role','display','geometry','plan','plan_sha256','ready','result','role_root','authority')){Assert-Session ($role.ContainsKey($field)) "private display role lacks $field"}
    Assert-Session ($role.locale-in@('en','de')-and-not$roleLocales.Contains([string]$role.locale)-and$role.role-ceq('client-'+[string]$role.locale)-and$role.display-ceq(':'+[string]$(if($role.locale-ceq'en'){193}else{194}))-and$role.geometry-ceq'1280x720') 'private display role differs'
    $null=$roleLocales.Add([string]$role.locale)
    $role.plan=Resolve-BuildInput ([string]$role.plan) 'Leaf' 'private display role plan'
    $role.role_root=Resolve-BuildInput ([string]$role.role_root) 'Container' 'private display role root'
    Assert-Session ([string]$role.plan_sha256-cmatch'^[A-Fa-f0-9]{64}$'-and(Get-SessionHash $role.plan)-ceq([string]$role.plan_sha256).ToUpperInvariant()) 'private display plan hash differs'
    foreach($field in @('authority','ready','result')){
      $candidate=Resolve-BuildOutput ([string]$role[$field]) ("private display role $field")
      Assert-Session ((Split-Path -Parent $candidate)-ceq[string]$role.role_root) "private display $field differs"
      $role[$field]=$candidate
    }
    Assert-Session (-not(Test-Path -LiteralPath $role.ready)-and-not(Test-Path -LiteralPath $role.result)-and-not(Test-Path -LiteralPath $role.authority)) 'private display role output already exists'
  }
  Assert-Session ((@($roleLocales|Sort-Object)-join',')-ceq'de,en') 'private display locales differ'
}
$pairedArm=$null
if($fixtureCase -ceq 'library-paired-browser'){
  Assert-Session ($spec.ContainsKey('paired_arm') -and $spec.paired_arm -is [string] -and $spec.paired_arm -cin @('published','mir5')) 'paired Browser session arm differs'
  $pairedArm=[string]$spec.paired_arm
}
$restartSave = Resolve-BuildOutput (Join-Path $serverWriteData ('saves/mir5-'+$fixtureCase+'-restart.zip')) 'restart save'
$finalSave = Resolve-BuildOutput (Join-Path $serverWriteData 'saves/mir5-native-complete.zip') 'final save'
$sessionPath = Resolve-BuildOutput (Join-Path $workroot 'session.json') 'session output'
$screenshotPatterns = [Collections.Generic.List[object]]::new()
$patterns = @($spec.expected_screenshots | ForEach-Object { Resolve-BuildOutput ([string]$_) 'expected screenshot pattern' })
if($fixtureCase-ceq'library-multiplayer' -and -not $standaloneIdentityDiscovery) {
 Assert-Session ($patterns.Count -eq 10 -and (@($patterns | Select-Object -Unique)).Count -eq 10) 'session requires ten distinct screenshot patterns'
 foreach ($client in $clients) {
  $root = [IO.Path]::GetFullPath((Join-Path $client.write_data 'script-output/mir5-library-multiplayer'))
  $clientPatterns = @($patterns | Where-Object { Test-Within $root $_ })
  Assert-Session ($clientPatterns.Count -eq 5) "client $($client.name) requires five local screenshot patterns"
  $stages = [Collections.Generic.List[string]]::new()
  foreach ($pattern in $clientPatterns) {
    $relative = [IO.Path]::GetRelativePath($root, $pattern)
    $leaf = [IO.Path]::GetFileName($pattern)
    $name = [regex]::Match($leaf, '^(availability|initial|settled|rejoin|restart)-[*][.]png$')
    Assert-Session ($name.Success -and $relative -ceq $leaf) "screenshot pattern differs for $($client.name)"
    $null = $stages.Add($name.Groups[1].Value)
    $parent = [IO.Path]::GetDirectoryName($pattern)
    if (Test-Path -LiteralPath $parent -PathType Container) {
      Assert-Session (@(Get-ChildItem -LiteralPath $parent -File | Where-Object { $_.Name -like $leaf }).Count -eq 0) "fresh screenshot output already exists: $pattern"
    }
    $screenshotPatterns.Add([pscustomobject]@{client=$client.name;stage=$name.Groups[1].Value;path=$pattern;leaf=$leaf})
  }
  Assert-Session ((@($stages | Sort-Object) -join ',') -ceq 'availability,initial,rejoin,restart,settled') "client $($client.name) screenshot stages differ"
 }
 Assert-Session ($screenshotPatterns.Count -eq 10) 'screenshot patterns do not map exactly to the two clients'
} elseif($fixtureCase-ceq'library-multiplayer') {
 Assert-Session ($patterns.Count-eq0) 'standalone identity discovery must not stage GUI screenshots'
} elseif($fixtureCase-ceq'library-paired-browser') {
  Assert-Session ($patterns.Count -eq 12 -and (@($patterns | Select-Object -Unique)).Count -eq 12) 'paired Browser session requires twelve distinct screenshot patterns'
  foreach ($client in $clients) {
    $root = [IO.Path]::GetFullPath((Join-Path $client.write_data 'script-output/mir5-library-paired-browser'))
    $clientPatterns = @($patterns | Where-Object { Test-Within $root $_ })
    Assert-Session ($clientPatterns.Count -eq 6) "client $($client.name) requires six local paired Browser screenshot patterns"
    $stages = [Collections.Generic.List[string]]::new()
    foreach ($pattern in $clientPatterns) {
      $relative = [IO.Path]::GetRelativePath($root, $pattern)
      $leaf = [IO.Path]::GetFileName($pattern)
      $name = [regex]::Match($leaf, '^(first-open|first-open-settled|search|refresh|reopen|reopen-settled)-[*][.]png$')
      Assert-Session ($name.Success -and $relative -ceq $leaf) "paired Browser screenshot pattern differs for $($client.name)"
      $null = $stages.Add($name.Groups[1].Value)
      $parent = [IO.Path]::GetDirectoryName($pattern)
      if(Test-Path -LiteralPath $parent -PathType Container){Assert-Session (@(Get-ChildItem -LiteralPath $parent -File | Where-Object { $_.Name -like $leaf }).Count -eq 0) "fresh paired Browser screenshot output already exists: $pattern"}
      $screenshotPatterns.Add([pscustomobject]@{client=$client.name;stage=$name.Groups[1].Value;path=$pattern;leaf=$leaf})
    }
    Assert-Session ((@($stages | Sort-Object) -join ',') -ceq 'first-open,first-open-settled,refresh,reopen,reopen-settled,search') "client $($client.name) paired Browser screenshot stages differ"
  }
  Assert-Session ($screenshotPatterns.Count -eq 12) 'paired Browser screenshot patterns do not map exactly to two clients'
} else {
 Assert-Session ($patterns.Count-eq0) 'scripted-effects gameplay case must not claim Library screenshots'
}
foreach ($output in @($restartSave,$finalSave,$sessionPath)) { Assert-Session (-not (Test-Path -LiteralPath $output)) "fresh output already exists: $output" }

$processMemorySampler = $null
$processMemoryObservationPath = $null
if ($collectProcessMemoryObservations) {
  $processMemoryObservationPath = Resolve-BuildOutput (Join-Path $workroot 'process-memory-observations.json') 'process memory observations'
  Assert-Session (-not (Test-Path -LiteralPath $processMemoryObservationPath)) 'fresh process memory observation output already exists'
  $slots = foreach ($phase in $(if($fixtureCase -ceq 'library-paired-browser'){@('initial','restart')}else{@('initial','rejoin','restart')})) {
    foreach ($role in @('server', 'client-en', 'client-de')) {
      [pscustomobject]@{ phase=$phase; role=$role }
    }
  }
  $processMemorySampler = New-MIROwnedProcessMemorySampler -ExpectedSlots @($slots) -IncludeLifetimePeaks:$collectProcessLifetimePeaks
}
$records = [Collections.Generic.List[object]]::new()
$apiClientLoadMarkers = [Collections.Generic.List[object]]::new()
$liveLogs = @((Join-Path $serverWriteData 'factorio-current.log')) + @($clients | ForEach-Object { Join-Path $_.write_data 'factorio-current.log' })
# The leaf permits up to 900 seconds, including its owned display teardown.
# Reserve the final minute for the session's client/server/display cleanup so
# its enclosing 900-second governor does not race a live display at expiry.
$deadline = [DateTime]::UtcNow.AddSeconds($(if($standaloneIdentityDiscovery){180}elseif($null-ne$linuxPrivateDisplays){840}else{900}))
$server = $null; $activeClients = @()
$baseServer = @('--config',$serverConfig,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--rcon-bind',('127.0.0.1:' + [string]$rconPort),'--rcon-password',$rconPassword)
function Start-Server([string]$Name, [string]$Save) {
  Start-Native $Name ($baseServer + @('--start-server',$Save,'--server-settings',$serverSettings,'--bind','127.0.0.1','--port',[string]$serverPort))
}
function Start-Clients([string]$Phase) {
  $discovery=$false
  $privateDisplays=$null
  $privateBinding=Get-Variable -Name linuxPrivateDisplays -ValueOnly -ErrorAction SilentlyContinue
  if($null-ne$privateBinding){$privateDisplays=$privateBinding}
  $mode=Get-Variable -Name standaloneIdentityDiscovery -ValueOnly -ErrorAction SilentlyContinue
  if($null-ne$mode){$discovery=[bool]$mode}
  $expectedJoin=switch -CaseSensitive ($Phase){initial{1};rejoin{2};restart{3};default{throw 'unknown client phase'}}
  $started=[Collections.Generic.List[object]]::new()
  $clientLogBaselines=@{}
  foreach($client in $clients){
    $clientLogPath=Join-Path $client.write_data 'factorio-current.log'
    $clientLogBaselines[[string]$client.name]=Read-LogText $clientLogPath
    $serverLogBefore=Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
    $environment=$null
    if($null-ne$privateDisplays){
      Assert-Session ($displayByLocale.ContainsKey([string]$client.locale)) 'private display locale is unavailable'
      $display=$displayByLocale[[string]$client.locale]
      Assert-PrivateDisplayContinuity $display
      $graphicsRoot=Join-Path $client.write_data ('linux-graphics-'+$Phase)
      Assert-Session (-not(Test-Path -LiteralPath $graphicsRoot)) 'private display phase graphics root already exists'
      $null=New-Item -ItemType Directory -Path $graphicsRoot
      $cache=Join-Path $graphicsRoot 'cache';$configRoot=Join-Path $graphicsRoot 'config'
      foreach($path in @($cache,$configRoot)){$null=New-Item -ItemType Directory -Path $path}
      Assert-Session ([string]::IsNullOrEmpty([string](Get-Item -LiteralPath $display.role.authority -Force).LinkType)) 'private display authority became a link'
      $environment=[ordered]@{DISPLAY=[string]$display.role.display;XAUTHORITY=[string]$display.role.authority;LIBGL_ALWAYS_SOFTWARE='1';MESA_SHADER_CACHE_DISABLE='true';__GL_SHADER_DISK_CACHE='0';XDG_CACHE_HOME=$cache;XDG_CONFIG_HOME=$configRoot}
    }
    $arguments=@('--config',$client.config,'--mod-directory',$library,'--disable-audio','--no-log-rotation','--window-size','1280x720','--mp-connect',('127.0.0.1:'+ $serverPort),'--port',[string]$client.port)+$clientGraphics
    $actor=if($fixtureCase -ceq 'library-row-identity-native'){
      Start-Native ("client-$Phase-$($client.locale)") $arguments $environment -VisibleClient
    }else{
      Start-Native ("client-$Phase-$($client.locale)") $arguments $environment
    }
    $actor | Add-Member -NotePropertyName native_log_path -NotePropertyValue $clientLogPath
    $started.Add($actor)
    # Each native startup writes the shared library's settings cache. Wait
    # until the first real join proves those startup writes finished before
    # starting another client; archive/settings custody stays one exclusive job.
    if($discovery){
      $actualName=Wait-For ("standalone native join of "+$client.locale) {
        $current=Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
        $delta=if($current.StartsWith($serverLogBefore,[StringComparison]::Ordinal)){$current.Substring($serverLogBefore.Length)}else{$current}
        $matches=[regex]::Matches($delta,('(?m)\['+[regex]::Escape($markerPrefix)+'_JOIN\]\s+([^\r\n]{1,256}?)\s+'+[regex]::Escape([string]$expectedJoin)+'\s*$'))
        if($matches.Count-eq0){return $false}
        Assert-Session ($matches.Count-eq1) 'standalone identity discovery join marker is ambiguous'
        $actualName=[string]$matches[0].Groups[1].Value.Trim()
        Assert-Session ([Text.UTF8Encoding]::new($false).GetByteCount($actualName) -ge 1) 'standalone identity discovery join name is empty'
        return $actualName
      }
      $client['actual_name']=[string]$actualName
    }elseif($fixtureCase -ceq 'library-row-identity-native'){
      [void](Wait-For 'native MIR5English join' {
        $current=Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
        $delta=if($current.StartsWith($serverLogBefore,[StringComparison]::Ordinal)){$current.Substring($serverLogBefore.Length)}else{$current}
        $matches=@([regex]::Matches($delta,'(?m)\[JOIN\] ([^\r\n]{1,128}) joined the game\r?$'))
        if($matches.Count){
          Assert-Session ($matches.Count -eq 1 -and $matches[0].Groups[1].Value -ceq $client.name) 'Library native client identity differs'
          return $true
        }
      })
    }else{
      $joined='\['+[regex]::Escape($markerPrefix)+'_JOIN\] '+[regex]::Escape([string]$client.name)+' '+$expectedJoin+'(?:\r?\n|$)'
      [void](Wait-For ("native join of "+$client.name) {
        return [regex]::IsMatch((Read-LogText (Join-Path $serverWriteData 'factorio-current.log')),$joined)
      })
    }
    # The paired fixture counts all joins; the functional fixtures count per player.
    if($fixtureCase -ceq 'library-paired-browser'){$expectedJoin++}
  }
  if($apiClientConsumers){
    foreach($client in $clients){
      $clientLogPath=Join-Path $client.write_data 'factorio-current.log'
      $baseline=[string]$clientLogBaselines[[string]$client.name]
      $markers=Wait-For ("$Phase API load markers for "+$client.name) {
        Get-ApiClientLoadMarkers (Get-ClientLogDelta $baseline $clientLogPath) $Phase ([string]$client.name)
      }
      $apiClientLoadMarkers.Add($markers)
    }
  }
  $started.ToArray()
}

$sessionFailure = $null
$result = $null
$activeDisplays=[Collections.Generic.List[object]]::new()
$displayByLocale=@{}
try {
  # This lookup is deliberately inside the governed execution block.  Its
  # extracted host control runs the lifecycle without a Linux display binding.
  $privateDisplayBinding=Get-Variable -Name linuxPrivateDisplays -ValueOnly -ErrorAction SilentlyContinue
  if($null-ne$privateDisplayBinding){
    foreach($role in @($privateDisplayBinding.roles|Sort-Object locale)){
      $display=Start-PrivateDisplay $role
      $activeDisplays.Add($display);$displayByLocale[[string]$role.locale]=$display
    }
  }
  $discovery=$false
  $mode=Get-Variable -Name standaloneIdentityDiscovery -ValueOnly -ErrorAction SilentlyContinue
  if($null-ne$mode){$discovery=[bool]$mode}
  if ($fixtureCase -ceq 'library-row-identity-native') {
    $result=Invoke-MIRLibraryRowIdentityProtocol
  } elseif ($fixtureCase -ceq 'library-paired-browser') {
    $server = Start-Server 'server-initial' $seed
    [void](Wait-For 'paired Browser ready marker' { param($ignored) Get-PairedBrowserStageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'ready' $pairedArm })
    $activeClients = Start-Clients 'initial'
    foreach ($stage in @('first-open','search','refresh')) {
      [void](Wait-For ("paired Browser $stage marker") { param($ignored) Get-PairedBrowserStageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) $stage $pairedArm })
    }
    [void](Wait-For 'paired Browser initial client screenshots' { Find-Screenshots @('first-open','first-open-settled','search','refresh') })
    [void](Wait-For 'paired Browser restart-ready marker' { param($ignored) Get-PairedBrowserStageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'restart-ready' $pairedArm })
    [void](Wait-For 'paired Browser restart save' { if (Test-SaveReady $restartSave) { return $true }; return $false })
    $restartHash = Get-SessionHash $restartSave
    Assert-Session ((Get-SessionHash $seed) -ceq $seedHash) 'initial server changed protected seed save'
    foreach ($client in $activeClients) { Stop-Record $client }
    $activeClients = @()
    Stop-Record $server
    $server = $null
    $initialServerLog = Save-PairedBrowserServerPhaseLog (Join-Path $serverWriteData 'factorio-current.log') 'initial'
    $initialText = Read-LogText $initialServerLog
    foreach ($stage in @('ready','first-open','search','refresh','restart-ready')) {
      $phaseMarker = Get-PairedBrowserStageMarker $initialText $stage $pairedArm
      Assert-Session ($null -ne $phaseMarker) "paired Browser initial phase log lacks $stage stage"
    }
    $initialProfiler = Get-PairedBrowserProfilerMarkers $initialText @('first_open','search','refresh')
    Assert-Session ((Get-SessionHash $restartSave) -ceq $restartHash -and (Get-SessionHash $seed) -ceq $seedHash) 'protected restart or seed save changed before host reload'
    $calibration=$null
    if($spec.ContainsKey('calibration_restart')){
      Assert-Session ($pairedArm -ceq 'published' -and $spec.calibration_restart -is [hashtable]) 'invalid paired Browser calibration input'
      $calibration=Set-PairedBrowserCalibrationRestart $restartSave $restartHash $spec.calibration_restart
      $restartHash=$calibration.input_sha256
    }
    $beforeRestartServerLog = $initialText
    $server = Start-Server 'server-restart' $restartSave
    [void](Wait-For 'paired Browser restarted server listener log' {
      $current = Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
      if ($current -ceq $beforeRestartServerLog) { return $false }
      $delta = if ($current.StartsWith($beforeRestartServerLog, [StringComparison]::Ordinal)) { $current.Substring($beforeRestartServerLog.Length) } else { $current }
      return [regex]::IsMatch($delta, '(?im)Hosting game at|Starting server')
    })
    $activeClients = Start-Clients 'restart'
    [void](Wait-For 'paired Browser reopen marker' { param($ignored) Get-PairedBrowserStageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'reopen' $pairedArm })
    $completed = Wait-For 'paired Browser completed marker' { param($ignored) Get-PairedBrowserStageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'completed' $pairedArm }
    $captures = Wait-For 'paired Browser final save and client screenshots' {
      $screens = Find-Screenshots @('first-open','first-open-settled','search','refresh','reopen','reopen-settled')
      if ((Test-SaveReady $finalSave) -and $null -ne $screens) { return $screens }
      return $false
    }
    $screenshots = @($captures.files)
    Assert-Session ($screenshots.Count -eq 12) 'paired Browser final screenshot inventory differs'
    Wait-PairedBrowserClientCompletion $activeClients $pairedArm
    foreach ($client in $activeClients) {
      Stop-Record $client
      Assert-Session ($null -ne (Get-PairedBrowserStageMarker (Read-LogText $client.stdout) 'completed' $pairedArm)) 'closed paired Browser client transcript lacks completion'
    }
    $activeClients = @()
    Stop-Record $server
    $server = $null
    $restartServerLog = Save-PairedBrowserServerPhaseLog (Join-Path $serverWriteData 'factorio-current.log') 'restart' $initialServerLog
    $restartText = Read-LogText $restartServerLog
    foreach ($stage in @('reopen','completed')) {
      $phaseMarker = Get-PairedBrowserStageMarker $restartText $stage $pairedArm
      Assert-Session ($null -ne $phaseMarker) "paired Browser restart phase log lacks $stage stage"
    }
    $restartProfiler = Get-PairedBrowserProfilerMarkers $restartText @('reopen')
    $result = [ordered]@{
      schema=1;kind='MIR5LibraryPairedBrowserSessionV1';case=$fixtureCase;status='passed-private-two-client-session';paired_arm=$pairedArm
      engine_sha256=(Get-SessionHash $engine);seed_sha256=$seedHash;restart_save_sha256=$restartHash;final_save_sha256=(Get-SessionHash $finalSave)
      markers=@('ready','first-open','search','refresh','restart-ready','reopen','completed')
      profiler_observations=@(
        [ordered]@{phase='initial';role='server';log_path=$initialServerLog;log_sha256=(Get-SessionHash $initialServerLog);markers=@($initialProfiler)}
        [ordered]@{phase='restart';role='server';log_path=$restartServerLog;log_sha256=(Get-SessionHash $restartServerLog);markers=@($restartProfiler)}
      )
      clients=@($clients | ForEach-Object {[ordered]@{name=$_.name;locale=$_.locale;port=$_.port;config=$_.config;write_data=$_.write_data}})
      client_graphics_arguments=$clientGraphics
      screenshots=@($screenshots | ForEach-Object {[ordered]@{path=$_;sha256=(Get-SessionHash $_);width=1280;height=720}})
    }
    if($null -ne $calibration){
      Assert-Session ((Get-SessionHash $restartSave) -ceq $restartHash -and (Get-SessionHash $calibration.generated_save) -ceq $calibration.generated_sha256) 'calibration restart custody changed'
      $result.calibration_restart=$calibration
    }
  } else {

    $server = Start-Server 'server-initial' $seed
    [void](Wait-For 'ready marker' { param($ignored) Get-StageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'ready' 0 $libraryWitnessTarget })
    $activeClients = Start-Clients 'initial'
    if($discovery){
      $identity=Wait-For 'standalone identity discovery marker' { param($ignored) Get-StandaloneIdentityDiscoveryMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) }
      $actualByLocale=@{}
      foreach($player in @($identity.players)){$actualByLocale[[string]$player.locale]=$player}
      foreach($client in $clients){
        Assert-Session ($client.Contains('actual_name') -and [string]$client.actual_name -ceq [string]$actualByLocale[[string]$client.locale].name) 'standalone identity discovery client name differs from the server predicate'
      }
      $result=[ordered]@{
        schema=1;kind='MIR5StandaloneIdentityDiscoverySessionV1';case=$fixtureCase;status='passed-private-standalone-identity-discovery'
        environmental_only=$true;performance_acceptance=$false;release_qualification=$false;engine_sha256=(Get-SessionHash $engine);seed_sha256=$seedHash
        identity_discovery=$identity
        clients=@($clients|ForEach-Object {[ordered]@{label=$_.name;actual_name=$_.actual_name;locale=$_.locale;port=$_.port;config=$_.config;config_sha256=(Get-SessionHash $_.config);write_data=$_.write_data;player_data_sha256=(Get-SessionHash (Join-Path $_.write_data 'player-data.json'))}})
        screenshots=@();rejoin_attempted=$false;research_attempted=$false;host_restart_attempted=$false
      }
    }else{
    [void](Wait-For 'rejoin-ready marker' { param($ignored) Get-StageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'rejoin-ready' 2 $libraryWitnessTarget })
    if($fixtureCase-ceq'library-multiplayer') {
      [void](Wait-For 'complete Availability client screenshots' { Find-Screenshots @('availability') })
      [void](Wait-For 'complete initial client screenshots' { Find-Screenshots @('initial') })
      [void](Wait-For 'complete settled client screenshots' { Find-Screenshots @('settled') })
    }
    # Stop our clients before clearing their server peers. A live kicked client
    # logs the expected disconnect as an engine Error, which must not be confused
    # with a product failure or hidden by weakening native fatal checks.
    foreach ($client in $activeClients) { Stop-Record $client }
    Invoke-LoopbackRconKicks $rconPort $rconPassword
    if ($null -ne $processMemorySampler) {
      Close-ProcessMemoryObservation $server
      $registration = Register-MIROwnedProcessMemoryProcess -Sampler $processMemorySampler -Phase 'rejoin' -Role 'server' -Process $server.process
      $server | Add-Member -NotePropertyName memory_observation -NotePropertyValue $registration -Force
    }
    $activeClients = Start-Clients 'rejoin'
    [void](Wait-For 'restart-ready marker' { param($ignored) Get-StageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'restart-ready' 4 $libraryWitnessTarget })
    if($fixtureCase-ceq'library-multiplayer'){[void](Wait-For 'complete rejoin client screenshots' { Find-Screenshots @('rejoin') })}
    [void](Wait-For 'complete restart save' { if (Test-SaveReady $restartSave) { return $true }; return $false })
    $restartHash = Get-SessionHash $restartSave
    Assert-Session ((Get-SessionHash $seed) -ceq $seedHash) 'initial server changed protected seed save'
    foreach ($client in $activeClients) { Stop-Record $client }; $activeClients = @()
    Stop-Record $server; $server = $null
    Assert-Session ((Get-SessionHash $restartSave) -ceq $restartHash -and (Get-SessionHash $seed) -ceq $seedHash) 'protected restart or seed save changed before host reload'
    $beforeRestartServerLog = Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
    $server = Start-Server 'server-restart' $restartSave
    [void](Wait-For 'restarted server listener log' {
      $current = Read-LogText (Join-Path $serverWriteData 'factorio-current.log')
      if ($current -ceq $beforeRestartServerLog) { return $false }
      $delta = if ($current.StartsWith($beforeRestartServerLog, [StringComparison]::Ordinal)) { $current.Substring($beforeRestartServerLog.Length) } else { $current }
      return [regex]::IsMatch($delta, '(?im)Hosting game at|Starting server')
    })
    $activeClients = Start-Clients 'restart'
    $completed = Wait-For 'completed marker' { param($ignored) Get-StageMarker (Read-LogText (Join-Path $serverWriteData 'factorio-current.log')) 'completed' 6 $libraryWitnessTarget }
    Assert-Session ($completed.witnesses.host_restart_observed -eq $true -and $completed.witnesses.on_load_read_only -eq $true) 'completed witness lacks host-reload evidence'
    if($fixtureCase-ceq'library-multiplayer') {
      Assert-Session ($completed.witnesses.availability_terminal_labels_checked -eq $true -and $completed.witnesses.screenshot_calls -eq 10) 'completed witness lacks Availability evidence'
    }
    $captures = Wait-For 'complete final save and client screenshots' {
      $screens = if($fixtureCase-ceq'library-multiplayer'){Find-Screenshots @('availability','initial','settled','rejoin','restart')}else{[pscustomobject]@{files=@()}}
      if ((Test-SaveReady $finalSave) -and $null -ne $screens) { return $screens }; return $false
    }
    $screenshots = @($captures.files)
    if ($fixtureCase -ceq 'library-multiplayer') {
      Assert-Session ($screenshots.Count -eq 10) 'final screenshot inventory differs'
    }
    if($apiClientConsumers){
      Assert-Session ($apiClientLoadMarkers.Count -eq 6) 'API client load marker inventory differs'
      foreach($phase in @('initial','rejoin','restart')){
        foreach($client in $clients){
          $rows=@($apiClientLoadMarkers|Where-Object {$_.phase -ceq $phase -and $_.client -ceq [string]$client.name})
          Assert-Session ($rows.Count -eq 1) "API client load marker lifecycle differs: $phase/$($client.name)"
        }
      }
    }
    $result = [ordered]@{
      schema=1;kind=$(if($fixtureCase-ceq'library-multiplayer'){'MIR5LibraryMultiplayerSessionV1'}else{'MIR5ScriptedEffectsMultiplayerSessionV1'});case=$fixtureCase;status='passed-private-two-client-session'
      engine_sha256=(Get-SessionHash $engine); seed_sha256=$seedHash; restart_save_sha256=$restartHash
      final_save_sha256=(Get-SessionHash $finalSave); markers=@('ready','rejoin-ready','restart-ready','completed')
      clients=@($clients | ForEach-Object {[ordered]@{name=$_.name;locale=$_.locale;port=$_.port;config=$_.config;write_data=$_.write_data}})
      client_graphics_arguments=$clientGraphics
      screenshots=@($screenshots | ForEach-Object {[ordered]@{path=$_;sha256=(Get-SessionHash $_);width=1280;height=720}})
    }
    if($apiClientConsumers){$result.api_client_load_markers=@($apiClientLoadMarkers)}
    }
  }
}
catch { $sessionFailure = $_ }
finally {
  # Stop clients before their server, as in the explicit phase transitions.
  # Continue closing other owned processes if one reports a late failure.
  $closing = @($records)
  [Array]::Reverse($closing)
  foreach ($record in $closing) {
    if (-not $record.closed) {
      try { Stop-Record $record }
      catch {
        if ($null -eq $sessionFailure) { $sessionFailure = $_ }
        Write-Warning "could not clean owned $($record.name): $($_.Exception.Message)"
      }
    }
  }
  $displays=Get-Variable -Name activeDisplays -ValueOnly -ErrorAction SilentlyContinue
  foreach($display in @($displays|Sort-Object {$_.role.locale} -Descending)){
    try{Stop-PrivateDisplay $display}catch{if($null-eq$sessionFailure){$sessionFailure=$_};Write-Warning "could not clean owned private display $($display.role.role): $($_.Exception.Message)"}
  }
  $sampler = Get-Variable -Name processMemorySampler -ValueOnly -ErrorAction SilentlyContinue
  if ($null -ne $sampler) {
    if ($null -ne $sessionFailure) {
      Set-MIROwnedProcessMemoryIncomplete -Sampler $sampler -Reason 'native-session-failure'
    }
    $memorySummary = $null
    try {
      $receipt = Write-MIROwnedProcessMemoryObservationReceipt -Sampler $sampler -Path $processMemoryObservationPath
      $memorySummary = [ordered]@{
        status = [string]$receipt.status
        performance_acceptance = $false
        artifact = [ordered]@{
          leaf = [IO.Path]::GetFileName($processMemoryObservationPath)
          sha256 = Get-SessionHash $processMemoryObservationPath
          bytes = [int64](Get-Item -LiteralPath $processMemoryObservationPath).Length
        }
      }
    }
    catch {
      $memorySummary = [ordered]@{
        status = 'incomplete-observation'
        performance_acceptance = $false
        failure = 'memory-receipt-write-failure'
      }
    }
    if ($null -ne $result) {
      $result.process_memory_observations = $memorySummary
    }
  }
}
if ($null -ne $sessionFailure) { throw $sessionFailure }
# A passing receipt includes successful process shutdown and log draining.
if($null-ne$linuxServerAllocatorBinding){
  $result.linux_server_allocator=$linuxServerAllocatorBinding
  if($linuxServerAllocatorBinding.scope-ceq'all-six'){
    $launches=@(foreach($record in $records){
      $identity=$record.PSObject.Properties['allocator_pre_exec']
      if($null-ne$identity){
        [ordered]@{actor=[string]$record.name;pid=[int]$identity.Value.pid;start_ticks=[int64]$identity.Value.start_ticks;executable=[string]$identity.Value.executable;cpu_mask=[string]$identity.Value.cpu_mask;exe_read_attempts=[int]$identity.Value.exe_read_attempts;exe_unavailable_count=[int]$identity.Value.exe_unavailable_count}
      }
    })
    $expected=@('server-initial','client-initial-en','client-initial-de','server-restart','client-restart-en','client-restart-de')
    Assert-Session ($launches.Count-eq6-and(@($launches|ForEach-Object actor)-join'|')-ceq($expected-join'|')) 'all-six allocator launch identity differs'
    $result.linux_allocator_pre_exec=$launches
  }
}
[IO.File]::WriteAllText($sessionPath, ($result | ConvertTo-Json -Depth 10) + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
$result
