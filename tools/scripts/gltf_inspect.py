import json, struct
def load(p):
    if p.endswith('.glb'):
        b = open(p,'rb').read(); l = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20+l])
    return json.load(open(p))
for p in ['metal_door.glb','apartment_mailboxes.glb','radiator_gltf/scene.gltf','kitchen_cabinet_gltf/scene.gltf','gas_stove.glb','soviet_table.glb']:
    j = load(p); acc = j.get('accessors', [])
    def tris(m): return sum((acc[pr['indices']]['count'] if 'indices' in pr else acc[pr['attributes']['POSITION']]['count'])//3 for pr in m['primitives'])
    def bb(m):
        mn=[1e9]*3; mx=[-1e9]*3
        for pr in m['primitives']:
            a=acc[pr['attributes']['POSITION']]; mn=[min(x,y) for x,y in zip(mn,a.get('min',[0]*3))]; mx=[max(x,y) for x,y in zip(mx,a.get('max',[0]*3))]
        return [round(x,3) for x in mn+mx]
    print('==', p, 'nodes', len(j.get('nodes',[])), 'meshes', len(j.get('meshes',[])), 'mats', [m.get('name') for m in j.get('materials',[])], 'images', [i.get('uri', i.get('name')) for i in j.get('images',[])])
    for n in j.get('nodes', []):
        s = {k: [round(v,3) for v in n[k]] for k in ('translation','rotation','scale','matrix') if k in n}
        mi = n.get('mesh'); extra = ''
        if mi is not None: m = j['meshes'][mi]; extra = 'mesh=%s tris=%d bb=%s' % (m.get('name'), tris(m), bb(m))
        print('  node', n.get('name'), s, 'ch', n.get('children'), extra)
