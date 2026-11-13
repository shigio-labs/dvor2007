# Stage 7 fix-up: make decorative Stage-7 meshes really non-colliding (profile NoCollision is what gets saved).
import unreal, json, os, re
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
KEEP = re.compile(r"^(K_Floor|K_Ceiling|K_Wall_E|K_Wall_CorrBack|K_WinWall_.*|K_Partition_.*|Hall_Wall_L_.*|KWin_Blocker|PH_.*_Body|PH_SinkUnit_Top|PH_WorkCab_Top|K_Chair_A|COL_.*)$")
r = {"nocol": 0, "kept": []}
for a in EAS.get_all_level_actors():
    tags = [str(t) for t in a.tags]
    if not any(t in ("DVOR_STAGE7", "DVOR_STAGE7S", "DVOR_STAGE7A") for t in tags): continue
    lab = a.get_actor_label()
    if KEEP.match(lab) and "DVOR_STAGE7S" not in tags: r["kept"].append(lab); continue
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        a.modify(); c.set_collision_profile_name("NoCollision"); c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); r["nocol"] += 1
r["saved"] = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(r, open(os.path.join(OUT, "fix.json"), "w"), indent=1)
unreal.SystemLibrary.quit_editor()
