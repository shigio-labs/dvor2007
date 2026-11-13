import unreal as U, json, os
AR=U.AssetRegistryHelpers.get_asset_registry()
idx={str(d.asset_name):str(d.package_name) for d in AR.get_assets_by_path('/Game/PostSovietWorld',True)}
def ld(n): return U.load_asset(idx[n]) if n in idx else None
names=[n for n in sorted(idx) if n.startswith('SM_')]
for n in names:
  m=ld(n)
  if not isinstance(m,U.StaticMesh): continue
  b=m.get_bounding_box()
  mats=[(str(s.material_slot_name),s.material_interface.get_name() if s.material_interface else None) for s in m.static_materials]
  U.log('DVOR_B %s min=(%d,%d,%d) max=(%d,%d,%d) mats=%s'%(n,b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z,mats))
# hole analysis via mesh description
def holes(n):
  m=ld(n);md=m.get_static_mesh_description(0)
  if md is None: U.log('DVOR_H %s nomd'%n);return
  tris=[]
  nt=md.get_triangle_count()
  for t in range(nt):
    tid=U.TriangleID(t)
    vis=md.get_triangle_vertex_instances(tid)
    ps=[md.get_vertex_position(md.get_vertex_instance_vertex(v)) for v in vis]
    tris.append([(p.x,p.y,p.z) for p in ps])
  b=m.get_bounding_box()
  def cover(x,z,ymin=None):
    hit=[]
    for tr in tris:
      (x1,y1,z1),(x2,y2,z2),(x3,y3,z3)=tr
      d=(z2-z3)*(x1-x3)+(x3-x2)*(z1-z3)
      if abs(d)<1e-6: continue
      a=((z2-z3)*(x-x3)+(x3-x2)*(z-z3))/d; bb=((z3-z1)*(x-x3)+(x1-x3)*(z-z3))/d; c=1-a-bb
      if a>=-1e-4 and bb>=-1e-4 and c>=-1e-4: hit.append(a*y1+bb*y2+c*y3)
    return hit
  rows=[]
  for zi in range(int(b.min.z)+5,int(b.max.z),10):
    row=''
    for xi in range(int(b.min.x)+5,int(b.max.x),10):
      h=cover(xi,zi)
      row+=('#' if any(y<=b.min.y+4 for y in h) else ('+' if h else '.'))
    rows.append('%4d %s'%(zi,row))
  U.log('DVOR_H %s tris=%d x=%d..%d'%(n,nt,b.min.x,b.max.x))
  for r in reversed(rows): U.log('DVOR_H '+r)
for n in ['SM_WallWindowWide02','SM_WallWindowNarrow02','SM_WallBalcony02','SM_WallBalcony01']:
  try: holes(n)
  except Exception as e: U.log('DVOR_H %s err %s'%(n,e))
