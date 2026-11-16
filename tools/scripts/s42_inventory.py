# Stage 42 (the yard outbreak), read-only: what the project already has to stage chaos with.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s42_inventory.py -Mark S42I_
# -> D:\dvor2007_work\auto\s42_inventory.json and a short summary in the log:
#    people (skeletal meshes that are not furries, with their animations), cars (static meshes and where they stand in the
#    yard), effects (Niagara / particle systems), sounds, the actors of the yard that carry story tags.
import json
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
AR = unreal.AssetRegistryHelpers.get_asset_registry()
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = {'skeletal': [], 'anims': {}, 'niagara': [], 'particles': [], 'sounds': [], 'car_meshes': [], 'cars_in_yard': [], 'tagged': {}, 'people_in_level': [], 'blueprints': []}


def log(s):
    unreal.log('S42I_ ' + s)


for d in AR.get_assets_by_path('/Game', recursive=True):
    cls = str(d.asset_class_path.asset_name)
    name = str(d.asset_name)
    pkg = str(d.package_name)
    low = name.lower()
    if cls == 'SkeletalMesh':
        out['skeletal'].append(pkg)
    elif cls == 'AnimSequence':
        folder = pkg.rsplit('/', 1)[0]
        out['anims'].setdefault(folder, []).append(name)
    elif cls == 'NiagaraSystem':
        out['niagara'].append(pkg)
    elif cls == 'ParticleSystem':
        out['particles'].append(pkg)
    elif cls in ('SoundWave', 'SoundCue'):
        out['sounds'].append(pkg)
    elif cls == 'StaticMesh' and any(k in low for k in ('car', 'vaz', 'lada', 'gaz', 'uaz', 'luaz', 'van', 'truck', 'bus', 'moskvich', 'zhig', 'volga', 'matiz', 'auto', 'vehicle', 'wheel')):
        out['car_meshes'].append(pkg)
    elif cls == 'Blueprint':
        out['blueprints'].append(pkg)

people_words = ('human', 'man', 'woman', 'babushka', 'granny', 'grand', 'ped', 'civil', 'sasha', 'hero', 'serega', 'gopnik', 'neighbor', 'neighbour', 'manny', 'quinn', 'mannequin', 'npc', 'person', 'guy', 'girl')
for a in EAS.get_all_level_actors():
    cls = a.get_class().get_name()
    tags = [str(t) for t in a.tags]
    l = a.get_actor_location()
    for t in tags:
        out['tagged'].setdefault(t.split('=')[0], 0)
        out['tagged'][t.split('=')[0]] += 1
    comps = a.get_components_by_class(unreal.SkeletalMeshComponent)
    for c in comps:
        try:
            sk = c.get_skeletal_mesh_asset()
        except Exception:
            sk = None
        if sk is None:
            continue
        n = sk.get_name().lower()
        if any(k in n for k in ('fox', 'hare', 'hyena', 'raccoon', 'cat', 'skunk', 'bear', 'dog', 'crow', 'arm', 'hand')) and 'human' not in n:
            continue
        out['people_in_level'].append({'label': a.get_actor_label(), 'class': cls, 'mesh': sk.get_path_name().split('.')[0], 'loc': [round(l.x), round(l.y), round(l.z)], 'tags': tags[:6]})
    if cls == 'StaticMeshActor':
        c = a.static_mesh_component
        sm = c.static_mesh if c else None
        if sm is not None:
            n = sm.get_name().lower()
            lab = a.get_actor_label().lower()
            if any(k in n or k in lab for k in ('car', 'vaz', 'lada', 'gaz', 'volga', 'moskvich', 'zhig', 'van', 'truck')) and -6500 < l.x < 4500 and -6500 < l.y < 500:
                _o, _e = a.get_actor_bounds(False)
                out['cars_in_yard'].append({'label': a.get_actor_label(), 'mesh': sm.get_path_name().split('.')[0], 'loc': [round(l.x), round(l.y), round(l.z)],
                                            'yaw': round(a.get_actor_rotation().yaw), 'ext': [round(_e.x), round(_e.y), round(_e.z)],
                                            'mats': [m.get_name() for m in c.get_materials() if m][:4]})
    elif cls in ('DvorPedestrian', 'DvorTrafficCar', 'DvorDrivableCar') or cls.startswith('BP_'):
        out.setdefault('special', []).append({'label': a.get_actor_label(), 'class': cls, 'loc': [round(l.x), round(l.y), round(l.z)], 'tags': tags[:8]})

json.dump(out, open(r'D:\dvor2007_work\auto\s42_inventory.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
log('skeletal meshes %d: %s' % (len(out['skeletal']), ', '.join(p.rsplit('/', 1)[-1] for p in out['skeletal'])))
log('niagara %d: %s' % (len(out['niagara']), ', '.join(p.rsplit('/', 1)[-1] for p in out['niagara'])))
log('particle systems %d: %s' % (len(out['particles']), ', '.join(p.rsplit('/', 1)[-1] for p in out['particles'][:30])))
log('sounds %d' % len(out['sounds']))
log('car meshes %d: %s' % (len(out['car_meshes']), ', '.join(p.rsplit('/', 1)[-1] for p in out['car_meshes'][:60])))
log('cars in yard %d' % len(out['cars_in_yard']))
log('people in level %d: %s' % (len(out['people_in_level']), ', '.join('%s(%s)' % (p['label'], p['mesh'].rsplit('/', 1)[-1]) for p in out['people_in_level'][:40])))
log('tags: ' + ', '.join('%s x%d' % kv for kv in sorted(out['tagged'].items(), key=lambda kv: -kv[1])[:60]))
log('blueprints %d: %s' % (len(out['blueprints']), ', '.join(p.rsplit('/', 1)[-1] for p in out['blueprints'][:60])))
log('anim folders: ' + '; '.join('%s x%d' % (k.replace('/Game/Dvor2007/', ''), len(v)) for k, v in sorted(out['anims'].items())[:80]))
