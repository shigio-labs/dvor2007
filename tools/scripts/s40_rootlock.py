# Этап 40: клипы Quaternius приходят без флага «корневое движение», и корень уезжает вперёд вместе с телом
# (игра же двигает тело сама и играет клипы на месте). Включает флаг у исходных клипов и у перенесённых на виды.
#   D:\dvor2007_work\scripts\run_py.ps1 -Script D:\dvor2007_work\scripts\s40_rootlock.py -Mark S40L_
import unreal

LIB = '/Game/Dvor2007/Anim/Lib'
QSRC = '/Game/Dvor2007/Anim/Src/Quat'
SPECIES = ['bear_v1', 'bear_v2_fursuit', 'cat_v1', 'cat_v2_fursuit', 'fox', 'hare', 'hyena', 'raccoon', 'skunk']
SETS = {
    'UAL1': ['Sprint_Loop', 'Jog_Fwd_Loop', 'Death01', 'Hit_Chest', 'Hit_Head', 'Punch_Cross', 'Punch_Jab', 'Sword_Attack', 'Roll', 'Push_Loop'],
    'UAL2': ['Hit_Knockback', 'Idle_Shield_Break', 'LayToIdle', 'Melee_Hook', 'Melee_Hook_Rec', 'OverhandThrow', 'Zombie_Idle_Loop', 'Zombie_Scratch',
             'Zombie_Walk_Fwd_Loop', 'NinjaJump_Start', 'NinjaJump_Idle_Loop', 'NinjaJump_Land', 'Shield_Dash', 'Sword_Regular_A', 'Sword_Regular_A_Rec',
             'Sword_Regular_B', 'Sword_Regular_B_Rec', 'Sword_Regular_C', 'Sword_Dash'],
}
eal = unreal.EditorAssetLibrary


def log(s):
    unreal.log('S40L_ ' + str(s))


def lock(path):
    a = unreal.load_asset(path)
    if not isinstance(a, unreal.AnimSequence):
        return 0
    if bool(a.get_editor_property('enable_root_motion')):
        return 0
    a.modify()
    a.set_editor_property('enable_root_motion', True)
    eal.save_loaded_asset(a, only_if_is_dirty=False)
    return 1


done = 0
for key, names in SETS.items():
    n = 0
    for name in names:
        n += lock('%s/%s/%s_Standard_RM%s' % (QSRC, key, key, name))
    log('source %s: %d set' % (key, n))
    done += n
for sp in SPECIES:
    n = 0
    for names in SETS.values():
        for name in names:
            n += lock('%s/%s/%s' % (LIB, sp, name))
    log('%s: %d set' % (sp, n))
    done += n
a = unreal.load_asset('%s/fox/Sprint_Loop' % LIB)
log('check fox Sprint_Loop root motion=%s lock=%s' % (a.get_editor_property('enable_root_motion'), a.get_editor_property('root_motion_root_lock')))
log('done %d' % done)
