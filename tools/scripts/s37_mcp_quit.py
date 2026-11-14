# Stage 37 (editor, through MCP): save everything and close the editor (the game module cannot be rebuilt while it runs).
import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.save_all_dirty_levels()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
result = 'quitting'
print('S37_QUIT')
unreal.SystemLibrary.quit_editor()
