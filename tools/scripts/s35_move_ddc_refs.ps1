# Stage 35: the engine derived-data cache moved from E:\UE_DDC to D:\UE_DDC (E: is nearly full).
# Updates the user environment variable the editor reads and every runner script that passes the path.
[Environment]::SetEnvironmentVariable('UE-LocalDataCachePath', 'D:\UE_DDC', 'User')
"env User now: " + [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User')
$n = 0
Get-ChildItem 'D:\dvor2007_work\scripts\*.ps1' | Where-Object { $_.Name -ne 's35_move_ddc_refs.ps1' } | ForEach-Object {
    $raw = [IO.File]::ReadAllBytes($_.FullName)
    $bom = $raw.Length -ge 3 -and $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF
    $skip = 0; if ($bom) { $skip = 3 }
    $t = [Text.Encoding]::UTF8.GetString($raw, $skip, $raw.Length - $skip)
    if ($t.Contains('E:\UE_DDC')) {
        $t = $t.Replace('E:\UE_DDC', 'D:\UE_DDC')
        $enc = New-Object Text.UTF8Encoding($bom)
        [IO.File]::WriteAllText($_.FullName, $t, $enc)
        $n++; $_.Name
    }
}
"scripts updated: $n"
$left = (Select-String -Path 'D:\dvor2007_work\scripts\*.ps1' -Pattern 'E:\\UE_DDC' | Where-Object { $_.Path -notmatch 's35_move_ddc_refs' } | Measure-Object).Count
"remaining refs: $left"
