# «Двор 2007»: набор для UE 5.8, версия v1

Это набор скриптов и данных для первой демки: квартира → мокрый осенний двор → остановка с ПАЗом → «Шестёрочка».
Весь путь до контрольных кадров идёт из **PowerShell и командной строки**, без кликов в редакторе. В GUI нужны только логины и скачивание ассетов, они перечислены в ASSETS_RU.md.

> Статус: Python-скрипты для Unreal написаны под API 5.8 и сверены с документацией 5.8. Их проверка такая: `py_compile` и прогон всей логики на заглушке модуля `unreal`. **В живом редакторе они ещё не запускались.** Первый прогон на adm, скорее всего, потребует мелких правок: имена свойств PCG, пины, UV табличек.

## 1. Структура набора

```
dvor2007_ue5/
  Scripts/                 PowerShell 7: 00_check_env, 01_create_project, 02_setup_git, run_all, 03_render, 04_package, 05_fetch_cc0, Dvor.Common
  Config/                  DefaultEngine.Dvor2007.ini (Lumen/Nanite/VSM/DX12 SM6), ConsoleVariables.Dvor2007.ini
  Content/Python/
    dvor_run.py            единая точка входа (-ExecutePythonScript), шаги задаются через env DVOR_STEPS
    dvor/
      config.py            все размеры и координаты сцены (см), блоки домов, парковка, остановка, магазин
      core.py              спавн, ISM, декали, свет, уровни, assets_map, теги DVOR_GEN / DVOR_<SCENE>
      materials.py         импорт текстур, мастер-материалы, MPC погоды, фабрики MI
      build_flat.py        квартира (стол у окна, ЭЛТ с рабочим столом, календарь 2007, постер «ПОЛЮС»)
      build_courtyard.py   панельки (окно квартиры вырезано в Block_A), земля, лужи, листья, площадка, машины, люди, лавки
      build_shop_exterior.py «Шестёрочка», ул. Космонавтов, граффити-забор, остановка с ПАЗом №52
      pcg_leaves.py        PCG-граф листвы (по флагу; иначе листва через ISM)
      build_lighting.py    SkyAtmosphere, VolumetricCloud, HeightFog, SkyLight, PPV (Lumen, LUT), пресеты
      place_cameras.py     CineCamera под референсы ref1–4, руки от первого лица, UV-тест
      render_shots.py      рендер контрольных кадров (HighResShot; запасной путь SceneCapture)
      build_all.py, setup_project.py
      data/assets_map.json логическое имя → ассет UE (пусто = заглушка), поверхности CC0, _sign_uv_fix
      data/ref_cameras.json камеры, фокусные расстояния, пресеты света, разрешение
  SourceArt/Textures/      41 сгенерированная PNG: вывески, таблички, номера, календарь, постер, экран, фасады, листья, лужи, LUT
  Tools/                   gen_textures.py (Pillow), fetch_cc0.py (stdlib), compare_refs.py, cc0_manifest.json, fonts/ (OFL)
  Docs/                    README_RU.md, ASSETS_RU.md, GAMEPLAY_PLAN_RU.md
  previews/                контакт-лист текстур
```

Структура контента в проекте:
```
/Game/Dvor2007/
  Maps/          L_Dvor2007_P (persistent: свет и камеры), L_Flat, L_Courtyard (двор, улица, магазин, остановка)
  Materials/Master  M_Dvor_Surface, M_Dvor_SurfaceMasked, M_Dvor_Puddle, M_Dvor_Glass, M_Dvor_Decal, MPC_Dvor_Weather
  Materials/Instances  MI_* (создаются скриптами)
  Textures/Generated, Textures/CC0/<Set>
  PCG/           PCG_LeafScatter_<Area>
  Imported/<Source>/<Asset>   (сюда класть Fab/Sketchfab/MetaHuman, путь прописать в assets_map.json)
  Blueprints/    BP_Car, BP_Bus, BP_NPC, BP_Interactable … (этап 2, см. GAMEPLAY_PLAN_RU.md)
```

## 2. Карты: рекомендация

**Рекомендую persistent-уровень плюс sublevels с Always Loaded.** Почему:
- Площадь около 280×220 м. Для World Partition это мало: WP добавит One File Per Actor и сетки стриминга, а выгоды не даст.
- Скрипты пересобирают каждый sublevel отдельно и идемпотентно: актёры помечены тегами, повторный прогон удаляет старые.
- Квартира `L_Flat` стоит в реальных мировых координатах внутри Block_A, в котором вырезан проём. Поэтому из окна виден настоящий двор, а Lumen видит закрытую геометрию.
- Позже L_ShopInterior и L_Lighting_Dusk можно подгружать стримингом по триггеру (Load Stream Level).

Альтернатива для v2, если мир вырастет (квартал, гаражи, школа): World Partition с Data Layers (Day/Dusk, Interior) и HLOD.

## 3. Именование

Префиксы стандартные: `L_` уровень, `M_` материал, `MI_` инстанс, `T_` текстура, `SM_` меш, `SK_` скелетный меш, `BP_` блюпринт, `MPC_`, `PCG_`, `NS_` Niagara, `SO_` Smart Object definition, `ST_` StateTree, `SC_` звук.
Метки актёров в уровне: `CAM_Ref*`, `LGT_*`, `SKY_*`, `PPV_*`, `INT_*` (интерактив), `ROUTE_*`, `QUEUE_SLOT_*`, `ERRAND_*`, `SO_BENCH_*`, `BUS_StopPoint`.
Теги актёров: `DVOR_GEN`, `DVOR_<SCENE>`, геймплейные `STREETLIGHT`, `SO_BENCH`, `QUEUE_SLOT`, `ERRAND`, `ROUTE_*`, `ROUTE_IDX_xx`, `BUS_STOP_POINT`.

## 4. Git
- Репозиторий создаёт `Scripts/02_setup_git.ps1`. Он делает `git init`, `git lfs install --local` и первый коммит, **ничего не пушит**.
- `.gitattributes`: uasset/umap идут в LFS с `lockable`, туда же текстуры, fbx, glb, аудио и шрифты.
- `.gitignore`: Binaries, Intermediate, Saved, DerivedDataCache, SourceArt/CC0 (скачивается скриптом), SourceArt/ThirdPartyRaw.
- **Не коммитьте в публичный репозиторий сырые файлы Fab/Megascans/Mixamo**: их лицензии запрещают распространение исходников. Для приватного репозитория это допустимо.

## 5. Порядок работы из командной строки (adm, PowerShell 7)

```powershell
# 0. Один раз: проверить окружение и увести DDC с диска C:
pwsh -File E:\dvor2007_kit\Scripts\00_check_env.ps1 -SetDDC -DDC E:\UE_DDC
# 1. Создать BP-проект FirstPerson без GUI (копия Templates\TP_FirstPersonBP, переименование, новый ProjectID, плагины, ini)
pwsh -File E:\dvor2007_kit\Scripts\01_create_project.ps1 -ProjectRoot E:\dvor2007
# 2. (опционально) CC0-поверхности, HDRI и CC0-модели Poly Haven (v2), около 500 МБ, без логина
pwsh -File E:\dvor2007_kit\Scripts\05_fetch_cc0.ps1 -ProjectRoot E:\dvor2007
# 3. Сборка сцены и контрольный рендер (первый запуск плюс компиляция шейдеров: 30–90 мин)
pwsh -File E:\dvor2007_kit\Scripts\run_all.ps1 -ProjectRoot E:\dvor2007 -Steps setup,import,flat,courtyard,shop,persistent,render   # v2: + import (бесплатные меши), shop (интерьер)
# 4. Только перерендер нескольких кадров
pwsh -File E:\dvor2007\Dvor2007\Kit\Scripts\03_render.ps1 -Shots CAM_Ref2_Courtyard,CAM_Ref3_Shop
# 5. Git и пакетная сборка
pwsh -File ...\02_setup_git.ps1 ;  pwsh -File ...\04_package.ps1 -Config Development
```

Как это устроено:
- Каждый шаг запускается как `UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=<Content/Python/dvor_run.py> -unattended -nopause -nosplash -stdout -FullStdOutLogOutput -abslog=...`.
- Нужен **полный редактор, а не `-run=pythonscript`**: коммандлет не загружает уровни и не рендерит, а LevelEditorSubsystem в нём ненадёжен.
- Параметры передаются через переменные окружения: `DVOR_STEPS`, `DVOR_PCG`, `DVOR_SHOTS`, `DVOR_SHOT_DIR`, `DVOR_RES_X/Y`, `DVOR_RENDER_METHOD`, `DVOR_QUIT`.
- Логи пишутся в `E:\dvor2007\logs`. Ошибки помечены `[Dvor2007] FAILED`, `ERROR` и `WARN`, `run_all` их подсчитывает.
- Кадры попадают в `E:\dvor2007\shots\<время>\CAM_*.png` вместе с `manifest.json`. Сравнение с референсами: `python Tools/compare_refs.py --shots ... --refs refs/`.
- Шаг `render`: камера управляется через pilot, затем идёт прогрев 150 тиков (Lumen, VSM, стриминг текстур), после чего `AutomationLibrary.take_high_res_screenshot`. Если кадры пустые, есть флаг `-Capture` (SceneCapture2D, без TSR).
- Ассеты подменяются так: импортировать FBX/GLB или ассет с Fab в `/Game/Dvor2007/Imported/...`, вписать путь в `data/assets_map.json` и перезапустить шаг. Заглушка заменяется в тех же координатах. Поправки задаются полями `yaw_offset`, `z_offset` и `scale`.
- UV табличек проверяется по кадру `CAM_Debug_UV`. Если текст на табличке перевёрнут или зеркален, выставьте `_sign_uv_fix` (`flip_u`, `flip_v`, `swap`) в assets_map.json и пересоберите шаги.

## 6. Плагины

Ставятся скриптом в .uproject: PythonScriptPlugin, EditorScriptingUtilities, SequencerScripting, MovieRenderPipeline, ModelingToolsEditorMode, PCG, StateTree, GameplayStateTree, SmartObjects, GameplayBehaviorSmartObjects, ZoneGraph.
По флагу `-WithMetaHuman`: MetaHumanCharacter и MetaHumanCoreTech. Имена этих двух проверить в 5.8 через Edit → Plugins.
Позже, вручную: Niagara (уже в движке), MassEntity/MassCrowd (только если пойдём через Mass, см. GAMEPLAY_PLAN_RU.md), Fab (плагин лаунчера).

## 7. Рендер-настройки (Config/DefaultEngine.Dvor2007.ini)

| Параметр | Значение | Зачем |
|---|---|---|
| r.DynamicGlobalIlluminationMethod / r.ReflectionMethod | 1 / 1 | Lumen GI и отражения |
| r.Lumen.HardwareRayTracing | True (RTX 4070) | точные отражения в лужах и мокром асфальте |
| r.Shadow.Virtual.Enable | 1 | VSM |
| r.Nanite.ProjectEnabled, r.GenerateMeshDistanceFields | True | Nanite для домов и деревьев (как в Unreal Winter), SDF для Lumen |
| r.AntiAliasingMethod | 4 | TSR |
| ExtendDefaultLuminanceRange | True | экспозиция в EV100 |
| DefaultGraphicsRHI | DX12, SM6 | Nanite, HWRT |
| r.AllowStaticLighting | False | полностью динамический свет: смена день/сумерки |

Для контрольных кадров: Epic scalability, 3072×2048 (3:2, как у референсов), прогрев 150 тиков.
Финальный «киношный» рендер: Movie Render Queue с Temporal Sample 8, Spatial 1, High-Res Tiling выключен.

## 8. Картинка: как получить «уровень Unreal Winter», только осенью

**Lumen** (PPV_Global, build_lighting.py):
- Scene Lighting Quality 2, Scene Detail 2, Final Gather 2, Reflection Quality 2, Max Roughness to Trace 0.45, Reflection bounces 2. HWRT включён.
- Для интерьера квартиры: `r.Lumen.ScreenProbeGather.ScreenTraces.HZBTraversal.FullResDepth=1`. Окно делать стеклом без коллизии, Lumen Front Layer Translucency включён.
- Источники в квартире: настольная лампа 2700K, монитор (rect light) и небо через окно. Заполнение даёт Lumen, а не fill-light.

**Небо** (Overcast):
- SkyAtmosphere: Mie scattering 0.012, anisotropy 0.6.
- VolumetricCloud: нижняя граница 0.8 км, толщина 3.5 км, плотное покрытие. Стандартный материал m_SimpleVolumetricCloud, инстанс с Cloud Coverage ≈0.9 и Density ×2.
- Directional Light с атмосферным солнцем: 2.2 lux днём, Source Angle 6°, тени от облаков.
- SkyLight Real-Time Capture.
- Альтернатива для v1 быстрее и надёжнее: HDRI `farmland_overcast` или `autumn_road` (Poly Haven, CC0) в SkyLight (Specified Cubemap) плюс HDRI Backdrop.

**Туман**:
- ExponentialHeightFog: плотность 0.035, falloff 0.18, Start Distance 5 м, inscattering серо-голубой.
- Volumetric Fog включён (extinction 1.4), чтобы натриевые фонари в сумерках давали ореолы.

**Мокрота** (MPC_Dvor_Weather):
- Скаляры Wetness, PuddleAmount, WindowGlow, LeafAmount, RainIntensity.
- Все мастер-материалы при Wetness=1 темнеют (WetDarken), roughness сводится к WetRoughness (около 0.06), нормаль сглаживается.
- Один параметр управляет всем городом: сухо, сыро, после дождя. Пресеты меняют его из Python, в игре это делается через BP.

**Лужи**:
- v1: отдельные плоскости M_Dvor_Puddle с маской T_PuddleMask_* и roughness 0.025. Это около 46 случайных и несколько «героических» по референсам.
- v1.5: декали лужи (DBuffer) на асфальте.
- v2: **RVT** (Runtime Virtual Texture Volume над землёй). Земля пишет BaseColor/Roughness/Normal в RVT, маска луж задаётся там же, объекты (бордюры, листья) смешиваются с землёй по RVT. Плюс рябь от дождя: flipbook-нормаль × RainIntensity и Niagara-капли.

**Листва**:
- `pcg_leaves.py` (флаг `-Pcg`). Граф CreatePointsGrid (70 см, локальное пространство объёма) → AttributeNoise → DensityFilter (0.55..1) → TransformPoints (сдвиг ±30 см, случайный yaw, масштаб 0.09–0.16) → StaticMeshSpawner (4 варианта листа).
- Три PCGVolume: двор, улица, площадка у магазина.
- План v2:
  - вычитание дороги и луж через Difference со сплайнами;
  - плотность у бордюров и под деревьями (Distance to spline или actor);
  - кучки листьев (меши Sketchfab «Large pile of leaves»);
  - атлас настоящих листьев (ambientCG `ScatteredLeaves007` уже есть в cc0_manifest; Leaf001 добавить для атласа).
- Без PCG то же самое делается через ISM (около 3500 листьев) и 140 декалей кучек.

**Пост** (PPV_Global):
- Экспозиция Histogram, днём EV 7.5–10.5, в сумерках 3–6.
- Saturation 0.82, лёгкий сплит: холодные тени, тёплые света. White temp 6200K.
- LUT `T_LUT_Dvor_Muted` с интенсивностью 0.6. Можно перегенерировать в gen_textures.py (функция grade_muted).
- Vignette 0.35, Grain 0.18, Bloom 0.35, Motion blur 0.25.
- Камера: filmback 36×24, 17–24 мм (как телефон или мыльница 2007 года), диафрагма f/8.

**Пресеты** (build_lighting.PRESETS):
- `overcast_day`: двор, магазин, остановка.
- `dusk_evening`: фонари, окна горят (WindowGlow=1, это альфа фасадной текстуры).
- `flat_evening`: квартира, как в ref1.

## 9. Unreal Winter как ориентир (выводы исследования)

Подробности и лицензии смотрите в ASSETS_RU.md §6.
- Видео: <https://www.youtube.com/watch?v=4he3F3rBpng>. Автор Ostap Gordon, опубликовано 28.03.2023.
- Технически это UE 5.1: Lumen и Nanite на всём, включая деревья, геометрия «сырая» из 3D-редактора, почти без оптимизации, 50–70 fps в 2K на 3080 Ti. Время суток переключается клавишей.
- Сделано в Blender, с Megascans и UE 5.1 (статья 80.lv «Highly-Realistic Winter Scene Set Up in Unreal Engine 5»).
- Раздаётся собранная демка (`Doomer_28_03_2023.7z` на Google Drive), **а не проект**. Лицензии нет.
- **Вывод: ассеты и проект Unreal Winter использовать нельзя.** Это бинарная сборка без лицензии, а Megascans из неё по лицензии нельзя извлекать и распространять. Используем её только как визуальный и технический ориентир: Nanite-дома, плотная мелкая геометрия, Lumen, мягкий пасмурный свет, приглушённый грейд.
- Если хочется именно его модели, нужно написать автору (ArtStation или VK ostap_gordon) и спросить разрешение. Я ничего не отправлял.
