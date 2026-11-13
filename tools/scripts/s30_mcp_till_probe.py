# Stage 30 (MCP): read the checkout layout (till actor, Sasha component, checkout meshes) for the cashier hand IK.
import unreal, json
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {'tills': [], 'checkouts': [], 'levels': []}
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
res['world'] = world.get_name() if world else None
for lv in unreal.EditorLevelUtils.get_levels(world):
    res['levels'].append(lv.get_outer().get_name() if lv.get_outer() else str(lv))
def v(x): return [round(x.x, 2), round(x.y, 2), round(x.z, 2)]
def r(x): return [round(x.pitch, 2), round(x.yaw, 2), round(x.roll, 2)]
tills = []
for a in EAS.get_all_level_actors():
    cls = a.get_class().get_name()
    lab = a.get_actor_label()
    if cls == 'DvorShopTill':
        tills.append(a)
        c = a.get_editor_property('cashier')
        sk = c.get_skeletal_mesh_asset()
        d = {'label': lab, 'loc': v(a.get_actor_location()), 'rot': r(a.get_actor_rotation()), 'scale': v(a.get_actor_scale3d()),
             'cashier_rel_loc': v(c.get_editor_property('relative_location')), 'cashier_rel_rot': r(c.get_editor_property('relative_rotation')),
             'cashier_rel_scale': v(c.get_editor_property('relative_scale3d')), 'cashier_mesh': sk.get_path_name() if sk else None,
             'scan': a.get_editor_property('scan').get_path_name() if a.get_editor_property('scan') else None,
             'idle': a.get_editor_property('idle').get_path_name() if a.get_editor_property('idle') else None,
             'cashier_world': v(c.get_world_location()), 'bones': {}}
        for b in ['Hips', 'Spine02', 'neck', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand']:
            try: d['bones'][b] = v(c.get_socket_location(b))
            except Exception as e: d['bones'][b] = str(e)
        res['tills'].append(d)
for a in EAS.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor): continue
    m = a.static_mesh_component.static_mesh
    if not m: continue
    n = m.get_name()
    if any(k in n for k in ('Checkout', 'Scanner', 'Register', 'Till', 'Kassa', 'Cash')) or 'S26_' in a.get_actor_label() and any(k in a.get_actor_label() for k in ('Till', 'Checkout', 'Counter', 'Register')):
        near = min([(a.get_actor_location() - t.get_actor_location()).length() for t in tills] or [0])
        if near > 600: continue
        b = m.get_bounding_box()
        res['checkouts'].append({'label': a.get_actor_label(), 'mesh': m.get_path_name(), 'loc': v(a.get_actor_location()), 'rot': r(a.get_actor_rotation()),
                                 'scale': v(a.get_actor_scale3d()), 'bmin': v(b.min), 'bmax': v(b.max), 'hidden': a.is_hidden_ed(), 'dist': round(near, 1)})
print('S30_TILL', json.dumps(res, ensure_ascii=False))
