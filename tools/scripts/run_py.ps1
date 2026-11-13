# Runs a python script in the UE editor commandlet (the fallback when the MCP server is not connected) and prints the
# lines that contain -Mark plus python errors.
param([Parameter(Mandatory=$true)][string]$Script, [string]$Mark = 'S36_', [int]$TimeoutSec = 900)
$name = [IO.Path]::GetFileNameWithoutExtension($Script)
$log = "D:\dvor2007_work\logs\py_$name.log"
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) { "BLOCKER: UnrealEditor is running"; exit 3 }
$a = @('"E:\dvor2007\Dvor2007\Dvor2007.uproject"', '-run=pythonscript', "-script=`"$Script`"", '-unattended', '-nop4', '-nosplash',
       '-LocalDataCachePath="D:\UE_DDC"', "-abslog=`"$log`"")
$p = Start-Process 'D:\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' -ArgumentList $a -RedirectStandardOutput "D:\dvor2007_work\logs\py_$name.out" -WindowStyle Hidden -PassThru
if (-not $p.WaitForExit($TimeoutSec * 1000)) { $p.Kill(); "TIMEOUT" }
"exit=$($p.ExitCode)"
Select-String -Path $log -Pattern $Mark, 'LogPython: Error', 'Traceback', 'Error: .*[Mm]aterial', 'failed to compile' |
    Where-Object { $_.Line -notmatch 'Command Line|commandline=' } | Select-Object -First 60 | ForEach-Object { $_.Line }
