# Scan trial (editor python through MCP): put the scan instances on the trial surfaces and remember what was there.
#   bedroom of the flat   walls -> MI_Scan_Wallpaper (or MI_Scan_WallpaperGreen when SCAN_WALL says so), floor -> MI_Scan_WoodFloor
#   stairwell             blue dado -> MI_Scan_PlasterDado, whitewash -> MI_Scan_PlasterWhite, terrazzo -> MI_Scan_FloorTiles
#   yard                  the big asphalt -> MI_Scan_Asphalt, the walk along the house -> MI_Scan_AsphaltWalk
# Every changed slot is written to scripts\scan_apply_record.json (level, actor, component, slot, old material), so
# scan_mcp_revert.py can put everything back exactly. Idempotent; saves the changed levels.
import json, os, re
import unreal

# no helper library here on purpose: the same file runs in the editor (through MCP) and in the commandlet
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def lvl_of(a):
    try:
        return a.get_outer().get_outer().get_name()
    except Exception:
        return '?'


REVERT = bool(globals().pop('SCAN_REVERT', False))
REC = r'D:\dvor2007_work\scripts\scan_apply_record.json'
SC = '/Game/Dvor2007/Scans/'
# the bedroom walls: 'MI_Scan_Wallpaper' (faded beige, the default) or 'MI_Scan_WallpaperGreen' (as scanned)
WALL = globals().pop('SCAN_WALL', None) or 'MI_Scan_Wallpaper'
BEDROOM_WALLS = ('Wall_Left_Calendar', 'Wall_Right', 'RoomWall_Back_A', 'RoomWall_Back_B', 'WinWall_Above', 'WinWall_Left', 'WinWall_Right')
BY_LABEL = {('L_Flat', w): WALL for w in BEDROOM_WALLS}
BY_LABEL[('L_Flat', 'Floor')] = 'MI_Scan_WoodFloor'


def in_bedroom(a):
    """Small wall pieces of the bedroom (the strip above the door and the like) are found by place, not by name."""
    o, e = a.get_actor_bounds(False)
    return (o.x - e.x) >= 393.0 and (o.x + e.x) <= 806.5 and (o.y - e.y) >= -4937.0 and (o.y + e.y) <= -4483.0
BY_LABEL[('L_Courtyard', 'Ground_Asphalt')] = 'MI_Scan_Asphalt'
BY_LABEL[('L_Courtyard', 'S25_ReturnWalk')] = 'MI_Scan_AsphaltWalk'
# ---------------- the second wave (2026-11-15): the kitchen and the hall of the flat, the stairwell ceilings, the soil beds
# and the island of the yard. DVOR_SCAN_SKIP=MI_Scan_Mud leaves a rule out (and puts the old material back where that
# instance already stands) - for trying a surface with and without its scan.
BY_LABEL[('L_Flat', 'K_Floor')] = 'MI_Scan_Linoleum'
BY_LABEL[('L_Flat', 'K_WinWall_R')] = 'MI_Scan_KitchenWall'
BY_LABEL[('L_Flat', 'Hall_Floor')] = 'MI_Scan_WoodFloor'
BY_LABEL[('L_Flat', 'S9_Bath_Ceiling')] = 'MI_Scan_CeilingBath'
for lb2 in ('Op_Lobby_Ceiling', 'Op_Stair_Cap'):
    BY_LABEL[('L_Courtyard', lb2)] = 'MI_Scan_CeilingStair'
for lb2 in ('S25_SoilBed0', 'S25_SoilBed1'):
    BY_LABEL[('L_Courtyard', lb2)] = 'MI_Scan_Leaves'
# the island of the yard keeps its old surface: the mud scan was tried there (2026-11-15) and lost - the old picture has
# green leaves in the mud and reads as a yard, the scan as bare grey dirt
# the undersides of the stair landings and flights: the same whitewash as the ceilings of the stairwell
BY_LABEL_RX = [('L_Courtyard', re.compile(r'^(S7_Underside_|Op_Flight[A-Za-z0-9]+_Soffit$)'), 'MI_Scan_CeilingStair')]
SKIP = set(n for n in os.environ.get('DVOR_SCAN_SKIP', '').split(',') if n)
# old material name -> instance (only in the yard level, which holds the stairwell)
BY_OLD = [(re.compile(r'^MI_Col_S7_DadoBlue$'), 'MI_Scan_PlasterDado'),
          (re.compile(r'^MI_S7_Whitewash_'), 'MI_Scan_PlasterWhite'),
          (re.compile(r'^MI_Op_terrazzo_tiles_'), 'MI_Scan_FloorTiles')]
extra = globals().pop('SCAN_EXTRA_LABELS', None)      # {(level, label): instance} from a caller, for one-off additions
if extra:
    BY_LABEL.update(extra)

record = []
if os.path.isfile(REC):
    record = json.load(open(REC, encoding='utf-8'))
known = {(r['level'], r['label'], r['comp'], r['slot']): r for r in record}
res = {'mode': 'revert' if REVERT else 'apply', 'changed': 0, 'by_instance': {}, 'errors': []}
MI = {}
# SetMaterial alone does not tell the level it has changed (found the hard way: "save all dirty levels" then saves nothing
# and the game shows the old walls), so every touched level package is remembered and saved by name.
touched = {}


def inst(name):
    if name not in MI:
        MI[name] = unreal.load_asset(SC + name)
        if MI[name] is None:
            res['errors'].append('no instance ' + name)
    return MI[name]


if REVERT:
    idx = {}
    for a in EAS.get_all_level_actors():
        idx.setdefault((lvl_of(a), a.get_actor_label()), a)
    for r in record:
        a = idx.get((r['level'], r['label']))
        if a is None:
            res['errors'].append('no actor %s/%s' % (r['level'], r['label']))
            continue
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            if c.get_name() == r['comp']:
                old = unreal.load_asset(r['old']) if r['old'] else None
                c.modify()
                c.set_material(r['slot'], old)
                touched[a.get_outermost().get_name()] = a.get_outermost()
                res['changed'] += 1
else:
    for a in EAS.get_all_level_actors():
        lv = lvl_of(a)
        if lv not in ('L_Flat', 'L_Courtyard'):
            continue
        lb = a.get_actor_label()
        by_label = BY_LABEL.get((lv, lb))
        if by_label is None:
            for lv2, rx2, nm2 in BY_LABEL_RX:
                if lv2 == lv and rx2.search(lb):
                    by_label = nm2
                    break
        for c in a.get_components_by_class(unreal.StaticMeshComponent):
            for i in range(c.get_num_materials()):
                cur = c.get_material(i)
                target = by_label
                if target is None and cur is not None:
                    key = (lv, lb, c.get_name(), i)
                    # a slot already switched keeps its rule through the recorded old material
                    old_name = os.path.basename(known[key]['old']).split('.')[0] if key in known and known[key]['old'] else cur.get_name()
                    if lv == 'L_Courtyard':
                        for rx, nm in BY_OLD:
                            if rx.search(old_name):
                                target = nm
                                break
                    elif old_name.startswith('M_S16K_WpBeige') and not lb.startswith('K_') and in_bedroom(a):
                        target = WALL
                    # the second wave: the kitchen walls
                    elif old_name.startswith('M_S16K_WpBeige') and lb.startswith('K_'):
                        target = 'MI_Scan_KitchenWall'
                if target in SKIP:
                    # a rule switched off: where its instance already stands, the recorded old material comes back
                    key = (lv, lb, c.get_name(), i)
                    if key in known and cur is not None and cur.get_name() == target:
                        old = unreal.load_asset(known[key]['old']) if known[key]['old'] else None
                        c.modify()
                        c.set_material(i, old)
                        touched[a.get_outermost().get_name()] = a.get_outermost()
                        record.remove(known.pop(key))
                        res['changed'] += 1
                        res['skipped'] = res.get('skipped', 0) + 1
                    target = None
                if target is None:
                    continue
                new = inst(target)
                if new is None:
                    continue
                key = (lv, lb, c.get_name(), i)
                if cur is not new:
                    if key not in known:
                        r = {'level': lv, 'label': lb, 'comp': c.get_name(), 'slot': i, 'old': cur.get_path_name() if cur else None, 'new': target}
                        record.append(r)
                        known[key] = r
                    else:
                        known[key]['new'] = target
                    c.modify()
                    c.set_material(i, new)
                    touched[a.get_outermost().get_name()] = a.get_outermost()
                    res['changed'] += 1
                res['by_instance'][target] = res['by_instance'].get(target, 0) + 1
    json.dump(record, open(REC, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
res['record'] = len(record)
res['packages'] = sorted(touched)
# only the levels this script touched are written (never "everything that is dirty": a scene capture made for a preview
# dirties the persistent level, and that one must stay as it is)
res['saved'] = bool(unreal.EditorLoadingAndSavingUtils.save_packages(list(touched.values()), False)) if touched else True
print('SCAN_APPLY', json.dumps(res))
result = res
