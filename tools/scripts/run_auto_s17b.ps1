param([string]$Scenario='perf',[string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=600,[int]$Sec=40,[string]$Extra='')
$__busy = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match 'Dvor2007|\.uproject|-game' }; if($__busy){ "BLOCKER: UnrealEditor with a project/game already running"; $__busy | % { "pid $($_.ProcessId) $($_.CommandLine)" }; exit 3 }  # stage8: a bare project-browser editor (user) does not block
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="D:\dvor2007_work\logs\auto_${Tag}_$ts.log"; $out="D:\dvor2007_work\auto\${Tag}_$ts"
New-Item -ItemType Directory -Force $out | Out-Null
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-DvorAuto=$Scenario","-DvorAutoOut=`"$out`"","-DvorAutoSec=$Sec","-abslog=`"$log`"",'-LocalDataCachePath="D:\UE_DDC_dvor"')
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -PassThru
"pid=$($p.Id) log=$log out=$out"
$dl=(Get-Date).AddSeconds($TimeoutSec)
while(-not $p.WaitForExit(3000)){ $c=[int](([System.IO.DriveInfo]"C").AvailableFreeSpace/1MB); $e=[int](([System.IO.DriveInfo]"E").AvailableFreeSpace/1MB); if($c -lt 800 -or $e -lt 800){ "WATCHDOG C=$c E=$e"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"
Select-String -Path $log -Pattern 'DVOR_AUTO|: Error:|Fatal' | ? { $_.Line -notmatch 'Bad MeshDescription' } | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }
