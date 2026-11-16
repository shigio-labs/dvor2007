# Stage 42 (the yard outbreak): step files.
#   python s42_steps.py ->
#     interact_steps_s42_outbreak.txt   the regression scenario "outbreak" (run with -DvorStory -DvorStoryJump=yard)
#     interact_steps_s42_views.txt      the same views filmed for the report; run it twice:
#                                       with  -ExecCmds="dvor.outbreak 0"  (the yard as it was) and without (the outbreak)
#     interact_steps_s42_chase.txt      the first scene filmed from the entrance (frames for a looping clip)
#   also moves the «НЯ!» pick-up of the stage 36 yard test from the tasting table to the crates by the delivery van.
# The yard (top view, s42_top): the road runs along X, Y from -4146 to -3652; the hero's door is at 494,-4430; the parked
# row stands north of the road at Y -3481 (van -1681, sedan -1155, Volga -601, Moskvich -67); the car with the alarm
# stands on the road's south edge at -150,-4042.
import io, os

OUT = os.path.dirname(os.path.abspath(__file__))
HEAD = ['warm', 'cmd;DisableAllScreenMessages', 'press;E', 'release;E', 'wait_stand']
# the van «каблучок» stands at -1681,-3481 (yaw 0); its crates lie on the road side, 165 cm from its middle
VAN_TP = 'tp;100;-1681;-3820;90'


def write(name, lines):
    p = os.path.join(OUT, 'interact_steps_%s.txt' % name)
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print(p, len(lines))


L = ['# stage 42: the outbreak in the yard - the set is there, a neighbour is caught before the hero and gets up as a furry,',
     '# the crates of the delivery van give «НЯ!», the fire and the cordon answer when the hero comes near'] + HEAD + [
    # the yard is built 1.3 s after the jump; the first neighbour starts 1.1 s later and runs 16 metres in about 3 s
    'sleep;;2.0', 'expect;story_stage;16;16', 'expect;horde_active;1;1',
    'expect;outbreak_built;1;1', 'expect;outbreak_fires;3;3', 'expect;outbreak_wrecks;4;4', 'expect;outbreak_blankets;5;8', 'expect;outbreak_barriers;5;5',
    'expect;outbreak_floodlights;2;2', 'expect;outbreak_alarms;1;1', 'expect;outbreak_navblocks;4;4', 'expect;outbreak_van;1;1', 'expect;outbreak_firelight;40;900',
    # the first wave of the horde waits for the scene
    'expect;horde_waves;0;0',
    'look;;118;2', 'shot;s42_00_exit;0.3', 'sleep;;1.5', 'expect;outbreak_scenes;1;1', 'expect;outbreak_victims;1;1', 'shot;s42_01_chase;0.0',
    'sleep;;5.0', 'expect;outbreak_caught;1;1', 'shot;s42_02_caught;0.0',
    'sleep;;7.5', 'expect;outbreak_converted;1;1', 'expect;horde_waves;1;2', 'shot;s42_03_converted;0.0',
    '# the car that burns: the loudspeaker has a word for it',
    'tp;100;-67;-3900;90', 'look;;90;8', 'sleep;;1.2', 'expect;outbreak_fire_dist;0;700', 'shot;s42_04_fire;0.0',
    '# the crates of the delivery van; coming here starts the second pair',
    VAN_TP, 'sleep;;0.5', 'expect;horde_stand_dist;0;240', 'expect;horde_stand_left;6;6', 'shot;s42_05_van;0.0',
    'tap;E', 'sleep;;0.25', 'expect;horde_stand_taken;1;1', 'expect;horde_stand_left;5;5',
    'expect;outbreak_scenes;2;2', 'sleep;;4.0', 'expect;outbreak_victims;2;2', 'look;;185;0', 'shot;s42_06_second;0.0',
    '# the cordon',
    'tp;100;1380;-3900;0', 'look;;0;4', 'sleep;;1.0', 'expect;outbreak_cordon_dist;0;600', 'shot;s42_07_cordon;0.0',
    'expect;horde_announcements;2;14', 'expect;horde_high;0;0',
    'end']
write('s42_outbreak', L)

# frames for the report: the same standing points with the yard as it was and with the outbreak; the horde is held back
# (one fighter at most) so the views stay clear
V = ['# stage 42 views: run with -ExecCmds="dvor.outbreak 0" for "was", with "dvor.outbreak.scenes 0" for the set alone'] + HEAD + [
    'cmd;dvor.horde.max 0', 'sleep;;1.6',
    'look;;118;2', 'shot;s42v_exit;0.6', 'look;;20;2', 'shot;s42v_east;0.8',
    'sleep;;7.0',
    'tp;100;180;-3960;135', 'look;;135;-2', 'shot;s42v_fire;1.4',
    'tp;100;-67;-3920;90', 'look;;90;10', 'shot;s42v_fire_near;1.2',
    'tp;100;-800;-3900;233', 'look;;233;-14', 'shot;s42v_blanket;1.2',
    'tp;100;-1380;-3960;150', 'look;;150;-4', 'shot;s42v_van;1.4',
    'tp;100;1250;-3950;0', 'look;;0;3', 'shot;s42v_cordon;1.4',
    'tp;100;520;-4090;8', 'look;;8;1', 'shot;s42v_cordon_far;1.4',
    'tp;100;540;-3730;-28', 'look;;-28;-5', 'shot;s42v_crash;1.4',
    'tp;100;1500;-4200;185', 'look;;185;0', 'sleep;;1.5', 'measure_start;yard_along', 'sleep;;5.0', 'measure_stop',
    'tp;100;-1500;-3700;0', 'look;;0;2', 'sleep;;1.5', 'measure_start;yard_long', 'sleep;;5.0', 'measure_stop',
    'tp;100;180;-3960;135', 'look;;135;-2', 'sleep;;1.5', 'measure_start;yard_fire', 'sleep;;5.0', 'measure_stop',
    'end']
write('s42_views', V)

# the first scene from the entrance: a burst of frames for a looping clip (the world slowed down while filming)
C = ['# stage 42: the first chase seen from the entrance'] + HEAD + [
    'cmd;dvor.horde.max 0', 'sleep;;1.3', 'look;;112;0', 'sleep;;1.3', 'cmd;dvor.time 0.4'] + [
    'shot;s42c_%02d;0.0' % (i + 1) for i in range(44)] + ['cmd;dvor.time 1', 'sleep;;1.0', 'shot;s42c_after;0.0',
    'sleep;;6.5', 'shot;s42c_converted;0.0', 'end']
write('s42_chase', C)

# the stage 36 yard test takes its «НЯ!» from the crates by the van now
p = os.path.join(OUT, 'interact_steps_s36_yard.txt')
s = io.open(p, encoding='utf-8').read()
if 'tp;200;-1250;-4020;-90' in s:
    s = s.replace('# the tasting table\ntp;200;-1250;-4020;-90', '# the crates of the delivery van (stage 42: they replace the tasting table)\n' + VAN_TP)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('yard test moved to the van')
# ... and hears more from the loudspeaker (the outbreak has its own lines)
s = io.open(p, encoding='utf-8').read()
if 'expect;horde_announcements;1;9' in s:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s.replace('expect;horde_announcements;1;9', 'expect;horde_announcements;1;16'))
    print('yard test: more announcements allowed')

# the slide test of stage 36 ran east from 300,-3900 - into the car that now stands crashed in the road; it runs west on
# the far half of the road instead
p = os.path.join(OUT, 'interact_steps_s36_slip.txt')
s = io.open(p, encoding='utf-8').read()
if 'tp;200;300;-3900;0' in s:
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s.replace('tp;200;300;-3900;0', 'tp;200;250;-3740;180'))
    print('slip test turned west')
