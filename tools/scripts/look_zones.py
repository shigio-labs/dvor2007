# Realism trial (read-only): the exposure zones of the level (the boxes that mark rooms: flat, stairwell, shop ...).
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\look_zones.py -Mark LOOKZ_
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
ed = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
n = 0
for a in ed.get_all_level_actors():
    if a.get_class().get_name() != 'DvorExposureZone':
        continue
    n += 1
    loc, rot, sc = a.get_actor_location(), a.get_actor_rotation(), a.get_actor_scale3d()
    ext = a.get_editor_property('extent')
    vals = []
    for k in ('exposure_bias', 'ev_min', 'ev_max', 'bloom_intensity', 'priority', 'blend_radius'):
        try:
            vals.append('%s=%s' % (k, a.get_editor_property(k)))
        except Exception:
            pass
    lvl = a.get_outer().get_outer().get_name() if a.get_outer() and a.get_outer().get_outer() else '?'
    unreal.log('LOOKZ_ %s level=%s loc=%.0f,%.0f,%.0f yaw=%.0f scale=%.2f,%.2f,%.2f extent=%.0f,%.0f,%.0f %s' % (
        a.get_actor_label(), lvl, loc.x, loc.y, loc.z, rot.yaw, sc.x, sc.y, sc.z, ext.x, ext.y, ext.z, ' '.join(vals)))
unreal.log('LOOKZ_ zones=%d' % n)
