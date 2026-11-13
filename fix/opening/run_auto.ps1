param([string]$Scenario='perf',[string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=600,[int]$Sec=40,[string]$Extra='')
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="E:\dvor2007\logs\auto_${Tag}_$ts.log"; $out="E:\dvor2007\fix\auto\${Tag}_$ts"
New-Item -ItemType Directory -Force $out | Out-Null
$env:TEMP='E:\dvor2007\tmp'; $env:TMP='E:\dvor2007\tmp'
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-DvorAuto=$Scenario","-DvorAutoOut=`"$out`"","-DvorAutoSec=$Sec","-abslog=`"$log`"",'-LocalDataCachePath="E:\UE_DDC"')
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -PassThru
"pid=$($p.Id) log=$log out=$out"
$dl=(Get-Date).AddSeconds($TimeoutSec)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); if($c -lt 1200){ "WATCHDOG C=$c"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB))"
Select-String -Path $log -Pattern 'DVOR_AUTO|: Error:|Fatal' | ? { $_.Line -notmatch 'Bad MeshDescription' } | % { $_.Line.Substring(0,[Math]::Min(900,$_.Line.Length)) }
