"""Compact the playable courtyard ~15-20% (DVOR_COMPACT_V1): move Block_B/Block_C (+far blocks) inwards as rigid groups,
re-map loose courtyard props piecewise-linearly (groups move rigidly, nothing is scaled). Idempotent via marker actor."""
import unreal, re, json, os
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MARK = "DVOR_COMPACT_MARK"
DX_B, DY_C = -1600.0, -2100.0          # Block_B face x 8900 -> 7300, Block_C face y 6900 -> 4800
XF, YF = 8900.0, 6900.0                # old faces
X0, Y0 = 0.0, -1000.0                  # mapping starts here (flat entrance / Block A frontage untouched)
BAND = 600.0                           # props within 6 m of a moving face move rigidly with it
SHIFT = {"Block_B_North": (DX_B, 0.0), "Block_Far_1": (DX_B, 0.0),
         "Block_C_East": (DX_B, DY_C), "Block_Far_2": (DX_B, DY_C), "Block_Far_3": (DX_B, DY_C)}
SKIP_FOLDERS = ("/Leaves", "/Volumes", "/Street", "/Ground")
def fx(x):
    if x <= X0: return x
    if x >= XF - BAND: return x + DX_B
    k = (XF - BAND + DX_B - X0) / (XF - BAND - X0)
    return X0 + (x - X0) * k
def fy(y):
    if y <= Y0: return y
    if y >= YF - BAND: return y + DY_C
    k = (YF - BAND + DY_C - Y0) / (YF - BAND - Y0)
    return Y0 + (y - Y0) * k
def group_key(a):
    lab = a.get_actor_label(); f = str(a.get_folder_path())
    if "/Playground" in f or lab.startswith(("Curb_PG", "Playground_Ground", "PG_Fence", "Bench_04", "SO_Bench_04")): return "PLAYGROUND"
    m = re.match(r"Babushka_(\d+)_", lab)
    if m: return "Bench_%02d" % int(m.group(1))
    m = re.match(r"SO_Bench_(\d+)", lab)
    if m: return "Bench_%02d" % int(m.group(1))
    m = re.match(r"^(.*?_\d+)", lab)
    return m.group(1) if m else lab
def run(dry=False):
    allacts = EAS.get_all_level_actors()
    for a in allacts:   # stray marker from an earlier run in the persistent level
        if a.get_actor_label() == MARK and a.get_level().get_outer().get_name() != "L_Courtyard" and not dry:
            EAS.destroy_actor(a)
    acts = [a for a in EAS.get_all_level_actors() if a.get_level() and a.get_level().get_outer().get_name() == "L_Courtyard"]
    if any(a.get_actor_label() == MARK for a in acts):
        unreal.log("DVOR_COMPACT already applied"); return {"skipped": True}
    rep = {"buildings": {}, "groups": 0, "moved": 0, "kept": 0, "skipped": 0}
    groups = {}
    for a in acts:
        f = str(a.get_folder_path())
        bm = re.search(r"/Buildings/([^/]+)", f)
        lab0 = a.get_actor_label()
        bl = next((k for k in list(SHIFT) + ["Block_A_West", "Block_Street_S", "Tower_BehindShop"] if lab0.startswith(k + "_")), None)
        if bm or bl:
            b = bm.group(1) if bm else bl
            if b in SHIFT:
                d = SHIFT[b]; l = a.get_actor_location()
                if not dry: a.modify(); a.set_actor_location(unreal.Vector(l.x + d[0], l.y + d[1], l.z), False, False)
                rep["buildings"][b] = rep["buildings"].get(b, 0) + 1; rep["moved"] += 1
            else: rep["kept"] += 1
            continue
        if any(f.endswith(s) for s in SKIP_FOLDERS) and not a.get_actor_label().startswith(("Curb_PG", "Playground_Ground")):
            rep["skipped"] += 1; continue
        if "/Opening" in f or "ShopExterior" in f: rep["kept"] += 1; continue
        groups.setdefault(group_key(a), []).append(a)
    moves = {}
    for k, g in groups.items():
        if k == "PLAYGROUND":
            ax, ay = 3600.0, 2600.0
        else:
            ox = sum(a.get_actor_bounds(False)[0].x for a in g) / len(g); oy = sum(a.get_actor_bounds(False)[0].y for a in g) / len(g)
            ax, ay = ox, oy
        if ax < -6000: rep["kept"] += len(g); continue          # street side / shop
        nx = ax if ay <= -3600 else fx(ax)                        # Block A frontage keeps x
        ny = fy(ay)
        dx, dy = nx - ax, ny - ay
        if abs(dx) < 0.5 and abs(dy) < 0.5: rep["kept"] += len(g); continue
        moves[k] = (round(dx, 1), round(dy, 1))
        for a in g:
            l = a.get_actor_location()
            if not dry: a.modify(); a.set_actor_location(unreal.Vector(l.x + dx, l.y + dy, l.z), False, False)
            rep["moved"] += 1
        rep["groups"] += 1
    rep["moves_sample"] = dict(list(moves.items())[:40])
    if not dry:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_current_level_by_name("L_Courtyard")
        tp = EAS.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(0, 0, -500), unreal.Rotator())
        tp.set_actor_label(MARK); tp.set_folder_path("Dvor2007/Courtyard/Volumes")
        tp.tags = [unreal.Name("DVOR_COMPACT_V1")]
    return rep
def overlaps():
    """2D AABB check: moved props vs building cores/plinths after compaction."""
    acts = [a for a in EAS.get_all_level_actors() if a.get_level().get_outer().get_name() == "L_Courtyard"]
    cores = []
    for a in acts:
        lab = a.get_actor_label()
        if re.search(r"_(Core\d*|Plinth|Solid\w*)$", lab) and "/Buildings/" in str(a.get_folder_path()):
            o, e = a.get_actor_bounds(False); cores.append((lab, o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y))
    bad = []
    for a in acts:
        f = str(a.get_folder_path())
        if "/Buildings/" in f or any(f.endswith(s) for s in ("/Leaves", "/Volumes", "/Street", "/Ground", "/Instanced", "/Decals", "/Puddles", "/Traffic", "/Errands", "/SmartObjects")): continue
        o, e = a.get_actor_bounds(False)
        if e.x > 3000 or e.y > 3000: continue
        for c in cores:
            if o.x + e.x > c[1] + 5 and o.x - e.x < c[2] - 5 and o.y + e.y > c[3] + 5 and o.y - e.y < c[4] - 5:
                bad.append((a.get_actor_label(), c[0], [round(o.x), round(o.y)], [round(e.x), round(e.y)]))
    return {"cores": len(cores), "overlaps": bad[:60], "n_overlaps": len(bad)}



