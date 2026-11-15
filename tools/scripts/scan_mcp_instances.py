# Scan trial (editor python through MCP): the instances of M_Dvor_Scan - one per kind of surface. Run alone to change
# colours and sizes without rebuilding the master (scan_mcp_material.py runs this file at its end).
#   name -> (scan, scalar parameters, vector parameters)
# The scans are 2 x 2 m, so TileCm stays 200 unless a pattern has to be scaled on purpose.
import json
import unreal

EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
DST = '/Game/Dvor2007/Scans'
ires = {'errors': [], 'instances': {}}
master = unreal.load_asset(DST + '/M_Dvor_Scan')

INST = {
    # bedroom walls, as scanned: an old dark green damask
    'MI_Scan_WallpaperGreen': ('Wallpaper', {'TileCm': 200, 'FarAmount': 0.0, 'MacroAmount': 0.10, 'MacroCm': 500}, {'Tint': (1.6, 1.6, 1.6, 1)}),
    # bedroom walls in the colours the room has now: the same paper faded to beige (pattern, relief and stains stay)
    'MI_Scan_Wallpaper':    ('Wallpaper', {'TileCm': 200, 'FarAmount': 0.0, 'MacroAmount': 0.10, 'MacroCm': 500, 'Saturation': 0.25}, {'Tint': (7.4, 5.3, 4.0, 1)}),
    'MI_Scan_WoodFloor':    ('WoodFloor', {'TileCm': 200, 'Rot90': 1, 'FarAmount': 0.0, 'MacroAmount': 0.12, 'MacroCm': 500, 'AOColor': 0.7}, {'Tint': (1.0, 0.72, 0.55, 1)}),
    # stairwell: the oil-painted lower part of the walls; grey of the plaster x Tint = the old dado blue (0.075, 0.19, 0.36)
    'MI_Scan_PlasterDado':  ('Plaster', {'TileCm': 200, 'FarAmount': 0.0, 'Saturation': 0.0, 'RoughMin': 0.28, 'RoughMax': 0.62, 'MacroAmount': 0.18, 'MacroCm': 450, 'AOColor': 0.8},
                             {'Tint': (0.18, 0.45, 0.86, 1)}),
    # the whitewash above the dado. Tint well under 1: with a light wall the whole stairwell got twice brighter (the light
    # bounces), the lamp burned out and the graffiti faded - the first game run showed it; this keeps the old dirty ochre
    'MI_Scan_PlasterWhite': ('Plaster', {'TileCm': 200, 'FarAmount': 0.0, 'Saturation': 0.5, 'MacroAmount': 0.2, 'MacroCm': 600, 'AOColor': 0.8},
                             {'Tint': (0.58, 0.53, 0.43, 1), 'OffsetCm': (57, 83, 0, 0)}),
    'MI_Scan_FloorTiles':   ('FloorTiles', {'TileCm': 200, 'FarAmount': 0.0, 'MacroAmount': 0.12, 'MacroCm': 500, 'AOColor': 0.7, 'RoughMin': 0.0, 'RoughMax': 0.92}, {'Tint': (1.35, 1.25, 1.15, 1)}),
    # yard: rain response as on the old asphalt (MI_Surf_asphalt_wet_94x82). The scan is a brownish dry asphalt; the first
    # game run with Tint 1.7-2.0 and "water in the low places only" looked dry and brown beside the old wet black one, so:
    # greyer (Saturation), barely lighter than scanned, wet nearly everywhere, a stronger grain for the sparkle
    'MI_Scan_Asphalt':      ('Asphalt', {'TileCm': 200, 'FarStart': 500, 'FarRange': 1800, 'FarAmount': 0.6, 'FarScale': 0.23, 'MacroAmount': 0.28, 'MacroCm': 900, 'AOColor': 0.7,
                                         'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 0.85, 'WetRoughness': 0.2, 'WetDarken': 0.55, 'WetByHeight': 0.3,
                                         'RoughMin': 0.3, 'RoughMax': 0.9, 'HeightCm': 2.0}, {'Tint': (1.1, 1.1, 1.12, 1)}),
    'MI_Scan_AsphaltWalk':  ('Asphalt', {'TileCm': 170, 'Rot90': 1, 'FarStart': 500, 'FarRange': 1800, 'FarAmount': 0.6, 'FarScale': 0.23, 'MacroAmount': 0.22, 'MacroCm': 600, 'AOColor': 0.7,
                                         'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 1.0, 'WetRoughness': 0.2, 'WetDarken': 0.6, 'WetByHeight': 0.25,
                                         'RoughMin': 0.3, 'RoughMax': 0.9, 'HeightCm': 2.0}, {'Tint': (1.2, 1.18, 1.16, 1), 'OffsetCm': (71, 39, 0, 0)}),
    'MI_Scan_Concrete':     ('ConcreteWall', {'TileCm': 200, 'FarAmount': 0.3, 'MacroAmount': 0.15, 'MacroCm': 700, 'WetResponse': 0.4, 'WetRoughness': 0.3, 'WetDarken': 0.75}, {'Tint': (0.8, 0.8, 0.8, 1)}),
}
over = globals().pop('SCAN_INST_OVERRIDE', None)          # {name: (scan, scalars, vectors)} from a caller trying something out
if over:
    INST.update(over)
for name, (key, sc, vec) in INST.items():
    ip = DST + '/' + name
    mi = EA.load_asset(ip) if EA.does_asset_exist(ip) else None
    if mi is None:
        mi = AT.create_asset(name, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property('parent', master)
    MEL.clear_all_material_instance_parameters(mi)
    for pn, kind in (('TexD', 'D'), ('TexN', 'N'), ('TexORD', 'ORD')):
        t = unreal.load_asset('%s/%s/T_Scan_%s_%s' % (DST, key, key, kind))
        if t is None:
            ires['errors'].append('no texture %s %s' % (key, kind))
            continue
        MEL.set_material_instance_texture_parameter_value(mi, pn, t)
    for k, v in sc.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, float(v))
    for k, v in vec.items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    MEL.update_material_instance(mi)
    ires['instances'][name] = bool(EA.save_loaded_asset(mi, False))
print('SCAN_INSTANCES', json.dumps(ires))
result = ires
