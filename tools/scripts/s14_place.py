import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={'log':[]}
def L(*a): R['log'].append(' '.join(str(x) for x in a))
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
LES=U.get_editor_subsystem(U.LevelEditorSubsystem)
W=U.EditorLevelLibrary.get_editor_world()
def lvlname(a):
    try: return a.get_outer().get_outer().get_name()
    except: return '?'
acts=list(E.get_all_level_actors())
old=[a for a in acts if a.get_actor_label().startswith('Car_Parked_05') and lvlname(a)=='L_Courtyard']
exist=[a for a in acts if a.get_class().get_name()=='DvorDrivableCar']
L('old parts',len(old),'existing drivable',len(exist))
LES.set_current_level_by_name('L_Courtyard')
for a in exist: E.destroy_actor(a)
for a in old: E.destroy_actor(a)
car=E.spawn_actor_from_class(U.DvorDrivableCar, U.Vector(2500,-3420,80), U.Rotator(0,0,0))
car.set_actor_label('S14_DrivableCar_VAZ')
L('spawned in', lvlname(car))
o,e=car.get_actor_bounds(False)
L('bounds', o, e)
p=car.get_actor_location(); minz=o.z-e.z
car.set_actor_location(U.Vector(p.x,p.y,p.z-minz+1), False, False)
L('final loc', car.get_actor_location())
# corridor check (box sweeps, car-sized) along road + east exit gap
route=[(2500,-3420),(3450,-3420),(3550,-3100),(3905,-3100),(4400,-3100),(4900,-3100)]
ign=[car]
res=[]
for i in range(len(route)-1):
    a=U.Vector(route[i][0],route[i][1],70); b=U.Vector(route[i+1][0],route[i+1][1],70)
    hits=U.SystemLibrary.box_trace_multi(W,a,b,U.Vector(5,88,50),U.Rotator(0,0,0) if True else None,U.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ign,U.DrawDebugTrace.NONE,True)
    hl=[]
    for h in (hits or []):
        t=h.to_tuple()
        # tuple layout: blocking, initial_overlap, time, distance, location, impact_point, normal, impact_normal, phys_mat, hit_actor, hit_component, ...
        act=t[9]
        hl.append([act.get_actor_label() if act else '?', round(t[3]), bool(t[0]), bool(t[1])])
    res.append({'seg':[route[i],route[i+1]],'hits':hl})
R['corridor']=res
LES.save_current_level()
json.dump(R,open(os.path.join(OUT,'place.json'),'w'),indent=1,ensure_ascii=False,default=str)
U.SystemLibrary.quit_editor()

