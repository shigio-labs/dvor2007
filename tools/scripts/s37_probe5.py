# Stage 37: read-only probe for the yard dressing (orientation of the transformer mesh, balconies of the neighbour
# blocks, cars, benches, window glow planes, silhouettes).
import unreal, json, math
exec(open(r'D:\dvor2007_work\scripts\s37_lib.py', encoding='utf-8').read())
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
res = {}
def xf(lb):
    a = one(lb)
    if not a: return None
    l = a.get_actor_location(); r = a.get_actor_rotation(); s = a.get_actor_scale3d()
    return {'p': [round(l.x, 1), round(l.y, 1), round(l.z, 1)], 'yaw': round(r.yaw, 1), 's': [round(s.x, 3), round(s.y, 3), round(s.z, 3)], 'b': bounds(lb), 'mats': (mats_of(lb) or [])[:2], 'hid': a.is_hidden_ed()}
for lb in ('S16G_Car_passat_b3style', 'S16G_Car_moskvich', 'S16G_Car_izh2715_kabluk', 'S16G_Car_gaz24_volga', 'S16G_Car_sedan_w124style', 'S16G_Car_vaz', 'S15_Car_W', 'S15_Car_Lada', 'Bench_A0', 'Bench_A1', 'S30Y_Rakushka',
           'S25_StreetFixture0', 'StreetLight_00', 'StreetLight_00_LGT', 'FenceA0', 'Block_A_West_EntranceLamp1_Head', 'Block_A_West_EntranceLamp0_Head', 'S29_Toolbox', 'S29_JackBase', 'S29_SpareTyre',
           'S9_Seat_BenchA', 'S30Y_TireSwan_L', 'S11_NoticeBoard_A1', 'Op_Entrance_Pad', 'S29_BenchWarm', 'S29_RepairWarm', 'S30Y_KioskLight', 'S30Y_KioskSign', 'Shop_Bin0', 'BusShelter', 'S25_Bin0', 'S25_RetailBench0'):
    res[lb] = xf(lb)
# labels by prefix
def pref(p, n=6):
    return [[a.get_actor_label(), [round(v) for v in (a.get_actor_location().x, a.get_actor_location().y, a.get_actor_location().z)], round(a.get_actor_rotation().yaw), a.is_hidden_ed(), (mats_of(a.get_actor_label()) or [None])[0]] for a in actors('L_Courtyard') if a.get_actor_label().startswith(p)][:n]
res['winglow'] = pref('S16K_WinGlow', 80)
res['sil'] = pref('S13_Sil', 60)
res['bench'] = pref('Bench_A', 6) + pref('S16_Bench', 10)
res['laundry'] = pref('Laundry_', 4)
# instanced balconies: transforms of the instances
bal = []
for a in actors('L_Courtyard'):
    lb = a.get_actor_label()
    if 'Balcony0' in lb and ('Block_D' in lb or 'Block_C' in lb or 'Block_B' in lb):
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            n = c.get_instance_count()
            for i in range(n):
                t = c.get_instance_transform(i, True)
                l = t.translation; r = t.rotation.rotator()
                bal.append([lb[:44], round(l.x), round(l.y), round(l.z), round(r.yaw)])
res['balconies'] = bal
# traces
res['tr_entr_wall'] = [trace((x, -4300, 150), (x, -4600, 150)) for x in (640, 700, 420, 300, 140)]
res['tr_bench'] = trace((900, -4290, 200), (900, -4290, 0))
res['tr_fence'] = trace((-900, -4160, 300), (-900, -4160, 0))
res['tr_house_wall_west'] = [trace((x, -4300, 200), (x, -4600, 200)) for x in (-700, -1500, -2400, -3000)]
res['tr_blockD_westface'] = [trace((-3400, y, 150), (-3000, y, 150)) for y in (-3181, -3000, -2700)]
res['tr_shop'] = trace((-4700, -2650, 150), (-5100, -2650, 150))
res['lawn_actors'] = []
for a in actors('L_Courtyard'):
    o, e = a.get_actor_bounds(False)
    if -2760 < o.x < -1880 and -3700 < o.y < -3380 and o.z < 400 and e.x < 500:
        res['lawn_actors'].append([a.get_actor_label(), a.get_class().get_name(), round(o.x), round(o.y), round(o.z), round(e.x), round(e.y), round(e.z)])
res['soil_actors'] = []
for a in actors('L_Courtyard'):
    o, e = a.get_actor_bounds(False)
    if -3530 < o.x < -3040 and -3720 < o.y < -2150 and o.z < 400 and e.x < 500:
        res['soil_actors'].append([a.get_actor_label(), a.get_class().get_name(), round(o.x), round(o.y), round(o.z), round(e.x), round(e.y), round(e.z)])
# transformer orientation test: four yaws, pictures from the south (the lane side)
EASx = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
m = unreal.load_asset('/Game/PostSovietWorld/Meshes/Building/SM_Transformator_01')
pics = []
for yaw in (0, 90, 180, 270):
    a = EASx.spawn_actor_from_object(m, unreal.Vector(0, 80000 + yaw * 30, 30000), unreal.Rotator(pitch=0, yaw=yaw, roll=0))
    c = a.get_actor_location()
    pics.append(scap('tr_yaw%d' % yaw, (c.x + 300, c.y - 1700, c.z + 500), (c.x, c.y, c.z + 200), fov=60, w=800, h=600))
    a.destroy_actor()
res['pics'] = pics
json.dump(res, open(r'D:\dvor2007_work\auto\s37_probe5.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = {k: (len(v) if isinstance(v, list) else 1) for k, v in res.items()}
print('S37_PROBE5')
