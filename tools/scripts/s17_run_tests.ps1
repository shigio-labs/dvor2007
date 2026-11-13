$ErrorActionPreference = "Continue"
$run = "D:\dvor2007_work\scripts\run_auto.ps1"
$flags = "-NoLiveCoding -unattended -nopause"
Set-Content -Encoding ascii D:\dvor2007_work\tmp\courtyard_busy.flag "s17_tests $(Get-Date -Format 'yyyyMMdd_HHmmss')"

Write-Host "======= START shots $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17_shots -TimeoutSec 420 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17_shots.txt"
Write-Host "======= END shots exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START route $(Get-Date -Format o) ======="
& $run -Scenario route -Tag s17_route -TimeoutSec 360 -Extra $flags
Write-Host "======= END route exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START matiz $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17_matiz -TimeoutSec 240 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s17_matiz.txt"
Write-Host "======= END matiz exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START s13 $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17_s13 -TimeoutSec 600 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s13.txt"
Write-Host "======= END s13 exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START phys $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s17_phys -TimeoutSec 600 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16x_phys.txt"
Write-Host "======= END phys exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START perf $(Get-Date -Format o) ======="
& $run -Scenario perf -Tag s17_perf -TimeoutSec 300 -Sec 40 -Extra $flags
Write-Host "======= END perf exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= ALL DONE $(Get-Date -Format o) ======="
