import unreal as U, json, os, re
OUT=os.environ['DVOR_OUT']; R={}
AR=U.AssetRegistryHelpers.get_asset_registry()
kw=re.compile(r'carpet|rug|kover|wall.?unit|stenk|cabinet|sideboard|cupboard|shelf|shelv|crystal|glass|vase|tv|telev|radiat|batter|heater|phone|telephon|linol|floor|wallpaper|book|clock|lamp|chandel|curtain|tulle|mirror|sofa|armchair|chair|table|plate|dish|cup|samovar|frame|photo|picture|poster',re.I)
for root in ['/Game/SovietFlat','/Game/SovietKitchen','/Game/SovietMisc','/Game/PostSovietWorld','/Game/Dvor2007/ThirdParty']:
    lst=[]
    for d in AR.get_assets_by_path(root,True):
        c=str(d.asset_class_path.asset_name)
        if c not in ('StaticMesh','Texture2D','Blueprint'): continue
        n=str(d.asset_name)
        if c=='StaticMesh' or (c=='Texture2D' and re.search('carpet|rug|wallpaper|linol|floor',n,re.I)):
            if kw.search(n) or c=='StaticMesh': lst.append(c[0]+':'+str(d.package_name))
    R[root]=lst
U.EditorLevelLibrary.load_level('/Game/Dvor2007/Maps/L_Dvor2007_P')
E=U.get_editor_subsystem(U.EditorActorSubsystem)
fl=[]
for a in E.get_all_level_actors():
    if a.get_level().get_outermost().get_name()!='/Game/Dvor2007/Maps/L_Flat': continue
    o,e=a.get_actor_bounds(False)
    if not (380<o.x<1200 and -5700<o.y<-4480): continue
    m=''
    c=a.get_component_by_class(U.StaticMeshComponent)
    if c and c.static_mesh: m=c.static_mesh.get_path_name().split('.')[-1]
    fl.append([a.get_actor_label(),m,[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)],a.is_hidden_ed()])
R['flat']=sorted(fl)
json.dump(R,open(os.path.join(OUT,'inv.json'),'w'),indent=0)
U.SystemLibrary.quit_editor()
