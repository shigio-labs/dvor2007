<# Dvor2007 - control renders only.  pwsh -File 03_render.ps1 [-Shots CAM_Ref2_Courtyard,CAM_Ref3_Shop] [-Capture] [-ResX 3072 -ResY 2048] #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName, [string]$EngineDir,
      [string[]]$Shots = @(), [switch]$Capture, [int]$ResX = 3072, [int]$ResY = 2048, [int]$TimeoutMin = 60)
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$env:DVOR_RES_X = $ResX; $env:DVOR_RES_Y = $ResY
$env:DVOR_RENDER_METHOD = $(if ($Capture) { 'capture' } else { 'highres' })
& "$PSScriptRoot\run_all.ps1" -ProjectRoot $ProjectRoot -Name $Name -EngineDir $EngineDir -Steps render -Shots ($Shots -join ',') -TimeoutMin $TimeoutMin
