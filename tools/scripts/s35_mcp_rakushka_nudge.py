# Stage 35: the shell garage moved onto the island edge landed on Bench_B1 - shift it 260 cm toward the LuAZ (free spot).
import unreal
world = unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {}
for a in eas.get_all_level_actors():
    if a.get_actor_label() == 'S30Y_Rakushka':
        old = a.get_actor_location()
        org, ext = a.get_actor_bounds(False)
        dx = 2740.0 - org.x
        a.set_actor_location(old + unreal.Vector(dx, 0, 0), False, False)
        org2, _ = a.get_actor_bounds(False)
        res = {'from': [round(org.x), round(org.y)], 'to': [round(org2.x), round(org2.y)], 'half': [round(ext.x), round(ext.y)]}
res['saved'] = bool(unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
print('S35_RAKUSHKA', res)
