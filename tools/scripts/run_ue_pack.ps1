param([Parameter(Mandatory)][string]$Script,[string]$Project='D:\dvor2007_work\swmp_proj\SovietWorldMegaPack.uproject',[string]$Map='/Engine/Maps/Entry',[string]$Tag='step',[int]$TimeoutMin=30,[string]$Extra='')
$__busy = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'" | ? { $_.CommandLine -match 'Dvor2007|\.uproject|-game' }; if($__busy){ "BLOCKER: UnrealEditor with a project/game already running"; $__busy | % { "pid $($_.ProcessId) $($_.CommandLine)" }; exit 3 }  # stage8: a bare project-browser editor (user) does not block
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'; $log="D:\dvor2007_work\logs\ed_${Tag}_$ts.log"
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$env:DVOR_OUT="D:\dvor2007_work\auto\ed_${Tag}_$ts"; New-Item -ItemType Directory -Force $env:DVOR_OUT | Out-Null
$a=@("""$Project""",$Map,"-ExecutePythonScript=`"$Script`"",'-nosplash','-NoLiveCoding','-unattended','-nopause',"-abslog=`"$log`"",'-LocalDataCachePath="D:\UE_DDC_swmp"')
if($Extra){ $a += $Extra }
$p=Start-Process D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe -ArgumentList $a -PassThru
"pid=$($p.Id) log=$log out=$env:DVOR_OUT"
$dl=(Get-Date).AddMinutes($TimeoutMin)
while(-not $p.WaitForExit(3000)){ $c=[int]((Get-PSDrive C).Free/1MB); $e=[int]((Get-PSDrive E).Free/1MB)
 if($c -lt 1200 -or $e -lt 3000){ "WATCHDOG C=$c E=$e"; Stop-Process -Id $p.Id -Force; exit 125 }
 if((Get-Date) -gt $dl){ "TIMEOUT"; Stop-Process -Id $p.Id -Force; exit 124 } }
"exit=$($p.ExitCode)"
Select-String -Path $log -Pattern 'DVOR_|LogPython: Error' | % { $_.Line.Substring(0,[Math]::Min(500,$_.Line.Length)) }

