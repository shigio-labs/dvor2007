"""Run in the existing L_Dvor2007_P editor world, with its streamed levels loaded."""
from pathlib import Path
for name in ('s25_layout.py','s25_dress.py','s25_polish.py','s25_vsm.py'):
    script=Path('E:/dvor2007/fix')/name
    exec(compile(script.read_text(encoding='utf-8-sig'),str(script),'exec'),{'APPLY':True})
