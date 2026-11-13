# Stage 8 rain look: thin translucent streak material (tapered along the drop, faded near the camera), splash material; rain actor parameters.
import unreal, json, os
OUT = os.environ["DVOR_OUT"]
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
MEL = unreal.MaterialEditingLibrary; EAL = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
res = {"log": []}
FOLDER = "/Game/Dvor2007/Materials/Master"
def mat(name, col, bright, opac, taper, depth_fade):
    path = FOLDER + "/" + name
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    m = AT.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    m.set_editor_property("used_with_instanced_static_meshes", True)
    c = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, -200); c.set_editor_property("parameter_name", "RainColor"); c.set_editor_property("default_value", unreal.LinearColor(*col, 1))
    b = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 0); b.set_editor_property("parameter_name", "Brightness"); b.set_editor_property("default_value", bright)
    mu = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -600, -100); MEL.connect_material_expressions(c, "", mu, "A"); MEL.connect_material_expressions(b, "", mu, "B")
    MEL.connect_material_property(mu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    o = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 200); o.set_editor_property("parameter_name", "Opacity"); o.set_editor_property("default_value", opac)
    last = o
    if taper:      # sin(pi * V): 0 at both ends of the streak
        tc = MEL.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -1200, 400)
        mk = MEL.create_material_expression(m, unreal.MaterialExpressionComponentMask, -1000, 400); mk.set_editor_property("r", False); mk.set_editor_property("g", True)
        MEL.connect_material_expressions(tc, "", mk, "")
        sn = MEL.create_material_expression(m, unreal.MaterialExpressionSine, -800, 400); sn.set_editor_property("period", 2.0)
        MEL.connect_material_expressions(mk, "", sn, "")
        m2 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -600, 300); MEL.connect_material_expressions(last, "", m2, "A"); MEL.connect_material_expressions(sn, "", m2, "B"); last = m2
    if depth_fade:  # drops right in front of the lens fade out instead of turning into white bars
        pd = MEL.create_material_expression(m, unreal.MaterialExpressionPixelDepth, -1200, 650)
        sb = MEL.create_material_expression(m, unreal.MaterialExpressionSubtract, -1000, 650); sb.set_editor_property("const_b", 25.0); MEL.connect_material_expressions(pd, "", sb, "A")
        dv = MEL.create_material_expression(m, unreal.MaterialExpressionDivide, -900, 650); dv.set_editor_property("const_b", 220.0); MEL.connect_material_expressions(sb, "", dv, "A")
        cf = MEL.create_material_expression(m, unreal.MaterialExpressionSaturate, -800, 650); MEL.connect_material_expressions(dv, "", cf, "")
        m3 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 400); MEL.connect_material_expressions(last, "", m3, "A"); MEL.connect_material_expressions(cf, "", m3, "B"); last = m3
    MEL.connect_material_property(last, "", unreal.MaterialProperty.MP_OPACITY)
    MEL.recompile_material(m); EAL.save_loaded_asset(m)
    res["log"].append("created " + path)
    return m
streak = mat("M_Dvor_RainStreak", (0.55, 0.60, 0.66), 0.32, 0.20, True, True)
splash = mat("M_Dvor_RainSplash", (0.60, 0.64, 0.68), 0.25, 0.22, False, False)
LES.load_level("/Game/Dvor2007/Maps/L_Dvor2007_P")
for a in EAS.get_all_level_actors():
    if a.get_actor_label() == "Rain_Runtime":
        a.modify()
        for k, v in (("drop_material", streak), ("splash_material", splash), ("num_drops", 5200), ("fall_speed", 1050.0), ("wind", unreal.Vector(60, -35, 0)),
                     ("drop_scale", unreal.Vector(0.0035, 0.0035, 0.34)), ("num_splashes", 360), ("splash_radius", 1100.0), ("splash_life", 0.16)):
            before = a.get_editor_property(k)
            a.set_editor_property(k, v); res["log"].append("%s: %s -> %s" % (k, before, v))
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
json.dump(res, open(os.path.join(OUT, "s8_rain.json"), "w"), indent=0, default=str)
unreal.SystemLibrary.quit_editor()


