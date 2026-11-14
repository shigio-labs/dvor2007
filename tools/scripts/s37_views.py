# Stage 37: overview pictures of the yard and the flat taken from the editor viewport (read-only).
import os, json, unreal
exec(open(r'D:\dvor2007_work\scripts\s18_lib.py', encoding='utf-8').read())
S18_OUT = r'D:\dvor2007_work\auto\s37_views'
os.makedirs(S18_OUT, exist_ok=True)
out = []
def mode(m):
    unreal.SystemLibrary.execute_console_command(W(), 'viewmode ' + m)
try:
    game_view(True)
    mode('unlit')
    out.append(cap('map_all', -800, -1500, 7600, -90, 90, grid=1000, grid_ext=7000))
    out.append(cap('map_home', 700, -3300, 2600, -90, 90, grid=500, grid_ext=3000))
    out.append(cap('map_mid', -1700, -3300, 2600, -90, 90, grid=500, grid_ext=3000))
    out.append(cap('map_shop', -4100, -3000, 2600, -90, 90, grid=500, grid_ext=3000))
    out.append(cap('map_north', 700, -900, 2600, -90, 90, grid=500, grid_ext=3000))
    out.append(cap('map_northwest', -1700, -900, 2600, -90, 90, grid=500, grid_ext=3000))
    # from the future balcony (3rd floor, bedroom window) towards the yard
    out.append(look('balcony_unlit', (540, -4440, 835), (300, -2600, 60)))
    out.append(look('balcony_unlit_left', (540, -4440, 835), (-1800, -3300, 60)))
    out.append(look('balcony_unlit_right', (540, -4440, 835), (2400, -3200, 60)))
    mode('lit')
    out.append(look('balcony_lit', (540, -4440, 835), (300, -2600, 60)))
    out.append(look('balcony_lit_left', (540, -4440, 835), (-1800, -3300, 60)))
    out.append(look('entrance_lit', (470, -4380, 160), (300, -3000, 120)))
    out.append(look('bedroom_lit', (760, -4880, 840), (470, -4560, 760)))
    out.append(look('bedroom_bed_lit', (700, -4640, 850), (470, -4850, 730)))
    out.append(look('kitchen_lit', (1130, -4880, 840), (900, -4560, 760)))
finally:
    mode('lit')
    game_view(False)
result = out
print('S37_VIEWS', len(out))
