# -*- coding: utf-8 -*-
"""Stage 18 / flat pass 4: TV faces the room, bathroom door veneer, fridge cleanup, bathroom tiles, save."""
import unreal

LOG.clear()
A = flat()
P = {label(a): a for a in all_actors('L_Dvor2007_P')}
SURF = '/Game/Dvor2007/Materials/Master/M_Dvor_Surface'

tv = A.get('TV_OnDresser')
if tv:
    sb = A['S16K_Mesh_Sideboard']
    sbo, sbe = bb(sb)
    place(tv, 768, -4770, sbo.z + sbe.z, yaw=90)
    to, te = bb(tv)
    place(A['S13_TV_Lace'], to.x, to.y, to.z + te.z, yaw=0)

skin_door('S9_Door_Bathroom', 'S17_DoorSkin_Bathroom', MESHY + 'DoorsInterior/veneer_80s/SM_veneer_80s', 80.0, 200.0, False, False, 0.01, 2.0)

# S17B blender fridge (sunk 22 cm, plain box) -> replaced by the textured pack fridge
for n in ('S17B_Fridge_Body', 'S17B_Fridge_DoorSkin'):
    if P.get(n):
        EAS.destroy_actor(P[n]); log('DEL', n)
destroy([a for n, a in A.items() if n.startswith('S12_Food_')], 'food inside the closed fridge pokes through the door')

# bathroom: square tiles on walls / floor (Poly Haven CC0 set already in the project)
T = '/Game/Dvor2007/Textures/CC0/PH_square_tiles/PH_square_tiles_'
tiles = {'BaseTex': unreal.load_asset(T + 'Albedo'), 'RoughTex': unreal.load_asset(T + 'Rough'), 'NormalTex': unreal.load_asset(T + 'Normal')}
TT = '/Game/Dvor2007/Textures/CC0/PH_terrazzo_tiles/PH_terrazzo_tiles_'
terr = {'BaseTex': unreal.load_asset(TT + 'Albedo'), 'RoughTex': unreal.load_asset(TT + 'Rough'), 'NormalTex': unreal.load_asset(TT + 'Normal')}
TILE_TINT = (0.78, 0.86, 0.9, 1)   # faded pale blue-white, typical 2007 khrushchyovka bathroom
for lbl, til, texs, tint in [('S9_Bath_WestTile', (2.5, 2.6), tiles, TILE_TINT), ('S9_Bath_EastTile', (2.5, 2.6), tiles, TILE_TINT),
                             ('S9_Bath_BackTile', (2.9, 2.6), tiles, TILE_TINT), ('S9_Bath_TileFloor', (2.9, 2.5), terr, (0.8, 0.78, 0.74, 1))]:
    a = A.get(lbl)
    if not a:
        continue
    m = mi('MI_S18_Bath_' + lbl.split('_')[-1], '/Game/Dvor2007/Materials/S18', SURF, tex=texs,
           scal={'RoughMin': 0.15, 'RoughMax': 0.55, 'Specular': 0.5, 'WetResponse': 0.0},
           vec={'Tiling': (til[0], til[1], 0, 0), 'Tint': tint})
    a.static_mesh_component.set_material(0, m)
    log('tiles', lbl)

saved = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log('saved dirty packages', saved)
result = {'log': LOG}
