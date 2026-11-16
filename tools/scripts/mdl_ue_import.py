# Stage 43 (editor commandlet): the prepared models go into the project.
#   run_py.ps1 -Script mdl_ue_import.py -Mark MDLI_      env MDL_KEYS = "a,b" to take only some
#   /Game/Dvor2007/Models43/_Mat/M_Dvor_Prop, M_Dvor_PropMasked   one material for all props (rain response of the game)
#   /Game/Dvor2007/Models43/<key>/StaticMeshes|Materials|Textures  what the engine makes of <ready>/<key>/<key>.glb
#   /Game/Dvor2007/Models43/<key>/MI_<material>                    instances of the prop material with the model's pictures
# Opaque and cut-out materials are replaced by instances of the prop material; see-through ones (car glass) keep the
# engine's own glTF material. Meshes get a box for collision, distance copies, and Nanite when heavy and opaque.
# A key whose folder exists is skipped (the commandlet cannot replace assets: delete the folder on disk to redo it).
# -> D:\dvor2007_work\auto\mdl_ue_import.json
import glob, io, json, os
import unreal

EA = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
READY = r'D:\dvor2007_work\models\ready'
DST = '/Game/Dvor2007/Models43'
ONLY = [k for k in os.environ.get('MDL_KEYS', '').split(',') if k]
res = {'errors': [], 'keys': {}}
OUT = r'D:\dvor2007_work\auto\mdl_ue_import.json'
if os.path.exists(OUT):                      # keys imported by earlier runs stay in the report
    try:
        res['keys'] = json.load(io.open(OUT, encoding='utf-8')).get('keys', {})
    except Exception:
        pass


def ensure_collision(sm):
    # The static mesh editor subsystem does not exist in the commandlet: the box is written into the body setup by hand.
    bs = sm.get_editor_property('body_setup')
    if bs is None:
        return 'no body setup'
    agg = bs.get_editor_property('agg_geom')
    if len(agg.get_editor_property('box_elems')) or len(agg.get_editor_property('convex_elems')):
        return ''
    bb = sm.get_bounding_box()
    c = (bb.min + bb.max) * 0.5
    s = bb.max - bb.min
    be = unreal.KBoxElem()
    be.set_editor_property('center', c)
    be.set_editor_property('x', max(s.x, 1.0))
    be.set_editor_property('y', max(s.y, 1.0))
    be.set_editor_property('z', max(s.z, 1.0))
    agg.set_editor_property('box_elems', [be])
    bs.set_editor_property('agg_geom', agg)
    return 'box'


def log(s):
    unreal.log('MDLI_ ' + s)


# ---------------------------------------------------------------- the prop material
mpc = None
AR = unreal.AssetRegistryHelpers.get_asset_registry()
for a in AR.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'MaterialParameterCollection')):
    if str(a.asset_name) == 'MPC_Dvor_Weather':
        mpc = a.get_asset()
if mpc is None:
    res['errors'].append('MPC_Dvor_Weather not found')
ST = unreal.MaterialSamplerType
CODE = r"""
float4 dd = Texture2DSample(TexD, TexDSampler, UV);
float3 mr = Texture2DSample(TexMR, TexMRSampler, UV).rgb;
float ao = Texture2DSample(TexAO, TexAOSampler, UV).r;
float2 nxy = Texture2DSample(TexN, TexNSampler, UV).rg * 2.0 - 1.0;
nxy.y *= lerp(1.0, -1.0, FlipG);
// rain: what looks up gets wetter than what hangs down
float up = saturate(VN.z * 0.75 + 0.45);
float wet = saturate(Wetness * WetResp * up);
float3 col = dd.rgb * Tint.rgb * Bright * lerp(1.0, WetDarken, wet);
float r = lerp(saturate(mr.g * RoughScale + RoughAdd), WetRough, wet * (1.0 - 0.5 * saturate(mr.b * MetalScale)));
float nz = sqrt(saturate(1.0 - dot(nxy, nxy)));
Nrm = normalize(float3(nxy * NStr * (1.0 - 0.4 * wet), max(nz, 0.05)));
Rough = r;
Metal = saturate(mr.b * MetalScale);
AO = lerp(1.0, ao, AOAmt);
Alpha = dd.a;                // the Tint pin arrives as three numbers: no fourth one to take
return col;
"""


def build_master(name, masked):
    path = DST + '/_Mat/' + name
    m = EA.load_asset(path) if EA.does_asset_exist(path) else None
    if m is None:
        m = AT.create_asset(name, DST + '/_Mat', unreal.Material, unreal.MaterialFactoryNew())
    else:
        MEL.delete_all_material_expressions(m)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    m.set_editor_property('used_with_nanite', True)
    if masked:
        m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property('two_sided', True)

    def E(cls, x, y, **props):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e

    white = unreal.load_asset('/Engine/EngineResources/WhiteSquareTexture')
    flat = unreal.load_asset('/Engine/EngineMaterials/DefaultNormal')
    ins = [('UV', E(unreal.MaterialExpressionTextureCoordinate, -1500, -300)), ('VN', E(unreal.MaterialExpressionVertexNormalWS, -1500, -200))]
    y = -100
    for code_name, pname, t, st in (('TexD', 'BaseColor', white, ST.SAMPLERTYPE_COLOR), ('TexN', 'Normal', flat, ST.SAMPLERTYPE_NORMAL),
                                    ('TexMR', 'MetalRough', white, ST.SAMPLERTYPE_LINEAR_COLOR), ('TexAO', 'Occlusion', white, ST.SAMPLERTYPE_LINEAR_COLOR)):
        ins.append((code_name, E(unreal.MaterialExpressionTextureObjectParameter, -1500, y, parameter_name=pname, texture=t, sampler_type=st)))
        y += 150
    for code_name, pname, default in (('Bright', 'Brightness', 1.0), ('RoughScale', 'RoughScale', 1.0), ('RoughAdd', 'RoughAdd', 0.0), ('MetalScale', 'MetalScale', 1.0), ('AOAmt', 'AOAmount', 1.0),
                                      ('NStr', 'NormalStrength', 1.0), ('FlipG', 'NormalFlipGreen', 0.0), ('WetResp', 'WetResponse', 0.6), ('WetDarken', 'WetDarken', 0.62), ('WetRough', 'WetRoughness', 0.14)):
        ins.append((code_name, E(unreal.MaterialExpressionScalarParameter, -1100, y, parameter_name=pname, default_value=default)))
        y += 90
    ins.append(('Tint', E(unreal.MaterialExpressionVectorParameter, -1100, y, parameter_name='Tint', default_value=unreal.LinearColor(1, 1, 1, 1))))
    y += 200
    if mpc is not None:
        wet = E(unreal.MaterialExpressionCollectionParameter, -1100, y)
        wet.set_editor_property('collection', mpc)
        wet.set_editor_property('parameter_name', 'Wetness')
    else:
        wet = E(unreal.MaterialExpressionConstant, -1100, y, r=0.0)
    ins.append(('Wetness', wet))
    cu = E(unreal.MaterialExpressionCustom, -500, 0)
    cu.set_editor_property('code', CODE)
    cu.set_editor_property('description', 'DvorProp')
    cu.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    arr = []
    for n, _ in ins:
        ci = unreal.CustomInput()
        ci.set_editor_property('input_name', n)
        arr.append(ci)
    cu.set_editor_property('inputs', arr)
    outs = []
    for n, t in (('Rough', unreal.CustomMaterialOutputType.CMOT_FLOAT1), ('Nrm', unreal.CustomMaterialOutputType.CMOT_FLOAT3), ('AO', unreal.CustomMaterialOutputType.CMOT_FLOAT1),
                 ('Metal', unreal.CustomMaterialOutputType.CMOT_FLOAT1), ('Alpha', unreal.CustomMaterialOutputType.CMOT_FLOAT1)):
        co = unreal.CustomOutput()
        co.set_editor_property('output_name', n)
        co.set_editor_property('output_type', t)
        outs.append(co)
    cu.set_editor_property('additional_outputs', outs)
    for n, e in ins:
        if not MEL.connect_material_expressions(e, '', cu, n):
            res['errors'].append('link ' + n)
    P = unreal.MaterialProperty
    props = [('', P.MP_BASE_COLOR), ('Rough', P.MP_ROUGHNESS), ('Nrm', P.MP_NORMAL), ('AO', P.MP_AMBIENT_OCCLUSION), ('Metal', P.MP_METALLIC)]
    if masked:
        props.append(('Alpha', P.MP_OPACITY_MASK))
    for out_name, prop in props:
        if not MEL.connect_material_property(cu, out_name, prop):
            res['errors'].append('property %s %s' % (name, prop))
    MEL.recompile_material(m)
    EA.save_loaded_asset(m, False)
    return m


M_OPAQUE = build_master('M_Dvor_Prop', False)
M_MASKED = build_master('M_Dvor_PropMasked', True)
log('masters ok, errors %s' % res['errors'])


# ---------------------------------------------------------------- import
def texparam(mi, name):
    for t in mi.texture_parameter_values:
        if str(t.parameter_info.name) == name:
            return t.parameter_value
    return None


def scalar(mi, name, default):
    for s in mi.scalar_parameter_values:
        if str(s.parameter_info.name) == name:
            return s.parameter_value
    return default


def vector(mi, name):
    for v in mi.vector_parameter_values:
        if str(v.parameter_info.name) == name:
            return v.parameter_value
    return None


keys = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(READY, '*', '*.glb')))
for key in keys:
    if ONLY and key not in ONLY:
        continue
    folder = DST + '/' + key
    if EA.does_directory_exist(folder) and EA.list_assets(folder, True, False):
        log('skip %s (exists)' % key)
        continue
    t = unreal.AssetImportTask()
    t.filename = os.path.join(READY, key, key + '.glb')
    t.destination_path = DST
    t.automated = True
    t.save = True
    t.replace_existing = True
    AT.import_asset_tasks([t])
    paths = [str(p).split('.')[0] for p in t.imported_object_paths]
    info = {'meshes': [], 'materials': [], 'textures': 0}
    mats = {}
    meshes = []
    for p in paths:
        o = unreal.load_asset(p)
        if isinstance(o, unreal.StaticMesh):
            meshes.append(o)
        elif isinstance(o, unreal.MaterialInstanceConstant):
            mats[o.get_path_name()] = o
        elif isinstance(o, unreal.Texture):
            info['textures'] += 1
    # one instance of the prop material per imported material
    repl = {}
    for mp, mi in mats.items():
        parent = mi.parent.get_name() if mi.parent else ''
        low = parent.lower()
        if 'transparent' in low or 'blend' in low or 'transmission' in low or 'unlit' in low:
            info['materials'].append([mi.get_name(), parent, 'kept'])
            continue
        masked = 'mask' in low
        name = 'MI_' + mi.get_name()
        ni = AT.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        if ni is None:
            res['errors'].append('no instance ' + name)
            continue
        MEL.set_material_instance_parent(ni, M_MASKED if masked else M_OPAQUE)
        d, n, mr, ao = texparam(mi, 'BaseColorTexture'), texparam(mi, 'NormalTexture'), texparam(mi, 'MetallicRoughnessTexture'), texparam(mi, 'OcclusionTexture')
        if d:
            MEL.set_material_instance_texture_parameter_value(ni, 'BaseColor', d)
        if n:
            MEL.set_material_instance_texture_parameter_value(ni, 'Normal', n)
        if mr:
            MEL.set_material_instance_texture_parameter_value(ni, 'MetalRough', mr)
        if ao:
            MEL.set_material_instance_texture_parameter_value(ni, 'Occlusion', ao)
        MEL.set_material_instance_scalar_parameter_value(ni, 'RoughScale', scalar(mi, 'RoughnessFactor', 1.0))
        MEL.set_material_instance_scalar_parameter_value(ni, 'MetalScale', scalar(mi, 'MetallicFactor', 1.0) if mr else scalar(mi, 'MetallicFactor', 0.0))
        bc = vector(mi, 'BaseColorFactor')
        if bc is not None:
            MEL.set_material_instance_vector_parameter_value(ni, 'Tint', bc)
        if '_ds' in low or masked:
            ov = ni.get_editor_property('base_property_overrides')
            ov.set_editor_property('override_two_sided', True)
            ov.set_editor_property('two_sided', True)
            ni.set_editor_property('base_property_overrides', ov)
        MEL.update_material_instance(ni)
        EA.save_loaded_asset(ni, False)
        repl[mp] = ni
        flip = None
        if n:
            try:
                flip = bool(n.get_editor_property('flip_green_channel'))
            except Exception:
                pass
        info['materials'].append([mi.get_name(), parent, 'masked' if masked else 'opaque', scalar(mi, 'RoughnessFactor', 1.0), scalar(mi, 'MetallicFactor', -1.0), bool(d), bool(n), bool(mr), flip])
    for sm in meshes:
        sms = sm.static_materials
        opaque = True
        changed = False
        for i, s in enumerate(sms):
            mi = s.material_interface
            if mi is not None and mi.get_path_name() in repl:
                sm.set_material(i, repl[mi.get_path_name()])
                changed = True
                if repl[mi.get_path_name()].parent == M_MASKED:
                    opaque = False
            else:
                opaque = False if mi is not None else opaque
        tris = sm.get_num_triangles(0)
        try:
            ensure_collision(sm)
        except Exception as e:
            res['errors'].append('collision %s %s' % (sm.get_name(), e))
        nan = False
        if tris >= 3000 and opaque:
            try:
                ns = sm.get_editor_property('nanite_settings')
                ns.set_editor_property('enabled', True)
                sm.set_editor_property('nanite_settings', ns)
                nan = True
            except Exception as e:
                res['errors'].append('nanite %s %s' % (sm.get_name(), e))
        EA.save_loaded_asset(sm, False)
        bb = sm.get_bounding_box()
        s = bb.max - bb.min
        info['meshes'].append({'path': sm.get_path_name(), 'name': sm.get_name(), 'tris': tris, 'lods': sm.get_num_lods(), 'nanite': nan, 'size': [round(s.x, 1), round(s.y, 1), round(s.z, 1)],
                               'min': [round(bb.min.x, 1), round(bb.min.y, 1), round(bb.min.z, 1)], 'slots': len(sms), 'opaque': opaque})
    res['keys'][key] = info
    log('%s: meshes %d (%s), materials %d, textures %d' % (key, len(meshes), ', '.join('%s %d tri' % (m['name'], m['tris']) for m in info['meshes'])[:300], len(mats), info['textures']))
    json.dump(res, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- every mesh of the folder gets its box (also those of earlier runs)
fixed = 0
flt = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath('/Script/Engine', 'StaticMesh')], package_paths=[DST], recursive_paths=True)
allm = AR.get_assets(flt)
col = {}
for a in allm:
    sm = a.get_asset()
    try:
        r = ensure_collision(sm)
        if r == 'box':
            EA.save_loaded_asset(sm, False)
            fixed += 1
        bs = sm.get_editor_property('body_setup')
        col[sm.get_name()] = len(bs.get_editor_property('agg_geom').get_editor_property('box_elems')) if bs else -1
    except Exception as e:
        res['errors'].append('box %s %s' % (sm.get_name(), e))
for k, info in res['keys'].items():
    for m in info['meshes']:
        m['boxes'] = col.get(m['name'], -1)
json.dump(res, io.open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
log('done: keys %d, meshes in folder %d, boxes added now %d, errors %d %s' % (len(res['keys']), len(allm), fixed, len(res['errors']), res['errors'][:6]))
