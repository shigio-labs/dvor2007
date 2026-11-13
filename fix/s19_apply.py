"""Replay the Stage 19 scene repair inside the live Dvor2007 editor.
Save a backup of Content/Dvor2007/Maps before running. Uses existing project assets.
Run through dvor_agent_tools.DvorPyTools.run_python_file.
"""
exec(compile(open(r'D:\dvor2007_work\scripts\s18_lib.py',encoding='utf-8').read(),'s18_lib.py','exec'))
S18_OUT=r'D:\dvor2007_work\auto\s19'
os.makedirs(S18_OUT,exist_ok=True)
for stage in ['s19_repair.py','s19_layout.py','s19_materials.py','s19_fridge.py']:
    path=os.path.join(r'E:\dvor2007\fix',stage)
    exec(compile(open(path,encoding='utf-8').read(),path,'exec'))
packages={a.get_level().get_outer().get_outer().get_path_name():a.get_level().get_outer().get_outer() for a in all_actors()}
assert unreal.EditorLoadingAndSavingUtils.save_packages(list(packages.values()),False)
assert unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
print('Stage 19 saved:',list(packages))
