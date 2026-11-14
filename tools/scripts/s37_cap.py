# Stage 37 helper (exec'd inside the editor): scene captures to PNG, unlit or lit, perspective or orthographic.
#   scap(name, eye, target, fov=70, unlit=True, ortho=None, w=1600, h=900, out=dir)
import os, math, unreal
SCAP_OUT = r'D:\dvor2007_work\auto\s37_views'
os.makedirs(SCAP_OUT, exist_ok=True)

def _world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

def scap(name, eye, target, fov=70.0, unlit=True, ortho=None, w=1600, h=900, out=None, up_yaw=None, ev=None):
    wld = _world()
    dx, dy, dz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    yaw = math.degrees(math.atan2(dy, dx)); pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    if abs(pitch) > 89.0 and up_yaw is not None:
        yaw = up_yaw
    rot = unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)
    act = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(*eye), rot)
    try:
        c = act.capture_component2d
        rt = unreal.RenderingLibrary.create_render_target2d(wld, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA8)
        c.texture_target = rt
        c.capture_source = unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR
        c.fov_angle = fov
        if ortho:
            c.projection_type = unreal.CameraProjectionMode.ORTHOGRAPHIC
            c.ortho_width = float(ortho)
        flags = []
        if unlit:
            for n, v in (('Lighting', False), ('Fog', False), ('AtmosphericFog', False), ('VolumetricFog', False), ('Bloom', False), ('EyeAdaptation', False), ('Tonemapper', True), ('PostProcessing', False), ('Decals', True), ('DynamicShadows', False), ('AmbientOcclusion', False)):
                f = unreal.EngineShowFlagsSetting(); f.show_flag_name = n; f.enabled = v; flags.append(f)
        c.show_flag_settings = flags
        if ev is not None and not unlit:
            pp = c.post_process_settings
            pp.override_auto_exposure_bias = True; pp.auto_exposure_bias = float(ev)
            c.post_process_settings = pp; c.post_process_blend_weight = 1.0
        c.capture_every_frame = False
        c.capture_on_movement = False
        c.capture_scene()
        d = out or SCAP_OUT
        unreal.RenderingLibrary.export_render_target(wld, rt, d, name + '.png')
        return os.path.join(d, name + '.png')
    finally:
        act.destroy_actor()

print('s37_cap loaded')
