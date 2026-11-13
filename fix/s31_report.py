from pathlib import Path
import json,shutil,html,re,hashlib

root=Path('E:/dvor2007/reports/stage31_sasha_voice')
root.mkdir(parents=True,exist_ok=True)
voice=Path('D:/dvor2007_work/auto/s31_voiceC_20261112_045905')
shop=Path('D:/dvor2007_work/auto/s31_shopC_20261112_050238')
work=Path('D:/dvor2007_work/auto/s31')
logs=Path('D:/dvor2007_work/logs')
build=(logs/'build_s31_voiceC.txt').read_text(encoding='utf-8',errors='replace')
assert 'Result: Succeeded' in build
results={}
for name,run in [('voice',voice),('shop',shop)]:
 log=(logs/('auto_'+run.name+'.log')).read_text(encoding='utf-8',errors='replace')
 match=re.search(r'interact summary pass=(\d+) fail=(\d+)',log);assert match
 results[name]={'pass':int(match[1]),'fail':int(match[2]),'run':str(run)}
 assert results[name]['fail']==0
 assert 'voice fallback finish' not in log
 assert 'voice_start plays=1' in log and 'voice_end finishes=1 clock=audio' in log
 for term in ['Fatal error:','Assertion failed:','Failed to find object']:
  assert term not in log,term
 shutil.copy2(run/'auto_interact.json',root/(name+'_checks.json'))
 (root/(name+'_events.log')).write_text('\n'.join(l for l in log.splitlines() if any(s in l for s in ['DVOR_SASHA','DVOR_DIALOGUE','DVOR_AUTO hands check','interact summary'])),encoding='utf-8')

shots=[('s31_01_hello','Приветствие: небольшой жест рукой и улыбка'),('s31_03_rain','Вопрос о дожде: взгляд к окну и поднятые брови'),('s31_05_forgot','Забытый зонт: открытая ладонь и лёгкое сожаление'),('s31_07_rest','После записи: лицо возвращается в покой, продолжается диалог')]
for n,_ in shots:shutil.copy2(voice/(n+'.png'),root/(n+'.png'))
shutil.copy2(shop/'s31_entry_greeting.png',root/'entry.png')
shutil.copy2(shop/'s31_checkout_after_voice.png',root/'checkout.png')
shutil.copy2(work/'Sasha_Hello.wav',root/'Sasha_Hello.wav')
shutil.copy2(work/'audio_analysis.json',root/'audio_analysis.json')
audio=json.loads((work/'audio_analysis.json').read_text(encoding='utf-8'))
manifest={'tests':results,'build':'Dvor2007Editor Win64 Development: Succeeded','source_audio':str(Path('C:/Users/pauul/Downloads/sasha_hello.mp3')),'source_sha256':audio['sha256'],'duration_seconds':audio['duration'],'backup':(work/'backup.txt').read_text().strip(),'assets':['/Game/Dvor2007/Characters/Sasha31/SK_Sasha31','/Game/Dvor2007/Characters/Sasha31/A_Sasha_HelloBody31','/Game/Dvor2007/Voice/Sasha/SW_Sasha_Hello'],'face_shapes':['SpeechOpen','SpeechRound','SpeechWide','Smile','BrowRaise','BrowWorry','Blink']}
(root/'result.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
gallery=''.join(f'<figure><a href="{n}.png"><img src="{n}.png" alt="{html.escape(c)}"></a><figcaption>{html.escape(c)}</figcaption></figure>' for n,c in shots)
page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Саша — первое приветствие</title>
<style>body{margin:0;background:#191c1b;color:#e9e7df;font:17px/1.6 system-ui,sans-serif}main{max-width:1160px;margin:auto;padding:42px 24px}h1{font-size:38px;line-height:1.2}h2{margin-top:36px;font-size:24px}p{max-width:900px}a{color:#d9c89d}blockquote{margin:24px 0;padding:18px 24px;border-left:3px solid #b9a36b;background:#262a28;font-size:22px}.pass{display:inline-block;padding:8px 15px;background:#284238;border-radius:6px;color:#cff0d8}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}figure{margin:0}img{width:100%;display:block;border-radius:4px}figcaption{font-size:14px;color:#bdbeb7;padding:8px 0}table{border-collapse:collapse;width:100%;max-width:960px}td,th{text-align:left;padding:12px;border-bottom:1px solid #444}small{color:#b7b9b1}audio{width:min(100%,520px)}code{font-size:14px;overflow-wrap:anywhere}@media(max-width:800px){.grid{grid-template-columns:1fr}}</style>
<main><small>ДВОР 2007 · 12 ноября 2026 · Unreal Engine 5.8</small><h1>Саша: первое приветствие</h1>
<p>Запись добавлена в существующий магазин и запускается один раз при первом входе героя. Субтитр начинается вместе с голосом; последующие реплики ждут завершения приветствия. Нажатие E не перебивает запись.</p>
<blockquote>О, привет! Там что, дождь? Блин, а я зонт дома забыла…</blockquote>
<audio controls preload="metadata" src="Sasha_Hello.wav"></audio>
<p><small>Исходный MP3 декодирован в моно PCM 48 кГц; длительность 5,407 с. Темп и высота голоса не изменены.</small></p>
<h2>Движение и мимика</h2><table><thead><tr><th>Время в записи</th><th>Подача в игре</th></tr></thead><tbody>
<tr><td>0,00–0,96 с · «О, привет!»</td><td>Короткое приветствие ладонью, улыбка и небольшое движение головы.</td></tr>
<tr><td>1,60–2,70 с · «Там что, дождь?»</td><td>Приподнятые брови, короткий взгляд к окну, спокойный корпус.</td></tr>
<tr><td>3,08–5,38 с · «Блин, а я зонт дома забыла…»</td><td>Лёгкое сожаление, открытая ладонь, возвращение внимания к герою.</td></tr>
</tbody></table>
<p>Для этой фразы создан отдельный клип корпуса. Губы, брови, улыбка и моргание управляются семью корректирующими формами. Положение рук и мимика следуют позиции воспроизведения звука, а после окончания плавно возвращаются в покой.</p>
<p><small>Разметка получена локальным распознаванием слов и анализом громкости 60 Гц. Артикуляция использует огибающую речи и вручную размеченные округлённые/широкие формы рта. Это приближённый липсинк на существующей Meshy-модели, без лицевого захвата и отдельного скелета пальцев.</small></p>
<h2>Реальные кадры из игры</h2><p><small>1600 × 900, штатный игровой рендер. Для проверки мимики камера перемещена к прилавку; ниже отдельно проверен вход обычной ходьбой.</small></p><div class="grid">'''+gallery+'''</div>
<h2>Проверка</h2><p class="pass">Сборка успешна · 41 проверка пройдена · 0 провалено</p>
<p>Два финальных игровых прогона: 14 проверок приветствия и 27 проверок входа/покупки. Подтверждены запуск аудиокомпонента, завершение по событию звука, движение и сброс рта, отсутствие повторного запуска после выхода и возвращения. Хлеб и молоко куплены, деньги списаны один раз, история переходит к возвращению домой.</p>
<p>Во втором прогоне герой перенесён только к наружной двери магазина; дверь открывается через E, а весь маршрут до полок и кассы пройден обычной ходьбой. Отдельная полная проверка всего пролога в этом изменении не проводилась.</p>
<div class="grid"><figure><img src="entry.png" alt="Вход через дверь"><figcaption>Начало приветствия при входе через дверь</figcaption></figure><figure><img src="checkout.png" alt="Покупка после приветствия"><figcaption>Покупки оплачены; история продолжается</figcaption></figure></div>
<p><a href="voice_checks.json">Проверки приветствия</a> · <a href="shop_checks.json">Проверки покупки</a> · <a href="voice_events.log">События аудио</a> · <a href="audio_analysis.json">Разметка записи</a> · <a href="result.json">Файлы, резервная копия и результат</a></p>
<p><small>Новая модель и анимация сохранены отдельно от оригинала. Изменённые исходники синхронизированы между E: и рабочей копией C:.</small></p></main></html>'''
(root/'index.html').write_text(page,encoding='utf-8')
print(json.dumps({'report':str(root/'index.html'),'checks':results},ensure_ascii=False))
