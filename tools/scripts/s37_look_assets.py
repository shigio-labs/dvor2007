# Stage 37: temporary line-up of candidate meshes far from the level (unlit captures), then removed. Read-only for the level.
import unreal, math
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
names = globals().get('S37_LOOK') or [
    '/Game/PostSovietWorld/Meshes/Building/SM_Transformator_01',
    '/Game/PostSovietWorld/Meshes/SM_Balcony01_Var01', '/Game/PostSovietWorld/Meshes/SM_Balcony01_Var03', '/Game/PostSovietWorld/Meshes/SM_Balcony01_Var05',
    '/Game/PostSovietWorld/Meshes/SM_Balcony01_Var07', '/Game/PostSovietWorld/Meshes/SM_Balcony02_Var01', '/Game/PostSovietWorld/Meshes/SM_BalconyDoorWindow01',
    '/Game/PostSovietWorld/Meshes/Furniture/SM_Payphone', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_El_Box', '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Toolbox',
    '/Game/PostSovietWorld/Meshes/RWStation/SM_RW_Lamp_01', '/Game/PostSovietWorld/Meshes/Furniture/SM_Cocriete_Fence', '/Game/PostSovietWorld/Meshes/Embankment/SM_Chain_01',
]
BASE = unreal.Vector(0, 60000, 30000)
out = []; spawned = []
try:
    for i, n in enumerate(names):
        m = unreal.load_asset(n)
        if not m: out.append('missing ' + n); continue
        b = m.get_bounds(); r = max(b.box_extent.x, b.box_extent.y, b.box_extent.z)
        a = EAS.spawn_actor_from_object(m, BASE + unreal.Vector(i * 3000.0, 0, 0), unreal.Rotator(0, 0, 0))
        spawned.append(a)
        c = a.get_actor_location() + b.origin
        d = r * 2.6 + 60
        nm = 'look_' + n.split('/')[-1]
        for tag, yaw, pitch in (('a', 215, 22), ('b', 35, 22)):
            ey = math.radians(yaw); ep = math.radians(pitch)
            eye = (c.x + d * math.cos(ey) * math.cos(ep), c.y + d * math.sin(ey) * math.cos(ep), c.z + d * math.sin(ep))
            out.append(scap(nm + '_' + tag, eye, (c.x, c.y, c.z), fov=50, w=900, h=700))
finally:
    for a in spawned: a.destroy_actor()
result = out
print('S37_LOOK', len(out))
