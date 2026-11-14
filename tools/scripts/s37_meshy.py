# Stage 37: Meshy text-to-3D for the yard animals (static poses). Key: environment variable MESHY_API_KEY (never printed).
# Usage: python -I s37_meshy.py balance | python -I s37_meshy.py gen <name> [<name> ...] | python -I s37_meshy.py all
import json, os, sys, time, urllib.request, urllib.error

KEY = os.environ.get('MESHY_API_KEY', '').strip() or os.environ.get('MESHY', '').strip()
if not KEY:
    sys.exit('MESHY_API_KEY is not set')
OUT = r'D:\asset\meshy\s37'
V1 = 'https://api.meshy.ai/openapi/v1/'
V2 = 'https://api.meshy.ai/openapi/v2/'
NEG = 'cartoon, toy, low quality, extra limbs, base, pedestal, text'
JOBS = {
    'cat_sit': 'a grey tabby stray cat sitting upright on its haunches, tail wrapped around the front paws, ears up, looking forward, realistic short fur, photorealistic, full body, single animal',
    'cat_loaf': 'a black and white stray cat lying in a loaf pose with paws tucked under the body, eyes half closed, realistic short fur, photorealistic, full body, single animal',
    'crow': 'a hooded crow standing perched with folded wings, grey body, black head wings and tail, strong black beak, realistic feathers, photorealistic, full body, single bird',
    'dog_lying': 'a shaggy brown mongrel guard dog lying on its belly with the head raised and ears up, wearing a worn leather collar, realistic fur, photorealistic, full body, single animal',
    'doghouse': 'an old weathered wooden dog kennel, grey planks, pitched roof covered with black tar paper, arched entrance hole, realistic, photorealistic game prop',
}

def call(method, url, body=None):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError('%s %s: HTTP %s %s' % (method, url.split('/openapi/')[-1], e.code, e.read().decode()[:300]))

def balance():
    return call('GET', V1 + 'balance').get('balance')

def wait(task):
    last = None
    while True:
        t = call('GET', V2 + 'text-to-3d/' + task)
        st = (t.get('status'), t.get('progress'))
        if st != last:
            print('   ', st, flush=True); last = st
        if t.get('status') in ('SUCCEEDED', 'FAILED', 'CANCELED', 'EXPIRED'):
            return t
        time.sleep(6)

def gen(name):
    d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(d, name + '.glb')):
        print(name, 'already there'); return True
    print(name, 'preview', flush=True)
    task = call('POST', V2 + 'text-to-3d', {'mode': 'preview', 'prompt': JOBS[name], 'negative_prompt': NEG, 'art_style': 'realistic',
                                            'should_remesh': True, 'topology': 'triangle', 'target_polycount': 12000})['result']
    t = wait(task)
    if t.get('status') != 'SUCCEEDED':
        print(name, 'preview failed', t.get('task_error')); return False
    print(name, 'refine', flush=True)
    task2 = call('POST', V2 + 'text-to-3d', {'mode': 'refine', 'preview_task_id': task, 'enable_pbr': True})['result']
    t = wait(task2)
    if t.get('status') != 'SUCCEEDED':
        print(name, 'refine failed', t.get('task_error')); return False
    json.dump({k: v for k, v in t.items() if 'url' not in k.lower()}, open(os.path.join(d, 'task_safe.json'), 'w'), indent=1)
    for kind, url in (t.get('model_urls') or {}).items():
        if kind in ('glb', 'fbx') and url:
            p = os.path.join(d, name + '.' + kind); urllib.request.urlretrieve(url, p); print('    saved', p, os.path.getsize(p))
    for i, tex in enumerate(t.get('texture_urls') or []):
        for kind, url in tex.items():
            p = os.path.join(d, '%s_%s.png' % (name, kind)); urllib.request.urlretrieve(url, p); print('    saved', p, os.path.getsize(p))
    if t.get('thumbnail_url'):
        urllib.request.urlretrieve(t['thumbnail_url'], os.path.join(d, 'thumb.png'))
    return True

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'balance':
        print('balance', balance())
    else:
        names = list(JOBS) if a[0] == 'all' else a[1:]
        print('balance before', balance(), flush=True)
        for n in names:
            try:
                ok = gen(n)
            except Exception as ex:
                ok = False; print(n, 'error', str(ex)[:300])
            print(n, 'OK' if ok else 'FAILED', flush=True)
        print('balance after', balance())
