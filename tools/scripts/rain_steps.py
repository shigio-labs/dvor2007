# Rain pass: step files that film the same views of the yard in the rain.
#   python rain_steps.py  -> interact_steps_rain_old.txt  (the rain as it was: flat streaks, no drops on the lens; run it
#                                                          BEFORE rain_mats.py changes the materials)
#                            interact_steps_rain_new.txt  (the new rain)
#                            interact_steps_rain_check.txt (the regression scenario "rain")
# Run with -DvorStory -DvorQuickWake. Frames: rain_<view>.png.
import io, os

OUT = os.path.dirname(os.path.abspath(__file__))
HEAD = ['warm', 'cmd;DisableAllScreenMessages', 'press;E', 'release;E', 'wait_stand']
# name, z hint, x, y, yaw, pitch, seconds to wait before the frame
VIEWS = [
    ('r1_puddle_far', 100, 300, -3900, 20, -5, 1.6),
    ('r2_puddle_down', 100, 300, -3900, 20, -28, 1.2),
    ('r3_puddle_feet', 100, 300, -3900, 20, -52, 1.2),
    ('r4_lamp', 100, -1500, -3700, 0, 8, 1.6),
    ('r8_road_low', 100, -1500, -3700, 0, -14, 1.2),
    ('r5_entrance', 100, -250, -4280, -8, 2, 1.6),
    ('r6_up', 100, -250, -4280, -8, 42, 4.5),
    ('r7_along', 100, 1500, -4200, 185, 0, 1.6),
    ('r9_lamp_near', 100, 300, -3900, 20, 30, 4.0),
]
OLD = ['cmd;dvor.rain.glow 0.32', 'cmd;dvor.rain.opacity 0.2', 'cmd;dvor.rain.lit 0', 'cmd;dvor.rain.lens 0', 'cmd;dvor.look.mirror 0']


def film(pre):
    L = list(HEAD) + pre
    seen = set()
    for name, z, x, y, yaw, pitch, wait in VIEWS:          # first visit: let every place load
        if (x, y) not in seen:
            seen.add((x, y))
            L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'look;;%d;%d' % (yaw, 0), 'sleep;;2.5']
    at = None
    for name, z, x, y, yaw, pitch, wait in VIEWS:
        if at != (x, y):
            L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'sleep;;1.0']
            at = (x, y)
        L += ['look;;%d;%d' % (yaw, pitch), 'shot;rain_%s;%.1f' % (name, wait)]
    # the pane of the balcony door from the room (drops on the glass), and the frame rate at two points of the yard
    L += ['tp;770;495;-4606;90', 'aim;S37_Balcony_Door', 'shot;rain_w1_window;6.5']
    L += ['tp;100;1500;-4200;185', 'look;;185;0', 'sleep;;2.0', 'measure_start;yard_along', 'sleep;;5.0', 'measure_stop',
          'tp;100;-1500;-3700;0', 'look;;0;2', 'sleep;;2.0', 'measure_start;yard_long', 'sleep;;5.0', 'measure_stop']
    # two short bursts for looping clips (slowed down): the rings in a puddle, the rain in the light of a lamp
    L += ['tp;100;300;-3900;20', 'sleep;;1.0', 'look;;20;-46', 'sleep;;1.2', 'cmd;dvor.time 0.35'] + ['shot;rain_clipA_%02d;0.0' % (i + 1) for i in range(26)] + ['cmd;dvor.time 1']
    L += ['look;;20;26', 'sleep;;3.5', 'cmd;dvor.time 0.35'] + ['shot;rain_clipB_%02d;0.0' % (i + 1) for i in range(26)] + ['cmd;dvor.time 1', 'sleep;;0.3']
    return L + ['end']


def check():
    """Regression scenario "rain": drops fall, the lens gets wet looking up under the open sky and dries under a roof."""
    L = list(HEAD) + ['tp;100;-250;-4280;-8', 'look;;-8;0', 'sleep;;2.0', 'expect;gun_rain_sky;1;1', 'expect;gun_rain_drops;1500;6000',
                      'expect;gun_rain_lens;3;25', 'look;;-8;45', 'sleep;;3.5', 'expect;gun_rain_lens;70;100', 'shot;rain_check_up;0.3',
                      # into the stairwell: no sky, the lens dries
                      'tp;150;600;-4800;-90', 'look;;-90;5', 'sleep;;6.0', 'expect;gun_rain_sky;0;0', 'expect;gun_rain_lens;0;2', 'shot;rain_check_lobby;0.3',
                      # the switch
                      'tp;100;-250;-4280;-8', 'look;;-8;45', 'cmd;dvor.rain.lens 0', 'sleep;;3.0', 'expect;gun_rain_sky;1;1', 'expect;gun_rain_lens;70;100',
                      'shot;rain_check_lens_off;0.3', 'cmd;dvor.rain.lens 1', 'end']
    return L


def write(name, lines):
    p = os.path.join(OUT, 'interact_steps_rain_%s.txt' % name)
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print(p, len(lines))


def variants():
    """Tuning: the same views under several settings of the streaks and of the fog mirror, plus the window of the flat."""
    table = [('a', {'width': 0.5, 'length': 55, 'opacity': 0.15, 'lit': 0.45, 'glow': 0.06}, 0.35),
             ('b', {'width': 0.4, 'length': 70, 'opacity': 0.20, 'lit': 0.60, 'glow': 0.05}, 0.5),
             ('c', {'width': 0.6, 'length': 45, 'opacity': 0.12, 'lit': 0.35, 'glow': 0.08}, 0.25)]
    pick = [v for v in VIEWS if v[0] in ('r1_puddle_far', 'r4_lamp', 'r5_entrance', 'r9_lamp_near', 'r7_along')]
    L = list(HEAD)
    # the window of the flat first (the hero wakes there): drops on the pane of the balcony door
    L += ['tp;770;800;-4650;90', 'look;;90;0', 'shot;rain_w1_window;2.0', 'tp;770;600;-4800;90', 'look;;75;0', 'shot;rain_w2_room;1.5']
    for name, z, x, y, yaw, pitch, wait in pick:
        L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'look;;%d;%d' % (yaw, 0), 'sleep;;2.5']
    for tag, sets, mirror in table:
        L += ['cmd;dvor.rain.%s %s' % (k, v) for k, v in sets.items()] + ['cmd;dvor.look.mirror %s' % mirror, 'sleep;;1.0']
        for name, z, x, y, yaw, pitch, wait in pick:
            L += ['tp;%d;%d;%d;%d' % (z, x, y, yaw), 'sleep;;1.0', 'look;;%d;%d' % (yaw, pitch), 'shot;rain_%s_%s;%.1f' % (name, tag, min(wait, 3.0))]
    # the shop front from the street
    L += ['tp;100;-4300;-2900;146', 'look;;146;4', 'shot;rain_w3_shop;2.0']
    return L + ['end']


write('var', variants())
write('old', film(OLD))
write('new', film([]))
write('check', check())
