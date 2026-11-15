# Stage 39 survey (editor commandlet, read-only): what the nine furry rigs look like, which ready motions the project
# already holds (the engine mannequin set) and which retarget classes the engine's Python exposes.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s39_survey.py -Mark S39_
import json
import traceback
import unreal

OUT = r'D:\dvor2007_work\auto\s39_survey.json'
res = {'api': {}, 'species': {}, 'manny': {}, 'clips': {}, 'rigs': [], 'errors': []}


def log(s):
    unreal.log('S39_ ' + str(s))


def guard(name, fn):
    try:
        return fn()
    except Exception:
        res['errors'].append({'where': name, 'trace': traceback.format_exc()})
        log('ERR ' + name)
        return None


for cls in ['IKRigController', 'IKRetargeterController', 'IKRetargetBatchOperation', 'IKRigDefinitionFactory',
            'IKRetargetFactory', 'AnimPoseExtensions', 'AnimPoseEvaluationOptions', 'SkeletonModifier',
            'RetargetSourceOrTarget', 'RetargetAutoAlignMethod', 'AutoRigTemplate', 'IKRetargetOpControllerBase',
            'IKRetargetFKChainsController', 'IKRetargetIKChainsController', 'IKRetargetPelvisMotionController',
            'IKRetargetRunIKRigController', 'IKRetargetRootMotionController', 'BlendSpace', 'BlendSpaceFactoryNew',
            'Skeleton', 'AnimSequence', 'AnimationLibrary', 'DvorPyTools']:
    c = getattr(unreal, cls, None)
    res['api'][cls] = sorted([m for m in dir(c) if not m.startswith('_')]) if c else None

APE = unreal.AnimPoseExtensions
SP = unreal.AnimPoseSpaces
SPECIES = ['bear_v1', 'bear_v2_fursuit', 'cat_v1', 'cat_v2_fursuit', 'fox', 'hare', 'hyena', 'raccoon', 'skunk']


def xf(t):
    l, r, s = t.translation, t.rotation, t.scale3d
    return [round(l.x, 3), round(l.y, 3), round(l.z, 3), round(r.x, 5), round(r.y, 5), round(r.z, 5), round(r.w, 5),
            round(s.x, 4), round(s.y, 4), round(s.z, 4)]


def rig_of(mesh, probe_anim):
    out = {}
    skel = mesh.get_editor_property('skeleton')
    out['skeleton'] = skel.get_path_name()
    b = mesh.get_bounds()
    out['bounds_origin'] = [b.origin.x, b.origin.y, b.origin.z]
    out['bounds_extent'] = [b.box_extent.x, b.box_extent.y, b.box_extent.z]
    pose = APE.get_reference_pose(skel)
    names = [str(n) for n in APE.get_bone_names(pose)]
    out['bones'] = []
    for n in names:
        parent = ''
        if probe_anim:
            path = unreal.AnimationLibrary.find_bone_path_to_root(probe_anim, n)
            parent = str(path[1]) if len(path) > 1 else ''
        out['bones'].append({'name': n, 'parent': parent,
                             'local': xf(APE.get_bone_pose(pose, n, SP.LOCAL)),
                             'world': xf(APE.get_bone_pose(pose, n, SP.WORLD))})
    out['compatible'] = guard('compat', lambda: [s.get_path_name() for s in skel.get_editor_property('compatible_skeletons')])
    return out


def sample_clip(anim, bones, mesh=None, n=48):
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('extract_root_motion', False)
    if mesh:
        o.set_editor_property('optional_skeletal_mesh', mesh)
    length = anim.get_play_length()
    rows = []
    for i in range(n + 1):
        t = length * i / n
        pose = APE.get_anim_pose_at_time(anim, min(t, length - 1e-4), o)
        row = {'t': round(t, 4)}
        for b in bones:
            p = APE.get_bone_pose(pose, b, SP.WORLD).translation
            row[b] = [round(p.x, 2), round(p.y, 2), round(p.z, 2)]
        rows.append(row)
    return {'length': length, 'root_motion': bool(anim.get_editor_property('enable_root_motion')),
            'frames': unreal.AnimationLibrary.get_num_frames(anim), 'samples': rows}


ar = unreal.AssetRegistryHelpers.get_asset_registry()
for sp in SPECIES:
    def one(sp=sp):
        base = '/Game/Dvor2007/Characters/Furries/%s/' % sp
        mesh = unreal.load_asset(base + 'SK_' + sp)
        probe = unreal.load_asset(base + 'S24/A_%s_idle_anim' % sp)
        d = rig_of(mesh, probe)
        d['clips'] = {}
        for a in ar.get_assets_by_path(base, recursive=True):
            if str(a.asset_class_path.asset_name) != 'AnimSequence':
                continue
            anim = a.get_asset()
            d['clips'][str(a.package_name)] = sample_clip(anim, ['Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'Head'], None, 40)
        res['species'][sp] = d
        log('species %s bones=%d clips=%d' % (sp, len(d['bones']), len(d['clips'])))
    guard('species ' + sp, one)


def manny():
    mesh = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
    probe = unreal.load_asset('/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle')
    d = rig_of(mesh, probe)
    d['clips'] = {}
    for a in ar.get_assets_by_path('/Game/Characters/Mannequins/Anims', recursive=True):
        cls = str(a.asset_class_path.asset_name)
        if cls != 'AnimSequence':
            d.setdefault('other', []).append([str(a.package_name), cls])
            continue
        anim = a.get_asset()
        d['clips'][str(a.package_name)] = sample_clip(anim, ['root', 'pelvis', 'foot_l', 'foot_r', 'ball_l', 'ball_r', 'head'], None, 40)
    res['manny'] = d
    log('manny bones=%d clips=%d' % (len(d['bones']), len(d['clips'])))


guard('manny', manny)


def rigs():
    for cls in ['IKRigDefinition', 'IKRetargeter']:
        for a in ar.get_assets_by_class(unreal.TopLevelAssetPath('/Script/IKRig', cls), True):
            res['rigs'].append([cls, str(a.package_name)])
    log('rig assets %d' % len(res['rigs']))


guard('rigs', rigs)

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)
log('written %s errors=%d' % (OUT, len(res['errors'])))
