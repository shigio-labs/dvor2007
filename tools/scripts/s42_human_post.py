# Stage 42: finishing touches on the run moved onto the human neighbour rigs (after s42_human_run.py). Safe to run again.
#   - the pelvis no longer lunges back and forth: the recorded runner changes speed inside the loop, the game moves the body
#     at an even speed, so the pelvis keeps one place along the run (sway and bob stay);
#   - the loop closes: what the last key differs from the first by is spread over the loop;
#   - the feet touch the ground at their lowest point (the smaller rig sank a few centimetres).
# Dumps the pelvis keys and a stick sheet -> D:\dvor2007_work\auto\s42_human_post.json / s42_human_sticks.png
#   run_py.ps1 -Script s42_human_post.py -Mark S42P_
import json
import traceback
import unreal

APE = unreal.AnimPoseExtensions
SPC = unreal.AnimPoseSpaces
eal = unreal.EditorAssetLibrary
NAMES = ['MechanicB', 'NeighbourB']
CLIP = 'MF_Unarmed_Jog_Fwd'
BONES = ['pelvis', 'spine_03', 'head', 'upperarm_l', 'lowerarm_l', 'hand_l', 'upperarm_r', 'lowerarm_r', 'hand_r',
         'thigh_l', 'calf_l', 'foot_l', 'ball_l', 'thigh_r', 'calf_r', 'foot_r', 'ball_r']
res = {'errors': [], 'humans': {}}


def log(s):
    unreal.log('S42P_ ' + str(s))


def opts():
    o = unreal.AnimPoseEvaluationOptions()
    o.set_editor_property('extract_root_motion', False)
    return o


def times(anim, nkeys):
    length = anim.get_play_length()
    return [min(length * i / (nkeys - 1), length - 1e-5) for i in range(nkeys)]


def world(anim, nkeys):
    rows = []
    for t in times(anim, nkeys):
        pose = APE.get_anim_pose_at_time(anim, t, opts())
        row = {}
        for b in BONES:
            p = APE.get_bone_pose(pose, b, SPC.WORLD).translation
            row[b] = [round(p.x, 2), round(p.y, 2), round(p.z, 2)]
        rows.append(row)
    return rows


def ground_speed(rows, length):
    n = len(rows) - 1
    best = (0.0, 0, 0)
    for axis in (0, 1):
        sp = []
        for foot in ('ball_l', 'ball_r'):
            zs = [r[foot][2] for r in rows]
            lo = min(zs)
            for i in range(n):
                if zs[i] - lo < 2.5 and zs[i + 1] - lo < 2.5:
                    sp.append(abs(rows[i + 1][foot][axis] - rows[i][foot][axis]) / (length / n))
        sp.sort()
        if sp and sp[len(sp) // 2] > best[0]:
            best = (sp[len(sp) // 2], axis, len(sp))
    return best


def run():
    for name in NAMES:
        info = res['humans'].setdefault(name, {})
        anim = unreal.load_asset('/Game/Dvor2007/Anim/Lib/human_%s/%s' % (name, CLIP))
        if not isinstance(anim, unreal.AnimSequence):
            res['errors'].append('no clip for ' + name)
            continue
        nkeys = unreal.AnimationLibrary.get_num_frames(anim) + 1
        length = anim.get_play_length()
        pos, rot, scl = [], [], []
        for t in times(anim, nkeys):
            tr = APE.get_bone_pose(APE.get_anim_pose_at_time(anim, t, opts()), 'pelvis', SPC.LOCAL)
            pos.append([tr.translation.x, tr.translation.y, tr.translation.z]); rot.append(tr.rotation); scl.append(tr.scale3d)
        info['pelvis_before'] = [[round(v, 4) for v in p] for p in pos]
        before = world(anim, nkeys)
        info['before'] = {'ball_min_z': min(min(r['ball_l'][2], r['ball_r'][2]) for r in before), 'speed': ground_speed(before, length)}
        n = nkeys - 1
        # the loop closes: the difference between the last and the first key is spread over the loop (sideways and up)
        for k in (0, 2):
            d = pos[-1][k] - pos[0][k]
            for i in range(nkeys):
                pos[i][k] -= d * i / n
        # one place along the run
        my = sum(p[1] for p in pos) / nkeys
        for p in pos:
            p[1] = my
        ctrl = anim.controller
        ctrl.open_bracket(unreal.Text('even run'), False)
        ok = ctrl.set_bone_track_keys('pelvis', [unreal.Vector(*p) for p in pos], rot, scl, False)
        ctrl.close_bracket(False)
        mid = world(anim, nkeys)
        lo = min(min(r['ball_l'][2], r['ball_r'][2]) for r in mid)
        # world centimetres per unit of the pelvis track (the top bone is scaled)
        unit = (mid[0]['pelvis'][2] / pos[0][2]) if abs(pos[0][2]) > 1e-6 else 1.0
        lift = max(-3.0, min(12.0, -lo))
        if abs(lift) > 0.3:
            for p in pos:
                p[2] += lift / unit
            ctrl.open_bracket(unreal.Text('feet on the ground'), False)
            ok = ctrl.set_bone_track_keys('pelvis', [unreal.Vector(*p) for p in pos], rot, scl, False) and ok
            ctrl.close_bracket(False)
        after = world(anim, nkeys)
        sp = ground_speed(after, length)
        info['set'] = bool(ok)
        info['unit'] = unit
        info['lift_cm'] = lift
        info['pelvis_after'] = [[round(v, 4) for v in p] for p in pos]
        info['after'] = {'ball_min_z': min(min(r['ball_l'][2], r['ball_r'][2]) for r in after), 'speed': sp,
                         'pelvis_z': sum(r['pelvis'][2] for r in after) / nkeys, 'head_z': sum(r['head'][2] for r in after) / nkeys,
                         'pelvis_y_span': max(r['pelvis'][1] for r in after) - min(r['pelvis'][1] for r in after),
                         'loop_gap': [after[-1]['pelvis'][k] - after[0]['pelvis'][k] for k in range(3)]}
        info['sticks'] = after
        info['length'] = length
        info['saved'] = eal.save_loaded_asset(anim, False)
        log('%s keys=%d set=%s lift=%.1f before=%s after=%s' % (name, nkeys, ok, lift, json.dumps(info['before']), json.dumps(info['after'])))


try:
    run()
except Exception:
    res['errors'].append(traceback.format_exc())
    log('ERR ' + traceback.format_exc().strip().splitlines()[-1])
with open(r'D:\dvor2007_work\auto\s42_human_post.json', 'w', encoding='utf-8') as f:
    json.dump(res, f, ensure_ascii=False)
log('done errors=%d' % len(res['errors']))
