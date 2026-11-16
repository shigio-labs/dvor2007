# Stage 42: a run for the human neighbours (the people who are caught in the yard outbreak). The engine mannequin's jog is
# moved onto two neighbour rigs of stage 29 (MechanicB, NeighbourB): their skeletons carry the mannequin's bone names under
# one extra top bone (<Name>_Rig, scaled 100 in its rest pose), and so far they only had a walk.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s42_human_run.py -Mark S42R_
# Makes /Game/Dvor2007/Anim/Rigs/IK_Human_<name>, RTG_Manny_Human_<name> and /Game/Dvor2007/Anim/Lib/human_<name>/<clip>,
# then takes the travel off the pelvis so the clip plays in place, and measures the speed at which the run covers ground
# without the feet sliding -> D:\dvor2007_work\auto\s42_human_run.json.
# What did NOT work (first try): the retargeter's Root Motion step writes the top bone with scale 1 - the body shrinks a
# hundred times; and with the scaled top bone its IK step sends the feet 97 m under the floor. So: FK chains and pelvis
# motion only; the travel is removed here.
# An unattended editor cannot replace an asset: for a rebuild delete Content\Dvor2007\Anim\Lib\human_* and the rigs
# IK_Human_* / RTG_Manny_Human_* on disk first (generated files only).
import json
import os
import traceback
import unreal

RIGS = '/Game/Dvor2007/Anim/Rigs'
LIB = '/Game/Dvor2007/Anim/Lib'
SRC = '/Game/Characters/Mannequins/Anims/'
NAMES = [s for s in os.environ.get('S42_HUMANS', '').split(',') if s] or ['MechanicB', 'NeighbourB']
CLIPS = ['Unarmed/Jog/MF_Unarmed_Jog_Fwd']
ST = unreal.RetargetSourceOrTarget
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
APE = unreal.AnimPoseExtensions
SPC = unreal.AnimPoseSpaces
res = {'errors': [], 'humans': {}}

CHAINS = [('Spine', 'spine_01', 'spine_03', ''), ('Neck', 'neck_01', 'neck_01', ''), ('Head', 'head', 'head', ''),
          ('LeftClavicle', 'clavicle_l', 'clavicle_l', ''), ('LeftArm', 'upperarm_l', 'hand_l', ''),
          ('RightClavicle', 'clavicle_r', 'clavicle_r', ''), ('RightArm', 'upperarm_r', 'hand_r', ''),
          ('LeftLeg', 'thigh_l', 'foot_l', ''), ('LeftFoot', 'ball_l', 'ball_l', ''),
          ('RightLeg', 'thigh_r', 'foot_r', ''), ('RightFoot', 'ball_r', 'ball_r', '')]


def log(s):
    unreal.log('S42R_ ' + str(s))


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


def bone_names(name):
    clip = unreal.load_asset('/Game/Dvor2007/Prologue29/A_%s_Walk' % name)
    pose = APE.get_anim_pose_at_time(clip, 0.0, unreal.AnimPoseEvaluationOptions())
    return [str(b) for b in APE.get_bone_names(pose)]


def rig_human(name, mesh):
    asset = 'IK_Human_' + name
    path = RIGS + '/' + asset
    existed = eal.does_asset_exist(path)
    rig = unreal.load_asset(path) if existed else unreal.IKRigDefinitionFactory.create_new_ik_rig_asset(RIGS, asset)
    c = unreal.IKRigController.get_controller(rig)
    ok = c.set_skeletal_mesh(mesh)
    for ch in chains_of(c):
        c.remove_retarget_chain(ch[0])
    for g in [str(g.get_editor_property('goal_name')) for g in c.get_all_goals()]:
        c.remove_goal(g)
    while c.get_num_solvers() > 0:
        c.remove_solver(0)
    c.set_retarget_root('pelvis')
    for n, a, b, g in CHAINS:
        c.add_retarget_chain(n, a, b, g)
    info = {'set_mesh': ok, 'chains': chains_of(c), 'root': str(c.get_retarget_root())}
    res['humans'].setdefault(name, {})['rig'] = info
    log('%s rig: chains=%d root=%s' % (name, len(info['chains']), info['root']))
    return rig


def retargeter(name, rig_src, rig_dst, mesh_src, mesh_dst):
    asset = 'RTG_Manny_Human_' + name
    path = RIGS + '/' + asset
    existed = eal.does_asset_exist(path)
    rtg = unreal.load_asset(path) if existed else at.create_asset(asset, RIGS, unreal.IKRetargeter, unreal.IKRetargetFactory())
    rc = unreal.IKRetargeterController.get_controller(rtg)
    if existed:
        rc.remove_all_ops()
        rc.reset_retarget_pose(rc.get_current_retarget_pose_name(ST.TARGET), [], ST.TARGET)
    rc.set_ik_rig(ST.SOURCE, rig_src)
    rc.set_ik_rig(ST.TARGET, rig_dst)
    rc.set_preview_mesh(ST.SOURCE, mesh_src)
    rc.set_preview_mesh(ST.TARGET, mesh_dst)
    rc.add_default_ops()
    rc.assign_ik_rig_to_all_ops(ST.TARGET, rig_dst)
    rc.auto_map_chains(unreal.AutoMapChainType.FUZZY, True)
    info = res['humans'].setdefault(name, {})
    info['mapping'] = {n: str(rc.get_source_chain(n)) for n, _, _, _ in CHAINS}
    rc.auto_align_all_bones(ST.TARGET)
    # no IK and no root motion step: both go wrong under the scaled top bone of these rigs
    ops = []
    for i in range(rc.get_num_retarget_ops()):
        oc = rc.get_op_controller(i)
        cls = oc.get_class().get_name() if oc else ''
        off = cls in ('IKRetargetRootMotionController', 'IKRetargetRunIKRigController') or 'RootMotion' in cls or 'IKRig' in cls
        if off:
            guard('disable op %d' % i, lambda: rc.set_retarget_op_enabled(i, False))
        ops.append([str(rc.get_op_name(i)), cls, bool(rc.get_retarget_op_enabled(i))])
    info['ops'] = ops
    log('%s retargeter: %s' % (name, ops))
    return rtg


def key_times(anim, nkeys):
    length = anim.get_play_length()
    return [min(length * i / (nkeys - 1), length - 1e-5) for i in range(nkeys)]


def strip_travel(anim, top_rest):
    """The pelvis carries the run forward; its straight-line travel is taken out, the bob and the sway stay."""
    nkeys = unreal.AnimationLibrary.get_num_frames(anim) + 1
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('extract_root_motion', False)
    pos, rot, scl = [], [], []
    for t in key_times(anim, nkeys):
        tr = APE.get_bone_pose(APE.get_anim_pose_at_time(anim, t, o), 'pelvis', SPC.LOCAL)
        pos.append(tr.translation); rot.append(tr.rotation); scl.append(tr.scale3d)
    # the retargeter writes the pelvis in centimetres as if the top bone had no scale; under the top bone's real scale
    # (100: these rigs are modelled in metres) the pelvis has to be given in the rig's own units
    unit = top_rest[1].scale3d.x if top_rest[1].scale3d.x > 1.5 and sum(abs(p.z) for p in pos) / len(pos) > 5.0 else 1.0
    pos = [unreal.Vector(p.x / unit, p.y / unit, p.z / unit) for p in pos]
    a, b = pos[0], pos[-1]
    d = unreal.Vector(b.x - a.x, b.y - a.y, 0.0)            # local space of the bone "Root": upright, so z is up
    # the loop's last key repeats the first one step later: the travel over the whole clip
    per_key = unreal.Vector(d.x / (nkeys - 1), d.y / (nkeys - 1), 0.0)
    out = [unreal.Vector(p.x - per_key.x * i, p.y - per_key.y * i, p.z) for i, p in enumerate(pos)]
    ctrl = anim.controller
    ctrl.open_bracket(unreal.Text('run in place'), False)
    ok = ctrl.set_bone_track_keys('pelvis', out, rot, scl, False)
    # the top bone keeps its rest transform (scale 100) whatever the retargeter wrote
    ok2 = ctrl.set_bone_track_keys(top_rest[0], [top_rest[1].translation] * nkeys, [top_rest[1].rotation] * nkeys, [top_rest[1].scale3d] * nkeys, False)
    ctrl.close_bracket(False)
    return {'keys': nkeys, 'set_pelvis': bool(ok), 'set_top': bool(ok2), 'travel_local': [d.x, d.y], 'unit': unit,
            'first_last_z': [out[0].z, out[-1].z], 'first_last_xy': [out[0].x, out[0].y, out[-1].x, out[-1].y]}


def measure(anim, n=64):
    """Heights, how far the pelvis wanders, and the ground speed without slide: how fast a standing foot moves back."""
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('extract_root_motion', False)
    length = anim.get_play_length()
    rows = []
    for i in range(n + 1):
        t = min(length * i / n, length - 1e-4)
        pose = APE.get_anim_pose_at_time(anim, t, o)
        row = {'t': t}
        for b in ('pelvis', 'ball_l', 'ball_r', 'foot_l', 'head', 'hand_l'):
            p = APE.get_bone_pose(pose, b, SPC.WORLD).translation
            row[b] = (p.x, p.y, p.z)
        rows.append(row)
    out = {'length': length, 'pelvis_z': sum(r['pelvis'][2] for r in rows) / len(rows), 'head_z': sum(r['head'][2] for r in rows) / len(rows),
           'pelvis_span': [max(r['pelvis'][k] for r in rows) - min(r['pelvis'][k] for r in rows) for k in range(3)],
           'pelvis_end_minus_start': [rows[-1]['pelvis'][k] - rows[0]['pelvis'][k] for k in range(3)],
           'ball_min_z': min(min(r['ball_l'][2] for r in rows), min(r['ball_r'][2] for r in rows)),
           'ball_max_z': max(max(r['ball_l'][2] for r in rows), max(r['ball_r'][2] for r in rows)),
           'hand_span': [max(r['hand_l'][k] for r in rows) - min(r['hand_l'][k] for r in rows) for k in range(3)]}
    best = None
    for axis in (0, 1):
        speeds = []
        for foot in ('ball_l', 'ball_r'):
            zs = [r[foot][2] for r in rows]
            lo = min(zs)
            for i in range(n):
                if zs[i] - lo < 2.5 and zs[i + 1] - lo < 2.5:
                    dt = rows[i + 1]['t'] - rows[i]['t']
                    if dt > 0:
                        speeds.append(abs((rows[i + 1][foot][axis] - rows[i + 1]['pelvis'][axis]) - (rows[i][foot][axis] - rows[i]['pelvis'][axis])) / dt)
        speeds.sort()
        med = speeds[len(speeds) // 2] if speeds else 0.0
        if best is None or med > best[0]:
            best = (med, axis, len(speeds))
    out['ground_speed'], out['axis'], out['stance_samples'] = best
    return out


def run():
    manny = unreal.load_asset('/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple')
    rig_src = unreal.load_asset(RIGS + '/IK_Manny')
    if rig_src is None:
        raise RuntimeError('IK_Manny is missing (stage 39 makes it)')
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    for name in NAMES:
        mesh = unreal.load_asset('/Game/Dvor2007/Prologue29/SK_' + name)
        names = bone_names(name)
        walk = unreal.load_asset('/Game/Dvor2007/Prologue29/A_%s_Walk' % name)
        top = names[0]
        top_rest = (top, APE.get_bone_pose(APE.get_anim_pose_at_time(walk, 0.0, unreal.AnimPoseEvaluationOptions()), top, SPC.LOCAL))
        info = res['humans'].setdefault(name, {})
        info['top'] = top
        folder = '%s/human_%s' % (LIB, name)
        todo = [c for c in CLIPS if not eal.does_asset_exist('%s/%s' % (folder, c.split('/')[-1]))]
        if todo:
            rig_dst = rig_human(name, mesh)
            rtg = retargeter(name, rig_src, rig_dst, manny, mesh)
            data = []
            for c in todo:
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
            inp.set_editor_property('target_path', folder)
            inp.set_editor_property('use_source_path', False)
            inp.set_editor_property('include_referenced_assets', False)
            inp.set_editor_property('overwrite_existing_files', True)
            made = [str(a.package_name) for a in unreal.IKRetargetBatchOperation.run_batch_retarget(inp)]
            info['made'] = made
            log('%s retargeted %d of %d' % (name, len(made), len(data)))
        info['clips'] = {}
        for c in CLIPS:
            p = '%s/%s' % (folder, c.split('/')[-1])
            anim = unreal.load_asset(p)
            if not isinstance(anim, unreal.AnimSequence):
                res['errors'].append({'where': 'clip ' + p, 'trace': 'not made'})
                continue
            anim.set_editor_property('enable_root_motion', False)
            anim.set_editor_property('force_root_lock', False)
            m = {'raw': guard('measure raw ' + p, lambda: measure(anim))}
            m['strip'] = guard('strip ' + p, lambda: strip_travel(anim, top_rest))
            m['final'] = guard('measure ' + p, lambda: measure(anim))
            m['saved'] = eal.save_loaded_asset(anim, False)
            info['clips'][p] = m
            log('%s raw   %s' % (name, json.dumps(m['raw'])))
            log('%s strip %s' % (name, json.dumps(m['strip'])))
            log('%s final %s' % (name, json.dumps(m['final'])))
        info['walk'] = guard('measure walk', lambda: measure(walk))
        log('%s own walk %s' % (name, json.dumps(info['walk'])))
        eal.save_directory(folder, only_if_is_dirty=False, recursive=True)
    eal.save_directory(RIGS, only_if_is_dirty=True, recursive=True)


guard('run', run)
with open(r'D:\dvor2007_work\auto\s42_human_run.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
log('done errors=%d %s' % (len(res['errors']), '; '.join(e['where'] + ': ' + e['trace'].strip().splitlines()[-1] for e in res['errors'])[:700]))
