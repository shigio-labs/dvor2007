# Rain pass, one-off (second step): scan_mcp_material.py learns "sheets of water" - metres-wide shallow films in the low
# places of flat wet ground, mirror-smooth, carrying the rings of the drops and the fog in the mirror. They are what the
# hand-placed round puddles are not: irregular, everywhere, cut by the grain of the scan. Per surface: WaterSheets (0 = none).
# scan_mcp_instances.py: the two asphalt instances of the yard get them.
import io

p = r'D:\dvor2007_work\scripts\scan_mcp_material.py'
s = io.open(p, encoding='utf-8').read()
if 'WaterSheets' in s:
    print('already patched')
    raise SystemExit(0)


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


a = s.index('// rain: the low places of the scan get wet first\n')
b = s.index('Rough = saturate(r);\nAO = ao;')
NEW = r'''// rain: the low places of the scan get wet first
float wet = saturate(Wetness * WetResp * lerp(1.0, 2.0 * (1.0 - ord.b), WetByH));
// rain pass (2026-11-16): sheets of water. A slow cloud a few metres across says where water stands on flat wet ground;
// the scan's own height breaks its edge up, so a sheet ends in the grain of the asphalt and not in a drawn line
float flatw = saturate((N.z - 0.92) * 12.0) * saturate(Wetness * WetResp * 1.5);
float sheet = 0.0;
if (Sheets > 0.001 && flatw > 0.001)
{
    float cloud = m1 * 0.55 + m2 * 0.45 + (0.5 - ord.b) * 0.22;
    sheet = saturate((cloud - (0.70 - 0.20 * Sheets)) * 10.0) * flatw * PuddleAmt;
}
d *= lerp(1.0, WetDarken, wet) * lerp(1.0, 0.55, sheet);
r = lerp(lerp(r, WetRough, wet), 0.03, sheet);
float nzs = sqrt(saturate(1.0 - dot(nxy, nxy)));
float3 nt = normalize(float3(nxy * NStr * (1.0 - 0.6 * wet) * (1.0 - 0.5 * f) * (1.0 - sheet), max(nzs, 0.05)));
float3 nw = normalize(nt.x * T + nt.y * B + nt.z * N);
// the rings of the drops on the sheets, and the fog a wet surface mirrors at a low angle (Lumen reflections do not see
// fog; MPC FogMirror is set by the look and is black when the look is off)
float3 emis = float3(0.0, 0.0, 0.0);
if (flatw > 0.02)
{
    float nearw = saturate((2600.0 - Depth) / 800.0);
    if (Rain * RainRip * nearw * sheet > 0.001)
    {
        float2 P = WP.xy;
        float2 acc = float2(0.0, 0.0);
        for (int L = 0; L < 2; L++)
        {
            float cell = (L == 0) ? 19.0 : 31.0;
            float life = (L == 0) ? 0.75 : 1.1;
            float2 q = P / cell + ((L == 0) ? float2(0.0, 0.0) : float2(13.7, 5.3));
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
                    float on = step(h.z, Rain * 1.9);
                    float2 dd = (fq - (float2(i, j) + 0.15 + 0.7 * h.xy)) * cell;
                    float rr = length(dd);
                    float R = 1.5 + ((L == 0) ? 11.0 : 17.0) * a;
                    float w = 1.0 + 1.6 * a;
                    float x = (rr - R) / w;
                    acc += (dd / max(rr, 0.01)) * (-x * exp(-x * x) * 2.33) * (1.0 - a) * (1.0 - a) * on;
                }
            }
        }
        nw = normalize(nw + float3(-acc * 0.45 * RainRip * sheet * nearw, 0.0));
    }
    float NoV = saturate(dot(nw, normalize(V)));
    float F = 0.02 + 0.98 * pow(1.0 - NoV, 5.0);
    emis = FogMirror.rgb * F * lerp(flatw * Mirror * saturate(1.0 - r * 2.0), 1.0, sheet);
}
Nrm = nw;
Emis = emis;
'''
s = s[:a] + NEW + s[b:]
rep("ins.append(('Mirror', E(unreal.MaterialExpressionScalarParameter, -1100, y + 490, parameter_name='MirrorAmount', default_value=0.6)))\n",
    "ins.append(('Mirror', E(unreal.MaterialExpressionScalarParameter, -1100, y + 490, parameter_name='MirrorAmount', default_value=0.6)))\n"
    "ins.append(('Sheets', E(unreal.MaterialExpressionScalarParameter, -1100, y + 580, parameter_name='WaterSheets', default_value=0.0)))\n"
    "if mpc is not None:\n"
    "    pa = E(unreal.MaterialExpressionCollectionParameter, -1100, y + 670)\n"
    "    pa.set_editor_property('collection', mpc)\n"
    "    pa.set_editor_property('parameter_name', 'PuddleAmount')\n"
    "else:\n"
    "    pa = E(unreal.MaterialExpressionConstant, -1100, y + 670, r=1.0)\n"
    "ins.append(('PuddleAmt', pa))\n")
rep("#   - rain pass (2026-11-16): on flat wet ground the film of water shows the rings of the drops (RainRipples) and mirrors\n"
    "#     the fog at a low angle (MirrorAmount x MPC FogMirror, set by the look at run time).\n",
    "#   - rain pass (2026-11-16): flat wet ground mirrors the fog at a low angle (MirrorAmount x MPC FogMirror, set by the look\n"
    "#     at run time), and where WaterSheets > 0 shallow sheets of water stand in its low places: mirror-smooth, metres\n"
    "#     across, with the rings of the drops on them (RainRipples).\n")
io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
import ast
ast.parse(s)

q = r'D:\dvor2007_work\scripts\scan_mcp_instances.py'
t = io.open(q, encoding='utf-8').read()
x = "'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 0.85, 'WetRoughness': 0.2, 'WetDarken': 0.55, 'WetByHeight': 0.3,\n"
assert t.count(x) == 1
t = t.replace(x, "'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 0.85, 'WetRoughness': 0.2, 'WetDarken': 0.55, 'WetByHeight': 0.3, 'WaterSheets': 0.6,\n")
x = "'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 1.0, 'WetRoughness': 0.2, 'WetDarken': 0.6, 'WetByHeight': 0.25,\n"
assert t.count(x) == 1
t = t.replace(x, "'Saturation': 0.45, 'NormalStrength': 1.3, 'WetResponse': 1.0, 'WetRoughness': 0.2, 'WetDarken': 0.6, 'WetByHeight': 0.25, 'WaterSheets': 0.45,\n")
io.open(q, 'w', encoding='utf-8', newline='\n').write(t)
ast.parse(t)
print('patched scan_mcp_material.py and scan_mcp_instances.py')
