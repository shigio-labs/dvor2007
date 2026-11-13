import unreal as U
AR=U.AssetRegistryHelpers.get_asset_registry()
idx={str(d.asset_name):str(d.package_name) for d in AR.get_assets_by_path('/Game/PostSovietWorld',True)}
for n in ['SM_WallPlain02','SM_WallWindowWide02','SM_WallBalcony02','SM_WallPlainHalf02','SM_WallWindowNarrow02','SM_Balcony01_Var02','SM_Balcony02_Var01','SM_WindowWide01_Glass','SM_BalconyDoorWindow01_Glass']:
  m=U.load_asset(idx[n]);md=m.get_static_mesh_description(0)
  st={}
  for t in range(md.get_triangle_count()):
    tid=U.TriangleID(t)
    pg=md.get_triangle_polygon_group(tid).id_value if hasattr(md.get_triangle_polygon_group(tid),'id_value') else str(md.get_triangle_polygon_group(tid))
    ps=[md.get_vertex_position(md.get_vertex_instance_vertex(v)) for v in md.get_triangle_vertex_instances(tid)]
    a=ps[1]-ps[0];b=ps[2]-ps[0];nrm=a.cross(b);ar=nrm.length()/2
    if ar<1e-6: continue
    nrm=nrm/(ar*2)
    s=st.setdefault(pg,{'area':0,'ny+':0,'ny-':0,'y':0,'zmax':-1e9,'ymin':1e9,'ymax':-1e9})
    s['area']+=ar;cy=(ps[0].y+ps[1].y+ps[2].y)/3;s['y']+=cy*ar
    if nrm.y>0.7:s['ny+']+=ar
    if nrm.y<-0.7:s['ny-']+=ar
    s['ymin']=min(s['ymin'],cy);s['ymax']=max(s['ymax'],cy)
  slots=[str(x.material_slot_name) for x in m.static_materials]
  for k,s in st.items():
    U.log('DVOR_S %s pg=%s slot=%s area=%.0f ny+=%.0f ny-=%.0f ymean=%.1f yr=%.0f..%.0f'%(n,k,slots[int(k)] if str(k).isdigit() and int(k)<len(slots) else '?',s['area'],s['ny+'],s['ny-'],s['y']/s['area'],s['ymin'],s['ymax']))
