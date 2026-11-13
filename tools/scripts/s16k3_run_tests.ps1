$ErrorActionPreference = "Continue"
function RunAuto($Scenario, $Tag, $TimeoutSec, $Extra, $Sec) {
  $args = @{ Scenario=$Scenario; Tag=$Tag; TimeoutSec=$TimeoutSec }
  if ($Extra) { $args.Extra = $Extra }
  if ($Sec) { $args.Sec = $Sec }
  Write-Host "======= START $Tag $(Get-Date -Format o) ======="
  & "D:\dvor2007_work\scripts\run_auto.ps1" @args
  Write-Host "======= END $Tag exit=$LASTEXITCODE $(Get-Date -Format o) ======="
  return $LASTEXITCODE
}
$c1 = RunAuto "interact" "s16k3_qa" 400 "-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16k3_qa.txt"
$c2 = RunAuto "interact" "s16k3_s13" 600 "-DvorSteps=D:/dvor2007_work/scripts/interact_steps.txt"
$c3 = RunAuto "interact" "s16k3_phys" 600 "-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16x_phys.txt"
$c4 = RunAuto "interact" "s16k3_matiz" 400 "-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s15_matiz.txt"
$c5 = RunAuto "perf" "s16k3_perf" 200 $null 25
Write-Host "SUM qa=$c1 s13=$c2 phys=$c3 matiz=$c4 perf=$c5"
