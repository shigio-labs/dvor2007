param([string]$Scenario='perf',[string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=600,[int]$Sec=40,[string]$Extra='')
# Stage 18: same as run_auto_s17b.ps1, but allows a live editor session on the project (the agent edits through it);
# it only refuses to start when another -game instance is already running.
$__busy = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match '-game' }
if($__busy){ "BLOCKER: a -game instance is already running"; $__busy | % { "pid $($_.ProcessId)" }; exit 3 }
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="D:\dvor2007_work\logs\auto_${Tag}_$ts.log"; $out="D:\dvor2007_work\auto\${Tag}_$ts"
New-Item -ItemType Directory -Force $out | Out-Null
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-DisablePython','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-DvorAuto=$Scenario","-DvorAutoOut=`"$out`"","-DvorAutoSec=$Sec","-abslog=`"$log`"",'-LocalDataCachePath="D:\UE_DDC"')
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -WindowStyle Hidden -PassThru
"pid=$($p.Id) log=$log out=$out"
$dl=(Get-Date).AddSeconds($TimeoutSec)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $e=[int]((Get-PSDrive E).Free/1MB); if($c -lt 1200 -or $e -lt 3000){ "WATCHDOG C=$c E=$e"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"
Select-String -Path $log -Pattern 'DVOR_AUTO|: Error:|Fatal' | ? { $_.Line -notmatch 'Bad MeshDescription' } | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }



