# Stage 37: read-only probe before the level edits (materials of the window pieces, door setup, facade traces).
import unreal, json
exec(open(r'D:\dvor2007_work\scripts\s37_lib.py', encoding='utf-8').read())
res = {}
for lb in ('WinFrame_L', 'WinWall_Below', 'WinWall_Left', 'WinGlass', 'WindowSill', 'KWin_Glass', 'S20_Exterior_WinWall_Below', 'S20_Exterior_WinWall_Left', 'Floor', 'Ceiling',
           'S7_KFacadeFill_L', 'Door_Room', 'S17_DoorSkin_Room', 'S16K_Mesh_Phone', 'Nightstand', 'S9_Bed_Blanket', 'S9_Bed_Mattress', 'WinHandle', 'F8_RoomCurtain_L', 'S10_Curtain_Room',
           'S30Y_Kiosk', 'S16K_WinGlow_00', 'S13_Sil_Man_00', 'S29_WindowResident0', 'S25_Street', 'S25_ReturnWalk', 'Laundry_Cloth_00'):
    a = one(lb)
    if not a: res[lb] = None; continue
    d = {'mats': mats_of(lb), 'lvl': lvl_of(a), 'cls': a.get_class().get_name(), 'b': bounds(lb), 'hidden_ed': a.is_hidden_ed(), 'hidden': a.hidden}
    p = a.get_attach_parent_actor()
    if p: d['parent'] = p.get_actor_label()
    c = smc(a)
    if c:
        d['col'] = str(c.get_collision_enabled()).split('.')[-1]; d['mob'] = str(c.mobility).split('.')[-1]
        d['sock'] = str(a.get_attach_parent_socket_name()) if p else None
    res[lb] = d
d = one('Door_Room')
res['Door_Room_props'] = {k: str(d.get_editor_property(k)) for k in ('leaf_size', 'open_angle', 'open_speed_deg', 'leaf_material', 'handle_material', 'prompt_open')}
res['Door_Room_xf'] = [str(d.get_actor_location()), str(d.get_actor_rotation()), [c.get_name() for c in d.get_components_by_class(unreal.SceneComponent)]]
cur = one('S10_Curtain_Room')
res['Curtain_props'] = {k: str(cur.get_editor_property(k))[:300] for k in ('leaf_size', 'open_angle', 'panels', 'anchors', 'gather_axes', 'ratio_closed', 'ratio_open', 'ref_angle', 'local_axis')}
# where exactly are the walls
res['tr_room_north'] = trace((500, -4600, 800), (500, -4400, 800))
res['tr_out_south'] = trace((500, -4300, 800), (500, -4600, 800))
res['tr_out_south_low'] = trace((500, -4300, 700), (500, -4600, 700))
res['tr_blockD_south'] = [trace((x, -3900, 150), (x, -3000, 150)) for x in (-2000, -2300, -2600, -2900, -3050)]
res['tr_blockD_west'] = [trace((-3600, y, 150), (-2800, y, 150)) for y in (-3300, -3000, -2600)]
res['tr_blockD_east'] = trace((-1500, -3000, 150), (-2400, -3000, 150))
res['ground'] = {k: ground(*v) for k, v in {'lane': (-2300, -3800), 'lawnD': (-2300, -3520), 'walk': (-2300, -4260), 'soil2': (-3270, -3500), 'street': (-4180, -3000), 'oppwalk': (-3650, -3000), 'shopwalk': (-4720, -2650), 'island': (0, -2700), 'park_s': (350, -3480), 'entrance': (520, -4400)}.items()}
ar = unreal.AssetRegistryHelpers.get_asset_registry()
res['glass_mats'] = sorted(str(d_.package_name) for d_ in ar.get_assets_by_path('/Game/Dvor2007/Materials', recursive=True) if 'lass' in str(d_.asset_name))[:30]
res['col_mats'] = sorted(str(d_.asset_name) for d_ in ar.get_assets_by_path('/Game/Dvor2007/Materials/Instances', recursive=True))[:400]
json.dump(res, open(r'D:\dvor2007_work\auto\s37_probe1.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
result = 'ok'
print('S37_PROBE1 done')
