# Stage 30b: run the Meshy retexture of the first-person arms with the key from the user's environment (never printed).
$k = [Environment]::GetEnvironmentVariable('MESHY_API_KEY','User')
if (-not $k) { $k = [Environment]::GetEnvironmentVariable('MESHY_API_KEY','Machine') }
if (-not $k) { 'MESHY_API_KEY is not set'; exit 2 }
if ($k -notmatch '^[\x21-\x7E]+$') { 'MESHY_API_KEY holds non-key text (placeholder?)'; exit 2 }
$env:MESHY_API_KEY = $k
python -I D:\dvor2007_work\scripts\meshy_retexture_arms.py D:\asset\meshy\fp_arms\arms_skin.glb D:\asset\meshy\fp_arms
