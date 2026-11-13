# Stage 30c: bake a crease cavity mask (dorsal wrinkle valleys, palm/finger creases, nail folds) next to the normal map;
# it darkens the base colour slightly and goes into the alpha of T_ArmsMH_M (rougher creases in the UE material).
p = 'D:/dvor2007_work/scripts/s30_mh_fp_arms_blender.py'
s = open(p, encoding='utf-8').read()
old = "bump = NT.nodes.new('ShaderNodeBump');"
new = """cav = math_n('MINIMUM', math_n('ADD', math_n('ADD', math_n('MULTIPLY', wm, math_n('SUBTRACT', 1.0, lines)), pal), math_n('ADD', grv, fold)), 1.0)
emc = NT.nodes.new('ShaderNodeEmission'); NT.links.new(cav, emc.inputs['Color']); NT.links.new(emc.outputs[0], o.inputs['Surface'])
CAV = bake('EMIT', img('CAV'), 4); log('bake cavity max %.2f' % CAV[..., 0].max())
bump = NT.nodes.new('ShaderNodeBump');"""
assert s.count(old) == 1; s = s.replace(old, new)
old = "base = base * (0.65 + 0.35 * ao)[..., None]"
new = "cavm = CAV[..., 0]\nbase = base * (0.65 + 0.35 * ao)[..., None] * (1.0 - 0.22 * cavm)[..., None]"
assert s.count(old) == 1; s = s.replace(old, new)
old = "save('T_ArmsMH_M', np.stack([ao, nailm, palm], -1))"
new = "save('T_ArmsMH_M', np.stack([ao, nailm, palm], -1), cavm)"
assert s.count(old) == 1; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched')
