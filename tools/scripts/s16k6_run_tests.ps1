$ErrorActionPreference = "Continue"
$run = "D:\dvor2007_work\scripts\run_auto.ps1"
$flags = "-NoLiveCoding -unattended -nopause"

Write-Host "======= START shots $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s16k6_shots -TimeoutSec 360 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16k6_shots.txt"
Write-Host "======= END shots exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START route $(Get-Date -Format o) ======="
& $run -Scenario route -Tag s16k6_route -TimeoutSec 300 -Extra $flags
Write-Host "======= END route exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START matiz $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s16k6_matiz -TimeoutSec 240 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16k6_matiz.txt"
Write-Host "======= END matiz exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START s13 $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s16k6_s13 -TimeoutSec 600 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s13.txt"
Write-Host "======= END s13 exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START phys $(Get-Date -Format o) ======="
& $run -Scenario interact -Tag s16k6_phys -TimeoutSec 600 -Extra "$flags -DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16x_phys.txt"
Write-Host "======= END phys exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= START perf $(Get-Date -Format o) ======="
& $run -Scenario perf -Tag s16k6_perf -TimeoutSec 300 -Sec 40 -Extra $flags
Write-Host "======= END perf exit=$LASTEXITCODE $(Get-Date -Format o) ======="

Write-Host "======= ALL DONE $(Get-Date -Format o) ======="
