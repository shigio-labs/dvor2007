# Stage 30c: MetaHuman male body -> first-person arms (bare hands + sweater sleeves) with baked skin maps.
# blender -b -P s30_mh_fp_arms_blender.py -- SKM_MH_BodyMale.fbx T_HandAdjustment_Region.png out_dir
#  * helper/corrective joints (driven by MetaHuman rig logic, which the game does not run) are merged into the main bones
#  * the skin is kept from just under the cuff to the fingertips, the sleeve is the inflated arm surface with folds and a rim
#  * skin maps baked into a dedicated 0..1 atlas: base colour (palms, knuckles, nails from the MetaHuman nail mask),
#    tangent normal (knuckle wrinkles, palmar creases, nail folds), masks (AO, nail, palm)
import bpy, bmesh, sys, os, math, time
import numpy as np
from mathutils import Vector, noise

a = sys.argv[sys.argv.index('--') + 1:]
SRC, REG, OUT = a[0], a[1], a[2]
os.makedirs(OUT, exist_ok=True)
RES = int(a[3]) if len(a) > 3 else 2048
T_CUFF = 1.93          # arm parameter: 0 shoulder, 1 elbow, 2 wrist (hand bone head)
SKIN_UNDER = 0.12      # bare skin kept this far under the cuff (forearm fractions)
t0 = time.time()
def log(*x): print('S30MH', '%.1fs' % (time.time() - t0), *x, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC, automatic_bone_orientation=False)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
body = next(o for o in sc.objects if o.type == 'MESH' and o.name.endswith('LOD0'))
for o in [o for o in sc.objects if o.type == 'MESH' and o is not body]:
    bpy.data.objects.remove(o, do_unlink=True)
B = arm.data.bones
AW = arm.matrix_world.copy()
def P(n): return AW @ B[n].head_local
log('scale arm', tuple(round(x, 4) for x in arm.matrix_world.to_scale()), 'body', tuple(round(x, 4) for x in body.matrix_world.to_scale()))

# ---------------------------------------------------------------- 1) merge helper joints into main bones
SIDES = ('l', 'r'); FING = ('index', 'middle', 'ring', 'pinky')
MAIN = set()
for s in SIDES:
    for n in ('clavicle', 'upperarm', 'lowerarm', 'lowerarm_twist_01', 'lowerarm_twist_02', 'hand'):
        MAIN.add('%s_%s' % (n, s))
    for f in FING:
        MAIN.add('%s_metacarpal_%s' % (f, s))
        for i in (1, 2, 3): MAIN.add('%s_0%d_%s' % (f, i, s))
    for i in (1, 2, 3): MAIN.add('thumb_0%d_%s' % (i, s))
TORSO = {'root', 'pelvis', 'spine_01', 'spine_02', 'spine_03', 'spine_04', 'spine_05', 'neck_01', 'neck_02', 'head'}
KEEP = {n for n in (MAIN | TORSO) if n in B}
ARMSET = {n for n in KEEP if n in MAIN and not n.startswith('clavicle')}
SLEEVESET = {n for n in KEEP if n in MAIN}

def main_anc(b):
    while b is not None and b.name not in KEEP: b = b.parent
    return b

def target(name):
    if name in KEEP: return [(name, 1.0)]
    b = B.get(name)
    if b is None: return []
    if name.startswith('wrist_'):
        s = name[-1]; return [('hand_' + s, 0.5), ('lowerarm_twist_01_' + s, 0.5)]
    split = False; c = b
    while c is not None and c.name not in KEEP:
        if '_half_' in c.name or 'correctiveRoot' in c.name or '_palmMid_' in c.name: split = True
        c = c.parent
    if c is None: return []
    if split:
        p = main_anc(c.parent)
        if p is not None: return [(c.name, 0.5), (p.name, 0.5)]
    return [(c.name, 1.0)]

me0 = body.data
tmap = {g.index: target(g.name) for g in body.vertex_groups}
newW = []
for v in me0.vertices:
    d = {}
    for g in v.groups:
        for (t, f) in tmap.get(g.group, []):
            d[t] = d.get(t, 0.0) + g.weight * f
    tot = sum(d.values())
    newW.append({k: w / tot for k, w in d.items() if w / tot > 0.002} if tot > 0 else {})
body.vertex_groups.clear()
gidx = {n: body.vertex_groups.new(name=n).index for n in sorted(KEEP)}
inv_g = {i: n for n, i in gidx.items()}
log('merged weights; kept bones', len(KEEP))

MW = body.matrix_world.copy(); MWi = MW.inverted(); N3 = MW.to_3x3().inverted().transposed()
def wpos(v): return MW @ v.co
def wnrm(v): return (N3 @ v.normal).normalized()

# per side frames
FR = {}
for s in SIDES:
    S, E, Wr = P('upperarm_' + s), P('lowerarm_' + s), P('hand_' + s)
    Fdir = P('middle_01_' + s) - P('hand_' + s); Across = P('index_01_' + s) - P('pinky_01_' + s)
    Nrm = Fdir.cross(Across).normalized()
    if (P('index_03_' + s) - P('index_01_' + s)).dot(Nrm) + (P('middle_03_' + s) - P('middle_01_' + s)).dot(Nrm) < 0: Nrm = -Nrm
    ax2 = (Wr - E).normalized(); ax1 = (E - S).normalized()
    x1 = (Across - Across.dot(ax2) * ax2).normalized()          # thumb side of the forearm: seam (theta=pi) ends up on the pinky side
    x2 = ax2.cross(x1)
    x1u = (x1 - x1.dot(ax1) * ax1).normalized(); x2u = ax1.cross(x1u)
    FR[s] = dict(S=S, E=E, W=Wr, ax1=ax1, ax2=ax2, x1=x1, x2=x2, x1u=x1u, x2u=x2u, L1=(E - S).length, L2=(Wr - E).length, palm=Nrm, dorsal=-Nrm)

def arm_t(p, s):
    f = FR[s]; u2 = (p - f['E']).dot(f['W'] - f['E']) / f['L2'] ** 2
    if u2 >= 0: return 1.0 + u2
    u1 = (p - f['S']).dot(f['E'] - f['S']) / f['L1'] ** 2
    return max(0.0, min(1.0, u1))

def theta_s(p, s, t):
    f = FR[s]
    if t <= 1.0:
        d = p - f['S']; th = math.atan2(d.dot(f['x2u']), d.dot(f['x1u'])); sm = -(1.0 - t) * f['L1']
    else:
        d = p - f['E']; th = math.atan2(d.dot(f['x2']), d.dot(f['x1'])); sm = (t - 1.0) * f['L2']
    return th, sm

def load_bm():
    bm = bmesh.new(); bm.from_mesh(me0)
    dl = bm.verts.layers.deform.verify()
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        dv = v[dl]; dv.clear()
        for n, w in newW[v.index].items(): dv[gidx[n]] = w
    return bm, dl

def vinfo(v, dl, armset):
    aw = 0.0; r = 0.0; l = 0.0
    for gi, w in v[dl].items():
        n = inv_g[gi]
        if n in armset: aw += w
        if n.endswith('_r'): r += w
        elif n.endswith('_l'): l += w
    return aw, ('r' if r >= l else 'l')

# ---------------------------------------------------------------- 2) skin: forearm end + hands
bm, dl = load_bm()
info = {v: vinfo(v, dl, ARMSET) for v in bm.verts}
tv = {v: arm_t(wpos(v), info[v][1]) for v in bm.verts}
drop = [f for f in bm.faces if sum(info[v][0] for v in f.verts) / len(f.verts) < 0.5 or max(tv[v] for v in f.verts) < T_CUFF - SKIN_UNDER]
bmesh.ops.delete(bm, geom=drop, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
me_skin = me0.copy(); me_skin.name = 'ArmsSkin'
bm.to_mesh(me_skin); bm.free()
skin = body.copy(); skin.data = me_skin; skin.name = 'ArmsSkin'; sc.collection.objects.link(skin)
log('skin faces', len(me_skin.polygons), 'verts', len(me_skin.vertices))

# ---------------------------------------------------------------- 3) sleeve: inflated arm surface, folds, cuff rim
bm, dl = load_bm()
info = {v: vinfo(v, dl, SLEEVESET) for v in bm.verts}
drop = [f for f in bm.faces if sum(info[v][0] for v in f.verts) / len(f.verts) < 0.5]
bmesh.ops.delete(bm, geom=drop, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
for s in SIDES:
    f = FR[s]
    side_of = lambda v: vinfo(v, dl, SLEEVESET)[1]
    faces = [fc for fc in bm.faces if side_of(fc.verts[0]) == s and 1.6 < sum(arm_t(wpos(v), s) for v in fc.verts) / len(fc.verts) < 2.15]
    geom = list({v for fc in faces for v in fc.verts}) + list({e for fc in faces for e in fc.edges}) + faces
    pco = MWi @ (f['E'] + (f['W'] - f['E']) * (T_CUFF - 1.0))
    pno = (MW.to_3x3().inverted() @ f['ax2']).normalized()
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=pco, plane_no=pno)
empty = [v for v in bm.verts if len(v[dl]) == 0]
for v in empty:
    nb = [e.other_vert(v) for e in v.link_edges if len(e.other_vert(v)[dl]) > 0]
    acc = {}
    for u in nb:
        for k, w in u[dl].items(): acc[k] = acc.get(k, 0.0) + w / len(nb)
    for k, w in acc.items(): v[dl][k] = w
log('bisect verts without weights', len(empty))
side = {v: vinfo(v, dl, SLEEVESET)[1] for v in bm.verts}
tv = {v: arm_t(wpos(v), side[v]) for v in bm.verts}
drop = [fc for fc in bm.faces if sum(tv[v] for v in fc.verts) / len(fc.verts) > T_CUFF]
bmesh.ops.delete(bm, geom=drop, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
def smooth(e0, e1, x):
    x = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return x * x * (3 - 2 * x)
off = {}; nrm = {}
for v in bm.verts:
    s = side[v]; p = wpos(v); t = tv[v]; n = wnrm(v)
    th, sm = theta_s(p, s, t)
    thick = 0.016 if t <= 1.0 else 0.0135 + (0.0062 - 0.0135) * smooth(1.0, T_CUFF, t)
    bunch = smooth(1.48, 1.78, t) * (1.0 - smooth(1.885, T_CUFF, t))
    fold = 0.0024 * bunch * math.sin(2 * math.pi * sm / 0.021 + 1.6 * math.sin(2 * th + 0.5) + 0.8 * math.sin(3 * th + 1.7))
    elbow = math.exp(-((t - 1.0) / 0.13) ** 2) * max(0.0, -math.cos(th - 0.4))
    fold += 0.0018 * elbow * math.sin(2 * math.pi * sm / 0.017 + 2.0 * math.sin(th))
    nz = 0.0017 * noise.noise(p * 13.0) + 0.0006 * noise.noise(p * 37.0)
    o = max(0.0035, thick + fold + nz)
    off[v] = o; nrm[v] = n
    v.co = MWi @ (p + n * o)
rim_src = [e for e in bm.edges if e.is_boundary and min(tv[e.verts[0]], tv[e.verts[1]]) > T_CUFF - 0.04]
ret = bmesh.ops.extrude_edge_only(bm, edges=rim_src)
newv = [g for g in ret['geom'] if isinstance(g, bmesh.types.BMVert)]
nset = set(newv); rim = set()
for nv in newv:
    src = next((e.other_vert(nv) for e in nv.link_edges if e.other_vert(nv) not in nset), None)
    if src is None: continue
    s = side[src]; p = wpos(src)
    nv.co = MWi @ (p - nrm[src] * (off[src] - 0.0016) - FR[s]['ax2'] * 0.0035)
    dv = nv[dl]; dv.clear()
    for k, w in src[dl].items(): dv[k] = w
    side[nv] = s; tv[nv] = tv[src]; rim.add(nv)
for fc in bm.faces: fc.smooth = True
# cylindrical UV in metres (V along the arm, U around it), seam on the pinky side
uvl = bm.loops.layers.uv.active
C = 0.27
for fc in bm.faces:
    us = []
    for lp in fc.loops:
        v = lp.vert; p = wpos(v); s = side[v]
        th, sm = theta_s(p, s, arm_t(p, s))
        us.append([th / (2 * math.pi) * C, sm + (0.005 if v in rim else 0.0)])
    if max(u[0] for u in us) - min(u[0] for u in us) > C * 0.5:
        for u in us:
            if u[0] < 0: u[0] += C
    for lp, u in zip(fc.loops, us): lp[uvl].uv = (u[0], u[1])
me_sl = me0.copy(); me_sl.name = 'ArmsSleeve'
bm.to_mesh(me_sl); bm.free()
sleeve = body.copy(); sleeve.data = me_sl; sleeve.name = 'ArmsSleeve'; sc.collection.objects.link(sleeve)
bpy.data.objects.remove(body, do_unlink=True)
log('sleeve faces', len(me_sl.polygons), 'rim verts', len(rim))
bpy.ops.object.select_all(action='DESELECT'); sleeve.select_set(True); bpy.context.view_layer.objects.active = sleeve
try:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
except Exception as ex:
    log('clear normals failed', ex)

# ---------------------------------------------------------------- 4) skin attributes for the procedural detail
me = me_skin
dlay = None
SV = me.vertices
vw = [{inv_g[g.group]: g.weight for g in v.groups if g.group in inv_g} for v in SV]
co = [MW @ v.co for v in SV]
reg_img = bpy.data.images.load(REG); reg_img.colorspace_settings.name = 'Non-Color'; reg_img.alpha_mode = 'CHANNEL_PACKED'   # UE export leaves alpha 0: keep RGB as data
rw, rh = reg_img.size
# Blender premultiplies byte images with alpha 0 on pixel access: read the raw RGBA (ffmpeg -f rawvideo) instead.
# Rows are flipped so that row 0 is the bottom, like Blender UV space.
regpx = (np.fromfile(REG[:-4] + '.rgba', np.uint8).reshape(rh, rw, 4)[::-1].astype(np.float32) / 255.0)
log('region px max R %.2f G %.2f' % (regpx[..., 0].max(), regpx[..., 1].max()))
uvb = me.uv_layers['DiffuseUV'] if 'DiffuseUV' in me.uv_layers else me.uv_layers[0]
vuv = [None] * len(SV)
for lp in me.loops:
    if vuv[lp.vertex_index] is None: vuv[lp.vertex_index] = uvb.data[lp.index].uv.copy()
def nail_at(i):
    u = vuv[i]
    if u is None: return 0.0
    x = min(rw - 1, max(0, int((u.x % 1.0) * rw))); y = min(rh - 1, max(0, int((u.y % 1.0) * rh)))   # body UVs live in UDIM 1002
    return float(regpx[y, x, 1])
chains = {}
for s in SIDES:
    for fn in FING + ('thumb',):
        if fn == 'thumb': names = ['thumb_01_' + s, 'thumb_02_' + s, 'thumb_03_' + s]; joints = [(1, 0.6), (2, 1.0)]
        else: names = [fn + '_metacarpal_' + s, fn + '_01_' + s, fn + '_02_' + s, fn + '_03_' + s]; joints = [(1, 0.55), (2, 1.0), (3, 0.6)]
        pts = [P(n) for n in names]
        d3 = (pts[-1] - pts[-2]).normalized(); last = names[-1]
        ext = max([(co[i] - pts[-1]).dot(d3) for i in range(len(SV)) if vw[i].get(last, 0) > 0.5] or [0.02])
        pts.append(pts[-1] + d3 * ext)
        # dorsal direction: from the palm normal for fingers, from the nail itself for the thumb
        dors = FR[s]['dorsal']
        if fn == 'thumb':
            idx = [i for i in range(len(SV)) if vw[i].get(last, 0) > 0.5 and nail_at(i) > 0.5]
            if idx:
                c = sum((co[i] for i in idx), Vector()) / len(idx)
                q = pts[-2] + d3 * (c - pts[-2]).dot(d3)
                dors = (c - q).normalized()
        L = [0.0]
        for k in range(1, len(pts)): L.append(L[-1] + (pts[k] - pts[k - 1]).length)
        chains[(s, fn)] = dict(names=names, pts=pts, L=L, joints=joints, dors=dors, start=1 if fn != 'thumb' else 0)
def finger_of(i):
    best = None; bw = 0.15
    for (s, fn), ch in chains.items():
        w = sum(vw[i].get(n, 0) for n in ch['names'])
        if w > bw: best, bw = (s, fn), w
    return best
A_ws = np.full(len(SV), 9.0, np.float32); A_wl = np.zeros(len(SV), np.float32); A_wm = np.zeros(len(SV), np.float32)
A_pm = np.zeros(len(SV), np.float32); A_fsn = np.zeros(len(SV), np.float32)
for i, p in enumerate(co):
    key = finger_of(i)
    if key is None: continue
    ch = chains[key]; pts = ch['pts']; L = ch['L']
    best = None
    for k in range(len(pts) - 1):
        a0, a1 = pts[k], pts[k + 1]; d = a1 - a0; u = max(0.0, min(1.0, (p - a0).dot(d) / d.length_squared))
        q = a0 + d * u; dist = (p - q).length
        if best is None or dist < best[0]: best = (dist, k, u, q, d.normalized())
    dist, k, u, q, ax = best
    arc = L[k] + u * (L[k + 1] - L[k])
    jd = sorted(((arc - L[j]) * 100.0, st) for j, st in ch['joints'])
    jd.sort(key=lambda x: abs(x[0]))
    ws, st = jd[0]
    dors = ch['dors'] - ch['dors'].dot(ax) * ax
    if dors.length < 1e-6: continue
    dors.normalize(); lat = ax.cross(dors)
    r = p - q
    fd = r.normalized().dot(dors) if r.length > 1e-6 else 0.0
    wl = r.dot(lat) * 100.0
    A_ws[i] = ws; A_wl[i] = wl
    A_wm[i] = st * smooth(0.2, 0.7, fd) * math.exp(-(ws / 0.55) ** 2) * math.exp(-(wl / 0.75) ** 2)
    A_pm[i] = (1.0 if st >= 0.9 else 0.7) * smooth(-0.3, -0.75, fd) * math.exp(-(ws / 0.35) ** 2) * (0.0 if st < 0.58 else 1.0)
    s0 = L[ch['start']]
    A_fsn[i] = max(0.0, (arc - s0) / max(1e-4, L[-1] - s0))
# palm creases (heart, head, life) as polylines in a palm frame: f 0 wrist -> 1 middle MCP, t -1 pinky MCP -> +1 index MCP
LINES = [[(0.78, -1.15), (0.80, -0.50), (0.84, 0.00), (0.92, 0.35)],
         [(0.78, 1.05), (0.70, 0.40), (0.64, -0.20), (0.58, -0.70)],
         [(0.78, 1.05), (0.62, 0.78), (0.42, 0.60), (0.22, 0.48), (0.05, 0.40)]]
PF = {}
for s in SIDES:
    W0 = P('hand_' + s); Fv = P('middle_01_' + s) - W0; flen = Fv.length; Fd = Fv / flen
    Tv = P('index_01_' + s) - P('pinky_01_' + s); Tv = Tv - Tv.dot(Fd) * Fd; halfw = Tv.length * 0.5; Td = Tv.normalized()
    Mc = (P('index_01_' + s) + P('pinky_01_' + s)) * 0.5
    PF[s] = (W0, Fd, Td, flen, halfw, (Mc - W0).dot(Td))
A_sd = [np.full(len(SV), 9.0, np.float32) for _ in LINES]; A_sm = [np.zeros(len(SV), np.float32) for _ in LINES]
for i, p in enumerate(co):
    sR = sum(w for n, w in vw[i].items() if n.endswith('_r')); sL = sum(w for n, w in vw[i].items() if n.endswith('_l'))
    s = 'r' if sR >= sL else 'l'
    W0, Fd, Td, flen, halfw, tc = PF[s]
    f = (p - W0).dot(Fd) / flen; t = ((p - W0).dot(Td) - tc) / halfw
    u = vuv[i]
    palmar = float(regpx[min(rh - 1, max(0, int((u.y % 1.0) * rh))), min(rw - 1, max(0, int((u.x % 1.0) * rw))), 0]) if u is not None else 0.0
    if palmar < 0.05 or f < -0.05 or f > 1.0: continue
    q = np.array([f * flen * 100.0, t * halfw * 100.0])          # cm
    for k, L2 in enumerate(LINES):
        pts2 = [np.array([a_ * flen * 100.0, b_ * halfw * 100.0]) for a_, b_ in L2]
        seglen = [np.linalg.norm(pts2[j + 1] - pts2[j]) for j in range(len(pts2) - 1)]; tot = sum(seglen)
        best = None; acc = 0.0
        for j in range(len(pts2) - 1):
            a0 = pts2[j]; d = pts2[j + 1] - a0; uu = float(np.clip((q - a0).dot(d) / d.dot(d), 0, 1))
            cpt = a0 + d * uu; dist = float(np.linalg.norm(q - cpt))
            sg = 1.0 if (d[0] * (q - cpt)[1] - d[1] * (q - cpt)[0]) >= 0 else -1.0
            if best is None or dist < best[0]: best = (dist, sg, (acc + uu * seglen[j]) / tot)
            acc += seglen[j]
        dist, sg, along = best
        if dist < 1.2:
            A_sd[k][i] = sg * dist
            A_sm[k][i] = palmar * (math.sin(math.pi * min(1.0, max(0.0, along))) ** 0.6) * (0.75 if k == 0 else 1.0)
for name, arr in [('sd%d' % k, A_sd[k]) for k in range(3)] + [('sm%d' % k, A_sm[k]) for k in range(3)] + [('ws', A_ws), ('wl', A_wl), ('wm', A_wm), ('pm', A_pm), ('fsn', A_fsn)]:
    at = me.attributes.new(name, 'FLOAT', 'POINT'); at.data.foreach_set('value', arr)
log('attributes: wrinkle verts', int((A_wm > 0.05).sum()), 'crease verts', int((A_pm > 0.05).sum()), 'palm line verts', [int((m > 0.05).sum()) for m in A_sm])

# ---------------------------------------------------------------- 5) dedicated UV atlas for the skin
uvfp = me.uv_layers.new(name='UV_FP')
for i, d in enumerate(uvb.data): uvfp.data[i].uv = d.uv
me.uv_layers.active = uvfp
bpy.ops.object.select_all(action='DESELECT'); skin.select_set(True); bpy.context.view_layer.objects.active = skin
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
sc.tool_settings.use_uv_select_sync = True
bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
bpy.ops.object.mode_set(mode='OBJECT')
for u in me.uv_layers: u.active_render = (u.name == 'UV_FP')
me.uv_layers.active = me.uv_layers['UV_FP']

# ---------------------------------------------------------------- 6) bakes (Cycles, CPU)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.render.bake.margin = 10; sc.render.bake.target = 'IMAGE_TEXTURES'; sc.render.bake.use_selected_to_active = False
sc.world = bpy.data.worlds.new('W'); sc.world.light_settings.distance = 0.035
mat = bpy.data.materials.new('M_ArmsSkin'); mat.use_nodes = True
me.materials.clear(); me.materials.append(mat)
NT = mat.node_tree
def img(name):
    im = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=False); im.generated_color = (0, 0, 0, 0); im.colorspace_settings.name = 'Non-Color'; return im
def reset():
    NT.nodes.clear(); o = NT.nodes.new('ShaderNodeOutputMaterial'); return o
def attr(name):
    n = NT.nodes.new('ShaderNodeAttribute'); n.attribute_type = 'GEOMETRY'; n.attribute_name = name; return n.outputs['Fac']
def reg():
    uv = NT.nodes.new('ShaderNodeUVMap'); uv.uv_map = uvb.name
    t = NT.nodes.new('ShaderNodeTexImage'); t.image = reg_img; t.interpolation = 'Cubic'
    NT.links.new(uv.outputs['UV'], t.inputs['Vector'])
    sp = NT.nodes.new('ShaderNodeSeparateColor'); NT.links.new(t.outputs['Color'], sp.inputs['Color']); return sp
def math_n(op, x, y=None, v1=None):
    n = NT.nodes.new('ShaderNodeMath'); n.operation = op
    if isinstance(x, float): n.inputs[0].default_value = x
    else: NT.links.new(x, n.inputs[0])
    if y is not None:
        if isinstance(y, float): n.inputs[1].default_value = y
        else: NT.links.new(y, n.inputs[1])
    return n.outputs[0]
def bake(kind, im, samples):
    tn = NT.nodes.new('ShaderNodeTexImage'); tn.image = im; NT.nodes.active = tn
    sc.cycles.samples = samples
    bpy.ops.object.select_all(action='DESELECT'); skin.select_set(True); bpy.context.view_layer.objects.active = skin
    bpy.ops.object.bake(type=kind)
    arr = np.empty(RES * RES * 4, np.float32); im.pixels.foreach_get(arr); return arr.reshape(RES, RES, 4)
def emit(r, g, b):
    o = NT.nodes['Material Output']; cc = NT.nodes.new('ShaderNodeCombineColor')
    for k, x in enumerate((r, g, b)): NT.links.new(x, cc.inputs[k])
    em = NT.nodes.new('ShaderNodeEmission'); NT.links.new(cc.outputs[0], em.inputs['Color'])
    NT.links.new(em.outputs[0], o.inputs['Surface'])
def noise_tex(scale, detail):
    g = NT.nodes.new('ShaderNodeNewGeometry'); n = NT.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    NT.links.new(g.outputs['Position'], n.inputs['Vector']); return n.outputs['Fac']
# masks 1: palm, nail, knuckle redness
reset(); sp = reg(); emit(sp.outputs[0], sp.outputs[1], attr('wm'))
M1 = bake('EMIT', img('M1'), 4); log('bake M1')
reset(); emit(noise_tex(55.0, 3.0), noise_tex(260.0, 2.0), attr('fsn'))
M2 = bake('EMIT', img('M2'), 4); log('bake M2')
reset(); bsdf = NT.nodes.new('ShaderNodeBsdfDiffuse'); NT.links.new(bsdf.outputs[0], NT.nodes['Material Output'].inputs['Surface'])
AO = bake('AO', img('AO'), 48); log('bake AO')
# normal: dorsal knuckle wrinkles, palmar creases, nail folds
o = reset(); sp = reg()
ws, wl, wm, pm = attr('ws'), attr('wl'), attr('wm'), attr('pm')
nz = noise_tex(900.0, 2.0)
arcs = math_n('ADD', ws, math_n('MULTIPLY', math_n('MULTIPLY', wl, wl), 0.22))
ph = math_n('ADD', math_n('MULTIPLY', arcs, 2 * math.pi / 0.16), math_n('MULTIPLY', nz, 2.2))
lines = math_n('ADD', math_n('MULTIPLY', math_n('SINE', ph), 0.5), 0.5)
dors = math_n('MULTIPLY', wm, lines)
g0 = math_n('EXPONENT', math_n('MULTIPLY', math_n('MULTIPLY', ws, ws), -1.0 / 0.05 ** 2))
d13 = math_n('SUBTRACT', ws, 0.13)
g1 = math_n('EXPONENT', math_n('MULTIPLY', math_n('MULTIPLY', d13, d13), -1.0 / 0.04 ** 2))
pal = math_n('MULTIPLY', pm, math_n('ADD', g0, math_n('MULTIPLY', g1, 0.6)))
nail = sp.outputs[1]
fold = math_n('MULTIPLY', math_n('MULTIPLY', nail, math_n('SUBTRACT', 1.0, nail)), 4.0)
grv = None
for k in range(3):
    sdk = attr('sd%d' % k); gk = math_n('MULTIPLY', attr('sm%d' % k), math_n('EXPONENT', math_n('MULTIPLY', math_n('MULTIPLY', sdk, sdk), -1.0 / 0.06 ** 2)))
    grv = gk if grv is None else math_n('ADD', grv, gk)
h = math_n('SUBTRACT', math_n('ADD', dors, math_n('MULTIPLY', nail, 0.25)), math_n('ADD', math_n('ADD', math_n('MULTIPLY', pal, 1.2), math_n('MULTIPLY', fold, 0.8)), math_n('MULTIPLY', grv, 1.3)))
cav = math_n('MINIMUM', math_n('ADD', math_n('ADD', math_n('MULTIPLY', wm, math_n('SUBTRACT', 1.0, lines)), pal), math_n('ADD', grv, fold)), 1.0)
emc = NT.nodes.new('ShaderNodeEmission'); NT.links.new(cav, emc.inputs['Color']); NT.links.new(emc.outputs[0], o.inputs['Surface'])
CAV = bake('EMIT', img('CAV'), 4); log('bake cavity max %.2f' % CAV[..., 0].max())
bump = NT.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 1.0; bump.inputs['Distance'].default_value = float(a[4]) if len(a) > 4 else 0.00035
NT.links.new(h, bump.inputs['Height'])
pb = NT.nodes.new('ShaderNodeBsdfPrincipled'); NT.links.new(bump.outputs['Normal'], pb.inputs['Normal']); NT.links.new(pb.outputs[0], o.inputs['Surface'])
sc.render.bake.normal_space = 'TANGENT'; sc.render.bake.normal_r = 'POS_X'; sc.render.bake.normal_g = 'NEG_Y'; sc.render.bake.normal_b = 'POS_Z'
NM = bake('NORMAL', img('NM'), 4); log('bake normal')

# ---------------------------------------------------------------- 7) compose textures
cov = M2[..., 2] > 0.001
log('M1 max palm %.2f nail %.2f knk %.2f' % (M1[..., 0].max(), M1[..., 1].max(), M1[..., 2].max()))
palm, nailm, knk = M1[..., 0], M1[..., 1], M1[..., 2]
nlo, nhi, fsn = M2[..., 0], M2[..., 1], M2[..., 2]
ao = AO[..., 0]
def lin(c): c = np.asarray(c, np.float32); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
dorsal_c, palm_c, red_c = lin([0.80, 0.615, 0.515]), lin([0.85, 0.66, 0.56]), lin([0.79, 0.50, 0.44])
nail_c, nailtip_c = lin([0.84, 0.64, 0.60]), lin([0.90, 0.83, 0.76])
tip = np.clip((fsn - 0.80) / 0.17, 0, 1); tip = tip * tip * (3 - 2 * tip)
lerp = lambda x, y, t: x + (y - x) * t[..., None]
base = lerp(np.broadcast_to(dorsal_c, M1.shape[:2] + (3,)), np.broadcast_to(palm_c, M1.shape[:2] + (3,)), palm)
redm = np.clip(0.75 * knk + 0.55 * tip * (1 - nailm), 0, 1) * 0.65
base = lerp(base, np.broadcast_to(red_c, base.shape), redm)
m1 = (nlo - 0.5) * 2; m2 = (nhi - 0.5) * 2
base = base * (1 + np.stack([0.055 * m1 + 0.02 * m2, 0.04 * m1 + 0.025 * m2, 0.03 * m1 + 0.025 * m2], -1))
ntip = np.clip((fsn - 0.975) / 0.02, 0, 1)
nailcol = lerp(np.broadcast_to(nail_c, base.shape), np.broadcast_to(nailtip_c, base.shape), ntip)
base = lerp(base, nailcol, nailm)
cavm = CAV[..., 0]
base = base * (0.65 + 0.35 * ao)[..., None] * (1.0 - 0.22 * cavm)[..., None]
def save(name, rgb, alpha=None):
    out = np.ones((RES, RES, 4), np.float32); out[..., :3] = rgb
    if alpha is not None: out[..., 3] = alpha
    im = bpy.data.images.new(name, RES, RES, alpha=True); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.clip(out, 0, 1).ravel()); im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save()
    return im
save('T_ArmsMH_BC', srgb(base))
save('T_ArmsMH_M', np.stack([ao, nailm, palm], -1), cavm)
save('T_ArmsMH_N', NM[..., :3])
nv = NM[..., :3] * 2 - 1
dev = np.degrees(np.arccos(np.clip(nv[..., 2], -1, 1)))
log('coverage %.2f' % cov.mean(), 'nail texels', int((nailm > 0.5).sum()), 'normal dev mean %.1f p99 %.1f in-wrinkle %.1f' % (
    dev[cov].mean(), np.percentile(dev[cov], 99), dev[cov & (knk > 0.4)].mean() if (cov & (knk > 0.4)).any() else -1))

# ---------------------------------------------------------------- 8) knit texture for the sleeve (tileable, 8 x 10 stitches)
def knit(res=512, cols=8, rows=10):
    y, x = np.mgrid[0:res, 0:res].astype(np.float32)
    cw, chh = res / cols, res / rows
    H = np.zeros((res, res), np.float32)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            cx = (np.floor(x / cw) + di + 0.5) * cw; cy = (np.floor(y / chh) + dj + 0.5) * chh
            for sg in (-1, 1):
                lx = x - (cx + sg * 0.24 * cw); ly = y - (cy - 0.12 * chh)
                ang = math.radians(26) * sg
                rx = lx * math.cos(ang) + ly * math.sin(ang); ry = -lx * math.sin(ang) + ly * math.cos(ang)
                d = (rx / (0.21 * cw)) ** 2 + (ry / (0.66 * chh)) ** 2
                H = np.maximum(H, np.sqrt(np.clip(1 - d, 0, 1)))
    rng = np.random.default_rng(7)
    fib = rng.standard_normal((res, res)).astype(np.float32)
    for _ in range(2): fib = (fib + np.roll(fib, 1, 0) + np.roll(fib, -1, 0) + np.roll(fib, 1, 1) + np.roll(fib, -1, 1)) / 5
    Hn = H + 0.06 * fib / (np.abs(fib).max() + 1e-6)
    gx = (np.roll(Hn, -1, 1) - np.roll(Hn, 1, 1)) * 0.5; gy = (np.roll(Hn, -1, 0) - np.roll(Hn, 1, 0)) * 0.5
    k = 9.0
    n = np.stack([-gx * k, gy * k, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5, H
kn, kh = knit()
for name, arr in (('T_Knit_N', kn), ('T_Knit_H', np.stack([kh, kh, kh], -1))):
    im = bpy.data.images.new(name, 512, 512, alpha=True); im.colorspace_settings.name = 'Non-Color'
    o4 = np.ones((512, 512, 4), np.float32); o4[..., :3] = arr; im.pixels.foreach_set(o4.ravel())
    im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save()
log('knit saved')

# ---------------------------------------------------------------- 9) preview render (Cycles, right hand, baked maps)
if '--nopreview' not in a:
    pm = bpy.data.materials.new('Preview'); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); pb = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = bpy.data.images.load(os.path.join(OUT, 'T_ArmsMH_BC.png')); tb.image.colorspace_settings.name = 'sRGB'
    tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(OUT, 'T_ArmsMH_N.png')); tn.image.colorspace_settings.name = 'Non-Color'
    flip = nt.nodes.new('ShaderNodeSeparateColor'); comb = nt.nodes.new('ShaderNodeCombineColor'); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(tn.outputs['Color'], flip.inputs[0]); nt.links.new(flip.outputs[0], comb.inputs[0]); nt.links.new(flip.outputs[1], inv.inputs[1]); nt.links.new(inv.outputs[0], comb.inputs[1]); nt.links.new(flip.outputs[2], comb.inputs[2])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(comb.outputs[0], nm.inputs['Color'])
    nt.links.new(tb.outputs['Color'], pb.inputs['Base Color']); nt.links.new(nm.outputs['Normal'], pb.inputs['Normal'])
    pb.inputs['Roughness'].default_value = 0.5; pb.inputs['Subsurface Weight'].default_value = 0.25; pb.inputs['Subsurface Radius'].default_value = (0.012, 0.004, 0.002)
    nt.links.new(pb.outputs[0], o.inputs['Surface'])
    me.materials.clear(); me.materials.append(pm)
    sm = bpy.data.materials.new('SleevePrev'); sm.diffuse_color = (0.02, 0.022, 0.026, 1); me_sl.materials.clear(); me_sl.materials.append(sm)
    hand = P('hand_r'); mid = P('middle_02_r'); c = (hand + mid) * 0.5
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.lens = 50
    for k, (dirv, nm_) in enumerate(((FR['r']['dorsal'] * 0.30 + FR['r']['x1'] * 0.05, 'prev_dorsal'), (FR['r']['palm'] * 0.30 + FR['r']['x1'] * 0.08, 'prev_palm'))):
        cam.location = c + dirv
        cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
        L = bpy.data.objects.new('L%d' % k, bpy.data.lights.new('L%d' % k, 'AREA')); L.data.energy = 9; L.data.size = 0.3
        L.location = c + dirv * 1.3 + Vector((0, 0, 0.25)); L.rotation_euler = (c - L.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)
        sc.world.color = (0.09, 0.09, 0.1)
        sc.render.resolution_x = sc.render.resolution_y = 640; sc.cycles.samples = 48
        sc.render.filepath = os.path.join(OUT, nm_ + '.png'); bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(L, do_unlink=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    me.materials.clear(); me.materials.append(mat)
    me_sl.materials.clear()
    log('preview rendered')

# ---------------------------------------------------------------- 10) finalize: UV0, materials, prune bones, export
for u in list(me.uv_layers):
    if u.name != 'UV_FP': me.uv_layers.remove(u)
me.uv_layers['UV_FP'].name = 'UVMap'
for u in list(me_sl.uv_layers)[1:]: me_sl.uv_layers.remove(u)
for nme in ('ws', 'wl', 'wm', 'pm', 'fsn', 'sd0', 'sd1', 'sd2', 'sm0', 'sm1', 'sm2'):
    if nme in me.attributes: me.attributes.remove(me.attributes[nme])
msl = bpy.data.materials.new('M_ArmsSleeve'); me_sl.materials.clear(); me_sl.materials.append(msl)
me.materials.clear(); me.materials.append(bpy.data.materials.get('M_ArmsSkin'))
bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
for b in [b for b in eb if b.name not in KEEP]: eb.remove(b)
bpy.ops.object.mode_set(mode='OBJECT')
log('bones after prune', len(arm.data.bones))
bpy.ops.object.select_all(action='DESELECT')
for o in (arm, skin, sleeve): o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'SKM_MH_ArmsFP.fbx'), use_selection=True, object_types={'ARMATURE', 'MESH'},
                         add_leaf_bones=False, bake_anim=False, armature_nodetype='NULL', primary_bone_axis='Y', secondary_bone_axis='X',
                         apply_unit_scale=True, global_scale=1.0, mesh_smooth_type='FACE')
log('exported', os.path.join(OUT, 'SKM_MH_ArmsFP.fbx'))
