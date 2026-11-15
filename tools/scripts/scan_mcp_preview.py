# Scan trial (editor python through MCP): quick looks at the trial surfaces through scene captures (the editor window may
# stay minimised) - unlit (colours and the size of the pictures as they are) and lit (editor lighting, not the game's).
#   -> D:\dvor2007_work\auto\scan_preview\<name>_u.png / <name>_l.png
import os, json
import unreal
exec(compile(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read(), 's37_cap.py', 'exec'))
OUT = r'D:\dvor2007_work\auto\scan_preview'
os.makedirs(OUT, exist_ok=True)
VIEWS = globals().pop('SCAN_VIEWS', None) or {
    'f_room':    ((480, -4570, 840), (780, -4900, 720), 70),
    'f_wall':    ((610, -4850, 800), (610, -4919, 800), 60),
    'f_floor':   ((610, -4640, 745), (690, -4560, 681), 55),
    's_landing': ((700, -5180, 845), (410, -5176, 760), 80),
    's_dado':    ((460, -5185, 800), (460, -5117, 812), 60),
    's_floor':   ((640, -5170, 760), (700, -5200, 681), 55),
    's_down':    ((560, -5200, 850), (600, -5560, 600), 80),
    'y_door':    ((520, -4400, 175), (520, -3600, 0), 80),
    'y_walk':    ((520, -4250, 170), (900, -4250, 10), 80),
    'y_road':    ((300, -3900, 170), (420, -3600, 0), 80),
    'y_low':     ((330, -3880, 35), (420, -3780, 0), 55),
}
LIT = bool(globals().pop('SCAN_PREVIEW_LIT', True))
res = {}
for name, (eye, target, fov) in VIEWS.items():
    try:
        scap(name + '_u', eye, target, fov=fov, unlit=True, w=1280, h=720, out=OUT)
        if LIT:
            scap(name + '_l', eye, target, fov=fov, unlit=False, w=1280, h=720, out=OUT)
        res[name] = 'ok'
    except Exception as e:
        res[name] = 'ERR ' + str(e)[:200]
print('SCAN_PREVIEW', json.dumps(res))
result = res
