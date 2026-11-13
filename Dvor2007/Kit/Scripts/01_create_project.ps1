<# Dvor2007 - create a Blueprint FirstPerson project WITHOUT the editor GUI and copy the kit into it.
   pwsh -File 01_create_project.ps1 [-ProjectRoot E:\dvor2007] [-Name Dvor2007] [-EngineDir ...] [-Blank] [-WithPCG] [-WithMetaHuman] [-FixIni]
   Template copy == what the Project Browser does for BP templates (no C++ to rename). -Blank = minimal .uproject fallback. #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName, [string]$EngineDir,
      [switch]$Blank, [switch]$WithPCG = $true, [switch]$WithMetaHuman, [switch]$FixIni, [switch]$Force)
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$Kit = Split-Path $PSScriptRoot -Parent
$EngineDir = if ($EngineDir) { $EngineDir } else { Find-UEEngine }
$UE = Get-UEPaths $EngineDir
$P = Get-DvorProject $ProjectRoot $Name

if ($FixIni) { Merge-Ini (Join-Path $P.Dir 'Config\DefaultEngine.ini') (Join-Path $Kit 'Config\DefaultEngine.Dvor2007.ini'); Write-Dvor 'ini merged'; return }
if ((Test-Path $P.UProject) -and -not $Force) { throw "$($P.UProject) exists (use -Force to re-copy kit files only)" }
New-Item -ItemType Directory -Force -Path $P.Dir, $P.Logs | Out-Null

if (-not (Test-Path $P.UProject)) {
    $tpl = Join-Path $UE.Templates 'TP_FirstPersonBP'
    if (-not $Blank -and (Test-Path $tpl)) {
        Write-Dvor "copy template $tpl"
        robocopy $tpl $P.Dir /E /NFL /NDL /NJH /NJS /XD Intermediate Saved DerivedDataCache Binaries | Out-Null
        $old = Get-ChildItem $P.Dir -Filter *.uproject | Select-Object -First 1
        Rename-Item $old.FullName "$Name.uproject"
        Remove-Item (Join-Path $P.Dir 'Config\TemplateDefs.ini') -ErrorAction SilentlyContinue
        Remove-Item (Join-Path $P.Dir 'Media') -Recurse -ErrorAction SilentlyContinue
    } else {
        Write-Dvor 'template missing or -Blank: writing minimal project' 'Yellow'
        New-Item -ItemType Directory -Force -Path (Join-Path $P.Dir 'Config'), (Join-Path $P.Dir 'Content') | Out-Null
        '{"FileVersion":3,"EngineAssociation":"5.8","Category":"","Description":"","Plugins":[]}' | Set-Content $P.UProject -Encoding utf8
        "[/Script/EngineSettings.GeneralProjectSettings]`r`nProjectID=00000000000000000000000000000000" | Set-Content (Join-Path $P.Dir 'Config\DefaultGame.ini')
        '' | Set-Content (Join-Path $P.Dir 'Config\DefaultEngine.ini')
    }
}
# .uproject: engine association + plugins
$up = Get-Content $P.UProject -Raw | ConvertFrom-Json -AsHashtable
$up.EngineAssociation = $DvorDefaults.EngineVersion
$want = @('PythonScriptPlugin', 'EditorScriptingUtilities', 'SequencerScripting', 'MovieRenderPipeline', 'ModelingToolsEditorMode',
          'StateTree', 'GameplayStateTree', 'SmartObjects', 'GameplayBehaviorSmartObjects', 'ZoneGraph')
if ($WithPCG) { $want += 'PCG' }
if ($WithMetaHuman) { $want += @('MetaHumanCharacter', 'MetaHumanCoreTech') }   # names checked on 5.8: Edit>Plugins if this fails
if (-not $up.ContainsKey('Plugins') -or $null -eq $up.Plugins) { $up.Plugins = @() }
$plugins = [System.Collections.ArrayList]@($up.Plugins)
foreach ($w in $want) { if (-not ($plugins | Where-Object { $_.Name -eq $w })) { [void]$plugins.Add(@{ Name = $w; Enabled = $true }) } }
$up.Plugins = $plugins
$up | ConvertTo-Json -Depth 8 | Set-Content $P.UProject -Encoding utf8

# DefaultGame.ini: new ProjectID + name ; DefaultEngine.ini: GameName + renderer settings
$game = Join-Path $P.Dir 'Config\DefaultGame.ini'
$g = Get-Content $game -Raw
$id = [guid]::NewGuid().ToString('N').ToUpper()
if ($g -match 'ProjectID=') { $g = $g -replace 'ProjectID=[0-9A-Fa-f]+', "ProjectID=$id" } else { $g += "`r`n[/Script/EngineSettings.GeneralProjectSettings]`r`nProjectID=$id`r`n" }
if ($g -notmatch 'ProjectName=') { $g = $g -replace '(\[/Script/EngineSettings.GeneralProjectSettings\])', "`$1`r`nProjectName=Dvor 2007" }
Set-Content $game $g -Encoding utf8
$eng = Join-Path $P.Dir 'Config\DefaultEngine.ini'
$tmp = New-TemporaryFile
"[URL]`r`nGameName=$Name`r`n" | Set-Content $tmp
Merge-Ini $eng $tmp; Remove-Item $tmp
Merge-Ini $eng (Join-Path $Kit 'Config\DefaultEngine.Dvor2007.ini')

# kit files -> project
robocopy (Join-Path $Kit 'Content\Python') (Join-Path $P.Dir 'Content\Python') /E /NFL /NDL /NJH /NJS /XD __pycache__ | Out-Null
foreach ($d in 'SourceArt', 'Tools', 'Docs', 'Scripts', 'Config') { robocopy (Join-Path $Kit $d) (Join-Path $P.Dir "Kit\$d") /E /NFL /NDL /NJH /NJS | Out-Null }
robocopy (Join-Path $Kit 'SourceArt') (Join-Path $P.Dir 'SourceArt') /E /NFL /NDL /NJH /NJS | Out-Null
foreach ($f in '.gitignore', '.gitattributes') { Copy-Item (Join-Path $Kit $f) $P.Dir -Force }
Write-Dvor "project ready: $($P.UProject)" 'Green'
Write-Dvor "next: pwsh -File $PSScriptRoot\run_all.ps1 -ProjectRoot $ProjectRoot"
