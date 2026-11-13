# -*- coding: utf-8 -*-
"""Stage 18 / podyezd pass 1: remove the floating/duplicate junk, hang the Meshy podyezd props properly,
re-skin the street door on its hinge, and put the user's decals on the walls."""
import unreal

LOG.clear()
C = {label(a): a for a in all_actors('L_Courtyard')}
P = {label(a): a for a in all_actors('L_Dvor2007_P')}
MESHY = '/Game/Dvor2007/ThirdParty/Meshy/'
S18M = '/Game/Dvor2007/Materials/S18/'

# ---------------------------------------------------------------- import number decals (cropped from the user's atlases)
NUM = import_dir(r'D:\dvor2007_work\assets\s18_decals\imp', '/Game/Dvor2007/Decals/Podyezd', lambda f: True)
for n, t in NUM.items():
    DECAL_MI[n] = mi('MI_S18_Dec_' + n, '/Game/Dvor2007/Materials/S18', '/Game/Dvor2007/Materials/Master/M_Dvor_Decal',
                     tex={'DecalTex': t}, scal={'Opacity': 1.0, 'Roughness': 0.85})

# ---------------------------------------------------------------- delete junk
dl = []
for n, a in C.items():
    if n.startswith('S16K_PodDecal_'):
        dl.append(a)                                    # projected onto the floor outside the door
    elif n.startswith('S12_Graf_') and n not in ('S12_Graf_Note_Cat', 'S12_Graf_Note_Trash', 'S12_Graf_Note_Repair'):
        dl.append(a)                                    # flat black text planes -> replaced by the user's decals
    elif n.startswith('S10_Mailbox_') or (n.startswith('S10_Apt') and n.endswith('_Txt')) or n.startswith('S10_FloorSign_'):
        dl.append(a)                                    # cube mailboxes + TextRender numbers (NOT the neighbour doors)
    elif n.startswith('S16G_Door_podyezd_steel_intercom_') or n in ('S16G_Door_apt_dermantin_2', 'S16G_Door_apt_cheap_steel_3'):
        dl.append(a)                                    # static/hidden door skins (street door is re-skinned on its hinge)
    elif n.startswith('S10_Yard_ElCabinet'):
        dl.append(a)                                    # cube cabinet on the facade -> Meshy meter box
destroy(dl, 'podyezd junk')
C = {label(a): a for a in all_actors('L_Courtyard')}

# ---------------------------------------------------------------- Meshy props (pivot: back-centre-bottom, body extends +Y local)
def wall_prop(lbl, mesh, wall, along, zb, level='L_Courtyard', folder='Podyezd/S18/Props'):
    a = C.get(lbl)
    if a is None:
        LES.set_current_level_by_name(level)
        a = EAS.spawn_actor_from_object(unreal.load_asset(mesh), V(0, 0, 0), R(0, 0, 0))
        a.set_actor_label(lbl)
    a.set_folder_path(folder)
    a.set_actor_scale3d(V(1, 1, 1))
    side, plane = wall
    yaw = {'W': -90.0, 'E': 90.0, 'N': 180.0, 'S': 0.0}[side]   # local +Y -> room side
    a.set_actor_rotation(R(0, yaw, 0), False)
    if side in ('W', 'E'):
        a.set_actor_location(V(plane, along, zb), False, False)
    else:
        a.set_actor_location(V(along, plane, zb), False, False)
    o, e = bb(a)
    log('PROP %-26s %s x[%d..%d] y[%d..%d] z[%d..%d]' % (lbl, side, o.x - e.x, o.x + e.x, o.y - e.y, o.y + e.y, o.z - e.z, o.z + e.z))
    return a

wall_prop('S16K_PodProp_Mailbox', MESHY + 'Podyezd/mailbox_grey_3x4/mailbox_grey_3x4/StaticMeshes/SM_mailbox_grey_3x4', ('W', 400.0), -4770, 100)
wall_prop('S16K_PodProp_EPanel', MESHY + 'Podyezd/epanel_grey_conduits/epanel_grey_conduits/StaticMeshes/SM_epanel_grey_conduits', ('W', 400.0), -4600, 118)
wall_prop('S18_PodProp_EPanelOlive_N680', MESHY + 'Podyezd/epanel_olive_2door/epanel_olive_2door/StaticMeshes/SM_epanel_olive_2door', ('N', -5116.0), 712, 735)
wall_prop('S18_PodProp_MeterBox_N400', MESHY + 'Podyezd/meterbox_window/meterbox_window/StaticMeshes/SM_meterbox_window', ('N', -5116.0), 455, 560)
wall_prop('S18_PodProp_MeterBox_Facade', MESHY + 'Podyezd/meterbox_window/meterbox_window/StaticMeshes/SM_meterbox_window', ('S', -4500.0), 712, 120)
note = C.get('S12_Graf_Note_Cat')
if note:     # was under the new e-panel
    l = note.get_actor_location(); note.set_actor_location(V(l.x, -4685, 150), False, False)

# ---------------------------------------------------------------- street door: Meshy intercom door on the hinge (persistent level)
door = P.get('Door_Entrance')
if door:
    LES.set_current_level_by_name('L_Dvor2007_P')
    sk = P.get('S18_DoorSkin_Entrance')
    if sk is None:
        sk = EAS.spawn_actor_from_object(unreal.load_asset(MESHY + 'Doors/podyezd_steel_intercom/SM_podyezd_steel_intercom'), door.get_actor_location(), door.get_actor_rotation())
        sk.set_actor_label('S18_DoorSkin_Entrance')
        sk.set_folder_path('Stage17/DoorSkins')
    P['S18_DoorSkin_Entrance'] = sk
    skin_door('Door_Entrance', 'S18_DoorSkin_Entrance', MESHY + 'Doors/podyezd_steel_intercom/SM_podyezd_steel_intercom', 126.0, 215.0, True, True, 1.0, 0.0)
LES.set_current_level_by_name('L_Courtyard')

# ---------------------------------------------------------------- decals (projection along local X into the wall)
WALL = {'W': (400.0, 180.0), 'E': (800.0, 0.0), 'N': (-5116.0, 90.0), 'S': (-4500.0, -90.0), 'Sin': (-4516.0, 90.0),
        'B': (-5600.0, 90.0)}


def wall_decal(lbl, mi_name, wall, along, z, size, roll=0.0, depth=8.0):
    a = C.get(lbl)
    plane, yaw = WALL[wall]
    if wall in ('W', 'E'):
        loc = V(plane, along, z)
    else:
        loc = V(along, plane, z)
    if a is None:
        a = EAS.spawn_actor_from_class(unreal.DecalActor, loc, R(0, yaw, roll))
        a.set_actor_label(lbl)
    a.set_actor_location(loc, False, False)
    a.set_actor_rotation(R(0, yaw, roll), False)
    a.set_folder_path('Podyezd/S18/Decals')
    a.decal.set_decal_material(unreal.load_asset(S18M + 'MI_S18_Dec_' + mi_name))
    a.decal.set_editor_property('decal_size', V(depth, size * 0.5, size * 0.5))
    a.decal.set_editor_property('sort_order', 1)
    C[lbl] = a
    return a

D = [
    # lobby (floor 0, ceiling 380)
    ('S18_Dec_Lobby_Spartak', 'marker_spartak_chempion', 'W', -4955, 205, 75),
    ('S18_Dec_Lobby_Vasya', 'chalk_zdes_byl_vasya', 'W', -5060, 115, 55),
    ('S18_Dec_Lobby_Elektrik', 'marker_elektrik_tel', 'W', -4600, 250, 50),
    ('S18_Dec_Lobby_LeakW', 'leak_streaks_water', 'W', -4880, 300, 120),
    ('S18_Dec_Lobby_PeelW', 'peel_paint_green', 'W', -4880, 55, 90),
    ('S18_Dec_Lobby_NeKurit', 'marker_ne_kurit', 'E', -4930, 175, 60),
    ('S18_Dec_Lobby_Lampochka', 'marker_kto_ukral_lampochku', 'E', -5040, 215, 70),
    ('S18_Dec_Lobby_Smudge', 'grime_hand_smudges', 'E', -4745, 125, 70),
    ('S18_Dec_Lobby_PeelE', 'peel_paint_green', 'E', -4610, 45, 80),
    # flights / landings (walls x=400 / x=800, y -5600..-5236)
    ('S18_Dec_Fl1_Tsoi', 'scratch_tsoi_zhiv', 'W', -5355, 320, 70),
    ('S18_Dec_Fl1_KatyaDima', 'marker_katya_dima', 'E', -5360, 330, 70),
    ('S18_Dec_Fl1_Kraz', 'tag_cluster_01_KRAZ', 'E', -5420, 215, 90),
    ('S18_Dec_Fl2_Hearts', 'marker_hearts_arrow', 'W', -5430, 455, 60),
    ('S18_Dec_Fl2_Dvor', 'marker_dvor_2007', 'E', -5400, 470, 70),
    ('S18_Dec_Fl2_Peace', 'spray_peace_sign', 'W', -5320, 600, 55),
    ('S18_Dec_Fl2_Seryoga', 'marker_seryoga_loh', 'E', -5330, 610, 70),
    ('S18_Dec_Fl3_Lena', 'chalk_lena_dura_net', 'W', -5390, 750, 60),
    ('S18_Dec_Fl3_Shumny', 'tag_cluster_02_SHUMNY', 'E', -5410, 750, 90),
    ('S18_Dec_Fl3_Dima', 'scratch_dima_2007', 'W', -5320, 880, 45),
    ('S18_Dec_Fl3_Vorobey', 'tag_cluster_03_VOROBEY', 'E', -5330, 875, 80),
    ('S18_Dec_F540_Rust', 'leak_streaks_rust', 'B', 600, 820, 130),
    ('S18_Dec_F260_PeelOlive', 'peel_paint_olive', 'B', 520, 300, 90),
    ('S18_Dec_N680_Smudge', 'grime_hand_smudges', 'N', 640, 790, 45),
    # floor numbers (stencil) and painted apartment numbers
    ('S18_Dec_FloorNum_1', 'floornum_1', 'E', -5140, 250, 34),
    ('S18_Dec_FloorNum_2', 'floornum_2', 'N', 760, 540, 34),
    ('S18_Dec_FloorNum_3', 'floornum_3', 'N', 760, 820, 34),
    ('S18_Dec_AptNum_03', 'aptnum_03', 'W', -5175, 335, 22),
    ('S18_Dec_AptNum_08', 'aptnum_08', 'N', 560, 615, 22),
    ('S18_Dec_AptNum_11', 'aptnum_11', 'N', 560, 895, 22),
    # street facade next to the door (outside face y=-4500)
    ('S18_Dec_Facade_Dym', 'tag_cluster_04_DYM', 'S', 690, 150, 100),
    ('S18_Dec_Facade_Zhuk', 'tag_cluster_05_ZHUK', 'S', 415, 150, 90),
]
for d in D:
    wall_decal(*d)
log('decals placed', len(D))
# soot around the lobby bulb (projected up onto the lobby ceiling)
soot = C.get('S18_Dec_Lobby_Soot')
if soot is None:
    soot = EAS.spawn_actor_from_class(unreal.DecalActor, V(600, -4760, 380), R(90, 0, 0))
    soot.set_actor_label('S18_Dec_Lobby_Soot')
soot.set_folder_path('Podyezd/S18/Decals')
soot.decal.set_decal_material(unreal.load_asset(S18M + 'MI_S18_Dec_grime_soot_patch'))
soot.decal.set_editor_property('decal_size', V(6, 45, 45))
result = {'log': LOG}
