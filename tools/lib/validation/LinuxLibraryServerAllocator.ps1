Set-StrictMode -Version Latest

# This is one fixed Linux F200 Library measurement control, not a general
# loader/environment interface. The default actor never enters this helper.
function Assert-MIRLinuxLibraryServerAllocatorDescriptor {
  param([Parameter(Mandatory)][Collections.IDictionary]$Descriptor)
  $path='/usr/lib/x86_64-linux-gnu/libjemalloc.so.2'
  $sha='51952FFE97354B56197C9B765582023D435CFBE1930B0C03B778BDB5FAA1FFF5'
  if($Descriptor.Keys.Count-ne3-or-not$Descriptor.Contains('path')-or-not$Descriptor.Contains('sha256')-or-not$Descriptor.Contains('bytes')-or
      $Descriptor.path-isnot[string]-or$Descriptor.path-cne$path-or$Descriptor.sha256-isnot[string]-or$Descriptor.sha256-cne$sha-or
      ($Descriptor.bytes-isnot[Int32]-and$Descriptor.bytes-isnot[Int64])-or$Descriptor.bytes-ne843416){
    throw '[mir5-linux-library-server-allocator-descriptor]'
  }
  return [ordered]@{path=$path;sha256=$sha;bytes=[int64]843416}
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
  # No generic server-name prefix or helper/observer preload. Only the two
  # named server lifetimes of the paired Browser contract are selected.
  if($Actor-cin@('server-initial','server-restart')){
    $Environment['LD_PRELOAD']=$binding.path
  }elseif($Actor-cnotmatch '^client-(initial|restart)-(en|de)$'){
    throw '[mir5-linux-library-server-allocator-actor]'
  }
}
