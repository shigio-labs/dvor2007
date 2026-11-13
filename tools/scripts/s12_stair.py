# Stage12 stairwell: varied apartment doors, own Cyrillic graffiti + notices (generated textures), landing-side paint on flat entrance wall
import unreal as U, os, json, math, glob
OUT=os.environ['DVOR_OUT'];R={'warn':[],'tex':[],'doors':[],'graf':[],'skipped':[],'n400':[],'landing':[],'hidden':[]}
def LOG(s):U.log('DVOR_S12S '+str(s))
def WARN(s):R['warn'].append(s);LOG('WARN '+s)
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem);LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
LES.set_current_level_by_name('L_Courtyard')
W=U.EditorLevelLibrary.get_editor_world()
EAL=U.EditorAssetLibrary;MEL=U.MaterialEditingLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
from dvor import materials as M
AR=U.AssetRegistryHelpers.get_asset_registry()
IDX={}
for d in AR.get_assets_by_path('/Game/SovietFlat',True):IDX.setdefault(str(d.asset_name),str(d.package_name))
def A(n):
 p=IDX.get(n);return U.load_asset(p) if p else None
acts=list(E.get_all_level_actors());by={a.get_actor_label():a for a in acts}
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube');PLANE=U.load_asset('/Engine/BasicShapes/Plane.Plane');SPH=U.load_asset('/Engine/BasicShapes/Sphere.Sphere');CYL=U.load_asset('/Engine/BasicShapes/Cylinder.Cylinder')
TAG=U.Name('DVOR_STAGE12')
def V(*p):return U.Vector(*p)
def bb(a):
 o,e=a.get_actor_bounds(False);return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
def rb(b):return [round(x,1) for x in b]
def spawn(label,mesh,loc,rot=None,scale=(1,1,1),mat=None,col=False,shadow=True,folder='Stage12/Stairwell'):
 a=E.spawn_actor_from_object(mesh,V(*loc),rot or U.Rotator())
 a.set_actor_label(label);a.set_actor_scale3d(V(*scale));a.set_folder_path(folder);a.tags=[TAG]
 c=a.static_mesh_component
 if mat:
  for i in range(max(1,c.get_num_materials())):c.set_material(i,mat)
 if not col:c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION)
 c.set_cast_shadow(shadow);return a
def box(label,b,mat,col=False,shadow=True,folder='Stage12/Stairwell'):
 return spawn(label,CUBE,((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2),None,(max(b[1]-b[0],0.05)/100,max(b[3]-b[2],0.05)/100,max(b[5]-b[4],0.05)/100),mat,col,shadow,folder)
VOL=[a for a in acts if isinstance(a,U.Volume)]
def trace(s,e,ign=None):
 h=U.SystemLibrary.line_trace_single(W,V(*s),V(*e),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,VOL+(ign or []),U.DrawDebugTrace.NONE,True)
 if not h:return None
 t=h.to_tuple();vs=[x for x in t if isinstance(x,U.Vector)];ac=[x for x in t if isinstance(x,U.Actor)];cp=[x for x in t if isinstance(x,U.PrimitiveComponent)]
 if not t[0]:return None
 return (ac[0] if ac else None,vs[0],vs[2],cp[0] if cp else None)
# ================= 1. textures + material
SRC=r'D:\dvor2007_work\s12\graffiti';TD='/Game/Dvor2007/Textures/S12/Graffiti';MD='/Game/Dvor2007/Materials/S12'
tasks=[]
for f in sorted(glob.glob(os.path.join(SRC,'*.png'))):
 t=U.AssetImportTask();t.set_editor_property('filename',f);t.set_editor_property('destination_path',TD);t.set_editor_property('automated',True);t.set_editor_property('replace_existing',True);t.set_editor_property('save',True);tasks.append(t)
AT.import_asset_tasks(tasks)
TEX={}
for f in sorted(glob.glob(os.path.join(SRC,'*.png'))):
 n=os.path.splitext(os.path.basename(f))[0];p=TD+'/'+n
 if EAL.does_asset_exist(p):
  tx=U.load_asset(p);tx.set_editor_property('srgb',True);tx.set_editor_property('compression_settings',U.TextureCompressionSettings.TC_DEFAULT);tx.set_editor_property('lod_group',U.TextureGroup.TEXTUREGROUP_WORLD)
  EAL.save_loaded_asset(tx);TEX[n]=tx;R['tex'].append([n,tx.blueprint_get_size_x(),tx.blueprint_get_size_y()])
 else:WARN('import failed '+n)
mp=MD+'/M_S12_Graffiti'
if EAL.does_asset_exist(mp):EAL.delete_asset(mp)
mat=AT.create_asset('M_S12_Graffiti',MD,U.Material,U.MaterialFactoryNew())
mat.set_editor_property('blend_mode',U.BlendMode.BLEND_MASKED);mat.set_editor_property('two_sided',True);mat.set_editor_property('opacity_mask_clip_value',0.4)
wp=MEL.create_material_expression(mat,U.MaterialExpressionWorldPosition,-1100,0)
tp=MEL.create_material_expression(mat,U.MaterialExpressionTransformPosition,-900,0)
tp.set_editor_property('transform_source_type',U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
tp.set_editor_property('transform_type',U.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL)
MEL.connect_material_expressions(wp,'',tp,'')
cu=MEL.create_material_expression(mat,U.MaterialExpressionCustom,-700,0)
ci=U.CustomInput();ci.set_editor_property('input_name','P');cu.set_editor_property('inputs',[ci])
cu.set_editor_property('code','return float2(P.x*0.01+0.5, 0.5-P.y*0.01);');cu.set_editor_property('output_type',U.CustomMaterialOutputType.CMOT_FLOAT2)
MEL.connect_material_expressions(tp,'',cu,'P')
tx=MEL.create_material_expression(mat,U.MaterialExpressionTextureSampleParameter2D,-450,0);tx.set_editor_property('parameter_name','Tex');tx.set_editor_property('texture',list(TEX.values())[0])
tx.set_editor_property('sampler_type',U.MaterialSamplerType.SAMPLERTYPE_COLOR)
MEL.connect_material_expressions(cu,'',tx,'UVs')
ti=MEL.create_material_expression(mat,U.MaterialExpressionVectorParameter,-450,300);ti.set_editor_property('parameter_name','Tint');ti.set_editor_property('default_value',U.LinearColor(1,1,1,1))
mu=MEL.create_material_expression(mat,U.MaterialExpressionMultiply,-200,0);MEL.connect_material_expressions(tx,'RGB',mu,'A');MEL.connect_material_expressions(ti,'',mu,'B')
op=MEL.create_material_expression(mat,U.MaterialExpressionScalarParameter,-450,450);op.set_editor_property('parameter_name','Opacity');op.set_editor_property('default_value',1.0)
mo=MEL.create_material_expression(mat,U.MaterialExpressionMultiply,-200,300);MEL.connect_material_expressions(tx,'A',mo,'A');MEL.connect_material_expressions(op,'',mo,'B')
ro=MEL.create_material_expression(mat,U.MaterialExpressionScalarParameter,-450,600);ro.set_editor_property('parameter_name','Roughness');ro.set_editor_property('default_value',0.8)
MEL.connect_material_property(mu,'',U.MaterialProperty.MP_BASE_COLOR);MEL.connect_material_property(mo,'',U.MaterialProperty.MP_OPACITY_MASK);MEL.connect_material_property(ro,'',U.MaterialProperty.MP_ROUGHNESS)
MEL.recompile_material(mat);EAL.save_loaded_asset(mat)
MIS={}
def gmi(tn,tint=(1,1,1),opac=1.0,rough=0.8):
 key=(tn,tint,opac)
 if key in MIS:return MIS[key]
 nm='MI_S12_%s_%d'%(tn.replace('T_S12',''),len([k for k in MIS if k[0]==tn]))
 p=MD+'/'+nm
 if EAL.does_asset_exist(p):EAL.delete_asset(p)
 mi=AT.create_asset(nm,MD,U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew())
 MEL.set_material_instance_parent(mi,mat);MEL.set_material_instance_texture_parameter_value(mi,'Tex',TEX[tn])
 MEL.set_material_instance_vector_parameter_value(mi,'Tint',U.LinearColor(tint[0],tint[1],tint[2],1));MEL.set_material_instance_scalar_parameter_value(mi,'Opacity',opac);MEL.set_material_instance_scalar_parameter_value(mi,'Roughness',rough)
 MEL.update_material_instance(mi);EAL.save_loaded_asset(mi);MIS[key]=mi;return mi
# ================= 2. graffiti/notices placement by traces
def place(name,tn,P,d,w,h,tint=(1,1,1),opac=1.0,rough=0.8,fixed=None,shifts=(0,25,-25,50,-50,80,-80)):
 if tn not in TEX:WARN('no tex '+tn);return
 t=(-d[1],d[0]);n=(-d[0],-d[1])
 for sh in shifts:
  C=(P[0]+t[0]*sh,P[1]+t[1]*sh,P[2])
  if fixed is not None:depth=None;hitlab='fixed';ok=True
  else:
   pts=[C]+[(C[0]+t[0]*sx*w*0.48,C[1]+t[1]*sx*w*0.48,C[2]+sz*h*0.48) for sx in (-1,1) for sz in (-1,1)]
   ds=[];labs=[]
   for q in pts:
    s=(q[0]-d[0]*70,q[1]-d[1]*70,q[2]);e=(q[0]+d[0]*70,q[1]+d[1]*70,q[2])
    hh=trace(s,e)
    if not hh:break
    nd=hh[2].x*n[0]+hh[2].y*n[1]
    if nd<0.97:break
    ds.append((hh[1].x-s[0])*d[0]+(hh[1].y-s[1])*d[1]);labs.append(hh[0].get_actor_label() if hh[0] else '?')
   ok=len(ds)==5 and max(ds)-min(ds)<0.8
   if ok:depth=min(ds);hitlab=labs[0]
  if not ok:continue
  if fixed is None:
   cx=C[0]-d[0]*70+d[0]*depth+n[0]*0.35;cy=C[1]-d[1]*70+d[1]*depth+n[1]*0.35
  else:
   cx,cy=(fixed,C[1]) if d[0]!=0 else (C[0],fixed)
  r=(-d[1],d[0],0.0)
  rot=U.MathLibrary.make_rot_from_xy(V(*r),V(0,0,1))
  a=spawn('S12_Graf_'+name,PLANE,(cx,cy,C[2]),rot,(w/100,h/100,1),gmi(tn,tint,opac,rough),False,False,'Stage12/Graffiti')
  R['graf'].append([name,tn,[round(cx,1),round(cy,1),round(C[2],1)],[w,h],hitlab,sh]);return a
 R['skipped'].append([name,P]);WARN('graffiti skipped (no clean wall) '+name)
Wd=(-1,0);Ed=(1,0)
# lobby (floor 0)
place('TsoiZhiv_Lobby','T_S12G_TsoiZhiv',(400,-4800,185),Wd,120,60,(1,1,1),0.95)
place('Spartak_Lobby','T_S12G_Spartak',(800,-4720,175),Ed,110,55,(1,1,1),0.95)
place('Vasya_Lobby','T_S12G_Vasya',(400,-4950,140),Wd,80,40)
place('Note_Water','T_S12N_Water',(800,-4600,160),Ed,30,40,(1,1,1),1,0.9)
place('Note_Meeting','T_S12N_Meeting',(800,-4645,158),Ed,30,40,(0.97,0.95,0.9),1,0.9)
place('Note_Cat','T_S12N_Cat',(400,-4640,150),Wd,30,40,(1,1,1),1,0.9)
place('Note_Trash','T_S12N_Trash',(400,-5020,155),Wd,30,40,(0.95,0.95,0.92),1,0.9)
# flights (alternating sides, ~1.3m above mid-landing)
place('Kino','T_S12G_Kino',(400,-5360,320),Wd,100,50)
place('SashaLena','T_S12G_SashaLena',(800,-5360,330),Ed,100,50)
place('Mnogotochie','T_S12G_Mnogotochie',(800,-5420,215),Ed,90,45)
place('ScratchLyosha','T_S12G_ScratchLyosha',(400,-5440,290),Wd,70,35,(1,1,1),0.9)
place('DDT','T_S12G_DDT',(400,-5330,460),Wd,60,40)
place('Zenit','T_S12G_Zenit',(800,-5400,470),Ed,90,45)
place('Repair','T_S12N_Repair',(400,-5470,450),Wd,30,40,(1,1,1),1,0.9)
place('ScratchKino','T_S12G_ScratchKino',(800,-5300,520),Ed,35,35)
place('Year','T_S12G_Year',(400,-5450,560),Wd,40,40)
place('Svetka','T_S12G_Svetka',(400,-5380,610),Wd,60,40)
place('Dimon','T_S12G_Dimon',(800,-5340,610),Ed,80,40)
place('Tanya','T_S12G_Tanya',(400,-5380,750),Wd,90,45)
place('KiSh','T_S12G_KiSh',(800,-5400,745),Ed,50,50)
place('Alisa','T_S12G_Alisa',(400,-5330,885),Wd,90,45)
place('Hoy','T_S12G_Hoy',(800,-5330,890),Ed,40,40)
# outside: yard face of block A near the entrance (old panel planes at y -4497 have no trace collision -> fixed offset)
place('Rayon_Yard','T_S12G_Rayon',(690,-4497,150),(0,-1),110,40,(1,1,1),0.9,0.85,fixed=-4496.6,shifts=(0,))
place('Spartak_Yard','T_S12G_Spartak',(350,-4497,140),(0,-1),90,45,(1,1,1),0.85,0.85,fixed=-4496.6,shifts=(0,))
# exit: new south end wall of D_West (seen when driving out)
place('TsoiZhiv_Exit','T_S12G_TsoiZhiv',(-3050,-3226,150),(0,1),130,65,(1,1,1),0.9,0.85)
# ================= 3. varied apartment doors (replace identical S10 facade doors; keep numbers/plates)
for a in acts:
 l=a.get_actor_label()
 if l.startswith('S10_Apt') and (l.endswith('_Frame') or l.endswith('_Leaf')):
  c=a.static_mesh_component;c.set_visibility(False,True);c.set_collision_enabled(U.CollisionEnabled.NO_COLLISION);a.set_actor_hidden_in_game(True);R['hidden'].append(l)
cm=lambda n,rgb,ro,me=0.0:M.color_mi(n,rgb,ro,metal=me,wet=0)
mBrownMetal=cm('S12_DoorMetalBrown',(0.20,0.11,0.07),0.45,0.6);mGreyMetal=cm('S12_DoorMetalGrey',(0.30,0.31,0.32),0.4,0.75)
mDermBlack=cm('S12_DermBlack',(0.025,0.022,0.02),0.35);mDermBurg=cm('S12_DermBurgundy',(0.16,0.03,0.035),0.38);mDermBrown=cm('S12_DermBrown',(0.13,0.07,0.035),0.4)
mBrass=cm('S12_Brass',(0.62,0.45,0.16),0.3,1.0);mChrome=cm('S12_Chrome',(0.75,0.75,0.75),0.15,1.0);mFrameWood=cm('S12_FrameWoodPaint',(0.32,0.20,0.12),0.55);mFrameGrey=cm('S12_FrameGrey',(0.18,0.18,0.18),0.5,0.4)
mPeep=cm('S12_Peephole',(0.03,0.03,0.03),0.1,0.5)
def wallface(wx,n,z0):
 h=trace((wx+n[0]*60,-5150,z0+150),(wx-n[0]*30,-5150,z0+150))
 if h and abs(h[2].x*n[0])>0.97:return h[1].x
 WARN('wall face not found at x %s z %s'%(wx,z0));return wx
def mk_local(F,n,yc):
 r=(0.0,-1.0) if n[0]>0 else (0.0,1.0)
 def L(s0,s1,o0,o1,z0,z1):
  xs=sorted((F+n[0]*o0,F+n[0]*o1));ys=sorted((yc+r[1]*s0,yc+r[1]*s1));return [xs[0],xs[1],ys[0],ys[1],z0,z1]
 return L,r
def door_proc(tag,F,n,yc,z,kind,leafm,framem):
 L,r=mk_local(F,n,yc);out=[]
 out.append(box(tag+'_JambL',L(-52,-46,0,8,z,z+208)+[],framem,True));out.append(box(tag+'_JambR',L(46,52,0,8,z,z+208),framem,True));out.append(box(tag+'_Head',L(-52,52,0,8,z+202,z+208),framem,True))
 out.append(box(tag+'_Leaf',L(-46,46,1,6 if kind=='derm' else 5.5,z+1,z+202),leafm,True))
 fo=6 if kind=='derm' else 5.5
 out.append(box(tag+'_Rosette',L(33,36.5,fo,fo+1,z+92,z+104),mChrome if kind=='metal' else mBrass))
 out.append(box(tag+'_Lever',L(24,36,fo+1,fo+3,z+96.5,z+98.5),mChrome if kind=='metal' else mBrass))
 out.append(box(tag+'_LockLow',L(33.5,36,fo,fo+0.8,z+78,z+82),mChrome))
 if kind=='metal':
  out.append(box(tag+'_LockHigh',L(33.5,36,fo,fo+0.8,z+120,z+124),mChrome))
  for nm,(a0,a1,b0,b1) in {'TrimL':(-39,-37,12,190),'TrimR':(37,39,12,190),'TrimB':(-39,39,12,14),'TrimT':(-39,39,188,190),'TrimM':(-39,39,100,102)}.items():out.append(box(tag+'_'+nm,L(a0,a1,fo,fo+0.6,z+b0,z+b1),leafm))
 out.append(box(tag+'_Peephole',L(-1,1,fo,fo+0.7,z+156,z+158.5),mPeep))
 if kind=='derm':
  pts=[]
  for i in range(7):pts.append((-41,12+i*29));pts.append((41,12+i*29))
  for i in range(1,7):pts.append((-41+i*11.7,9));pts.append((-41+i*11.7,195))
  for i in range(3):
   for j in range(4):pts.append((-24+i*24,40+j*40))
  for k,(s_,zz) in enumerate(pts):
   b=L(s_-0.9,s_+0.9,fo-0.2,fo+1.0,z+zz-0.9,z+zz+0.9);out.append(spawn(tag+'_Stud%02d'%k,SPH,((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2),None,(0.018,0.018,0.018),mBrass,False,False))
 return out
def door_sf(tag,F,n,yc,z,which):
 yaw=90.0 if n[0]>0 else -90.0;lx=(0.0,1.0) if n[0]>0 else (0.0,-1.0);out=[]
 fr=A('SM_Door04Frame01' if which=='04' else 'SM_Door02BFrame01');lf=A('SM_Door04' if which=='04' else 'SM_Door02B')
 if not fr or not lf:WARN('SovietFlat door missing '+which);return out
 O=(F+n[0]*12,yc,z);S=0.95
 out.append(spawn(tag+'_Frame',fr,O,U.Rotator(yaw=yaw),(S,1,1),None,True))
 off=47.5*S*(1 if which=='04' else -1)
 out.append(spawn(tag+'_Leaf',lf,(O[0]+lx[0]*off,O[1]+lx[1]*off,z),U.Rotator(yaw=yaw),(S,1,1),None,True))
 if which=='04':
  for p in ('SM_Door04Part01','SM_Door04Part02','SM_Door04Part03','SM_Door04Part04'):
   m=A(p)
   if m:out.append(spawn(tag+'_'+p[-6:],m,O,U.Rotator(yaw=yaw),(S,1,1)))
 else:
  L,r=mk_local(F,n,yc)
  out.append(box(tag+'_Rosette',L(33,36,21.5,22.5,z+92,z+104),mBrass));out.append(box(tag+'_Lever',L(25,36,22.5,24.5,z+96.5,z+98.5),mBrass))
  out.append(box(tag+'_Peephole',L(-1,1,21,21.7,z+156,z+158.5),mPeep))
 return out
PLAN=[(1,'W',120,'derm',mDermBrown,mFrameWood),(2,'E',120,'metal',mGreyMetal,mFrameGrey),(3,'W',400,'sf04',None,None),(5,'E',400,'derm',mDermBurg,mFrameWood),(6,'W',680,'metal',mBrownMetal,mFrameGrey),(8,'E',680,'sf02',None,None)]
for num,side,z,kind,lm,fm in PLAN:
 wx=400.0 if side=='W' else 800.0;n=(1,0) if side=='W' else (-1,0);F=wallface(wx,n,z);tag='S12_Apt%d_%s'%(num,side)
 parts=door_proc(tag,F,n,-5176.0,z,kind,lm,fm) if kind in ('derm','metal') else door_sf(tag,F,n,-5176.0,z,kind[2:])
 B=None
 for a in parts:
  b=bb(a);B=b if B is None else [min(B[0],b[0]),max(B[1],b[1]),min(B[2],b[2]),max(B[3],b[3]),min(B[4],b[4]),max(B[5],b[5])]
 R['doors'].append({'n':tag,'num':num,'kind':kind,'face_x':round(F,2),'parts':len(parts),'bounds':rb(B) if B else None})
# doormats
mat_=A('SM_DoorCarpet01')
if mat_:
 for num,side,z in ((1,'W',120),(5,'E',400),(8,'E',680)):
  wx=400.0 if side=='W' else 800.0;n=1 if side=='W' else -1
  spawn('S12_Apt%d_Doormat'%num,mat_,(wx+n*42,-5176,z+0.2),U.Rotator(yaw=90),(0.75,0.75,1),None,False,False)
# N400 north (кв.4): look for a hidden leatherette door behind the S8 skin
for a in acts:
 try:b=bb(a)
 except Exception:continue
 if b[0]<600 and b[1]>520 and b[2]<-5100 and b[3]>-5130 and b[4]<600 and b[5]>420 and b[1]-b[0]<200:
  R['n400'].append([a.get_actor_label(),a.get_class().get_name(),bool(a.is_hidden_ed()),bool(a.is_temporarily_hidden_in_editor() if hasattr(a,'is_temporarily_hidden_in_editor') else False),rb(b)])
# ================= 4. landing side of the flat entrance wall: stair paint instead of hall wallpaper
hw=trace((450,-5170,900),(380,-5170,900))
paint=None
if hw and hw[3]:paint=hw[3].get_material(0);R['landing'].append(['west_wall',hw[0].get_actor_label(),paint.get_name() if paint else None])
dado=trace((450,-5170,740),(450,-5000,740));R['landing'].append(['dado_probe',dado[0].get_actor_label() if dado and dado[0] else None,round(dado[1].y,2) if dado else None])
zlow=680.0
if dado and dado[0] and not dado[0].get_actor_label().startswith('Hall_Wall_Stair'):
 db=bb(dado[0]);zlow=db[5];R['landing'].append(['dado_top',round(zlow,1)])
if paint:
 for nm in ('Hall_Wall_Stair_A','Hall_Wall_Stair_B','Hall_Wall_Stair_Top'):
  if nm not in by:continue
  b=bb(by[nm]);x0=max(b[0],400.3);x1=min(b[1],799.7);z0=max(b[4],zlow);z1=min(b[5],960)
  if x1-x0<1 or z1-z0<1:continue
  a=box('S12_LandingPaint_'+nm[-1:] if nm[-1]!='p' else 'S12_LandingPaint_Top',(x0,x1,b[2]-0.45,b[2]-0.15,z0,z1),paint,False,False)
  R['landing'].append([nm,rb(bb(a))])
U.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
json.dump(R,open(os.path.join(OUT,'s12_stair.json'),'w'),indent=1,ensure_ascii=False,default=str)
LOG('DONE '+json.dumps({'tex':len(R['tex']),'graf':len(R['graf']),'skipped':R['skipped'],'doors':[(d['n'],d['parts']) for d in R['doors']],'hidden':len(R['hidden']),'n400':R['n400'],'landing':R['landing'],'warn':R['warn']},ensure_ascii=False,default=str))
U.SystemLibrary.quit_editor()
