# Stage 37c (editor, through MCP): follow-up of fix_a - the remaining stretched ground pieces get their own 2.5 m tiling
# (garden strips, soil beds, bench pads, pavements at 2 m), the sledge leans its top to the wall.
import json, sys, importlib
import unreal
sys.path.insert(0, r'D:\dvor2007_work\scripts')
import s37_lib, s37c_lib
importlib.reload(s37_lib); importlib.reload(s37c_lib)
from s37c_lib import *
res = {'ground': {}, 'notes': []}
def ground_own(label, tile=250.0, tint=None):
    a = one(label)
    if not a: res['notes'].append('missing ' + label); return
    c = smc(a); m0 = c.get_material(0)
    if not isinstance(m0, unreal.MaterialInstanceConstant): res['notes'].append('not an instance ' + label); return
    src = m0.get_path_name().split('.')[0]
    lo, hi = bounds(a)
    ex, ey = hi[0] - lo[0], hi[1] - lo[1]
    r = a.get_actor_rotation()
    if abs((r.yaw + 360) % 180 - 90) < 1: ex, ey = ey, ex
    name = 'MI_S37C_Ground_%s' % label
    path = BASE + '/' + name
    if src != path and not EA.does_asset_exist(path): EA.duplicate_asset(src, path)
    mi = EA.load_asset(path)
    MEL.set_material_instance_vector_parameter_value(mi, 'Tiling', unreal.LinearColor(ex / tile, ey / tile, 0, 0))
    if tint: MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(tint[0], tint[1], tint[2], 1))
    MEL.update_material_instance(mi); EA.save_loaded_asset(mi, False)
    c.set_material(0, mi)
    res['ground'][label] = [round(ex / tile, 2), round(ey / tile, 2)]
for lb in ('S22_Garden_0', 'S22_Garden_1', 'S22_Garden_2', 'S22_Garden_3', 'S22_Garden_4', 'S25_SoilBed0', 'S25_SoilBed1', 'S25_SoilBed2', 'S25_SoilBed3',
           'S27_Bed_North0', 'S27_Bed_North1', 'S27_Bed_North2', 'S27_Bed_North3', 'S27_Bed_GarageWest', 'S27_Bed_ServiceEast', 'S27_Bed_RetailEnd',
           'S27_GarageBenchPad', 'S27_RetailBenchPad'):
    ground_own(lb)
for lb in ('Sidewalk_E', 'Sidewalk_E_S12North', 'Sidewalk_W'):
    ground_own(lb, 200.0)
sl = one('S37_Balcony_Sledge')
if sl:
    sl.set_actor_rotation(R(0, 0, -96), False)
    lo, hi = bounds(sl)
    move_by(sl, dx=663.5 - (lo[0] + hi[0]) / 2, dy=-4482.4 - lo[1], dz=677.2 - lo[2])
    up = sl.get_actor_transform().transform_direction(V(0, 1, 0))
    res['sledge'] = {'bounds': [[round(v, 1) for v in bounds(sl)[0]], [round(v, 1) for v in bounds(sl)[1]]], 'long_axis_world': [round(up.x, 2), round(up.y, 2), round(up.z, 2)]}
result = res
print('S37C_FIX_A2', json.dumps(res, ensure_ascii=False)[:2500])
