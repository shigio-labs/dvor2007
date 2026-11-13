import unreal as U, sys
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if l in ("S11_TyrePlanter_4","S11_TyrePlanter_10","S11_TyrePlanter_11","Bench_C0","Bush_16","S11_TyreSoil_4"):
        o,e=a.get_actor_bounds(False); U.log("DVOR_P %s o=%s e=%s"%(l,[round(o.x),round(o.y),round(o.z)],[round(e.x),round(e.y),round(e.z)]))
U.SystemLibrary.quit_editor()
