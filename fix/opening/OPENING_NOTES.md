# Двор2007 — opening (квартира → подъезд → двор), 2026-11-08 (UTC+4)

Пересборка: в редакторе `import dvor.build_opening as b; b.run()` (tag DVOR_OPENING). Повторный build_flat/build_courtyard затрёт opening — после них снова run().
Бэкап оригиналов: E:\dvor2007\backups\flat_start_20261108_043949\ (csv SHA256 + JOURNAL.md; material_usage\ — 40 исходных материалов).

## Лицензии
- Новые модели/текстуры: Poly Haven (CC0, атрибуция не нужна), из E:\dvor2007_assets. ACG_* — ambientCG (CC0), были в проекте раньше. Sketchfab и покупки не использовались.

## Временные (box/процедурные) элементы
Стены/проёмы/наличники, лестница (ступени, площадки, перила, невидимые ограждения), матрас/одеяло/подушка, двери (DvorDoor), почтовые ящики, вешалка/пальто, капли дождя (ISM-цилиндры, M_Dvor_RainDrop).

## Ограничения
- Нет рук от 1-го лица, звука дождя, брызг/луж-эффектов (мокрые поверхности — только материал).
- Лестница вверх выше N680 не построена (заглушка + перила); ST-панель фасада над входом сжата 280→180 см.
- Реальный WASD/мышь не проверены (только InputKey-симуляция); FPS в standalone ~19 средн. за 51 с с прогревом — steady FPS не измерен.
- Ошибки Bad MeshDescription у bus_paz3205/car_vaz2104 — существовали до этой работы.
- NVIDIA DXCache пишет на C (вне контроля проекта).

## Производительность (статус 2026-11-08 05:31 UTC+4)
- Цифра ~19 FPS — НЕ steady-замер: opening_game3_20261108_052256.log, 995 кадров за 51 с от «up for play» до выхода, включая прогрев/догрузку шейдеров; 1280x720 windowed, Scalability Epic(3), Lumen HW RT, VSM, Nanite, DX12, RTX 4070. Отдельно квартира/двор не мерились.
- Проверено по коду: дождь = 1 актор DvorRain с 1 ISM (2600 инстансов, BatchUpdateInstancesTransforms раз в кадр, 2 line trace на респаун), без тысяч акторов/MID.
- Подготовлен замер: fix\opening\perf\perf_game.py (прогрев до 12 с без хитчей >100 мс, затем 40 с квартира + 40 с двор, csvprofile, perf.json). Не запущен: с 05:28 открыт пользовательский редактор Dvor2007 (pid 32024), GPU 96% — замер был бы искажён.

## Warm perf (2026-11-08 05:45–05:47 UTC+4) — ~19 FPS was a measurement artefact
Standalone `-game -windowed -ResX=1280 -ResY=720`, DX12, RTX 4070, sg.*=3 (Epic), Lumen HW RT, VSM, Nanite, TSR (AA=4), ScreenPercentage default, VSync 0, t.MaxFPS 0.
Autopilot -DvorAuto=perf (C++ ADvorAutoPilot): warm-up until 12 s without frames >100 ms and 0 shader jobs (flat 13.1 s), get up via E, 40 s per zone.
- Flat (bed spot): 94.0 FPS avg, median 10.43 ms, p95 12.47, p99 13.29, max 30.3; game 2.5 ms, render 10.6, RHI 3.6, GPU 10.1 ms.
- Courtyard with rain (555,-4178): 105.9 FPS avg, median 9.20 ms, p95 11.40, p99 12.36, max 15.8; game 2.6, render 9.4, GPU 8.8 ms.
Report: E:\dvor2007\fix\auto\perf_before_20261108_054513\auto_perf.json, log E:\dvor2007\logs\auto_perf_before_20261108_054513.log.
No optimisation needed; nothing changed for perf. Shader compilation uses only 2 local workers (DevOptions.Shaders NumUnusedShaderCompilingThreads=14), so first launches after material changes are slow.

## Stage 3: traffic + pedestrians (2026-11-08 06:45-07:10 UTC+4)
- Rain: cover/kill traces now follow the wind-slanted fall direction, cover traced from the sky down. Route run route2: in_flat/in_hall/in_stair/in_lobby/under_canopy = 0/0/0/0/0 (was 2 in flat and 2 under the canopy).
- Autopilot screenshots: FScreenshotRequest -> PNG files written (route2 r01..r05, traffic1 x4). Visual content NOT inspected by eye (file transfer refused by the root policy); only luma stats (mean 100-114, 0% black).
- ADvorTrafficCar x2 (VAZ-2104, scale 1.45, separate wheels on pivots, 2 shadowless headlights), loop with 700 cm chamfers (-2200..6200, -3500..3800), 400 cm/s, box sweep clear.
  traffic2: wheel turns = distance/(2*pi*R) exactly, spin direction calibrated; stops for the player (speed 0, closest 258 cm to the box), resumes at 400 cm/s; player walking into the car side stays >= 42.9 cm from the box (capsule radius 34).
- ADvorPedestrian x5 (Manny/Quinn placeholders, dark tints, walk/idle loops, play rate = speed/300), limited ping-pong patrols; all walking, stuck=0 after Ped_3 was moved to x=5750 (tree). Player vs pedestrian: centre distance 68.1 cm (34+34), no penetration; the pedestrian waits.
- 70 Walker_* primitive parts hidden (HiddenInGame, no collision, tag DVOR_HIDDEN_DUMMY). Babushka dummies on the benches are still primitives.
- Car_Parked_05 (VAZ-2104 at ~0.68 scale, 2.8 m long) scaled to 1.45.
- Route route2: 24/24 waypoints ok, 0 stuck, doors ok, get up after 2.20 s.
- Perf: a foreign CUDA job (python longrun_runner.py, E:\aoii, started 06:18) is using the RTX 4070 at ~95%, so the numbers are not comparable with 05:45. A/B in the same conditions: no traffic flat 69.7 / yard 73.8 FPS; full flat 64.7 / yard 82.5 FPS; no headlights 66.8 / 82.1. Traffic/pedestrian cost is within noise. Re-measure when the GPU is free.
- Switches: -DvorNoTraffic, -DvorNoCarLights. Backup: D:\dvor2007_work\backups\stage3_traffic_20261108_064544.
## Stage 4: more cars (2026-11-08 08:39-08:55 UTC+4)
- Parked row along Block A made consistent (perpendicular to the curb y=-4140), entrances kept clear (>= 250 cm from door axes -2650/520/3350/6350):
  Car_Parked_00 yaw 90->0; Car_Parked_02 (-300,-3880) yaw 92 -> (-300,-3900) yaw 182; Car_Parked_03 Volga (500,-3900), right in front of the player's entrance -> (4800,-3900) yaw -2; Car_Parked_05 VAZ-2104 (3400,-3900), in front of entrance 3 -> (4100,-3900) yaw 180.
- New static cars (existing CC BY meshes): Car_Parked_07 VAZ-2107 (5400,-3900); Car_Parked_08 VAZ-2107 (200,4400) parallel to Block C; Car_Parked_09 Volga + wheels (2100,4400). The first north spots (1500/5000) were rejected by the overlap test (trees).
- Moving: Traffic_Car_C added (3 VAZ-2104 on the same loop, starts spaced by L/3, L=297.6 m). Code: the car-car deadlock breaker now fires only for a mutual car wait, so a car queued behind a car waiting for the player cannot drive into it; autotest gained a car-gap monitor and a 40 s queue test.
- Checks per placement (editor): no overlap, lane gap >= 72 cm, pedestrian paths >= 480 cm, autopilot route >= 516 cm, bottom vs ground 0..-2 cm.
- traffic3: min car-car gap 260 cm over the whole run (no overlap); queue: A stopped for the player 34.6 s, C waited behind A ("car"), all 3 at 400 cm/s 10 s after release; stop for player ok (252 cm); wheel turns = distance/(2*pi*R); peds 5/5 walking, stuck 0. After a queue the cars keep driving as a convoy (same speed).
- route3: 24/24 ok, 0 stuck, doors ok, rain indoors 0.
- Perf (NOT comparable, foreign CUDA job on the GPU): flat 64.4 / yard 65.0 FPS, game thread ~4 ms.
- C: the NVIDIA driver shader cache (%LOCALAPPDATA%\NVIDIA\DXCache) grew ~0.5 GB during the runs; C free 2770 -> 2590 MB. Driver-controlled, not deleted.
## Stage 5 — руки от первого лица: курение (C) и пиво (B) — 2026-11-08

**Что сделано (код, `Source/Dvor2007/DvorHands.h/.cpp`, `DvorCharacter`, `DvorHUD`, `DvorAutoPilot`):**
- `UDvorHandsComponent` прикреплён к камере. Руки — **плейсхолдер**: Epic `SKM_Manny_Simple` (шаблонный манекен, уже был в проекте) на `UPoseableMeshComponent`, тёмный тинт «Paint Tint» (выглядит как рукава/перчатки). Голова и ноги схлопнуты (scale 0.001 на neck_01/thigh_*), тень не отбрасывают. Меш виден только во время действия; в покое рук нет.
- Анимация **процедурная, своя**: two-bone IK (AnimationCore::SolveTwoBoneIK) плеча/предплечья, ориентация кисти по ключевым кадрам (ладонь/большой палец в пространстве камеры), частичный твист предплечья, сгибание пальцев (оси калибруются автоматически по ref-позе). Хват бутылки подбирается автоматически (`CalibrateBottle`: curl 0.90, отступ 6.0 см, зазор пальцев ≥0.4 см до стекла).
- Сканы рук Norgeot (`D:\asset\1`) **не используются**: они статичные (0 скинов/костей/анимаций), для честной анимации нужен риг+веса — не сделано в этом этапе.
- Пропсы — свои примитивы (Engine BasicShapes) с материалами проекта: сигарета (бумага `MI_Col_CigPaper` + фильтр-MID), тлеющий кончик (эмиссив + point light 1.5–8.5 lm), зажигалка (`MI_Col_CigPack` тинт + `MI_Col_Chrome`), пламя (эмиссив + мерцающий point light ~28 lm, без теней), бутылка 0.5 (тело `MI_Sign_Groc_Beer` — собственная вымышленная этикетка проекта, плечо/горло `MI_Glass_BottleNeck`, пробка хром). Дым — 18 полупрозрачных сфер (MID от `MI_Glass_BottleNeck`), выдох изо рта + струйка с кончика.
- GLB сигареты localyany **не импортирован**: bbox 0.93×3.15×10.75 (не круглый Ø0.8 цилиндр, смещён от начала координат), где фильтр — без просмотра не определить. Остался свой примитив; credits не меняются.

**Управление и правила:**
- **C — закурить.** Цикл 11.3 с: достать (0–0.9) → поднять (0.9–1.6) → прикурить зажигалкой левой рукой + 1-я затяжка (1.6–4.2; пламя 2.0–3.8, огонёк с 2.9) → опустить → держать → 2-я затяжка (7.3–8.6) → опустить → выдох → убрать (10.4–11.3). Повторное C после 4.2 с — докурить досрочно (0.7 с убрать). Кулдаун 4 с. Бонуса нет (косметика).
- **B — глоток пива.** Цикл 4.0 с: достать → поднять → глоток (1.5–2.6, засчитывается в 2.5) → опустить → убрать. Кулдаун 1 с. В бутылке 4 глотка на сессию, затем «Пиво кончилось.»
- **Бонус (чисто игровой условный пауэрап, не медицинский эффект):** +10 % к скорости ходьбы и бега (320→352, 540→594) на 45 с. Новый глоток обновляет таймер до 45 с, множитель **не складывается**. По истечении скорость возвращается к базовой. Ничего не сохраняется: новая сессия = 4 глотка, без эффекта. HUD внизу слева: «Пиво: +10% к скорости, N с (глотков осталось: K)».
- Блокировки: лёжа и во время вставания C/B не работают («Сначала встань.»); во время одного действия второе — «Руки заняты.»; на бегу/в прыжке не начать. Повтор B во время глотка игнорируется.
- Прерывания: Shift (бег), Space (прыжок), падение >0.15 с — руки быстро убираются (0.35 с), пламя гаснет; если глоток не дошёл до 2.5 с — бонуса нет, глоток не списан. E (двери) работает всегда. Камера действиями не управляется (руки в пространстве камеры) — переходов камеры нет.

**Тесты** (`run_auto.ps1 -Scenario hands`, симулированные клавиши через `PlayerController::InputKey` → Enhanced Input; реальной клавиатурой не проверено):
- `D:\dvor2007_work\auto\hands4_20261108_152914\auto_hands.json` — **57/57 PASS**: блокировка лёжа/при вставании, полный цикл C с таймлайном фаз, B во время курения = busy, спам C в кулдауне, досрочное докуривание, прерывание Shift при прикуривании, полный глоток, скорость 352/594, прерывание прыжком без бонуса и без обновления таймера, обновление таймера без стака, 4 глотка → empty, истечение эффекта → 320/540.
- Метрики (камера, см): фильтр↔губы на затяжке 0.0 (IK достаёт), пламя↔кончик 1.6, горлышко↔губы 0.0, ближайшая кость руки к камере 13.6 (сигарета) / 20.8 (пиво) — дальше near plane 10; пальцы↔поверхность бутылки 0.40…1.57 (без проникновения). Пальцы на экране в позе «держать», запястье у правого края (вне кадра — норм для FP). Проверки клиппинга со стенами нет (руки могут входить в стену вплотную).
- Скриншоты (PNG, **визуально не проверены** — просмотр с D заблокирован): `hands_smoke_light/drag1/hold/drag2/exhale`, `hands_beer_hold/sip/status` в той же папке; средняя яркость 100–130/255 (кадры не пустые).
- Регресс: `traffic4_20261108_153145` — как traffic3 (stop 3.8 s, gap 260, очередь работает); route: `route4_…153354` 2 STUCK (автопилот упёрся в ожидающего пешехода/остановившуюся машину на севере двора; зависит от тайминга трафика), повтор `route5_…153631` 0 STUCK, `route6_notraffic_…153838` 0 STUCK.

**Бэкап:** `D:\dvor2007_work\backups\stage5_hands_20261108_151049` (Source, Maps, CREDITS/OPENING_NOTES .bak, sha256.csv, JOURNAL.md). Карты и ассеты в этом этапе не менялись.

## Stage 6 — compact courtyard v2 + SovietWorldMegaPack decor (2026-11-08, Grok Bot)
- Block_A_West (flat, opening, entrance, lamps) untouched. Block_B_North regenerated (panel_blocks) at cx 5000 / y -4000..0 (face x=4400), Block_C_East at cx 1000 / x -3600..5600 (face y=0). Yard interior ~80x45 m (was ~98x90). Far_1 dx -4665, Far_2 dy -8165, Far_3 (-3390,-1995).
- Courtyard traffic removed (3 DvorTrafficCar + 54 ROUTE points); traffic autotest now reports traffic_removed_by_design and checks 5 pedestrians (re-pathed).
- New layout: drive along A/B/C with curbs, curbed island (mud) x -2800..3200 y -3300..-1400 with pack playground (ladder frame BP_Playgruond_01, teeter, basket, slide, sandbox), bench sets, flowerbed; lawn strips with low pack fences, pack maple shrubs (every 3rd bare) along facades, maple + bare birch trees (leaf slot -> M_Dvor_Invisible), 6 cold 6200K pillar streetlights (tag STREETLIGHT_COLD), warm 2200K entrance lamps from panel_blocks, puddles, leaf decals, 8 existing Soviet car models moved to parking slots + pack LuAZ (BP_Luaz); 2 primitive kit cars deleted.
- Script: D:\dvor2007_work\scripts\step_q_compact2.py (marker DVOR_COMPACT2_MARK), step_r_ped5.py. config.BLOCKS NOT updated: a full rebuild via build_courtyard would restore the old layout.

## Stage 7 (2026-11-08, Grok Bot) - interiors first: exposure, PC bug, kitchen, stairwell, doors
Backup before work: D:\dvor2007_work\backups\stage7_interior_20261108_182945 (sha256.csv).
Scripts (D:\dvor2007_work\scripts, run with run_ue.ps1 -Extra '-nullrhi'); all re-runnable unless noted. Do NOT run full build_courtyard / regenerate config.BLOCKS (Stage 6 compact yard would be lost).
1. step_s3_exposure.py (env DVOR_EXPO json; final: out_bias -0.35 out_min -0.5 out_max 8 in_bias -0.4 in_min -1.5 in_max 5): PPV_Global, sun disk off + angle 1.5, WindowGlow 0.07, streetlights warm 3000 cd / cold 2000 cd 5600K, LampHead SI 0.8, BulbGlow SI 10, LeafDecal_* x0.22 (guarded), EXPO_Flat (L_Flat) + EXPO_Stairwell (L_Courtyard) = ADvorExposureZone (new C++; box is QueryOnly/ignore-all so the bounded PP works but traces ignore it). build_lighting PRESETS.overcast_day synced.
2. step_s4_flat_kitchen.py (NOT idempotent for the Core1 split / Hall_Wall_L removal - run only on the backup state): CRT PC set moved from outside the facade (pivot offset, was y -4404..-4350) onto the desk; primitive PC boxes removed; per-wall wallpaper tiling S7_WP_*; kitchen + corridor x 806..1180 y -5132..-4492 cut into Block_A_West_Core1 (-> Core1a..d), facade panel instance P_W1_1_D#14 replaced by S7_KFacadeFill_* around a 200x150 window; hall doorway y -5010..-4930.
3. step_s6_import.py: imports the six CC-BY props from D:\asset\stage7 + T_S7_* textures. step_s6_place.py (tag DVOR_STAGE7A): buffet, oven, table, mailboxes, radiator, entrance-door skin (attached to Door_Entrance Hinge; cube leaf hidden but still the collider), intercom; LODs.
4. step_s5_stairwell.py (tag DVOR_STAGE7S): whitewash walls, blue dado incl. sloped flight parts, plaster under landings, railing bars, risers/heating pipe, el. panel, wiring, switch, notices, light levels, lobby cold tube, leatherette + quilting/handles/lock/peephole/number plate on Door_Apartment (movable details on its Hinge) and Op_NeighbourDoor_N400.
5. step_s7_nocollision.py: decorative Stage-7 meshes -> NoCollision profile (core.spawn_mesh now also sets the profile; before that collision=False was NOT persisted). step_s7_checks.py: capsule sweeps hall->corridor->kitchen, AABB overlaps, bounds.
Placeholders (labelled PH_*, folder Stage7/Kitchen/Placeholder): fridge, sink unit, work cabinet, wall cabinets - no licensed mesh yet.
