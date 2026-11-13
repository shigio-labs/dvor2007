# Kit v2 (29.10.2026): только бесплатные ассеты

Новое:
- `Content/Python/dvor/panel_blocks.py`: процедурные панельные дома серий 1-515/9, P-44 и 1-464 вместо платного Fab-генератора. Включается флагом `_procedural_panels` в assets_map.json (по умолчанию включён). Серия задаётся полем `series` в `config.BLOCKS`.
- `Content/Python/dvor/grocery.py`: товары на полках, инстансами, с вымышленными этикетками или замаппленными мешами `groc.*`.
- `Content/Python/dvor/build_shop_interior.py` и шаг `shop`: уровень `L_ShopInterior` в точке `config.SHOP_INTERIOR_ORIGIN` (-30000,0,0).
- `Content/Python/dvor/import_free.py` и шаг `import`: автоимпорт из `SourceArt/CC0Models` и `SourceArt/ThirdPartyRaw/<uid|logical>` (Interchange, объединение мешей). Результат пишется в `data/assets_map.auto.json`.
- `Tools/gen_free_textures.py`: 42 текстуры панелей `T_Panel_*`, 26 этикеток `T_Groc_*`, ценники, вывески отделов. Всё уже сгенерировано и лежит в `SourceArt/Textures`.
- `Tools/fetch_cc0.py`: секция `polyhaven_models` (13 CC0-моделей, glTF 1k) и 3 новые поверхности.
- Камеры `CAM_ShopInterior` и `CAM_PanelFacade` в ref_cameras.json.

Изменено:
- `build_courtyard.build_blocks`: порядок источников такой: реальный меш из assets_map, затем panel_blocks, затем серые коробки v1 (при ошибке).
- `core.asset_map()`: подмешивает `assets_map.auto.json` и добавлен `reset_asset_map()`.
- `build_all`: шаги `import` и `shop`. В persistent подгружается `L_ShopInterior`, если он есть.
- Шаги по умолчанию в `dvor_run.py` и `run_all.ps1`: `setup,import,flat,courtyard,shop,persistent(,render)`.
- `assets_map.json`: бесплатные источники и поля `uid`, новые ключи `groc.*`, `shop.*`, `*_ph`, поверхности `tiles_shop_in` и `concrete_precast`. Копия старой версии лежит в `assets_map_v1.json`.
- `Docs/ASSETS_RU.md`: добавлен раздел «0. Бесплатный набор». Копия старой версии лежит в `ASSETS_RU_v1.md`.

Не проверено в UE (на боксе нет GPU и UE): скрипты прошли только компиляцию и прогон на mock-модуле `unreal`. Проверить по первому рендеру:
- ориентацию текстур панелей и этикеток на кубах (через `_sign_uv_fix`, как у табличек);
- работу Interchange-пайплайна `/Interchange/Pipelines/DefaultAssetsPipeline` в 5.8 (если его нет, импорт идёт обычным AssetImportTask).
