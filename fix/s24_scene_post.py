import unreal,json
EA=unreal.EditorAssetLibrary
EAS=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors={a.get_actor_label():a for a in EAS.get_all_level_actors()}
rows=json.load(open(r'D:\dvor2007_work\auto\s24\scene_assignments.json'))
for row in rows:
 a=actors[row['label']]
 for key,value in row.items():
  if key in ['label','role']:continue
  if key.endswith('_anim'):value=EA.load_asset(value);assert value,key
  a.set_editor_property(key,value)
 # Keep the current health tuning; the roster defines behaviours, not an obligatory difficulty spike.
 a.set_editor_property('attack_cooldown',1.6 if row['role']=='fox' else 1.9)
mesh=EA.load_asset('/Game/Dvor2007/FX/S24/SM_GlassShard')
print('SHARD BOUNDS',mesh.get_bounds())
print('SKY BOUNDS',actors['S24_EveningSky'].get_actor_bounds(False))
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('ASSIGNED',len(rows),'role profiles; map saved')
