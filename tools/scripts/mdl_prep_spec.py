# Stage 43: writes the spec for mdl_prep.py (which models of the first batch, how each is sized and split).
#   python -I mdl_prep_spec.py   -> D:\dvor2007_work\models\prep_spec.json
import glob, io, json, os, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\dvor2007_work\models'
MS = r'D:\dvor2007_work\megascans'
sf = {m['key']: m['file'] for m in json.load(io.open(os.path.join(ROOT, 'dl', 'sf_manifest.json'), encoding='utf-8'))}


def ms(stem):
    g = glob.glob(os.path.join(MS, stem + '_*_high.glb'))
    return g[0] if g else None


def ph(aid):
    g = glob.glob(os.path.join(ROOT, 'dl', 'ph', aid, '*.gltf'))
    return g[0] if g else None


CAR = {'decimate': 120000}
items = [
    # ---- cars (Sketchfab, CC-BY): the length is the real one of the car
    {'key': 'car_zaz968', 'src': sf.get('car_zaz968'), 'pieces': [{'id': '', 'long_cm': 377, 'long_x': True}], **CAR},
    {'key': 'car_izh_scan', 'src': sf.get('car_izh_scan'), 'pieces': [{'id': '', 'long_cm': 413, 'long_x': True}], **CAR},
    {'key': 'car_niva', 'src': sf.get('car_niva'), 'pieces': [{'id': '', 'long_cm': 374, 'long_x': True}], **CAR},
    {'key': 'car_niva2', 'src': sf.get('car_niva2'), 'pieces': [{'id': '', 'long_cm': 374, 'long_x': True}], **CAR},
    {'key': 'car_lada2107', 'src': sf.get('car_lada2107'), 'pieces': [{'id': '', 'long_cm': 415, 'long_x': True}], **CAR},
    {'key': 'car_vaz2104', 'src': sf.get('car_vaz2104'), 'pieces': [{'id': '', 'long_cm': 412, 'long_x': True}], **CAR},
    {'key': 'car_moskvich', 'src': sf.get('car_moskvich'), 'pieces': [{'id': '', 'long_cm': 425, 'long_x': True}], **CAR},
    {'key': 'car_volga24', 'src': sf.get('car_volga24'), 'pieces': [{'id': '', 'long_cm': 474, 'long_x': True}], **CAR},
    {'key': 'car_nexia', 'src': sf.get('car_nexia'), 'pieces': [{'id': '', 'long_cm': 448, 'long_x': True}], **CAR},
    # ---- yard
    {'key': 'bench_soviet', 'src': sf.get('bench_soviet'), 'pieces': [{'id': '', 'long_cm': 230, 'long_x': True}]},
    {'key': 'trash_containers', 'src': sf.get('trash_containers'), 'pieces': [{'id': 'a', 'nodes': ['^group$'], 'height_cm': 118}, {'id': 'b', 'nodes': ['^group1$'], 'scale': 0.9}, {'id': 'c', 'nodes': ['^group2$'], 'scale': 0.9}]},
    {'key': 'garages', 'src': sf.get('garages'), 'pieces': [{'id': 'a', 'nodes': ['^garage$', '^bolts$', '^Dveri$', '^krusha$']}, {'id': 'b', 'nodes': ['^garage_1$']}, {'id': 'c', 'nodes': ['^garage_3$']}, {'id': 'd', 'nodes': ['^garage_4$']}]},
    {'key': 'entrance_door', 'src': sf.get('entrance_door'), 'pieces': [{'id': '', 'height_cm': 207}]},
    {'key': 'ms_bench', 'src': ms('urban_japanese_street_bench_wood_worn_01'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_tree_pruned', 'src': ms('pruned_tree')},
    {'key': 'ph_street_lamp', 'src': ph('street_lamp_02')},
    {'key': 'ph_picnic_table', 'src': ph('wooden_picnic_table')},
    {'key': 'ph_aircon', 'src': ph('exterior_aircon_unit')},
    {'key': 'ph_power_box', 'src': ph('power_box_01')},
    {'key': 'ph_tyre', 'src': ph('old_tyre')},
    # ---- the outbreak set
    {'key': 'ms_chassis_burned', 'src': ms('industrial_junkyard_vehicle_chassis_burned_01'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_barrier', 'src': ms('concrete_barrier'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ph_barrier', 'src': ph('concrete_road_barrier'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_cone', 'src': ms('traffic_cone')},
    {'key': 'ph_flood', 'src': ph('flood_lights'), 'pieces': [{'id': 'tripod', 'nodes': ['^flood_lights_standing_double_a']}, {'id': 'tripod_b', 'nodes': ['^flood_lights_standing_double_b']}, {'id': 'floor', 'nodes': ['^flood_lights_floor_double_a']}]},
    {'key': 'ph_generator', 'src': ph('portable_generator')},
    {'key': 'ph_megaphone', 'src': ph('Megaphone_01')},
    {'key': 'ms_tarp', 'src': ms('wrinkled_tarp'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_crate', 'src': ms('plastic_crate'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_boxes', 'src': ms('cardboard_boxes_pack'), 'pieces': [{'id': '%d' % i, 'nodes': ['_LOD0_TIER1_00%d$' % i]} for i in range(7)]},
    {'key': 'ph_box', 'src': ph('cardboard_box_01')},
    {'key': 'ms_bags', 'src': ms('trash_bag_pack'), 'pieces': [{'id': '%d' % i, 'nodes': ['_LOD0_TIER1_00%d$' % i]} for i in range(4)]},
    # ---- flat and stairwell
    {'key': 'ms_desk', 'src': ms('urban_office_equipment_desk_wood_large_01'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ph_desk_metal', 'src': ph('metal_office_desk'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_chair', 'src': ms('urban_office_equipment_chair_mixed_old_01')},
    {'key': 'chair_soviet', 'src': sf.get('chair_soviet'), 'pieces': [{'id': '', 'height_cm': 92}]},
    {'key': 'furniture_pack', 'src': sf.get('furniture_pack'), 'exclude': ['^Plane_7$'],
     'pieces': [{'id': 'a', 'nodes': ['^Cube\\.001_2$']}, {'id': 'b', 'nodes': ['^Cube\\.002_3$']}, {'id': 'c', 'nodes': ['^Cube\\.003_0$']}, {'id': 'd', 'nodes': ['^Cube\\.005_5$']}, {'id': 'e', 'nodes': ['^Cube\\.007_6$']}, {'id': 'f', 'nodes': ['^Cube_4$']}]},
    {'key': 'ms_dresser', 'src': ms('residential_europeanrural_furniture_dresser_wood_02'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'fridge_zil', 'src': sf.get('fridge_zil'), 'pieces': [{'id': '', 'height_cm': 142}]},
    {'key': 'stove_soviet', 'src': sf.get('stove_soviet')},
    {'key': 'ph_stove', 'src': ph('electric_stove')},
    {'key': 'ms_radiator', 'src': ms('industrial_abandonedfactory_radiator_metal_rusted'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_railing', 'src': ms('industrial_abandonedfactory_railing_metal_modular'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ms_rug', 'src': ms('historic_bazaar_rug_fabric_old_02'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'switchboard', 'src': sf.get('switchboard')},
    # ---- shop
    {'key': 'shop_shelves', 'src': sf.get('shop_shelves'), 'unit': 0.01, 'pieces': [{'id': '', 'long_x': True}]},
    # the same model taken apart: it is modular (an upright section, a short one, a shelf board) - the shop's gondolas are built from these
    {'key': 'shop_gondola', 'src': sf.get('shop_shelves'), 'unit': 0.01,
     'pieces': [{'id': 'base', 'nodes': ['^shelf_Base_Expo$']}, {'id': 'short', 'nodes': ['^shelf_Base_shortexp$']}, {'id': 'board', 'nodes': ['^shelf_piece_exp003$']}]},
    {'key': 'ph_shelves', 'src': ph('steel_frame_shelves_03'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'shop_cash', 'src': sf.get('shop_cash'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ph_cashregister', 'src': ph('CashRegister_01')},
    {'key': 'shop_display', 'src': sf.get('shop_display'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ph_lights', 'src': ph('mounted_fluorescent_lights'), 'pieces': [{'id': '', 'nodes': ['^mounted_fluorescent_lights_a']}]},
    {'key': 'goods_tins', 'src': sf.get('goods_tins'), 'pieces': [{'id': 'fish_a', 'nodes': ['^Fish00_can$'], 'long_cm': 10.2}, {'id': 'fish_b', 'nodes': ['^Fish01_can$'], 'long_cm': 10.2},
                                                                 {'id': 'meat', 'nodes': ['^Meat_can$'], 'long_cm': 8.4}, {'id': 'milk', 'nodes': ['^Milk_can$'], 'long_cm': 7.5}]},
    {'key': 'goods_ussr', 'src': sf.get('goods_ussr'), 'unit': 0.01, 'pieces': [{'id': 'buckwheat', 'nodes': ['^grechka_low$']}, {'id': 'rice', 'nodes': ['^Rice$']}, {'id': 'can_a', 'nodes': ['^kons$']},
                                                                               {'id': 'can_b', 'nodes': ['^kons001$']}, {'id': 'can_c', 'nodes': ['^kons002$']}]},
    {'key': 'ms_bread_black', 'src': ms('black_bread'), 'pieces': [{'id': '', 'long_x': True}]},
    {'key': 'ph_bleach', 'src': ph('bleach_bottle')},
    {'key': 'ph_cleaner', 'src': ph('multi_cleaner_5_litre')},
    {'key': 'ph_wine', 'src': ph('wine_bottles_01'), 'pieces': [{'id': 'a', 'nodes': ['bordeaux']}, {'id': 'b', 'nodes': ['alsace']}, {'id': 'c', 'nodes': ['burgundy']}, {'id': 'd', 'nodes': ['champagne']}]},
    # ---- in the hands
    {'key': 'akm', 'src': sf.get('akm'), 'pieces': [{'id': '', 'long_cm': 88, 'long_x': True}]},
]
bad = [i['key'] for i in items if not i.get('src') or not os.path.exists(i['src'])]
items = [i for i in items if i['key'] not in bad]
json.dump({'out': os.path.join(ROOT, 'ready'), 'items': items}, io.open(os.path.join(ROOT, 'prep_spec.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('items', len(items), 'missing sources', bad)
