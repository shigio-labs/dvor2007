# Stage 37c (Blender 4.2, background): the two shop fronts of the yard, own models.
#   S37C_PharmacyFront - a skin for the pharmacy's street wall with real window and door reveals: plaster above a granite
#       plinth, a green fascia with a lit sign, a blade cross, framed windows with closed blinds, a glazed door with a
#       push bar, a porch with a mat and a handrail, a canopy on tie rods with a lamp, down pipes, an air conditioner.
#   S37C_ShopFront - cladding for «Сиксеновочка»: granite below, light cassettes above, a lit fascia with the name,
#       a dark portal and a canopy with downlights over the sliding doors, a framed shop window with a sill and a strip of
#       stickers, an hours plate, a house number, down pipes, a door mat.
# Both face +X (the street) and run along Y; sizes in centimetres, the pivot on the ground at the wall line.
# Material slots are names only (the editor script assigns the materials); atlas rectangles come from atlas.json.
# Usage: blender -b -P s37c_blender_facade.py -- <out_dir>
import bpy, bmesh, sys, math, os, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]
os.makedirs(OUT, exist_ok=True)
ATLAS = json.load(open('D:/dvor2007_work/gen/s37c_facade/tex/atlas.json'))
AS = float(ATLAS['size'])
CM = 0.01

class Build:
    def __init__(self, name):
        self.name = name; self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap'); self.mats = []
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def face(self, pts, hint, mat, uvs=None):
        # the engine's importer mirrors Y (Blender is right-handed): the model is built mirrored so that it lands as designed
        pts = [(p[0], -p[1], p[2]) for p in pts]; hint = (hint[0], -hint[1], hint[2])
        vs = [self.bm.verts.new((p[0] * CM, p[1] * CM, p[2] * CM)) for p in pts]
        n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
        if n.dot(Vector(hint)) < 0:
            vs = vs[::-1]; pts = pts[::-1]
            if uvs: uvs = uvs[::-1]
        f = self.bm.faces.new(vs); f.material_index = self.mi(mat)
        for i, loop in enumerate(f.loops):
            if uvs: loop[self.uv].uv = uvs[i]
            else:
                p = pts[i]; h = [abs(c) for c in hint]
                loop[self.uv].uv = ((p[1] if h[0] >= max(h[1], h[2]) else p[0]) * CM, (p[2] if h[2] < max(h[0], h[1]) else p[1]) * CM)
        return f
    def box(self, lo, hi, mat, top=None, bottom=None, sides=None, skip=''):
        x0, y0, z0 = lo; x1, y1, z1 = hi
        if 'f' not in skip: self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), mat)
        if 'b' not in skip: self.face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0), sides or mat)
        if 'l' not in skip: self.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), sides or mat)
        if 'r' not in skip: self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), sides or mat)
        if 't' not in skip: self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), top or sides or mat)
        if 'd' not in skip: self.face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), bottom or sides or mat)
    def skin(self, x0, x1, y0, y1, z0, z1, holes, mat, reveal):
        """A wall sheet x0..x1 thick with rectangular holes (y0, y1, z0, z1): the front, the reveals, the outer edges."""
        hs = [(max(a, y0), min(b, y1), max(c, z0), min(d, z1)) for a, b, c, d in holes]
        hs = [h for h in hs if h[0] < h[1] and h[2] < h[3]]
        ys = sorted(set([y0, y1] + [v for h in hs for v in h[:2]])); zs = sorted(set([z0, z1] + [v for h in hs for v in h[2:]]))
        for i in range(len(ys) - 1):
            for j in range(len(zs) - 1):
                cy, cz = (ys[i] + ys[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
                if any(h[0] < cy < h[1] and h[2] < cz < h[3] for h in hs): continue
                self.face([(x1, ys[i], zs[j]), (x1, ys[i + 1], zs[j]), (x1, ys[i + 1], zs[j + 1]), (x1, ys[i], zs[j + 1])], (1, 0, 0), mat)
        # the reveals of a hole - only where the hole really ends inside this sheet (a door hole that runs through the
        # bottom edge has no sill: a face there would hang across the open doorway)
        for a, b, c, d in hs:
            if c > z0: self.face([(x0, a, c), (x1, a, c), (x1, b, c), (x0, b, c)], (0, 0, 1), reveal)
            if d < z1: self.face([(x0, a, d), (x1, a, d), (x1, b, d), (x0, b, d)], (0, 0, -1), reveal)
            if a > y0: self.face([(x0, a, c), (x1, a, c), (x1, a, d), (x0, a, d)], (0, 1, 0), reveal)
            if b < y1: self.face([(x0, b, c), (x1, b, c), (x1, b, d), (x0, b, d)], (0, -1, 0), reveal)
        # the outer edges of the sheet, left open where a hole cuts through them
        def spans(lo, hi, cuts):
            out = []; cur = lo
            for s_, e_ in sorted(cuts):
                if s_ > cur: out.append((cur, min(s_, hi)))
                cur = max(cur, e_)
            if cur < hi: out.append((cur, hi))
            return [(p, q) for p, q in out if q - p > 0.01]
        for p, q in spans(y0, y1, [(h[0], h[1]) for h in hs if h[3] >= z1]):
            self.face([(x0, p, z1), (x1, p, z1), (x1, q, z1), (x0, q, z1)], (0, 0, 1), reveal)
        for p, q in spans(z0, z1, [(h[2], h[3]) for h in hs if h[0] <= y0]):
            self.face([(x0, y0, p), (x1, y0, p), (x1, y0, q), (x0, y0, q)], (0, -1, 0), reveal)
        for p, q in spans(z0, z1, [(h[2], h[3]) for h in hs if h[1] >= y1]):
            self.face([(x0, y1, p), (x1, y1, p), (x1, y1, q), (x0, y1, q)], (0, 1, 0), reveal)
    def frame(self, x0, x1, y0, y1, z0, z1, w, mat, mull=(), trans=(), wm=None):
        """A window frame inside the opening: four bars w wide, optional mullions (y) and transoms (z)."""
        wm = wm or w
        self.box((x0, y0, z0), (x1, y0 + w, z1), mat); self.box((x0, y1 - w, z0), (x1, y1, z1), mat)
        self.box((x0, y0 + w, z0), (x1, y1 - w, z0 + w), mat); self.box((x0, y0 + w, z1 - w), (x1, y1 - w, z1), mat)
        for m in mull: self.box((x0, m - wm / 2, z0 + w), (x1, m + wm / 2, z1 - w), mat)
        for t in trans: self.box((x0, y0 + w, t - wm / 2), (x1, y1 - w, t + wm / 2), mat)
    def atlas(self, key, x, y0, y1, z0, z1, mat, urange=None, face='x'):
        """A picture from the sign sheet on a plane: face 'x' looks at +X (y0 is the viewer's RIGHT), 'py' looks at +Y, 'ny' at -Y."""
        rx, ry, rw, rh = ATLAS['rects'][key]
        u0, u1 = (rx / AS, (rx + rw) / AS) if urange is None else (rx / AS + urange[0] * rw / AS, rx / AS + urange[1] * rw / AS)
        v0, v1 = 1.0 - ry / AS, 1.0 - (ry + rh) / AS            # top and bottom in Blender's upward v
        if face == 'x':
            # seen from +X the viewer's left is the larger y
            self.face([(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)], (1, 0, 0), mat, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        elif face == 'py':     # plane y = x (the argument), spans x in y0..y1; seen from +Y the left is the smaller x
            self.face([(y0, x, z0), (y1, x, z0), (y1, x, z1), (y0, x, z1)], (0, 1, 0), mat, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        else:                  # seen from -Y the left is the larger x
            self.face([(y1, x, z0), (y0, x, z0), (y0, x, z1), (y1, x, z1)], (0, -1, 0), mat, [(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
    def tiled(self, x, y0, y1, z0, z1, mat, tile_y, tile_z=None):
        """A plane looking at +X with a texture that repeats every tile_y cm sideways."""
        tile_z = tile_z or (z1 - z0)
        self.face([(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)], (1, 0, 0), mat,
                  [(0, 0), ((y1 - y0) / tile_y, 0), ((y1 - y0) / tile_y, (z1 - z0) / tile_z), (0, (z1 - z0) / tile_z)])
    def cyl(self, p0, p1, r, mat, seg=12, caps=True):
        a = Vector(p0); b = Vector(p1); d = (b - a).normalized()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(up).normalized(); v = d.cross(u).normalized()
        ring0 = [a + (u * math.cos(2 * math.pi * i / seg) + v * math.sin(2 * math.pi * i / seg)) * r for i in range(seg)]
        ring1 = [p + (b - a) for p in ring0]
        for i in range(seg):
            j = (i + 1) % seg
            mid = (ring0[i] + ring0[j]) / 2 - a
            f = self.face([tuple(ring0[i]), tuple(ring0[j]), tuple(ring1[j]), tuple(ring1[i])], tuple(mid - d * mid.dot(d)), mat)
            f.smooth = True
        if caps:
            self.face([tuple(p) for p in ring0], tuple(-d), mat); self.face([tuple(p) for p in ring1], tuple(d), mat)
    def done(self):
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob)
        return ob

def export(ob):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    p = '%s/%s.fbx' % (OUT, ob.name)
    bpy.ops.export_scene.fbx(filepath=p, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z',
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_anim=False)
    print('S37C_FACADE', p, os.path.getsize(p), 'faces', len(ob.data.polygons), 'slots', [m.name for m in ob.data.materials])

def window(b, y0, y1, z0, z1, frame_mat, glass_mat, x_frame=(3.0, 9.0), w=6.0, mull=(), trans=(), sill=True, sill_mat='trim_white'):
    b.frame(x_frame[0], x_frame[1], y0, y1, z0, z1, w, frame_mat, mull, trans, 5.0)
    gx = (x_frame[0] + x_frame[1]) / 2
    b.face([(gx, y0 + w, z0 + w), (gx, y1 - w, z0 + w), (gx, y1 - w, z1 - w), (gx, y0 + w, z1 - w)], (1, 0, 0), glass_mat)
    if sill: b.box((x_frame[1] - 1.0, y0 - 4, z0 - 3.5), (18.0, y1 + 4, z0), sill_mat)

bpy.ops.wm.read_factory_settings(use_empty=True)

# ================================================================== the pharmacy (pivot: world -4960, -3900, 0)
b = Build('SM_S37C_PharmacyFront')
HALF, TOP = 560.0, 357.0
DOOR = (-212.0, -88.0, 0.0, 245.0)
WIN0 = (-510.0, -250.0, 96.0, 270.0); WIN1 = (120.0, 380.0, 96.0, 270.0)
SK = 10.0
b.skin(0.0, SK, -HALF, HALF, 52.0, 286.0, [DOOR, WIN0, WIN1], 'plaster', 'trim_white')
b.skin(0.0, SK, -HALF, HALF, 352.0, TOP, [], 'plaster', 'trim_white')
# the plinth
b.skin(0.0, SK + 3.0, -HALF, HALF, 0.0, 52.0, [DOOR], 'granite', 'trim_dark')
b.box((SK, -HALF, 52.0), (SK + 4.5, DOOR[0], 55.0), 'trim_dark'); b.box((SK, DOOR[1], 52.0), (SK + 4.5, HALF, 55.0), 'trim_dark')
# the fascia and the lit sign over the door
b.box((0.0, -HALF, 286.0), (SK + 6.0, HALF, 352.0), 'green', skip='b')
b.box((SK + 6.0, -HALF, 286.0), (SK + 7.5, HALF, 289.0), 'trim_white'); b.box((SK + 6.0, -HALF, 349.0), (SK + 7.5, HALF, 352.0), 'trim_white')
SG = (-360.0, 60.0, 289.5, 349.5)
b.box((SK + 6.0, SG[0], SG[2]), (SK + 17.0, SG[1], SG[3]), 'trim_white', skip='bf')
b.atlas('pharm_sign', SK + 17.0, SG[0], SG[1], SG[2], SG[3], 'sign_lit')
# the blade cross at the corner by the yard
CY = 520.0
b.box((SK + 6.0, CY - 2.0, 300.0), (SK + 16.0, CY + 2.0, 304.0), 'trim_dark'); b.box((SK + 6.0, CY - 2.0, 336.0), (SK + 16.0, CY + 2.0, 340.0), 'trim_dark')
b.box((SK + 16.0, CY - 6.0, 295.0), (SK + 66.0, CY + 6.0, 345.0), 'trim_white', skip='lr')
b.atlas('pharm_cross', CY + 6.0, SK + 16.0, SK + 66.0, 295.0, 345.0, 'sign_lit', face='py')
b.atlas('pharm_cross', CY - 6.0, SK + 16.0, SK + 66.0, 295.0, 345.0, 'sign_lit', face='ny')
# the windows: white frames, a mullion and a transom, dark glass, closed blinds behind, a sill, a sticker
for (y0, y1, z0, z1), st in ((WIN0, -1), (WIN1, 1)):
    mid = (y0 + y1) / 2
    window(b, y0, y1, z0, z1, 'trim_white', 'glass_dark', mull=(mid,), trans=(z0 + 122.0,))
    b.tiled(1.2, y0, y1, z0, z1, 'blinds', 90.0)
    sy = mid + st * 65.0
    b.atlas('pharm_sticker', 6.4, sy - 24.0, sy + 24.0, z0 + 40.0, z0 + 88.0, 'sign')
# the door: frame, fanlight, one leaf with a kick plate and a push bar
dy0, dy1, dz0, dz1 = DOOR
b.frame(2.5, 9.0, dy0, dy1, dz0, dz1, 7.0, 'trim_white', trans=(206.0,))
gx = 5.6
b.face([(gx, dy0 + 7, 209.5), (gx, dy1 - 7, 209.5), (gx, dy1 - 7, dz1 - 7), (gx, dy0 + 7, dz1 - 7)], (1, 0, 0), 'glass_dark')
ly0, ly1 = dy0 + 7.0, dy1 - 7.0
b.frame(3.5, 8.0, ly0 + 0.6, ly1 - 0.6, 1.0, 202.0, 9.0, 'trim_white')
b.box((3.5, ly0 + 9.6, 10.0), (8.2, ly1 - 9.6, 34.0), 'steel')
b.face([(gx, ly0 + 9.6, 34.0), (gx, ly1 - 9.6, 34.0), (gx, ly1 - 9.6, 193.0), (gx, ly0 + 9.6, 193.0)], (1, 0, 0), 'glass_dark')
b.face([(0.8, dy0, dz0), (0.8, dy1, dz0), (0.8, dy1, dz1), (0.8, dy0, dz1)], (1, 0, 0), 'trim_dark')        # the dark hall behind the glass
b.cyl((11.5, ly0 + 6.0, 104.0), (11.5, ly1 - 6.0, 104.0), 1.6, 'steel')
for yy in (ly0 + 12.0, ly1 - 12.0): b.cyl((8.0, yy, 104.0), (11.5, yy, 104.0), 1.2, 'steel', caps=False)
b.atlas('hours_pharm', 6.2, -150.0 + 8.0, -150.0 + 36.0, 128.0, 165.3, 'sign')
# the porch, the mat, the handrail
b.box((SK + 3.0, -246.0, 0.0), (112.0, -54.0, 5.0), 'concrete')
b.box((30.0, -196.0, 5.0), (92.0, -104.0, 6.0), 'rubber')
for xx in (24.0, 104.0): b.cyl((xx, -242.0, 0.0), (xx, -242.0, 92.0), 2.0, 'steel')
b.cyl((24.0, -242.0, 92.0), (104.0, -242.0, 92.0), 2.0, 'steel'); b.cyl((24.0, -242.0, 48.0), (104.0, -242.0, 48.0), 1.3, 'steel')
# the canopy on tie rods, a lamp under it
b.box((SK, -252.0, 262.0), (124.0, -48.0, 268.0), 'trim_dark', bottom='trim_white')
for yy in (-236.0, -64.0): b.cyl((116.0, yy, 266.0), (SK + 6.0, yy, 318.0), 1.2, 'steel', seg=8)
b.box((52.0, -164.0, 259.5), (80.0, -136.0, 262.0), 'trim_white', bottom='lamp')
# down pipes with brackets and shoes
for py in (-548.0, 544.0):
    b.cyl((SK + 9.0, py, 22.0), (SK + 9.0, py, 352.0), 5.2, 'steel')
    b.cyl((SK + 9.0, py, 26.0), (SK + 26.0, py, 9.0), 5.2, 'steel')
    for zz in (90.0, 190.0, 280.0): b.box((SK, py - 6.5, zz - 1.5), (SK + 15.5, py + 6.5, zz + 1.5), 'trim_dark')
# the air conditioner on brackets
AC = (416.0, 496.0, 196.0, 250.0)
b.box((SK + 4.0, AC[0], AC[2]), (SK + 34.0, AC[1], AC[3]), 'trim_white')
b.cyl((SK + 34.0, AC[0] + 27.0, (AC[2] + AC[3]) / 2), (SK + 34.6, AC[0] + 27.0, (AC[2] + AC[3]) / 2), 21.0, 'trim_dark', seg=20)
for yy in (AC[0] + 8.0, AC[1] - 8.0):
    b.box((SK, yy - 1.5, AC[2] - 3.0), (SK + 36.0, yy + 1.5, AC[2]), 'trim_dark'); b.cyl((SK + 34.0, yy, AC[2] - 1.5), (SK + 1.0, yy, AC[2] - 26.0), 1.2, 'trim_dark', seg=6)
# the house number
b.atlas('plate', SK + 0.3, -548.0 + 18.0, -548.0 + 58.0, 205.0, 230.0, 'sign')
# the south wall (to the driveway): plaster above granite
D = 980.0
b.face([(-D, -HALF - 2.0, 52.0), (SK, -HALF - 2.0, 52.0), (SK, -HALF - 2.0, TOP), (-D, -HALF - 2.0, TOP)], (0, -1, 0), 'plaster_ny')
b.face([(-D, -HALF - 4.5, 0.0), (SK + 3.0, -HALF - 4.5, 0.0), (SK + 3.0, -HALF - 4.5, 52.0), (-D, -HALF - 4.5, 52.0)], (0, -1, 0), 'granite_ny')
b.face([(-D, -HALF - 4.5, 52.0), (SK + 3.0, -HALF - 4.5, 52.0), (SK + 3.0, -HALF, 52.0), (-D, -HALF, 52.0)], (0, 0, 1), 'trim_dark')
export(b.done())

# ================================================================== «Сиксеновочка» (pivot: world -4940, -2500, 0)
b = Build('SM_S37C_ShopFront')
HALF, TOP, BASE = 800.0, 420.0, 14.0
DOOR = (-330.0, 30.0, 0.0, 240.0); VIT = (160.0, 640.0, 90.0, 300.0)
SK = 8.0
b.skin(0.0, SK, -HALF, HALF, 0.0, 90.0, [DOOR], 'granite', 'trim_dark')
b.skin(0.0, SK, -HALF, HALF, 90.0, TOP, [DOOR, VIT], 'panel', 'trim_dark')
b.box((SK, -HALF, 88.0), (SK + 1.6, DOOR[0], 91.5), 'trim_dark'); b.box((SK, DOOR[1], 88.0), (SK + 1.6, VIT[0], 91.5), 'trim_dark'); b.box((SK, VIT[1], 88.0), (SK + 1.6, HALF, 91.5), 'trim_dark')
# the portal of the sliding doors and its header
for yy in (DOOR[0] - 10.0, DOOR[1]): b.box((SK - 2.0, yy, 0.0), (SK + 12.0, yy + 10.0, 262.0), 'trim_dark')
b.box((SK - 2.0, DOOR[0], 240.0), (SK + 12.0, DOOR[1], 262.0), 'trim_dark')
b.atlas('vhod', SK + 12.3, -150.0 - 35.0, -150.0 + 35.0, 240.5, 261.5, 'sign')
# the canopy with four downlights
CN = (-384.0, 84.0)
b.box((SK, CN[0], 268.0), (158.0, CN[1], 281.0), 'trim_dark', bottom='trim_white')
for yy in (CN[0] + 2.0, CN[1] - 5.0): b.box((SK, yy, 281.0), (150.0, yy + 3.0, 284.0), 'trim_dark')
for yy in (-290.0, -197.0, -103.0, -10.0): b.box((78.0, yy - 9.0, 266.0), (96.0, yy + 9.0, 268.0), 'trim_white', bottom='lamp')
# the lit fascia with the name (stands above the wall like the old sign box)
SGN = (-576.0, 744.0, 330.0, 523.0)
b.box((SK - 2.0, SGN[0], SGN[2]), (SK + 30.0, SGN[1], SGN[3]), 'red', skip='f')
b.atlas('shop_sign', SK + 30.0, SGN[0], SGN[1], SGN[2], SGN[3], 'sign_lit')
for z in (SGN[2], SGN[3] - 3.0): b.box((SK + 30.0, SGN[0], z), (SK + 32.0, SGN[1], z + 3.0), 'trim_white')
for yy in (SGN[0], SGN[1] - 3.0): b.box((SK + 30.0, yy, SGN[2]), (SK + 32.0, yy + 3.0, SGN[3]), 'trim_white')
# the shop window: dark frame, two mullions, a steel sill, a strip of stickers along the bottom of the glass
b.frame(1.0, 13.0, VIT[0], VIT[1], VIT[2], VIT[3], 8.0, 'trim_dark', mull=(VIT[0] + 160.0, VIT[0] + 320.0), wm=6.0)
b.box((SK + 4.0, VIT[0] - 6.0, VIT[2] - 5.0), (SK + 16.0, VIT[1] + 6.0, VIT[2]), 'steel')
for (a, c), ur in (((VIT[0] + 8.0, VIT[0] + 328.0), (0.0, 1.0)), ((VIT[0] + 328.0, VIT[1] - 8.0), (0.0, (VIT[1] - 8.0 - VIT[0] - 328.0) / 320.0))):
    b.atlas('shop_strip', 6.6, a, c, VIT[2] + 8.0, VIT[2] + 33.0, 'sign', urange=(ur[0], ur[1]))
# the hours plate between the door and the window, the house number at the far end
b.atlas('hours_shop', SK + 0.3, 76.0, 106.0, 132.0, 172.0, 'sign')
b.box((SK, 74.5, 130.5), (SK + 0.25, 107.5, 173.5), 'trim_white', skip='b')
b.atlas('plate', SK + 0.3, -770.0, -730.0, 250.0, 275.0, 'sign')
# down pipes
for py in (-790.0, 790.0):
    b.cyl((SK + 8.0, py, BASE + 20.0), (SK + 8.0, py, TOP), 5.2, 'steel')
    b.cyl((SK + 8.0, py, BASE + 24.0), (SK + 24.0, py, BASE + 8.0), 5.2, 'steel')
    for zz in (110.0, 230.0, 350.0): b.box((SK, py - 6.5, zz - 1.5), (SK + 14.5, py + 6.5, zz + 1.5), 'trim_dark')
# the door mat on the pavement
b.box((24.0, -290.0, BASE), (150.0, -10.0, BASE + 1.2), 'rubber')
export(b.done())
print('S37C_FACADE done')
