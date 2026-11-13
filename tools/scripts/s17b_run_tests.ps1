$ErrorActionPreference = "Continue"
$run = "D:\dvor2007_work\scripts\run_auto_s17b.ps1"
$flags = "-NoLiveCoding -unattended -nopause"
Set-Content -Encoding ascii D:\dvor2007_work\tmp\courtyard_busy.flag "s17b_tests $(Get-Date -Format 'yyyyMMdd_HHmmss')"

Write-Host "======= START shots_in $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17b_shots_in -TimeoutSec 360 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17b_shots_in.txt"
Write-Host "======= END shots_in exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START shots_yard_hi $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17b_shots_yard -TimeoutSec 420 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17b_shots_yard.txt -ExecCmds=`"r.EyeAdaptationQuality 0,r.SkylightIntensityMultiplier 4,r.Color.Mid 0.8`""
Write-Host "======= END shots_yard_hi exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START shots_yard_normal $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17b_shots_yardn -TimeoutSec 300 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17b_shots_yard_normal.txt"
Write-Host "======= END shots_yard_normal exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START route $(Get-Date -Format o) ======="
& $run -Scenario route -Tag s17b_route -TimeoutSec 360 -Extra $flags
Write-Host "======= END route exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START matiz $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17b_matiz -TimeoutSec 300 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17b_matiz.txt"
Write-Host "======= END matiz exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START s13 $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17b_s13 -TimeoutSec 600 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s13.txt"
Write-Host "======= END s13 exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START perf $(Get-Date -Format o) ======="
& $run -Scenario perf -Tag s17b_perf -TimeoutSec 300 -Sec 40 -Extra $flags
Write-Host "======= END perf exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= ALL DONE $(Get-Date -Format o) ======="
