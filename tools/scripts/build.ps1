param([string]$Tag='b')
$env:TEMP='D:\dvor2007_work\tmp'; $env:TMP='D:\dvor2007_work\tmp'
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'
"Cfree=$([int]((Get-PSDrive C).Free/1MB)) Efree=$([int]((Get-PSDrive E).Free/1MB))"
& D:\UE_5.8\Engine\Build\BatchFiles\Build.bat Dvor2007Editor Win64 Development "-Project=E:\dvor2007\Dvor2007\Dvor2007.uproject" -WaitMutex -NoHotReload -NoHotReloadFromIDE "-Log=D:\dvor2007_work\logs\ubt_${Tag}_$ts.log" *> "D:\dvor2007_work\logs\build_${Tag}_$ts.txt"
"exit=$LASTEXITCODE"
Select-String -Path "D:\dvor2007_work\logs\build_${Tag}_$ts.txt" -Pattern 'error|warning C|Result:' | select -First 30 | % Line

