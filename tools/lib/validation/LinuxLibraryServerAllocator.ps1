Set-StrictMode -Version Latest

# This is one fixed Linux F200 Library measurement control, not a general
# loader/environment interface. The default actor never enters this helper.
# A three-field descriptor remains the R04 server-only control.  The sole
# additional descriptor shape opts into the separately reviewed all-six
# launch boundary; neither shape admits a caller-selected loader or command.
function Assert-MIRLinuxLibraryServerAllocatorDescriptor {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor)
  $path='/usr/lib/x86_64-linux-gnu/libjemalloc.so.2'
  $sha='51952FFE97354B56197C9B765582023D435CFBE1930B0C03B778BDB5FAA1FFF5'
  $scope='server-only'
  if($Descriptor.Keys.Count-eq4-and$Descriptor.Contains('scope')-and$Descriptor.scope-is[string]){$scope=[string]$Descriptor.scope}
  if(($Descriptor.Keys.Count-cnotin@(3,4))-or($Descriptor.Keys.Count-eq4-and(-not$Descriptor.Contains('scope')-or$Descriptor.scope-isnot[string]))-or-not$Descriptor.Contains('path')-or-not$Descriptor.Contains('sha256')-or-not$Descriptor.Contains('bytes')-or
      $Descriptor.path-isnot[string]-or$Descriptor.path-cne$path-or$Descriptor.sha256-isnot[string]-or$Descriptor.sha256-cne$sha-or
      ($Descriptor.bytes-isnot[Int32]-and$Descriptor.bytes-isnot[Int64])-or$Descriptor.bytes-ne843416-or$scope-cnotin@('server-only','all-six')){
    throw '[mir5-linux-library-server-allocator-descriptor]'
  }
  return [ordered]@{path=$path;sha256=$sha;bytes=[int64]843416;scope=$scope}
}

function Assert-MIRLinuxLibraryServerAllocatorContext {
  param([bool]$Linux,[string]$FixtureCase,[string]$EngineSha256,[bool]$PrivateDisplays,[bool]$CollectMemory,[bool]$CollectLifetimePeaks)
  if(-not($Linux-and$FixtureCase-ceq'library-paired-browser'-and$EngineSha256-ceq'09D06EE8543BE7363DD7B061A943D377121D7941E6D3552F32E341D13AFD80A3'-and
      $PrivateDisplays-and$CollectMemory-and$CollectLifetimePeaks)){
    throw '[mir5-linux-library-server-allocator-context]'
  }
}

function Assert-MIRLinuxLibraryServerAllocatorCleanEnvironment {
  param([Parameter(Mandatory)]$Environment)
  foreach($name in @('LD_PRELOAD','MALLOC_CONF','GLIBC_TUNABLES')){
    if($Environment.ContainsKey($name)-and-not[string]::IsNullOrEmpty([string]$Environment[$name])){
      throw '[mir5-linux-library-server-allocator-inherited-environment]'
    }
  }
}

function Get-MIRLinuxLibraryServerAllocatorBinding {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor,[string]$FixtureCase,[string]$EngineSha256,
        [bool]$PrivateDisplays,[bool]$CollectMemory,[bool]$CollectLifetimePeaks)
  Assert-MIRLinuxLibraryServerAllocatorContext -Linux $IsLinux -FixtureCase $FixtureCase -EngineSha256 $EngineSha256 -PrivateDisplays $PrivateDisplays -CollectMemory $CollectMemory -CollectLifetimePeaks $CollectLifetimePeaks
  $binding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $Descriptor
  $environment=[Environment]::GetEnvironmentVariables([EnvironmentVariableTarget]::Process)
  Assert-MIRLinuxLibraryServerAllocatorCleanEnvironment -Environment $environment
  $file=Get-Item -LiteralPath $binding.path -Force
  if($file-isnot[IO.FileInfo]-or$file.FullName-cne$binding.path-or($file.Attributes-band[IO.FileAttributes]::ReparsePoint)-or$file.Length-ne$binding.bytes-or
      (Get-FileHash -LiteralPath $binding.path -Algorithm SHA256).Hash.ToUpperInvariant()-cne$binding.sha256){
    throw '[mir5-linux-library-server-allocator-file-identity]'
  }
  # No linked ancestor may substitute a different installed library.
  for($directory=$file.Directory;$null-ne$directory;$directory=$directory.Parent){
    if($directory.Attributes-band[IO.FileAttributes]::ReparsePoint){throw '[mir5-linux-library-server-allocator-file-identity]'}
  }
  return $binding
}

function Set-MIRLinuxLibraryServerAllocatorEnvironment {
  param([Parameter(Mandatory)]$Environment,[string]$Actor,[Parameter(Mandatory)][Collections.IDictionary]$Descriptor)
  $binding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $Descriptor
  Assert-MIRLinuxLibraryServerAllocatorCleanEnvironment -Environment $Environment
  $actors=@('server-initial','server-restart','client-initial-en','client-initial-de','client-restart-en','client-restart-de')
  if($Actor-cnotin$actors){
    throw '[mir5-linux-library-server-allocator-actor]'
  }
  # No generic server-name prefix or helper/observer preload.  R04's default
  # remains server-only; the exact all-six control applies the same one file
  # only to the six declared native Factorio lifetimes.
  if($binding.scope-ceq'all-six'-or$Actor-cin@('server-initial','server-restart')){
    $Environment['LD_PRELOAD']=$binding.path
  }
}

function Get-MIRLinuxLibraryServerAllocatorPreExecPlan {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor,[Parameter(Mandatory)][string]$Actor)
  $binding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $Descriptor
  $actors=@('server-initial','server-restart','client-initial-en','client-initial-de','client-restart-en','client-restart-de')
  if($Actor-cnotin$actors){throw '[mir5-linux-library-server-allocator-actor]'}
  if($binding.scope-cne'all-six'){return $null}
  return [ordered]@{cpu_mask=$(if($Actor.StartsWith('server-')){'1,5'}else{'0-7'})}
}

function Get-MIRLinuxLibraryServerAllocatorPreExecLaunch {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor,[Parameter(Mandatory)][string]$Actor)
  $plan=Get-MIRLinuxLibraryServerAllocatorPreExecPlan -Descriptor $Descriptor -Actor $Actor
  if($null-eq$plan){return $null}
  # The command and masks are fixed here, not descriptor data.  taskset execs
  # the supplied Factorio image in the same owned PID; session launch checks
  # that exact post-exec identity before it can register the process.
  $taskset='/usr/bin/taskset'
  $file=Get-Item -LiteralPath $taskset -Force
  if($file-isnot[IO.FileInfo]-or$file.FullName-cne$taskset-or($file.Attributes-band[IO.FileAttributes]::ReparsePoint)){
    throw '[mir5-linux-library-server-allocator-taskset-identity]'
  }
  return [ordered]@{path=$taskset;arguments=@('-c',$plan.cpu_mask)}
}

function Assert-MIRLinuxLibraryServerAllocatorPostExecIdentity {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor,[Parameter(Mandatory)][string]$Actor,
        [Parameter(Mandatory)][Diagnostics.Process]$Process,[Parameter(Mandatory)][string]$Engine)
  $binding=Assert-MIRLinuxLibraryServerAllocatorDescriptor -Descriptor $Descriptor
  if($binding.scope-cne'all-six'){return $null}
  $launch=Get-MIRLinuxLibraryServerAllocatorPreExecLaunch -Descriptor $binding -Actor $Actor
  $engineFile=Get-Item -LiteralPath $Engine -Force
  if($engineFile-isnot[IO.FileInfo]-or($engineFile.Attributes-band[IO.FileAttributes]::ReparsePoint)){throw '[mir5-linux-library-server-allocator-engine-identity]'}
  # The sampler's procfs parser is shared with the owned-process receipt. A
  # stable start tick proves the originally started taskset PID exec'd into
  # Factorio rather than a later reused PID merely having the right exe path.
  $initial=Read-MIRLinuxOwnedProcessStat -ProcessId $Process.Id
  if($initial.pid-ne$Process.Id-or$initial.state-cin@('Z','X','absent')-or$null-eq$initial.start_ticks){throw '[mir5-linux-library-server-allocator-taskset-exec]'}
  $deadline=[DateTime]::UtcNow.AddSeconds(5)
  do {
    if($Process.HasExited){throw '[mir5-linux-library-server-allocator-taskset-exec]'}
    try {
      $identity=Read-MIRLinuxOwnedProcessStat -ProcessId $Process.Id
      if($identity.pid-ne$Process.Id-or$identity.state-cin@('Z','X','absent')-or$identity.start_ticks-ne$initial.start_ticks){throw '[mir5-linux-library-server-allocator-taskset-exec]'}
      $target=[IO.FileInfo]::new('/proc/'+[string]$Process.Id+'/exe').ResolveLinkTarget($true)
      if($null-ne$target-and$target.FullName-ceq$engineFile.FullName){
        return [ordered]@{pid=[int]$Process.Id;start_ticks=[int64]$initial.start_ticks;executable=$engineFile.FullName;cpu_mask=$launch.arguments[1]}
      }
      if($null-eq$target-or$target.FullName-cne$launch.path){throw '[mir5-linux-library-server-allocator-taskset-exec]'}
    } catch [IO.IOException] {
      throw '[mir5-linux-library-server-allocator-taskset-exec]'
    } catch [UnauthorizedAccessException] {
      throw '[mir5-linux-library-server-allocator-taskset-exec]'
    }
    Start-Sleep -Milliseconds 10
  } while([DateTime]::UtcNow-lt$deadline)
  throw '[mir5-linux-library-server-allocator-taskset-exec]'
}
