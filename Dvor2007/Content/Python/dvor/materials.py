# -*- coding: utf-8 -*-
"""Texture import + master materials + material instances + weather MPC (UE 5.8 editor Python)."""
import os
import unreal
from . import config as C
from .core import log, warn, err, EAL, MEL, asset_tools, asset_map, lc

# ------------------------------------------------------------------ texture import
MASK_TEX = ("T_PuddleMask_", "T_Default_MaskWhite", "_Rough", "_AO", "_Height")
NORMAL_TEX = ("_Normal",)
LUT_TEX = ("T_LUT_",)

def _import_files(files, dest):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", dest)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", False)
        tasks.append(t)
    if tasks:
        asset_tools().import_asset_tasks(tasks)
    out = []
    for t in tasks:
        try:
            out += list(t.get_editor_property("imported_object_paths"))
        except Exception:
            pass
    return out

def _configure_texture(path):
    tex = EAL.load_asset(path)
    if tex is None or not isinstance(tex, unreal.Texture2D):
        return
    name = path.split("/")[-1].split(".")[0]
    try:
        if any(k in name for k in LUT_TEX):
            tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE)
        elif any(k in name for k in NORMAL_TEX):
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif any(k in name for k in MASK_TEX):
            tex.set_editor_property("srgb", False)
            tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    except Exception as e:
        warn("texture settings %s: %s" % (name, e))
    EAL.save_loaded_asset(tex)

def import_generated_textures(src_dir=None):
    src_dir = src_dir or os.path.join(unreal.Paths.project_dir(), "SourceArt", "Textures")
    src_dir = os.path.abspath(src_dir)
    if not os.path.isdir(src_dir):
        err("no SourceArt/Textures at %s" % src_dir); return []
    files = [os.path.join(src_dir, f) for f in sorted(os.listdir(src_dir)) if f.lower().endswith(".png")]
    todo = [f for f in files if not EAL.does_asset_exist(C.TEX_GEN + "/" + os.path.splitext(os.path.basename(f))[0])]
    log("importing %d generated textures (%d already present)" % (len(todo), len(files) - len(todo)))
    paths = _import_files(todo, C.TEX_GEN)
    for f in files:
        _configure_texture(C.TEX_GEN + "/" + os.path.splitext(os.path.basename(f))[0])
    return paths

def import_cc0_textures(src_dir=None):
    """SourceArt/CC0/<SetName>/<SetName>_{Albedo,Normal,Rough,AO}.jpg|png (produced by Tools/fetch_cc0.py)."""
    src_dir = os.path.abspath(src_dir or os.path.join(unreal.Paths.project_dir(), "SourceArt", "CC0"))
    if not os.path.isdir(src_dir):
        warn("no SourceArt/CC0 - surfaces will use flat placeholder colours"); return
    for set_name in sorted(os.listdir(src_dir)):
        d = os.path.join(src_dir, set_name)
        if not os.path.isdir(d):
            continue
        files = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith((".jpg", ".png", ".hdr"))]
        dest = C.TEX_CC0 + "/" + set_name
        todo = [f for f in files if not EAL.does_asset_exist(dest + "/" + os.path.splitext(os.path.basename(f))[0])]
        if todo:
            _import_files(todo, dest)
        for f in files:
            _configure_texture(dest + "/" + os.path.splitext(os.path.basename(f))[0])
        log("CC0 set %s: %d files" % (set_name, len(files)))

def tex(name):
    for base in (C.TEX_GEN, C.TEX_CC0):
        p = base + "/" + name
        if EAL.does_asset_exist(p):
            return EAL.load_asset(p)
    if "/" in name and EAL.does_asset_exist(name):
        return EAL.load_asset(name)
    return None

def cc0_tex(set_name, kind):
    p = "%s/%s/%s_%s" % (C.TEX_CC0, set_name, set_name, kind)
    return EAL.load_asset(p) if EAL.does_asset_exist(p) else None

# ------------------------------------------------------------------ MPC (global weather)
MPC_SCALARS = {"Wetness": 0.85, "PuddleAmount": 1.0, "WindowGlow": 0.0, "LeafAmount": 1.0, "RainIntensity": 0.3}

def ensure_mpc():
    if EAL.does_asset_exist(C.MPC_PATH):
        return EAL.load_asset(C.MPC_PATH)
    folder, name = C.MPC_PATH.rsplit("/", 1)
    mpc = asset_tools().create_asset(name, folder, unreal.MaterialParameterCollection,
                                     unreal.MaterialParameterCollectionFactoryNew())
    params = []
    for k, v in MPC_SCALARS.items():
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", k)
        p.set_editor_property("default_value", float(v))
        params.append(p)
    mpc.set_editor_property("scalar_parameters", params)
    EAL.save_loaded_asset(mpc)
    log("created MPC %s" % C.MPC_PATH)
    return mpc

def set_mpc_default(name, value):
    """Edit-time change of a weather value (presets). Runtime: Set Scalar Parameter Value (Blueprint)."""
    mpc = ensure_mpc()
    params = list(mpc.get_editor_property("scalar_parameters"))
    for p in params:
        if str(p.get_editor_property("parameter_name")) == name:
            p.set_editor_property("default_value", float(value))
    mpc.set_editor_property("scalar_parameters", params)
    EAL.save_loaded_asset(mpc)

# ------------------------------------------------------------------ material graph helpers
def _expr(mat, cls, x, y, **props):
    e = MEL.create_material_expression(mat, cls, x, y)
    for k, v in props.items():
        e.set_editor_property(k, v)
    return e

def _con(a, a_out, b, b_in):
    ok = MEL.connect_material_expressions(a, a_out, b, b_in)
    if not ok:
        warn("connect failed %s.%s -> %s.%s" % (a.get_name(), a_out, b.get_name(), b_in))
    return ok

def _scalar(mat, name, default, x, y, group="Dvor"):
    return _expr(mat, unreal.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(default), group=group)

def _vector(mat, name, default, x, y, group="Dvor"):
    return _expr(mat, unreal.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=lc(*default), group=group)

def _const(mat, v, x, y):
    return _expr(mat, unreal.MaterialExpressionConstant, x, y, r=float(v))

def _mask(mat, src, out, rgba, x, y):
    m = _expr(mat, unreal.MaterialExpressionComponentMask, x, y, r=rgba[0], g=rgba[1], b=rgba[2], a=rgba[3])
    _con(src, out, m, "")
    return m

def _bin(mat, cls, a, a_out, b, b_out, x, y):
    e = _expr(mat, cls, x, y)
    _con(a, a_out, e, "A"); _con(b, b_out, e, "B")
    return e

def _lerp(mat, a, a_out, b, b_out, alpha, alpha_out, x, y):
    e = _expr(mat, unreal.MaterialExpressionLinearInterpolate, x, y)
    _con(a, a_out, e, "A"); _con(b, b_out, e, "B"); _con(alpha, alpha_out, e, "Alpha")
    return e

def _tex_param(mat, name, default_tex, sampler, x, y):
    e = _expr(mat, unreal.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name, group="Textures")
    if default_tex is not None:
        e.set_editor_property("texture", default_tex)
    e.set_editor_property("sampler_type", sampler)
    return e

def _mpc_param(mat, mpc, name, x, y):
    e = _expr(mat, unreal.MaterialExpressionCollectionParameter, x, y)
    e.set_editor_property("collection", mpc)
    e.set_editor_property("parameter_name", name)   # PostEditChange resolves the ParameterId
    return e

def _uv_chain(mat, x=-2200, y=0):
    """TexCoord -> optional swap -> optional flip -> * Tiling + UVOffset. Returns expression."""
    tc = _expr(mat, unreal.MaterialExpressionTextureCoordinate, x, y)
    u = _mask(mat, tc, "", (True, False, False, False), x + 200, y - 80)
    v = _mask(mat, tc, "", (False, True, False, False), x + 200, y + 80)
    sw = _bin(mat, unreal.MaterialExpressionAppendVector, v, "", u, "", x + 400, y + 80)
    swp = _scalar(mat, "UVSwap", 0.0, x + 400, y + 220, "UV")
    uv1 = _lerp(mat, tc, "", sw, "", swp, "", x + 600, y)
    flip = _mask(mat, _vector(mat, "FlipUV", (0, 0, 0, 0), x + 400, y + 360, "UV"), "", (True, True, False, False), x + 600, y + 360)
    k = _bin(mat, unreal.MaterialExpressionMultiply, flip, "", _const(mat, -2.0, x + 600, y + 480), "", x + 800, y + 360)
    k1 = _bin(mat, unreal.MaterialExpressionAdd, k, "", _const(mat, 1.0, x + 800, y + 480), "", x + 1000, y + 360)
    uv2 = _bin(mat, unreal.MaterialExpressionMultiply, uv1, "", k1, "", x + 1000, y)
    uv3 = _bin(mat, unreal.MaterialExpressionAdd, uv2, "", flip, "", x + 1200, y)
    til = _mask(mat, _vector(mat, "Tiling", (1, 1, 0, 0), x + 1000, y + 600, "UV"), "", (True, True, False, False), x + 1200, y + 600)
    off = _mask(mat, _vector(mat, "UVOffset", (0, 0, 0, 0), x + 1000, y + 760, "UV"), "", (True, True, False, False), x + 1200, y + 760)
    uv4 = _bin(mat, unreal.MaterialExpressionMultiply, uv3, "", til, "", x + 1400, y)
    return _bin(mat, unreal.MaterialExpressionAdd, uv4, "", off, "", x + 1600, y)

def _new_material(name):
    path = C.MAT_MASTER + "/" + name
    if EAL.does_asset_exist(path):
        return EAL.load_asset(path), False
    m = asset_tools().create_asset(name, C.MAT_MASTER, unreal.Material, unreal.MaterialFactoryNew())
    return m, True

def _finish(mat):
    MEL.layout_material_expressions(mat)
    MEL.recompile_material(mat)
    EAL.save_loaded_asset(mat)

def build_surface_master(name="M_Dvor_Surface", masked=False, two_sided=False):
    mat, new = _new_material(name)
    if not new:
        return mat
    mpc = ensure_mpc()
    if masked:
        mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", bool(two_sided))
    uv = _uv_chain(mat)
    white = tex("T_Default_White"); maskw = tex("T_Default_MaskWhite")
    try:
        dnorm = EAL.load_asset("/Engine/EngineMaterials/DefaultNormal")
    except Exception:
        dnorm = None
    base_t = _tex_param(mat, "BaseTex", white, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -400, -600)
    rough_t = _tex_param(mat, "RoughTex", maskw, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -400, 0)
    norm_t = _tex_param(mat, "NormalTex", dnorm, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL, -400, 500)
    for t_ in (base_t, rough_t, norm_t):
        _con(uv, "", t_, "UVs")
    tint = _vector(mat, "Tint", (1, 1, 1, 1), -400, -900)
    base = _bin(mat, unreal.MaterialExpressionMultiply, base_t, "RGB", tint, "", -100, -700)
    # wetness = MPC.Wetness * WetResponse (0 for interiors)
    wet = _bin(mat, unreal.MaterialExpressionMultiply, _mpc_param(mat, mpc, "Wetness", -700, -200), "",
               _scalar(mat, "WetResponse", 1.0, -700, -100, "Wet"), "", -400, -250)
    darken = _lerp(mat, _const(mat, 1.0, -300, -420), "", _scalar(mat, "WetDarken", 0.6, -300, -360, "Wet"), "", wet, "", -100, -420)
    base_w = _bin(mat, unreal.MaterialExpressionMultiply, base, "", darken, "", 150, -600)
    MEL.connect_material_property(base_w, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rmin = _scalar(mat, "RoughMin", 0.35, -400, 250, "Surface"); rmax = _scalar(mat, "RoughMax", 0.85, -400, 320, "Surface")
    rough = _lerp(mat, rmin, "", rmax, "", rough_t, "R", -100, 100)
    rough_w = _lerp(mat, rough, "", _scalar(mat, "WetRoughness", 0.08, -100, 260, "Wet"), "", wet, "", 150, 100)
    MEL.connect_material_property(rough_w, "", unreal.MaterialProperty.MP_ROUGHNESS)
    flat = _expr(mat, unreal.MaterialExpressionConstant3Vector, -100, 600, constant=lc(0, 0, 1))
    wet_n = _bin(mat, unreal.MaterialExpressionMultiply, wet, "", _const(mat, 0.6, -100, 700), "", 0, 700)
    norm = _lerp(mat, norm_t, "RGB", flat, "", wet_n, "", 150, 500)
    MEL.connect_material_property(norm, "", unreal.MaterialProperty.MP_NORMAL)
    MEL.connect_material_property(_scalar(mat, "Metallic", 0.0, 150, 300, "Surface"), "", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(_scalar(mat, "Specular", 0.5, 150, 380, "Surface"), "", unreal.MaterialProperty.MP_SPECULAR)
    # emissive = BaseTex.A * EmissiveMask * EmissiveColor * MPC.WindowGlow * EmissiveStrength  +  base * SelfIllum
    em_a = _bin(mat, unreal.MaterialExpressionMultiply, base_t, "A", _scalar(mat, "EmissiveMask", 0.0, -100, -1100, "Emissive"), "", 100, -1100)
    em_c = _bin(mat, unreal.MaterialExpressionMultiply, em_a, "", _vector(mat, "EmissiveColor", (1.0, 0.62, 0.32, 1), 100, -1250, "Emissive"), "", 300, -1100)
    em_g = _bin(mat, unreal.MaterialExpressionMultiply, em_c, "", _mpc_param(mat, mpc, "WindowGlow", 100, -1400), "", 500, -1100)
    em_s = _bin(mat, unreal.MaterialExpressionMultiply, em_g, "", _scalar(mat, "EmissiveStrength", 6.0, 300, -1400, "Emissive"), "", 700, -1100)
    self_i = _bin(mat, unreal.MaterialExpressionMultiply, base, "", _scalar(mat, "SelfIllum", 0.0, 300, -900, "Emissive"), "", 700, -900)
    MEL.connect_material_property(_bin(mat, unreal.MaterialExpressionAdd, em_s, "", self_i, "", 900, -1000), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if masked:
        MEL.connect_material_property(base_t, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    _finish(mat)
    log("built master %s" % name)
    return mat

def build_puddle_master(name="M_Dvor_Puddle"):
    mat, new = _new_material(name)
    if not new:
        return mat
    mpc = ensure_mpc()
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    m = _tex_param(mat, "PuddleMask", tex("T_PuddleMask_A"), unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, -600, 0)
    op = _bin(mat, unreal.MaterialExpressionMultiply, m, "R", _mpc_param(mat, mpc, "PuddleAmount", -600, 300), "", -300, 100)
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    MEL.connect_material_property(_vector(mat, "WaterColor", (0.012, 0.013, 0.014, 1), -300, -300), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(_scalar(mat, "Roughness", 0.025, -300, -150), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(_scalar(mat, "Specular", 0.5, -300, -80), "", unreal.MaterialProperty.MP_SPECULAR)
    _finish(mat)
    return mat

def build_glass_master(name="M_Dvor_Glass"):
    mat, new = _new_material(name)
    if not new:
        return mat
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    try:
        mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    except Exception as e:
        warn("glass lighting mode: %s" % e)
    MEL.connect_material_property(_vector(mat, "Tint", (0.6, 0.66, 0.66, 1), -300, -200), "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(_scalar(mat, "Opacity", 0.12, -300, 0), "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(_scalar(mat, "Roughness", 0.04, -300, 100), "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(_scalar(mat, "Specular", 1.0, -300, 200), "", unreal.MaterialProperty.MP_SPECULAR)
    _finish(mat)
    return mat

def build_decal_master(name="M_Dvor_Decal"):
    mat, new = _new_material(name)
    if not new:
        return mat
    mpc = ensure_mpc()
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    t = _tex_param(mat, "DecalTex", tex("T_LeafDecal_Cluster_A"), unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, -600, 0)
    MEL.connect_material_property(_bin(mat, unreal.MaterialExpressionMultiply, t, "RGB", _vector(mat, "Tint", (1, 1, 1, 1), -600, -250), "", -300, -100),
                                  "", unreal.MaterialProperty.MP_BASE_COLOR)
    op = _bin(mat, unreal.MaterialExpressionMultiply, t, "A", _mpc_param(mat, mpc, "LeafAmount", -600, 300), "", -300, 150)
    MEL.connect_material_property(_bin(mat, unreal.MaterialExpressionMultiply, op, "", _scalar(mat, "Opacity", 1.0, -600, 400), "", -100, 200),
                                  "", unreal.MaterialProperty.MP_OPACITY)
    MEL.connect_material_property(_scalar(mat, "Roughness", 0.3, -300, 350), "", unreal.MaterialProperty.MP_ROUGHNESS)
    _finish(mat)
    return mat

def build_all_masters():
    ensure_mpc()
    return dict(surface=build_surface_master(), masked=build_surface_master("M_Dvor_SurfaceMasked", True, True),
                puddle=build_puddle_master(), glass=build_glass_master(), decal=build_decal_master())

# ------------------------------------------------------------------ material instances
_mi_cache = {}

def _master(kind):
    return EAL.load_asset(C.MAT_MASTER + "/" + {"surface": "M_Dvor_Surface", "masked": "M_Dvor_SurfaceMasked",
                                                "puddle": "M_Dvor_Puddle", "glass": "M_Dvor_Glass", "decal": "M_Dvor_Decal"}[kind])

def mi(name, kind="surface", scalars=None, vectors=None, textures=None):
    """Create (or update) MI_<name> under Materials/Instances."""
    key = name
    if key in _mi_cache:
        return _mi_cache[key]
    path = C.MAT_INST + "/MI_" + name
    if EAL.does_asset_exist(path):
        inst = EAL.load_asset(path)
    else:
        inst = asset_tools().create_asset("MI_" + name, C.MAT_INST, unreal.MaterialInstanceConstant,
                                          unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(inst, _master(kind))
    for k, v in (scalars or {}).items():
        MEL.set_material_instance_scalar_parameter_value(inst, k, float(v))
    for k, v in (vectors or {}).items():
        MEL.set_material_instance_vector_parameter_value(inst, k, lc(*v) if not isinstance(v, unreal.LinearColor) else v)
    for k, v in (textures or {}).items():
        t = tex(v) if isinstance(v, str) else v
        if t is not None:
            MEL.set_material_instance_texture_parameter_value(inst, k, t)
        else:
            warn("MI %s: texture %s missing" % (name, v))
    EAL.save_loaded_asset(inst)
    _mi_cache[key] = inst
    return inst

def color_mi(name, rgb, rough=0.6, metal=0.0, wet=1.0, self_illum=0.0, masked=False):
    return mi("Col_" + name, "masked" if masked else "surface",
              scalars={"RoughMin": rough, "RoughMax": rough, "Metallic": metal, "WetResponse": wet, "SelfIllum": self_illum},
              vectors={"Tint": (rgb[0], rgb[1], rgb[2], 1)})

def sign_fix():
    f = asset_map().get("_sign_uv_fix", {}) or {}
    return float(f.get("swap", 0)), float(f.get("flip_u", 0)), float(f.get("flip_v", 0))

def sign_mi(tex_name, self_illum=0.0, rough=0.45, wet=0.4):
    sw, fu, fv = sign_fix()
    return mi("Sign_" + tex_name.replace("T_", ""), "surface",
              scalars={"UVSwap": sw, "RoughMin": rough, "RoughMax": rough, "WetResponse": wet, "SelfIllum": self_illum, "WetDarken": 0.85},
              vectors={"FlipUV": (fu, fv, 0, 0)}, textures={"BaseTex": tex_name})

def surf_mi(key, size_u_cm=100.0, size_v_cm=100.0):
    """PBR surface from assets_map['surfaces'][key] with tiling derived from the face size."""
    s = asset_map().get("surfaces", {}).get(key, {})
    tile_m = float(s.get("tile_m", 2.0))
    tu = max(0.25, round((size_u_cm / 100.0) / tile_m * 2) / 2.0)
    tv = max(0.25, round((size_v_cm / 100.0) / tile_m * 2) / 2.0)
    name = ("Surf_%s_%gx%g" % (key, tu, tv)).replace(".", "p")   # v3: "." is invalid in asset names
    if name in _mi_cache:
        return _mi_cache[name]
    # real material from Fab/Megascans overrides everything
    real = s.get("material")
    if real and EAL.does_asset_exist(real.split(".")[0]):
        m = EAL.load_asset(real); _mi_cache[name] = m; return m
    set_name = s.get("cc0_set")
    textures = {}
    if set_name:
        for param, kind in (("BaseTex", "Albedo"), ("NormalTex", "Normal"), ("RoughTex", "Rough")):
            t = cc0_tex(set_name, kind)
            if t is not None:
                textures[param] = t
    if s.get("gen_tex"):
        textures["BaseTex"] = s["gen_tex"]
    tint = s.get("tint", [0.5, 0.5, 0.5])
    if textures.get("BaseTex") is None:
        tint = s.get("fallback_color", tint)
    scal = {"RoughMin": s.get("rough_min", 0.4), "RoughMax": s.get("rough_max", 0.85),
            "WetResponse": s.get("wet", 1.0), "WetRoughness": s.get("wet_rough", 0.08), "WetDarken": s.get("wet_darken", 0.6),
            "Metallic": s.get("metal", 0.0)}
    if "emissive_mask" in s:
        scal["EmissiveMask"] = s["emissive_mask"]
    inst = mi(name, "masked" if s.get("masked") else "surface", scalars=scal,
              vectors={"Tint": (tint[0], tint[1], tint[2], 1), "Tiling": (tu, tv, 0, 0)}, textures=textures)
    return inst

def facade_mi(tex_name, length_cm, floors, bays_in_tex=8):
    tu = round(length_cm / (bays_in_tex * C.BAY_W), 2)
    tv = round(floors / 9.0, 3)
    return mi("Facade_%s_%g_%g" % (tex_name.replace("T_Facade_", ""), tu, tv), "surface",
              scalars={"RoughMin": 0.55, "RoughMax": 0.9, "EmissiveMask": 1.0, "EmissiveStrength": 8.0, "WetResponse": 0.5, "WetDarken": 0.8},
              vectors={"Tiling": (tu, tv, 0, 0)}, textures={"BaseTex": tex_name})

def puddle_mi(i):
    return mi("Puddle_%d" % i, "puddle", textures={"PuddleMask": "T_PuddleMask_%s" % "ABCD"[i % 4]})

def leaf_decal_mi(i):
    return mi("LeafDecal_%d" % i, "decal", textures={"DecalTex": "T_LeafDecal_Cluster_%s" % "ABC"[i % 3]})

def leaf_mi(i):
    return mi("Leaf_%d" % i, "masked", scalars={"RoughMin": 0.35, "RoughMax": 0.6, "WetResponse": 0.9, "WetDarken": 0.75},
              textures={"BaseTex": "T_Leaf_Maple_%s" % "ABCD"[i % 4]})

def glass_mi(name="Window", tint=(0.55, 0.62, 0.64), opacity=0.12):
    return mi("Glass_" + name, "glass", scalars={"Opacity": opacity}, vectors={"Tint": (tint[0], tint[1], tint[2], 1)})
