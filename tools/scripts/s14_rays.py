import unreal as U, json, os, math
OUT=os.environ['DVOR_OUT']; R={'log':[]}
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
W=U.EditorLevelLibrary.get_editor_world()
acts=list(E.get_all_level_actors())
car=[a for a in acts if a.get_class().get_name()=='DvorDrivableCar'][0]
bx=car.get_component_by_class(U.BoxComponent)
ext=bx.get_unscaled_box_extent()
R['ext']=[ext.x,ext.y,ext.z]
blocks=[]
for a in acts:
    lab=a.get_actor_label()
    if lab.startswith('Block_') and ('Core' in lab or lab.count('_')<=2):
        o,e=a.get_actor_bounds(False); blocks.append([lab,[round(o.x),round(o.y)],[round(e.x),round(e.y),round(e.z)]])
R['blocks']=blocks
ign=[car]
def sweep(a,b):
    hits=U.SystemLibrary.box_trace_multi(W,a,b,U.Vector(5,88,45),U.Rotator(0,math.degrees(math.atan2(b.y-a.y,b.x-a.x)),0),U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ign,U.DrawDebugTrace.NONE,True) or []
    for h in hits:
        t=h.to_tuple()
        if t[0] and not t[1]:
            return round(t[3]), (t[9].get_actor_label() if t[9] else '?')
    return None, None
rays=[]
for org in [(1500,-3700),(2500,-3700),(3500,-3000),(500,-2000),(-500,-3700),(2000,-1000)]:
    for ang in range(0,360,20):
        a=U.Vector(org[0],org[1],68); r=math.radians(ang)
        b=U.Vector(org[0]+9000*math.cos(r),org[1]+9000*math.sin(r),68)
        d,who=sweep(a,b)
        rays.append([org,ang,d,who])
R['rays']=rays
json.dump(R,open(os.path.join(OUT,'rays.json'),'w'),indent=0,ensure_ascii=False,default=str)
U.SystemLibrary.quit_editor()
