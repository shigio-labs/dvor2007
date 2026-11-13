<# Dvor2007 - download CC0 surfaces/HDRIs (Poly Haven, ambientCG) with UE's embedded python (no extra installs). ~400 MB at 2k. #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName, [string]$EngineDir, [ValidateSet('1k', '2k', '4k')] [string]$Res = '2k')
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$EngineDir = if ($EngineDir) { $EngineDir } else { Find-UEEngine }
$UE = Get-UEPaths $EngineDir; $P = Get-DvorProject $ProjectRoot $Name
$py = if (Test-Path $UE.Python) { $UE.Python } else { 'python' }
& $py (Join-Path $P.Dir 'Kit\Tools\fetch_cc0.py') --res $Res --out (Join-Path $P.Dir 'SourceArt\CC0')
Write-Dvor "CC0 fetch exit $LASTEXITCODE (re-run 'setup' step to import)"
