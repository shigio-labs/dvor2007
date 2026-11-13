from pathlib import Path
import difflib
import hashlib
import html
import json
import shutil

root = Path('E:/dvor2007')
out = root / 'reports/stage32_captive'
out.mkdir(parents=True, exist_ok=True)
src = root / 'Dvor2007/Source/Dvor2007'
mirror = Path('C:/Users/pauul/source/Dvor2007')
backup = Path('D:/dvor2007_work/backups/s32_captive_pre_20261112_053722')
names = ['DvorAutoPilot.cpp', 'DvorCharacter.cpp', 'DvorHands.cpp', 'DvorHands.h',
         'DvorMeleeKit.cpp', 'DvorMeleeKit.h', 'DvorPrologue.cpp', 'DvorPrologue.h']
run_h = Path('D:/dvor2007_work/auto/s32_rock_fightH_20261112_065026')
run_i = Path('D:/dvor2007_work/auto/s32_retry_rightI_20261112_065311')
results = {}
for label, run in [('fight', run_h), ('retry_right', run_i)]:
    results[label] = json.loads((run / 'auto_interact.json').read_text(encoding='utf-8-sig'))
    assert results[label]['fail'] == 0
    shutil.copy2(run / 'auto_interact.json', out / f'{label}.json')

shots = [
    (run_h, 's32_live_02_preparing.png', 'Енот готовит шприц и флакон. Остальные стоят на своих местах.'),
    (run_h, 's32_live_03_falling.png', 'После раскачивания начинается постановочное падение.'),
    (run_h, 's32_live_06_grip.png', 'Герой автоматически берёт ножку, ещё находясь у пола.'),
    (run_h, 's32_live_07_getting_up.png', 'Подъём с ножкой в руке. Враги пока не атакуют.'),
    (run_i, 's32_right_08_control_returned.png', 'Управление вернулось: четыре живых противника, ножка уже в руке.'),
    (run_h, 's32_live_10_cleared.png', 'Бой завершён ударами игрока. Открывается задача выйти из квартиры.'),
]
cards = []
for run, name, caption in shots:
    shutil.copy2(run / name, out / name)
    cards.append(f'<figure><a href="{name}"><img src="{name}" loading="lazy" alt="{html.escape(caption)}"></a><figcaption>{html.escape(caption)}</figcaption></figure>')

patch = []
hashes = {}
for name in names:
    current = (src / name).read_bytes()
    assert current == (mirror / name).read_bytes(), name
    hashes[name] = hashlib.sha256(current).hexdigest()
    old = (backup / 'E_Source/Dvor2007' / name).read_text(encoding='utf-8-sig')
    new = current.decode('utf-8-sig')
    patch.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                   fromfile=f'before/{name}', tofile=f'after/{name}'))
(out / 'source_changes.patch').write_text(''.join(patch), encoding='utf-8')
for name in ['s32_rock_fight_test.txt', 's32_retry_right_test.txt']:
    shutil.copy2(root / 'fix' / name, out / name)
shutil.copy2('D:/dvor2007_work/logs/build_s32.txt', out / 'build.txt')
for stem in ['auto_s32_rock_fightH_20261112_065026', 'auto_s32_retry_rightI_20261112_065311']:
    shutil.copy2(Path('D:/dvor2007_work/logs') / (stem + '.log'), out / (stem + '.log'))

manifest = dict(project=str(root / 'Dvor2007/Dvor2007.uproject'), engine='Unreal Engine 5.8.4',
                backup=str(backup), source=str(src), mirror=str(mirror), sha256=hashes,
                tests={k: dict(pass_count=v['pass'], fail_count=v['fail']) for k,v in results.items()},
                scene_seconds=dict(floor_impact=.72, auto_pickup=1.9, rise_start=2.6,
                                   standing=4.15, gameplay=4.5),
                scope='Apartment captivity, scripted fall, automatic chair-leg pickup, handoff to four-enemy fight')
(out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

page = '''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Двор 2007 — сцена плена</title><style>
body{margin:0;background:#161a19;color:#e6e7e1;font:17px/1.55 system-ui,sans-serif}main{max-width:1140px;margin:auto;padding:40px 24px}h1{font-size:36px;line-height:1.15}h2{margin-top:35px}p{max-width:950px}.muted{color:#b5beb7}.ok{color:#a0d5a3}a{color:#d9c197}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:11px;border-bottom:1px solid #3c4540}th{color:#d9c197}.gallery{display:grid;grid-template-columns:1fr 1fr;gap:22px}figure{margin:0;background:#232a26;border-radius:7px;overflow:hidden}img{display:block;width:100%;height:auto}figcaption{padding:14px;font-size:15px}.links{display:flex;gap:18px;flex-wrap:wrap}@media(max-width:700px){.gallery{grid-template-columns:1fr}h1{font-size:28px}}
</style><main><p class="muted">12 ноября 2026 · Unreal Engine 5.8.4 · существующий проект Dvor2007</p>
<h1>Плен → падение → ножка стула → бой</h1>
<p>Четыре фурри остаются на закреплённых местах. Реплики пленителей в диалоговом окне произносит енот: он переводит взгляд на героя и работает руками со шприцем и флаконом. Трое остальных не патрулируют комнату.</p>
<p>После раскачивания A/D камера и стул проходят заданную траекторию. Герой падает на пол, автоматически берёт отломанную ножку и поднимается. В течение катсцены движение и атаки отключены. Через 4,5 секунды управление возвращается, активируются все четыре противника. Их побеждает игрок.</p>
<h2>Проверка в настоящей игре</h2>
<p class="ok"><strong>Сборка успешна. 70 проверок пройдено, 0 провалено.</strong></p>
<table><tr><th>Сценарий</th><th>Результат</th></tr>
<tr><td>Обычные нажатия A/D → падение влево → автоподбор → полный бой</td><td>36 / 36. Побеждены 4 / 4, здоровье игрока 68.</td></tr>
<tr><td>Ожидание неудачной попытки → повтор → A/D → падение вправо</td><td>34 / 34. Оружие получено, управление восстановлено.</td></tr>
<tr><td>Смещение пленителей до боя</td><td>0 см</td></tr>
<tr><td>Зазор нижней точки сломанного стула над полом</td><td>0,4 см</td></tr>
<tr><td>Смещение центра обломка от исходного места</td><td>95,5 см — остаётся рядом</td></tr>
<tr><td>Минимальная высота камеры при падении</td><td>28,6 см над полом</td></tr>
<tr><td>Автоматический подбор ножки</td><td>Ровно 1 раз; до возврата управления враги не атакуют</td></tr></table>
<p class="muted">Тесты запускались с переходом сразу к плену. Раскачивание и удары — ввод игровых кнопок; для воспроизводимого боя тестовый режим наводил камеру и сближал игрока с целью. Урон, дальность ударов и здоровье не подменялись. Предыдущий путь через магазин в этих двух запусках не перепроверялся. Новая озвучка реплик енота не записывалась.</p>
<h2>Кадры из игры</h2><div class="gallery">''' + ''.join(cards) + '''</div>
<h2>Файлы и обратимость</h2><p>Изменения применены в исходниках на E:, DLL пересобрана. Восемь изменённых файлов перенесены в рабочую копию на C: и сверены по SHA-256. Карты и импортированные модели в этой правке не заменялись.</p>
<p class="muted">Резервная копия: D:\\dvor2007_work\\backups\\s32_captive_pre_20261112_053722</p>
<div class="links"><a href="fight.json">Проверки боя</a><a href="retry_right.json">Проверки повтора</a><a href="build.txt">Сборка</a><a href="source_changes.patch">Изменения кода</a><a href="manifest.json">Пути и контрольные суммы</a></div></main></html>'''
(out / 'index.html').write_text(page, encoding='utf-8')
print(json.dumps({'report':str(out / 'index.html'), 'checks':sum(v['pass'] for v in results.values()),
                  'failures':sum(v['fail'] for v in results.values()), 'mirrored_files':len(hashes)},ensure_ascii=False))
