<# Dvor2007 - local git + LFS (nothing is pushed; add a remote yourself). pwsh -File 02_setup_git.ps1 [-ProjectRoot E:\dvor2007] #>
param([string]$ProjectRoot = $DvorDefaults.ProjectRoot, [string]$Name = $DvorDefaults.ProjectName)
. "$PSScriptRoot\Dvor.Common.ps1"
if (-not $ProjectRoot) { $ProjectRoot = $DvorDefaults.ProjectRoot }; if (-not $Name) { $Name = $DvorDefaults.ProjectName }   # v3: param defaults run before dot-source
$P = Get-DvorProject $ProjectRoot $Name
Push-Location $P.Dir
try {
    if (-not (Test-Path .git)) { git init -b main | Out-Null }
    git lfs install --local | Out-Null
    git add .gitattributes .gitignore
    git add -A
    git -c user.name="Dvor2007" -c user.email="dvor2007@localhost" commit -m "Dvor2007: project skeleton + kit v1" | Out-Null
    Write-Dvor "git ready: $(git rev-parse --short HEAD)  (LFS: $(git lfs track | Measure-Object -Line | Select-Object -Expand Lines) patterns)" 'Green'
} finally { Pop-Location }
