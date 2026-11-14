# Stage 37 (editor, through MCP): rebuild the navigation after the yard was re-dressed (new solid things: the annex,
# the kiosk on the lawn, the doghouse, the car parked by the kerb) and save the levels.
import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
w = ues.get_editor_world()
unreal.SystemLibrary.execute_console_command(w, 'RebuildNavigation')
ns = unreal.NavigationSystemV1.get_navigation_system(w)
res = {'nav': str(ns)}
try:
    res['building'] = ns.is_navigation_being_built(w)
except Exception as ex:
    res['building_err'] = repr(ex)[:120]
result = res
print('S37_NAV', res)
