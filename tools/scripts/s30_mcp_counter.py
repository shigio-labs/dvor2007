# Stage 30 (MCP): small-shop counter with an old cash register replaces the supermarket conveyor checkout.
import unreal, json
EA = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
BASE = '/Game/Dvor2007/Prologue30'
res = {}

def mat(name, col, rough, metal=0.0, spec=0.4):
    path = BASE + '/' + name
    m = EA.load_asset(path) if EA.does_asset_exist(path) else AT.create_asset(name, BASE, unreal.Material, unreal.MaterialFactoryNew())
    m.modify(); MEL.delete_all_material_expressions(m)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 0); c.constant = unreal.LinearColor(col[0], col[1], col[2], 1)
    MEL.connect_material_property(c, '', unreal.MaterialProperty.MP_BASE_COLOR)
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 150); r.r = rough
    MEL.connect_material_property(r, '', unreal.MaterialProperty.MP_ROUGHNESS)
    mt = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 250); mt.r = metal
    MEL.connect_material_property(mt, '', unreal.MaterialProperty.MP_METALLIC)
    s = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 350); s.r = spec
    MEL.connect_material_property(s, '', unreal.MaterialProperty.MP_SPECULAR)
    MEL.recompile_material(m); EA.save_loaded_asset(m, False)
    return m

M = {'CounterPaint': mat('M_S30_CounterPaint', (0.075, 0.13, 0.09), 0.72),
     'CounterTop': mat('M_S30_CounterTop', (0.12, 0.075, 0.045), 0.45, 0.0, 0.5),
     'Steel': mat('M_S30_Steel', (0.5, 0.5, 0.48), 0.38, 1.0),
     'RegisterBody': mat('M_S30_RegisterBody', (0.62, 0.57, 0.45), 0.55),
     'RegisterKey': mat('M_S30_RegisterKey', (0.70, 0.68, 0.62), 0.5),
     'RegisterKeyRed': mat('M_S30_RegisterKeyRed', (0.45, 0.05, 0.04), 0.5),
     'RegisterKeyBlue': mat('M_S30_RegisterKeyBlue', (0.07, 0.12, 0.32), 0.5),
     'Display': mat('M_S30_RegisterDisplay', (0.005, 0.02, 0.012), 0.12, 0.0, 0.7),
     'Rubber': mat('M_S30_Rubber', (0.02, 0.02, 0.02), 0.9)}

t = unreal.AssetImportTask(); t.filename = 'D:/dvor2007_work/auto/s30/generated/SM_S30_ShopCounter.fbx'
t.destination_path = BASE; t.destination_name = 'SM_S30_ShopCounter'; t.automated = True; t.save = True; t.replace_existing = True
ui = unreal.FbxImportUI(); ui.automated_import_should_detect_type = False
ui.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH; ui.import_mesh = True; ui.import_as_skeletal = False
ui.import_materials = False; ui.import_textures = False
ui.static_mesh_import_data.combine_meshes = True; ui.static_mesh_import_data.auto_generate_collision = False
ui.static_mesh_import_data.generate_lightmap_u_vs = False
t.options = ui; AT.import_asset_tasks([t])
sm = EA.load_asset(BASE + '/SM_S30_ShopCounter'); assert sm, 'counter import failed'
slots = []
for i, s in enumerate(sm.static_materials):
    n = str(s.material_slot_name); key = next((k for k in sorted(M, key=len, reverse=True) if k.lower() in n.lower()), None)
    if key: sm.set_material(i, M[key])
    slots.append((i, n, key))
EA.save_loaded_asset(sm, False)
b = sm.get_bounding_box(); res['bounds'] = [[b.min.x, b.min.y, b.min.z], [b.max.x, b.max.y, b.max.z]]; res['slots'] = slots

acts = {a.get_actor_label(): a for a in EAS.get_all_level_actors()}
till = acts['S26_Till']; T = till.get_actor_transform()
def W(x, y, z): return T.transform_location(unreal.Vector(x, y, z))
# new counter actor in the shop level (same transform as the till)
old = acts['S26_Checkout']
lvl = old.get_level()
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).set_current_level_by_name('L_ShopInterior')
new = acts.get('S30_ShopCounter')
if not new:
    new = EAS.spawn_actor_from_object(sm, till.get_actor_location(), till.get_actor_rotation())
    new.set_actor_label('S30_ShopCounter')
new.static_mesh_component.set_static_mesh(sm)
new.set_actor_location(till.get_actor_location(), False, False); new.set_actor_rotation(till.get_actor_rotation(), False)
new.set_folder_path('Shop/Stage30'); new.tags = [unreal.Name('NoKnock')]
new.static_mesh_component.set_collision_profile_name('BlockAll')
res['new_level'] = new.get_level().get_outer().get_name()
def archive(a, folder='Archive/Stage30'):
    a.modify(); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False); a.set_is_temporarily_hidden_in_editor(True); a.set_folder_path(folder)
    a.tags = list(a.tags) + [unreal.Name('S30Archived')]
for lab in ('S26_Checkout', 'S26_RegisterScreen', 'S26_Receipt'):
    if lab in acts: archive(acts[lab])
# blocking volume for the new counter (cube 100 cm)
col = acts['S26_CheckoutCollider']; col.modify()
col.set_actor_location(W(0, 10, 46.75), False, False); col.set_actor_scale3d(unreal.Vector(2.26, 0.74, 0.935))
# customer display -> the register's VFD facing the customer
disp = till.get_editor_property('customer_display')
disp.modify(); disp.set_relative_location(unreal.Vector(33.5, 11.4, 115.6), False, False); disp.set_world_size(2.9)
# props back onto the new counter top (z 93.5)
moves = {'S28_SashaMug': (-78, 30, 93.5, 125), 'S28_GuestCup': (88, -4, 93.5, 80)}
for lab, (x, y, z, yaw) in moves.items():
    if lab in acts:
        a = acts[lab]; a.modify(); a.set_actor_location(W(x, y, z), False, False); a.set_actor_rotation(unreal.Rotator(0, 0, yaw), False)
res['saved'] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
print('S30_COUNTER', json.dumps(res))
