# Stage 30c: retune the MetaHuman hand skin material (less waxy) and allow re-running textures/materials without the mesh.
p = 'D:/dvor2007_work/scripts/s30_mcp_mh_arms_import.py'
s = open(p, encoding='utf-8').read()
# optional mesh re-import (set S30_SKIP_MESH = True in the shared globals to keep the imported mesh)
old = "t.options = ui; AT.import_asset_tasks([t])\nsk = EA.load_asset(BASE + '/SKM_MH_ArmsFP'); assert sk, 'arms import failed'"
new = "t.options = ui\nif not globals().get('S30_SKIP_MESH'): AT.import_asset_tasks([t])\nsk = EA.load_asset(BASE + '/SKM_MH_ArmsFP'); assert sk, 'arms import failed'"
assert s.count(old) == 1, 'mesh'; s = s.replace(old, new)
rep = [
    ("uvm.set_editor_property('u_tiling', 18.0); uvm.set_editor_property('v_tiling', 18.0)",
     "uvm.set_editor_property('u_tiling', 24.0); uvm.set_editor_property('v_tiling', 24.0)"),
    ("mamt = mul(m, ma, const(m, 0.55, X + 260, 200), X + 420, 140)", "mamt = mul(m, ma, const(m, 0.7, X + 260, 200), X + 420, 140)"),
    ("r_skin = lerp(m, const(m, 0.5, X + 300, -60), const(m, 0.6, X + 300, -20), mm, X + 500, -40, '', '', 'B')",
     "r_skin = lerp(m, const(m, 0.44, X + 300, -60), const(m, 0.52, X + 300, -20), mm, X + 500, -40, '', '', 'B')"),
    ("r_nail = lerp(m, r_skin, const(m, 0.26, X + 500, 40), mm, X + 700, -20, '', '', 'G')\nMEL.connect_material_property(r_nail, '', unreal.MaterialProperty.MP_ROUGHNESS)",
     "r_nail = lerp(m, r_skin, const(m, 0.24, X + 500, 40), mm, X + 700, -20, '', '', 'G')\n"
     "r_cav = MEL.create_material_expression(m, unreal.MaterialExpressionAdd, X + 900, -20)\n"
     "MEL.connect_material_expressions(r_nail, '', r_cav, 'A'); MEL.connect_material_expressions(mul(m, mm, const(m, 0.12, X + 700, 60), X + 760, 40, 'A', ''), '', r_cav, 'B')\n"
     "MEL.connect_material_property(r_cav, '', unreal.MaterialProperty.MP_ROUGHNESS)   # creases (mask alpha) are rougher"),
    ("spec = lerp(m, const(m, 0.36, X + 700, 80), const(m, 0.5, X + 700, 120), mm, X + 900, 100, '', '', 'G')",
     "spec = lerp(m, const(m, 0.4, X + 700, 80), const(m, 0.55, X + 700, 120), mm, X + 900, 100, '', '', 'G')"),
    ("sss = lerp(m, const(m, 0.9, X + 900, 200), const(m, 0.25, X + 900, 240), mm, X + 1100, 220, '', '', 'G')",
     "sss = lerp(m, const(m, 0.65, X + 900, 200), const(m, 0.2, X + 900, 240), mm, X + 1100, 220, '', '', 'G')"),
    ("tint.set_editor_property('default_value', unreal.LinearColor(1, 1, 1, 1))",
     "tint.set_editor_property('default_value', unreal.LinearColor(0.98, 0.965, 0.96, 1))"),
]
for a, b in rep:
    assert s.count(a) == 1, a[:40]
    s = s.replace(a, b)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
