import unreal as U, os, sys, re
sys.path.append(r"D:\dvor2007_work\scripts")
import s8_lib as S
S.LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P"); W=U.EditorLevelLibrary.get_editor_world()
ign=[a for a in S.EAS.get_all_level_actors() if not re.match(r"(Block_|S9_Block_)",a.get_actor_label())]
def tr(s,e):
    h=U.SystemLibrary.line_trace_single(W,U.Vector(*s),U.Vector(*e),U.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ign,U.DrawDebugTrace.NONE,True)
    t=h.to_tuple() if h else None
    if not t or not t[0]: return "none"
    return "%s %s n=%s"%(t[9].get_actor_label(),[round(t[5].x),round(t[5].y),round(t[5].z)],[round(t[7].x,2),round(t[7].y,2)])
for s,e in [((-2200,-1000,155),(-4700,-1000,155)),((-2200,-1000,40),(-4700,-1000,40)),((-2200,-3000,155),(-4700,-3000,155)),((3000,-1000,155),(5500,-1000,155)),((3000,-1000,40),(5500,-1000,40)),((3000,-3000,155),(5500,-3000,155)),((0,-1500,155),(0,1000,155)),((-2000,-1500,155),(-2000,1000,155)),((4150,-1300,300),(4150,-1300,-100))]:
    U.log("DVOR_TR %s -> %s"%(s,tr(s,e)))
for a in S.EAS.get_all_level_actors():
    l=a.get_actor_label()
    if re.match(r"(Block_B_North|S9_Block_D_West)_(Canopy|Entr|Door|P_W1_0_D|Core0)",l):
        o=a.get_actor_location(); U.log("DVOR_ACT %s loc=%s"%(l,[round(o.x),round(o.y),round(o.z)]))
U.SystemLibrary.quit_editor()
