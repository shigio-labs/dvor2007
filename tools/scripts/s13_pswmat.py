import unreal as U, json, os
AR=U.AssetRegistryHelpers.get_asset_registry()
PIDX={str(d.asset_name):str(d.package_name) for d in AR.get_assets_by_path('/Game/PostSovietWorld',True)}
out={}
def texinfo(mi):
 d={'name':mi.get_name(),'class':mi.get_class().get_name()}
 try:
  d['parent']=mi.get_editor_property('parent').get_name()
  d['tex']={str(p.parameter_info.name):(p.parameter_value.get_name() if p.parameter_value else None) for p in mi.get_editor_property('texture_parameter_values')}
 except Exception as e:d['err']=str(e)
 try:
  d['base_textures']=[t.get_name() for t in U.MaterialEditingLibrary.get_used_textures(mi.get_base_material())][:12]
 except Exception as e:d['bt_err']=str(e)
 return d
for n in ('SM_WallWindowWide01','SM_WallWindowWide02','SM_WallPlain02','SM_WallBalcony02','SM_WallPlainHalf02','MI_WallOutsidePoundedAsphalt'):
 o=U.load_asset(PIDX[n])
 if isinstance(o,U.StaticMesh):out[n]=[[str(s.material_slot_name),texinfo(s.material_interface) if s.material_interface else None] for s in o.static_materials]
 else:out[n]=texinfo(o)
# all PSW wall-outside material instances available
out['outside_mis']=sorted([k for k in PIDX if k.startswith('MI_') and ('Outside' in k or 'Panel' in k or 'Facade' in k)])[:80]
json.dump(out,open(os.path.join(os.environ['DVOR_OUT'],'pswmat.json'),'w'),indent=1,default=str)
U.SystemLibrary.quit_editor()
