param([Parameter(Mandatory)][string]$Script,[string]$Tag='step',[int]$TimeoutMin=60,[string]$Extra='')
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="E:\dvor2007\logs\opening_${Tag}_$ts.log"
$env:TEMP='E:\dvor2007\tmp'; $env:TMP='E:\dvor2007\tmp'; ${env:UE-LocalDataCachePath}='E:\UE_DDC'
$env:DVOR_OUT="E:\dvor2007\fix\opening\out_${Tag}_$ts"; New-Item -ItemType Directory -Force $env:DVOR_OUT | Out-Null
$a=@('"E:\dvor2007\Dvor2007\Dvor2007.uproject"',"-ExecutePythonScript=`"$Script`"",'-nosplash','-NoLiveCoding','-unattended','-nopause',"-abslog=`"$log`"",'-LocalDataCachePath="E:\UE_DDC"')
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -PassThru
"pid=$($p.Id) log=$log out=$env:DVOR_OUT"
$dl=(Get-Date).AddMinutes($TimeoutMin)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $m=[int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1KB)
 $e=[int]((Get-PSDrive E).Free/1MB); if($c -lt 1200 -or $m -lt 300 -or $e -lt 4000){ "WATCHDOG kill Cfree=$c commit=$m Efree=$e"; Get-Process UnrealEditor*,ShaderCompileWorker* -EA 0 | Stop-Process -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Get-Process UnrealEditor*,ShaderCompileWorker* -EA 0 | Stop-Process -Force; exit 124 } }
"exit=$($p.ExitCode)"; "Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"