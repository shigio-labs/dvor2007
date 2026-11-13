import unreal
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
for a in EAS.get_all_level_actors():
    if isinstance(a, unreal.PlayerStart):
        unreal.log("[DvorFix] PS before %s %s" % (a.get_actor_location(), a.get_actor_rotation()))
        a.modify()
        a.set_actor_location_and_rotation(unreal.Vector(1700.0, -3100.0, 100.0), unreal.Rotator(0.0, 0.0, 75.0), False, False)
    if isinstance(a, unreal.PostProcessVolume) and a.get_actor_label() == "PPV_Global":
        unreal.log("[DvorFix] PPV min %s" % a.get_editor_property("settings").auto_exposure_min_brightness)
unreal.log("[DvorFix] save_current_level %s" % LES.save_current_level())
unreal.SystemLibrary.quit_editor()
