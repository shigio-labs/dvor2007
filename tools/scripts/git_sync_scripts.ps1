# Copies the build/test/report scripts (D:\dvor2007_work\scripts) into the code repository (E:\dvor2007\tools\scripts)
# so they are versioned with the game. Run before a commit. The D: folder stays the place the scripts run from.
$src = 'D:\dvor2007_work\scripts'
$dst = 'E:\dvor2007\tools\scripts'
New-Item -ItemType Directory -Force $dst | Out-Null
robocopy $src $dst /MIR /XD __pycache__ /XF *.pyc /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { "sync FAILED robocopy=$LASTEXITCODE"; exit 1 }
"scripts synced: $((Get-ChildItem $dst -File -Recurse).Count) files"
exit 0
