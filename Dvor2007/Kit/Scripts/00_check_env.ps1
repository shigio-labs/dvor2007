<# Dvor2007 - environment check (read-only unless -SetDDC). Usage: pwsh -File 00_check_env.ps1 [-SetDDC] [-DDC E:\UE_DDC] #>
param([switch]$SetDDC, [string]$DDC = 'E:\UE_DDC', [string]$EngineDir)
. "$PSScriptRoot\Dvor.Common.ps1"
Write-Dvor "PowerShell $($PSVersionTable.PSVersion)"
Get-CimInstance Win32_Processor | ForEach-Object { Write-Dvor "CPU: $($_.Name)" }
Write-Dvor ("RAM: {0:N0} GB" -f ((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB))
Get-CimInstance Win32_VideoController | ForEach-Object { Write-Dvor "GPU: $($_.Name)  driver $($_.DriverVersion)" }
Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Used -ne $null } | ForEach-Object {
    $c = if ($_.Free -lt 30GB) { 'Yellow' } else { 'Green' }
    Write-Dvor ("Disk {0}: free {1:N0} GB" -f $_.Name, ($_.Free / 1GB)) $c }
try { $e = if ($EngineDir) { $EngineDir } else { Find-UEEngine }; Write-Dvor "UE: $e" 'Green'
      $u = Get-UEPaths $e; foreach ($p in 'EditorCmd', 'RunUAT', 'Python') { Write-Dvor ("  {0}: {1}" -f $p, (Test-Path $u.$p)) }
      $tpl = Join-Path $u.Templates 'TP_FirstPersonBP'; Write-Dvor "  template TP_FirstPersonBP: $(Test-Path $tpl)" }
catch { Write-Dvor $_ 'Red' }
foreach ($t in 'git', 'git-lfs') { $c = Get-Command $t -ErrorAction SilentlyContinue; Write-Dvor ("{0}: {1}" -f $t, $(if ($c) { $c.Source } else { 'MISSING (winget install Git.Git / GitHub.GitLFS)' })) }
$cur = [Environment]::GetEnvironmentVariable('UE-LocalDataCachePath', 'User')
Write-Dvor "UE-LocalDataCachePath (User) = $cur"
if ($SetDDC) {
    New-Item -ItemType Directory -Force -Path $DDC | Out-Null
    [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath', $DDC, 'User')
    Write-Dvor "DDC moved off C: -> $DDC (new shells / editor restarts pick it up)" 'Green'
}
