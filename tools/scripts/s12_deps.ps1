param([string]$Root,[string]$Mount,[string[]]$Seeds)
$seen=@{}; $q=New-Object System.Collections.Queue
foreach($x in $Seeds){ $q.Enqueue($x) }
$missing=@()
while($q.Count){ $p=$q.Dequeue(); if($seen.ContainsKey($p)){continue}
  $rel=$p.Substring($Mount.Length).TrimStart('/'); $f=Join-Path $Root ($rel.Replace('/','\') + '.uasset')
  if(-not (Test-Path -LiteralPath $f)){ $f2=Join-Path $Root ($rel.Replace('/','\') + '.umap'); if(Test-Path -LiteralPath $f2){$f=$f2}else{ $missing+=$p; $seen[$p]=0; continue } }
  $seen[$p]=(Get-Item -LiteralPath $f).Length
  $b=[IO.File]::ReadAllBytes($f); $t=[Text.Encoding]::ASCII.GetString($b)
  foreach($m in [regex]::Matches($t,[regex]::Escape($Mount)+'/[A-Za-z0-9_/\-\.]+')){ $v=$m.Value -replace '\..*$',''; if(-not $seen.ContainsKey($v)){ $q.Enqueue($v) } }
}
$tot=0; foreach($k in $seen.Keys){ $tot+=$seen[$k] }
"COUNT=$($seen.Count) MB=$([math]::Round($tot/1MB,1)) MISSING=$($missing.Count)"
$missing | % { "MISS $_" }
$seen.Keys | sort | % { "DEP $_ $($seen[$_])" }
