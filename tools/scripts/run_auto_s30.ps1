param([string]$Scenario='perf',[string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=600,[int]$Sec=40,[string]$Extra='',[switch]$Window)
# Stage 30: s19 runner; C: watchdog lowered to 250 MB (C: is nearly full, the game writes to D:/E:), also prints story lines.
# it only refuses to start when another -game instance is already running.
# Stage 37: E: watchdog lowered from 3000 to 1500 MB - Windows grew E:\pagefile.sys to 16 GB during the first run with the new
# assets (derived data builds), which left E: with ~3 GB free; the game itself writes almost nothing to E:.
$__busy = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match '-game' }
if($__busy){ "BLOCKER: a -game instance is already running"; $__busy | % { "pid $($_.ProcessId)" }; exit 3 }
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="D:\dvor2007_work\logs\auto_${Tag}_$ts.log"; $out="D:\dvor2007_work\auto\${Tag}_$ts"
New-Item -ItemType Directory -Force $out | Out-Null
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-DisablePython','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-DvorAuto=$Scenario","-DvorAutoOut=`"$out`"","-DvorAutoSec=$Sec","-abslog=`"$log`"",'-LocalDataCachePath="D:\UE_DDC"','-DvorFilter=0')
# Stage 37d: the game runs off screen. Started the old way (-WindowStyle Hidden alone) its window was invisible but took the
# input focus: whatever the author typed or did with the mouse during a run went into the game (the hero walked off, the view
# turned, checks failed - and the author's own typing went nowhere). -RenderOffScreen never activates a window; -ForceRes
# keeps the frames at ResX x ResY (without it they shrink to the scaled desktop, 888x500). -Window brings the old way back.
if(-not $Window){ $a += '-RenderOffScreen','-ForceRes' }
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -WindowStyle Hidden -PassThru
"pid=$($p.Id) log=$log out=$out"
$dl=(Get-Date).AddSeconds($TimeoutSec)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $e=[int]((Get-PSDrive E).Free/1MB); if($c -lt 250 -or $e -lt 1500){ "WATCHDOG C=$c E=$e"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"
Select-String -Path $log -Pattern 'DVOR_AUTO|DVOR_STORY|DVOR_KIT|: Error:|Fatal' | ? { $_.Line -notmatch 'Bad MeshDescription' } | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }



