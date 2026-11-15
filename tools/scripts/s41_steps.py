# Stage 41: step files for the hero's hands and weapons.
#   python s41_steps.py      -> interact_steps_s41_moves.txt  (frame-by-frame bursts of every move, first person, slowed down)
# Run with -DvorStory -DvorStoryJump=fight -DvorStoryAutoPickup (the hero has the chair leg, the knife and the rifle).
# The same file films the moves before and after the change; the frames are named h41_<move>_NN.
import io, os

OUT = os.path.dirname(os.path.abspath(__file__))


def shots(prefix, n):
    return ['shot;h41_%s_%02d;0.0' % (prefix, i + 1) for i in range(n)]


def burst(prefix, n, scale=0.2):
    return ['cmd;dvor.time %s' % scale] + shots(prefix, n) + ['cmd;dvor.time 1']


def write(name, lines):
    p = os.path.join(OUT, 'interact_steps_s41_%s.txt' % name)
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print(p, len(lines))


OLD_OUT_MIN = 0.10      # the old forehand keeps its weapon out of the frame at least this long (measured: see the report)
HEAD = ['warm', 'press;E', 'release;E', 'wait_stand', 'sleep;;8.5', 'cmd;DisableAllScreenMessages', 'cmd;dvor.gore.severchance 0', 'cmd;dvor.gore.killall',
        'sleep;;2.0', 'cmd;dvor.gore.killall', 'sleep;;1.0', 'look;;200;-4', 'sleep;;0.8']       # the second sweep: on a slow start a furry can be late
L = list(HEAD)
# ---- the chair leg: the three swings of the combo, each filmed on its own
L += ['tap;One', 'sleep;;0.9', 'shot;h41_leg_rest;0.0']
L += ['cmd;dvor.time 0.2', 'tap;LeftMouseButton'] + shots('legA', 22) + ['cmd;dvor.time 1', 'sleep;;1.4']
L += ['tap;LeftMouseButton', 'sleep;;0.46', 'cmd;dvor.time 0.2', 'tap;LeftMouseButton'] + shots('legB', 22) + ['cmd;dvor.time 1', 'sleep;;1.4']
L += ['tap;LeftMouseButton', 'sleep;;0.46', 'tap;LeftMouseButton', 'sleep;;0.48', 'cmd;dvor.time 0.2', 'tap;LeftMouseButton'] + shots('legC', 26) + ['cmd;dvor.time 1', 'sleep;;1.4']
# the heavy blow (R) and the shove (right button)
L += ['cmd;dvor.time 0.2', 'tap;R'] + shots('legHeavy', 28) + ['cmd;dvor.time 1', 'sleep;;1.4']
L += ['cmd;dvor.time 0.2', 'tap;RightMouseButton'] + shots('legShove', 16) + ['cmd;dvor.time 1', 'sleep;;1.2']
# the whole combo without stopping, a little slowed down: how the swings join
L += ['cmd;dvor.time 0.35', 'tap;LeftMouseButton'] + shots('combo', 8) + ['tap;LeftMouseButton'] + shots('combo_b', 8) + ['tap;LeftMouseButton'] + shots('combo_c', 14) + ['cmd;dvor.time 1', 'sleep;;1.6']
# ---- the knife
L += ['tap;Two', 'sleep;;0.9', 'shot;h41_knife_rest;0.0']
L += ['cmd;dvor.time 0.2', 'tap;LeftMouseButton'] + shots('knifeSlash', 16) + ['cmd;dvor.time 1', 'sleep;;1.2']
L += ['cmd;dvor.time 0.2', 'tap;R'] + shots('knifeStab', 18) + ['cmd;dvor.time 1', 'sleep;;1.2']
L += ['cmd;dvor.time 0.2', 'tap;RightMouseButton'] + shots('knifeShove', 16) + ['cmd;dvor.time 1', 'sleep;;1.2']
# ---- changing the weapon: knife -> leg (the raise from below)
L += ['cmd;dvor.time 0.2', 'tap;One'] + shots('equip', 14) + ['cmd;dvor.time 1', 'sleep;;1.0']
# ---- the rifle: taking it, a burst from the hip, the reload
L += ['cmd;dvor.time 0.25', 'cmd;dvor.give.akm 30 60'] + shots('rifleTake', 16) + ['cmd;dvor.time 1', 'sleep;;1.2', 'shot;h41_rifle_rest;0.0']
L += ['cmd;dvor.time 0.2', 'press;LeftMouseButton'] + shots('rifleFire', 14) + ['release;LeftMouseButton', 'cmd;dvor.time 1', 'sleep;;1.0']
L += ['cmd;dvor.time 0.5', 'tap;R'] + shots('rifleReload', 40) + ['cmd;dvor.time 1', 'sleep;;2.0']
L += ['end']
write('moves', L)
# the same with the old picture of the swings (the keyed path the hits are tested on) and the old rifle handling, on the
# same build: the numbers and the frames "before"
write('moves_old', L[:len(HEAD)] + ['cmd;dvor.kit.vis 0', 'cmd;dvor.gun.anim 0'] + L[len(HEAD):])

# ---- the stage's own test (goes into the regression list as "heroanim"): the swings are shown by the new keys and stay
# in the frame, the old picture is still there behind its switch, the rifle is raised when taken and reloaded as a motion
C = list(HEAD)
C += ['tap;One', 'sleep;;0.9', 'tap;LeftMouseButton', 'sleep;;0.2', 'expect;kitvis_running;1;1', 'sleep;;1.0',
      'expect;kitvis_swings;1;1', 'expect;kitvis_out;0;0.04', 'expect;kitvis_seen;0.28;1', 'expect;kitvis_running;0;0']
C += ['tap;R', 'sleep;;1.3', 'expect;kitvis_swings;2;2', 'expect;kitvis_out;0;0.10', 'expect;kitvis_seen;0.12;1']
C += ['cmd;dvor.kit.vis 0', 'tap;LeftMouseButton', 'sleep;;1.2', 'expect;kitvis_swings;2;2', 'expect;kitvis_out;%s;1' % OLD_OUT_MIN, 'cmd;dvor.kit.vis 1']
C += ['tap;Two', 'sleep;;0.9', 'tap;LeftMouseButton', 'sleep;;1.0', 'expect;kitvis_swings;3;3', 'expect;kitvis_out;0;0.04', 'expect;kitvis_seen;0.2;1']
C += ['cmd;dvor.give.akm 30 60', 'sleep;;0.1', 'expect;gun_equip_t;0.05;0.8', 'sleep;;0.7', 'expect;gun_equip_t;1;1', 'expect;gun_view_z;-19;-17',
      'press;LeftMouseButton', 'sleep;;0.35', 'release;LeftMouseButton', 'sleep;;0.6', 'tap;R', 'sleep;;1.0',
      'expect;gun_reload_work;0.95;1', 'expect;gun_view_z;-19;-13', 'expect;gun_view_roll;-32;-22', 'shot;s41c_reload_mid;0.0',
      'sleep;;1.5', 'expect;gun_reload;-0.05;0', 'expect;gun_ammo;30;30', 'expect;gun_view_roll;-3;3', 'expect;gun_reload_work;0;0.01']
C += ['press;LeftMouseButton', 'sleep;;0.3', 'release;LeftMouseButton', 'sleep;;0.6', 'cmd;dvor.gun.anim 0', 'tap;R', 'sleep;;1.05',
      'expect;gun_view_z;-40;-30', 'expect;gun_reload_work;0;0.01', 'sleep;;1.5', 'cmd;dvor.gun.anim 1', 'expect;gun_ammo;30;30', 'end']
write('check', C)
