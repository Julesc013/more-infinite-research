# ZIP integrity and presence of a level member only. Native completion,
# readiness markers, saved-state fingerprints and cold loads have other owners.
function Assert-MIRNativeSaveZipIntegrity {
    param([Parameter(Mandatory)][string]$Path,[Parameter(Mandatory)][string]$Name)
    if(-not(Test-Path -LiteralPath $Path -PathType Leaf)){throw "$Name save is missing"}
    $python=Get-Command python3 -ErrorAction SilentlyContinue
    if($null-eq$python){$python=Get-Command python -ErrorAction SilentlyContinue}
    if($null-eq$python){throw "$Name save CRC reader is unavailable"}
    $program=@'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    bad = archive.testzip()
    if bad is not None:
        raise ValueError(f"CRC check failed for {bad!r}")
    if not any(e.filename.rsplit("/", 1)[-1] in ("level.dat", "level.dat0") for e in archive.infolist()):
        raise ValueError("missing level.dat or level.dat0 member")
'@
    $output=@(& $python.Source -I -c $program $Path 2>&1)
    if($LASTEXITCODE-ne0){throw "$Name save CRC or level data differs: $($output -join ' ')"}
}
