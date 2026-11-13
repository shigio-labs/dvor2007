# Flat mirror of the game module sources (C:\Users\pauul\source\Dvor2007): copies every source file that is new or differs.
$src = 'E:\dvor2007\Dvor2007\Source\Dvor2007'
$dst = 'C:\Users\pauul\source\Dvor2007'
$n = 0; $same = 0
Get-ChildItem $src -File -Include *.h, *.cpp, *.cs -Recurse | ForEach-Object {
    $t = Join-Path $dst $_.Name
    if ((Test-Path $t) -and ((Get-FileHash $t).Hash -eq (Get-FileHash $_.FullName).Hash)) { $same++ }
    else { Copy-Item $_.FullName $t -Force; $n++; "copied $($_.Name)" }
}
"mirror: copied=$n unchanged=$same total=$((Get-ChildItem $dst -File).Count)"
