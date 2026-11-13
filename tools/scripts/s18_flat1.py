# -*- coding: utf-8 -*-
"""Stage 18 / flat pass 1: delete junk duplicates, rebuild the desk, fix sunk/floating props.
Run inside the live editor via dvor_agent_tools.run_python_file (s18_lib already loaded)."""
import re
import unreal

LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


def flat():
    return {label(a): a for a in all_actors('L_Flat')}


def destroy(acts, why):
    acts = [a for a in acts if a]
    if not acts:
        return 0
    names = sorted(label(a) for a in acts)
    for a in acts:
        EAS.destroy_actor(a)
    log('DEL %d (%s): %s' % (len(names), why, ', '.join(names[:12]) + (' ...' if len(names) > 12 else '')))
    return len(names)


def show(a, on=True):
    a.set_actor_hidden_in_game(not on)
    a.set_is_temporarily_hidden_in_editor(False)
    try:
        a.set_editor_property('hidden', not on)
    except Exception:
        pass
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        c.set_visibility(on, False)
        c.set_hidden_in_game(not on)
    # editor-only hide flag lives on the actor as bHiddenEd
    try:
        a.set_editor_property('hidden_ed', not on) if hasattr(a, 'hidden_ed') else None
    except Exception:
        pass


def bb(a):
    o, e = a.get_actor_bounds(False, False)
    return o, e


def place(a, x, y, zb, yaw=None, pitch=0.0, roll=0.0, scale=None):
    """Rotate, then move so the bounds centre is at (x, y) and the bounds bottom at zb."""
    if a is None:
        log('MISSING actor for place', x, y, zb)
        return
    if scale is not None:
        a.set_actor_scale3d(V(*scale) if isinstance(scale, (tuple, list)) else V(scale, scale, scale))
    r = a.get_actor_rotation()
    a.set_actor_rotation(R(pitch, r.yaw if yaw is None else yaw, roll), False)
    o, e = bb(a)
    loc = a.get_actor_location()
    nl = V(loc.x + (x - o.x), loc.y + (y - o.y), loc.z + (zb - (o.z - e.z)))
    a.set_actor_location(nl, False, False)
    o2, e2 = bb(a)
    log('PUT %-26s c=(%.0f,%.0f) z=[%.1f..%.1f] yaw=%.0f size=(%.0f,%.0f,%.0f)' % (label(a), o2.x, o2.y, o2.z - e2.z, o2.z + e2.z, a.get_actor_rotation().yaw, 2 * e2.x, 2 * e2.y, 2 * e2.z))


def set_xform(a, loc, rot, scl=None):
    a.set_actor_location(loc, False, False)
    a.set_actor_rotation(rot, False)
    if scl is not None:
        a.set_actor_scale3d(scl)


A = flat()

# ---------------------------------------------------------------- 1. junk / duplicates
by_folder = {}
for a in all_actors('L_Flat'):
    by_folder.setdefault(str(a.get_folder_path()), []).append(a)

for f in ['Flat/Stage16H/Room', 'Flat/Stage16H/Posters', 'Flat/Stage16K/Posters', 'Flat/Stage16J', 'Stage10/Fridge',
          'Stage10/Curtains', 'Yard/Stage16H/PodyezdDecals', 'Dvor2007/Opening/Opening/Bed']:
    destroy(by_folder.get(f, []), 'folder ' + f)

A = flat()
rx_del = [r'^Books_Left_\d$', r'^Books_Stack_\d$', r'^CRT_Monitor_OLD', r'^CeilingLamp$', r'^Chair_Desk$', r'^DeskLamp$',
          r'^Hall_Coat$', r'^Hall_CoatRail$', r'^WallClock(_part\d+)?$', r'^S13_Room_Chandelier', r'^S9_Kitchen_CeilingLamp$',
          r'^S12_Hall_(Box\d|Broom|Clock|Wardrobe)$', r'^S16K_Mesh_Books$', r'^Radiator_Fin_\d\d$', r'^Poster_Band$',
          r'^S9_Hall_Boots$', r'^K_BathDoor', r'^Bookshelf$', r'^S13_Hall_Phone', r'^S16K_Skirting_\d$', r'^S16K_Cornice_\d$',
          r'^Dresser(_part\d+)?$']
dl = [a for n, a in A.items() if any(re.match(p, n) for p in rx_del)]
destroy(dl, 'junk/dup by label')

A = flat()

# ---------------------------------------------------------------- 2. desk (bedroom, window wall)
DESK_Z = 756.0
top = A.get('Desk_Top'); legl = A.get('Desk_LegL')
if top:
    # free the radiator (ends at x=590): desk top x 594..788
    top.set_actor_scale3d(V(1.94, 0.8, 0.04))
    place(top, 691, -4545, 752)
if legl:
    place(legl, 598, -4545, 680)

place(A.get('S16K_Mesh_Keyboard'), 720, -4563, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_MousePad'), 765, -4568, DESK_Z, yaw=8)
pad_top = bb(A['S16K_Mesh_MousePad'])[0].z  # mouse sits on the pad centre (pad is a thin mat)
place(A.get('S16K_Mesh_Mouse'), 766, -4570, DESK_Z + 0.4, yaw=10)
place(A.get('S16K_Mesh_SpeakerL'), 684, -4532, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_SpeakerR'), 754, -4532, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_DeskLamp'), 778, -4534, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_DeskBooks_R'), 611, -4571, DESK_Z, yaw=-6, pitch=0, roll=0)
place(A.get('S16K_Mesh_DeskBooks_L'), 611, -4571, DESK_Z + 18.0, yaw=12, pitch=0, roll=0)
place(A.get('S16K_Mesh_HDDClosed'), 610, -4543, DESK_Z, yaw=15)
place(A.get('S16K_Mesh_HDDOpen'), 628, -4545, DESK_Z, yaw=-10)
place(A.get('S16K_Mesh_Floppies'), 633, -4570, DESK_Z, yaw=20)
place(A.get('S16K_Mesh_CDs'), 657, -4527, DESK_Z, yaw=5)
place(A.get('S16K_Mesh_Ashtray'), 655, -4562, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_Mug'), 676, -4574, DESK_Z, yaw=40)
place(A.get('S16K_Mesh_Jewels'), 676, -4551, DESK_Z, yaw=-12)
place(A.get('S16K_Mesh_Beer0'), 693, -4549, DESK_Z, yaw=0)
place(A.get('S16K_Mesh_Phone'), 745, -4582 + 6, DESK_Z, yaw=-25)
place(A.get('S16K_Mesh_Soda'), 783, -4572, DESK_Z, yaw=0)
# floor under / around the desk
place(A.get('S16K_Mesh_PCTower'), 614, -4548, 680.0, yaw=0)
place(A.get('S16K_Mesh_PowerStrip'), 660, -4522, 680.0, yaw=0)
place(A.get('S16K_Mesh_Beer1'), 640, -4528, 680.0, yaw=0)            # empty bottle standing under the desk
place(A.get('S16K_Mesh_Beer2'), 708, -4600, 680.0, yaw=35)            # lying bottle by the chair
place(A.get('S16K_Mesh_Papers'), 676, -4528, 680.0, yaw=0)             # crumpled papers under the desk
# chair: body + its separate front-left leg share one pivot
chair = A.get('S16K_Mesh_Chair'); cleg = A.get('S16K_Mesh_ChairLeg')
if chair:
    chair.set_actor_rotation(R(0, 90, 0), False)
    l = chair.get_actor_location()
    chair.set_actor_location(V(l.x, l.y, 680.0), False, False)
    place(chair, 712, -4622, 680.0, yaw=90)
    if cleg:
        set_xform(cleg, chair.get_actor_location(), chair.get_actor_rotation(), chair.get_actor_scale3d())
        show(cleg, True)
        log('chair leg follows chair', r1(cleg.get_actor_location()))

# desk-lamp lights to the new lamp head
lamp = A.get('S16K_Mesh_DeskLamp')
if lamp:
    o, e = bb(lamp)
    head = V(o.x, o.y - e.y * 0.6, o.z + e.z * 0.7)
    sp = A.get('LGT_DeskLamp_Spot'); bo = A.get('LGT_DeskLamp_Bounce')
    if sp:
        sp.set_actor_location(head, False, False)
        sp.set_actor_rotation(R(-70, -100, 0), False)
    if bo:
        bo.set_actor_location(V(o.x - 40, o.y - 30, DESK_Z + 25), False, False)
    log('desk lamp head', r1(head))
LOG_FLAT1 = list(LOG)
result = {'n_log': len(LOG)}
