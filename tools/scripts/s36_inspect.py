# Stage 36: read-only inspection of the assets the stage is going to touch (furries, FP arms, knife).
import unreal, json, traceback

OUT = r'D:\dvor2007_work\auto\s36_inspect.json'
res = {}


def mat_info(mi):
    d = {'mat': mi.get_path_name() if mi else None}
    if not mi:
        return d
    try:
        base = mi.get_base_material()
        d['base'] = base.get_path_name()
        d['blend'] = str(base.get_editor_property('blend_mode'))
        d['two_sided'] = bool(base.get_editor_property('two_sided'))
        d['shading'] = str(base.get_editor_property('shading_model'))
        chain = []
        cur = mi
        while isinstance(cur, unreal.MaterialInstance):
            par = cur.get_editor_property('parent')
            chain.append(par.get_path_name() if par else None)
            cur = par
        d['parents'] = chain
        if isinstance(mi, unreal.MaterialInstanceConstant):
            d['tex'] = {str(n): (unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, n).get_path_name()
                                 if unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, n) else None)
                        for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(base)}
            d['scalars'] = {str(n): unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, n)
                            for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(base)}
        else:
            d['tex_names'] = [str(n) for n in unreal.MaterialEditingLibrary.get_texture_parameter_names(base)]
            d['scalar_names'] = [str(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(base)]
            d['vector_names'] = [str(n) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(base)]
    except Exception as e:
        d['err'] = repr(e)
    return d


def bones_of(sk):
    out = []
    try:
        skel = sk.get_editor_property('skeleton')
        pose = unreal.AnimPoseExtensions.get_reference_pose(skel)
        names = unreal.AnimPoseExtensions.get_bone_names(pose)
        for n in names:
            t = unreal.AnimPoseExtensions.get_bone_pose(pose, n, unreal.AnimPoseSpaces.WORLD)
            l = t.translation
            r = t.rotation.rotator()
            par = unreal.AnimPoseExtensions.find_bone_parent_name(pose, n)
            out.append([str(n), str(par), round(l.x, 2), round(l.y, 2), round(l.z, 2), round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)])
    except Exception as e:
        out.append(['ERR', repr(e)])
    return out


def sk_info(path):
    d = {}
    sk = unreal.load_asset(path)
    if not sk:
        return {'missing': True}
    try:
        d['materials'] = [dict(slot=str(m.get_editor_property('material_slot_name')), **mat_info(m.get_editor_property('material_interface')))
                          for m in sk.get_editor_property('materials')]
    except Exception as e:
        d['materials_err'] = repr(e)
    try:
        ss = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
        d['lods'] = ss.get_lod_count(sk)
        d['verts'] = [ss.get_num_verts(sk, i) for i in range(ss.get_lod_count(sk))]
    except Exception as e:
        d['lod_err'] = repr(e)
    try:
        b = sk.get_bounds()
        d['bounds'] = [round(v, 1) for v in (b.origin.x, b.origin.y, b.origin.z, b.box_extent.x, b.box_extent.y, b.box_extent.z)]
    except Exception as e:
        d['bounds_err'] = repr(e)
    try:
        pa = sk.get_editor_property('physics_asset')
        d['physics'] = pa.get_path_name() if pa else None
    except Exception as e:
        d['phys_err'] = repr(e)
    try:
        li = sk.get_editor_property('lod_info')
        d['cpu_access'] = [bool(x.get_editor_property('allow_cpu_access')) for x in li]
    except Exception as e:
        d['cpu_err'] = repr(e)
    d['bones'] = bones_of(sk)
    return d


def sm_info(path):
    sm = unreal.load_asset(path)
    if not sm:
        return {'missing': True}
    d = {}
    try:
        b = sm.get_bounding_box()
        d['box'] = [round(v, 2) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]
        d['tris'] = sm.get_num_triangles(0)
        d['materials'] = [mat_info(sm.get_material(i)) for i in range(len(sm.static_materials))]
    except Exception as e:
        d['err'] = repr(e)
    return d


try:
    res['furries'] = {}
    for n in ['fox', 'hare', 'raccoon', 'hyena', 'cat_v1', 'cat_v2_fursuit', 'skunk', 'bear_v1', 'bear_v2_fursuit']:
        res['furries'][n] = sk_info('/Game/Dvor2007/Characters/Furries/%s/SK_%s' % (n, n))
    res['arms'] = sk_info('/Game/Dvor2007/ThirdParty/Hands/MetaHuman/SKM_MH_ArmsFP')
    res['static'] = {}
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for a in reg.get_assets_by_path('/Game/SovietKitchen/Meshes/Objects', recursive=False):
        nm = str(a.asset_name)
        if 'nife' in nm or 'ork' in nm or 'leaver' in nm or 'xe' in nm or 'ammer' in nm or 'Pan' in nm or 'pan' in nm:
            res['static'][nm] = sm_info(str(a.package_name) + '.' + nm)
    res['static']['chair_leg'] = sm_info('/Game/Dvor2007/ThirdParty/Meshy/Room/weapon_chair_leg/SM_weapon_chair_leg')
    res['static']['cigarette'] = sm_info('/Game/Dvor2007/Weapons/SM_Cigarette')
    res['kitchen_objects'] = sorted(str(a.asset_name) for a in reg.get_assets_by_path('/Game/SovietKitchen/Meshes/Objects', recursive=False))
    res['weapons_dir'] = sorted(str(a.asset_name) + ':' + str(a.asset_class_path.asset_name) for a in reg.get_assets_by_path('/Game/Dvor2007/Weapons', recursive=True))
    res['pp'] = sorted(str(a.asset_name) for a in reg.get_assets_by_path('/Game/Dvor2007/PostProcess', recursive=True))
    res['blood'] = {str(a.asset_name): mat_info(unreal.load_asset(str(a.package_name) + '.' + str(a.asset_name)))
                    for a in reg.get_assets_by_path('/Game/Dvor2007/FX/Blood', recursive=True)
                    if str(a.asset_class_path.asset_name).startswith('Material')}
except Exception:
    res['fatal'] = traceback.format_exc()

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
unreal.log('S36_INSPECT done ' + OUT)
