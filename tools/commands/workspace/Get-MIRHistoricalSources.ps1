[CmdletBinding()]
param([switch]$VerifyOnly)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$path = Join-Path $repo 'tests/historical-source-inputs.json'
$manifest = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable
if ($manifest.kind -cne 'MIRHistoricalSourceInputsV1' -or $manifest.sources -isnot [array] -or -not $manifest.sources.Count) {
  throw 'Invalid historical source manifest.'
}

$fullRevision = '^[a-f0-9]{40}$'
$seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
foreach ($source in $manifest.sources) {
  if ($source.revision -isnot [string] -or $source.revision -cnotmatch $fullRevision -or
      $source.purpose -isnot [string] -or [string]::IsNullOrWhiteSpace($source.purpose) -or
      -not $seen.Add($source.revision)) {
    throw 'Historical source entries need a unique full Git revision and a purpose.'
  }
  if ($source.Contains('peeled_commit') -and
      ($source.peeled_commit -isnot [string] -or $source.peeled_commit -cnotmatch $fullRevision)) {
    throw "Invalid peeled commit for historical revision $($source.revision)."
  }
}

function Find-MissingHistoricalSource($sources) {
  $selectors = foreach ($historical in $sources) { $historical.revision + '^{commit}' }
  $objects = @($selectors | & git -C $repo --no-replace-objects cat-file '--batch-check=%(objectname) %(objecttype)')
  if ($LASTEXITCODE -ne 0 -or $objects.Count -ne $sources.Count) {
    throw 'Could not inspect the exact historical Git objects.'
  }
  for ($index = 0; $index -lt $sources.Count; $index++) {
    $expected = $sources[$index]
    $commit = if ($expected.Contains('peeled_commit')) { $expected.peeled_commit } else { $expected.revision }
    if ($objects[$index] -cne ($commit + ' commit')) { $expected }
  }
}

$missing = @(Find-MissingHistoricalSource $manifest.sources)
$requested = $missing.Count
if ($requested -and -not $VerifyOnly) {
  $shallow = & git -C $repo rev-parse --is-shallow-repository
  if ($LASTEXITCODE -ne 0 -or $shallow -cnotin @('true', 'false')) {
    throw 'Could not determine whether this is a shallow checkout.'
  }
  $fetchOptions = @('--no-tags', '--no-write-fetch-head', '--refmap=')
  if ($shallow -ceq 'true') { $fetchOptions += '--depth=1' }
  $revisions = @($missing.revision)
  & git -C $repo fetch @fetchOptions origin @revisions
  $fetchStatus = $LASTEXITCODE
  $missing = @(Find-MissingHistoricalSource $missing)
  if ($fetchStatus -ne 0 -and -not $missing.Count) {
    throw "Exact historical fetch returned exit code $fetchStatus."
  }
}
if ($missing.Count) {
  $details = ($missing | ForEach-Object { $_.revision + ' (' + $_.purpose + ')' }) -join [Environment]::NewLine
  throw ('Exact historical Git revisions are unavailable.' + [Environment]::NewLine + $details)
}
Write-Output "Verified $($manifest.sources.Count) exact historical Git revisions. Missing before setup $requested."
