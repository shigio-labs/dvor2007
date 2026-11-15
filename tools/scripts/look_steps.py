# Realism trial: step files that film the yard, the shop front, the bus stop, the stairwell lobby and the bedroom window
# from the same points with the look off (the level as built) and on (dusk in fog).
#   python look_steps.py [name=value ...]   -> interact_steps_look_old.txt, interact_steps_look_new.txt
#   the name=value pairs become "cmd;dvor.look.<name> <value>" at the start of the "new" file (tuning without a rebuild)
# Run with -DvorStory -DvorQuickWake. Frames: look_<view>.png; frame times: measure tags yard_along, yard_long.
import io, os, sys

OUT = os.path.dirname(os.path.abspath(__file__))
# name: (z hint, x, y, yaw, pitch)
VIEWS = [
    ('v1_entrance', 100, -250, -4280, -8, 2),
    ('v2_yard_along', 100, 1500, -4200, 185, 0),
    ('v3_facade', 100, 300, -3600, -90, 8),
    ('v9_island', 100, 300, -3900, 20, -5),
    ('v8_yard_long', 100, -1500, -3700, 0, 2),
    ('v4_shop', 100, -4300, -2900, 146, 4),
    ('v5_bus', 100, -4350, -1500, 134, 2),
    ('v6_lobby', 150, 600, -4800, -90, 5),
    ('v7_window', 770, 600, -4800, 90, 0),
]
HEAD = ['warm', 'cmd;DisableAllScreenMessages', 'press;E', 'release;E', 'wait_stand']


def steps(pre):
    L = list(HEAD) + pre
    # first visit: let every place load its textures
    for name, z, x, y, yaw, pitch in VIEWS:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'look;;%d;%d' % (yaw, pitch), 'sleep;;2.5']
    for name, z, x, y, yaw, pitch in VIEWS:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'sleep;;2.0', 'look;;%d;%d' % (yaw, pitch), 'shot;look_%s;0.8' % name]
        if name in ('v2_yard_along', 'v8_yard_long'):
            L += ['measure_start;%s' % name[3:], 'sleep;;5.0', 'measure_stop']
    L += ['expect;gun_look_lamps;20;200', 'end']
    return L


def write(name, lines):
    p = os.path.join(OUT, 'interact_steps_look_%s.txt' % name)
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print(p, len(lines))


tune = ['cmd;dvor.look.%s %s' % tuple(a.split('=', 1)) for a in sys.argv[1:] if '=' in a]
write('old', steps(['cmd;dvor.look 0', 'sleep;;1.0', 'expect;gun_look;0;0']))
write('new', steps(['cmd;dvor.look 1'] + tune + ['sleep;;1.0', 'expect;gun_look;1;1']))


def variants(table, views):
    """One run, several settings of the look: the yard views filmed once per variant (frames look_<view>_<variant>.png)."""
    L = list(HEAD) + ['cmd;dvor.look 1']
    pick = [v for v in VIEWS if v[0] in views]
    for name, z, x, y, yaw, pitch in pick:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'look;;%d;%d' % (yaw, pitch), 'sleep;;2.5']
    for tag, sets in table:
        L += ['cmd;dvor.look.%s %s' % (k, v) for k, v in sets.items()] + ['sleep;;1.5']
        for name, z, x, y, yaw, pitch in pick:
            L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'sleep;;1.6', 'look;;%d;%d' % (yaw, pitch), 'shot;look_%s_%s;0.8' % (name, tag)]
    return L + ['end']


def cost():
    """The price of the look in frames, measured inside ONE run (runs differ by a few frames per second from each other):
    at two points of the yard the look is switched off and on twice, five seconds each."""
    L = list(HEAD) + ['cmd;dvor.look 1']
    pick = [v for v in VIEWS if v[0] in ('v2_yard_along', 'v8_yard_long')]
    for name, z, x, y, yaw, pitch in pick:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'look;;%d;%d' % (yaw, pitch), 'sleep;;4.0']
    for name, z, x, y, yaw, pitch in pick:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'sleep;;1.5', 'look;;%d;%d' % (yaw, pitch), 'sleep;;1.5']
        for turn in (1, 2):
            for mode, word in ((0, 'old'), (1, 'new')):
                L += ['cmd;dvor.look %d' % mode, 'sleep;;2.5', 'measure_start;%s_%s%d' % (name[3:], word, turn), 'sleep;;5.0', 'measure_stop']
    return L + ['end']


write('cost', cost())

def shop_in():
    """The shop from inside, the look off and on in one run. Apart from the other views: stepping into the shop starts the
    greeting at the till, and its subtitle would stay on the frames that follow. The frames wait until it is over."""
    L = list(HEAD) + ['cmd;dvor.look 1', 'tp;140;-5100;-2600;180', 'look;;180;0', 'sleep;;24.0', 'expect;gun_look_indoor;100;100',
                      'shot;look_v10_shop_in_new;1.0', 'cmd;dvor.look 0', 'sleep;;2.0', 'shot;look_v10_shop_in_old;1.0', 'cmd;dvor.look 1', 'sleep;;1.0', 'end']
    return L


write('in', shop_in())

def check():
    """The regression scenario "look": the switch really changes the level's fog and sky light and puts the built numbers
    back (the level has a fog density of 0.026 from 3 m and a sky light of 0.7), the yard lamps are found, a tuning value
    works without a rebuild, and in a room the fog steps back behind the walls (the hero wakes in the flat)."""
    fog = round(DEFAULT_FOG * 1000)
    on = ['sleep;;1.2', 'expect;gun_look;1;1', 'expect;gun_look_lamps;20;200', 'expect;gun_look_fog;%d;%d' % (fog - 1, fog + 1), 'expect;gun_look_sky;%d;%d' % (
        round(DEFAULT_SKY * 100) - 1, round(DEFAULT_SKY * 100) + 1)]
    room = ['expect;gun_look_indoor;100;100', 'expect;gun_look_start;%d;%d' % (START_IN - 10, START_IN + 10)]
    yard = ['expect;gun_look_indoor;0;0', 'expect;gun_look_start;%d;%d' % (START_OUT - 5, START_OUT + 5)]
    off = ['sleep;;1.2', 'expect;gun_look;0;0', 'expect;gun_look_fog;25;27', 'expect;gun_look_sky;69;71', 'expect;gun_look_start;299;301']
    L = list(HEAD) + on + room
    L += ['tp;100;-250;-4280;-8', 'look;;-8;2', 'sleep;;2.5'] + yard + ['shot;look_check_on;1.0', 'cmd;dvor.look 0'] + off + ['shot;look_check_off;1.0', 'cmd;dvor.look 1'] + on + yard
    # a tuning value takes effect without a rebuild and the default comes back
    L += ['cmd;dvor.look.fog 0.05', 'sleep;;1.0', 'expect;gun_look_fog;49;51', 'cmd;dvor.look.fog %s' % DEFAULT_FOG, 'sleep;;1.0',
          'expect;gun_look_fog;%d;%d' % (fog - 1, fog + 1)]
    # into the stairwell: the fog steps back; out again: it comes back
    L += ['tp;150;600;-4800;-90', 'look;;-90;5', 'sleep;;2.5'] + room + ['shot;look_check_lobby;0.6', 'tp;100;-250;-4280;-8', 'look;;-8;2', 'sleep;;2.5'] + yard + ['end']
    return L


DEFAULT_FOG, DEFAULT_SKY, START_OUT, START_IN = 0.28, 1.5, 500, 2500   # the defaults of dvor.look.fog / sky / start / startin in DvorLook.cpp
write('check', check())

# tuning round (edit freely): every variant sets every key, so the order does not matter
# round 5. Rounds 2-4 matched the brightness of the GROUND to the author's pictures (a sky light six times the level's, a
# fog albedo of 0.36). In numbers the frames fitted, at full size they did not: the house fronts, light beige, came out
# brighter than the haze, and a haze darker than what stands behind it does not hide it - the air looked clear. The
# ground of the pictures is wet mud that mirrors the sky; ours is dark asphalt, and no light makes it that. So: the fog
# gives back nearly all the light it gets (as real fog does), and the sky is set by how the far fronts dissolve.
BASE = {'fog': 0.28, 'start': 500, 'sky': 1.5, 'skyr': 1.0, 'skyg': 0.80, 'skyb': 0.49, 'albedo': 0.9, 'emit': 0.4, 'foglum': 0.6, 'halo': 1.0,
        'lamptemp': 2400, 'fogr': 0.162, 'fogg': 0.16, 'fogb': 0.17, 'sun': 0.15, 'bloom': 0.6, 'volume': 1, 'ev': 0.0}
# the picked numbers (they are the defaults in DvorLook.cpp) and steps away from them, to show the author what the handles do
TABLE = [
    ('a', dict(BASE)),
    ('b', dict(BASE, fog=0.40)),                                      # thicker fog
    ('c', dict(BASE, sky=2.2, emit=0.55, foglum=0.8)),                # earlier in the evening: more daylight
    ('d', dict(BASE, sky=1.0, emit=0.3, foglum=0.45)),                # later: darker
]
VAR_VIEWS = ('v1_entrance', 'v2_yard_along', 'v8_yard_long', 'v9_island', 'v5_bus')
write('var', variants(TABLE, VAR_VIEWS))
