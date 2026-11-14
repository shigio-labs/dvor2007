# Stage 37: check pictures of the balcony block (editor viewport, lit) - read-only.
import os, unreal
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37_views'
out = []
game_view(True)
try:
    out.append(look('flat_door_in', (620, -4720, 835), (500, -4500, 790), fov=90))
    out.append(look('flat_door_close', (500, -4600, 835), (495, -4496, 800), fov=90))
    out.append(look('flat_balcony_in', (540, -4410, 835), (520, -4700, 760), fov=90))
    out.append(look('flat_balcony_left', (600, -4440, 835), (400, -4420, 720), fov=90))
    out.append(look('flat_balcony_right', (480, -4440, 835), (690, -4420, 720), fov=90))
    out.append(look('flat_balcony_yard', (540, -4425, 835), (200, -3000, 200), fov=90))
    out.append(look('flat_facade', (760, -4100, 640), (540, -4480, 780), fov=60))
    out.append(look('flat_bed_wake', (461, -4880, 770), (461, -4500, 820), fov=90))
    out.append(look('flat_nightstand', (470, -4840, 800), (522, -4882, 745), fov=70))
finally:
    game_view(False)
out.append(scap('flat_u_door', (560, -4680, 835), (495, -4496, 790), fov=80))
out.append(scap('flat_u_balcony', (540, -4250, 900), (540, -4480, 760), fov=60))
result = out
print('S37_VIEWS_FLAT', len(out))
