# Stage 37c: check pictures of the new shop fronts (editor viewport, lit).
import os, unreal
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37c_views\b'
os.makedirs(S18_OUT, exist_ok=True)
out = []
game_view(True)
try:
    for name, eye, tgt in (
        ('pharm_front', (-4300, -3900, 190), (-4960, -3900, 200)),
        ('pharm_door', (-4690, -3960, 170), (-4960, -4060, 150)),
        ('pharm_left', (-4480, -4420, 180), (-4960, -4000, 200)),
        ('pharm_right', (-4520, -3300, 180), (-4960, -3760, 210)),
        ('pharm_window', (-4760, -3650, 175), (-4960, -3650, 185)),
        ('shop_front', (-4180, -2500, 190), (-4940, -2500, 260)),
        ('shop_left', (-4480, -3320, 180), (-4940, -2760, 240)),
        ('shop_right', (-4480, -1620, 180), (-4940, -2150, 240)),
        ('shop_door', (-4640, -2650, 170), (-4940, -2650, 170)),
        ('shop_window', (-4700, -2100, 170), (-4940, -2100, 190)),
        ('shop_far', (-3700, -2900, 200), (-4940, -2500, 280)),
    ):
        out.append(look(name, eye, tgt))
finally:
    game_view(False)
result = out
print('S37C_VIEWS_B', len(out))
