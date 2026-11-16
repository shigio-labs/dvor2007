# Stage 42: what the human neighbour rigs are made of (can the stage 39 retarget move a run onto them?).
#   run_py.ps1 -Script s42_human_survey.py -Mark S42H_
import json
import unreal

out = {}
for name in ('SK_MechanicB', 'SK_NeighbourB', 'SK_Mechanic', 'SK_Neighbour', 'SK_NeighbourC'):
    mesh = unreal.load_asset('/Game/Dvor2007/Prologue29/' + name)
    if mesh is None:
        out[name] = None
        continue
    sk = mesh.get_editor_property('skeleton')
    info = {'skeleton': sk.get_path_name() if sk else None}
    try:
        ref = mesh.get_editor_property('ref_skeleton') if hasattr(mesh, 'ref_skeleton') else None
    except Exception:
        ref = None
    bones = []
    try:
        lib = unreal.SkeletalMeshEditorSubsystem
    except Exception:
        lib = None
    try:
        # bone names through the animation pose of a clip that plays on this mesh
        clip = unreal.load_asset('/Game/Dvor2007/Prologue29/A_%s_Walk' % name[3:])
        if clip:
            o = unreal.AnimPoseEvaluationOptions()
            pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, 0.0, o)
            names = [str(b) for b in unreal.AnimPoseExtensions.get_bone_names(pose)]
            for b in names:
                p = unreal.AnimPoseExtensions.get_bone_pose(pose, b, unreal.AnimPoseSpaces.WORLD).translation
                bones.append([b, round(p.x, 1), round(p.y, 1), round(p.z, 1)])
            info['clip_len'] = clip.get_play_length()
            info['root_motion'] = bool(clip.get_editor_property('enable_root_motion'))
            # how far the root travels over the clip (ground speed of the walk)
            o2 = unreal.AnimPoseEvaluationOptions()
            a = unreal.AnimPoseExtensions.get_bone_pose(unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, 0.0, o2), names[0], unreal.AnimPoseSpaces.WORLD).translation
            b2 = unreal.AnimPoseExtensions.get_bone_pose(unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, clip.get_play_length() - 0.001, o2), names[0], unreal.AnimPoseSpaces.WORLD).translation
            info['root_travel'] = [round(b2.x - a.x, 1), round(b2.y - a.y, 1), round(b2.z - a.z, 1)]
    except Exception as e:
        info['err'] = str(e)
    info['bones'] = bones
    info['materials'] = [str(m.get_editor_property('material_slot_name')) for m in mesh.get_editor_property('materials')]
    b = mesh.get_bounds()
    info['bounds'] = [round(b.box_extent.x, 1), round(b.box_extent.y, 1), round(b.box_extent.z, 1)]
    out[name] = info
with open(r'D:\dvor2007_work\auto\s42_human_survey.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
for k, v in out.items():
    unreal.log('S42H_ %s %s' % (k, json.dumps({kk: vv for kk, vv in (v or {}).items() if kk != 'bones'}, ensure_ascii=False)))
    if v:
        unreal.log('S42H_ %s bones %d: %s' % (k, len(v['bones']), ' '.join(b[0] for b in v['bones'])))
