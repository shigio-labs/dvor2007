# -*- coding: utf-8 -*-
"""Step 'setup': content folders, texture import (generated + CC0), master materials, MPC.
Renderer settings live in Config/DefaultEngine.ini - written by Scripts/01_create_project.ps1
BEFORE the editor starts (they need a restart); verify_ini() only reports what is missing."""
import os
import unreal
from . import config as C
from . import core as K
from . import materials as M

REQUIRED_INI = ["r.DynamicGlobalIlluminationMethod=1", "r.ReflectionMethod=1", "r.Shadow.Virtual.Enable=1",
                "r.GenerateMeshDistanceFields=True", "r.Nanite.ProjectEnabled=True",
                "r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange=True"]

def verify_ini():
    p = os.path.join(unreal.Paths.project_config_dir(), "DefaultEngine.ini")
    try:
        txt = open(p, "r", encoding="utf-8", errors="ignore").read().replace(" ", "")
    except Exception as e:
        K.warn("cannot read %s: %s" % (p, e)); return False
    missing = [k for k in REQUIRED_INI if k.replace(" ", "") not in txt]
    if missing:
        K.warn("DefaultEngine.ini missing: %s (run Scripts/01_create_project.ps1 -FixIni)" % ", ".join(missing))
    else:
        K.log("renderer ini OK")
    return not missing

def run():
    K.ensure_dirs()
    verify_ini()
    M.import_generated_textures()
    M.import_cc0_textures()
    M.build_all_masters()
    K.log("setup done")
