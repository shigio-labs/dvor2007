import unreal, math, json, os
EA=unreal.EditorAssetLibrary
AP=unreal.AnimPoseExtensions
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
opts=unreal.AnimPoseEvaluationOptions()
out=r'D:\dvor2007_work\auto\s24'
os.makedirs(out,exist_ok=True)
rows=[]

def inplace(role,source,kind,loop=False):
    dest='/Game/Dvor2007/Characters/Furries/'+role+'/S24/A_'+role+'_'+kind
    clip=EA.load_asset(dest) if EA.does_asset_exist(dest) else EA.duplicate_asset(source.get_path_name(),dest)
    model=source.data_model_interface
    names=list(model.get_bone_track_names())
    hip=next(n for n in names if str(n).lower().split(':')[-1]=='hips')
    fps=model.get_frame_rate().numerator/model.get_frame_rate().denominator
    frames=model.get_number_of_keys()
    trs=[AP.get_bone_pose(AP.get_anim_pose_at_time(source,i/fps,opts),hip,unreal.AnimPoseSpaces.LOCAL) for i in range(frames)]
    first,last=trs[0].translation,trs[-1].translation
    dx,dy=last.x-first.x,last.y-first.y
    ps=[];rs=[];ss=[]
    for i,tr in enumerate(trs):
        p=tr.translation;t=i/max(frames-1,1)
        if loop:
            # Remove the locomotion trajectory, preserving side-to-side transfer and vertical footwork.
            x=p.x-dx*t;y=p.y-dy*t
            if i==frames-1: x=first.x;y=first.y
        else:
            d=math.hypot(p.x,p.y);k=24*math.tanh(d/35)/max(d,.0001)
            x=p.x*k;y=p.y*k
        ps.append(unreal.Vector(x,y,p.z));rs.append(tr.rotation);ss.append(tr.scale3d)
    assert clip.controller.set_bone_track_keys(hip,ps,rs,ss,False)
    clip.set_editor_property('enable_root_motion',False)
    clip.set_editor_property('force_root_lock',str(names[0]).lower()!=str(hip).lower())
    EA.save_loaded_asset(clip,False)
    rows.append(dict(role=role,kind=kind,path=dest,source=source.get_path_name(),removed_cycle_cm=round(math.hypot(dx,dy),2),max_xy_cm=round(max(math.hypot(v.x,v.y) for v in ps),2)))
    return clip

profiles={
 'fox':('Stand_Dodge',0,1.1,.4,1),
 'hare':('Rising_Flying_Kick',0,1.85,.85,1),
 'raccoon':('Dodge_and_Counter',0,1.4,.6,1),
 'hyena':('Grip_and_Throw_Down',.55,3.5,2.6,1.35),
 'skunk':('Zombie_Scream',0,2.5,.9,1.05),
 'cat_v1':('Crouch_Pull_and_Throw',2.55,4.5,3.46,1.3),
 'cat_v2_fursuit':('Crouch_Pull_and_Throw',2.55,4.5,3.46,1.3),
 'bear_v1':('Charged_Ground_Slam',.7,2.9,1.76,1.35),
 'bear_v2_fursuit':('Charged_Ground_Slam',.7,2.9,1.76,1.35),
}
assignment=[]
for actor in EAS.get_all_level_actors():
    if actor.get_class().get_name()!='DvorEnemy':continue
    role=actor.get_actor_label().split('_Enemy_')[-1]
    def src(name):return EA.load_asset('/Game/Dvor2007/Characters/Furries/'+role+'/Anims/A_'+role+'_'+name)
    row=dict(label=actor.get_actor_label(),role=role)
    for prop in ['walk_anim','idle_anim','retreat_anim']:
        original=actor.get_editor_property(prop)
        if original:
            # Always start from the original pack so a repeated run never double-corrects a track.
            if '/S24/' in original.get_path_name():
                old=next(x for x in json.load(open(out+'/animation_manifest.json')) if x['role']==role and x['kind']==prop)
                original=EA.load_asset(old['source'])
            corrected=inplace(role,original,prop,True)
            actor.set_editor_property(prop,corrected);row[prop]=corrected.get_path_name()
    name,start,end,contact,rate=profiles[role]
    row.update(special_anim=inplace(role,src(name),'special').get_path_name(),special_start=start,special_end=end,special_contact=contact,special_rate=rate)
    if role in ['bear_v1','bear_v2_fursuit','hyena']:
        row['charge_anim']=inplace(role,src('Male_Head_Down_Charge' if role=='hyena' else 'Standard_Forward_Charge'),'charge',True).get_path_name()
    if role=='raccoon':row['dodge_anim']=inplace(role,src('Quick_Step_and_Spin_Dodge'),'dodge').get_path_name()
    actor.set_editor_property('aggro_range',2400.0)
    speed={'fox':390,'raccoon':330,'hyena':355,'hare':330,'skunk':380,'cat_v1':210,'cat_v2_fursuit':210,'bear_v1':175,'bear_v2_fursuit':175}[role]
    actor.set_editor_property('walk_speed',float(speed))
    nominal={'fox':366,'hyena':475,'skunk':520,'raccoon':320,'hare':300,'cat_v1':190,'cat_v2_fursuit':190,'bear_v1':145,'bear_v2_fursuit':145}[role]
    actor.set_editor_property('anim_walk_speed',float(nominal))
    assignment.append(row)
json.dump(rows,open(out+'/animation_manifest.json','w'),ensure_ascii=False,indent=2)
json.dump(assignment,open(out+'/scene_assignments.json','w'),ensure_ascii=False,indent=2)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('Corrected clips',len(rows),'characters',len(assignment))
print([(x['role'],x['removed_cycle_cm'],x['max_xy_cm']) for x in rows if x['kind']=='walk_anim'])
