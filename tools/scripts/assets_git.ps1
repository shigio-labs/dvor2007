# Git for the local asset store (Dvor2007\Content and Dvor2007\SourceArt, Git LFS, objects on D:).
# Usage: assets_git.ps1 status | assets_git.ps1 add -A | assets_git.ps1 commit -m "..." | assets_git.ps1 log --oneline
# The store has no .git entry inside the project tree, so the code repository at E:\dvor2007 is not affected by it.
$env:GIT_DIR = 'D:\dvor2007_git\assets.git'
$env:GIT_WORK_TREE = 'E:\dvor2007\Dvor2007'
& git @args
$code = $LASTEXITCODE
Remove-Item Env:GIT_DIR, Env:GIT_WORK_TREE -ErrorAction SilentlyContinue
exit $code
