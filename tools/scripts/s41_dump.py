# Stage 41 (read-only): the hands and the head of the recorded motions, as numbers.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s41_dump.py -Mark S41_
#   -> D:\dvor2007_work\auto\s41_dump.json : per clip, 60 samples a second, position and rotation (component space) of the
#      head, the chest and both arms down to the hands. The hero's first-person moves are built from these tracks
#      (s41_view.py shows them as the hero's eyes would see them, s41_bake.py turns the chosen ones into a C++ table).
import json
import unreal

QSRC = '/Game/Dvor2007/Anim/Src/Quat'
CLIPS = {
    'UAL1': ['A_TPose', 'Idle_Loop', 'Sword_Attack', 'Sword_Idle', 'Punch_Jab', 'Punch_Cross', 'Pistol_Reload', 'Pistol_Shoot', 'Pistol_Idle_Loop',
             'Pistol_Aim_Neutral', 'Push_Loop', 'Interact', 'PickUp_Table', 'Hit_Chest', 'Hit_Head', 'Jump_Start', 'Jump_Land', 'Sprint_Loop',
             'Jog_Fwd_Loop', 'Walk_Loop', 'Roll'],
    'UAL2': ['A_TPose', 'Sword_Regular_A', 'Sword_Regular_A_Rec', 'Sword_Regular_B', 'Sword_Regular_B_Rec', 'Sword_Regular_C', 'Sword_Regular_Combo',
             'Sword_Heavy_Combo', 'Sword_Block', 'Sword_Dash', 'Melee_Hook', 'Melee_Hook_Rec', 'Shield_OneShot', 'Shield_Dash', 'Idle_Shield_Loop',
             'Idle_Shield_Break', 'OverhandThrow', 'Consume', 'Hit_Knockback', 'Slide_Start', 'Slide_Loop', 'Slide_Exit', 'Idle_No_Loop', 'Yes'],
}
APE = unreal.AnimPoseExtensions
SPC = unreal.AnimPoseSpaces
out = {'clips': {}, 'bones': {}, 'errors': []}


def xf(t):
    p, q = t.translation, t.rotation
    return [round(p.x, 3), round(p.y, 3), round(p.z, 3), round(q.x, 5), round(q.y, 5), round(q.z, 5), round(q.w, 5)]


def pick(names, *keys):
    low = {n.lower(): n for n in names}
    for k in keys:
        if k in low:
            return low[k]
    for k in keys:
        for n in names:
            if k in n.lower():
                return n
    return None


for lib, clips in CLIPS.items():
    want = None
    for c in clips:
        path = '%s/%s/%s_Standard_RM%s' % (QSRC, lib, lib, c)
        anim = unreal.load_asset(path)
        if anim is None:
            out['errors'].append('no clip ' + path)
            continue
        o = unreal.AnimPoseEvaluationOptions()
        length = anim.get_play_length()
        if want is None:
            names = [str(n) for n in APE.get_bone_names(APE.get_anim_pose_at_time(anim, 0.0, o))]
            out['bones'][lib] = names
            want = {
                'root': pick(names, 'root'),
                'pelvis': pick(names, 'pelvis', 'hips'),
                'chest': pick(names, 'spine_03', 'spine_02', 'spine2', 'chest'),
                'neck': pick(names, 'neck_01', 'neck'),
                'head': pick(names, 'head'),
                'clav_r': pick(names, 'clavicle_r'), 'upper_r': pick(names, 'upperarm_r'), 'lower_r': pick(names, 'lowerarm_r'), 'hand_r': pick(names, 'hand_r'),
                'clav_l': pick(names, 'clavicle_l'), 'upper_l': pick(names, 'upperarm_l'), 'lower_l': pick(names, 'lowerarm_l'), 'hand_l': pick(names, 'hand_l'),
                'mid_r': pick(names, 'middle_01_r', 'middle_02_r'), 'mid_l': pick(names, 'middle_01_l', 'middle_02_l'),
                'idx_r': pick(names, 'index_01_r'), 'pinky_r': pick(names, 'pinky_01_r'), 'idx_l': pick(names, 'index_01_l'), 'pinky_l': pick(names, 'pinky_01_l'),
                'foot_r': pick(names, 'foot_r'), 'foot_l': pick(names, 'foot_l'),
            }
            out['bones'][lib + '_map'] = want
        n = max(2, int(round(length * 60.0)) + 1)
        rows = []
        for i in range(n):
            t = length * i / (n - 1)
            pose = APE.get_anim_pose_at_time(anim, min(t, length - 1e-4), o)
            row = {'t': round(t, 4)}
            for k, b in want.items():
                if b:
                    row[k] = xf(APE.get_bone_pose(pose, b, SPC.WORLD))
            rows.append(row)
        out['clips']['%s/%s' % (lib, c)] = {'length': round(length, 4), 'root_motion': bool(anim.get_editor_property('enable_root_motion')), 'samples': rows}
json.dump(out, open(r'D:\dvor2007_work\auto\s41_dump.json', 'w', encoding='utf-8'))
unreal.log('S41_ clips=%d errors=%s' % (len(out['clips']), out['errors']))
for lib in CLIPS:
    unreal.log('S41_ %s map=%s' % (lib, out['bones'].get(lib + '_map')))
