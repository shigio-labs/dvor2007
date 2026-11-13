"""Stage 20 helpers: execute inside the live Unreal editor."""
exec(compile(open(r'D:\dvor2007_work\scripts\s18_lib.py',encoding='utf-8').read(),'s18_lib.py','exec'))
import ast, random
S18_OUT=r'D:\dvor2007_work\auto\s20'
os.makedirs(S18_OUT,exist_ok=True)
LOG20=[]
def note(s): LOG20.append(s);print(s)
for path in [r'E:\dvor2007\fix\s19_layout.py']:
    tree=ast.parse(open(path,encoding='utf-8').read())
    defs=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[])
    exec(compile(defs,path,'exec'))
def show20(a):
    a.set_actor_hidden_in_game(False);a.set_is_temporarily_hidden_in_editor(False)
    for c in a.get_components_by_class(unreal.StaticMeshComponent):c.set_visibility(True);c.set_hidden_in_game(False)
def hide20(a,reason='obsolete'):
    archive19(a,reason);a.set_folder_path('Archive/S20')
def mesh20(name,path,loc,rot=None,scale=None,mat=None,collision=False,level='L_Courtyard'):
    a=one(name)
    if not a:
        LES.set_current_level_by_name(level)
        a=EAS.spawn_actor_from_class(unreal.StaticMeshActor,V(*loc),rot or R(0,0));a.set_actor_label(name)
    a.set_actor_location(V(*loc),False,False)
    a.set_actor_rotation(rot or R(0,0),False)
    a.set_actor_scale3d(V(*(scale or (1,1,1))))
    c=smc(a);c.set_static_mesh(EAL.load_asset(path));c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collision else unreal.CollisionEnabled.NO_COLLISION)
    if mat:c.set_material(0,EAL.load_asset(mat) if isinstance(mat,str) else mat)
    show20(a);a.set_folder_path('S20/'+level)
    return a
def save20():
    pk={a.get_level().get_outer().get_outer().get_path_name():a.get_level().get_outer().get_outer() for a in all_actors()}
    assert unreal.EditorLoadingAndSavingUtils.save_packages(list(pk.values()),False)
    assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    open(S18_OUT+'/changes.json','w',encoding='utf-8').write(json.dumps(LOG20,ensure_ascii=False,indent=2))
MEL=unreal.MaterialEditingLibrary
