param([string]$Kind,[string]$Arg1,[string]$Arg2,[string]$Arg3)
function Busy{ Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe'" | ? { $_.CommandLine -match 'Dvor2007|\.uproject|-game' } }
$t0=Get-Date; while((Busy -or (Test-Path D:\dvor2007_work\tmp\build_running.flag)) -and ((Get-Date)-$t0).TotalMinutes -lt 11){ Start-Sleep 20 }
if(Busy){ "STILL BUSY"; exit 3 }
"slot free after $([int]((Get-Date)-$t0).TotalSeconds)s"
