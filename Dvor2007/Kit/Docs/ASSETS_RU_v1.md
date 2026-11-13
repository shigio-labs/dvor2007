# Ассеты «Двор 2007»: источники, лицензии, приоритет

Обозначения:
- **[MUST]** нужно для v1 (контрольные кадры и прохождение).
- [LATER] улучшение.
- 🔑 нужен логин пользователя через GUI или браузер.

Все ссылки и лицензии проверены по API и страницам Sketchfab, Poly Haven, ambientCG и Fab 29.10.2026.
Sketchfab-модель открывается по `https://sketchfab.com/3d-models/<uid>` (редирект на полный slug). Для скачивания нужен бесплатный аккаунт Sketchfab 🔑.

Про лицензии:
- **CC-BY** требует указать автора: вести `Docs/CREDITS.md` и показывать в титрах.
- **CC-BY-NC** только некоммерческая. **CC-BY-SA** «заразная», её избегаем.
- **Fab Standard License** разрешает использовать в своих проектах без распространения исходников.
- **CC0** не требует ничего.

## 1. Must-have, короткий список

| # | Что | Источник | Лицензия | 🔑 | Логическое имя |
|---|---|---|---|---|---|
| 1 | Поверхности: асфальт, грязь с листьями, бетон, ржавчина, плитка | Poly Haven / ambientCG через `05_fetch_cc0.ps1` | CC0 | нет | surfaces.* |
| 2 | Панельная 9-этажка | Fab «Soviet Panel House Generator» (83e239f0-912b-4f8e-9c6f-012e6ae87b6d, UE5.1–5.5) или Sketchfab hasped0 «Panel house 9 floors» c3025d769d5647998e8bc897ab23d4d4 | Fab Std / CC-BY | да | building.Block_* |
| 3 | ВАЗ-2107 | Sketchfab «Old Car - VAZ 2107» 91270dab9d1a47c7ba7ffaaf8c8b0beb (19.9k tris) | CC-BY | да | car.vaz2107 |
| 4 | ВАЗ-2104/2106 | «VAZ-2104 FREE» ba563a31b4754a66a5f0e7f893145922; VAZ-2106 domhathair a73b3cdeddd846209bf7c73d5f04d20f | CC-BY | да | car.vaz2104 |
| 5 | ПАЗ-3205 | tnikita «PAZ 3205» 95fa1547a7c845bfb9106a5c65a2a15c (салон: neominigan 61bc5d144ff64929969eae1d17446eee) | CC-BY | да | bus.paz3205 |
| 6 | Лавка СССР | «Old Soviet Bench Rework» ec973b24addb4e738486f4d3fb6d2eb8 | CC-BY | да | prop.bench_ussr |
| 7 | Остановка | «Old Soviet Bus Stop» fe4d132434c24e1c8447a6d1190e8c6d | CC-BY | да | prop.bus_shelter_ussr |
| 8 | Детская площадка | «Abandoned Soviet Playground» 2769bba339a04e2d893be183b421df86 + «USSR Swings» 57f6c19b214e440e8b9865f648102472 | CC-BY | да | prop.playground_tower |
| 9 | Люди (бабушки, прохожие) | **MetaHuman Creator** (встроен в UE 5.6+, нужна опция установки «MetaHuman Creator Core Data» и интернет для autorig) | лицензия UE, MetaHuman можно в любом движке | да (Epic) | npc.* |
| 10 | Анимации: ходьба, сидение, курение, разговор | Mixamo (Adobe ID) + UE Mannequin (Game Animation Sample на Fab, бесплатно) | роялти-фри в играх, сырые файлы нельзя распространять | да | — |
| 11 | Руки от первого лица | шаблон FirstPerson (уже в проекте) или «First Person hands rigged» 547a45535f0c4fe787948f7a7a6a88db | UE / CC-BY | — | fp.arms_* |
| 12 | Деревья (клён, берёза) | Sketchfab «Autumn maple» fe8ce41c430140c1bf125ea830fe5907, «Birch Tree Proto» f0203eb84beb4d638d148e2116f5dbf7, либо бесплатные деревья на Fab | CC-BY / Fab | да | tree.* |
| 13 | Интерьер квартиры: ЭЛТ, системник, стул, батарея, лампа | «Retro CRT Computer» ea9faf1298d24497b916c27a4ea38636; «Old-style radiator» e60c9859c0354bb18841d4bab0e93323; «Desk lamp» 7377ec591df04445a1aae370017aaa13; «Old Soviet Chair» f22abd940288406b9f3079a4ee91b53c; «Soviet interior props» b6a390d5bf674fecb80edf27b747e575 | CC-BY / Free Std | да | (шаг 2: flat.*) |
| 14 | Звук: дождь, двор, машины по мокрому, шаги, зажигалка, вороны | Freesound, фильтр CC0: 217236, 851386, 180933, 835102, 488525, 776151 (`https://freesound.org/s/<id>/`) | CC0 | да | — |

Всё, что сгенерировано скриптом (вывески, таблички, номера, календарь 2007, постер вымышленной группы «ПОЛЮС», экран в стиле 2007, фасады, LUT), уже лежит в SourceArt/Textures. Шрифты OFL лежат в Tools/fonts.

## 2. Later: улучшения

**Машины:**
- «[FREE] VAZ 2107» cc7c031cbfe246e98d5e5cfbc6b871a4, tnikita Vaz 2107 4315e4d4f2aa48a7afe22ae759931f23, Lada 2107 Aslan_ 55bd23c141284e758e4eacc01df14037 (все CC-BY).
- VAZ 2105 niev bfc82572ac3a4653807b7753cba135a3: CC-BY, 808k tris, Nanite.
- VAZ-2105 matthew0451 bce15209fa0449deb88950c5965540eb: **CC-BY-NC**, только некоммерческая.
- Волга ГАЗ-24: egelsky 8492f930a3b64b52a24b7c4dff9f7b4f (CC-BY), «1971 GAZ-24» 784ffea507354f70adf94d7fe0fd4b2a (Free Std).
- ПАЗ-672 tnikita 52a9aea464094b1e9f99b724d463ac65.

**Дома:**
- «Soviet panel house 1970s» 94996e8cf4a8452d91ec1e206b5b4137, «nine-story post soviet» 33a2b2901adc4b38ab83021b0837cd10, Mykolaiv 33e1c42d83c54c0fa89ade4d2e9ae376.
- «Big Soviet Panel House» a3508b75378948669c3155678b87f25b: башня за магазином.
- Хрущёвка intice184 23f4aa310e7b45ab9f918f05fbe10635 (Free Std).
- 1Lg-600A fc32a61113be40c89f2c65015e03e93c: CC-BY-SA, избегать.
- Fab: «Soviet Panels – Communist Eastern European Buildings Kit» e0fb40c4-05a7-4e49-9fd6-a10bbcca0ef8, «Extensive Modular Kit Soviet 1960s» c9577a24-73af-4809-9cee-483c5763d566, «Soviet Modular Building» e6df67ee-9b84-4791-9d38-805ae6c450ec. Цены и версии смотреть на странице Fab 🔑.

**Улица:**
- Урна a2ebe6f94ecb43e19d45e1ac7376672b; «Stop Bus USSR» 807007d34e1244c4a9abbe5f002840e1.
- Киоски a04e69a838054f7cb39a635943ab9b0d, 3b85ae768ecd43f394991a1f0027c72c.
- Забор с граффити 1cf3690327bd449881ba6857d8fe7caf; гаражи fcf453872c2d4cfbad12197d072fbfc4.
- Знаки 2021581447ec4a7891d095260ce86fb4; мусорные пакеты 51cb07645ffa494e9bb67b292f4df86e; кучи листьев 48807f86fd03406aa6b813ca026b0ad1, 9b7df4b198854ccb885dd7796011796a.

**Магазин:**
- «Post-Soviet Shop Asset Pack» 8a7a854f35f74cf6aae9000d3a9c6ea4; стеллажи 8406794ee19b4af49e0ccc02d1132915, fe8010f2d2e4495599506deb4af9da9d.
- Холодильники ea1ea4d5847b4550bc58ef4107df6f94, 02db5309fbb24c3888841b483c85f485.
- Касса 6b6ecc33993d49939bd4c7633c795577 (CC0), «Super market for free» c14deca21a994978a8aa304561aced50 (Free Std).
- Хлеб daf4801f72ae4f9eba9c338afbbb2926, 4df1edd4223a44c2b2c4afd5096d8b22; консервы 5a79aaab043b43d184e27c5d32372f1c.
- Сигареты eff40b1550e0466a9c3273a519139143, 9bd8adc4cf074a0e85277acd3d6333e9.

**Квартира:**
- «90s Retro Office Pack» dadca97505214b9481d35e22c48e18df, CRT f2ff0013f86e4cd0a2aee183a23bdfee, стол 67cc4558a0e74bb6be61a1af1eb13b66.
- Растение e9832f38484f4f85b3f9081b51fa3799, деревянные окна c60a6fe181e1482d96f9412a20c4a390, «Soviet style living room» 1992e10291674bb29c15229013163e4a.

**Megascans на Fab** 🔑:
- Теперь платные: около $0.99 за ассет и $24.99 за пак. Плюс ротация бесплатной подборки под Fab Standard License.
- Брать точечно: бордюры, люки, мусор, мокрый асфальт 3D. CC0 закрывает базу бесплатно.

**City Sample Crowds** 🔑 (Fab 903037e9-e1ac-4f41-96e8-1683c6fa7ad4, бесплатно, только UE):
- Официально поддерживаются 5.0–5.3, на 5.8 нужна миграция. Это риск.
- Как источник тел и одежды для массовки годится, если MetaHuman окажется долгим.

**HDRI** (CC0, качает fetch_cc0): farmland_overcast, autumn_road; ещё cloudy_vondelpark, cambridge.

## 3. Что требует логина пользователя (GUI)
1. Epic Games Launcher: установить UE 5.8.4 (лучше на D:) с опцией «MetaHuman Creator Core Data», если нужны люди.
2. Fab, войти через Epic: забрать бесплатные паки (генератор панелек, City Sample Crowds, Game Animation Sample) и добавить их в проект через Launcher → Library → «Add to project». Megascans покупать по желанию.
3. Sketchfab, бесплатный аккаунт: скачать glTF/FBX моделей из §1 в `E:\dvor2007\SourceArt\ThirdPartyRaw\<uid>\`.
4. Mixamo (Adobe ID): анимации ходьбы, сидения на лавке, курения, разговора, ожидания. Формат FBX, 30 fps, without skin для ретаргета.
5. Freesound: скачать звуки CC0.
6. MetaHuman Creator: собрать 3–4 бабушки, 4–6 прохожих и 1–2 подростка. Работает внутри UE, нужен интернет для облачного autorig.

После скачивания импорт делается скриптом: следующий шаг набора `import_thirdparty.py`, обёртка над AssetImportTask. В v1 можно импортировать перетаскиванием и вписать пути в assets_map.json.

## 4. Оценка места на диске (приблизительно)

| Что | Где | ГБ |
|---|---|---|
| UE 5.8 (Launcher, Win64, шаблоны, без Android/iOS) | **D:** (230 ГБ свободно) | 45–60 |
| + MetaHuman Creator Core Data | D: | 10–15 |
| DDC/Zen (шейдеры, Nanite, текстуры) | E:\UE_DDC | 20–40 |
| Проект: CC0 2K (~0.4) + Sketchfab (~3) + Fab-паки (5–15) + MetaHuman (по 1–2 ГБ на персонажа) | E:\dvor2007 | 15–35 |
| Кадры, логи, пакетная сборка | E:\dvor2007 | 5–10 |
| Vault кэш лаунчера: перенести в настройках Launcher → «Vault cache location», иначе он ляжет на C: | E: | 5–20 |

E: (87 ГБ) вмещает проект и DDC. Движок лучше ставить на D:. **На C: ничего**: в настройках Launcher проверить путь установки и путь Vault cache.

## 5. MetaHuman, Mixamo, City Sample: коротко
- **MetaHuman** входит в лицензию UE: бесплатно до $1M выручки, разрешён в любом движке. Тяжёлые LOD0 отключать, для массовки LOD2–3. Бабушки: возраст и пальто либо Clothing из Creator.
- **Mixamo** можно использовать в играх бесплатно. Сырые FBX нельзя выкладывать в публичный репозиторий, они лежат в ThirdPartyRaw и уходят в .gitignore.
- **City Sample Crowds** и **MassTraffic**: оценка в GAMEPLAY_PLAN_RU.md §3. Для v1 не нужны.

## 6. Unreal Winter: проверка

| Вопрос | Ответ |
|---|---|
| Что это | Демка-сцена «типичный русский двор зимой», UE 5.1, Lumen и Nanite на всём. Автор Ostap Gordon, видео 4he3F3rBpng от 28.03.2023, около 38 тыс. просмотров |
| Как распространяется | Ссылка в описании ведёт на Google Drive, файл `Doomer_28_03_2023.7z`. Это **собранная игра (exe)**, не .uproject. Есть ролики, где её запускают в UEVR |
| Из чего сделано | Blender, Quixel Megascans, UE 5.1 (80.lv, Reddit r/unrealengine). Модели «сырые» без оптимизации, деревья на Nanite. 50–70 fps в 2K на 3080 Ti |
| Лицензия | **Не указана.** Megascans внутри по лицензии Fab/Quixel нельзя извлекать и передавать. Модели автора без лицензии означают «все права защищены» |
| Можно ли переиспользовать | **Нет.** Ни проекта, ни разрешения. Распаковка pak ради ассетов нарушила бы права |
| Что берём | Подход: Nanite для домов и деревьев, плотная мелочь (мусор, провода, бордюры), мягкий пасмурный свет, приглушённый грейд, первый взгляд «с телефона». Эквиваленты: Fab-киты панелек + Megascans (по желанию) + CC0 (Poly Haven/ambientCG) + Sketchfab CC-BY (§1–2) |
| Опция | Написать автору (ArtStation/VK: ostap_gordon) и спросить разрешение на модели. **Только с согласия пользователя.** Я ничего не отправлял |
