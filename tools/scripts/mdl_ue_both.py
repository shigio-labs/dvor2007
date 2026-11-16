# Stage 43 (editor commandlet): mdl_ue_import.py and then mdl_ue_finish.py in one start of the engine.
#   run_py.ps1 -Script mdl_ue_both.py -Mark "MDLI_|MDLF_"
import io
for f in (r'D:\dvor2007_work\scripts\mdl_ue_import.py', r'D:\dvor2007_work\scripts\mdl_ue_finish.py'):
    exec(compile(io.open(f, encoding='utf-8').read(), f, 'exec'), {'__name__': '__main__'})
