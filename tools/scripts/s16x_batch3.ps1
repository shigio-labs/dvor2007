cd D:\dvor2007_work\scripts
$runs=@(
 @('interact','s16x_s15_matiz','-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s15_matiz.txt'),
 @('interact','s16x_s14_car','-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s14_car.txt'),
 @('interact','s16x_phys','-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s16x_phys.txt'),
 @('interact','s16x_interact13','-DvorSteps=D:/dvor2007_work/scripts/interact_steps_s13.txt'),
 @('perf','s16x_perf2','')
)
foreach($r in $runs){ .\s16x_waitfree.ps1 | Out-Null; if($LASTEXITCODE -eq 3){"BUSY $($r[1])"; break}; "== $($r[1])"; .\run_auto.ps1 -Scenario $r[0] -Tag $r[1] -Extra $r[2] | select -Last 1 }
'DONE'
