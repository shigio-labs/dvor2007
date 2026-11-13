# Stage 8 exterior: entrance lamp posts stood right in front of every other entrance door -> wall lamps above the doors;
# obstruction sweep in front of all entrances; gloomier outdoor light (logged before/after). Tag DVOR_STAGE8E.
import unreal, json, os, sys, math, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
OUT = os.environ["DVOR_OUT"]; TAG = "DVOR_STAGE8E"
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
S.index("/Game/PostSovietWorld/Meshes")
res = {"log": [], "spawned": [], "hidden": [], "lamps": [], "sweep": [], "light": []}
res["log"].append("cleared %d" % S.clear(TAG))
lvn = lambda a: a.get_level().get_outer().get_name()
acts = [a for a in S.EAS.get_all_level_actors()]
byl = {a.get_actor_label(): a for a in acts if lvn(a) == "L_Courtyard"}
def hide(a):
    a.modify(); a.set_actor_hidden_in_game(True)
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_editor_property("visible", False); c.set_collision_profile_name("NoCollision")
    res["hidden"].append(a.get_actor_label())
S.LES.set_current_level_by_name("L_Courtyard")
doors = []
for l in sorted(byl):
    m = re.match(r"(Block_\w+?)_EntranceLamp(\d)_Pole$", l)
    if not m: continue
    base = l[:-5]
    pole, arm, head, lgt = byl[l], byl.get(base + "_Arm"), byl.get(base + "_Head"), byl.get(base + "_LGT")
    p = pole.get_actor_location(); h = head.get_actor_location()
    n = unreal.Vector(h.x - p.x, h.y - p.y, 0.0); n = n / max(1e-3, math.hypot(n.x, n.y))
    face = unreal.Vector(p.x - n.x * 56.0, p.y - n.y * 56.0, 0.0)
    if base == "Block_A_West_EntranceLamp1":       # the player's entrance (door x 470..570 since the facade conversion)
        face = unreal.Vector(520.0, -4496.0, 0.0)
    yaw = math.degrees(math.atan2(n.y, n.x)) - 90.0
    for a in (pole, arm, head): hide(a)
    lamp = S.spawn(res, TAG, base + "_WallLamp", "SM_CagedLampOn", (face.x, face.y, 250.0), yaw, 1.15, folder="Exterior/Stage8", cast_shadow=False)
    if lgt:
        lgt.modify(); lgt.set_actor_location(unreal.Vector(face.x + n.x * 34.0, face.y + n.y * 34.0, 246.0), False, False)
        lgt.set_actor_rotation(unreal.Rotator(pitch=-90.0), False)
        c = lgt.get_component_by_class(unreal.SpotLightComponent)
        res["lamps"].append([base, [round(face.x), round(face.y)], round(yaw), round(c.intensity, 2), str(c.get_editor_property("intensity_units")), round(c.attenuation_radius)])
    doors.append((base, face, n))
# obstruction sweep: 160 wide x 260 deep corridor in front of each door, 10..200 high
SKIP = re.compile(r"Canopy|_Door$|Ground|Terrain|Landscape|Asphalt|Road|Sidewalk|Pad|Curb|Kerb|Puddle|Decal|Leaf|Leaves|EXPO|PPV|Sky|Fog|Rain|_LGT|Light|Trigger|Volume|Wall_?Lamp|ERRAND", re.I)
for base, face, n in doors:
    t = unreal.Vector(-n.y, n.x, 0)
    hits = []
    for a in S.EAS.get_all_level_actors():
        if a.is_hidden_ed() or a.is_temporarily_hidden_in_editor(): continue
        l = a.get_actor_label()
        if SKIP.search(l) or lvn(a) not in ("L_Courtyard", "L_Dvor2007_P"): continue
        if a.is_hidden_ed(): continue
        o, e = a.get_actor_bounds(False)
        if e.x > 1500 or e.y > 1500: continue
        # sample the box corners into door frame coords
        ok = False
        dmin, dmax, smin, smax = 1e9, -1e9, 1e9, -1e9
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = unreal.Vector(o.x + sx * e.x - face.x, o.y + sy * e.y - face.y, 0)
                d = q.x * n.x + q.y * n.y; s_ = q.x * t.x + q.y * t.y
                dmin, dmax, smin, smax = min(dmin, d), max(dmax, d), min(smin, s_), max(smax, s_)
        if dmax > 8 and dmin < 260 and smax > -80 and smin < 80 and (o.z + e.z) > 10 and (o.z - e.z) < 200:
            if any(getattr(c, "is_visible", lambda: True)() for c in a.get_components_by_class(unreal.PrimitiveComponent)):
                hits.append([l, [round(dmin), round(dmax), round(smin), round(smax), round(o.z - e.z), round(o.z + e.z)]])
    res["sweep"].append([base, [round(face.x), round(face.y)], hits])
S.save()
json.dump(res, open(os.path.join(OUT, "s8_ext.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()
