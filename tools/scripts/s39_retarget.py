# Stage 39: moves the engine mannequin's recorded motions onto the furry rigs (editor commandlet).
#   $env:S39_SPECIES='fox'; $env:S39_CLIPS='probe'   (default: every species, the whole list)
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s39_retarget.py -Mark S39R_
# Makes /Game/Dvor2007/Anim/Rigs/IK_Manny, IK_Furry_<species>, RTG_Manny_<species> and the retargeted sequences in
# /Game/Dvor2007/Anim/Lib/<species>/ (same names as the source clips), then samples the results into auto\s39_retarget_<tag>.json.
import json
import os
import traceback
import unreal

RIGS = '/Game/Dvor2007/Anim/Rigs'
LIB = '/Game/Dvor2007/Anim/Lib'
SRC = '/Game/Characters/Mannequins/Anims/'
ALL_SPECIES = ['bear_v1', 'bear_v2_fursuit', 'cat_v1', 'cat_v2_fursuit', 'fox', 'hare', 'hyena', 'raccoon', 'skunk']
SPECIES = [s for s in os.environ.get('S39_SPECIES', '').split(',') if s] or ALL_SPECIES
MODE = os.environ.get('S39_CLIPS', 'all')
TAG = os.environ.get('S39_TAG', 'run')
REBUILD_RIGS = os.environ.get('S39_REBUILD', '1') == '1'

DIRS8 = ['Fwd', 'Fwd_Left', 'Left', 'Bwd_Left', 'Bwd', 'Bwd_Right', 'Right', 'Fwd_Right']
CLIPS = ['Unarmed/MM_Idle']
CLIPS += ['Unarmed/Walk/MF_Unarmed_Walk_%s' % d for d in DIRS8]
CLIPS += ['Unarmed/Jog/MF_Unarmed_Jog_%s' % d for d in DIRS8]
CLIPS += ['Unarmed/Jump/MM_Dash', 'Unarmed/Jump/MM_Jump', 'Unarmed/Jump/MM_Fall_Loop', 'Unarmed/Jump/MM_Land']
CLIPS += ['Unarmed/Attack/MM_Attack_01', 'Unarmed/Attack/MM_Attack_02', 'Unarmed/Attack/MM_Attack_03', 'Unarmed/Attack/MM_ChargedAttack']
CLIPS += ['Rifle/HitReact/MM_HitReact_%s' % n for n in ['Back_Med_01', 'Front_Hvy_01', 'Front_Lgt_01', 'Front_Lgt_02', 'Front_Lgt_03', 'Front_Lgt_04', 'Front_Med_01', 'Front_Med_02']]
CLIPS += ['Death/MM_Death_%s' % n for n in ['Back_01', 'Front_01', 'Front_02', 'Front_03', 'Left_01', 'Right_01']]
PROBE = ['Unarmed/MM_Idle', 'Unarmed/Walk/MF_Unarmed_Walk_Fwd', 'Unarmed/Jog/MF_Unarmed_Jog_Fwd', 'Unarmed/Walk/MF_Unarmed_Walk_Left',
         'Unarmed/Jog/MF_Unarmed_Jog_Bwd', 'Unarmed/Attack/MM_Attack_01', 'Rifle/HitReact/MM_HitReact_Front_Med_01']
if MODE == 'probe':
    CLIPS = PROBE

ST = unreal.RetargetSourceOrTarget
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': [], 'species': {}, 'manny_chains': [], 'ops': []}


def log(s):
    unreal.log('S39R_ ' + str(s))


def guard(name, fn):
    try:
        return fn()
    except Exception:
        res['errors'].append({'where': name, 'trace': traceback.format_exc()})
        log('ERR %s: %s' % (name, traceback.format_exc().strip().splitlines()[-1]))
        return None


def fresh(path):
    if eal.does_asset_exist(path):
        eal.delete_asset(path)


def chains_of(c):
    out = []
    for ch in c.get_retarget_chains():
        out.append([str(ch.get_editor_property('chain_name')), str(ch.get_editor_property('start_bone').get_editor_property('bone_name')),
                    str(ch.get_editor_property('end_bone').get_editor_property('bone_name')), str(ch.get_editor_property('ik_goal_name'))])
    return out


def rig_manny(mesh):
    path = RIGS + '/IK_Manny'
    if eal.does_asset_exist(path):
        rig = unreal.load_asset(path)
        res['manny_chains'] = chains_of(unreal.IKRigController.get_controller(rig))
        return rig
    rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIGS, 'IK_Manny')
    c = unreal.IKRigController.get_controller(rig)
    log('manny set mesh %s' % c.set_skeletal_mesh(mesh))
    log('manny auto definition %s' % c.apply_auto_generated_retarget_definition())
    log('manny auto fbik %s' % c.apply_auto_fbik())
    res['manny_chains'] = chains_of(c)
    log('manny root=%s chains=%d solvers=%d goals=%d' % (c.get_retarget_root(), len(res['manny_chains']), c.get_num_solvers(), len(c.get_all_goals())))
    return rig


FURRY_CHAINS = [('Spine', 'Spine02', 'Spine', ''), ('Neck', 'neck', 'neck', ''), ('Head', 'Head', 'Head', ''),
                ('LeftClavicle', 'LeftShoulder', 'LeftShoulder', ''), ('LeftArm', 'LeftArm', 'LeftHand', ''),
                ('RightClavicle', 'RightShoulder', 'RightShoulder', ''), ('RightArm', 'RightArm', 'RightHand', ''),
                ('LeftLeg', 'LeftUpLeg', 'LeftFoot', 'LeftFootIK'), ('LeftFoot', 'LeftToeBase', 'LeftToeBase', ''),
                ('RightLeg', 'RightUpLeg', 'RightFoot', 'RightFootIK'), ('RightFoot', 'RightToeBase', 'RightToeBase', '')]


def rig_furry(sp, mesh):
    name = 'IK_Furry_' + sp
    path = RIGS + '/' + name
    existed = eal.does_asset_exist(path)
    if existed and not REBUILD_RIGS:
        return unreal.load_asset(path)
    rig = unreal.load_asset(path) if existed else unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIGS, name)
    c = unreal.IKRigController.get_controller(rig)
    ok = c.set_skeletal_mesh(mesh)
    auto = (not existed) and c.apply_auto_generated_retarget_definition()
    info = {'set_mesh': ok, 'auto': auto, 'auto_chains': chains_of(c), 'auto_root': str(c.get_retarget_root()),
            'auto_goals': [str(g.get_editor_property('goal_name')) for g in c.get_all_goals()]}
    # Same layout for every species (the nine rigs share bone names): the mannequin's chain names, the whole spine
    # (the engine's template takes only the top spine bone because these rigs count the spine downwards), feet on limb solvers.
    for ch in chains_of(c):
        c.remove_retarget_chain(ch[0])
    for g in list(info['auto_goals']):
        c.remove_goal(g)
    c.set_retarget_root('Hips')
    c.add_new_goal('LeftFootIK', 'LeftFoot')
    c.add_new_goal('RightFootIK', 'RightFoot')
    for n, a, b, g in FURRY_CHAINS:
        c.add_retarget_chain(n, a, b, g)
    while c.get_num_solvers() > 0:
        c.remove_solver(0)
    for goal, start in (('LeftFootIK', 'LeftUpLeg'), ('RightFootIK', 'RightUpLeg')):
        idx = c.add_solver('/Script/IKRig.IKRigLimbSolver')
        info.setdefault('solvers', []).append(idx)
        if idx >= 0:
            info.setdefault('start', []).append(c.set_start_bone(start, idx))
            info.setdefault('connect', []).append(c.connect_goal_to_solver(goal, idx))
            sc = c.get_solver_controller(idx)
            info.setdefault('solver_ctl', []).append(sc.get_class().get_name() if sc else None)
            if sc and hasattr(sc, 'get_solver_settings'):
                info['solver_settings'] = guard('solver settings', lambda: sc.get_solver_settings().export_text())
    c.set_root_motion_bone('Armature')
    info['chains'] = chains_of(c)
    info['root'] = str(c.get_retarget_root())
    res['species'].setdefault(sp, {})['rig'] = info
    log('%s rig: auto=%s auto_chains=%d final=%d solvers=%s' % (sp, auto, len(info['auto_chains']), len(info['chains']), info.get('solvers')))
    return rig


def describe_ops(rc):
    out = []
    for i in range(rc.get_num_retarget_ops()):
        oc = rc.get_op_controller(i)
        d = {'index': i, 'name': str(rc.get_op_name(i)), 'controller': oc.get_class().get_name() if oc else None, 'enabled': rc.get_retarget_op_enabled(i),
             'parent': str(rc.get_parent_op_by_name(rc.get_op_name(i)))}
        if oc and hasattr(oc, 'get_settings'):
            s = guard('op settings %d' % i, lambda: oc.get_settings())
            if s is not None:
                d['settings'] = guard('op export %d' % i, lambda: s.export_text())
        out.append(d)
    return out


def retargeter(sp, rig_src, rig_dst, mesh_src, mesh_dst):
    name = 'RTG_Manny_' + sp
    path = RIGS + '/' + name
    existed = eal.does_asset_exist(path)
    if existed and not REBUILD_RIGS:
        return unreal.load_asset(path)
    rtg = unreal.load_asset(path) if existed else at.create_asset(name, RIGS, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    if existed:
        rc.remove_all_ops()
        rc.reset_retarget_pose(rc.get_current_retarget_pose_name(ST.TARGET), [], ST.TARGET)
    rc.set_ik_rig(ST.SOURCE, rig_src)
    rc.set_ik_rig(ST.TARGET, rig_dst)
    rc.set_preview_mesh(ST.SOURCE, mesh_src)
    rc.set_preview_mesh(ST.TARGET, mesh_dst)
    rc.add_default_ops()
    info0 = res['species'].setdefault(sp, {})
    info0['default_ops'] = [str(rc.get_op_name(i)) for i in range(rc.get_num_retarget_ops())]
    rc.assign_ik_rig_to_all_ops(ST.TARGET, rig_dst)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    info = res['species'].setdefault(sp, {})
    info['mapping'] = {n: str(rc.get_source_chain(n)) for n, _, _, _ in FURRY_CHAINS}
    align = os.environ.get('S39_ALIGN', 'all')
    if align == 'all':
        rc.auto_align_all_bones(ST.TARGET)
    elif align == 'limbs':
        rc.auto_align_bones(['LeftArm', 'LeftForeArm', 'RightArm', 'RightForeArm', 'LeftUpLeg', 'LeftLeg', 'RightUpLeg', 'RightLeg'], unreal.RetargetAutoAlignMethod.CHAIN_TO_CHAIN, ST.TARGET)
    snap = os.environ.get('S39_SNAP', 'LeftToeBase')
    if snap:
        rc.snap_bone_to_ground(snap, ST.TARGET)
    offs = {}
    for b in ['Hips', 'Spine02', 'Spine01', 'Spine', 'neck', 'Head', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand', 'LeftUpLeg', 'LeftLeg',
              'LeftFoot', 'LeftToeBase', 'RightArm', 'RightUpLeg', 'RightLeg', 'RightFoot']:
        q = rc.get_rotation_offset_for_retarget_pose_bone(b, ST.TARGET)
        e = q.rotator()
        offs[b] = [round(e.roll, 1), round(e.pitch, 1), round(e.yaw, 1)]
    info['pose_offsets'] = offs
    ro = rc.get_root_offset_in_retarget_pose(ST.TARGET)
    info['root_offset'] = [ro.x, ro.y, ro.z]
    # root motion goes to the rig's own root bone, so the game can play every clip in place
    for i in range(rc.get_num_retarget_ops()):
        oc = rc.get_op_controller(i)
        if oc and oc.get_class().get_name() == 'IKRetargetRootMotionController':
            oc.set_source_root_bone('root')
            oc.set_target_root_bone('Armature')
            oc.set_target_pelvis_bone('Hips')
        if oc and oc.get_class().get_name() == 'IKRetargetPelvisMotionController':
            info['pelvis'] = [str(oc.get_source_pelvis_bone()), str(oc.get_target_pelvis_bone())]
    info['ops'] = describe_ops(rc)
    log('%s retargeter: ops=%d mapping=%s' % (sp, rc.get_num_retarget_ops(), info['mapping']))
    return rtg


APE = unreal.AnimPoseExtensions
SPC = unreal.AnimPoseSpaces
ALL_BONES = ['Armature', 'Hips', 'Spine02', 'Spine01', 'Spine', 'neck', 'Head', 'head_end', 'headfront', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
             'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']


def sample(anim, bones, n=60):
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('extract_root_motion', False)
    length = anim.get_play_length()
    rows = []
    for i in range(n + 1):
        t = min(length * i / n, length - 1e-4)
        pose = APE.get_anim_pose_at_time(anim, t, o)
        row = {'t': round(t, 4)}
        for b in bones:
            p = APE.get_bone_pose(pose, b, SPC.WORLD).translation
            row[b] = [round(p.x, 2), round(p.y, 2), round(p.z, 2)]
        rows.append(row)
    return {'length': length, 'root_motion': bool(anim.get_editor_property('enable_root_motion')), 'samples': rows}


def run():
    manny = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
    rig_src = rig_manny(manny)
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for sp in SPECIES:
        mesh = unreal.load_asset('/Game/Dvor2007/Characters/Furries/%s/SK_%s' % (sp, sp))
        rig_dst = rig_furry(sp, mesh)
        rtg = retargeter(sp, rig_src, rig_dst, manny, mesh)
        data = []
        for c in CLIPS:
            ad = ar.get_asset_by_object_path(SRC + c + '.' + c.split('/')[-1])
            if ad and ad.is_valid():
                data.append(ad)
            else:
                log('missing source ' + c)
        inp = unreal.IKRetargetBatchOperationInputs()
        inp.set_editor_property('assets_to_retarget', data)
        inp.set_editor_property('source_mesh', manny)
        inp.set_editor_property('target_mesh', mesh)
        inp.set_editor_property('ik_retarget_asset', rtg)
        inp.set_editor_property('target_path', '%s/%s' % (LIB, sp))
        inp.set_editor_property('use_source_path', False)
        inp.set_editor_property('include_referenced_assets', False)
        inp.set_editor_property('overwrite_existing_files', True)
        out = unreal.IKRetargetBatchOperation.run_batch_retarget(inp)
        made = [str(a.package_name) for a in out]
        info = res['species'].setdefault(sp, {})
        info['made'] = made
        log('%s retargeted %d of %d' % (sp, len(made), len(data)))
        info['clips'] = {}
        for p in made:
            anim = unreal.load_asset(p)
            if isinstance(anim, unreal.AnimSequence):
                info['clips'][p] = sample(anim, ALL_BONES if MODE == 'probe' else ['Armature', 'Hips', 'LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase'], 60 if MODE == 'probe' else 48)
        eal.save_directory('%s/%s' % (LIB, sp), only_if_is_dirty=False, recursive=True)
    eal.save_directory(RIGS, only_if_is_dirty=False, recursive=True)


guard('run', run)
with open(r'D:\dvor2007_work\auto\s39_retarget_%s.json' % TAG, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)
log('done errors=%d' % len(res['errors']))
