import unreal,math,json
EA=unreal.EditorAssetLibrary
AP=unreal.AnimPoseExtensions
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
opts=unreal.AnimPoseEvaluationOptions()
rows=[]
for actor in EAS.get_all_level_actors():
    if not isinstance(actor,unreal.DvorEnemy): continue
    role=actor.get_actor_label().split('_Enemy_')[-1]
    sk=actor.get_editor_property('body_mesh').skeleton
    ref=AP.get_reference_pose(sk)
    for prop,kind in [('attack_anim','Attack'),('hit_anim','Hit')]:
        original=actor.get_editor_property(prop)
        if '/Combat/' in original.get_path_name(): continue
        dest='/Game/Dvor2007/Characters/Furries/'+role+'/Combat/A_'+role+'_'+kind
        clip=EA.load_asset(dest) if EA.does_asset_exist(dest) else EA.duplicate_asset(original.get_path_name(),dest)
        model=original.data_model_interface
        names=list(model.get_bone_track_names())
        hip=next(n for n in names if str(n).lower().split(':')[-1]=='hips')
        rate=model.get_frame_rate();fps=rate.numerator/rate.denominator
        rest=AP.get_ref_bone_pose(ref,hip,unreal.AnimPoseSpaces.LOCAL).translation
        positions=[];rotations=[];scales=[];before=0;after=0
        for i in range(model.get_number_of_keys()):
            pose=AP.get_anim_pose_at_time(original,i/fps,opts)
            tr=AP.get_bone_pose(pose,hip,unreal.AnimPoseSpaces.LOCAL)
            loc=tr.translation;dx=loc.x-rest.x;dy=loc.y-rest.y;dist=math.hypot(dx,dy)
            before=max(before,dist)
            # Keep weight transfer, but no uncontrolled mesh travel through the player capsule.
            bounded=20*math.tanh(dist/40)
            scale=bounded/dist if dist>1e-6 else 1
            positions.append(unreal.Vector(rest.x+dx*scale,rest.y+dy*scale,loc.z))
            rotations.append(tr.rotation);scales.append(tr.scale3d);after=max(after,bounded)
        controller=clip.controller
        assert controller.set_bone_track_keys(hip,positions,rotations,scales,False),dest
        clip.set_editor_property('enable_root_motion',False)
        clip.set_editor_property('force_root_lock',str(names[0]).lower()!=str(hip).lower())
        assert EA.save_loaded_asset(clip,False),dest
        actor.set_editor_property(prop,clip)
        rows.append(dict(role=role,kind=kind,original=original.get_path_name(),clip=dest,max_horizontal_before=round(before,2),max_horizontal_after=round(after,2)))
        print(role,kind,round(before,1),'->',round(after,1))
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
open(r'D:\dvor2007_work\auto\s23\inplace_clips.json','w',encoding='utf-8').write(json.dumps(rows,ensure_ascii=False,indent=2))
print('INPLACE',len(rows))
