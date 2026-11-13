param([string]$Tag='b')
$env:TEMP='E:\dvor2007\tmp'; $env:TMP='E:\dvor2007\tmp'
$ts=Get-Date -Format 'yyyyMMdd_HHmmss'
& D:\UE_5.8\Engine\Build\BatchFiles\Build.bat Dvor2007Editor Win64 Development "-Project=E:\dvor2007\Dvor2007\Dvor2007.uproject" -WaitMutex -NoHotReload "-Log=E:\dvor2007\logs\ubt_${Tag}_$ts.log" *> "E:\dvor2007\logs\build_${Tag}_$ts.txt"
"exit=$LASTEXITCODE"
Select-String -Path "E:\dvor2007\logs\build_${Tag}_$ts.txt" -Pattern 'error|warning C|Result:' | select -First 30 | % Line
