"""Keep opaque building modules in Nanite's VSM path; retain glass and all existing transforms."""
import unreal,json
ea=unreal.EditorAssetLibrary;eas=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
path='/Game/Dvor2007/Geometry/S25/SM_SolidCubeNanite'
m=ea.load_asset(path) if ea.does_asset_exist(path) else ea.duplicate_asset('/Engine/BasicShapes/Cube',path)
settings=m.get_editor_property('nanite_settings')
if not settings.enabled:
 settings.enabled=True;settings.fallback_relative_error=0
 unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(m,settings,True)
 ea.save_loaded_asset(m,False)
def opaque(mat):
 if not mat:return False
 for _ in range(8):
  if isinstance(mat,unreal.Material):return mat.get_editor_property('blend_mode')==unreal.BlendMode.BLEND_OPAQUE
  if isinstance(mat,unreal.MaterialInstanceConstant):mat=mat.get_editor_property('parent')
  else:return False
 return False
changed=[]
for a in eas.get_all_level_actors():
 if a.get_editor_property('hidden') or not a.get_actor_label().startswith(('Block_','Shop_','S25_Pharmacy')):continue
 for c in a.get_components_by_class(unreal.StaticMeshComponent):
  if c.static_mesh and c.static_mesh.get_path_name() in ['/Engine/BasicShapes/Cube.Cube',m.get_path_name()] and c.get_editor_property('cast_shadow') and all(opaque(c.get_material(i)) for i in range(c.get_num_materials())):
   a.modify();c.modify();c.set_static_mesh(m)
   changed.append({'actor':a.get_actor_label(),'component':c.get_name(),'instances':c.get_instance_count() if isinstance(c,unreal.InstancedStaticMeshComponent) else 1})
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump({'mesh':path,'nanite':True,'components':changed},open('D:/dvor2007_work/auto/s25/vsm_fix.json','w'),indent=2)
print('VSM: opaque Nanite building components',len(changed),'instances',sum(x['instances'] for x in changed))
