# Stage 35: remove what should not stand on the roads of the yard / district.
#   1) vegetation (shrubs, grass tufts, trees) whose base stands on a hard surface (asphalt, tiles, concrete, walkways);
#   2) the "ракушка" garage that blocked the whole right drive of the yard is moved onto the edge of the island.
# The maps are backed up by the runner before this script. A JSON report lists every removed actor (label, place, surface).
import unreal, json, re, os
OUT = 'D:/dvor2007_work/auto/s35_yard_cleanup.json'
DRY = os.environ.get('DVOR_CLEANUP_DRY', '0') == '1'
res = {'dry': DRY, 'removed': [], 'kept': [], 'moved': [], 'errors': [], 'levels': {}}
world = unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = eas.get_all_level_actors()
for a in actors:
    lv = a.get_outer().get_outer().get_name() if a.get_outer() and a.get_outer().get_outer() else '?'
    res['levels'][lv] = res['levels'].get(lv, 0) + 1

# surfaces measured in the running game (bounds centre) - a fallback when an editor trace finds nothing
dump = {}
try:
    import csv
    for r in csv.DictReader(open('D:/dvor2007_work/auto/s35_yard_dump.tsv', encoding='utf-8-sig'), delimiter='\t'):
        dump[r['label']] = (r['under_label'], r['under_mat'])
except Exception as e:
    res['errors'].append('dump %s' % e)

# shrubs / grass tufts / bushes only: a tree in a pit in the asphalt is a normal yard sight, and the yard is bare without them
VEG = re.compile(r'^(S21_DistrictShrub|S21_DistrictGrass|S22_Shrub|S22_Grass|S27_Shrub|S27_Grass|S20_DryShrub|Bush_)')
HARD = ('sphalt', 'tile', 'concrete', 'terrazzo', 'walk', 'driveway', 'panel', 'plaster', 'lane', 'pad')
SOFT = ('mud', 'grass', 'soil', 'lawn', 'sand', 'dirt')
def surface(a):
    loc = a.get_actor_location()
    hit = unreal.SystemLibrary.line_trace_single(world, loc + unreal.Vector(0, 0, 60), loc - unreal.Vector(0, 0, 300),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [a], unreal.DrawDebugTrace.NONE, True)
    if hit:
        t = hit.to_tuple()
        ha, hc = t[9], t[10]
        mat = ''
        try:
            m = hc.get_material(0) if hc else None
            mat = m.get_name() if m else ''
        except Exception:
            pass
        return (ha.get_actor_label() if ha else '-'), mat, 'trace'
    d = dump.get(a.get_actor_label())
    return (d[0], d[1], 'dump') if d else ('-', '', 'none')

traced = 0
for a in actors:
    label = a.get_actor_label()
    if not VEG.match(label): continue
    ul, um, how = surface(a)
    if how == 'trace': traced += 1
    key = (ul + ' ' + um).lower()
    hard = any(h in key for h in HARD) and not any(s in key for s in SOFT)
    loc = a.get_actor_location()
    row = {'label': label, 'x': round(loc.x), 'y': round(loc.y), 'z': round(loc.z), 'under': ul, 'mat': um, 'how': how}
    if hard:
        res['removed'].append(row)
        if not DRY: eas.destroy_actor(a)
    else:
        res['kept'].append(row)
res['traced'] = traced

# the shell garage: off the drive, onto the island edge (door still facing the drive)
for a in actors:
    try:
        if a.get_actor_label() != 'S30Y_Rakushka': continue
    except Exception:
        continue
    org, ext = a.get_actor_bounds(False)
    want = unreal.Vector(3000.0, -1764.0 - ext.y - 25.0, org.z)
    delta = want - org
    old = a.get_actor_location()
    res['moved'].append({'label': 'S30Y_Rakushka', 'from': [round(old.x), round(old.y)], 'to': [round(old.x + delta.x), round(old.y + delta.y)],
                         'bounds_centre_to': [round(want.x), round(want.y)], 'half': [round(ext.x), round(ext.y)]})
    if not DRY: a.set_actor_location(old + unreal.Vector(delta.x, delta.y, 0), False, False)

if not DRY:
    try:
        ok = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        res['saved'] = bool(ok)
    except Exception as e:
        res['errors'].append('save %s' % e)
json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('S35_YARD', {'removed': len(res['removed']), 'kept': len(res['kept']), 'moved': res['moved'], 'traced': traced, 'levels': res['levels'], 'errors': res['errors'], 'dry': DRY})
result = res
