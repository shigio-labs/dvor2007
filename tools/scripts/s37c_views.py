# Stage 37c: check pictures of the places from the author's second batch of notes (editor viewport, lit) - read-only.
import os, sys, unreal
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37c_views'
os.makedirs(S18_OUT, exist_ok=True)
WHICH = os.environ.get('S37C_VIEWS', 'all')
SETS = {
 'flat': [
    ('desk_sit', (714, -4640, 812), (714, -4545, 762), 75),
    ('desk_left', (790, -4640, 830), (745, -4560, 756), 60),
    ('desk_right', (640, -4640, 830), (680, -4560, 756), 60),
    ('desk_top', (714, -4560, 860), (714, -4558, 756), 70),
    ('radiator', (585, -4640, 800), (585, -4520, 735), 70),
    ('radiator_close', (600, -4585, 770), (585, -4525, 730), 70),
    ('curtain', (600, -4650, 840), (590, -4500, 850), 80),
    ('curtain_left', (520, -4640, 830), (470, -4500, 840), 80),
    ('tv', (640, -4770, 800), (768, -4770, 790), 70),
    ('tv_wall', (600, -4700, 830), (790, -4700, 850), 90),
    ('balcony_left', (600, -4440, 835), (400, -4420, 720), 90),
    ('balcony_right', (480, -4440, 835), (690, -4420, 720), 90),
    ('balcony_down_l', (560, -4455, 835), (470, -4440, 690), 90),
    ('balcony_down_r', (520, -4455, 835), (610, -4440, 690), 90),
 ],
 'yard': [
    ('kiosk', (-3000, -3250, 180), (-3375, -3510, 130), 70),
    ('kiosk_b', (-3700, -3200, 180), (-3375, -3510, 130), 70),
    ('pharmacy', (-4300, -3900, 190), (-4960, -3900, 200), 80),
    ('pharmacy_door', (-4650, -3950, 170), (-4960, -4060, 150), 70),
    ('pharmacy_side', (-4500, -3300, 190), (-4960, -3800, 200), 75),
    ('shop', (-4250, -2450, 190), (-4950, -2450, 260), 85),
    ('shop_left', (-4500, -3350, 180), (-4950, -2800, 230), 75),
    ('shop_right', (-4500, -1600, 180), (-4950, -2150, 230), 75),
    ('shop_door', (-4650, -2650, 170), (-4950, -2650, 170), 75),
    ('street_a', (-4180, -3000, 170), (-4180, -2000, 0), 75),
    ('street_top', (-4180, -2600, 700), (-4180, -2590, 0), 75),
    ('lane_a', (-1500, -3800, 170), (-600, -3800, 0), 75),
    ('lane_top', (-1000, -3800, 700), (-1000, -3790, 0), 75),
    ('driveway_top', (-4052, -3759, 700), (-4052, -3750, 0), 75),
    ('yard_main_top', (500, -3900, 700), (500, -3890, 0), 75),
    ('yard_car', (200, -3700, 170), (16, -4046, 60), 75),
 ],
}
out = []
game_view(True)
try:
    for k, v in SETS.items():
        if WHICH != 'all' and k != WHICH: continue
        for name, eye, tgt, fov in v:
            out.append(look(name, eye, tgt, fov=fov))
finally:
    game_view(False)
result = out
print('S37C_VIEWS', len(out))
