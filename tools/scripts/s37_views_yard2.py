# Stage 37: second round of check pictures of the yard (read-only, unlit scene captures).
import unreal
exec(open('D:/dvor2007_work/scripts/s37_cap.py', encoding='utf-8').read())
out = []
U = [
    ('y2_graf', (-330, -4290, 150), (-330, -4497, 120), 60),
    ('y2_graf_t', (-2400, -3900, 150), (-2400, -3650, 130), 75),
    ('y2_bench', (900, -4170, 110), (930, -4296, 50), 55),
    ('y2_hood', (130, -4230, 150), (10, -4046, 100), 50),
    ('y2_hood_far', (330, -4270, 160), (-100, -4046, 80), 60),
    ('y2_notices', (660, -4380, 150), (662, -4497, 150), 50),
    ('y2_butts', (540, -4300, 120), (540, -4345, 14), 60),
    ('y2_chain', (-2700, -3700, 120), (-2800, -3540, 20), 45),
]
for name, eye, tgt, fov in U:
    out.append(scap(name, eye, tgt, fov=fov, w=1280, h=720))
result = out
print('S37_VIEWS_YARD2', len(out))
