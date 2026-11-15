# Этап 40: переносит движения Quaternius (CC0) на скелеты фурри (редактор без окна).
#   $env:S40_SPECIES='fox'   (по умолчанию все девять видов)
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s40_retarget.py -Mark S40R_
# Делает /Game/Dvor2007/Anim/Rigs/IK_Quat1, IK_Quat2, RTG_Quat1_<вид>, RTG_Quat2_<вид> и клипы в /Game/Dvor2007/Anim/Lib/<вид>/
# с чистыми именами (Punch_Jab, Melee_Hook, ...). Схемы скелетов видов (IK_Furry_<вид>) берутся готовые, из этапа 39.
# Потом снимает положения костей по кадрам (все боевые клипы, включая клипы манекена из этапа 39) в auto\s40_retarget_<tag>.json.
import json
import os
import traceback
import unreal

RIGS = '/Game/Dvor2007/Anim/Rigs'
LIB = '/Game/Dvor2007/Anim/Lib'
QSRC = '/Game/Dvor2007/Anim/Src/Quat'
ALL_SPECIES = ['bear_v1', 'bear_v2_fursuit', 'cat_v1', 'cat_v2_fursuit', 'fox', 'hare', 'hyena', 'raccoon', 'skunk']
SPECIES = [s for s in os.environ.get('S40_SPECIES', '').split(',') if s] or ALL_SPECIES
SAMPLE = [s for s in os.environ.get('S40_SAMPLE', 'fox,bear_v1,cat_v1').split(',') if s]
TAG = os.environ.get('S40_TAG', 'run')

SETS = {
    'UAL1': ['Sprint_Loop', 'Jog_Fwd_Loop', 'Death01', 'Hit_Chest', 'Hit_Head', 'Punch_Cross', 'Punch_Jab', 'Sword_Attack', 'Roll', 'Push_Loop'],
    'UAL2': ['Hit_Knockback', 'Idle_Shield_Break', 'LayToIdle', 'Melee_Hook', 'Melee_Hook_Rec', 'OverhandThrow', 'Zombie_Idle_Loop', 'Zombie_Scratch',
             'Zombie_Walk_Fwd_Loop', 'NinjaJump_Start', 'NinjaJump_Idle_Loop', 'NinjaJump_Land', 'Shield_Dash', 'Sword_Regular_A', 'Sword_Regular_A_Rec',
             'Sword_Regular_B', 'Sword_Regular_B_Rec', 'Sword_Regular_C', 'Sword_Dash'],
}
# клипы манекена из этапа 39, которые пойдут в дело на этапе 40: только замер
MANNY = ['MM_Attack_01', 'MM_Attack_02', 'MM_Attack_03', 'MM_ChargedAttack', 'MM_HitReact_Back_Med_01', 'MM_HitReact_Front_Hvy_01', 'MM_HitReact_Front_Lgt_01',
         'MM_HitReact_Front_Lgt_02', 'MM_HitReact_Front_Lgt_03', 'MM_HitReact_Front_Lgt_04', 'MM_HitReact_Front_Med_01', 'MM_HitReact_Front_Med_02',
         'MM_Death_Back_01', 'MM_Death_Front_01', 'MM_Death_Front_02', 'MM_Death_Front_03', 'MM_Death_Left_01', 'MM_Death_Right_01', 'MM_Dash', 'MM_Idle']

ST = unreal.RetargetSourceOrTarget
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
res = {'errors': [], 'species': {}, 'quat_chains': {}}


def log(s):
    unreal.log('S40R_ ' + str(s))


def guard(name, fn):
    try:
        return fn()
    except Exception:
        res['errors'].append({'where': name, 'trace': traceback.format_exc()})
        log('ERR %s: %s' % (name, traceback.format_exc().strip().splitlines()[-1]))
        return None


def chains_of(c):
    out = []
    for ch in c.get_retarget_chains():
        out.append([str(ch.get_editor_property('chain_name')), str(ch.get_editor_property('start_bone').get_editor_property('bone_name')),
                    str(ch.get_editor_property('end_bone').get_editor_property('bone_name')), str(ch.get_editor_property('ik_goal_name'))])
    return out


def rig_quat(key, mesh):
    name = 'IK_Quat' + key[-1]
    path = RIGS + '/' + name
    if eal.does_asset_exist(path):
        rig = unreal.load_asset(path)
        res['quat_chains'][key] = chains_of(unreal.IKRigController.get_controller(rig))
        return rig
    rig = unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIGS, name)
    c = unreal.IKRigController.get_controller(rig)
    ok = c.set_skeletal_mesh(mesh)
    auto = c.apply_auto_generated_retarget_definition()
    fbik = c.apply_auto_fbik()
    res['quat_chains'][key] = chains_of(c)
    log('%s rig: mesh=%s auto=%s fbik=%s root=%s chains=%s' % (name, ok, auto, fbik, c.get_retarget_root(), [x[0] for x in res['quat_chains'][key]]))
    return rig


FURRY_CHAINS = ['Spine', 'Neck', 'Head', 'LeftClavicle', 'LeftArm', 'RightClavicle', 'RightArm', 'LeftLeg', 'LeftFoot', 'RightLeg', 'RightFoot']


def retargeter(key, sp, rig_src, rig_dst, mesh_src, mesh_dst):
    name = 'RTG_Quat%s_%s' % (key[-1], sp)
    path = RIGS + '/' + name
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    rtg = at.create_asset(name, RIGS, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    rc.set_ik_rig(ST.SOURCE, rig_src)
    rc.set_ik_rig(ST.TARGET, rig_dst)
    rc.set_preview_mesh(ST.SOURCE, mesh_src)
    rc.set_preview_mesh(ST.TARGET, mesh_dst)
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(ST.TARGET, rig_dst)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    info = res['species'].setdefault(sp, {})
    info['mapping_' + key] = {n: str(rc.get_source_chain(n)) for n in FURRY_CHAINS}
    rc.auto_align_all_bones(ST.TARGET)
    rc.snap_bone_to_ground('LeftToeBase', ST.TARGET)
    for i in range(rc.get_num_retarget_ops()):
        oc = rc.get_op_controller(i)
        if oc and oc.get_class().get_name() == 'IKRetargetRootMotionController':
            oc.set_source_root_bone('root')
            oc.set_target_root_bone('Armature')
            oc.set_target_pelvis_bone('Hips')
        if oc and oc.get_class().get_name() == 'IKRetargetPelvisMotionController':
            info['pelvis_' + key] = [str(oc.get_source_pelvis_bone()), str(oc.get_target_pelvis_bone())]
    return rtg


APE = unreal.AnimPoseExtensions
SPC = unreal.AnimPoseSpaces
ALL_BONES = ['Armature', 'Hips', 'Spine02', 'Spine01', 'Spine', 'neck', 'Head', 'head_end', 'headfront', 'LeftShoulder', 'LeftArm', 'LeftForeArm', 'LeftHand',
             'RightShoulder', 'RightArm', 'RightForeArm', 'RightHand', 'LeftUpLeg', 'LeftLeg', 'LeftFoot', 'LeftToeBase', 'RightUpLeg', 'RightLeg', 'RightFoot', 'RightToeBase']


def sample(anim, bones, n=40):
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
    return {'length': length, 'samples': rows}


def run():
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    ar.scan_paths_synchronous([QSRC, LIB, RIGS], True)
    src = {}
    for key in SETS:
        mesh = unreal.load_asset('%s/%s/%s_Standard_RM' % (QSRC, key, key))
        src[key] = (mesh, rig_quat(key, mesh))
    for sp in SPECIES:
        mesh = unreal.load_asset('/Game/Dvor2007/Characters/Furries/%s/SK_%s' % (sp, sp))
        rig_dst = unreal.load_asset('%s/IK_Furry_%s' % (RIGS, sp))
        if not mesh or not rig_dst:
            log('%s: no mesh or rig' % sp)
            continue
        info = res['species'].setdefault(sp, {})
        info['made'] = []
        for key, names in SETS.items():
            mesh_src, rig_src = src[key]
            rtg = retargeter(key, sp, rig_src, rig_dst, mesh_src, mesh)
            prefix = '%s_Standard_RM' % key
            data = []
            for n in names:
                if eal.does_asset_exist('%s/%s/%s' % (LIB, sp, n)):
                    continue   # готов с прошлого запуска: редактор без окна не умеет заменять ассеты
                ad = ar.get_asset_by_object_path('%s/%s/%s%s.%s%s' % (QSRC, key, prefix, n, prefix, n))
                if ad and ad.is_valid():
                    data.append(ad)
                else:
                    log('missing source %s %s' % (key, n))
            if not data:
                continue
            inp = unreal.IKRetargetBatchOperationInputs()
            inp.set_editor_property('assets_to_retarget', data)
            inp.set_editor_property('source_mesh', mesh_src)
            inp.set_editor_property('target_mesh', mesh)
            inp.set_editor_property('ik_retarget_asset', rtg)
            inp.set_editor_property('target_path', '%s/%s' % (LIB, sp))
            inp.set_editor_property('use_source_path', False)
            inp.set_editor_property('search', prefix)
            inp.set_editor_property('replace', '')
            inp.set_editor_property('include_referenced_assets', False)
            inp.set_editor_property('overwrite_existing_files', True)
            out = unreal.IKRetargetBatchOperation.run_batch_retarget(inp)
            made = [str(a.package_name) for a in out]
            info['made'] += made
            # клипы Quaternius приходят без флага корневого движения: игра играет их на месте и двигает тело сама
            for p in made:
                a = unreal.load_asset(p)
                if isinstance(a, unreal.AnimSequence):
                    a.set_editor_property('enable_root_motion', True)
            log('%s %s retargeted %d of %d' % (sp, key, len(made), len(data)))
        eal.save_directory('%s/%s' % (LIB, sp), only_if_is_dirty=False, recursive=True)
        if sp in SAMPLE:
            info['clips'] = {}
            for n in [x for v in SETS.values() for x in v] + MANNY:
                anim = unreal.load_asset('%s/%s/%s' % (LIB, sp, n))
                if isinstance(anim, unreal.AnimSequence):
                    info['clips'][n] = sample(anim, ALL_BONES)
            log('%s sampled %d clips' % (sp, len(info['clips'])))
    eal.save_directory(RIGS, only_if_is_dirty=False, recursive=True)


guard('run', run)
with open(r'D:\dvor2007_work\auto\s40_retarget_%s.json' % TAG, 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)
log('chains %s' % json.dumps(res['quat_chains']))
for sp, info in res['species'].items():
    log('%s mapping %s' % (sp, json.dumps({k: v for k, v in info.items() if k.startswith('mapping_') or k.startswith('pelvis_')})))
    break
log('done errors=%d' % len(res['errors']))
