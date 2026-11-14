# Stage 37 (editor, through MCP): save all dirty levels and packages; report what is still dirty.
import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
w = ues.get_editor_world()
res = {}
try:
    ns = unreal.NavigationSystemV1.get_navigation_system(w)
    res['nav_building'] = ns.is_navigation_being_built(w)
except Exception as ex:
    res['nav_err'] = repr(ex)[:120]
res['dirty_before'] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()] + [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
res['saved_levels'] = les.save_all_dirty_levels()
res['saved_pkgs'] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
res['dirty_after'] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()] + [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
result = res
print('S37_SAVE', res)
