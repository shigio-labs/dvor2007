param([string]$Setup='0',[string]$Pie='1',[int]$TimeoutMin=60)
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="E:\dvor2007\logs\fixplay_$ts.log"
$env:TEMP='E:\dvor2007\tmp'; $env:TMP='E:\dvor2007\tmp'; ${env:UE-LocalDataCachePath}='E:\UE_DDC'
$env:DVOR_FIX_SETUP=$Setup; $env:DVOR_FIX_SETUP2=$env:DVOR_FIX_SETUP2; $env:DVOR_FIX_PIE=$Pie; $env:DVOR_FIX_OUT="E:\dvor2007\fix\out_$ts"
$args2=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"','-ExecutePythonScript="E:\dvor2007\fix\setup_play.py"','-nosplash','-NoLiveCoding','-unattended','-nopause',"-abslog=`"$log`"",'-LocalDataCachePath="E:\UE_DDC"')
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $args2 -PassThru
"pid=$($p.Id) log=$log out=$env:DVOR_FIX_OUT"
$dl=(Get-Date).AddMinutes($TimeoutMin)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $m=[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1KB)
 $e=[int]((Get-PSDrive E).Free/1MB); if($c -lt 1200 -or $m -lt 300 -or $e -lt 4000){ "WATCHDOG kill Cfree=$c commit=$m Efree=$e"; Get-Process UnrealEditor*,ShaderCompileWorker* -EA 0 | Stop-Process -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Get-Process UnrealEditor*,ShaderCompileWorker* -EA 0 | Stop-Process -Force; exit 124 } }
"exit=$($p.ExitCode)"



