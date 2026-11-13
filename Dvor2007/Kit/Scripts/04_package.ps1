<# Dvor2007 - packaged Win64 build (BP-only project: no C++ compile).  pwsh -File 04_package.ps1 [-Config Development|Shipping] #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName, [string]$EngineDir,
      [ValidateSet('Development', 'Shipping')] [string]$Config = 'Development')
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$EngineDir = if ($EngineDir) { $EngineDir } else { Find-UEEngine }
$UE = Get-UEPaths $EngineDir; $P = Get-DvorProject $ProjectRoot $Name
$log = Join-Path $P.Logs ("package_{0:yyyyMMdd_HHmmss}.log" -f (Get-Date))
New-Item -ItemType Directory -Force -Path $P.Build, $P.Logs | Out-Null
& $UE.RunUAT BuildCookRun "-project=$($P.UProject)" -noP4 -platform=Win64 "-clientconfig=$Config" -cook -stage -pak -archive `
    "-archivedirectory=$($P.Build)" -map=/Game/Dvor2007/Maps/L_Dvor2007_P -nocompileeditor -utf8output -unattended 2>&1 | Tee-Object -FilePath $log
Write-Dvor "exit $LASTEXITCODE  build -> $($P.Build)  log -> $log" $(if ($LASTEXITCODE) { 'Red' } else { 'Green' })
