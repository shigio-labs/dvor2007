# -*- coding: utf-8 -*-
"""Opening of Dvor 2007 (Grok Bot, 2026-11-08): wake up in the flat -> hallway -> stairwell -> entrance -> courtyard.
Additive edit of the EXISTING scene (L_Flat, L_Courtyard, L_Dvor2007_P); nothing else is regenerated.
* L_Flat: box furniture (CRT/lamp/chair/plant boxes) replaced by real Poly Haven CC0 meshes, bed + dresser + bookshelf
  + decor added, Wall_Back_Door replaced by a wall with a doorway, hallway (prihozhaya) built behind it.
* L_Courtyard: Block_A_West_Core2/Core4 (solid boxes) replaced by solids with voids for hallway, stairwell, lobby;
  4 facade ISM instances at the Block_A entrance #1 (x=500) replaced by pieces around a real doorway;
  EntranceLamp1 moved +170 cm in X (its pole stood 60 cm in front of the door).
* L_Dvor2007_P: PlayerStart 'Wake', TargetPoint 'DvorWakeCam', 3 ADvorDoor, ADvorRain, GameMode override.
All new actors carry tag DVOR_OPENING (re-run removes them first). Deleted/modified generated actors are logged.
World frame: flat room x 410..790, y -4920..-4500, floor z 680 (config.FLAT_ORIGIN)."""
import json, math, os
import unreal
from . import config as C
from . import core as K
from . import materials as M

LOG = []
def L(msg):
    LOG.append(msg); K.log("opening: " + msg)

FZ = C.FLAT_ORIGIN[2]          # 680 flat floor
CUBE = C.CUBE

# ------------------------------------------------------------------ materials
def pbr(set_name, u_cm, v_cm, tile_m=1.0, rough=(0.45, 0.9), wet=0.0, tint=(1, 1, 1), metal=0.0):
    tu = max(0.5, round((u_cm / 100.0) / tile_m * 2) / 2.0)
    tv = max(0.5, round((v_cm / 100.0) / tile_m * 2) / 2.0)
    name = ("Op_%s_%gx%g_w%g" % (set_name.replace("PH_", ""), tu, tv, wet)).replace(".", "p")
    tex = {}
    for p, k in (("BaseTex", "Albedo"), ("NormalTex", "Normal"), ("RoughTex", "Rough")):
        t = M.cc0_tex(set_name, k)
        if t is not None:
            tex[p] = t
    if "BaseTex" not in tex:
        L("WARN texture set %s missing -> tint only" % set_name)
    return M.mi(name, "surface", scalars={"RoughMin": rough[0], "RoughMax": rough[1], "WetResponse": wet, "Metallic": metal},
                vectors={"Tint": (tint[0], tint[1], tint[2], 1), "Tiling": (tu, tv, 0, 0)}, textures=tex)

def wallpaper(u_cm, v_cm):
    tu = round(u_cm / 190.0 * 4) / 4.0 or 0.25; tv = round(v_cm / 189.0 * 4) / 4.0 or 0.25
    return M.mi(("Op_Wallpaper_%gx%g" % (tu, tv)).replace(".", "p"), scalars={"WetResponse": 0, "RoughMin": 0.8, "RoughMax": 0.95},
                vectors={"Tiling": (tu, tv, 0, 0)}, textures={"BaseTex": "T_Wallpaper_Floral"})

def rain_material():
    path = C.MAT_MASTER + "/M_Dvor_RainDrop"
    if K.EAL.does_asset_exist(path):
        return K.EAL.load_asset(path)
    m = K.asset_tools().create_asset("M_Dvor_RainDrop", C.MAT_MASTER, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    for flag in ("used_with_instanced_static_meshes",):
        try: m.set_editor_property(flag, True)
        except Exception as e: L("WARN rain mat flag %s: %s" % (flag, e))
    col = K.MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, -100)
    col.set_editor_property("parameter_name", "RainColor"); col.set_editor_property("default_value", K.lc(0.62, 0.68, 0.74))
    br = K.MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 100)
    br.set_editor_property("parameter_name", "Brightness"); br.set_editor_property("default_value", 0.8)
    mul = K.MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 0)
    K.MEL.connect_material_expressions(col, "", mul, "A"); K.MEL.connect_material_expressions(br, "", mul, "B")
    K.MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = K.MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 300)
    op.set_editor_property("parameter_name", "Opacity"); op.set_editor_property("default_value", 0.32)
    K.MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    K.MEL.recompile_material(m); K.EAL.save_loaded_asset(m)
    L("created " + path)
    return m

# ------------------------------------------------------------------ helpers
def B(s, label, x0, x1, y0, y1, z0, z1, mat, folder="Opening/Shell", collision=True, shadow=True):
    return K.box(s, label, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat, folder=folder,
                 collision=collision, cast_shadow=shadow)

def blocker(s, label, x0, x1, y0, y1, z0, z1):
    a = B(s, label, x0, x1, y0, y1, z0, z1, None, folder="Opening/Collision", shadow=False)
    if a:
        a.set_actor_hidden_in_game(True)
        c = a.static_mesh_component
        c.set_editor_property("visible", False)
        try: c.set_editor_property("affect_distance_field_lighting", False)
        except Exception: pass
    return a

def lvl_name(a):
    try: return a.get_outer().get_outer().get_name()
    except Exception: return "?"

def find(label, level=None):
    for a in K.actor_sub().get_all_level_actors():
        try:
            if a.get_actor_label() == label and (level is None or lvl_name(a) == level):
                return a
        except Exception:
            pass
    return None

def set_level(name):
    ok = K.level_sub().set_current_level_by_name(name)
    L("current level -> %s (%s)" % (name, ok))

def verts(mesh):
    out = []
    try:
        n = mesh.get_num_sections(0)
        for i in range(n):
            r = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, i)
            out += list(r[0])
    except Exception as e:
        L("WARN vertex read %s: %s" % (mesh.get_name(), e))
    return out

def parts_of(logical):
    e = K.map_entry(logical)
    ps = list(e.get("parts") or [])
    if e.get("path") and e["path"] not in ps:
        ps.insert(0, e["path"])
    return [K.EAL.load_asset(p) for p in ps if K.EAL.does_asset_exist(p.split(".")[0])]

def all_verts(logical):
    vs = []
    for m in parts_of(logical):
        vs += verts(m)
    return vs

def ensure_collision(logical):
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    m = K.resolve(logical)
    if m is None or not isinstance(m, unreal.StaticMesh):
        return
    try:
        n = sub.get_simple_collision_count(m)
        if n == 0:
            sub.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
            K.EAL.save_loaded_asset(m)
            L("collision: box added to %s" % m.get_name())
    except Exception as e:
        L("WARN collision %s: %s" % (logical, e))

def prop(s, logical, label, loc, yaw=0.0, scale=None, folder="Opening/Props", collision=True, shadow=True):
    a = K.spawn_logical(s, logical, label, loc, yaw, folder=folder, scale=scale)
    if a is None:
        L("WARN %s unresolved - skipped %s" % (logical, label)); return None
    acts = [a] + list(a.get_attached_actors() or [])
    for x in acts:
        c = x.get_component_by_class(unreal.StaticMeshComponent)
        if c is None: continue
        if not collision:
            c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if not shadow:
            c.set_editor_property("cast_shadow", False)
        if x is not a:
            x.set_folder_path("Dvor2007/Opening/" + folder)
    return a

def bulb(s, label, x, y, zc, cd=55.0, att=800.0):
    mat = M.color_mi("BulbGlow", (1.0, 0.82, 0.55), 0.3, wet=0, self_illum=25.0)
    prop(s, "flat3.pull_chain_light_socket", label + "_Socket", (x, y, zc), 0.0, collision=False, shadow=False)
    K.sphere(s, label + "_Bulb", (x, y, zc - 13), (6, 6, 8), mat, folder="Opening/Lights", cast_shadow=False, collision=False)
    l = K.light(s, label + "_LGT", unreal.PointLight, (x, y, zc - 22), intensity=cd, temperature=2700, attenuation=att,
                source_radius=3.0, folder="Opening/Lights")
    return l

# ------------------------------------------------------------------ steps
def step_flat(s):
    set_level("L_Flat")
    wpu = lambda w, h: wallpaper(w, h)
    # --- doorway in the back wall (room <-> hallway): x 660..745, h 205
    old = find("Wall_Back_Door", "L_Flat")
    if old is not None:
        L("destroy L_Flat/Wall_Back_Door at %s (solid wall) -> 3 pieces with doorway x660..745" % old.get_actor_location())
        K.actor_sub().destroy_actor(old)
    Y0, Y1 = -4936.0, -4920.0
    B(s, "RoomWall_Back_A", 410, 660, Y0, Y1, FZ, FZ + 265, wpu(250, 265))
    B(s, "RoomWall_Back_B", 745, 790, Y0, Y1, FZ, FZ + 265, wpu(45, 265))
    B(s, "RoomWall_Back_Top", 660, 745, Y0, Y1, FZ + 205, FZ + 265, wpu(85, 60))
    white = M.color_mi("DoorTrimWhite", (0.78, 0.77, 0.72), 0.45, wet=0)
    for y in (Y0 - 1.0, Y1 + 1.0):
        tag = "H" if y < Y0 else "R"
        B(s, "RoomDoorTrim_%s_L" % tag, 653, 660, y - 1, y + 1, FZ, FZ + 212, white, folder="Opening/Trim")
        B(s, "RoomDoorTrim_%s_R" % tag, 745, 752, y - 1, y + 1, FZ, FZ + 212, white, folder="Opening/Trim")
        B(s, "RoomDoorTrim_%s_T" % tag, 653, 752, y - 1, y + 1, FZ + 205, FZ + 212, white, folder="Opening/Trim")
    # --- remove box furniture that is replaced by real meshes
    for lab in ["CRT_Body", "CRT_Front", "CRT_Base", "CRT_Screen", "Lamp_Base", "Lamp_Arm1", "Lamp_Arm2", "Lamp_Shade",
                "Chair_Base", "Chair_Post", "Chair_Seat", "Chair_Back", "Plant_Pot", "Plant_Leaves_0", "Plant_Leaves_1", "Plant_Leaves_2"]:
        a = find(lab, "L_Flat")
        if a is not None:
            L("destroy L_Flat/%s (box placeholder) at %s" % (lab, a.get_actor_location())); K.actor_sub().destroy_actor(a)
    for lg in ["flat3.old_bed_frame", "flat3.painted_wooden_nightstand", "flat3.painted_wooden_cabinet", "flat3.wooden_bookshelf_worn",
               "flat3.painted_wooden_chair_01", "flat3.WoodenTable_01"]:
        ensure_collision(lg)
    # --- bed along the right wall, head at the back wall
    vs = all_verts("flat3.old_bed_frame")
    head_neg = True; base = 45.0
    if vs:
        zp = max([v.z for v in vs if v.y > 70] or [0]); zn = max([v.z for v in vs if v.y < -70] or [0])
        head_neg = zn >= zp
        inner = sorted(v.z for v in vs if abs(v.x) < 30 and abs(v.y) < 70 and v.z < 75)
        if inner:
            base = max(28.0, min(60.0, inner[int(len(inner) * 0.97) - 1 if len(inner) > 1 else 0]))
        L("bed: end heights y+ %.1f / y- %.1f -> head at local %s; inner frame top %.1f (n=%d)" % (zp, zn, "-y" if head_neg else "+y", base, len(inner)))
    bx, by = 457.0, -4818.0
    prop(s, "flat3.old_bed_frame", "Bed_Frame", (bx, by, FZ), 0.0 if head_neg else 180.0)
    cot = pbr("PH_cotton_jersey", 90, 200, 0.5, (0.7, 0.95), tint=(0.92, 0.9, 0.86))
    blanket = M.mi("Op_Blanket", scalars={"WetResponse": 0, "RoughMin": 0.85, "RoughMax": 1.0},
                   vectors={"Tiling": (1.0, 1.6, 0, 0), "Tint": (0.85, 0.72, 0.62, 1)}, textures={"BaseTex": "T_Curtain_Floral"})
    mz = FZ + base
    B(s, "Bed_Mattress", bx - 43, bx + 43, by - 96, by + 96, mz, mz + 15, cot, folder="Opening/Bed")
    B(s, "Bed_Blanket", bx - 46, bx + 46, by - 50, by + 98, mz + 15, mz + 21, blanket, folder="Opening/Bed", collision=False)
    B(s, "Bed_Blanket_Fold", bx - 46, bx + 46, by - 58, by - 46, mz + 15, mz + 25, blanket, folder="Opening/Bed", collision=False)
    B(s, "Bed_Pillow", bx - 30, bx + 30, by - 95, by - 63, mz + 15, mz + 27, cot, folder="Opening/Bed", collision=False)
    blocker(s, "COL_Bed", bx - 45, bx + 45, by - 100, by + 100, FZ, mz + 22)
    # --- nightstand + alarm clock, rug, dresser + TV, bookshelf + books, chair, decor
    prop(s, "flat3.painted_wooden_nightstand", "Nightstand", (531, -4890, FZ), 0.0)
    prop(s, "flat3.alarm_clock_01", "AlarmClock", (528, -4893, FZ + 61.8), 65.0, collision=False)
    prop(s, "flat3.jug_01", "Jug_Sill", (612, -4515, FZ + 85.5), 200.0, collision=False)
    B(s, "Rug", 520, 690, -4800, -4660, FZ, FZ + 0.8, pbr("PH_dirty_carpet", 170, 140, 1.0, (0.85, 1.0), tint=(0.8, 0.55, 0.5)),
      folder="Opening/Props", collision=False, shadow=False)
    prop(s, "flat3.painted_wooden_cabinet", "Dresser", (760.8, -4770, FZ), 90.0)
    prop(s, "flat.tv_ph", "TV_OnDresser", (762, -4748, FZ + 118.2), 90.0, collision=False)
    prop(s, "flat3.wooden_bookshelf_worn", "Bookshelf", (439.6, -4636, FZ), -90.0)
    # shelves from the mesh: upward faces inside the frame
    shelves = []
    vs = all_verts("flat3.wooden_bookshelf_worn")
    if vs:
        zs = {}
        for v in vs:
            if abs(v.x) < 55 and 10 < v.z < 190:
                k = int(round(v.z))
                zs[k] = zs.get(k, 0) + 1
        cand = sorted([z for z, n in zs.items() if n >= 8])
        for z in cand:
            if not shelves or z - shelves[-1] > 15:
                shelves.append(z)
        L("bookshelf vertex z-clusters (>=8 verts): %s" % shelves)
    books_on = []
    for i, z in enumerate(shelves):
        gap = (shelves[i + 1] - z) if i + 1 < len(shelves) else 206 - z
        if gap >= 27 and z >= 25 and len(books_on) < 2:
            books_on.append(z)
    for j, z in enumerate(books_on):
        # set is 53 cm long along its local X starting at 0 -> centre it on the shelf (shelf yaw -90: local X -> world -Y)
        prop(s, "flat3.book_encyclopedia_set_01", "Books_Shelf%d" % j, (436, -4636 + 26.5 - j * 8, FZ + z + 0.3), -90.0, collision=False)
    L("books placed on shelf heights %s" % books_on)
    # chair at the desk: back side = side with the higher vertices
    vs = all_verts("flat3.painted_wooden_chair_01")
    back_neg = True
    if vs:
        back_neg = max([v.z for v in vs if v.y < -15] or [0]) >= max([v.z for v in vs if v.y > 15] or [0])
    prop(s, "flat3.painted_wooden_chair_01", "Chair_Desk", (689, -4632, FZ), 0.0 if back_neg else 180.0)
    L("chair backrest at local %s" % ("-y" if back_neg else "+y"))
    # CRT monitor on the desk facing the chair (-Y): front = end whose cross-section is taller
    vs = all_verts("flat.crt_pc")
    yaw_crt = 0.0
    if vs:
        ys = [v.y for v in vs]; y0, y1 = min(ys), max(ys); d = (y1 - y0) * 0.15
        hp = [v.z for v in vs if v.y > y1 - d]; hn = [v.z for v in vs if v.y < y0 + d]
        xp = [v.x for v in vs if v.y > y1 - d]; xn = [v.x for v in vs if v.y < y0 + d]
        ap = (max(hp) - min(hp)) * (max(xp) - min(xp)) if hp else 0; an = (max(hn) - min(hn)) * (max(xn) - min(xn)) if hn else 0
        front_pos = ap >= an
        yaw_crt = 180.0 if front_pos else 0.0       # front +Y -> rotate 180 to face -Y
        L("crt: end areas +y %.0f / -y %.0f -> front %s, yaw %.0f" % (ap, an, "+y" if front_pos else "-y", yaw_crt))
    prop(s, "flat.crt_pc", "CRT_Monitor", (704, -4532, FZ + 76.2), yaw_crt, collision=False)
    prop(s, "flat.desk_lamp_ph", "DeskLamp", (748, -4528, FZ + 76.2), 90.0, collision=False)
    prop(s, "flat3.potted_plant_02", "Plant_Sill", (468, -4516, FZ + 85.5), 30.0, scale=[0.48, 0.48, 0.48], collision=False)
    prop(s, "flat3.hanging_picture_frame_03", "Picture_OverBed", (410.4, -4800, FZ + 160), -90.0, collision=False)
    prop(s, "flat3.wall_clock", "WallClock", (702, -4919.6, FZ + 235), 0.0, collision=False)
    sc = 0.6
    prop(s, "flat3.modern_ceiling_lamp_01", "CeilingLamp", (600, -4710, FZ + 265 - 117.3 * sc), 0.0, scale=[sc, sc, sc], collision=False)
    lg = find("LGT_Ceiling_Off", "L_Flat")
    if lg is not None:
        lc_ = lg.get_component_by_class(unreal.LightComponent)
        lg.modify(); lc_.set_intensity(90.0); lg.set_actor_location(K.V(600, -4710, FZ + 265 - 117.3 * sc + 10), False, False)
        lg.set_actor_label("LGT_Ceiling_On")
        L("L_Flat/LGT_Ceiling_Off: intensity 0 -> 90 cd, moved into the lamp shade, renamed LGT_Ceiling_On")

def step_hall(s):
    set_level("L_Flat")
    lino = pbr("PH_linoleum_brown", 400, 180, 1.0, (0.35, 0.7))
    hw = lambda w, h: pbr("PH_painted_plaster_wall", w, h, 1.5, (0.7, 0.95), tint=(0.93, 0.86, 0.72))
    ceil = pbr("PH_white_plaster_rough_01", 400, 180, 2.0, (0.8, 1.0))
    B(s, "Hall_Floor", 400, 800, -5116, -4920, FZ - 15, FZ, lino)
    B(s, "Hall_Ceiling", 400, 800, -5116, -4920, FZ + 265, FZ + 280, ceil)
    B(s, "Hall_Wall_R", 390, 400, -5116, -4920, FZ - 15, FZ + 280, hw(196, 265))
    B(s, "Hall_Wall_L", 800, 810, -5116, -4920, FZ - 15, FZ + 280, hw(196, 265))
    # wall hall | stair landing with the apartment door x 520..600, h 205
    B(s, "Hall_Wall_Stair_A", 400, 520, -5116, -5100, FZ, FZ + 265, hw(120, 265))
    B(s, "Hall_Wall_Stair_B", 600, 800, -5116, -5100, FZ, FZ + 265, hw(200, 265))
    B(s, "Hall_Wall_Stair_Top", 520, 600, -5116, -5100, FZ + 205, FZ + 265, hw(80, 60))
    trim = M.color_mi("DoorTrimBrown", (0.25, 0.14, 0.08), 0.5, wet=0)
    for y, tag in ((-5099.0, "H"), (-5117.0, "S")):
        B(s, "AptDoorTrim_%s_L" % tag, 513, 520, y - 1, y + 1, FZ, FZ + 212, trim, folder="Opening/Trim")
        B(s, "AptDoorTrim_%s_R" % tag, 600, 607, y - 1, y + 1, FZ, FZ + 212, trim, folder="Opening/Trim")
        B(s, "AptDoorTrim_%s_T" % tag, 513, 607, y - 1, y + 1, FZ + 205, FZ + 212, trim, folder="Opening/Trim")
    prop(s, "flat3.WoodenTable_01", "Hall_Bench", (705, -5066, FZ), 0.0)
    prop(s, "flat3.vintage_suitcase", "Hall_Suitcases", (705, -5072, FZ + 55.2), 0.0, scale=[0.95, 0.95, 0.95], collision=False)
    prop(s, "flat3.rubber_boots", "Hall_Boots", (462, -5080, FZ), 0.0, scale=[0.9, 0.9, 0.9], collision=False)
    hook = M.color_mi("CoatHookWood", (0.3, 0.18, 0.09), 0.5, wet=0)
    B(s, "Hall_CoatRail", 401, 405, -5040, -4960, FZ + 165, FZ + 175, hook, folder="Opening/Props", collision=False)
    coat = M.color_mi("CoatDarkWool", (0.08, 0.08, 0.09), 0.95, wet=0)
    B(s, "Hall_Coat", 404, 418, -5030, -4985, FZ + 75, FZ + 168, coat, folder="Opening/Props", collision=False)
    bulb(s, "Hall_Light", 600, -5018, FZ + 265, cd=60.0, att=700.0)

def step_building(s):
    set_level("L_Courtyard")
    for lab in ("Block_A_West_Core2", "Block_A_West_Core4"):
        a = find(lab, "L_Courtyard")
        if a is not None:
            L("destroy L_Courtyard/%s at %s scale %s (solid core box; replaced by solids with voids)" % (lab, a.get_actor_location(), a.get_actor_scale3d()))
            K.actor_sub().destroy_actor(a)
    core = K.EAL.load_asset(C.MAT_INST + "/MI_Col_PanelCore")
    wall = lambda w, h: pbr("PH_peeling_painted_wall", w, h, 1.5, (0.55, 0.95), tint=(0.78, 0.9, 0.82))
    ceil = pbr("PH_white_plaster_rough_01", 400, 480, 2.0, (0.8, 1.0))
    terr = lambda w, d: pbr("PH_terrazzo_tiles", w, d, 1.0, (0.3, 0.6))
    conc = pbr("PH_concrete_floor_worn_001", 190, 30, 1.0, (0.5, 0.9))
    # solids around the voids (x 390..810, y -5700..-4500, z 0..960 minus flat/hall/stair/lobby)
    B(s, "Op_Solid_Back", 390, 810, -5700, -5600, 0, 960, wall(400, 960))
    B(s, "Op_Stair_Wall_R", 390, 400, -5600, -5116, 0, 960, wall(484, 960))
    B(s, "Op_Stair_Wall_L", 800, 810, -5600, -5116, 0, 960, wall(484, 960))
    B(s, "Op_Stair_Cap", 400, 800, -5600, -5116, 945, 960, ceil)
    B(s, "Op_Lobby_Wall_R", 390, 400, -5116, -4500, 0, 380, wall(616, 380))
    B(s, "Op_Lobby_Wall_L", 800, 810, -5116, -4500, 0, 380, wall(616, 380))
    B(s, "Op_Lobby_Ceiling", 390, 810, -5116, -4500, 380, 665, ceil)
    B(s, "Op_Lobby_Front_A", 400, 470, -4516, -4500, 0, 380, wall(70, 380))
    B(s, "Op_Lobby_Front_B", 570, 800, -4516, -4500, 0, 380, wall(230, 380))
    B(s, "Op_Lobby_Front_Top", 470, 570, -4516, -4500, 220, 380, wall(100, 160))
    B(s, "Op_Ground_Floor", 400, 800, -5600, -4516, -10, 0, terr(400, 1084))
    B(s, "Op_UnderStair_Fill", 400, 800, -5600, -5236, 0, 120, core)
    # landings
    B(s, "Op_Landing_N680", 400, 800, -5236, -5116, 665, 680, terr(400, 120))
    B(s, "Op_Landing_F540", 400, 800, -5600, -5480, 525, 540, terr(400, 120))
    B(s, "Op_Landing_N400", 400, 800, -5236, -5116, 385, 400, terr(400, 120))
    B(s, "Op_Landing_F260", 400, 800, -5600, -5480, 245, 260, terr(400, 120))
    B(s, "Op_Landing_N120", 400, 800, -5236, -5116, 0, 120, terr(400, 120))
    rail_m = M.color_mi("StairRailMetal", (0.12, 0.13, 0.12), 0.5, metal=0.6, wet=0)
    hand_m = M.color_mi("StairHandrailWood", (0.22, 0.11, 0.05), 0.45, wet=0)
    sof_m = pbr("PH_white_plaster_rough_01", 190, 280, 2.0, (0.8, 1.0))
    def flight(name, x0, x1, ztop, toward_neg, rail_x):
        ystart = -5236.0 if toward_neg else -5480.0
        sgn = -1.0 if toward_neg else 1.0
        for k in range(8):
            ya = ystart + sgn * 30.5 * k; yb = ystart + sgn * 30.5 * (k + 1)
            top = ztop - 17.5 * (k + 1)
            B(s, "%s_Step%d" % (name, k), x0, x1, min(ya, yb), max(ya, yb), top - 30.0, top, conc, folder="Opening/Stairs")
        # soffit (sloped underside), no collision
        ang = math.atan2(140.0, 244.0)
        yv = K.V(0, -sgn * math.cos(ang), math.sin(ang))   # direction of rising
        zv = K.V(0, sgn * math.sin(ang), math.cos(ang))
        if yv.z < 0: yv = K.V(0, -yv.y, -yv.z)
        rot = unreal.MathLibrary.make_rot_from_yz(yv, zv)
        yc = ystart + sgn * 122.0
        K.box(s, name + "_Soffit", ((x0 + x1) / 2, yc, ztop - 70.0 - 34.0), (x1 - x0, 281.0, 10.0), sof_m, rot, folder="Opening/Stairs",
              collision=False)
        # balusters + handrail on the inner edge
        for k in range(8):
            yk = ystart + sgn * (30.5 * k + 15.25); top = ztop - 17.5 * (k + 1)
            B(s, "%s_Baluster%d" % (name, k), rail_x - 0.8, rail_x + 0.8, yk - 0.8, yk + 0.8, top, top + 90, rail_m, folder="Opening/Stairs",
              collision=False, shadow=False)
        hy = K.V(0, -sgn, 0)
        rr = unreal.MathLibrary.make_rot_from_yz(yv, zv)
        K.box(s, name + "_Handrail", (rail_x, yc, ztop - 70.0 + 92.0), (5.0, 281.0, 4.0), hand_m, rr, folder="Opening/Stairs", collision=False)
        # invisible guard so nobody drops into the 20 cm well
        blocker(s, name + "_COL_Rail", rail_x - 3, rail_x + 3, -5480, -5236, ztop - 150, ztop + 100)
    flight("Op_FlightA1", 610, 800, 680, True, 612)
    flight("Op_FlightB1", 400, 590, 540, False, 588)
    flight("Op_FlightA2", 610, 800, 400, True, 612)
    flight("Op_FlightB2", 400, 590, 260, False, 588)
    # landing N680 edge over the (not built) upward flight: railing + guard
    for k in range(12):
        x = 410 + k * 15.5
        B(s, "Op_N680_Baluster%d" % k, x - 0.8, x + 0.8, -5237, -5235.4, 680, 770, rail_m, folder="Opening/Stairs", collision=False, shadow=False)
    B(s, "Op_N680_Handrail", 400, 592, -5239, -5233, 770, 775, hand_m, folder="Opening/Stairs", collision=False)
    blocker(s, "Op_N680_COL_Rail", 400, 592, -5240, -5232, 680, 800)
    # lobby steps N120 -> 0 towards the entrance
    for k in range(5):
        ya = -5116.0 + 30.0 * k; top = 120.0 - 20.0 * (k + 1)
        B(s, "Op_LobbySteps_%d" % k, 400, 800, ya, ya + 30.0, 0, top, conc, folder="Opening/Stairs")
    # neighbour doors (decor, closed) on N400 + lobby mailboxes
    leather = M.color_mi("AptDoorLeatherette", (0.16, 0.07, 0.04), 0.55, wet=0)
    B(s, "Op_NeighbourDoor_N400", 520, 600, -5118, -5115.5, 400, 603, leather, folder="Opening/Decor", collision=False)
    green = M.color_mi("MailboxGreen", (0.12, 0.22, 0.14), 0.5, metal=0.4, wet=0)
    B(s, "Op_Mailboxes", 792, 800, -4820, -4660, 110, 175, green, folder="Opening/Decor", collision=False)
    dark = M.color_mi("MailboxSlot", (0.02, 0.02, 0.02), 0.6, wet=0)
    for r in range(2):
        for c in range(4):
            y0 = -4815 + c * 40
            B(s, "Op_MailSlot_%d%d" % (r, c), 791.5, 792.2, y0, y0 + 28, 160 - r * 32, 162.5 - r * 32, dark, folder="Opening/Decor", collision=False, shadow=False)
    # lights
    bulb(s, "Stair_N680_Light", 600, -5176, 945, 55.0)
    bulb(s, "Stair_N400_Light", 600, -5176, 665, 50.0)
    bulb(s, "Stair_N120_Light", 600, -5176, 385, 50.0)
    bulb(s, "Stair_F540_Light", 600, -5560, 945, 30.0, 600.0)
    bulb(s, "Stair_F260_Light", 600, -5560, 525, 30.0, 600.0)
    bulb(s, "Lobby_Light", 600, -4760, 380, 55.0)
    # outside: wet concrete pad in front of the door
    pad = pbr("PH_concrete_floor_worn_001", 240, 130, 1.0, (0.4, 0.85), wet=1.0)
    B(s, "Op_Entrance_Pad", 400, 640, -4500, -4370, 0, 12, pad, folder="Opening/Entrance")

def step_facade(s):
    """Replace the facade ISM instances at entrance #1 (x 500) by pieces around a doorway x 470..570, z 0..220."""
    def ism(label):
        a = find(label, "L_Courtyard")
        return (a, a.get_component_by_class(unreal.InstancedStaticMeshComponent)) if a else (None, None)
    def pick(c, pred):
        out = []
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            if isinstance(t, tuple): t = t[-1]
            if pred(t.translation): out.append((i, t))
        return out
    # door frame (metal) in the reveal
    fr = M.color_mi("EntranceFrameMetal", (0.1, 0.12, 0.1), 0.45, metal=0.5, wet=0.6)
    B(s, "Op_EntranceFrame_L", 464, 470, -4518, -4496, 0, 226, fr, folder="Opening/Entrance")
    B(s, "Op_EntranceFrame_R", 570, 576, -4518, -4496, 0, 226, fr, folder="Opening/Entrance")
    B(s, "Op_EntranceFrame_T", 464, 576, -4518, -4496, 220, 226, fr, folder="Opening/Entrance")
    near = lambda x, y, z: (lambda p: abs(p.x - x) < 2 and abs(p.y - y) < 2 and abs(p.z - z) < 2)
    aD, cD = ism("Block_A_West_Door"); aP, cP = ism("Block_A_West_P_PL_0_D"); aS, cS = ism("Block_A_West_P_ST_0_D")
    if not (cD and cP and cS):
        L("WARN facade ISMs not found - facade step skipped"); return
    d = pick(cD, near(500.0, -4496.0, 110.0)); p = pick(cP, near(636.4, -4497.0, 60.0)); st = pick(cS, near(636.4, -4497.0, 260.0))
    if not (d and p and st):
        L("facade: original entrance instances not present (door %d, plinth %d, stair %d) - already converted, skipped" % (len(d), len(p), len(st)))
        return
    for a in (aD, aP, aS): a.modify()
    L("facade: remove Door#%d %s, P_PL_0_D#%d %s, P_ST_0_D#%d %s" % (d[0][0], d[0][1].translation, p[0][0], p[0][1].translation, st[0][0], st[0][1].translation))
    cD.remove_instance(d[0][0]); cP.remove_instance(p[0][0]); cS.remove_instance(st[0][0])
    rot = K.R(pitch=-90.0, yaw=90.0)
    col0, col1 = 454.5, 818.2
    def panel(c, x0, x1, z0, z1):
        c.add_instance(K.xform(((x0 + x1) / 2, -4497.0, (z0 + z1) / 2), rot, ((z1 - z0) / 100.0, (x1 - x0) / 100.0, 1.0)), True)
    panel(cP, col0, 470.0, 0.0, 220.0); panel(cP, 570.0, col1, 0.0, 220.0); panel(cS, col0, col1, 220.0, 400.0)
    L("facade: added PL pieces x %.1f-470 and 570-%.1f (z 0-220), ST piece z 220-400 (squashed 280->180 cm)" % (col0, col1))
    # lamp pole stood 60 cm in front of the doorway centre -> move it beside the door
    for part in ("Pole", "Arm", "Head", "LGT"):
        a = find("Block_A_West_EntranceLamp1_" + part, "L_Courtyard")
        if a is not None and abs(a.get_actor_location().x - 500.0) < 1.0:
            a.modify(); l0 = a.get_actor_location()
            a.set_actor_location(K.V(l0.x + 170.0, l0.y, l0.z), False, False)
            L("moved L_Courtyard/%s x %.0f -> %.0f" % (a.get_actor_label(), l0.x, l0.x + 170.0))

def step_gameplay(s):
    set_level("L_Dvor2007_P")
    door_cls = unreal.load_class(None, "/Script/Dvor2007.DvorDoor")
    rain_cls = unreal.load_class(None, "/Script/Dvor2007.DvorRain")
    gm_cls = unreal.load_class(None, "/Script/Dvor2007.DvorGameMode")
    def door(label, hinge, yaw, size, mat, start_open=False, prompt_open=None, open_angle=100.0):
        a = K.actor_sub().spawn_actor_from_class(door_cls, K.V(*hinge), K.R(yaw=yaw))
        a.set_editor_property("leaf_size", K.V(*size))
        a.set_editor_property("open_angle", float(open_angle))
        a.set_editor_property("start_open", bool(start_open))
        a.set_editor_property("leaf_material", mat)
        a.set_editor_property("handle_material", M.color_mi("DoorHandleBrass", (0.55, 0.42, 0.2), 0.35, metal=1.0, wet=0))
        if prompt_open:
            a.set_editor_property("prompt_open", prompt_open)
        s.finish_actor(a, label, "Opening/Gameplay")
        return a
    # hinges chosen so the OPEN leaf never stands in the walking line (PIE run D2: leaves at the other jamb blocked the path)
    door("Door_Room", (744.5, -4928, FZ), 90.0, (4, 84, 204), M.color_mi("RoomDoorWhite", (0.8, 0.79, 0.74), 0.4, wet=0), start_open=True,
         open_angle=-100.0)      # opens into the room, leaf rests at x 745..762 beside the dresser
    door("Door_Apartment", (520.5, -5108, FZ), -90.0, (6, 79, 204), M.color_mi("AptDoorLeatherette", (0.16, 0.07, 0.04), 0.55, wet=0),
         open_angle=-100.0)      # opens outwards onto the landing, leaf rests at x 503..520 (away from the flight)
    door("Door_Entrance", (470.5, -4508, 0.0), -90.0, (5, 99, 219), pbr("PH_blue_painted_planks", 100, 220, 1.0, (0.4, 0.85), wet=0.3),
         prompt_open=u"E \u2014 \u0432\u044b\u0439\u0442\u0438 \u0432\u043e \u0434\u0432\u043e\u0440")
    ps = K.actor_sub().spawn_actor_from_class(unreal.PlayerStart, K.V(560, -4790, FZ + 92), K.R(yaw=-50.0))
    ps.set_editor_property("player_start_tag", "Wake")
    s.finish_actor(ps, "PlayerStart_Wake", "Opening/Gameplay")
    tp = K.actor_sub().spawn_actor_from_class(unreal.TargetPoint, K.V(457, -4893, FZ + 66), K.R(pitch=18.0, yaw=88.0))
    tp.tags = [unreal.Name("DvorWakeCam")]
    s.finish_actor(tp, "DvorWakeCam", "Opening/Gameplay")
    # recompute wake cam height from the mattress
    mt = find("Bed_Mattress")
    if mt is not None:
        o, e = mt.get_actor_bounds(False)
        tp.set_actor_location(K.V(457, -4885, o.z + e.z + 22.0), False, False)
    rain = K.actor_sub().spawn_actor_from_class(rain_cls, K.V(600, -4300, 0), K.R())
    rain.set_editor_property("drop_material", rain_material())
    s.finish_actor(rain, "Rain_Runtime", "Opening/Gameplay")
    ws = K.editor_world().get_world_settings()
    before = ws.get_editor_property("default_game_mode")
    ws.modify(); ws.set_editor_property("default_game_mode", gm_cls)
    L("WorldSettings GameMode override %s -> %s" % (before.get_name() if before else None, gm_cls.get_name()))
    for a in (ps, tp, rain):
        L("spawned %s in level %s at %s" % (a.get_actor_label(), lvl_name(a), a.get_actor_location()))

def checks():
    w = K.editor_world(); R = {}
    def tr(a, b, cplx=False):
        h = unreal.SystemLibrary.line_trace_single(w, K.V(*a), K.V(*b), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, cplx, [], unreal.DrawDebugTrace.NONE, True)
        if not h: return None
        t = h.to_tuple(); return [round(t[4].x), round(t[4].y), round(t[4].z), t[9].get_actor_label() if t[9] else None]
    R["up_from_bed"] = tr((560, -4790, 800), (560, -4790, 6000))
    R["up_from_hall"] = tr((600, -5018, 800), (600, -5018, 6000))
    R["up_from_stair"] = tr((700, -5300, 300), (700, -5300, 6000))
    R["up_from_lobby"] = tr((600, -4800, 100), (600, -4800, 6000))
    R["up_outside_pad"] = tr((520, -4300, 100), (520, -4300, 6000))
    R["floor_room"] = tr((560, -4790, 800), (560, -4790, 500))
    R["floor_hall"] = tr((560, -5040, 800), (560, -5040, 500))
    R["floor_FA1_mid"] = tr((705, -5360, 800), (705, -5360, 0))
    R["floor_FB1_mid"] = tr((495, -5360, 600), (495, -5360, 0))
    R["floor_lobby"] = tr((520, -4700, 200), (520, -4700, -50))
    R["floor_outside"] = tr((520, -4420, 200), (520, -4420, -50))
    R["room_to_door_knee"] = tr((560, -4790, FZ + 40), (702, -4930, FZ + 40))
    R["hall_to_aptdoor"] = tr((560, -5040, FZ + 140), (560, -5140, FZ + 140))
    R["lobby_to_entrance"] = tr((520, -4700, 140), (520, -4300, 140))
    R["entrance_from_outside"] = tr((520, -4300, 140), (520, -4700, 140))
    return R

def run():
    s = K.Scene("Opening")
    s.clear()
    K.reset_asset_map()
    res = {}
    for name, fn in (("flat", step_flat), ("hall", step_hall), ("building", step_building), ("facade", step_facade), ("gameplay", step_gameplay)):
        try:
            fn(s); res[name] = "ok"
        except Exception:
            import traceback
            res[name] = traceback.format_exc(); K.err("opening step %s failed: %s" % (name, res[name]))
    res["checks"] = checks()
    res["log"] = LOG; res["actors_spawned"] = s.count
    return res