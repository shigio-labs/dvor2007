import unreal as U, json, os
OUT=os.environ['DVOR_OUT']; R={}
U.EditorLevelLibrary.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
E=U.get_editor_subsystem(U.EditorActorSubsystem)
acts=list(E.get_all_level_actors())
def lvl(a):
    try: return a.get_outer().get_outer().get_name()
    except: return '?'
cars=[]; near=[]
for a in acts:
    lab=a.get_actor_label(); cls=a.get_class().get_name()
    p=a.get_actor_location()
    if 'Car_Parked' in lab or cls in ('DvorTrafficCar','DvorDrivableCar','DvorPedestrian'):
        d={'label':lab,'cls':cls,'lvl':lvl(a),'loc':[round(p.x),round(p.y),round(p.z)],'yaw':round(a.get_actor_rotation().yaw,1)}
        if cls=='DvorTrafficCar': d['path']=[[round(v.x),round(v.y),round(v.z)] for v in a.get_editor_property('path_points')]
        if cls=='DvorPedestrian': d['path']=[[round(v.x),round(v.y)] for v in a.get_editor_property('patrol_points')]
        cars.append(d)
    if abs(p.x-2500)<1500 and abs(p.y+3420)<1500 and cls!='DvorPedestrian':
        o,e=a.get_actor_bounds(False)
        near.append([lab,cls,lvl(a),[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],round(a.get_actor_rotation().yaw,1)])
R['cars']=cars; R['near']=near
json.dump(R,open(os.path.join(OUT,'probe.json'),'w'),indent=0,ensure_ascii=False)
U.SystemLibrary.quit_editor()
