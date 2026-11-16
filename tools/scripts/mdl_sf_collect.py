# Model sourcing: moves the GLB files downloaded from Sketchfab (they land in D:\dvor2007_work\megascans, the folder the
# browser pane saves to) into D:\dvor2007_work\models\dl\sf\<key>\ and writes models\dl\sf_manifest.json with the
# author, licence and address of each (CC-BY needs the credit).   python -I mdl_sf_collect.py
import glob, io, json, os, re, shutil, sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = r'D:\dvor2007_work\models'
SRC = r'D:\dvor2007_work\megascans'
FILES = {
    'zaz_-_968__lowpoly.glb': 'car_zaz968', 'pirozhok_scan_retopo_free_scan.glb': 'car_izh_scan', 'good_old_niva.glb': 'car_niva2', 'lada_niva.glb': 'car_niva',
    'lada_2107.glb': 'car_lada2107', 'vaz-2104_free.glb': 'car_vaz2104', 'azlh-2140_sl_moskvich.glb': 'car_moskvich', 'gaz_24_volga.glb': 'car_volga24',
    'daewoo_-_nexiacielo.glb': 'car_nexia', 'old_soviet_bench_rework.glb': 'bench_soviet', 'trash_can.glb': 'trash_containers', 'modular_shelves.glb': 'shop_shelves',
    'cash_register.glb': 'shop_cash', 'soviet_old_tin_cans_milk_meat_fish.glb': 'goods_tins', 'food_pack_made_in_ussr.glb': 'goods_ussr',
    'soviet_furniture_pack_lowpoly.glb': 'furniture_pack', 'soviet_fridge_zil_moskva.glb': 'fridge_zil', 'old_soviet_gas_stove.glb': 'stove_soviet',
    'abandoned_soviet_garages_pack_game-ready.glb': 'garages', 'russian_entrance_door.glb': 'entrance_door', 'abandoned_street_lights_pack.glb': 'street_lights',
    'akm__free_lowpoly.glb': 'akm', 'switchboard_ussr.glb': 'switchboard', 'display_case_for_groceries.glb': 'shop_display', 'old_soviet_chair.glb': 'chair_soviet',
}
batch = []
for f in glob.glob(os.path.join(ROOT, 'api', 'sf_batch*.json')):
    batch += json.load(io.open(f, encoding='utf-8'))
meta = {b['key']: b for b in batch}
mp = os.path.join(ROOT, 'dl', 'sf_manifest.json')
man = {m['key']: m for m in json.load(io.open(mp, encoding='utf-8'))} if os.path.exists(mp) else {}
for name, key in FILES.items():
    src = os.path.join(SRC, name)
    dst_dir = os.path.join(ROOT, 'dl', 'sf', key)
    dst = os.path.join(dst_dir, name)
    if os.path.exists(src):
        os.makedirs(dst_dir, exist_ok=True)
        shutil.move(src, dst)
    if os.path.exists(dst):
        b = meta.get(key, {})
        man[key] = {'key': key, 'src': 'sf', 'id': b.get('uid'), 'name': b.get('name'), 'author': b.get('author'), 'author_url': b.get('author_url'), 'license': 'CC-BY 4.0',
                    'url': b.get('url'), 'file': dst, 'bytes': os.path.getsize(dst)}
    else:
        print('missing', name)
json.dump(list(man.values()), io.open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('sketchfab files', len(man), 'MB', round(sum(m['bytes'] for m in man.values()) / 1048576.0))
