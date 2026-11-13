import unreal,json,os,collections
OUT='D:/dvor2007_work/auto/s27'
os.makedirs(OUT,exist_ok=True)
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors=EAS.get_all_level_actors()
def v(x):return [round(z,3) for z in x.to_tuple()]
rows=[]
for a in actors:
    d={'name':a.get_actor_label(),'path':a.get_path_name(),'class':a.get_class().get_name(),'level':a.get_outer().get_outer().get_name(),'loc':v(a.get_actor_location()),'rot':v(a.get_actor_rotation()),'scale':v(a.get_actor_scale3d()),'hidden':a.get_editor_property('hidden'),'tags':[str(t) for t in a.tags],'components':[]}
    p=a.get_attach_parent_actor();d['parent']=p.get_actor_label() if p else None
    for c in a.get_components_by_class(unreal.StaticMeshComponent):
        m=c.static_mesh
        if not m:continue
        b=c.get_editor_property('bounds') if False else None
        q={'name':c.get_name(),'mesh':m.get_path_name(),'loc':v(c.get_world_location()),'rot':v(c.get_world_rotation()),'scale':v(c.get_world_scale()),'materials':[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())],'collision':str(c.get_collision_enabled()),'profile':str(c.get_collision_profile_name()),'visible':c.is_visible(),'lb':[v(m.get_bounding_box().min),v(m.get_bounding_box().max)]}
        if isinstance(c,unreal.InstancedStaticMeshComponent):q['instances']=[{'loc':v(c.get_instance_transform(i,True).translation),'rot':v(c.get_instance_transform(i,True).rotation.rotator()),'scale':v(c.get_instance_transform(i,True).scale3d)} for i in range(c.get_instance_count())]
        d['components'].append(q)
    b=a.get_actor_bounds(False);d['bounds']=[v(b[0]),v(b[1])]
    rows.append(d)
json.dump(rows,open(OUT+'/scene_before.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
reg=unreal.AssetRegistryHelpers.get_asset_registry()
assets=[{'path':str(a.package_name),'class':str(a.asset_class_path.asset_name)} for a in reg.get_assets_by_path('/Game',True)]
json.dump(assets,open(OUT+'/assets.json','w'),indent=1)
print('AUDIT',len(rows),'actors',len(assets),'assets')
print('special',[(d['name'],d['loc']) for d in rows if d['class'] in ['DvorDrivableCar','DvorDoor','PlayerStart']])

