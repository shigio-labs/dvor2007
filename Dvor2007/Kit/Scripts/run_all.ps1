<# Dvor2007 - full pipeline on the user's PC (adm).  Each step = one headless editor session (GPU needed).
   pwsh -File run_all.ps1 [-ProjectRoot E:\dvor2007] [-Steps setup,import,flat,courtyard,shop,persistent,render] [-Pcg] [-Create] [-TimeoutMin 120]
   First editor start compiles shaders (~30-90 min on 7700X) - TimeoutMin is per step. Logs: <ProjectRoot>\logs #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName, [string]$EngineDir,
      [string[]]$Steps = @('setup', 'import', 'flat', 'courtyard', 'shop', 'persistent', 'render'), [switch]$Pcg, [switch]$Create, [switch]$FetchCC0,
      [int]$TimeoutMin = 120, [string]$Shots = '')
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$Steps = @($Steps | ForEach-Object { $_ -split ',' } | Where-Object { $_ })     # 'pwsh -File' passes "a,b" as one string
$EngineDir = if ($EngineDir) { $EngineDir } else { Find-UEEngine }
$UE = Get-UEPaths $EngineDir
$P = Get-DvorProject $ProjectRoot $Name
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
if ($Create -and -not (Test-Path $P.UProject)) { & "$PSScriptRoot\01_create_project.ps1" -ProjectRoot $ProjectRoot -Name $Name -EngineDir $EngineDir }
if (-not (Test-Path $P.UProject)) { throw "no project at $($P.UProject) - run 01_create_project.ps1 or pass -Create" }
if ($FetchCC0) { & "$PSScriptRoot\05_fetch_cc0.ps1" -ProjectRoot $ProjectRoot -Name $Name -EngineDir $EngineDir }

$envs = @{ DVOR_PCG = $(if ($Pcg) { '1' } else { '0' }); DVOR_QUIT = '1'; DVOR_SHOT_DIR = (Join-Path $P.Shots $stamp); DVOR_SHOTS = $Shots }
# build steps share one session (fast), render runs in a fresh session (clean streaming / shader state)
$build = @($Steps | Where-Object { $_ -ne 'render' })
$summary = @()
if ($build.Count) {
    $rc = Invoke-UEPython -EditorCmd $UE.EditorCmd -UProject $P.UProject -Steps ($build -join ',') -Env $envs -LogFile (Join-Path $P.Logs "build_$stamp.log") -TimeoutMin $TimeoutMin
    $summary += "build($($build -join ',')): rc=$rc"
    if ($rc -ne 0) { Write-Dvor "build failed - see log; render skipped" 'Red'; $summary; exit $rc }
}
if ($Steps -contains 'render') {
    $rc = Invoke-UEPython -EditorCmd $UE.EditorCmd -UProject $P.UProject -Steps 'render' -Env $envs -LogFile (Join-Path $P.Logs "render_$stamp.log") -TimeoutMin $TimeoutMin
    $summary += "render: rc=$rc -> $($envs.DVOR_SHOT_DIR)"
    if (Test-Path $envs.DVOR_SHOT_DIR) { Get-ChildItem $envs.DVOR_SHOT_DIR -Filter *.png | ForEach-Object { Write-Dvor ("  {0}  {1:N1} MB" -f $_.Name, ($_.Length / 1MB)) } }
    else {
        $alt = Join-Path $P.Dir 'Saved\Screenshots\WindowsEditor'
        Write-Dvor "no PNGs in shot dir - check $alt (HighResShot default folder)" 'Yellow'
    }
}
Write-Dvor ("SUMMARY: " + ($summary -join ' | ')) 'Green'
