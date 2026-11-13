param([string]$Tag='perf',[int]$ResX=1280,[int]$ResY=720,[int]$TimeoutSec=420,[string]$Script='E:\dvor2007\fix\opening\perf\perf_game.py')
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="E:\dvor2007\logs\${Tag}_$ts.log"
$env:TEMP='E:\dvor2007\tmp'; $env:TMP='E:\dvor2007\tmp'
$env:DVOR_OUT="E:\dvor2007\fix\opening\perf\out_${Tag}_$ts"; New-Item -ItemType Directory -Force $env:DVOR_OUT | Out-Null
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-game','-windowed',"-ResX=$ResX","-ResY=$ResY",'-nosplash',"-ExecutePythonScript=`"$Script`"","-abslog=`"$log`"",'-LocalDataCachePath="E:\UE_DDC"')
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -PassThru
"pid=$($p.Id) log=$log out=$env:DVOR_OUT"
$dl=(Get-Date).AddSeconds($TimeoutSec)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); if($c -lt 1200){ "WATCHDOG C=$c"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; break } }
"exit=$($p.ExitCode) Cfree=$([int]((Get-PSDrive C).Free/1MB))"
Select-String -Path $log -Pattern 'DVOR_PERF|LogPython: Error' | % { $_.Line.Substring(0,[Math]::Min(700,$_.Line.Length)) }
Get-ChildItem E:\dvor2007\Dvor2007\Saved\Profiling\CSV -EA 0 | sort LastWriteTime | select -Last 2 | % { "csv $($_.FullName) $($_.Length)" }
