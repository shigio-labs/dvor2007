# -*- coding: utf-8 -*-
"""Render control shots from the CAM_* CineCameras.
Run in the FULL editor (GPU) - not in -run=pythonscript (commandlets have no renderer):
  UnrealEditor-Cmd.exe Dvor2007.uproject -ExecutePythonScript="<proj>/Content/Python/dvor_run.py"  (DVOR_STEP=render)
Mechanics: slate post-tick state machine -> pilot camera -> wait N ticks (Lumen/TSR/VSM settle,
texture streaming) -> AutomationLibrary.take_high_res_screenshot -> next. Quits when done if DVOR_QUIT=1.
Fallback (DVOR_RENDER_METHOD=capture): SceneCapture2D -> render target -> PNG (no TSR, lower quality)."""
import json, os, time
import unreal
from . import config as C
from . import core as K
from . import build_lighting as BL

_state = {}

def _out_dir():
    d = os.environ.get("DVOR_SHOT_DIR") or os.path.join(K.project_dir(), "Saved", "Dvor2007Shots")
    os.makedirs(d, exist_ok=True)
    return d

def _find_cam(name):
    for a in K.actor_sub().get_all_level_actors():
        if a.get_actor_label() == name and isinstance(a, unreal.CameraActor):
            return a
    return None

def _capture_fallback(cam, path, w, h):
    world = K.editor_world()
    rt = unreal.RenderingLibrary.create_render_target2d(world, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8_SRGB)
    cap = K.actor_sub().spawn_actor_from_class(unreal.SceneCapture2D, cam.get_actor_location(), cam.get_actor_rotation(), True)
    cc = cap.capture_component2d
    cc.set_editor_property("texture_target", rt)
    cc.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_TONE_CURVE_HDR)
    cc.set_editor_property("fov_angle", cam.get_cine_camera_component().get_horizontal_field_of_view())
    cc.capture_scene()
    unreal.RenderingLibrary.export_render_target(world, rt, os.path.dirname(path), os.path.basename(path))
    K.actor_sub().destroy_actor(cap)

def _tick(dt):
    st = _state
    if st.get("done"):
        return
    st["tick"] += 1
    if st["phase"] == "next":
        if not st["queue"]:
            st["done"] = True
            try:
                K.level_sub().eject_pilot_level_actor()
            except Exception:
                pass
            with open(os.path.join(_out_dir(), "manifest.json"), "w", encoding="utf-8") as f:
                json.dump(st["results"], f, ensure_ascii=False, indent=2)
            K.log("render done: %d shots -> %s" % (len(st["results"]), _out_dir()))
            unreal.unregister_slate_post_tick_callback(st["handle"])
            if os.environ.get("DVOR_QUIT", "1") == "1":
                unreal.EditorPythonScripting.set_keep_python_script_alive(False)
                unreal.SystemLibrary.quit_editor()
            return
        shot = st["queue"].pop(0)
        cam = _find_cam(shot["name"])
        if cam is None:
            K.warn("camera missing: " + shot["name"]); return
        try:
            BL.apply_preset(shot.get("preset", "overcast_day"))
        except Exception as e:
            K.warn("preset: %s" % e)
        K.level_sub().pilot_level_actor(cam)
        st.update(phase="warm", cam=cam, shot=shot, t0=st["tick"])
    elif st["phase"] == "warm" and st["tick"] - st["t0"] >= st["warm"]:
        shot, cam = st["shot"], st["cam"]
        path = os.path.join(_out_dir(), shot["name"] + ".png")
        if os.environ.get("DVOR_RENDER_METHOD", "highres") == "capture":
            _capture_fallback(cam, path, st["w"], st["h"])
        else:
            unreal.AutomationLibrary.take_high_res_screenshot(st["w"], st["h"], path, cam, False, False,
                                                             unreal.ComparisonTolerance.LOW, "", 0.0, True)
        st["results"].append(dict(name=shot["name"], ref=shot.get("ref"), file=path, preset=shot.get("preset"),
                                  time=time.strftime("%Y-%m-%d %H:%M:%S")))
        st.update(phase="after", t0=st["tick"])
    elif st["phase"] == "after" and st["tick"] - st["t0"] >= st["after"]:
        st["phase"] = "next"

def start(only=None):
    data = K.load_json("ref_cameras.json")
    r = data.get("render", {})
    only = only or [x for x in os.environ.get("DVOR_SHOTS", "").split(",") if x]
    shots = [s for s in data["shots"] if not only or s["name"] in only]
    try:
        K.level_sub().editor_set_game_view(True)
        K.level_sub().editor_set_viewport_realtime(True)
    except Exception as e:
        K.warn("viewport setup: %s" % e)
    try:
        unreal.AutomationLibrary.set_scalability_quality_to_epic(K.editor_world())
    except Exception:
        pass
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    _state.clear()
    _state.update(queue=shots, phase="next", tick=0, t0=0, results=[], done=False,
                  w=int(os.environ.get("DVOR_RES_X", r.get("width", 3072))), h=int(os.environ.get("DVOR_RES_Y", r.get("height", 2048))),
                  warm=int(r.get("warmup_ticks", 150)), after=int(r.get("after_ticks", 45)))
    _state["handle"] = unreal.register_slate_post_tick_callback(_tick)
    K.log("render queued: %s" % ", ".join(s["name"] for s in shots))
