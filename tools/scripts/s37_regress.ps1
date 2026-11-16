# Stage 37 regression: the scenarios of the new opening (stages 37, 37b, 37c) + the whole stage 36 list (17 scenarios).
# Stage 38 added two: "tied" (the hero tied to the chair, the whole talk of the captors, the ropes left on the floor) and
# "stake" (the chair leg driven into the head of the furry on the landing below). Stage 38b: "syringe" (the doctor holds
# the syringe in his paw; close frames of it).
# Realism trial (2026-11-16): "look" (the switchable light and air of the yard: dvor.look changes the level's fog and sky
# light and puts the built numbers back, a tuning value works at once, the fog steps back in a room).
# Rain pass (2026-11-16): "rain" (drops fall under the open sky, the lens gets wet looking up and dries under a roof, the
# switch dvor.rain.lens) and "spots" (horde fighters never appear on car roofs or on each other's heads: the picker is
# probed 1700 times from four places of the yard, by the old rule and by the new one).
# The shop scenario runs with -DvorQuickWake: it checks the shop, not the awakening (the awakening has its own scenarios).
# Prints one summary line per scenario.   Usage: s37_regress.ps1 [-Only wake,story,...] [-NeedGb 18 [-WaitMin 240]]
# Stage 38, -NeedGb: the test game takes 12-15 GB of memory at once, and the author runs other heavy things on this PC
# (an Android emulator, a game launcher). With -NeedGb the list is patient: before every scenario it waits (up to -WaitMin
# minutes) until Windows has that much memory to give (free commit), and until no other -game instance runs (the author
# playing). A scenario the memory watchdog ended is run again, up to three times. The room the page file has on C: is NOT
# counted: a run started on it squeezed the whole machine (a first scenario started with 11 GB free ate C: down to 213 MB
# and the author's Telegram restarted). 15 GB lets it run when nothing else heavy is up; with a page file on D: it is always met.
param([string[]]$Only=@(),[double]$NeedGb=0,[int]$WaitMin=240)
function MemGb { [math]::Round((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB,1) }
# Stage 41: the author's own game counts too (he asked to stop while he plays): an online game shows by its anti-cheat
# service or by its own process; with one of these up the list waits like it does for memory.
function GameRuns { [bool](Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match '-game' }) -or [bool](Get-Process | ? { $_.ProcessName -match '^(RainbowSix.*|BEService|EasyAntiCheat.*|vgc)$' }) }
$R='D:\dvor2007_work\scripts\run_auto_s30.ps1'
$S='D:\dvor2007_work\scripts'
$fight='-DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup -DvorStoryAutoAim'
# Stage 42: 'anim' and 'strikes' use the open road by the entrance as their test stage; the outbreak puts a crash there,
# so these two run with the quiet yard (dvor.outbreak 0). Every other yard scenario runs in the yard as it is played.
$list=@(
 @{n='wake';    e="-DvorSteps=`"$S\interact_steps_s37_wake.txt`" -DvorStory"},
 @{n='story';   e="-DvorSteps=`"$S\interact_steps_s37_story.txt`" -DvorStory"},
 @{n='hud';     e="-DvorSteps=`"$S\interact_steps_s37_hud.txt`" -DvorStory -DvorQuickWake"},
 @{n='fighthud';e="-DvorSteps=`"$S\interact_steps_s37_fight.txt`" $fight"},
 @{n='captive'; e="-DvorSteps=`"$S\interact_steps_s37_captive.txt`" -DvorStory -DvorStoryJump=captive"},
 @{n='tied';    e="-DvorSteps=`"$S\interact_steps_s38_captive.txt`" -DvorStory -DvorStoryJump=captive"},
 @{n='stake';   e="-DvorSteps=`"$S\interact_steps_s38_stake.txt`" -DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup"},
 @{n='syringe'; e="-DvorSteps=`"$S\interact_steps_s38_syringe.txt`" -DvorStory -DvorStoryJump=captive"},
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
 @{n='yarddeath';e="-DvorSteps=`"$S\interact_steps_s36_yarddeath.txt`" -DvorStory -DvorStoryJump=yard"},
 @{n='anim';    e="-DvorSteps=`"$S\interact_steps_s39_parade.txt`" -DvorStory -DvorStoryJump=yard -ExecCmds=`"dvor.outbreak 0`""},
 @{n='strikes'; e="-DvorSteps=`"$S\interact_steps_s40_strikes.txt`" -DvorStory -DvorStoryJump=yard -ExecCmds=`"dvor.outbreak 0`""},
 @{n='heroanim';e="-DvorSteps=`"$S\interact_steps_s41_check.txt`" -DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup"},
 @{n='look';    e="-DvorSteps=`"$S\interact_steps_look_check.txt`" -DvorStory -DvorQuickWake"},
 @{n='rain';    e="-DvorSteps=`"$S\interact_steps_rain_check.txt`" -DvorStory -DvorQuickWake"},
 @{n='spots';   e="-DvorSteps=`"$S\interact_steps_horde_spots.txt`" -DvorStory -DvorStoryJump=yard"},
 @{n='outbreak';e="-DvorSteps=`"$S\interact_steps_s42_outbreak.txt`" -DvorStory -DvorStoryJump=yard"},
 @{n='models';  e="-DvorSteps=`"$S\interact_steps_s43_models.txt`" -DvorStory -DvorStoryJump=yard"}
)
foreach($t in $list){
 if($Only.Count -gt 0 -and $Only -notcontains $t.n){ continue }
 for($try=1;$try -le 3;$try++){
  if($NeedGb -gt 0){
   $dl=(Get-Date).AddMinutes($WaitMin); $told=$false
   while(((MemGb) -lt $NeedGb -or (GameRuns)) -and (Get-Date) -lt $dl){
    if(-not $told){ "          ($(Get-Date -Format 'HH:mm') waiting: memory $(MemGb) of $NeedGb GB, other game running: $(GameRuns))"; $told=$true }
    Start-Sleep -Seconds 30 }
   if($told){ "          ($(Get-Date -Format 'HH:mm') going on: memory $(MemGb) GB)" }
  }
  $o = & $R -Scenario interact -Tag ("s37r_"+$t.n) -ResX 1600 -ResY 900 -TimeoutSec 600 -Extra $t.e 2>&1
  if($NeedGb -le 0 -or -not ($o | Select-String -Pattern 'WATCHDOG|BLOCKER')){ break }
  "          (try $try of $($t.n) was ended for memory or refused: $(($o | Select-String -Pattern 'WATCHDOG|BLOCKER' | Select-Object -First 1).Line)"
  Start-Sleep -Seconds 15
 }
 $sum = ($o | Select-String -Pattern 'interact summary' | Select-Object -Last 1)
 $fails = ($o | Select-String -Pattern 'check FAIL' | ForEach-Object { ($_.Line -replace '^.*DVOR_AUTO hands check ','') -replace ' \| corpses=.*$','' })
 $fatal = ($o | Select-String -Pattern 'Fatal|TIMEOUT|WATCHDOG|BLOCKER|unanswered message box' | Select-Object -First 2)
 $om = ($o | Select-String -Pattern 'out=(\S+)' | Select-Object -First 1)
 $outDir = $(if($om){ $om.Matches.Groups[1].Value } else { '' })   # a refused start prints no out=
 "{0,-9} {1}  {2}" -f $t.n, ($(if($sum){ ($sum.Line -replace '^.*interact summary ','') } else { 'NO SUMMARY' })), $outDir
 if($fails){ $fails | ForEach-Object { "          $_" } }
 if($fatal){ $fatal | ForEach-Object { "          !! $($_.Line.Substring(0,[Math]::Min(200,$_.Line.Length)))" } }
}
