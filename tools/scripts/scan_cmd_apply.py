# Scan trial, without the editor window: the same as scan_mcp_instances.py + scan_mcp_apply.py, run in the editor commandlet
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\scan_cmd_apply.py -Mark SCAN_APPLY
# (14 seconds with a warm cache; it holds the module DLL for that time, so no build may run beside it).
# Environment: DVOR_SCAN_REVERT=1 takes the scans off instead; DVOR_SCAN_WALL=green puts the wallpaper as scanned (dark
# green) on the bedroom walls instead of the faded beige variant.
# The second wave: DVOR_SCAN_KEYS=Ceiling,Mud imports those new scan pictures first (only keys that are not in the project
# yet: the editor without a window cannot replace an existing picture); DVOR_SCAN_INST=MI_Scan_Mud rebuilds only those
# instances; DVOR_SCAN_SKIP=MI_Scan_Mud switches a rule off and puts the old material back where that instance stands.
import os
import unreal

unreal.EditorLoadingAndSavingUtils.load_map('/Game/Dvor2007/Maps/L_Dvor2007_P')
S = r'D:\dvor2007_work\scripts'
if os.environ.get('DVOR_SCAN_REVERT', '0') == '1':
    SCAN_REVERT = True
else:
    if os.environ.get('DVOR_SCAN_KEYS', ''):
        exec(compile(open(os.path.join(S, 'scan_mcp_import.py'), encoding='utf-8').read(), 'scan_mcp_import.py', 'exec'))
    exec(compile(open(os.path.join(S, 'scan_mcp_instances.py'), encoding='utf-8').read(), 'scan_mcp_instances.py', 'exec'))
    if os.environ.get('DVOR_SCAN_WALL', '') == 'green':
        SCAN_WALL = 'MI_Scan_WallpaperGreen'
exec(compile(open(os.path.join(S, 'scan_mcp_apply.py'), encoding='utf-8').read(), 'scan_mcp_apply.py', 'exec'))
