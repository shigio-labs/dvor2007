# Stage 37: run s37_meshy.py with the Meshy key from the environment (never printed, never written to a file).
# The key is taken from the user or machine variable MESHY_API_KEY, then MESHY. Nothing else is looked at:
# a key must never be typed into a chat or a script.
param([Parameter(ValueFromRemainingArguments=$true)][string[]]$Rest)
$ok = '^msy_[A-Za-z0-9]{20,}$'
$k = $null
foreach ($n in 'MESHY_API_KEY', 'MESHY') {
  foreach ($scope in 'User', 'Machine') {
    $v = [Environment]::GetEnvironmentVariable($n, $scope)
    if (-not $k -and $v -and $v -match $ok) { $k = $v }
  }
}
if (-not $k) { 'Meshy key not found: set the user variable MESHY (or MESHY_API_KEY) to the key'; exit 2 }
$env:MESHY_API_KEY = $k
python -I D:\dvor2007_work\scripts\s37_meshy.py @Rest
$code = $LASTEXITCODE
Remove-Item Env:MESHY_API_KEY -ErrorAction SilentlyContinue
exit $code
