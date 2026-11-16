# Stage 43 probe (nothing is saved): what the engine makes of a GLB - which assets, which material parents and
# parameters. Run: run_py.ps1 -Script mdl_ue_probe.py -Mark MDLP_      env MDL_PROBE = path of the glb
import os
import unreal

SRC = os.environ.get('MDL_PROBE', r'D:\dvor2007_work\megascans\plastic_crate_vifpcdyaw_high.glb')
DST = '/Game/Dvor2007/Models43/_Probe'


def log(s):
    unreal.log('MDLP_ ' + s)


t = unreal.AssetImportTask()
t.filename = SRC
t.destination_path = DST
t.automated = True
t.save = False
t.replace_existing = True
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
paths = [str(p) for p in t.imported_object_paths]
log('imported %d: %s' % (len(paths), paths[:12]))
for p in paths:
    o = unreal.load_asset(p.split('.')[0])
    if o is None:
        log('  none ' + p)
        continue
    c = o.get_class().get_name()
    if isinstance(o, unreal.StaticMesh):
        bb = o.get_bounding_box()
        s = bb.max - bb.min
        log('  MESH %s tris %d lods %d size (%.1f, %.1f, %.1f) min (%.1f, %.1f, %.1f) slots %s' % (p, o.get_num_triangles(0), o.get_num_lods(), s.x, s.y, s.z, bb.min.x, bb.min.y, bb.min.z,
            [(str(m.material_slot_name), m.material_interface.get_path_name() if m.material_interface else None) for m in o.static_materials]))
    elif isinstance(o, unreal.MaterialInstanceConstant):
        par = o.parent.get_path_name() if o.parent else None
        log('  MI %s parent %s' % (p, par))
        log('     tex %s' % [(str(x.parameter_info.name), x.parameter_value.get_path_name() if x.parameter_value else None) for x in o.texture_parameter_values])
        log('     scalar %s' % [(str(x.parameter_info.name), round(x.parameter_value, 3)) for x in o.scalar_parameter_values])
        log('     vector %s' % [(str(x.parameter_info.name), [round(x.parameter_value.r, 3), round(x.parameter_value.g, 3), round(x.parameter_value.b, 3), round(x.parameter_value.a, 3)]) for x in o.vector_parameter_values])
    elif isinstance(o, unreal.Texture2D):
        log('  TEX %s %dx%d comp %s srgb %s' % (p, o.blueprint_get_size_x(), o.blueprint_get_size_y(), str(o.get_editor_property('compression_settings')), o.get_editor_property('srgb')))
    else:
        log('  %s %s' % (c, p))
