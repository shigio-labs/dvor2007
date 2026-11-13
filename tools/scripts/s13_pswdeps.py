import unreal as U, json, os
AR=U.AssetRegistryHelpers.get_asset_registry()
ds=AR.get_assets_by_path('/Game/PostSovietWorld',True)
cls={}
for d in ds:
 c=str(d.asset_class_path.asset_name);cls[c]=cls.get(c,0)+1
out={'classes':cls}
PIDX={str(d.asset_name):str(d.package_name) for d in ds}
opt=U.AssetRegistryDependencyOptions(include_soft_package_references=True,include_hard_package_references=True)
for n in ('M_WallWindowWide01','M_WallOutside02','M_WallOutsidePoundedAsphalt','M_WallPlain01_WallOutside01_BC','M_WallBalcony02','M_WallPlainHalf01','M_WallWindowNarrow_WallOutsideWindowNarrow_BC' ):
 p=PIDX.get(n) or PIDX.get(n.replace('M_','MI_',1))
 if not p:out[n]='missing';continue
 deps=AR.get_dependencies(U.Name(p),opt) or []
 out[n]=[(str(x),U.EditorAssetLibrary.does_asset_exist(str(x))) for x in deps]
json.dump(out,open(os.path.join(os.environ['DVOR_OUT'],'pswdeps.json'),'w'),indent=1,default=str)
U.SystemLibrary.quit_editor()
