# Stage 37 regression: the scenarios of the new opening (stages 37, 37b, 37c) + the whole stage 36 list (17 scenarios).
# The shop scenario runs with -DvorQuickWake: it checks the shop, not the awakening (the awakening has its own scenarios).
# Prints one summary line per scenario.   Usage: s37_regress.ps1 [-Only wake,story,...]
param([string[]]$Only=@())
$R='D:\dvor2007_work\scripts\run_auto_s30.ps1'
$S='D:\dvor2007_work\scripts'
$fight='-DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup -DvorStoryAutoAim'
$list=@(
 @{n='wake';    e="-DvorSteps=`"$S\interact_steps_s37_wake.txt`" -DvorStory"},
 @{n='story';   e="-DvorSteps=`"$S\interact_steps_s37_story.txt`" -DvorStory"},
 @{n='hud';     e="-DvorSteps=`"$S\interact_steps_s37_hud.txt`" -DvorStory -DvorQuickWake"},
 @{n='fighthud';e="-DvorSteps=`"$S\interact_steps_s37_fight.txt`" $fight"},
 @{n='captive'; e="-DvorSteps=`"$S\interact_steps_s37_captive.txt`" -DvorStory -DvorStoryJump=captive"},
 @{n='desk';    e="-DvorSteps=`"$S\interact_steps_s37b_desk.txt`" -DvorStory -DvorQuickWake"},
 @{n='pets';    e="-DvorSteps=`"$S\interact_steps_s37b_pets.txt`" -DvorStory -DvorQuickWake"},
 @{n='door';    e="-DvorSteps=`"$S\interact_steps_s37b_door.txt`" -DvorStory -DvorQuickWake"},
 @{n='flatc';   e="-DvorSteps=`"$S\interact_steps_s37c_flat.txt`" -DvorStory -DvorQuickWake"},
 @{n='yardc';   e="-DvorSteps=`"$S\interact_steps_s37c_yard.txt`" -DvorStory -DvorQuickWake"},
 @{n='shop';    e='-DvorSteps="E:\dvor2007\fix\s31_shop_test.txt" -DvorStory -DvorQuickWake'},
 @{n='rock';    e="-DvorSteps=`"$S\interact_steps_s34_rock.txt`" -DvorStory -DvorStoryJump=captive"},
 @{n='fall';    e="-DvorSteps=`"$S\interact_steps_s34_fall.txt`" -DvorStory -DvorStoryJump=captive"},
 @{n='gore';    e="-DvorSteps=`"$S\interact_steps_s35_gore.txt`" $fight"},
 @{n='moves';   e="-DvorSteps=`"$S\interact_steps_s35_moves.txt`" $fight"},
 @{n='takedown';e="-DvorSteps=`"$S\interact_steps_s35_takedown.txt`" $fight"},
 @{n='gun';     e="-DvorSteps=`"$S\interact_steps_s35_gun.txt`" $fight"},
 @{n='kawaii';  e="-DvorSteps=`"$S\interact_steps_s35_kawaii.txt`" $fight"},
 @{n='hands';   e="-DvorSteps=`"$S\interact_steps_s35_hands.txt`""},
 @{n='vice';    e="-DvorSteps=`"$S\interact_steps_s35_vice.txt`""},
 @{n='slide';   e="-DvorSteps=`"$S\interact_steps_s35_slide.txt`""},
 @{n='dismember';e="-DvorSteps=`"$S\interact_steps_s36_dismember.txt`" $fight"},
 @{n='handsview';e="-DvorSteps=`"$S\interact_steps_s36_handsview.txt`" -DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup"},
 @{n='stairs';  e="-DvorSteps=`"$S\interact_steps_s36_stairs.txt`" -DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup"},
 @{n='yard';    e="-DvorSteps=`"$S\interact_steps_s36_yard.txt`" -DvorStory -DvorStoryJump=yard"},
 @{n='slip';    e="-DvorSteps=`"$S\interact_steps_s36_slip.txt`" -DvorStory -DvorStoryJump=yard"},
 @{n='yarddeath';e="-DvorSteps=`"$S\interact_steps_s36_yarddeath.txt`" -DvorStory -DvorStoryJump=yard"}
)
foreach($t in $list){
 if($Only.Count -gt 0 -and $Only -notcontains $t.n){ continue }
 $o = & $R -Scenario interact -Tag ("s37r_"+$t.n) -ResX 1600 -ResY 900 -TimeoutSec 600 -Extra $t.e 2>&1
 $sum = ($o | Select-String -Pattern 'interact summary' | Select-Object -Last 1)
 $fails = ($o | Select-String -Pattern 'check FAIL' | ForEach-Object { ($_.Line -replace '^.*DVOR_AUTO hands check ','') -replace ' \| corpses=.*$','' })
 $fatal = ($o | Select-String -Pattern 'Fatal|TIMEOUT|WATCHDOG|BLOCKER' | Select-Object -First 2)
 $outDir = (($o | Select-String -Pattern 'out=(\S+)' | Select-Object -First 1).Matches.Groups[1].Value)
 "{0,-9} {1}  {2}" -f $t.n, ($(if($sum){ ($sum.Line -replace '^.*interact summary ','') } else { 'NO SUMMARY' })), $outDir
 if($fails){ $fails | ForEach-Object { "          $_" } }
 if($fatal){ $fatal | ForEach-Object { "          !! $($_.Line.Substring(0,[Math]::Min(200,$_.Line.Length)))" } }
}
