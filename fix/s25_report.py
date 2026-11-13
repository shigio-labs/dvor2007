from pathlib import Path
import json,re,shutil,html,collections,sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path('D:/dvor2007_work/auto');OUT=ROOT/'s25/report';OUT.mkdir(exist_ok=True)
(OUT/'images').mkdir(exist_ok=True);(OUT/'data').mkdir(exist_ok=True)
BEFORE=ROOT/'s25_beforeperf_20261111_065413'
AFTER=ROOT/'s25_after_vsm_20261111_084357'
TESTS={
 'Маршрут и дверь подъезда':ROOT/'s25_routes_verified_20261111_083517',
 'Предмет, захват, нож, атака машины':ROOT/'s25_mechanics_final_20261111_082011',
 'Тяжёлый бросок, удар предметом, кровь, водитель':ROOT/'s25_physics_verified_20261111_082152',
 'Девять фурри и преследование у подъезда':ROOT/'s25_exit_verified_20261111_082708',
 'Проезд у магазина, торможение, выход':ROOT/'s25_retail_drive2_20261111_082545',
}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
b=read(BEFORE/'auto_interact.json');a=read(AFTER/'auto_interact.json');assert b['settings']==a['settings']
results={n:read(p/'auto_interact.json') for n,p in TESTS.items()}
route=results['Маршрут и дверь подъезда'];legs={}
for check in route['checks']:
 m=re.search(r'route_(\w+) distance_m=([\d.]+) seconds=([\d.]+)',check)
 if m:legs[m[1]]=(float(m[2]),float(m[3]))
loopnames=['yard','yard_west','west_gap','west_corner','store_corner','store','pharmacy','busstop','return1','return2','return3','home']
def sumlegs(names):return tuple(round(sum(legs[n][i] for n in names),2) for i in range(2))
distances=[('Подъезд → магазин',sumlegs(loopnames[:6])),('Магазин → аптека',legs['pharmacy']),('Магазин → остановка, отдельно',legs['store_to_stop']),('Аптека → остановка',legs['busstop']),('Полный круг',sumlegs(loopnames))]
scene=read(ROOT/'s25/scene_after.json');old={x['path']:x for x in read(ROOT/'s25/scene_before.json')}
scale_changes=[x['name'] for x in scene if x['path'] in old and x['scale']!=old[x['path']]['scale']]
repeat=read(ROOT/'s25/repeat_check.json');manifest=read(ROOT/'s25/change_manifest.json');vsm=read(ROOT/'s25/vsm_fix.json')
assert repeat['identical'] and scale_changes==['BusShelter']
nulls=[]
for d in scene:
 if d['hidden']:continue
 for c in d['components']:
  if c['visible'] and ('instances' not in c or c['instances']) and any(x is None for x in c['materials']):nulls.append(d['name'])
final_log=Path('D:/dvor2007_work/logs/auto_'+AFTER.name+'.log').read_text(encoding='utf8',errors='replace')
assert '[VSM] Non-Nanite Marking Job Queue overflow' not in final_log
assert not re.search(r'\b(?:Error|Fatal):',final_log)
summary={'engine':'UE 5.8.4 CL 58902052','map':'/Game/Dvor2007/Maps/L_Dvor2007_P','tests_pass':sum(r['pass'] for r in results.values()),'tests_fail':sum(r['fail'] for r in results.values()),'routes':dict(distances),'walk_speed_cm_s':320,'walk_measurement':route['walk_loop'],'same_capture_settings':True,'before':{n:b[n] for n in ['courtyard','store']},'after':{n:a[n] for n in ['courtyard','store']},'repeat':repeat,'visible_null_material_slots':len(nulls),'scale_changes':scale_changes,'render_warning_reproduced_before_fix':True,'render_warning_absent_final_capture':True,'settings':a['settings'],'source_mirror':read(ROOT/'s25/mirror_sync.json')}
(OUT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
def image(p,caption):
 dest=OUT/'images'/(p.parent.name+'_'+p.name);shutil.copy2(p,dest)
 return f'<figure><a href="images/{dest.name}" target="_blank"><img loading="lazy" src="images/{dest.name}" alt="{html.escape(caption)}"></a><figcaption>{html.escape(caption)}</figcaption></figure>'
def table(headers,rows):return '<div class="table"><table><thead><tr>'+''.join('<th>'+html.escape(str(x))+'</th>' for x in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</tbody></table></div>'
def evidence(p,name):
 dest=OUT/'data'/name;shutil.copy2(p,dest);return f'<a href="data/{name}">{html.escape(name)}</a>'
sections=[]
sections.append('''<h1>Двор 2007 · Stage25</h1><p class="lead">Изменения применены к существующему проекту. Игровые кадры ниже сняты из Standalone; концепты не используются как доказательство результата.</p>
<p>11 ноября 2026. UE 5.8.4, changelist 58902052. Основная карта <code>/Game/Dvor2007/Maps/L_Dvor2007_P</code>; подуровни L_Flat, L_Courtyard и L_ShopInterior. Расстановка сохранена в картах: обычные акторы и ISM; World Partition, External Actors и PCG в этой карте не используются. Изменения выполнены через Unreal MCP, Python редактора и C++; запуск и проверки — через UnrealEditor.exe в режиме игры.</p>
<p>Масштаб: 1 Unreal unit = 1 см, капсула игрока радиусом 34 см и полувысотой 86 см, обычная ходьба 320 см/с. Стартовая квартира и её вход остаются на месте. Масштаб зданий, персонажей и машин сохранён; отдельно исправлен габарит павильона остановки до 2 × 5 × 2,7 м.</p>
<h2>Что применено</h2>
<ul><li>Магазин, его вывески, свет, очередь и точки маршрута перенесены ближе к двору. Аптека и остановка образуют одну короткую торговую улицу. Вывеска: «Сиксеновочка», ниже «могнем всех!».</li>
<li>Перемещены 279 акторов групп и 3646 экземпляров ISM. Внутреннее ядро двора около 52,6 × 45 м; полный короткий круг измерен ходьбой. Дальний фон и существующие гаражи сохранены.</li>
<li>Добавлены 9 голых деревьев, 36 кустарниковых форм, 30 групп травы, 52 участка опавшей листвы, грязные полосы посадок, 4 следа колёс, 16 неоднородных луж, урны, бутылки, бочки, поддон, лавка и детали витрин. Растительность взята из существующих PostSovietWorld/S20 и Megascans Autumn, материалы — Wave2 и проекта.</li>
<li>У 181 существующего компонента деревьев убрана коллизия всей кроны; проход блокируют узкие коллизии стволов. Мелкие ветви, трава и листва не останавливают игрока. Связанный маркер входа Block C, остановочные точки и взаимодействие лавки перенесены вместе с группами.</li>
<li>Добавлены поднятие, бросок и удар свободным предметом, разрушение хрупких предметов, тяжёлый бросок медведя, выход из захвата ножом, атака занятой машины, отрыв водительской двери, дым повреждённого двигателя, кровь на движущемся кузове и два вида камеры с видимым водителем.</li></ul>
<p>В проекте обнаружено 5032 ассета реестра. Использованы готовые модели девяти фурри с разными скелетными мешами и ролями, финальный игрок, Matiz, Meshy Room, SovietKitchen, PostSovietWorld и уже импортированные материалы. Крупные плагины и покупки не потребовались.</p>''')
sections.append('<h2>Подтверждённые дефекты</h2>'+table(['Объект / причина','Исправление'],[
 ('K_Partition_A, B, Top и K_Wall_E: назначен MI_Col_S7_KitchenPaint вместо обоев','Назначены M_S16K_WpBeige_XZ / YZ по плоскости стены. Сравнение ниже.'),
 ('Витрины магазина закрывали сплошные кубы, названные рамами','Исходные рамы сохранены в Archive/S25; поставлены отдельные планки, перемещены поверхности витрин.'),
 ('Свет магазина: значения в канделах давали пересвет','Локальные источники переведены в люмены: вход 420, интерьер 330; ограничены радиусы и рассеяние.'),
 ('Новые лужи: Surface material был назначен DecalActor','Использованы предназначенные для этого masked planes с прежними материалами луж.'),
 ('Кириллица TextRender не отображалась выбранным шрифтом','Вывески набраны Arial в собственные текстуры. Чужие игровые кадры не импортировались как текстуры.'),
 ('VSM: переполнение очереди крупными non-Nanite модулями','191 непрозрачный компонент зданий / 1461 экземпляр используют отдельную копию Cube с Nanite. Стекло и настройки качества сохранены.'),
 ('Knife03 пересчитывал физику при загрузке','Ассет пересохранён через редактор, исходник сохранён в резервной копии.')])+
f'<p>В видимых компонентах аудита: {len(nulls)} пустых слотов материалов. Это проверка ссылок, а не утверждение о фотореализме каждого материала. Светлый глухой фасад не был автоматически признан потерянной текстурой. Итоговый запуск не содержит Error/Fatal и предупреждения очереди VSM. Служебные предупреждения TEDS и отсутствующего Recast при завершении остаются; враги используют собственную навигацию, проверенную игровым прогоном.</p>'+
'<p>Решение для крупных модулей соответствует рекомендациям <a href="https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-shadow-maps-in-unreal-engine">Epic о Nanite и VSM</a>. Предупреждения не отключались.</p>')
sections.append('<h2>Реальные кадры до / после</h2><p>Одинаковые точки камеры, 1280 × 720, D3D12, RTX 4070, Lumen с аппаратной трассировкой, VSM и Nanite. Отдельные неподвижные машины и погода могут отличаться между запусками. Нажатие открывает оригинальный PNG.</p>')
for name,caption in [('s25_01_courtyard','Двор от подъезда'),('s25_02_reverse','Обратный вид двора'),('s25_03_store','Место магазина'),('s25_04_quiet','Участок между домами'),('s25_00_wall','Обои у прохода на кухню')]:
 sections.append('<h3>'+caption+'</h3><div class="pair">'+image(BEFORE/(name+'.png'),'До · '+caption)+image(AFTER/(name+'.png'),'После · '+caption)+'</div>')
sections.append('<h2>Текущая планировка</h2><p>Вид сверху показывает фактическую карту, включая оставшийся дальний фон. Это не концепт и не обещание полной готовности всего большого района. Главный проезд у магазина шириной 6,2 м, тротуар 2,4 м. Магазин и аптека сейчас оформлены снаружи; отдельный квест покупки и доступный интерьер магазина этим этапом не завершены.</p>'+image(AFTER/'s25_07_overview.png','Игра · вид сверху')+'<div class="pair">'+image(AFTER/'s25_05_retail.png','Игра · магазин')+image(AFTER/'s25_06_stop.png','Игра · остановка входом к дороге')+'</div>')
sections.append('<h2>Фактическая обычная ходьба</h2>'+table(['Маршрут','Метры','Секунды'],[(n,f'{d:.2f}',f'{t:.2f}') for n,(d,t) in distances])+f'<p>Полный круг начинается снаружи подъезда: двор → магазин → аптека → остановка → обратный проход → подъезд. Дистанция — сумма перемещения капсулы по сегментам, скорость 3,2 м/с; без бега, прыжков и телепортаций внутри круга. Суммарное время измерителя {route["walk_loop"]["seconds"]:.2f} с включает смену точек. Погрешность остановки у каждой точки до 24 см. Отдельно проверено открытие двери и проход внутрь/наружу. Измерение магазин → остановка сделано отдельным проходом.</p>')
sections.append('<h2>Экшен: реализация и проверки</h2>'+table(['Проверка','Пройдено','Ошибок'],[(n,r['pass'],r['fail']) for n,r in results.items()])+f'<p>Всего {summary["tests_pass"]} проверок, {summary["tests_fail"]} ошибок в перечисленных итоговых прогонах. Автотесты используют настоящие игровые клавиши, столкновения и урон; телепортация применяется для подготовки отдельных сценариев. Тестовые спавны и переносы не сохраняются в карту.</p>')
sections.append('''<ul><li>F — поднять или отпустить свободный предмет; ЛКМ — удар удерживаемым предметом; ПКМ — бросок. Ограничение подбора: до 25 кг и подходящий размер. Закреплённая архитектура исключена.</li>
<li>Q — пинок; ЛКМ — удар, ПКМ — блок, R — сильный удар. При захвате Q / ЛКМ — вырываться, R — нож. Контакт ножа наносит урон на фазе удара, затем освобождает игрока.</li>
<li>E — посадка / выход; V — переключение камеры автомобиля. В третьем лице видна отдельная модель водителя внутри салона.</li>
<li>Медведь поднял и бросил реальный предмет массой 30 кг. Бутылка из нового окружения поднята и разбита. Два наезда дали 6, затем 12 пятен крови на кузове. Семь ударов медведя повредили машину до 26 HP, сорвали дверь и включили дым.</li>
<li>Девять разных моделей врагов прошли проверку появления, свободных капсул, обнаружения и движения. В журнале зафиксированы прыжок зайца, бутылки кота и призыв скунса.</li></ul>''')
for folder,n,caption in [
 (TESTS['Предмет, захват, нож, атака машины'],'s25_knife','Нож после захвата · игровой кадр'),
 (TESTS['Предмет, захват, нож, атака машины'],'s25_car_attacked','Машина после атаки медведя · дым и сорванная дверь'),
 (TESTS['Тяжёлый бросок, удар предметом, кровь, водитель'],'s25_car_blood','Кровь на кузове после двух реальных наездов'),
 (TESTS['Тяжёлый бросок, удар предметом, кровь, водитель'],'s25_driver_seated','Водитель в салоне, вид снаружи'),
 (TESTS['Тяжёлый бросок, удар предметом, кровь, водитель'],'s25_cockpit_final','Камера из салона'),
 (TESTS['Тяжёлый бросок, удар предметом, кровь, водитель'],'s25_bear_lift','Медведь поднимает предмет')]:sections.append(image(folder/(n+'.png'),caption))
sections.append('<h2>Производительность</h2>'+table(['Ракурс','FPS до → после','GPU, мс до → после','Game, мс до → после','p95 кадра, мс до → после'],[(n,*(f'{b[k][field]:.2f} → {a[k][field]:.2f}' for field in ['avg_fps','avg_gpu_ms','avg_game_ms','p95_ms'])) for n,k in [('Двор','courtyard'),('Магазин','store')]])+
f'<p>Сравнение двух неподвижных ракурсов по 12 секунд с совпадающими настройками. Полный маршрут до изменений не профилировался: сравнение всего маршрута «до/после» не заявляется. После перестановки круг дал {route["walk_loop"]["avg_fps"]:.1f} FPS, p95 {route["walk_loop"]["p95_ms"]:.2f} мс, максимум {route["walk_loop"]["max_ms"]:.2f} мс. Этот проход снят перед последней заменой непрозрачного Cube на геометрически идентичный Nanite-модуль; финальные неподвижные кадры сняты после неё.</p>'+
f'<p>Память процесса после: примерно {a["courtyard"]["process_ram_mb"]:.0f}–{route["walk_loop"]["process_ram_mb"]:.0f} МБ. Сопоставимого исходного замера RAM нет. Пул текстур оставлен 1000 МБ; на круге требовалось {route["walk_loop"]["stream_required_mb"]:.0f} МБ, превышение 0. В итоговых замерах незавершённых shader jobs: 0. Это замеры на данном RTX 4070, не гарантия для другого компьютера.</p>')
sections.append('''<h2>Что остаётся ограниченным</h2><ul>
<li>Автомобиль использует собственную кинематическую модель с подшагами, проверкой препятствий и импульсами объектам. Это не полный Chaos Vehicle с деформацией кузова. Дверь отделяется, но остальной кузов пока не мнётся по месту удара.</li>
<li>Добивание и руки сделаны процедурно; водитель сидит в статической скелетной позе. Парных кинематографических анимаций и полноценной анимации руления пока нет. Для следующего уровня качества нужны согласованные парные клипы, анимации хвата предметов и руления.</li>
<li>Разрушение бутылки и других хрупких предметов работает; у произвольного предмета используются упрощённые осколки. Не каждый объект в мире имеет уникальную модель разрушения.</li>
<li>Кровь — капли, брызги и декали. Наземные следы живут до пяти минут, одновременно ограничены 600 декалями; на машине хранятся до 96 пятен в текущей сессии. Это не симуляция жидкости и не сохранение следов между запусками.</li>
<li>Торговые витрины и часть фоновой застройки остаются простыми. Полного визуального совпадения с концептами и готовности всех дальних районов этот этап не заявляет.</li>
<li>Teaser20245.mp4 изучен по извлечённым ключевым кадрам. YouTube-ролик в доступном браузерном просмотре получить не удалось; его просмотр не заявляется.</li></ul>
<h2>Воспроизведение и откат</h2>
<p>Изменения уже применены и сохранены. В редакторе с загруженными подуровнями L_Dvor2007_P повторное применение: выполнить <code>E:/dvor2007/fix/s25_reapply.py</code> через Python. Скрипт использует неизменяемый scene_before.json, seed 2507 и только собственные имена S25_. Полный повтор проверен дважды: 5420 → 5420 акторов, 383 → 383 собственных объекта, координаты, материалы и коллизии совпадают.</p>
<p>Сборка: <code>D:\\dvor2007_work\\scripts\\build.ps1 -Tag stage25</code>. Обычный запуск: <code>D:\\dvor2007_work\\play_dvor2007.bat</code>. Итоговая сборка s25k2 успешна; прогоны выполнены в Standalone через UnrealEditor -game. Shipping-пакет не собирался.</p>
<p>Основная копия Source на E синхронизирована с C:\\Users\\pauul\\source\\Dvor2007: 18 файлов, хеши совпадают, конфликты не обнаружены. Карты изменены: L_Courtyard и L_Flat; главный persistent map сохранён без изменения.</p>
<p>Резерв: <code>D:\\dvor2007_work\\backups\\stage25_pre_20261111_063215</code>. Безопасная проверка отката: <code>E:\\dvor2007\\fix\\s25_rollback.ps1</code>. Она уже выполнена в dry run. Для фактического отката при закрытом Unreal — тот же скрипт с <code>-Apply</code>: он сверит все текущие хеши, откажется затирать более поздние изменения, сохранит заменяемые файлы, восстановит только Stage25 и пересоберёт проект. Фактический откат не выполнялся.</p>''')
sections.append('<h2>Файлы и доказательства</h2><p>'+evidence(ROOT/'s25/change_manifest.json','change_manifest.json')+' · '+evidence(ROOT/'s25/repeat_check.json','repeat_check.json')+' · '+evidence(ROOT/'s25/vsm_fix.json','vsm_fix.json')+' · '+evidence(ROOT/'s25/layout_applied.json','layout_applied.json')+' · '+evidence(ROOT/'s25/mirror_sync.json','mirror_sync.json')+'</p>')
for n,p in TESTS.items():sections.append('<p>'+html.escape(n)+': '+evidence(p/'auto_interact.json',p.name+'.json')+'</p>')
sections.append('<p>'+evidence(BEFORE/'auto_interact.json','before_performance.json')+' · '+evidence(AFTER/'auto_interact.json','after_performance.json')+' · '+evidence(Path('D:/dvor2007_work/logs/auto_'+AFTER.name+'.log'),'final_standalone.log')+'</p>')
sections.append(table(['Тип','Файл'],[(e['kind'],e['path']) for e in manifest['entries']]))
css='''body{margin:0;background:#171b1b;color:#e7e6de;font:16px/1.6 Segoe UI,Arial,sans-serif}main{max-width:1320px;margin:auto;padding:36px}h1{font-size:36px;letter-spacing:-1px}h2{margin-top:52px;color:#d7b784}h3{margin-top:32px}p,li{max-width:1120px}a{color:#99c9de}code{color:#dbd19c;overflow-wrap:anywhere}.lead{font-size:21px}figure{margin:16px 0}img{width:100%;height:auto;border:1px solid #3c4442}figcaption{font-size:14px;color:#bdc4be}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}.table{overflow:auto}table{width:100%;border-collapse:collapse;background:#202726}td,th{padding:12px;text-align:left;border-bottom:1px solid #3b4541;vertical-align:top}td{overflow-wrap:anywhere}th{color:#dbca9b}li{margin:8px 0}@media(max-width:900px){.pair{grid-template-columns:1fr}main{padding:16px}}'''
(OUT/'index.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Двор 2007 — Stage25, фактический результат</title><style>'+css+'</style><main>'+''.join(sections)+'</main></html>',encoding='utf8')
print(json.dumps({k:summary[k] for k in ['tests_pass','tests_fail','routes']},ensure_ascii=False))
print('REPORT',OUT/'index.html')
