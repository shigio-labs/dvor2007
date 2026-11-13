from pathlib import Path
import json, re, shutil, html, hashlib, sys
sys.stdout.reconfigure(encoding='utf-8')

root=Path('E:/dvor2007/reports/stage29_prologue')
root.mkdir(parents=True,exist_ok=True)
(root/'images').mkdir(exist_ok=True)
(root/'evidence').mkdir(exist_ok=True)
auto=Path('D:/dvor2007_work/auto')
accept=sorted(auto.glob('s29_acceptance_final_*'))[-1]
visual=auto/'s29_visualD_20261112_002949'
window=sorted(auto.glob('s29_windowsM_*'))[-1]
checks=json.loads((accept/'auto_interact.json').read_text(encoding='utf-8-sig'))
assert checks['fail']==0 and checks['pass']==73
def copy(p,name=None,sub='evidence'):
    target=root/sub/(name or p.name)
    shutil.copy2(p,target)
    return str(target.relative_to(root)).replace('\\','/')
def fig(path,caption,name=None):
    url=copy(path,name,'images')
    return f'<figure><a href="{url}"><img loading="lazy" src="{url}" alt="{html.escape(caption)}"></a><figcaption>{html.escape(caption)}</figcaption></figure>'

groups=[('Кровать → холодильник',7,12),('Холодильник → выход во двор',18,40),
        ('Двор → лавочка → ремонт машины → аптека → магазин',43,63),
        ('Вход в магазин → хлеб → молоко → касса',66,78),
        ('Касса → двор → вход в подъезд',91,102)]
rows=[]
raw=[]
for line in checks['checks']:
    m=re.search(r'PASS (\d+)_route_(\S+) distance_m=([\d.]+) seconds=([\d.]+)',line)
    if m:raw.append(dict(step=int(m[1]),name=m[2],meters=float(m[3]),seconds=float(m[4])))
for label,start,end in groups:
    subset=[r for r in raw if start<=r['step']<=end]
    rows.append(dict(route=label,meters=round(sum(r['meters'] for r in subset),2),seconds=round(sum(r['seconds'] for r in subset),2)))
(root/'evidence/routes.json').write_text(json.dumps({'method':'Actual XY pawn displacement, ordinary W walking at 320 cm/s; no teleport, no sprint. Active walking time excludes dialogue, doors, checkout and screenshot pauses.','groups':rows,'segments':raw},ensure_ascii=False,indent=2),encoding='utf8')
table=''.join(f'<tr><td>{r["route"]}</td><td>{r["meters"]:.1f} м</td><td>{r["seconds"]:.1f} с</td></tr>' for r in rows)
evidence=[]
for path,name in [(accept/'auto_interact.json','acceptance.json'),(visual/'auto_interact.json','visual.json'),
                  (window/'auto_interact.json','windows.json'),
                  (Path('E:/dvor2007/fix/s29_story_walk.txt'),'walk_steps.txt'),
                  (auto/'s29/player_skeleton_repair.json','player_skeleton_repair.json'),
                  (Path('D:/dvor2007_work/logs/build_stage29_assetrepair_20261112_005529.txt'),'build.txt')]:
    evidence.append(copy(path,name))
for tag,folder in [('acceptance',accept),('windows',window)]:
    log=Path('D:/dvor2007_work/logs')/('auto_'+folder.name+'.log')
    evidence.append(copy(log,tag+'.log'))

before=Path('C:/Users/pauul/AppData/Local/Temp')
cash=fig(before/'codex-clipboard-2d42e483-019f-4d8d-bbf8-03daaebbaded.png','До: монитор и кассовые блоки проходят через продавщицу.','checkout_before.png')
cash+=fig(visual/'s29_10_cashier_rear.png','После: рабочее место и техника находятся перед Сашей; сзади остаётся свободное место.','checkout_after.png')
shelf=fig(before/'codex-clipboard-1f82b6e6-0077-46cc-a7e6-f669095c5b8a.png','До: полки без опор выглядят зависшими.','shelf_before.png')
shelf+=fig(visual/'s29_11_shelf.png','После: стойки, основание, задняя стенка и ценниковые рейки поддерживают полки.','shelf_after.png')
story=''.join(fig(accept/name,caption) for name,caption in [
 ('story00_wake.png','Начало: игрок просыпается в своей комнате.'),
 ('story01_empty_fridge.png','Открытие холодильника даёт задачу купить продукты.'),
 ('story02_neighbours.png','Две пожилые соседки на лавочке; рядом с ними звучит текстовая реплика.'),
 ('story03_repair.png','Соседи ремонтируют колесо; домкрат, инструменты и запаска рядом.'),
 ('story04_pharmacy.png','Аптека: белая вывеска с красными буквами, зелёные рамы и жалюзи.'),
 ('story05_greeting.png','Магазин и приветствие Саши.'),
 ('story06_bread.png','Хлеб выбирается с полки клавишей E.'),
 ('story08_checkout.png','Саша сканирует товары; покупка использует корзину и кошелёк.'),
 ('story09_appointment.png','Диалог о пиве и фильме. Хлеб и молоко стоят 39 рублей; остаток — 161.'),
 ('story10_encounter.png','Четыре фурри появляются только при возвращении в подъезд.'),
 ('story11_turn.png','Реплика героя и поворот группы к нему.'),
 ('story12_attack.png','Енот подходит и наносит удар.'),
 ('story13_end.png','Затемнение завершает заказанный отрезок.')])
windows=fig(window/'s29_window0_final.png','Житель за окном: первый момент.')+fig(window/'s29_window0_motion.png','Та же игровая камера спустя четыре секунды; положение жителя изменилось.')
faces=fig(auto/'s29/face_profile_before.png','Исходный профиль модели — технический рендер Blender, не игровой кадр.')+fig(auto/'s29/generated/face_profile_after.png','Исправленный профиль — технический рендер Blender, не игровой кадр.')

# Verify both working copies rather than silently syncing unrelated source files.
src=Path('E:/dvor2007/Dvor2007/Source/Dvor2007');mirror=Path('C:/Users/pauul/source/Dvor2007')
names=['DvorPrologue.h','DvorPrologue.cpp','DvorCharacter.h','DvorCharacter.cpp','DvorShop.cpp','DvorHUD.cpp','DvorAutoPilot.cpp','DvorAssetRepair.h','DvorAssetRepair.cpp']
hashes=[]
for name in names:
    a=hashlib.sha256((src/name).read_bytes()).hexdigest();b=hashlib.sha256((mirror/name).read_bytes()).hexdigest()
    hashes.append({'file':name,'sha256_E':a,'sha256_C':b,'same':a==b})
assert all(row['same'] for row in hashes),hashes
(root/'evidence/source_hashes.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')

page=f'''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Двор 2007 — игровой пролог, этап 29</title>
<style>body{{margin:0;background:#151915;color:#e6e4da;font:17px/1.65 system-ui,"Segoe UI",sans-serif}}main{{max-width:1200px;margin:auto;padding:48px 24px}}h1{{font-size:38px;line-height:1.15}}h2{{margin-top:48px;font-size:26px}}h3{{font-size:20px}}a{{color:#e7c993}}.eyebrow{{color:#b6bdab;font-size:13px;letter-spacing:2px}}.lead{{font-size:22px;max-width:900px}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}}figure{{margin:0 0 24px;background:#202620}}img{{display:block;width:100%;height:auto}}figcaption{{padding:12px 16px;font-size:14px;color:#c6cabf}}table{{width:100%;border-collapse:collapse}}td,th{{padding:12px;text-align:left;border-bottom:1px solid #454c40}}.pass{{padding:16px 20px;background:#293e2a;border-left:3px solid #c4d4a7}}code{{overflow-wrap:anywhere;color:#d6c49d}}.note{{color:#b4b9ae}}@media(max-width:750px){{.grid{{grid-template-columns:1fr}}h1{{font-size:30px}}}}</style>
<main><div class="eyebrow">DVOR2007 · UNREAL ENGINE 5.8.4 · 12 НОЯБРЯ 2026</div>
<h1>Продукты, разговор с Сашей и возвращение домой</h1>
<p class="lead">Пролог подключён к обычному запуску существующего проекта: от пробуждения на кровати до удара в подъезде и чёрного экрана. Перед возвращением двор мирный.</p>
<p class="pass">Сборка C++: Succeeded. Заключительный проход: <b>{checks['pass']} PASS / {checks['fail']} FAIL</b>. Отдельная визуальная проверка: 27 / 0. Проверка окон: 2 / 0. Это результаты автоматизации и просмотренных кадров, не оценка художественного качества.</p>
<p>Управление: <b>WASD</b> и мышь; <b>E</b> — встать, открыть дверь и холодильник, взять товар, оплатить на кассе; <b>X</b> — вернуть последний товар из корзины. Следуйте задаче слева сверху. В конце — остановка на затемнении; продолжение истории ещё не добавлено.</p>
<h2>Подтверждённые исправления</h2>
<p>Перестроено рабочее место кассира, техника вынесена из тела Саши. Анимация сканирования согласована с высотой прилавка, товар перемещается вместе с рукой. Прикассовые полки получили опоры; хлеб выдвинут перед задней стенкой стеллажа. В аптеке обновлён фасад по присланному примеру.</p>
<div class="grid">{cash}{shelf}</div>
<p class="note">Снимки «до» присланы пользователем. «После» сняты в игре. Ракурсы различаются; изображения не дорисовывались.</p>
<h2>Как проходит история</h2>
<p>Открытие пустого холодильника запускает поход за хлебом и молоком. Во дворе сидят две соседки, двое мужчин заняты машиной и ходят прохожие. Все девять боевых врагов отключены на мирном отрезке. Саша приветствует игрока, пробивает его настоящую корзину и напоминает о встрече вечером. Оплата и наличие обоих продуктов открывают возвращение домой.</p>
<p>Сцена в подъезде включается один раз после покупок и возвращения с улицы. В ней четыре персонажа, вращающаяся внешняя деталь костюма, реплика «Какого хуя?», поворот группы, подход енота, удар и затемнение. Деталь костюма показана без анатомической или откровенной сцены. Реплики отображаются в нижней панели с именем говорящего и переносом строк.</p>
<div class="grid">{story}</div>
<h2>Окна и жизнь напротив</h2>
<p>Добавлены 23 тёплых окна и три комнаты с движущимися жильцами. Для этих комнат сделаны углубления в конструктивной стене, удалены старые непрозрачные заглушки и внутренняя обшивка трёх фасадных модулей. Размер дома и наружная облицовка сохранены. Проёмы проверены трассировкой; стекло в этих трёх окнах прозрачно.</p>
<div class="grid">{windows}</div>
<h2>Лицо Саши</h2>
<p>Сохранены её модель, скелет и текстуры. Локально изменены 54 вершины носа: кончик выдвинут примерно на 5,5 мм, переносица — на 2,5 мм. Это небольшая коррекция формы. Фотореалистичное сходство с портретом, качественные волосы и лицевая мимика пока не достигнуты.</p>
<div class="grid">{faces}</div>
<h2>Маршрут обычной ходьбой</h2>
<p>Тест управлял персонажем через ходьбу и повороты, без телепортации и спринта. Измерена сумма реальных перемещений по XY; вертикальная составляющая лестницы не включена. Скорость проекта — 320 см/с. Время ниже — только движение, без реплик, открытия дверей, оплаты и пауз для снимков.</p>
<table><tr><th>Участок</th><th>Путь</th><th>Движение</th></tr>{table}</table>
<p>Проверены двери, лестница, проходы магазина, добавление двух товаров, чек, остаток денег, договорённость о вечере, отсутствие врагов до сцены, однократное срабатывание встречи и завершение на чёрном экране.</p>
<h2>Пределы текущей версии</h2>
<p>Диалоги текстовые, озвучки и синхронизации губ ещё нет. Соседи и постановочные анимации остаются прототипом, а не финальными персонажами. Аптека получила фасад; её внутренний торговый зал здесь не создавался. Пролог заканчивается после удара. Старый боевой режим доступен отдельно через <code>-DvorSandbox</code>.</p>
<p>В отдельном осмотре окон при резком переносе камеры на площадку повторилось предупреждение VSM о переполнении очереди теней для мешей без Nanite. В полном проходе обычной ходьбой его не было; оптимизация этой зоны остаётся отдельной задачей.</p>
<h2>Применение и восстановление</h2>
<p>Изменения сохранены в <code>E:\\dvor2007\\Dvor2007</code>, основные карты — <code>L_Dvor2007_P</code>, <code>L_Flat</code>, <code>L_Courtyard</code>, <code>L_ShopInterior</code>. Новые материалы, модели и анимации находятся в <code>/Game/Dvor2007/Prologue29</code>. Изменённые исходники на E и в <code>C:\\Users\\pauul\\source\\Dvor2007</code> совпадают по SHA-256.</p>
<p>Резервная копия до этапа: <code>D:\\dvor2007_work\\backups\\stage29_pre_20261111_221239</code>. В ней Source, Config, Maps и Sasha. Отдельно сохранён исходный <code>SK_Player_Skeleton_pre_linkup.uasset</code>. При восстановлении закрыть игру и редактор, вернуть карты и исходники соответствующего этапа, затем пересобрать. Не смешивать старые карты с новой сюжетной логикой. Новые ассеты можно оставить неиспользуемыми.</p>
<p>У игрока исправлено несовпадение корня Armature между моделью и скелетом; в новом запуске прежнее предупреждение не повторилось. Для освобождения диска C кэш AssetRegistry перенесён на D с junction на старом месте, три старых файла NVIDIA DXCache сохранены в <code>D:\\dvor2007_work\\cache\\stage29_shader_stash</code>; исходные игровые ассеты не удалялись.</p>
<p>Запуск: <code>D:\\dvor2007_work\\play_dvor2007.bat</code>. Сценарии проверки и правки: <code>E:\\dvor2007\\fix\\s29_*</code>.</p>
<h2>Проверяемые данные</h2><ul>{''.join(f'<li><a href="{e}">{e.split("/")[-1]}</a></li>' for e in evidence)}
<li><a href="evidence/routes.json">Замеры каждого отрезка</a></li><li><a href="evidence/source_hashes.json">Совпадение исходников</a></li></ul>
</main></html>'''
(root/'index.html').write_text(page,encoding='utf8')
print(json.dumps({'report':str(root/'index.html'),'pass':checks['pass'],'fail':checks['fail'],'routes':rows},ensure_ascii=False,indent=2))
