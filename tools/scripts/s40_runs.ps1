# Stage 40: runs a list of step files one after another (one game at a time) and writes what each ended with.
param([string[]]$Names = @('strikes','clips','gallery','horde_old','horde_new'), [string]$Out = 'D:\dvor2007_work\logs\s40_runs.txt')
"start $(Get-Date -Format 'HH:mm:ss')" | Out-File -Encoding utf8 $Out
foreach($n in $Names){
  $sw=[Diagnostics.Stopwatch]::StartNew()
  $r = & D:\dvor2007_work\scripts\run_auto_s30.ps1 -Scenario interact -Tag "s40_$n" -ResX 1600 -ResY 900 -TimeoutSec 900 -Extra "-DvorSteps=`"D:\dvor2007_work\scripts\interact_steps_s40_$n.txt`" -DvorStory -DvorStoryJump=yard" 2>&1
  $last = ($r | Select-String -Pattern 'interact summary|TIMEOUT|BLOCKER|exit=' | Select-Object -Last 2 | ForEach-Object { $_.Line }) -join ' | '
  "$n sec=$([int]$sw.Elapsed.TotalSeconds) :: $last" | Out-File -Encoding utf8 -Append $Out
}
"done $(Get-Date -Format 'HH:mm:ss')" | Out-File -Encoding utf8 -Append $Out
