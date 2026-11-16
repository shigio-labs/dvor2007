# Stage 42: one game run of a step file in the yard chapter, with the lines that matter printed.
#   s42_run.ps1 -Steps s42_outbreak -Tag s42_outbreak [-Exec "dvor.outbreak 0"] [-TimeoutSec 420] [-Jump yard]
param([string]$Steps = 's42_outbreak', [string]$Tag = 's42_outbreak', [string]$Exec = '', [int]$TimeoutSec = 420, [string]$Jump = 'yard', [double]$NeedGb = 11)
$ErrorActionPreference = 'Continue'
$env:TEMP = 'D:\dvor2007_work\tmp'; $env:TMP = 'D:\dvor2007_work\tmp'
$S = 'D:\dvor2007_work\scripts'
function MemGb { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1) }
function Busy { [bool](Get-Process | ? { $_.ProcessName -match '^(RainbowSix.*|BEService|EasyAntiCheat.*|vgc|UnrealEditor.*)$' }) }
$dl = (Get-Date).AddMinutes(90)
while (((Busy) -or (MemGb) -lt $NeedGb) -and (Get-Date) -lt $dl) { Start-Sleep 20 }
if ((Busy) -or (MemGb) -lt $NeedGb) { "BUSY: another game or editor is running, or memory $(MemGb) GB of $NeedGb"; exit 3 }
$extra = "-DvorSteps=`"$S\interact_steps_$Steps.txt`" -DvorStory -DvorStoryJump=$Jump"
if ($Exec) { $extra += " -ExecCmds=`"$Exec`"" }
$t0 = Get-Date
& "$S\run_auto_s30.ps1" -Scenario interact -Tag $Tag -ResX 1600 -ResY 900 -TimeoutSec $TimeoutSec -Extra $extra | Out-Null
$log = Get-ChildItem 'D:\dvor2007_work\logs' -Filter "auto_${Tag}_*.log" | Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $log -or $log.LastWriteTime -lt $t0) { 'NO LOG'; exit 4 }
"log $($log.FullName)"
$t = Get-Content $log.FullName
function Cut($l) { $x = $l -replace '^\[[^\]]+\]\[[ \d]+\]', ''; if ($x.Length -gt 330) { $x.Substring(0, 330) } else { $x } }
$t | Select-String -Pattern 'DVOR_OUTBREAK|DVOR_MODELS|Failed to compile Material|Default Material will be used|DVOR_AUTO tp .*ok=0|WATCHDOG|BLOCKER|Fatal error|Ensure condition failed|LogSpawn: Warning|template' | Select-Object -First 40 | % { Cut $_.Line }
'--- checks'
$t | Select-String -Pattern 'hands check FAIL' | Select-Object -First 30 | % { Cut $_.Line }
$t | Select-String -Pattern 'hands check PASS .*(outbreak|models|missing)' | Select-Object -First 30 | % { (Cut $_.Line) -replace 'LogTemp: Display: DVOR_AUTO hands check ', '' }
$t | Select-String -Pattern 'interact summary' | % { Cut $_.Line }
$dir = Get-ChildItem 'D:\dvor2007_work\auto' -Directory -Filter "${Tag}_*" | Sort-Object LastWriteTime | Select-Object -Last 1
"frames $($dir.FullName)"
