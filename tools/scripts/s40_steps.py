# Этап 40: делает файлы шагов автотеста (тестовая площадка на дороге вдоль дома: герой, перед ним фурри).
#   python -I s40_steps.py           -> scripts\interact_steps_s40_*.txt
# Запускать с  -DvorStory -DvorStoryJump=yard
import io
import os

OUT = r'D:\dvor2007_work\scripts'
HERO = (950, -3700)          # герой на дороге, смотрит на юг (yaw -90)
HEAD = ['warm', 'cmd;DisableAllScreenMessages', 'press;E', 'release;E', 'wait_stand', 'sleep;;4.6',
        'tp;100;%d;%d;-90' % HERO, 'look;;-90;-4', 'sleep;;1.0', 'cmd;dvor.gore.severchance 0']


def cam(side=1, dist=150, back=380, height=105, fov=50, ev='1.5'):
    """Камера сбоку от пары: side=1 с востока (+X)."""
    my = HERO[1] - dist * 0.5
    return 'worldcam;%s;%d;%d;%d;%d %d 88 %d' % (ev, HERO[0] + side * back, my, height, HERO[0], my, fov)


def shots(prefix, n):
    return ['shot;%s_%02d;0.0' % (prefix, i + 1) for i in range(n)]


def burst(prefix, n, scale=0.35):
    return ['cmd;dvor.time %s' % scale] + shots(prefix, n) + ['cmd;dvor.time 1']


def reset(species, dist=150, gap=110):
    return ['view_player', 'tp;100;%d;%d;-90' % HERO, 'look;;-90;-4', 'cmd;dvor.hero.health 100', 'cmd;dvor.anim.duel %s %d %d' % (species, dist, gap), 'sleep;;2.2']


def write(name, lines):
    p = os.path.join(OUT, 'interact_steps_s40_%s.txt' % name)
    io.open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print(p, len(lines))


# ---- проба: лиса бьёт, получает, падает (новая система)
L = ['# s40 probe: one fox on the test stage - two strikes, a light hit, a heavy hit, a death. -DvorStory -DvorStoryJump=yard'] + HEAD
L += reset('fox') + [cam(), 'sleep;;0.6', 'cmd;dvor.anim.do jab'] + burst('p_jab', 16)
L += ['sleep;;1.6', 'cmd;dvor.hero.health 100', 'cmd;dvor.anim.do hook'] + burst('p_hook', 20)
L += ['sleep;;1.6', 'cmd;dvor.anim.hit 12 front 20'] + burst('p_hitl', 10)
L += ['sleep;;1.2', 'cmd;dvor.anim.hit 34 front 20'] + burst('p_hith', 12)
L += ['sleep;;1.4', 'cmd;dvor.anim.hit 300 front 20'] + burst('p_death', 22) + ['sleep;;2.5', 'shot;p_death_end;0.0']
L += ['cmd;dvor.anim.report', 'view_player', 'end']
write('probe', L)

# ---- проверка для регрессии («strikes»): удары, реакции, падения и спринт с автоматическими проверками
L = ['# s40 strikes: the move library on the test stage - blows land on the hero, hits get a reaction, deaths start as a recorded',
     '# fall and end lying, the charge is a sprint; then the same with the old clips for comparison. -DvorStory -DvorStoryJump=yard'] + HEAD
L += ['expect;moves_sets;7;300']
L += reset('fox,hare,cat') + [cam(), 'cmd;dvor.anim.report reset', 'cmd;dvor.anim.do', 'sleep;;2.4', 'cmd;dvor.hero.health 100', 'cmd;dvor.anim.do', 'sleep;;2.4']
L += ['shot;s40s_new_stage;0.0', 'expect;moves_strikes:DvorDuel;6;6', 'expect;moves_blows:DvorDuel;6;6', 'expect;moves_pawgap:DvorDuel;0;30', 'cmd;dvor.anim.report']
L += ['cmd;dvor.anim.hit 12 front 20', 'sleep;;1.2', 'expect;moves_reacts:DvorDuel;3;3', 'cmd;dvor.anim.hit 34 back 20', 'sleep;;1.5', 'expect;moves_reacts:DvorDuel;6;6']
L += ['cmd;dvor.anim.hit 300 front 20', 'sleep;;5.0', 'shot;s40s_new_dead;0.0', 'expect;moves_deaths:DvorDuel;3;3', 'expect;moves_fall:DvorDuel;100;1500',
      'expect;moves_hips:DvorDuel;-40;50', 'cmd;dvor.anim.report']
L += ['# ---------- the old clips: the same stage, for the numbers of the report', 'cmd;dvor.anim.moves 0']
L += reset('fox,hare,cat') + [cam(), 'cmd;dvor.anim.report reset', 'cmd;dvor.anim.do', 'sleep;;2.4', 'cmd;dvor.hero.health 100', 'cmd;dvor.anim.do', 'sleep;;2.4']
L += ['shot;s40s_old_stage;0.0', 'expect;moves_strikes:DvorDuel;0;0', 'expect;moves_blows:DvorDuel;6;6', 'cmd;dvor.anim.report']
L += ['cmd;dvor.anim.hit 300 front 20', 'sleep;;5.0', 'shot;s40s_old_dead;0.0', 'expect;moves_deaths:DvorDuel;0;0', 'expect;moves_hips:DvorDuel;-40;60', 'cmd;dvor.anim.report',
      'cmd;dvor.anim.moves 1']
L += ['# ---------- the bottle throw and the slam are recorded moves too'] + reset('cat', 600) + ['cmd;dvor.anim.report reset', 'cmd;dvor.anim.do throw', 'sleep;;3.2',
      'expect;moves_specials:DvorDuel;1;1'] + reset('bear', 170) + ['cmd;dvor.anim.do slam', 'sleep;;3.4', 'expect;moves_specials:DvorDuel;1;1', 'cmd;dvor.anim.report',
      'cmd;dvor.anim.duel off', 'view_player', 'tp;100;950;-3450;-90', 'look;;-90;-4', 'sleep;;0.5']
L += ['# ---------- the charge is a sprint', 'cmd;dvor.anim.parade 700 0 1400 310 280', 'sleep;;3.0', 'cmd;dvor.anim.report reset', 'sleep;;6.0',
      'expect;anim_sprint:parade;0.3;1', 'cmd;dvor.anim.report', 'end']   # the foot-slide meter needs a flat foot, a sprint lands on the toes: no reading to check
write('strikes', L)

# ---- взгляд на подбор удара по дистанции: хук со 150 см, джеб со 140
L = ['# s40 fit: the hook from 150 cm and the jab from 140 cm, new system. -DvorStory -DvorStoryJump=yard'] + HEAD
L += reset('fox', 150) + [cam(), 'sleep;;0.6', 'cmd;dvor.anim.do hook'] + burst('f_hook', 24)
L += ['sleep;;1.5'] + reset('fox', 140) + [cam(dist=140), 'sleep;;0.6', 'cmd;dvor.anim.do jab'] + burst('f_jab', 16)
L += ['sleep;;1.5'] + reset('bear', 160) + [cam(dist=160), 'sleep;;0.6', 'cmd;dvor.anim.do charged'] + burst('f_charged', 36)
L += ['sleep;;1.5'] + reset('cat', 130) + [cam(dist=130), 'sleep;;0.6', 'cmd;dvor.anim.do scratch'] + burst('f_scratch', 30)
L += ['cmd;dvor.anim.report', 'view_player', 'end']
write('fit', L)


# ---- ролики «было | стало» для отчёта: один и тот же случай со старыми клипами и с библиотекой движений
def pair(name, species, dist, what, frames, wide=False, lead='sleep;;0.6', scale=0.35):
    """what: команда, которая запускает действие (для старой системы имя удара ничего не значит)."""
    out = []
    for mode in (0, 1):
        c = cam(dist=dist, back=560, height=130, fov=55) if wide else cam(dist=dist)
        out += ['cmd;dvor.anim.moves %d' % mode] + reset(species, dist) + [c, lead, what] + burst('c_%s_%d' % (name, mode), frames, scale) + ['sleep;;1.6']
    return out


def death_cam(dist=150):
    # падает назад, от героя: камера смотрит туда, куда оно ляжет
    my = HERO[1] - dist - 140
    return 'worldcam;1.5;%d;%d;%d;%d %d 70 %d' % (HERO[0] + 620, my + 60, 150, HERO[0], my, 55)


def death_pair(name, species, hits, frames):
    out = []
    for mode in (0, 1):
        out += ['cmd;dvor.anim.moves %d' % mode] + reset(species, 150) + [death_cam(), 'sleep;;0.6']
        for h in hits[:-1]:
            out += ['cmd;dvor.anim.hit %s' % h, 'sleep;;1.3']
        out += ['cmd;dvor.anim.hit %s' % hits[-1]] + burst('c_%s_%d' % (name, mode), frames, 0.35) + ['sleep;;2.6', 'shot;c_%s_%d_end;0.0' % (name, mode)]
    return out


ONLY = [n for n in os.environ.get('S40_ONLY', '').split(',') if n]   # переснять только часть случаев: S40_ONLY=hit_heavy,hit_back


def want(name):
    return not ONLY or name in ONLY


L = ['# s40 clips: strikes, reactions and deaths, each with the old clips and then with the move library. -DvorStory -DvorStoryJump=yard'] + HEAD + ['sleep;;6.0']
for args in [('fox_hook', 'fox', 150, 'cmd;dvor.anim.do hook', 38), ('fox_jab', 'fox', 140, 'cmd;dvor.anim.do jab', 30),
             ('bear_charged', 'bear', 165, 'cmd;dvor.anim.do charged', 50, True), ('cat_scratch', 'cat', 135, 'cmd;dvor.anim.do scratch', 46),
             ('hare_cross', 'hare', 130, 'cmd;dvor.anim.do cross', 40), ('hit_heavy', 'fox', 150, 'cmd;dvor.anim.hit 34 front 20', 24),
             ('hit_back', 'hyena', 150, 'cmd;dvor.anim.hit 34 back 20', 24), ('hit_head', 'raccoon', 150, 'cmd;dvor.anim.hit 12 front 62', 20)]:
    if want(args[0]):
        L += pair(*args)
for args in [('death_front', 'fox', ['60 front 20', '34 front 20'], 38), ('death_back', 'hare', ['60 front 20', '34 back 20'], 38),
             ('death_light', 'raccoon', ['70 front 20', '25 front 62'], 38)]:
    if want(args[0]):
        L += death_pair(*args)
L += ['cmd;dvor.anim.moves 1', 'cmd;dvor.anim.duel off', 'view_player']
# рывок: было - ускоренный бег (этап 39), стало - спринт
for sp in ('fox', 'bear'):
    if not want('sprint_' + sp):
        continue
    for mode in (0, 1):
        L += ['view_player', 'tp;100;950;-3250;-90', 'look;;-90;-4', 'cmd;dvor.anim.sprint %d' % mode, 'cmd;dvor.anim.parade 700 0 1400 510 280 %s' % sp, 'sleep;;5.0',
              'worldcam;1.5;900;-3290;85;900 -3760 88 50', 'wait_near;Parade_%s;600;-3760;60' % sp] + burst('c_sprint_%s_%d' % (sp, mode), 24, 0.3)
L += ['cmd;dvor.anim.sprint 1', 'view_player', 'end']
write('clips_part' if ONLY else 'clips', L)

# ---- галерея: каждый удар каждого вида в момент, когда лапа приходит в героя (только новая система)
GAL = [('fox', 'jab', 140), ('fox', 'cross', 125), ('fox', 'hook', 150), ('fox', 'straight', 140),
       ('hare', 'jab', 140), ('hare', 'cross', 125), ('hare', 'straight', 140), ('hare', 'lefthook', 140),
       ('hyena', 'hook', 150), ('hyena', 'scratch', 130), ('hyena', 'lefthook', 140), ('hyena', 'cross', 125),
       ('cat', 'scratch', 130), ('cat', 'jab', 140), ('cat', 'cross', 125),
       ('skunk', 'scratch', 130), ('skunk', 'cross', 125), ('skunk', 'lefthook', 140),
       ('raccoon', 'jab', 140), ('raccoon', 'cross', 125), ('raccoon', 'scratch', 130),
       ('bear', 'charged', 165), ('bear', 'lefthook', 165), ('bear', 'cross', 150)]
L = ['# s40 gallery: every strike of every species at the moment its paw lands (the move library). -DvorStory -DvorStoryJump=yard'] + HEAD + ['sleep;;6.0']
for sp, mv, dist in GAL:
    wide = sp == 'bear'
    c = cam(dist=dist, back=560, height=130, fov=55) if wide else cam(dist=dist)
    L += reset(sp, dist) + [c, 'sleep;;0.5', 'cmd;dvor.time 0.3', 'cmd;dvor.anim.do %s' % mv, 'wait_blow;DvorDuel;0.012', 'shot;g_%s_%s;0.0' % (sp, mv), 'cmd;dvor.time 1', 'sleep;;1.2']
# бросок бутылки и удар медведя сверху: без таймера удара, по времени замаха
L += reset('cat', 420) + [cam(dist=420, back=620, height=140, fov=58), 'sleep;;0.5', 'cmd;dvor.anim.do throw', 'sleep;;0.62', 'shot;g_cat_throw;0.0', 'sleep;;2.0']
L += reset('bear', 170) + [cam(dist=170, back=560, height=130, fov=55), 'sleep;;0.5', 'cmd;dvor.anim.do slam', 'sleep;;0.74', 'shot;g_bear_slam;0.0', 'sleep;;2.0']
L += ['cmd;dvor.anim.report', 'cmd;dvor.anim.duel off', 'view_player', 'end']
write('gallery', L)

# ---- настоящая драка: первая волна орды добегает до героя и бьёт его; замер, где была лапа в момент удара
for mode in (0, 1):
    L = ['# s40 horde: the first wave of the yard horde reaches the hero and fights him (he only stands); where the paw is when a blow lands.',
         '# -DvorStory -DvorStoryJump=yard', 'warm', 'cmd;DisableAllScreenMessages', 'cmd;dvor.anim.moves %d' % mode, 'press;E', 'release;E', 'wait_stand', 'sleep;;4.6']
    for i in range(30):
        L += ['cmd;dvor.hero.health 100', 'sleep;;1.6']
        if i in (5, 9):
            L += ['worldcam;1.5;900;-4150;260;', 'shot;s40h_%d_%d;0.0' % (mode, i), 'view_player']
    L += ['cmd;dvor.anim.report', 'enemy_log', 'end']
    write('horde_%s' % ('new' if mode else 'old'), L)

# ---- глазами героя: те же удары, попадание и падение от первого лица
L = ['# s40 fp: strikes, a hit and a death seen through the hero\'s eyes (the move library). -DvorStory -DvorStoryJump=yard'] + HEAD + ['sleep;;6.0']
for sp, mv, dist in [('fox', 'hook', 150), ('fox', 'jab', 140), ('bear', 'charged', 165), ('cat', 'scratch', 130), ('hare', 'cross', 125), ('hyena', 'lefthook', 140)]:
    L += reset(sp, dist) + ['sleep;;0.5', 'cmd;dvor.time 0.3', 'cmd;dvor.anim.do %s' % mv, 'wait_blow;DvorDuel;0.012', 'shot;fp_%s_%s;0.0' % (sp, mv), 'cmd;dvor.time 1', 'sleep;;1.2']
L += reset('fox', 150) + ['sleep;;0.5', 'cmd;dvor.time 0.3', 'cmd;dvor.anim.hit 34 front 20', 'sleep;;0.35', 'shot;fp_hit_1;0.0', 'sleep;;0.5', 'shot;fp_hit_2;0.0', 'cmd;dvor.time 1', 'sleep;;1.4']
L += ['cmd;dvor.time 0.3', 'cmd;dvor.anim.hit 300 front 20', 'sleep;;0.5', 'shot;fp_death_1;0.0', 'sleep;;0.9', 'shot;fp_death_2;0.0', 'sleep;;1.2', 'shot;fp_death_3;0.0', 'cmd;dvor.time 1',
      'sleep;;2.0', 'shot;fp_death_4;0.0', 'cmd;dvor.anim.duel off', 'end']
write('fp', L)

# ---- пинок: фурри стоит спиной к ограде у дома, герой бьёт ногой (клавиша Q); затем пинок на ровном месте
def kick_case(name, hero_y, frames):
    my = hero_y - 75
    out = ['view_player', 'tp;100;950;%d;-90' % hero_y, 'look;;-90;-4', 'cmd;dvor.hero.health 100', 'cmd;dvor.anim.duel fox 140', 'sleep;;2.2',
           'worldcam;1.5;%d;%d;110;950 %d 88 55' % (950 + 430, my - 60, my - 60), 'sleep;;0.5', 'cmd;dvor.time 0.35', 'tap;Q']
    return out + shots('k_%s' % name, frames) + ['cmd;dvor.time 1', 'sleep;;1.5', 'enemy_log']


L = ['# s40 kick: the hero kicks a furry that stands with its back to the fence by the house, then one on open ground. -DvorStory -DvorStoryJump=yard'] + HEAD + ['sleep;;6.0']
L += kick_case('wall', -3990, 30) + kick_case('wall2', -4040, 30) + kick_case('floor', -3700, 26)
L += ['cmd;dvor.anim.report', 'cmd;dvor.anim.duel off', 'view_player', 'end']
write('kick', L)

# ---- поскальзывание: фурри на площадке теряет опору (та же поза, что при пинке в стену)
L = ['# s40 slip: a furry of the test stage loses its feet as on a pool of blood. -DvorStory -DvorStoryJump=yard'] + HEAD + ['sleep;;6.0']
for k in (1, 2):
    L += reset('fox' if k == 1 else 'hare', 260) + [cam(dist=260, back=470, height=110, fov=55), 'sleep;;0.5', 'cmd;dvor.time 0.35', 'cmd;dvor.anim.slip'] + shots('s_slip%d' % k, 34) + ['cmd;dvor.time 1', 'sleep;;1.5']
L += ['cmd;dvor.anim.duel off', 'view_player', 'end']
write('slip', L)
