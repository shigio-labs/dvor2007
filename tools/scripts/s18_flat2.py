# -*- coding: utf-8 -*-
"""Stage 18 / flat pass 2: sideboard+TV, chandeliers, skirting/cornice, posters, wall carpet, hall, kitchen lamp.
Needs s18_lib + s18_flat1 helpers (place/show/destroy/log) in the shared agent globals."""
import math
import unreal

LOG.clear()
A = flat()
FLOOR = 680.0
CEIL = 945.0
SURF = '/Game/Dvor2007/Materials/Master/M_Dvor_Surface'
CUBE = unreal.load_asset('/Engine/BasicShapes/Cube')
PLANE = unreal.load_asset('/Engine/BasicShapes/Plane')


def spawn_mesh(mesh, loc, rot, scl, lbl, folder):
    a = EAS.spawn_actor_from_object(mesh, loc, rot)
    a.set_actor_scale3d(scl)
    a.set_actor_label(lbl)
    a.set_folder_path(folder)
    return a


def flat_level_current(name='L_Flat'):
    # new actors spawn into the current level
    ok = LES.set_current_level_by_name(name)
    log('current level', name, ok)


flat_level_current()

# ---------------------------------------------------------------- chair faces the desk
chair = A.get('S16K_Mesh_Chair'); cleg = A.get('S16K_Mesh_ChairLeg')
place(chair, 712, -4624, FLOOR, yaw=-90)
if cleg:
    set_xform(cleg, chair.get_actor_location(), chair.get_actor_rotation(), chair.get_actor_scale3d())

# ---------------------------------------------------------------- sideboard + TV on the east wall
sb = A.get('S16K_Mesh_Sideboard')
if sb:
    sb.set_actor_rotation(R(0, 90, 0), False)
    sb.set_actor_scale3d(V(1, 1, 1))
    place(sb, 765, -4770, FLOOR, yaw=90)
    sb.set_folder_path('Flat/S18/Room')
tv = A.get('TV_OnDresser')
if tv and sb:
    show(tv, True)
    sbo, sbe = bb(sb)
    place(tv, 770, -4770, sbo.z + sbe.z, yaw=-90)
    tv.set_folder_path('Flat/S18/Room')
    lace = A.get('S13_TV_Lace')
    if lace:
        to, te = bb(tv)
        place(lace, to.x, to.y, to.z + te.z, yaw=0)

# ---------------------------------------------------------------- ceiling lamps
ch = A.get('S16K_Mesh_Chandelier')
if ch:
    ch.set_actor_rotation(R(0, 0, 0), False)
    ch.set_actor_location(V(600, -4710, CEIL), False, False)   # pivot = ceiling rosette (mesh hangs down to -61)
    log('chandelier bedroom', r1(ch.get_actor_location()), 'bottom', round(bb(ch)[0].z - bb(ch)[1].z, 1))
cy = A.get('S16K_Mesh_CeilYellow')
if cy:
    cy.set_actor_location(V(600, -4710, CEIL), False, False)
    cy.set_actor_rotation(R(-90, 0, 0), False)
    cy.decal.set_editor_property('decal_size', V(6, 55, 55))
lg = A.get('LGT_Ceiling_On')
if lg:
    lg.set_actor_location(V(600, -4710, CEIL - 48), False, False)
kc = A.get('K8_Chandelier01'); kca = A.get('K8_Chandelier01_add01')
for a in (kc, kca):
    if a:
        show(a, True)
        a.set_actor_location(V(985, -4700, CEIL), False, False)
kl = A.get('K_Ceiling_LGT')
if kl:
    kl.set_actor_location(V(985, -4700, CEIL - 52), False, False)

# ---------------------------------------------------------------- skirting / cornice (2 m Blender meshes, pivot at start, scale 0.01)
SK = unreal.load_asset('/Game/Dvor2007/ThirdParty/Meshy/Room/skirting_wood_2m/SM_skirting_wood_2m')
CO = unreal.load_asset('/Game/Dvor2007/ThirdParty/Meshy/Room/cornice_polystyrene_2m/SM_cornice_polystyrene_2m')
# walls: (start xy, end xy, room-side yaw) ; mesh runs +X from pivot, face towards +Y local
def run_trim(mesh, z, walls, prefix, folder):
    n = 0
    for (x0, y0, x1, y1, yaw) in walls:
        L = math.hypot(x1 - x0, y1 - y0)
        segs = max(1, int(math.ceil(L / 200.0 - 0.05)))
        seg = L / segs
        dx, dy = (x1 - x0) / L, (y1 - y0) / L
        for i in range(segs):
            sx, sy = x0 + dx * seg * i, y0 + dy * seg * i
            spawn_mesh(mesh, V(sx, sy, z), R(0, yaw, 0), V(seg / 200.0 * 0.01, 0.01, 0.01), '%s_%02d' % (prefix, n), folder)
            n += 1
    log(prefix, 'segments', n)

# room side direction must equal local +Y: yaw = atan2(-dx_room... ) -> W wall (room +X): yaw -90 ; E wall (room -X): yaw 90 ;
# N wall (room -Y): yaw 180 ; S wall (room +Y): yaw 0.  The run direction is local +X = (cos yaw, sin yaw).
BED_SK = [
    (410, -4920, 660, -4920, 0),      # S wall west of the door  (run +X)
    (745, -4920, 790, -4920, 0),      # S wall east of the door
    (790, -4500, 410, -4500, 180),    # N wall (window)          (run -X)
    (410, -4500, 410, -4920, -90),    # W wall                   (run -Y)
    (790, -4920, 790, -4500, 90),     # E wall                   (run +Y)
]
HALL_SK = [
    (400, -5100, 513, -5100, 0), (607, -5100, 800, -5100, 0),             # S wall (entrance door gap 513..607)
    (800, -4936, 752, -4936, 180), (653, -4936, 400, -4936, 180),         # N wall (room door gap 653..752)
    (400, -4936, 400, -5100, -90),                                         # W wall
    (800, -5100, 800, -5017, 90),                                          # E wall south of the corridor door
]
run_trim(SK, FLOOR, BED_SK, 'S18_Skirting_Bed', 'Flat/S18/Trim')
run_trim(SK, FLOOR, HALL_SK, 'S18_Skirting_Hall', 'Flat/S18/Trim')
BED_CO = [(410, -4920, 790, -4920, 0), (790, -4500, 410, -4500, 180), (410, -4500, 410, -4920, -90), (790, -4920, 790, -4500, 90)]
run_trim(CO, CEIL, BED_CO, 'S18_Cornice_Bed', 'Flat/S18/Trim')

# ---------------------------------------------------------------- garland along the curtain rod
gl = A.get('S16K_Mesh_Garland')
if gl:
    gl.set_actor_rotation(R(0, 180, 0), False)
    place(gl, 540, -4514, 918.0, yaw=180)

# ---------------------------------------------------------------- posters (Plane, orientation copied from the working calendar)
cal = A.get('Calendar_2007')
R_EAST = cal.get_actor_rotation() if cal else R(0, 90, 90)


def wall_rot(normal_yaw_from_east):
    return unreal.MathLibrary.compose_rotators(R_EAST, R(0, normal_yaw_from_east, 0))


def poster(name, x, y, z, w, h, rot, mi_name):
    m = unreal.load_asset('/Game/Dvor2007/Materials/S18/' + mi_name)
    a = spawn_mesh(PLANE, V(x, y, z), rot, V(w / 100.0, h / 100.0, 1), name, 'Flat/S18/Posters')
    a.static_mesh_component.set_material(0, m)
    a.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.static_mesh_component.set_editor_property('cast_shadow', False)
    log('poster', name, mi_name)
    return a

# east wall (x=790, normal -X): above the desk end and between desk and sideboard
poster('S18_Poster_East_A', 789.6, -4650, 862, 42, 56, wall_rot(0), 'MI_S18_poster_11_game6')
poster('S18_Poster_East_B', 789.6, -4560, 872, 36, 48, wall_rot(0), 'MI_S18_poster_14_rap3')
# south wall (y=-4920, normal +Y) above the nightstand / heater
poster('S18_Poster_South_A', 560, -4919.6, 862, 42, 56, wall_rot(-90), 'MI_S18_poster_15_band4')

# ---------------------------------------------------------------- wall carpet above the bed (classic)
carpet_tex = unreal.load_asset('/Game/Dvor2007/Textures/S13/T_S13_CarpetWall')
mi_c = mi('MI_S18_WallCarpet', '/Game/Dvor2007/Materials/S18', SURF, tex={'BaseTex': carpet_tex},
          scal={'RoughMin': 0.85, 'RoughMax': 1.0, 'Specular': 0.2, 'WetResponse': 0.0}, vec={'Tiling': (1, 1, 0, 0)})
wc = A.get('S13_Room_WallCarpet')
if wc:
    wc.static_mesh_component.set_material(0, mi_c)
    o, e = bb(wc)
    wc.set_actor_location(V(410.0 + 0.6, wc.get_actor_location().y, wc.get_actor_location().z), False, False)
    log('wall carpet', r1(o), r1(e))

# ---------------------------------------------------------------- hall
for n, (x, y, yaw) in {'S16K_Mesh_Sneaker1': (420, -5078, 95), 'S16K_Mesh_Sneaker2': (452, -5080, 80),
                       'S16K_Mesh_Sneaker3': (484, -5077, 100), 'F8_Hall_Sneakers_A': (418, -5030, 0),
                       'F8_Hall_Sneakers_B': (418, -5004, 8)}.items():
    a = A.get(n)
    if a:
        place(a, x, y, FLOOR, yaw=yaw)
mat = A.get('S12_Hall_Carpet')
if mat:
    place(mat, 560, -5060, FLOOR + 0.2, yaw=0)
rack = A.get('S16K_Mesh_CoatRack')
if rack:
    show(rack, True)
    rack.set_actor_rotation(R(0, -90, 0), False)
    rack.set_actor_location(V(400.5, -5052, 754), False, False)
    log('coat rack', r1(bb(rack)[0]), r1(bb(rack)[1]))
mir = A.get('S16K_Mesh_HallMirror')
if mir:
    mir.set_actor_rotation(R(0, 90, 0), False)
    place(mir, 407, -4970, 782, yaw=90)
ib = A.get('F8_Hall_IroningBoard')
if ib:
    place(ib, 1155, -4975, FLOOR, yaw=90)
boots = [A.get(n) for n in ('Hall_Boots', 'Hall_Boots_part01', 'Hall_Boots_part02', 'Hall_Boots_part03')]
if all(boots):
    # move the 4 boots together: group bottom-centre -> under the bench, west end
    for b in boots:
        show(b, True)
    lo = min(bb(b)[0].z - bb(b)[1].z for b in boots)
    cx = sum(bb(b)[0].x for b in boots) / 4.0
    cy = sum(bb(b)[0].y for b in boots) / 4.0
    dx, dy, dz = 655 - cx, -5072 - cy, FLOOR - lo
    for b in boots:
        l = b.get_actor_location()
        b.set_actor_location(V(l.x + dx, l.y + dy, l.z + dz), False, False)
    log('boots moved by', round(dx), round(dy), round(dz))

# ---------------------------------------------------------------- nightstand alarm clock + books in the wall unit
for n in ('AlarmClock', 'AlarmClock_part01', 'AlarmClock_part02', 'AlarmClock_part03'):
    if A.get(n):
        show(A[n], True)
bk = [a for n, a in A.items() if n.startswith('Books_Shelf')]
for b in bk:
    show(b, True)
log('books unhidden', len(bk))
result = {'log': LOG[-40:]}
