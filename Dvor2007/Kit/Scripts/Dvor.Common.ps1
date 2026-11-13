# Dvor2007 - shared helpers (dot-source:  . "$PSScriptRoot\Dvor.Common.ps1")
#Requires -Version 7.0
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Global:DvorDefaults = @{
    ProjectRoot = 'E:\dvor2007'          # fallback D:\dvor2007 (C: is nearly full)
    ProjectName = 'Dvor2007'
    EngineVersion = '5.8'
    DDC = 'E:\UE_DDC'
}

function Write-Dvor([string]$msg, [string]$color = 'Cyan') { Write-Host ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $msg) -ForegroundColor $color }

function Find-UEEngine([string]$Version = $DvorDefaults.EngineVersion) {
    # 1) Epic launcher manifest
    $dat = 'C:\ProgramData\Epic\UnrealEngineLauncher\LauncherInstalled.dat'
    if (Test-Path $dat) {
        $list = (Get-Content $dat -Raw | ConvertFrom-Json).InstallationList
        $hit = $list | Where-Object { $_.AppName -eq "UE_$Version" } | Select-Object -First 1
        if ($hit -and (Test-Path $hit.InstallLocation)) { return (Resolve-Path $hit.InstallLocation).Path }
    }
    # 2) registry
    foreach ($k in "HKLM:\SOFTWARE\EpicGames\Unreal Engine\$Version", "HKLM:\SOFTWARE\WOW6432Node\EpicGames\Unreal Engine\$Version") {
        if (Test-Path $k) { $d = (Get-ItemProperty $k).InstalledDirectory; if ($d -and (Test-Path $d)) { return $d } }
    }
    # 3) common folders
    foreach ($d in "E:\Epic Games\UE_$Version", "D:\Epic Games\UE_$Version", "C:\Program Files\Epic Games\UE_$Version", "E:\UE_$Version", "D:\UE_$Version") {
        if (Test-Path "$d\Engine\Binaries\Win64\UnrealEditor-Cmd.exe") { return $d }
    }
    throw "UE $Version not found (install via Epic Games Launcher, or pass -EngineDir)"
}

function Get-UEPaths([string]$EngineDir) {
    [pscustomobject]@{
        Root      = $EngineDir
        EditorCmd = Join-Path $EngineDir 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
        Editor    = Join-Path $EngineDir 'Engine\Binaries\Win64\UnrealEditor.exe'
        RunUAT    = Join-Path $EngineDir 'Engine\Build\BatchFiles\RunUAT.bat'
        Python    = Join-Path $EngineDir 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
        Templates = Join-Path $EngineDir 'Templates'
    }
}

function Get-DvorProject([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName) {
    $dir = Join-Path $ProjectRoot $Name
    [pscustomobject]@{ Dir = $dir; UProject = Join-Path $dir "$Name.uproject"; Logs = Join-Path $ProjectRoot 'logs'; Shots = Join-Path $ProjectRoot 'shots'; Build = Join-Path $ProjectRoot 'build' }
}

function Invoke-UEPython {
    <# Runs Content/Python/dvor_run.py in the full editor (renderer available) with env-var parameters. #>
    param([string]$EditorCmd, [string]$UProject, [string]$Steps, [hashtable]$Env = @{}, [string]$LogFile, [int]$TimeoutMin = 90)
    $script = Join-Path (Split-Path $UProject) 'Content\Python\dvor_run.py'
    $env:DVOR_STEPS = $Steps
    foreach ($k in $Env.Keys) { Set-Item "env:$k" $Env[$k] }
    New-Item -ItemType Directory -Force -Path (Split-Path $LogFile) | Out-Null
    # v3: keep everything off C: (C: is ~97% full): DDC/Zen data + shader working dir (%TEMP%) go to E:
    if (-not ${env:UE-LocalDataCachePath}) { ${env:UE-LocalDataCachePath} = $DvorDefaults.DDC }
    $tmpDir = Join-Path (Split-Path (Split-Path $LogFile)) 'tmp'; New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
    $env:TEMP = $tmpDir; $env:TMP = $tmpDir
    $argList = @("`"$UProject`"", "-ExecutePythonScript=`"$script`"", '-unattended', '-nopause', '-nosplash', '-NoLiveCoding',
              '-stdout', '-FullStdOutLogOutput', "-abslog=`"$LogFile`"", "-LocalDataCachePath=`"$(${env:UE-LocalDataCachePath})`"")
    if ($env:DVOR_UE_EXTRA) { $argList += ($env:DVOR_UE_EXTRA -split ' ' | Where-Object { $_ }) }
    Write-Dvor "UE python: steps=$Steps  log=$LogFile"
    $p = Start-Process -FilePath $EditorCmd -ArgumentList $argList -PassThru -NoNewWindow -RedirectStandardOutput "$LogFile.stdout.txt"
    # v3 watchdog: C: holds the pagefile and is ~full; kill UE before the system runs out of commit/disk
    $minCfreeMB = if ($env:DVOR_MIN_C_FREE_MB) { [int]$env:DVOR_MIN_C_FREE_MB } else { 1200 }
    $minCommitMB = if ($env:DVOR_MIN_COMMIT_FREE_MB) { [int]$env:DVOR_MIN_COMMIT_FREE_MB } else { 1500 }
    $deadline = (Get-Date).AddMinutes($TimeoutMin); $wd = Join-Path (Split-Path $LogFile) 'watchdog.log'
    while (-not $p.WaitForExit(1000)) {
        $cfree = [int]((Get-PSDrive C).Free / 1MB); $commit = [int]((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1KB)
        "{0:HH:mm:ss} Cfree={1}MB commitFree={2}MB" -f (Get-Date), $cfree, $commit | Add-Content $wd
        if ($cfree -lt $minCfreeMB -or $commit -lt $minCommitMB) {
            Write-Dvor "WATCHDOG: C: free $cfree MB / commit free $commit MB - killing editor + shader workers" 'Red'
            Get-Process UnrealEditor*, ShaderCompileWorker*, CrashReportClient* -ErrorAction SilentlyContinue | Stop-Process -Force
            return 125
        }
        if ((Get-Date) -gt $deadline) {
            Write-Dvor "TIMEOUT after $TimeoutMin min - killing editor" 'Red'; Get-Process UnrealEditor*, ShaderCompileWorker* -ErrorAction SilentlyContinue | Stop-Process -Force; return 124
        }
    }
    $txt = if (Test-Path $LogFile) { Get-Content $LogFile -Raw } else { '' }
    $fails = ([regex]::Matches($txt, '\[Dvor2007\] FAILED')).Count
    $errs  = ([regex]::Matches($txt, '\[Dvor2007\] ERROR')).Count
    $warns = ([regex]::Matches($txt, '\[Dvor2007\] WARN')).Count
    Write-Dvor ("exit={0}  fatal={1}  errors={2}  warnings={3}" -f $p.ExitCode, $fails, $errs, $warns) ($(if ($fails) { 'Red' } else { 'Green' }))
    if ($fails) { return 1 } ; return 0
}

function Merge-Ini([string]$Target, [string]$Fragment) {
    <# Key-level merge: plain keys replace an existing key in the same section; +/- array lines are appended if absent. #>
    $sections = [ordered]@{}; $cur = '__top'; $sections[$cur] = [System.Collections.Generic.List[string]]::new()
    if (Test-Path $Target) {
        foreach ($l in Get-Content $Target) {
            if ($l -match '^\s*\[(.+)\]\s*$') { $cur = $Matches[1]; if (-not $sections.Contains($cur)) { $sections[$cur] = [System.Collections.Generic.List[string]]::new() }; continue }
            $sections[$cur].Add($l)
        }
    }
    $cur = $null
    foreach ($l in Get-Content $Fragment) {
        if ($l -match '^\s*;' -or $l.Trim() -eq '') { continue }
        if ($l -match '^\s*\[(.+)\]\s*$') { $cur = $Matches[1]; if (-not $sections.Contains($cur)) { $sections[$cur] = [System.Collections.Generic.List[string]]::new() }; continue }
        $lines = $sections[$cur]
        if ($l -match '^[+\-.!]') { if (-not $lines.Contains($l)) { $lines.Add($l) }; continue }
        $key = ($l -split '=', 2)[0].Trim()
        $idx = -1
        for ($i = 0; $i -lt $lines.Count; $i++) { if ((($lines[$i] -split '=', 2)[0]).Trim() -eq $key) { $idx = $i } }
        if ($idx -ge 0) { $lines[$idx] = $l } else { $lines.Add($l) }
    }
    $out = [System.Collections.Generic.List[string]]::new()
    foreach ($k in $sections.Keys) {
        if ($k -ne '__top') { if ($out.Count) { $out.Add('') }; $out.Add("[$k]") }
        foreach ($l in $sections[$k]) { if ($l.Trim() -ne '') { $out.Add($l) } }
    }
    Set-Content -Path $Target -Value $out -Encoding utf8
}
