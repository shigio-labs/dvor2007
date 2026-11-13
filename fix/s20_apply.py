"""Replay Stage 20 in the existing fully loaded Stage 19 editor scene.
Requires the restored PostSovietWorld SM_TreeMapleDead and its bark dependencies.
Close standalone -game before running, since it can lock map files on Windows.
"""
from pathlib import Path
root20=Path(r'E:\dvor2007\fix')
for filename20 in ['s20_common.py','s20_interior.py','s20_yard.py','s20_materials.py','s20_autumn.py','s20_details.py','s20_refine.py','s20_finish.py','s20_niva.py','s20_last_details.py','s20_sampler_fix.py','s20_audit.py']:
    exec(compile((root20/filename20).read_text(encoding='utf-8'),str(root20/filename20),'exec'))
