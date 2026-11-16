# Scan trial (editor python through MCP): the instances of M_Dvor_Scan - one per kind of surface. Run alone to change
# colours and sizes without rebuilding the master (scan_mcp_material.py runs this file at its end).
#   name -> (scan, scalar parameters, vector parameters)
# The scans are 2 x 2 m, so TileCm stays 200 unless a pattern has to be scaled on purpose.
import json, os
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
                                         'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 0.85, 'WetRoughness': 0.2, 'WetDarken': 0.55, 'WetByHeight': 0.3, 'WaterSheets': 0.6,
                                         'RoughMin': 0.3, 'RoughMax': 0.9, 'HeightCm': 2.0}, {'Tint': (1.1, 1.1, 1.12, 1)}),
    'MI_Scan_AsphaltWalk':  ('Asphalt', {'TileCm': 170, 'Rot90': 1, 'FarStart': 500, 'FarRange': 1800, 'FarAmount': 0.6, 'FarScale': 0.23, 'MacroAmount': 0.22, 'MacroCm': 600, 'AOColor': 0.7,
                                         'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 1.0, 'WetRoughness': 0.2, 'WetDarken': 0.6, 'WetByHeight': 0.25, 'WaterSheets': 0.45,
                                         'RoughMin': 0.3, 'RoughMax': 0.9, 'HeightCm': 2.0}, {'Tint': (1.2, 1.18, 1.16, 1), 'OffsetCm': (71, 39, 0, 0)}),
    # ---------------- the second wave (2026-11-15)
    # the stairwell ceilings: whitewash coming off in flakes. Dark and yellowish on purpose: the stairwell is lit by one
    # bare lamp, and a light ceiling made the whole place twice brighter in the trial (see MI_Scan_PlasterWhite)
    'MI_Scan_CeilingStair': ('Ceiling', {'TileCm': 220, 'FarAmount': 0.0, 'MacroAmount': 0.25, 'MacroCm': 450, 'Saturation': 0.7, 'AOColor': 0.7},
                             {'Tint': (0.35, 0.315, 0.26, 1), 'OffsetCm': (37, 61, 0, 0)}),
    # the bathroom ceiling: the same flaking whitewash, lighter and without the yellow of the stairwell (with the scan's
    # own colour the small room came out more than twice darker than with the old white ceiling)
    'MI_Scan_CeilingBath':  ('Ceiling', {'TileCm': 200, 'FarAmount': 0.0, 'MacroAmount': 0.15, 'MacroCm': 400, 'Saturation': 0.6, 'AOColor': 0.8},
                             {'Tint': (1.4, 1.4, 1.34, 1), 'OffsetCm': (83, 17, 0, 0)}),
    # kitchen walls: an old paper with an ochre flower ornament on linen; the scanned patch is 1 x 1 m. As scanned it is
    # more than twice darker than the plain beige that hung here (the ornament is dense), and the kitchen went dim; the
    # tint brings most of the light back (the linen ground ends near white, more is not possible)
    'MI_Scan_KitchenWall':  ('DecorWallpaper', {'TileCm': 100, 'FarAmount': 0.0, 'MacroAmount': 0.10, 'MacroCm': 500, 'Saturation': 0.75}, {'Tint': (1.9, 1.85, 1.7, 1)}),
    # kitchen floor: checkered linoleum tiles with a little shine left on them. The scanned squares are 17 cm; laid one and
    # a half times larger they are the 25 cm tiles such kitchens had
    'MI_Scan_Linoleum':     ('Linoleum', {'TileCm': 300, 'FarAmount': 0.0, 'MacroAmount': 0.12, 'MacroCm': 500, 'AOColor': 0.75, 'RoughMin': 0.25, 'RoughMax': 0.8},
                             {'Tint': (1.0, 0.92, 0.84, 1)}),
    # the soil beds by the shop street: wet fallen leaves. The scanned patch is only 36 cm; laid twice as large it still
    # reads as leaves, and the cloud picture and the far layer break up the repeat
    'MI_Scan_Leaves':       ('Leaves', {'TileCm': 72, 'FarStart': 350, 'FarRange': 1400, 'FarAmount': 0.55, 'FarScale': 0.31, 'MacroAmount': 0.35, 'MacroCm': 450, 'AOColor': 0.6,
                                        'Saturation': 0.7, 'WetResponse': 0.7, 'WetRoughness': 0.3, 'WetDarken': 0.7, 'WetByHeight': 0.3, 'RoughMin': 0.35, 'RoughMax': 0.95},
                             {'Tint': (1.5, 1.5, 1.6, 1)}),
    'MI_Scan_Concrete':     ('ConcreteWall', {'TileCm': 200, 'FarAmount': 0.3, 'MacroAmount': 0.15, 'MacroCm': 700, 'WetResponse': 0.4, 'WetRoughness': 0.3, 'WetDarken': 0.75}, {'Tint': (0.8, 0.8, 0.8, 1)}),
}
only = [n for n in os.environ.get('DVOR_SCAN_INST', '').split(',') if n]
if only:
    INST = {n: v for n, v in INST.items() if n in only}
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
