# Stage 30b: Meshy retexture of the first-person arms (keeps the original UVs, so the rig and fingers stay as they are).
# Key: environment variable MESHY_API_KEY (never printed or written to logs).
#   setx MESHY_API_KEY "<your key>"   (new terminals / processes pick it up)
# Usage: python -I meshy_retexture_arms.py [model.fbx|glb] [outdir]
import base64, json, os, sys, time, urllib.request, urllib.error

KEY = os.environ.get('MESHY_API_KEY', '').strip()
if not KEY:
    sys.exit('MESHY_API_KEY is not set')
MODEL = sys.argv[1] if len(sys.argv) > 1 else r'D:\asset\meshy\fp_arms\SKM_MH_Male.fbx'
OUT = sys.argv[2] if len(sys.argv) > 2 else r'D:\asset\meshy\fp_arms'
os.makedirs(OUT, exist_ok=True)
API = 'https://api.meshy.ai/openapi/v1/'
STYLE = ('photorealistic adult male skin, light skin tone, visible knuckle wrinkles, short clean fingernails with pale lunula, '
         'subtle veins on the back of the hands, fine pores and small hairs on the forearms, slightly reddish knuckles; '
         'sleeves: dark olive knitted cotton sweater, worn, slightly pilled')
NEG = 'plastic, clay, cartoon, smooth doll skin, tattoos, gloves, blood'
if len(sys.argv) > 3:
    STYLE = sys.argv[3]

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{method} {path}: HTTP {e.code} {e.read().decode()[:300]}')

ext = os.path.splitext(MODEL)[1].lower().lstrip('.')
mime = {'glb': 'model/gltf-binary', 'fbx': 'application/octet-stream', 'obj': 'text/plain'}.get(ext, 'application/octet-stream')
data_uri = 'data:%s;base64,%s' % (mime, base64.b64encode(open(MODEL, 'rb').read()).decode())
body = {'model_url': data_uri, 'text_style_prompt': STYLE, 'enable_original_uv': True, 'enable_pbr': True}
endpoint = 'retexture'
try:
    task = call('POST', endpoint, body)['result']
except RuntimeError as e:
    print('retexture endpoint refused, trying text-to-texture:', str(e)[:200])
    endpoint = 'text-to-texture'
    task = call('POST', endpoint, {'model_url': data_uri, 'object_prompt': 'adult male human body, first person arms',
                                   'style_prompt': STYLE, 'negative_prompt': NEG, 'enable_original_uv': True,
                                   'enable_pbr': True, 'resolution': '4096', 'art_style': 'realistic'})['result']
print('task', endpoint, task, flush=True)
last = None
while True:
    t = call('GET', f'{endpoint}/{task}')
    st = (t.get('status'), t.get('progress'))
    if st != last:
        print(st, flush=True); last = st
    if t.get('status') in ('SUCCEEDED', 'FAILED', 'CANCELED', 'EXPIRED'):
        break
    time.sleep(8)
if t.get('status') != 'SUCCEEDED':
    sys.exit('task ended: %s %s' % (t.get('status'), t.get('task_error')))
safe = {k: v for k, v in t.items() if 'url' not in k.lower()}
json.dump(safe, open(os.path.join(OUT, 'retexture_task_safe.json'), 'w'), indent=1)
for i, tex in enumerate(t.get('texture_urls') or []):
    for kind, url in tex.items():
        p = os.path.join(OUT, f'arms_{kind}_{i}.png')
        urllib.request.urlretrieve(url, p); print('saved', p, os.path.getsize(p))
for kind, url in (t.get('model_urls') or {}).items():
    if kind in ('glb', 'fbx'):
        p = os.path.join(OUT, f'arms_retextured.{kind}')
        urllib.request.urlretrieve(url, p); print('saved', p, os.path.getsize(p))
print('done')
