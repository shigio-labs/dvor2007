from pathlib import Path
import json,re,shutil,hashlib,html
out=Path('E:/dvor2007/reports/stage27_courtyard');out.mkdir(parents=True,exist_ok=True)
before=Path('D:/dvor2007_work/auto/s27_before_20261111_181334')
after=Path('D:/dvor2007_work/auto/s27_final_photos_20261111_192515')
test=Path('D:/dvor2007_work/auto/s27_verify_20261111_191221/auto_interact.json')
d=json.loads(test.read_text(encoding='utf-8-sig'))
shutil.copy2(test,out/'checks.json')
routes={}
for key,first,last in [('walk_loop',21,32),('north_path',40,42),('garage_path',50,51),('service_path',58,60)]:
    dist=0
    for line in d['checks']:
        m=re.search(r'PASS (\d+)_.*distance_m=([\d.]+)',line)
        if m and first<=int(m[1])<=last:dist+=float(m[2])
    routes[key]={'distance_m':round(dist,2),'seconds':round(d[key]['seconds'],2),'avg_fps':round(d[key]['avg_fps'],1),'p95_ms':round(d[key]['p95_ms'],2)}
summary={'pass':d['pass'],'fail':d['fail'],'routes':routes,'new_trees':19,'replaced_trees':12,'archived_floating_cutouts':82,'archived_wire_fragments':20,'backup':'D:/dvor2007_work/backups/stage27_pre_20261111_181333','final_map_snapshot':'D:/dvor2007_work/backups/stage28_pre_20261111_193114/Maps','scope':'Stage27 environment only; enemy AI moved outside the test area, traffic disabled for repeatable route checks.'}
(out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
cards=[]
labels=['Висящие силуэты и провода','Небо прямо над головой','Материалы домашней секции','Осенний двор','Проход к магазину']
for i,label in enumerate(labels,1):
    file=next(before.glob(f's27_{i:02d}_*.png')).name
    for folder,prefix in [(before,'before'),(after,'after')]:shutil.copy2(folder/file,out/(prefix+'_'+file))
    cards.append(f'<section><h2>{label}</h2><div class="pair"><figure><figcaption>До</figcaption><a href="before_{file}"><img loading="lazy" src="before_{file}"></a></figure><figure><figcaption>После</figcaption><a href="after_{file}"><img loading="lazy" src="after_{file}"></a></figure></div></section>')
for i,label in [(6,'Двор за домом'),(7,'Скамейки, велосипеды и палисадник'),(8,'Рабочие уголки у гаражей'),(9,'Хозяйственная площадка')]:
    file=next(after.glob(f's27_{i:02d}_*.png')).name;shutil.copy2(after/file,out/file)
    cards.append(f'<section><h2>{label}</h2><a href="{file}"><img loading="lazy" src="{file}"></a></section>')
names={'walk_loop':'Подъезд → двор → магазин → аптека → остановка → подъезд','north_path':'Проход вдоль северного палисадника','garage_path':'Вдоль гаражей','service_path':'Деревья → хозяйственная площадка'}
rows=''.join(f'<tr><td>{names[k]}</td><td>{v["distance_m"]:.2f} м</td><td>{v["seconds"]:.2f} с</td><td>{v["avg_fps"]:.1f}</td></tr>' for k,v in routes.items())
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><title>Двор2007 — исправления двора, этап 27</title><style>body{font:17px/1.6 system-ui;background:#15191a;color:#e3e7df;margin:0 auto;padding:40px;max-width:1400px}h1,h2{line-height:1.2}h2{margin-top:44px}p{max-width:1000px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}figure{margin:0}img{width:100%;height:auto;border:1px solid #455049}figcaption{color:#cad69b}table{border-collapse:collapse;width:100%}td,th{padding:12px;text-align:left;border-bottom:1px solid #455049}a{color:#cad69b}code{font-size:13px}details{margin:28px 0}@media(max-width:800px){.pair{display:block}body{padding:20px}}</style><h1>Двор2007 · исправления двора</h1><p>11 ноября 2026 · UE 5.8.4 · L_Dvor2007_P. Все кадры ниже сняты в работающей игре при 1280 × 720. Обработка изображений не применялась. Пары до/после используют одинаковые точки обзора.</p><p>Убраны 82 висящих силуэта и 20 оборванных проводов; две линии связи закреплены на фасадах с провисанием. Устранён радиальный узор неба. Домашняя секция и нижние панели получили плиточный материал из того же набора, что соседние секции, с сохранением окон. Исправлены три перекошенные двери в фасадном наборе.</p><p>Добавлены 19 деревьев и заменены 12 старых на осенние варианты. Устроены палисадники, проход шириной 2,1 м, пять мест со скамейками и урнами, три велосипеда со стойками, хозяйственная площадка и три рабочих уголка у гаражей. Ветки не блокируют игрока; коллизия ограничена стволами.</p><h2>Проверка обычной ходьбой</h2><p>61 проверка пройдена, 0 ошибок. Скорость ходьбы — 320 см/с. Длина каждого маршрута — сумма фактически пройденных отрезков, а не расстояние по прямой.</p><table><tr><th>Маршрут</th><th>Длина</th><th>Время</th><th>Средний FPS</th></tr>'''+rows+'''</table><p>Дополнительно проверены вход в подъезд, проходы магазина, покупка пива и молока без двойного списания, сохранение покупок после выхода, движение Matiz на 17,18 м, остановка и выход. Прогон выполнен без дорожного трафика, враги отведены за пределы маршрута. Это проверка расстановки и магазина, не боя. Переполнение пула текстур — 0 МБ; ошибок компиляции материалов в финальном игровом запуске нет.</p><p><a href="checks.json">Полный журнал 61 проверки</a> · <a href="summary.json">Замеры JSON</a></p>'''+''.join(cards)+'''<details><summary>Обратимость и технические данные</summary><p>Исходные объекты скрыты и помещены в Archive/Stage27. Новые объекты имеют префикс S27_ и тег S27Owned; новые материалы — /Game/Dvor2007/Environment/S27. Исходные библиотечные материалы не перезаписаны.</p><p>Резервная копия до изменений: <code>D:/dvor2007_work/backups/stage27_pre_20261111_181333</code>. Копия финальных карт до добавления Саши: <code>D:/dvor2007_work/backups/stage28_pre_20261111_193114/Maps</code>. Восстановление карт выполняется при закрытом редакторе. Исходный C++ на этапе 27 не изменялся.</p></details></html>'''
(out/'index.html').write_text(page,encoding='utf8')
print(json.dumps(summary,ensure_ascii=False,indent=2))

