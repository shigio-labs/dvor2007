# -*- coding: utf-8 -*-
"""Single entry point for UnrealEditor-Cmd.exe -ExecutePythonScript="<Project>/Content/Python/dvor_run.py".
Environment variables (set by Scripts/run_all.ps1):
  DVOR_STEPS   comma list: setup,import,flat,courtyard,shop,persistent,render   (default: setup,import,flat,courtyard,shop,persistent)
  DVOR_SHOTS   optional comma list of camera names for 'render'
  DVOR_PCG     1 = PCG leaf scatter instead of ISM fallback
  DVOR_QUIT    1 = quit the editor after rendering (default)
Exit status: errors are printed with prefix [Dvor2007]; run_all.ps1 greps the log for 'Error' lines."""
import os, sys, traceback
import unreal

def main():
    steps = [s.strip() for s in os.environ.get("DVOR_STEPS", "setup,import,flat,courtyard,shop,persistent").split(",") if s.strip()]
    import dvor.build_all as BA
    try:
        build_steps = [s for s in steps if s != "render"]
        if build_steps:
            BA.run(build_steps)
        if "render" in steps:
            from dvor import core as K, config as C, render_shots
            K.open_or_create_level(C.MAP_PERSISTENT)
            render_shots.start()      # keeps the editor alive, quits itself when done
        unreal.log("[Dvor2007] dvor_run finished steps: %s" % ",".join(steps))
        if "render" not in steps and os.environ.get("DVOR_QUIT", "1") == "1":
            unreal.SystemLibrary.quit_editor()
    except Exception:
        unreal.log_error("[Dvor2007] FAILED:\n" + traceback.format_exc())
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        if os.environ.get("DVOR_QUIT", "1") == "1":
            unreal.SystemLibrary.quit_editor()

main()
