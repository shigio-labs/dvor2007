# Stage 37c: check pictures after fix_a (editor viewport, lit; the ground also unlit from above).
import os, unreal
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37c_views\a'
os.makedirs(S18_OUT, exist_ok=True)
out = []
game_view(True)
try:
    for name, eye, tgt in (
        ('desk_sit', (714, -4640, 812), (700, -4545, 762)),
        ('desk_right', (650, -4625, 815), (672, -4552, 756)),
        ('desk_mouse', (668, -4600, 790), (668, -4556, 756)),
        ('desk_top', (680, -4548, 850), (680, -4546, 756)),
        ('desk_back', (700, -4570, 800), (668, -4508, 750)),
        ('radiator', (585, -4640, 800), (585, -4520, 735)),
        ('tv_wall', (600, -4740, 830), (790, -4750, 820)),
        ('tv_plant', (660, -4700, 810), (770, -4745, 790)),
        ('balcony_right', (480, -4440, 835), (690, -4430, 720)),
        ('balcony_left', (600, -4440, 835), (400, -4440, 740)),
        ('balcony_corner', (590, -4420, 800), (665, -4460, 720)),
        ('hall_iron', (600, -5030, 780), (650, -5065, 690)),
        ('kiosk_gone', (-3000, -3250, 180), (-3375, -3510, 130)),
        ('kiosk_gone_b', (-3700, -3200, 180), (-3375, -3510, 130)),
    ):
        out.append(look(name, eye, tgt))
finally:
    game_view(False)
for name, eye, tgt, w in (('g_street', (-4180, -2600, 900), (-4180, -2590, 0), 1400), ('g_lane', (-1500, -3800, 900), (-1500, -3790, 0), 1400),
                          ('g_walk', (-4720, -2600, 600), (-4720, -2590, 0), 900), ('g_dog', (-2770, -3590, 500), (-2770, -3580, 0), 800)):
    out.append(scap(name, eye, tgt, unlit=True, ortho=w, w=1200, h=1200, out=S18_OUT, up_yaw=90))
result = out
print('S37C_VIEWS_A', len(out))
