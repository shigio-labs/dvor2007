# Rain pass, one-off: teaches scan_mcp_material.py (the builder of M_Dvor_Scan) two things for wet flat ground -
# the rings of the drops in the film of water and the fog mirrored at a low angle. Only the builder's text is changed here;
# the material itself is rebuilt by running the builder (with DVOR_SCAN_INST=__none__ so that no instance is touched).
import io

p = r'D:\dvor2007_work\scripts\scan_mcp_material.py'
s = io.open(p, encoding='utf-8').read()
if 'RainRipples' in s:
    print('already patched')
    raise SystemExit(0)


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


RIPPLE = r'''
// rain pass (2026-11-16): the film of water on flat wet ground shows the rings of the drops, and at a low angle it mirrors
// the fog (Lumen reflections do not see fog; MPC FogMirror is set by the look and is black when the look is off)
float3 emis = float3(0.0, 0.0, 0.0);
float flatw = saturate((N.z - 0.92) * 12.0) * wet;
if (flatw > 0.02)
{
    float3 nw = normalize(nt.x * T + nt.y * B + nt.z * N);
    float nearw = saturate((2200.0 - Depth) / 700.0);
    if (Rain * RainRip * nearw > 0.001)
    {
        float2 P = WP.xy;
        float2 acc = float2(0.0, 0.0);
        float cell = 31.0;
        float life = 0.95;
        float2 q = P / cell;
        float2 id = floor(q);
        float2 fq = q - id;
        for (int j = -1; j <= 1; j++)
        {
            for (int i = -1; i <= 1; i++)
            {
                float2 c = id + float2(i, j);
                float h0 = frac(sin(dot(c, float2(419.2, 371.9))) * 43758.5453);
                float tt = RainT / life + h0;
                float nn = floor(tt);
                float a = tt - nn;
                float3 h = frac(sin(float3(dot(c + nn * 0.37, float2(127.1, 311.7)), dot(c - nn * 0.71, float2(269.5, 183.3)), dot(c + nn * 1.13, float2(93.989, 67.345)))) * 24634.6345);
                float on = step(h.z, Rain * 1.7);
                float2 dd = (fq - (float2(i, j) + 0.15 + 0.7 * h.xy)) * cell;
                float rr = length(dd);
                float R = 2.0 + 19.0 * a;
                float w = 1.3 + 2.0 * a;
                float x = (rr - R) / w;
                acc += (dd / max(rr, 0.01)) * (-x * exp(-x * x) * 2.33) * (1.0 - a) * (1.0 - a) * on;
            }
        }
        nw = normalize(nw + float3(-acc * 0.20 * RainRip * flatw * nearw, 0.0));
    }
    float NoV = saturate(dot(nw, normalize(V)));
    float F = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
    emis = FogMirror.rgb * (F * flatw * Mirror * saturate(1.0 - r * 2.0));
    Nrm = nw;
}
Emis = emis;
'''

# 1. the text of the custom node: after the normal is built, before the outputs
rep('Nrm = normalize(nt.x * T + nt.y * B + nt.z * N);\nRough = saturate(r);\n',
    'Nrm = normalize(nt.x * T + nt.y * B + nt.z * N);\n' + RIPPLE + 'Rough = saturate(r);\n')
# 2. new inputs: time, the rain and the fog mirror of the weather collection, two numbers per surface
rep("ins.append(('Wetness', wet))\n",
    "ins.append(('Wetness', wet))\n"
    "ins.append(('RainT', E(unreal.MaterialExpressionTime, -1100, y + 100)))\n"
    "for cn, pn, yy in (('Rain', 'RainIntensity', 200), ('FogMirror', 'FogMirror', 300)):\n"
    "    if mpc is not None:\n"
    "        ce = E(unreal.MaterialExpressionCollectionParameter, -1100, y + yy)\n"
    "        ce.set_editor_property('collection', mpc)\n"
    "        ce.set_editor_property('parameter_name', pn)\n"
    "    else:\n"
    "        ce = E(unreal.MaterialExpressionConstant, -1100, y + yy, r=0.0)\n"
    "    ins.append((cn, ce))\n"
    "ins.append(('RainRip', E(unreal.MaterialExpressionScalarParameter, -1100, y + 400, parameter_name='RainRipples', default_value=1.0)))\n"
    "ins.append(('Mirror', E(unreal.MaterialExpressionScalarParameter, -1100, y + 490, parameter_name='MirrorAmount', default_value=0.6)))\n")
# 3. one more output of the node, wired to the emissive
rep("for n, t in (('Rough', unreal.CustomMaterialOutputType.CMOT_FLOAT1), ('Nrm', unreal.CustomMaterialOutputType.CMOT_FLOAT3), ('AO', unreal.CustomMaterialOutputType.CMOT_FLOAT1)):",
    "for n, t in (('Rough', unreal.CustomMaterialOutputType.CMOT_FLOAT1), ('Nrm', unreal.CustomMaterialOutputType.CMOT_FLOAT3), ('AO', unreal.CustomMaterialOutputType.CMOT_FLOAT1),\n"
    "             ('Emis', unreal.CustomMaterialOutputType.CMOT_FLOAT3)):")
rep("for out_name, prop in (('', P.MP_BASE_COLOR), ('Rough', P.MP_ROUGHNESS), ('Nrm', P.MP_NORMAL), ('AO', P.MP_AMBIENT_OCCLUSION)):",
    "for out_name, prop in (('', P.MP_BASE_COLOR), ('Rough', P.MP_ROUGHNESS), ('Nrm', P.MP_NORMAL), ('AO', P.MP_AMBIENT_OCCLUSION), ('Emis', P.MP_EMISSIVE_COLOR)):")
rep("#   - keeps the rain response of the old master (MPC_Dvor_Weather.Wetness).\n",
    "#   - keeps the rain response of the old master (MPC_Dvor_Weather.Wetness),\n"
    "#   - rain pass (2026-11-16): on flat wet ground the film of water shows the rings of the drops (RainRipples) and mirrors\n"
    "#     the fog at a low angle (MirrorAmount x MPC FogMirror, set by the look at run time).\n")
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
import ast
ast.parse(s)
print('patched scan_mcp_material.py')
