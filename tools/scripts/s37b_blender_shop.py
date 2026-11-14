# Stage 37b (Blender 4.2, background): meshes for the supermarket, all mapped to the goods atlas
# (D:\dvor2007_work\gen\s37b_shop\tex\T_S37B_ShopAtlas.png, cells from atlas.json):
#   blocks of goods that take the place of the old "box with a sticker" on a shelf (footprint 18 x 22 cm, pivot at the
#   bottom centre): Sugar, Grechka, Makarony, Chips, Cookies, Tea, Choco, Juice;
#   fixtures: Freezer (a chest with a glass lid, slot 2 = glass), Lockers, Terminal, PromoStack (a pallet of lemonade packs),
#   PromoSign0/1, Rail620 / Rail200 (price rails with tags for the shelf edges, pivot in the middle).
# Usage: blender -b -P s37b_blender_shop.py -- <out.fbx>
import bpy, bmesh, json, math, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1]
CELLS = json.load(open('D:/dvor2007_work/gen/s37b_shop/tex/atlas.json'))
bpy.ops.wm.read_factory_settings(use_empty=True)
MAT = bpy.data.materials.new('M_ShopAtlas')
GLASS = bpy.data.materials.new('M_ShopGlass')


class Mesh:
    def __init__(self, name, glass=False):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new('UVMap')
        self.glass = glass

    def quad(self, pts, cell, mat=0, turn=0):
        """pts: bottom-left, bottom-right, top-right, top-left as seen from outside."""
        x0, y0, x1, y1 = CELLS[cell]
        uvs = [(x0, 1 - y1), (x1, 1 - y1), (x1, 1 - y0), (x0, 1 - y0)]
        uvs = uvs[turn:] + uvs[:turn]
        f = self.bm.faces.new([self.bm.verts.new(Vector(p)) for p in pts])
        f.material_index = mat
        for loop, t in zip(f.loops, uvs):
            loop[self.uv].uv = t

    def box(self, c, size, front, side, top=None, pinch_top=1.0, pinch_bot=1.0, yaw=0.0, mat=0, bottom=False, ends=None, top_turn=0):
        cx, cy, z0 = c
        sx, sy, sz = size
        z1 = z0 + sz
        rot = Matrix.Rotation(math.radians(yaw), 3, 'Z')

        def p(dx, dy, z):
            k = pinch_top if z == z1 else pinch_bot
            v = rot @ Vector((dx * sx * 0.5 * k, dy * sy * 0.5, 0.0))
            return (cx + v.x, cy + v.y, z)
        self.quad([p(1, -1, z0), p(1, 1, z0), p(1, 1, z1), p(1, -1, z1)], front, mat)          # +X
        self.quad([p(-1, 1, z0), p(-1, -1, z0), p(-1, -1, z1), p(-1, 1, z1)], front, mat)      # -X
        e = ends or side
        self.quad([p(1, 1, z0), p(-1, 1, z0), p(-1, 1, z1), p(1, 1, z1)], e, mat)              # +Y
        self.quad([p(-1, -1, z0), p(1, -1, z0), p(1, -1, z1), p(-1, -1, z1)], e, mat)          # -Y
        self.quad([p(-1, -1, z1), p(1, -1, z1), p(1, 1, z1), p(-1, 1, z1)], top or side, mat, top_turn)  # top
        if bottom:
            self.quad([p(-1, 1, z0), p(1, 1, z0), p(1, -1, z0), p(-1, -1, z0)], side, mat)

    def done(self):
        me = bpy.data.meshes.new('SM_S37B_' + self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        me.materials.append(MAT)
        if self.glass:
            me.materials.append(GLASS)
        ob = bpy.data.objects.new('SM_S37B_' + self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def jitter(i, amount):
    return math.sin(i * 12.9898) * amount


# ---------------------------------------------------------------- goods on a shelf: footprint x -9..9 cm, y -11..11 cm
def block(name, item, grid, layers=1, pinch_top=1.0, pinch_bot=1.0, gap=0.004, lean=0.0):
    sx, sy, sz = item
    nx, ny = grid
    m = Mesh(name)
    k = 0
    for layer in range(layers):
        for ix in range(nx):
            for iy in range(ny):
                x = (ix - (nx - 1) / 2) * (sx + gap) + jitter(k, 0.003)
                y = (iy - (ny - 1) / 2) * (sy + gap) + jitter(k + 7, 0.004)
                m.box((x, y, layer * (sz + 0.001)), (sx, sy, sz), name.lower(), name.lower() + '_side', pinch_top=pinch_top, pinch_bot=pinch_bot, yaw=jitter(k + 3, lean))
                k += 1
    return m.done()


block('Sugar', (0.075, 0.1, 0.16), (2, 2), pinch_top=0.35, lean=4)
block('Grechka', (0.06, 0.1, 0.17), (2, 2), pinch_top=0.3, lean=4)
block('Makarony', (0.05, 0.1, 0.2), (3, 2), pinch_top=0.25, pinch_bot=0.6, lean=5)
block('Chips', (0.05, 0.1, 0.22), (3, 2), pinch_top=0.12, pinch_bot=0.12, lean=7)
block('Cookies', (0.08, 0.2, 0.045), (2, 1), layers=3, lean=2)
block('Tea', (0.075, 0.066, 0.1), (2, 3), layers=2, lean=2)
block('Choco', (0.012, 0.085, 0.165), (7, 2), gap=0.011, lean=2)
block('Juice', (0.068, 0.095, 0.2), (2, 2), lean=3)
block('Kefir', (0.068, 0.095, 0.2), (2, 2), lean=3)

# ---------------------------------------------------------------- a pallet of lemonade packs with room for a sign
m = Mesh('PromoStack')
for i in range(5):
    m.box((0.0, -0.5 + i * 0.25, 0.1), (0.8, 0.1, 0.022), 'wood', 'wood')
for i in range(3):
    m.box((-0.35 + i * 0.35, 0.0, 0.0), (0.09, 1.2, 0.1), 'wood', 'wood')
k = 0
for layer in range(3):
    for ix in range(2):
        for iy in range(3):
            if layer == 2 and (ix + iy) % 2 == 0:
                continue                      # the top layer is half sold
            m.box((-0.19 + ix * 0.38 + jitter(k, 0.006), -0.38 + iy * 0.38 + jitter(k + 5, 0.006), 0.125 + layer * 0.332), (0.36, 0.36, 0.33), 'soda', 'soda_side', top='card', ends='soda', yaw=jitter(k + 2, 2))
            k += 1
m.done()

# ---------------------------------------------------------------- a freezer chest: x 70 deep, y 160 long, z 88
m = Mesh('Freezer')
m.box((0, 0, 0.0), (0.64, 1.54, 0.08), 'dark', 'dark')
m.box((0, 0, 0.08), (0.7, 1.6, 0.72), 'freezer', 'white', top='dark')
for dx, dy, sx, sy in ((0.325, 0, 0.05, 1.6), (-0.325, 0, 0.05, 1.6), (0, 0.775, 0.6, 0.05), (0, -0.775, 0.6, 0.05)):
    m.box((dx, dy, 0.8), (sx, sy, 0.06), 'white', 'white')
m.box((0, 0, 0.8), (0.6, 1.5, 0.045), 'dark', 'dark', top='frozen', top_turn=1)        # the goods seen through the lid
m.box((0, 0, 0.853), (0.03, 0.03, 0.03), 'dark', 'dark')                                             # the knob of the sliding lid
m.done()

# ---------------------------------------------------------------- storage lockers, a payment terminal
m = Mesh('Lockers')
m.box((0, 0, 0.0), (0.4, 1.3, 0.1), 'dark', 'dark')
m.box((0, 0, 0.1), (0.42, 1.32, 1.72), 'lockers', 'dark', top='dark')
m.done()
m = Mesh('Terminal')
m.box((0, 0, 0.0), (0.36, 0.46, 1.5), 'terminal', 'dark', top='dark')
m.box((0, 0, 1.5), (0.4, 0.5, 0.06), 'dark', 'dark')
m.done()

# ---------------------------------------------------------------- promo signs on a stand; price rails
for k in range(2):
    m = Mesh('PromoSign%d' % k)
    m.box((0, 0, 0.0), (0.26, 0.26, 0.02), 'dark', 'dark')
    m.box((0, 0, 0.02), (0.02, 0.02, 1.3), 'dark', 'dark')
    m.box((0, 0, 1.3), (0.012, 0.42, 0.42), 'promo%d' % k, 'dark')
    m.done()
for name, length, seg in (('Rail620', 6.2, 5), ('Rail200', 2.0, 2)):
    m = Mesh(name)
    step = length / seg
    for i in range(seg):
        m.box((0, -length / 2 + step * (i + 0.5), -0.02), (0.022, step, 0.04), 'rail%d' % (i % 2), 'white')
    m.done()

for ob in bpy.context.scene.objects:
    for p in ob.data.polygons:
        p.use_smooth = False
    ob.select_set(True)
bpy.context.view_layer.objects.active = bpy.context.scene.objects[0]
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', axis_forward='-Y', axis_up='Z',
                         apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL', bake_anim=False)
print('S37B_SHOP meshes', [o.name for o in bpy.context.scene.objects], 'tris', sum(len(o.data.polygons) * 2 for o in bpy.context.scene.objects))
