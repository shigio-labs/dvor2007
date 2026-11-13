from pathlib import Path
import json,re,shutil,html,hashlib
root=Path('E:/dvor2007/reports/stage26_shop');root.mkdir(parents=True,exist_ok=True)
auto=Path('D:/dvor2007_work/auto')
testdirs={
 'walk':auto/'s26_final_walk_20261111_130642',
 'edges':auto/'s26_final_edges_20261111_130900',
 'return':auto/'s26_stock_return_20261111_131829'}
data={k:json.loads((p/'auto_interact.json').read_text(encoding='utf-8-sig')) for k,p in testdirs.items()}
assert all(v['fail']==0 for v in data.values())
for k,p in testdirs.items():shutil.copy2(p/'auto_interact.json',root/(k+'.json'))
photos=auto/'s26_photos_20261111_132542'
files={
 'before.jpg.png':auto/'s25_polished_20261111_075147/s25_03_store.png',
 'storefront.png':photos/'s26_30_storefront.png',
 'cashier.png':photos/'s26_31_cashier.png',
 'scanner.png':photos/'s26_32_scanner.png',
 'hall.png':photos/'s26_33_hall.png',
 'produce.png':photos/'s26_34_produce.png',
 'fridges.png':photos/'s26_35_fridges.png',
 'gondolas.png':photos/'s26_36_gondolas.png',
 'home.png':testdirs['return']/'s26_22_home_with_purchases.png'}
for n,p in files.items():assert p.exists(),p;shutil.copy2(p,root/n)
shutil.copy2(auto/'s26/asset_audit.json',root/'asset_audit.json')
build=sorted(Path('D:/dvor2007_work/logs').glob('build_s26final_*.txt'))[-1]
assert 'Result: Succeeded' in build.read_text(encoding='utf-8-sig',errors='replace')
shutil.copy2(build,root/'build.txt')
routes={}
for k,d in data.items():
 routes[k]=[dict(name=m[1],metres=float(m[2]),seconds=float(m[3])) for s in d['checks'] if (m:=re.search(r'PASS \d+_route_(\S+) distance_m=([\d.]+) seconds=([\d.]+)',s))]
walk=routes['walk'];back=routes['return'];back=back[next(i for i,x in enumerate(back) if x['name']=='second_door_exit'):]
walk_m=sum(r['metres'] for r in walk);walk_s=sum(r['seconds'] for r in walk)
home_m=sum(r['metres'] for r in back);home_s=sum(r['seconds'] for r in back)
srcfiles=['DvorShop.h','DvorShop.cpp','DvorCharacter.h','DvorCharacter.cpp','DvorHands.h','DvorHUD.cpp','DvorAutoPilot.cpp']
hashes={}
for f in srcfiles:
 p=Path('E:/dvor2007/Dvor2007/Source/Dvor2007')/f;q=Path('C:/Users/pauul/source/Dvor2007')/f
 assert p.read_bytes()==q.read_bytes(),f
 hashes[f]=hashlib.sha256(p.read_bytes()).hexdigest()
products=json.loads((auto/'s26/shop.json').read_text(encoding='utf-8'))['products']
summary={'date':'2026-11-11','engine':'Unreal Engine 5.8.4','project':'E:/dvor2007/Dvor2007/Dvor2007.uproject','map':'/Game/Dvor2007/Maps/L_Dvor2007_P','modified_maps':['L_Courtyard','L_ShopInterior'],'tests':{k:{'pass':d['pass'],'fail':d['fail']} for k,d in data.items()},'pass':sum(d['pass'] for d in data.values()),'fail':sum(d['fail'] for d in data.values()),'routes':routes,'walk_round_metres_xy':round(walk_m,2),'return_home_metres_xy':round(home_m,2),'source_sha256':hashes,'backup':'D:/dvor2007_work/backups/stage26_pre_20261111_120246','session_only_economy':True}
(root/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
def esc(x):return html.escape(str(x))
def fig(file,caption):return f'<figure><a href="{file}"><img loading="lazy" src="{file}" alt="{esc(caption)}"></a><figcaption>{esc(caption)}</figcaption></figure>'
rows=''.join(f'<tr><td>{esc(p["name"])}</td><td>{p["price_kopeks"]/100:g} руб.</td></tr>' for p in products)
body=f'''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Сиксеновочка — игровой магазин · Stage 26</title>
<style>:root{{color-scheme:dark}}*{{box-sizing:border-box}}body{{margin:0;background:#181b18;color:#e8e5dc;font:16px/1.65 system-ui,Segoe UI,sans-serif}}main{{max-width:1120px;margin:auto;padding:40px 24px 70px}}h1{{font-size:clamp(32px,5vw,54px);line-height:1.1;margin:14px 0 22px}}h2{{font-size:25px;margin-top:48px;color:#f6e6c4}}p{{max-width:900px}}a{{color:#e2c28c}}small,.muted,figcaption{{color:#b9b9aa}}.eyebrow{{letter-spacing:.15em;color:#e4a59c;font-size:13px}}.stats{{display:flex;gap:16px;flex-wrap:wrap;margin:28px 0}}.stat{{background:#242a24;padding:18px 24px;flex:1;min-width:180px;border-top:3px solid #a44f44}}.stat strong{{display:block;font-size:28px;color:#efdab4}}figure{{margin:20px 0}}img{{width:100%;height:auto;display:block;border:1px solid #3a4037}}figcaption{{font-size:14px;padding:9px 0}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}table{{width:100%;border-collapse:collapse;background:#20261f;margin:18px 0}}th,td{{text-align:left;padding:10px 14px;border-bottom:1px solid #3e443a}}th{{color:#e6d4b3}}code{{font-size:13px;overflow-wrap:anywhere;color:#d0d9c6}}.note{{border-left:3px solid #ae8b55;padding:12px 20px;background:#24271f}}@media(max-width:720px){{.grid{{grid-template-columns:1fr}}main{{padding:28px 16px}}}}</style>
<main><div class="eyebrow">ДВОР 2007 · STAGE 26 · 11 НОЯБРЯ 2026</div><h1>«Сиксеновочка» теперь работает</h1>
<p>В существующем здании создан доступный торговый зал с кассиршей Натальей, рабочей кассой и покупками. Из двора можно открыть дверь, пройти между стеллажами, выбрать товары, оплатить их и вернуться в квартиру.</p>
<div class="stats"><div class="stat"><strong>7 товаров</strong>доступны для покупки</div><div class="stat"><strong>{summary['pass']} / {summary['pass']}</strong>проверок пройдено</div><div class="stat"><strong>200 рублей</strong>кошелёк в новой сессии</div></div>
{fig('scanner.png','Реальный игровой кадр: кассирша проводит бутылку через сканер. На табло — сумма покупки.')}
<h2>Как играть</h2><table><tr><th>Клавиша</th><th>Действие</th></tr><tr><td>E</td><td>Открыть дверь, выбрать товар под прицелом, оплатить у кассы.</td></tr><tr><td>X</td><td>Вернуть последний неоплаченный товар. Во время сканирования корзина заблокирована.</td></tr><tr><td>B</td><td>Выпить пиво: покупка добавляет четыре глотка на бутылку.</td></tr><tr><td>H</td><td>Использовать купленный хлеб, молоко или яблоко для восстановления 20 здоровья при ранении.</td></tr></table>
<p>На кассе видны товары, меняется табло, звучит сканер, после оплаты появляется чек. Если отойти до завершения, оплата отменяется. Деньги списываются один раз, покупки остаются у персонажа после выхода из магазина.</p>
<div class="note">Кошелёк, запасы и покупки пока действуют в текущей игровой сессии. Сохранение экономики между запусками, полноценная выкладка всего ассортимента и торговля с другими покупателями в этот этап не входят.</div>
<h2>Торговый зал</h2><p>Сохранён габарит существующего магазина: пол 9,9 × 15,8 м. Высота до подвесного потолка — 3,12 м. Два островных стеллажа, три холодильные секции, хлеб и овощи у входа, кассовая лента, сканер, кассовый аппарат, экран покупателя, стопка корзин и подсобка. Основные проходы — около 1,5–1,6 м; узкий участок у овощной выкладки — около 1,12 м, проверен капсулой игрока.</p>
<div class="grid">{fig('hall.png','Вид из кассовой зоны на стеллажи и холодильники.')}{fig('fridges.png','Холодильные полки с существующими моделями бутылок и молочных упаковок.')}{fig('produce.png','Хлебная и овощная выкладка рядом со входом.')}{fig('cashier.png','Кассирша, клавиатура, принтер чеков и покупательское табло.')}</div>
<p>Свет тёплый белый, без дневного освещения во дворе. Масштаб напольной плитки исправлен на 30 см. Для формы кассы и оборудования использованы <a href="https://zefirka.club/29470-fon-pjaterochki-vnutri.html">фотографии интерьеров «Пятёрочки»</a>, в том числе <a href="https://zefirka.club/uploads/posts/2023-01/1672885727_46_zefirka-club-p-fon-pyaterochki-vnutri-48.jpg">референс кассового узла</a>. Это игровая адаптация под 2007 год; вывеска «Сиксеновочка» и «могнем всех!» сохранены.</p>
<h2>До и после</h2><p>Ракурсы отличаются. Слева — прежний декоративный фасад с плоской картинкой за стеклом. Справа — настоящий зал, который виден и доступен из двора.</p><div class="grid">{fig('before.jpg.png','До: игровой кадр Stage 25, 11.11.2026, 07:51.')}{fig('storefront.png','После: игровой кадр Stage 26 с доступным интерьером.')}</div>
<h2>Первый ассортимент</h2><p>Семь интерактивных групп; игровой запас — 12 единиц каждой. Цены условные, для проверки покупки. Остальные упаковки на полках пока служат выкладкой; состав ассортимента можно расширять позже.</p><table><tr><th>Товар</th><th>Игровая цена</th></tr>{rows}</table>
<h2>Проверено в игре</h2><table><tr><th>Сценарий</th><th>Результат</th><th>Протокол</th></tr><tr><td>Войти, пройти между полками, купить пиво и молоко за 65 руб., выйти с остатком 135 руб.</td><td>30 / 30</td><td><a href="walk.json">JSON</a></td></tr><tr><td>Все семь товаров, недостаток денег, возврат товара, блокировка корзины, отмена и повторная оплата.</td><td>49 / 49</td><td><a href="edges.json">JSON</a></td></tr><tr><td>12 товаров, полная корзина, исчерпание запаса, подсобка, вторая входная створка, возврат в квартиру.</td><td>58 / 58</td><td><a href="return.json">JSON</a></td></tr></table>
<p>Проверки выполнены в Standalone, 1280 × 720, D3D12, RTX 4070. Ввод E/X и ходьба идут через контроллер персонажа. В сценах проверки маршрутов враги отведены в сторону и отключён тестовый трафик. Сам режим игры не изменён. В трёх журналах нет Error/Fatal/Ensure или ошибок компиляции материалов.</p>
<table><tr><th>Маршрут</th><th>Измерено</th></tr><tr><td>От входа до продуктов, кассы и обратно на улицу</td><td>{walk_m:.2f} м · {walk_s:.2f} с движения</td></tr><tr><td>От второй створки магазина до квартиры, включая лестницу</td><td>{home_m:.2f} м · {home_s:.2f} с движения</td></tr></table><p class="muted">Обычная ходьба 320 см/с, без спринта. Время исключает остановки для осмотра, открытия дверей и покупки. Метраж считается по горизонтальной проекции траектории; время подъёма по лестнице включено. Детали каждого участка — в JSON.</p>
{fig('home.png','Возврат домой: покупки и остаток денег сохранились; проверка завершения не срабатывает на лестничной площадке.')}
<h2>Применение и откат</h2><p>Изменения сохранены в проект. Сборка <a href="build.txt">Dvor2007Editor завершилась успешно</a>. Изменены карты <code>L_Courtyard</code> и <code>L_ShopInterior</code>. Новые ассеты находятся в <code>/Game/Dvor2007/Shop26</code>. Исходники синхронизированы с <code>C:/Users/pauul/source/Dvor2007</code>, SHA-256 совпадают.</p>
<p>Запуск: <code>D:/dvor2007_work/play_dvor2007.bat</code><br>Резервная копия до этапа: <code>D:/dvor2007_work/backups/stage26_pre_20261111_120246</code>. Старые элементы магазина скрыты и перенесены в папку Archive/Stage26. Для полного отката при закрытом Unreal восстановить Maps, Source и Config из этой копии, синхронизировать рабочую копию исходников и пересобрать проект.</p>
<p>Кассирша собрана из уже установленной локальной библиотеки MakeHuman/MPFB; волосы short03, одежда female_casualsuit01, обувь shoes02, глаза и кожа — из её набора данных. В локальных метаданных указано CC0. Кассовая мебель и анимации подготовлены для проекта. Продукты взяты из уже импортированных Meshy, SovietFlat, Poly Haven и long_life_food. Происхождение этих существующих паков сохранено.</p>
<p><a href="summary.json">Сводка, хеши и маршруты</a> · <a href="asset_audit.json">Проверка материалов и уникальности объектов</a></p><small>Все изображения на этой странице — игровые PNG без ретуши, не концепты и не рендеры Blender.</small></main></html>'''
# Exact known reference URL, preserved without accidental filename substitution.
body=body.replace('1672885727_46_zefirka','1672885727_46-zefirka')
(root/'index.html').write_text(body,encoding='utf-8')
print(json.dumps({'report':str(root/'index.html'),'pass':summary['pass'],'walk_m':round(walk_m,2),'walk_s':round(walk_s,2),'home_m':round(home_m,2),'home_s':round(home_s,2)},ensure_ascii=False))
