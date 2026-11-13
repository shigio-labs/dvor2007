# -*- coding: utf-8 -*-
"""CineCameraActors at reference-matched angles (+ first-person hand placeholders, UV debug sign)."""
import unreal
from . import config as C
from . import core as K
from . import materials as M

def _fp_prop(s, cam_name, kind, loc, rot):
    if not kind:
        return
    f = unreal.MathLibrary.get_forward_vector(rot); r = unreal.MathLibrary.get_right_vector(rot); u = unreal.MathLibrary.get_up_vector(rot)
    def at(df, dr, du):
        return (loc[0] + f.x * df + r.x * dr + u.x * du, loc[1] + f.y * df + r.y * dr + u.y * du, loc[2] + f.z * df + r.z * dr + u.z * du)
    sleeve = M.color_mi("FP_Sleeve", (0.04, 0.05, 0.08), 0.85, wet=0.3)
    skin = M.color_mi("FP_Skin", (0.6, 0.42, 0.33), 0.5, wet=0)
    glove = M.color_mi("FP_Glove", (0.03, 0.03, 0.035), 0.6, wet=0.3)
    yaw = rot.yaw
    real = K.spawn_logical(s, "fp.arms_" + kind, cam_name + "_FP", at(30, 0, -20), yaw, folder="FirstPerson")
    if real is not None:
        real.set_actor_hidden_in_game(True); return
    if kind == "glove":
        K.cyl(s, cam_name + "_FP_Sleeve", at(28, -28, -26), 11, 30, sleeve, K.R(pitch=-55, yaw=yaw - 25), folder="FirstPerson", collision=False)
        K.sphere(s, cam_name + "_FP_Glove", at(40, -22, -18), (9, 12, 5), glove, K.R(pitch=-30, yaw=yaw - 25), folder="FirstPerson", collision=False)
    else:
        K.cyl(s, cam_name + "_FP_Sleeve", at(26, 24, -27), 10, 30, sleeve, K.R(pitch=-50, yaw=yaw + 30), folder="FirstPerson", collision=False)
        K.sphere(s, cam_name + "_FP_Hand", at(38, 18, -17), (8, 10, 5), skin, K.R(pitch=-30, yaw=yaw + 20), folder="FirstPerson", collision=False)
        if kind == "hand_cigarette":
            K.cyl(s, cam_name + "_FP_Cigarette", at(44, 15, -13), 0.8, 8.5, M.color_mi("CigPaper", (0.9, 0.88, 0.82), 0.6, wet=0),
                  K.R(pitch=30, yaw=yaw + 70), folder="FirstPerson", collision=False)
            K.light(s, cam_name + "_FP_Ember", unreal.PointLight, at(45, 19, -11), intensity=2.0, color=(1, 0.35, 0.1), attenuation=30,
                    cast_shadows=False, folder="FirstPerson")
        if kind == "hand_coin":
            K.cyl(s, cam_name + "_FP_Coin", at(42, 16, -12), 2.2, 0.2, M.color_mi("Coin", (0.6, 0.45, 0.25), 0.3, metal=1.0, wet=0),
                  K.R(roll=90, yaw=yaw), folder="FirstPerson", collision=False)

def build(scene=None):
    s = scene or K.Scene("Cameras")
    s.clear()
    data = K.load_json("ref_cameras.json")
    for shot in data["shots"]:
        rot = K.look_at(shot["loc"], shot["target"])
        cam = K.actor_sub().spawn_actor_from_class(unreal.CineCameraActor, K.V(*shot["loc"]), rot)
        if cam is None:
            continue
        cc = cam.get_cine_camera_component()
        try:
            fb = unreal.CameraFilmbackSettings()
            fb.set_editor_property("sensor_width", 36.0); fb.set_editor_property("sensor_height", 24.0)   # 3:2 like the refs
            cc.set_editor_property("filmback", fb)
            cc.set_editor_property("current_focal_length", float(shot["focal"]))
            cc.set_editor_property("current_aperture", 8.0)
            fs = cc.get_editor_property("focus_settings")
            fs.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
            cc.set_editor_property("focus_settings", fs)
            cc.set_editor_property("constrain_aspect_ratio", False)
        except Exception as e:
            K.warn("camera %s: %s" % (shot["name"], e))
        s.finish_actor(cam, shot["name"], "Cameras")
        _fp_prop(s, shot["name"], shot.get("fp"), shot["loc"], rot)
    # UV debug sign (verifies sign orientation: text must read 'ВЕРХ ↑ / ЛЕВО ←' correctly)
    K.sign(s, "Debug_UV_Sign", (-2000, 1000, 300), 200, 150, 0.0, M.sign_mi("T_Debug_UV"), folder="Debug")
    K.log("cameras: %d actors" % s.count)
    return s
