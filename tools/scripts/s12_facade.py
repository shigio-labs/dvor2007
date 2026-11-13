# Stage12 facades: rebuild near-block panel faces with PostSovietWorld modules (real reveals, frames, glass, balconies),
# inset cores behind rebuilt faces, room backdrops behind glass, D_West shortened with an exit gap, driveway + curb cut.
import unreal as U, json, os, re, math, random, collections
OUT=os.environ['DVOR_OUT']; R={'faces':{},'removed_old':0,'kept_old':0,'new':collections.Counter(),'cores':[],'d':{},'exit':{},'warn':[]}
def W(s): R['warn'].append(s); U.log('DVOR_S12F WARN '+s)
def LOG(s): U.log('DVOR_S12F '+s)
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem); LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
LES.set_current_level_by_name('L_Courtyard')
EAL=U.EditorAssetLibrary; MEL=U.MaterialEditingLibrary
from dvor import materials as M
AR=U.AssetRegistryHelpers.get_asset_registry()
PIDX={str(d.asset_name):str(d.package_name) for d in AR.get_assets_by_path('/Game/PostSovietWorld',True)}
def PM(n): return U.load_asset(PIDX[n])
acts=list(E.get_all_level_actors()); by={a.get_actor_label():a for a in acts}
CUBE=U.load_asset('/Engine/BasicShapes/Cube.Cube')
TAG=U.Name('DVOR_STAGE12')
def V(*p): return U.Vector(*p)
def bounds(a):
    o,e=a.get_actor_bounds(False); return [o.x-e.x,o.x+e.x,o.y-e.y,o.y+e.y,o.z-e.z,o.z+e.z]
pref=set()
for a in acts:
    m=re.match(r'^(.+?)_P_(W1|W2|BD|BL|PL|ST)_\d+_(D|L\d)$',a.get_actor_label())
    if m and not m.group(1).startswith(('Block_Far','Tower_')): pref.add(m.group(1))
LOG('near blocks %s'%sorted(pref))
cores={}
for p in pref:
    cs=[a for a in acts if a.get_actor_label().startswith(p+'_Core') and isinstance(a,U.StaticMeshActor)]
    cores[p]=cs
    LOG('cores %s: %s'%(p,[(c.get_actor_label(),[round(v) for v in bounds(c)]) for c in cs]))
DP=[p for p in pref if 'D_West' in p][0]
def plane_rects(actor):
    out=[]
    for c in actor.get_components_by_class(U.InstancedStaticMeshComponent):
        m=c.get_editor_property('static_mesh')
        if not m or m.get_name()!='Plane': continue
        for i in range(c.get_instance_count()):
            t=c.get_instance_transform(i,True); n=t.rotation.rotate_vector(V(0,0,1)); ax=t.rotation.rotate_vector(V(1,0,0))
            s=t.scale3d; loc=t.translation; nk=(round(n.x),round(n.y),round(n.z))
            if nk[2]!=0: continue
            wx=abs(s.x)*100; wy=abs(s.y)*100
            h,w=(wx,wy) if abs(ax.z)>0.9 else (wy,wx)
            u=loc.y if nk[0]!=0 else loc.x; pc=loc.x if nk[0]!=0 else loc.y
            out.append({'c':c,'i':i,'n':nk,'pc':pc,'u':u,'w':w,'z':loc.z,'h':h})
    return out
dcore=cores[DP][0]; db=bounds(dcore)
u0s=sorted(set(round(r['u']-r['w']/2) for a in acts if a.get_actor_label().startswith(DP+'_P_') for r in plane_rects(a) if r['n'][0]!=0))
CUT=min([u for u in u0s if u>=-3320] or [-3250])
R['d']['cut']=CUT; R['d']['core_old']=[round(v) for v in db]
LOG('D cut y=%s (columns %s)'%(CUT,u0s[:6]))
def set_box(a,b):
    a.modify(); a.set_actor_location(V((b[0]+b[1])/2,(b[2]+b[3])/2,(b[4]+b[5])/2),False,False)
    r=a.get_actor_rotation(); yaw=round(r.yaw)%180
    sx,sy=(b[1]-b[0])/100,(b[3]-b[2])/100
    if yaw==90: sx,sy=sy,sx
    a.set_actor_scale3d(V(sx,sy,(b[5]-b[4])/100))
dnew=[db[0],db[1],CUT,db[3],db[4],db[5]]
core_boxes={p:[(dnew if c==dcore else bounds(c)) for c in cs] for p,cs in cores.items()}
def inside_other(p,x,y,z):
    for q,bs in core_boxes.items():
        if q==p: continue
        for b in bs:
            if b[0]<x<b[1] and b[2]<y<b[3] and b[4]<z<b[5]: return True
    return False
doors=[]
for p in pref:
    a=by.get(p+'_Door')
    if a:
        for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
            for i in range(c.get_instance_count()): doors.append((p,c.get_instance_transform(i,True).translation))
LOG('entrance doors %d'%len(doors))
VAR={DP:'01'}
for p in pref:
    if 'B_North' in p: VAR[p]='01'
MESH={}
for n in ['SM_WallWindowWide01','SM_WallWindowWide02','SM_WallWindowNarrow01','SM_WallWindowNarrow02','SM_WallBalcony01','SM_WallBalcony02','SM_WallPlain01','SM_WallPlain02',
          'SM_WallPlainHalf01','SM_WallPlainHalf02','SM_WindowWide01_Glass','SM_WindowNarrow01_Glass','SM_BalconyDoorWindow01_Glass']+['SM_Balcony01_Var0%d'%i for i in range(1,8)]+['SM_Balcony02_Var0%d'%i for i in range(1,7)]:
    MESH[n]=PM(n)
THK={n:MESH[n].get_bounding_box().max.y for n in MESH if n.startswith('SM_Wall')}
SIDES=PM('MI_WallOutsidePoundedAsphalt')
fixed=set()
def flag_mats(mesh,nanite=False):
    for s in mesh.static_materials:
        mi=s.material_interface
        if not mi: continue
        base=mi.get_base_material()
        if base is None or base.get_path_name() in fixed: continue
        ch=False
        if not base.get_editor_property('used_with_instanced_static_meshes'): base.set_editor_property('used_with_instanced_static_meshes',True); ch=True
        if nanite and not base.get_editor_property('used_with_nanite'): base.set_editor_property('used_with_nanite',True); ch=True
        if ch:
            if '/Game/PostSovietWorld/' in base.get_path_name() or '/Game/Dvor2007/' in base.get_path_name():
                MEL.recompile_material(base); EAL.save_loaded_asset(base); fixed.add(base.get_path_name())
            else: W('not touching non-project material %s'%base.get_path_name())
nan_on=[]
for n,m in MESH.items():
    walls=n.startswith('SM_Wall')
    if walls:
        ns=m.get_editor_property('nanite_settings')
        if not ns.enabled:
            ns.enabled=True; m.set_editor_property('nanite_settings',ns); EAL.save_loaded_asset(m); nan_on.append(n)
    flag_mats(m,nanite=walls)
sb=SIDES.get_base_material()
if not sb.get_editor_property('used_with_nanite') or not sb.get_editor_property('used_with_instanced_static_meshes'):
    sb.set_editor_property('used_with_nanite',True); sb.set_editor_property('used_with_instanced_static_meshes',True); MEL.recompile_material(sb); EAL.save_loaded_asset(sb); fixed.add(sb.get_path_name())
R['nanite_enabled']=nan_on; R['mat_flags_fixed']=sorted(fixed)
ROOM=[M.color_mi('MI_S12_RoomDark',(0.018,0.018,0.02),0.9,wet=0),M.color_mi('MI_S12_RoomDark2',(0.035,0.03,0.026),0.9,wet=0),
      M.color_mi('MI_S12_CurtBeige',(0.32,0.26,0.17),0.9,wet=0),M.color_mi('MI_S12_CurtBrown',(0.13,0.075,0.045),0.9,wet=0),
      M.color_mi('MI_S12_Tulle',(0.36,0.36,0.34),0.9,wet=0),M.color_mi('MI_S12_CurtGreen',(0.07,0.11,0.07),0.9,wet=0),
      M.color_mi('MI_S12_CurtRed',(0.22,0.05,0.04),0.9,wet=0),M.color_mi('MI_S12_RoomLit',(0.45,0.36,0.24),0.9,wet=0,self_illum=1.5)]
RW=[24,14,14,10,14,6,6,12]
for mi in ROOM:
    b=mi.get_base_material()
    if not b.get_editor_property('used_with_instanced_static_meshes'):
        b.set_editor_property('used_with_instanced_static_meshes',True); MEL.recompile_material(b); EAL.save_loaded_asset(b); W('room master ISM usage set')
SDS=U.get_engine_subsystem(U.SubobjectDataSubsystem)
def ism(label,mesh,xf,mat=None,col=False,shadow=True,slot_over=None):
    if not xf: return None
    host=E.spawn_actor_from_class(U.Actor,V(0,0,0),U.Rotator())
    hs=SDS.k2_gather_subobject_data_for_instance(host)
    nh,fail=SDS.add_new_subobject(U.AddNewSubobjectParams(parent_handle=hs[0],new_class=U.InstancedStaticMeshComponent,blueprint_context=None))
    c=U.SubobjectDataBlueprintFunctionLibrary.get_associated_object(U.SubobjectDataBlueprintFunctionLibrary.get_data(nh))
    c.set_static_mesh(mesh)
    if mat: c.set_material(0,mat)
    if slot_over:
        for si,mt in slot_over: c.set_material(si,mt)
    c.set_collision_profile_name('BlockAll' if col else 'NoCollision'); c.set_cast_shadow(shadow)
    c.add_instances(xf,False,True)
    host.set_actor_label(label); host.set_folder_path('Stage12/Facades'); host.tags=[TAG]
    R['new'][mesh.get_name()]+=len(xf)
    return host
YAW={(0,1):0.0,(0,-1):180.0,(1,0):-90.0,(-1,0):90.0}
def xf(o,yaw,s): return U.Transform(V(*o),U.Rotator(roll=0,pitch=0,yaw=yaw),V(*s))
rng=random.Random(1207)
FLAT_X=(380.0,1200.0)
removals=collections.defaultdict(list)
build=collections.defaultdict(lambda:collections.defaultdict(list))
rebuilt_faces=collections.defaultdict(list)
colstate={}
for p in sorted(pref):
    for a in [a for a in acts if a.get_actor_label().startswith(p+'_P_')]:
        typ=a.get_actor_label()[len(p)+3:].split('_')[0]
        for r in plane_rects(a):
            n=r['n'];N=(n[0],n[1]);u0=r['u']-r['w']/2;u1=r['u']+r['w']/2;z0=r['z']-r['h']/2
            px,py=(r['pc'],r['u']) if n[0]!=0 else (r['u'],r['pc'])
            if p==DP and n[0]!=0 and r['u']<CUT: removals[r['c']].append(r['i']); continue
            if p==DP and n==(0,-1,0): removals[r['c']].append(r['i']); continue
            if 'A_West' in p and n[1]!=0 and u1>FLAT_X[0] and u0<FLAT_X[1]: R['kept_old']+=1; continue
            if z0<330 and any(q==p and abs((d.x-px) if n[0]!=0 else (d.y-py))<160 and abs((d.y if n[0]!=0 else d.x)-r['u'])<r['w']/2+70 for q,d in doors):
                R['kept_old']+=1; continue
            if inside_other(p,px+n[0]*10,py+n[1]*10,r['z']): removals[r['c']].append(r['i']); continue
            removals[r['c']].append(r['i'])
            rebuilt_faces[p].append((n,r['pc'],u0,u1,z0,z0+r['h']))
            v=VAR.get(p,'02'); yaw=YAW[N]; sx=r['w']/300.0
            def wall(name,sz):
                th=THK[name]; o=(px-N[0]*th,py-N[1]*th,z0); build[p][name].append(xf(o,yaw,(sx,1,sz))); return o
            if typ=='PL':
                wall('SM_WallPlainHalf'+v,r['h']/140.0)
            elif typ=='BL':
                wall('SM_WallPlain'+v,r['h']/280.0)
            else:
                sz=r['h']/280.0
                if typ=='BD' and z0>=380: wn='SM_WallBalcony'+v; ins='SM_BalconyDoorWindow01_Glass'; bw,bz0,bz1=180,0,240
                elif typ=='ST': wn='SM_WallWindowNarrow'+v; ins='SM_WindowNarrow01_Glass'; bw,bz0,bz1=140,100,240
                else: wn='SM_WallWindowWide'+v; ins='SM_WindowWide01_Glass'; bw,bz0,bz1=180,100,240
                o=wall(wn,sz); th=THK[wn]
                zi=0 if ins.startswith('SM_Balcony') else 100*sz
                dt=th-32.0
                build[p][ins].append(xf((o[0]+N[0]*dt,o[1]+N[1]*dt,z0+zi),yaw,(sx,1,sz)))
                k=rng.choices(range(len(ROOM)),RW)[0]
                cz=z0+(bz0+bz1)/2*sz
                build[p]['ROOM%d'%k].append(xf((o[0]-N[0]*5,o[1]-N[1]*5,cz),yaw,(bw*sx/100,0.01,(bz1-bz0)*sz/100)))
                if typ=='BD' and z0>=380:
                    ck=(p,n,round(r['u']))
                    if ck not in colstate: colstate[ck]=rng.random()
                    glazed = rng.random() < (0.25+0.5*colstate[ck])
                    bn=('SM_Balcony02_Var0%d'%rng.randint(1,6)) if glazed else ('SM_Balcony01_Var0%d'%rng.randint(2,7))
                    build[p][bn].append(xf((px,py,z0),yaw,(sx,1,1)))
dx0,dx1=dnew[0],dnew[1]; ncol=max(1,round((dx1-dx0)/300.0)); cw=(dx1-dx0)/ncol
for i in range(ncol):
    uc=dx0+cw*(i+0.5)
    build[DP]['SM_WallPlainHalf01'].append(xf((uc,CUT-3+THK['SM_WallPlainHalf01'],0),180.0,(cw/300,1,120/140.0)))
    for f in range(9):
        build[DP]['SM_WallPlain01'].append(xf((uc,CUT-3+THK['SM_WallPlain01'],120+280*f),180.0,(cw/300,1,1)))
rebuilt_faces[DP].append(((0,-1,0),CUT-3,dx0,dx1,0,2640))
for c,idx in removals.items():
    idx=sorted(set(idx),reverse=True); c.modify()
    for i in idx: c.remove_instance(i)
    R['removed_old']+=len(idx)
BALK=('_BalClad','_BalFrame','_BalGlass','_BalMull','_BalParapet','_BalRail','_BalRoof','_BalSlab','_Laundry')
nb=0; nd=0
for p in pref:
    for a in [a for a in acts if a.get_actor_label().startswith(p+'_') and '_P_' not in a.get_actor_label()]:
        isb=any(a.get_actor_label().startswith(p+k) for k in BALK)
        for c in a.get_components_by_class(U.InstancedStaticMeshComponent):
            rm=[]
            for i in range(c.get_instance_count()):
                t=c.get_instance_transform(i,True).translation
                if p==DP and t.y<CUT-2: rm.append(i); continue
                if not isb: continue
                for (n,pc,u0,u1,z0,z1) in rebuilt_faces[p]:
                    d=((t.x-pc)*n[0] if n[0]!=0 else (t.y-pc)*n[1])
                    u=t.y if n[0]!=0 else t.x
                    if -60<d<260 and u0-5<=u<=u1+5 and z0-150<=t.z<=z1+150: rm.append(i); break
            if rm:
                c.modify()
                for i in sorted(set(rm),reverse=True): c.remove_instance(i)
                if isb: nb+=len(rm)
                else: nd+=len(rm)
R['old_balcony_items_removed']=nb; R['d']['items_beyond_cut_removed']=nd
for p,d in build.items():
    for k,xfs in d.items():
        if k.startswith('ROOM'):
            ism('S12_%s_%s'%(p,k),CUBE,xfs,ROOM[int(k[4:])],False,False)
        else:
            m=MESH[k]; wall=k.startswith('SM_Wall')
            so=None
            if wall and k.endswith('01'):
                so=[(i,SIDES) for i,s in enumerate(m.static_materials) if str(s.material_slot_name)=='PanelSides']
            ism('S12_%s_%s'%(p,k),m,xfs,None,wall or k.startswith('SM_Balcony'),True,so)
    R['faces'][p]=len(rebuilt_faces[p])
INS=40.0
for p,cs in cores.items():
    for c in cs:
        b=dnew[:] if c==dcore else bounds(c); ob=b[:]
        sides=[]
        for (n,pc,u0,u1,z0,z1) in rebuilt_faces[p]:
            if n==(1,0,0) and abs(pc-b[1])<8 and u1>b[2]+20 and u0<b[3]-20: sides.append('x1')
            if n==(-1,0,0) and abs(pc-b[0])<8 and u1>b[2]+20 and u0<b[3]-20: sides.append('x0')
            if n==(0,1,0) and abs(pc-b[3])<8 and u1>b[0]+20 and u0<b[1]-20: sides.append('y1')
            if n==(0,-1,0) and abs(pc-b[2])<8 and u1>b[0]+20 and u0<b[1]-20: sides.append('y0')
        sides=sorted(set(sides))
        if c==dcore: set_box(c,dnew)
        if not sides: R['cores'].append((c.get_actor_label(),'unchanged' if c!=dcore else 'shortened')); continue
        if 'x1' in sides: b[1]-=INS
        if 'x0' in sides: b[0]+=INS
        if 'y1' in sides: b[3]-=INS
        if 'y0' in sides: b[2]+=INS
        top=ob[5]
        if top>2650:
            att=E.spawn_actor_from_object(CUBE,V(0,0,0)); att.set_actor_label(c.get_actor_label()+'_S12Attic'); att.set_folder_path('Stage12/Facades'); att.tags=[TAG]
            att.get_component_by_class(U.StaticMeshComponent).set_material(0,c.get_component_by_class(U.StaticMeshComponent).get_material(0))
            set_box(att,[ob[0],ob[1],ob[2],ob[3],2640,top]); b[5]=2640
        set_box(c,b); R['cores'].append((c.get_actor_label(),sides,[round(v) for v in b]))
for a in [a for a in acts if a.get_actor_label().startswith(DP+'_') and isinstance(a,U.StaticMeshActor) and a!=dcore]:
    b=bounds(a)
    if b[3]<=CUT+1: R['d'].setdefault('deleted',[]).append(a.get_actor_label()); E.destroy_actor(a); continue
    if b[2]<CUT-1:
        over=max(0.0,min(15.0,db[2]-b[2])); nb_=b[:]; nb_[2]=CUT-over
        if a.get_component_by_class(U.StaticMeshComponent).get_editor_property('static_mesh')==CUBE: set_box(a,nb_); R['d'].setdefault('clipped',[]).append(a.get_actor_label())
        else: W('non-cube D actor crosses cut %s'%a.get_actor_label())
for a in list(E.get_all_level_actors()):
    l=a.get_actor_label()
    if l.startswith(('S11_Vent_D','S10_Vent_D','S9_Vent_D')):
        b=bounds(a)
        if b[2]<CUT and b[3]>db[2]-80 and b[0]>db[0]-80 and b[1]<db[1]+80: R['d'].setdefault('deleted',[]).append(l); E.destroy_actor(a)
def mv(l,loc,rot=None):
    a=by.get(l)
    if not a: W('missing '+l); return
    a.modify(); a.set_actor_location(V(*loc),False,False)
    if rot is not None: a.set_actor_rotation(U.Rotator(yaw=rot),False)
    R['exit'].setdefault('moved',[]).append(l)
mv('StreetLight_00',(-2330,CUT+150,by['StreetLight_00'].get_actor_location().z),180)
for l,ax in (('Curb_Island_S1','x'),('Curb_Island_W','y')):
    a=by.get(l)
    if not a: continue
    b=bounds(a)
    if ax=='x' and b[0]<db[1]: set_box(a,[db[1]+2,b[1],b[2],b[3],b[4],b[5]]); R['exit'].setdefault('trimmed',[]).append(l)
    if ax=='y' and b[2]<CUT: set_box(a,[b[0],b[1],CUT+10,b[3],b[4],b[5]]); R['exit'].setdefault('trimmed',[]).append(l)
GY0,GY1=-4100.0,CUT-60.0
def split_y(l):
    a=by.get(l)
    if not a: W('missing '+l); return
    b=bounds(a); mat=a.get_component_by_class(U.StaticMeshComponent).get_material(0)
    n2=E.spawn_actor_from_object(CUBE,V(0,0,0)); n2.set_actor_label(l+'_S12North'); n2.set_folder_path('Stage12/Exit'); n2.tags=[TAG]
    n2.get_component_by_class(U.StaticMeshComponent).set_material(0,mat)
    set_box(n2,[b[0],b[1],GY1,b[3],b[4],b[5]]); set_box(a,[b[0],b[1],b[2],GY0,b[4],b[5]])
    R['exit'].setdefault('cut',[]).append(l)
split_y('Curb_Street_E'); split_y('Sidewalk_E')
asp=by['Street_Asphalt'].get_component_by_class(U.StaticMeshComponent).get_material(0)
dm=M.mi('S12_DrivewayAsphalt','surface')
try:
    for tv in asp.texture_parameter_values: MEL.set_material_instance_texture_parameter_value(dm,tv.parameter_info.name,tv.parameter_value)
    for sv in asp.scalar_parameter_values: MEL.set_material_instance_scalar_parameter_value(dm,sv.parameter_info.name,sv.parameter_value)
    for vv in asp.vector_parameter_values:
        if str(vv.parameter_info.name)!='Tiling': MEL.set_material_instance_vector_parameter_value(dm,vv.parameter_info.name,vv.parameter_value)
    MEL.set_material_instance_vector_parameter_value(dm,'Tiling',U.LinearColor((-2447+6800)/250.0,(GY1-GY0)/250.0,0,0)); EAL.save_loaded_asset(dm)
except Exception as e: W('driveway MI %s'%e)
dw=E.spawn_actor_from_object(CUBE,V(0,0,0)); dw.set_actor_label('S12_Exit_Driveway'); dw.set_folder_path('Stage12/Exit'); dw.tags=[TAG]
c=dw.get_component_by_class(U.StaticMeshComponent); c.set_material(0,dm); c.set_collision_profile_name('BlockAll')
set_box(dw,[-6800,db[1]+30,GY0,GY1,-1.5,0.6])
R['exit']['driveway']=[-6800,round(db[1]+30),GY0,GY1]
W_=U.EditorLevelLibrary.get_editor_world(); blocked=[]
for y in range(int(GY0)+100,int(GY1)-50,100):
    h=U.SystemLibrary.line_trace_single(W_,V(-2300,y,60),V(-6700,y,60),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],U.DrawDebugTrace.NONE,True)
    if h:
        t=h.to_tuple(); act=next((v for v in t if isinstance(v,U.Actor)),None); vs=[v for v in t if isinstance(v,U.Vector)]
        blocked.append((y,act.get_actor_label() if act else None,round(vs[0].x) if vs else None))
R['exit']['trace_hits']=blocked
LOG('gap traces %s'%blocked)
ne=0
for d in AR.get_assets_by_path('/Game/Dvor2007/Materials/Instances',False):
    if str(d.asset_name).startswith('MI_Panel_'):
        mi=U.load_asset(str(d.package_name)); MEL.set_material_instance_scalar_parameter_value(mi,'EmissiveMask',0.0); MEL.update_material_instance(mi); EAL.save_loaded_asset(mi); ne+=1
R['panel_mi_emissive_off']=ne
lvl=dcore.get_level().get_outermost()
ok=U.EditorLoadingAndSavingUtils.save_packages([lvl],False)
R['saved']=ok; R['new']=dict(R['new'])
json.dump(R,open(os.path.join(OUT,'s12_facade.json'),'w'),indent=1,default=str)
LOG('SAVED %s removed_old=%d kept_old=%d faces=%s new=%s cores=%s d=%s exit=%s warn=%s'%(ok,R['removed_old'],R['kept_old'],R['faces'],R['new'],R['cores'],R['d'],R['exit'],R['warn']))
