# Stage 37: check pictures of the dressed yard (read-only). Unlit scene captures for layout + lit viewport shots for mood.
import os, unreal
exec(open('D:/dvor2007_work/scripts/s18_lib.py', encoding='utf-8').read())
exec(open('D:/dvor2007_work/scripts/s37_cap.py', encoding='utf-8').read())
S18_OUT = 'D:/dvor2007_work/auto/s37_views'
out = []
U = [
    ('y_u_transformer', (-2250, -4250, 170), (-2380, -3650, 150), 75),
    ('y_u_dog', (-2620, -3900, 150), (-2800, -3530, 40), 60),
    ('y_u_repair', (-1350, -3960, 170), (-1560, -3580, 60), 70),
    ('y_u_warmcar', (220, -4290, 160), (-150, -4040, 80), 70),
    ('y_u_bench', (760, -4130, 150), (930, -4290, 50), 60),
    ('y_u_entrance', (520, -4250, 160), (540, -4497, 120), 75),
    ('y_u_kiosk', (-3760, -3760, 170), (-3400, -3500, 120), 70),
    ('y_u_payphone', (-4560, -3000, 170), (-4790, -3215, 110), 60),
    ('y_u_laundry', (540, -4425, 835), (640, -3170, 150), 50),
    ('y_u_crows_fence', (-820, -4290, 160), (-1040, -4160, 90), 55),
    ('y_u_cat_tyre', (-1990, -4230, 150), (-2130, -4300, 40), 50),
    ('y_u_smoker', (-900, -2900, 700), (-1838, -2415, 780), 30),
    ('y_u_walk_west', (350, -4260, 160), (-2600, -4200, 140), 80),
    ('y_u_walk_mid', (-1200, -4260, 160), (-3600, -3900, 140), 80),
    ('y_u_graf', (-250, -4300, 150), (-330, -4497, 120), 60),
]
for name, eye, tgt, fov in U:
    out.append(scap(name, eye, tgt, fov=fov, w=1280, h=720))
result = out
print('S37_VIEWS_YARD', len(out))
