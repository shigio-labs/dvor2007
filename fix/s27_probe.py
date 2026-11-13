import unreal,json
EA=unreal.EditorAssetLibrary;MEL=unreal.MaterialEditingLibrary
paths=['/Game/Dvor2007/ThirdParty/tree_maple_autumn/'+n for n in ['tree','yellow','orange']]+['/Game/Dvor2007/ThirdParty/tree_birch_autumn/birch_tree_free','/Game/PostSovietWorld/Meshes/Trees/SM_Birch_02','/Game/PostSovietWorld/Meshes/Trees/SM_Maple_04','/Game/PostSovietWorld/Meshes/SM_WallWindowNarrow02','/Game/Dvor2007/Geometry/S20/SM_DeadMaple']
rows=[]
for p in paths:
 m=EA.load_asset(p)
 if not m:continue
 bb=m.get_bounding_box();row={'path':p,'bounds':[bb.min.to_tuple(),bb.max.to_tuple()],'slots':[]}
 for s in m.static_materials:
  mat=s.material_interface
  row['slots'].append({'slot':str(s.material_slot_name),'mat':mat.get_path_name() if mat else None,'textures':[t.get_path_name() for t in MEL.get_material_used_textures(mat)] if mat else []})
 rows.append(row)
json.dump(rows,open('D:/dvor2007_work/auto/s27/mesh_probe.json','w'),indent=2)
for row in rows:print(row)

