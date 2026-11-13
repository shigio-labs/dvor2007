param([switch]$Apply)
$ErrorActionPreference='Stop'
$manifestPath='D:\dvor2007_work\auto\s25\change_manifest.json'
$manifest=Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$allowed=@('E:\dvor2007\Dvor2007\','C:\Users\pauul\source\Dvor2007\')
foreach($entry in $manifest.entries){
 $target=[IO.Path]::GetFullPath($entry.path)
 if(-not ($allowed | Where-Object {$target.StartsWith($_,[StringComparison]::OrdinalIgnoreCase)})){throw "Unexpected path: $target"}
 if(-not (Test-Path -LiteralPath $target -PathType Leaf)){throw "Missing file: $target"}
 if((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash -ne $entry.after_sha256){throw "Changed after Stage25; refusing to overwrite: $target"}
 if($entry.backup){
  if((Get-FileHash -LiteralPath $entry.backup -Algorithm SHA256).Hash -ne $entry.before_sha256){throw "Backup mismatch: $($entry.backup)"}
 }
}
Write-Output "Validated $($manifest.entries.Count) files. No later changes will be overwritten."
if(-not $Apply){Write-Output 'Dry run only. Use -Apply to restore this stage and rebuild.';return}
if(Get-Process UnrealEditor -ErrorAction SilentlyContinue){throw 'Close Unreal Editor and the game before rollback.'}
$archive=Join-Path 'D:\dvor2007_work\backups' ('stage25_rollback_'+(Get-Date -Format yyyyMMdd_HHmmss))
New-Item -Path $archive -ItemType Directory | Out-Null
$i=0
foreach($entry in $manifest.entries){
 $target=[IO.Path]::GetFullPath($entry.path)
 $saved=Join-Path $archive (([string]$i)+'_'+[IO.Path]::GetFileName($target))
 Copy-Item -LiteralPath $target -Destination $saved
 if((Get-FileHash -LiteralPath $saved -Algorithm SHA256).Hash -ne $entry.after_sha256){throw "Archive verification failed: $saved"}
 if($entry.backup){Copy-Item -LiteralPath $entry.backup -Destination $target -Force}
 else{Remove-Item -LiteralPath $target}
 $i++
}
Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $archive 'manifest.json')
& 'D:\dvor2007_work\scripts\build.ps1' -Tag s25_rollback
Write-Output "Stage25 restored to the previous state. Replaced files retained in $archive. Check the build log before launching."
