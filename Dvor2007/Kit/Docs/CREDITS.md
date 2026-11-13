# Credits (fill in when importing CC-BY assets)

| Asset | Author | Source URL | License |
|---|---|---|---|
| Generated textures, signs, calendar, poster «ПОЛЮС» | Dvor2007 kit | — | own |
| Fonts PT Sans / PT Serif / Fira Sans Extra Condensed / Russo One / Neucha | ParaType, Mozilla/Carrois, Jovanny Lemonad, Ivan Kudryavtsev | Google Fonts | SIL OFL 1.1 |
| CC0 surfaces | Poly Haven, ambientCG | polyhaven.com, ambientcg.com | CC0 |
| Procedural panel facades T_Panel_*, grocery labels T_Groc_* (fictional brands), price tags | Dvor2007 kit v2 | — | own |
| CC0 models (russian_food_cans_01, cigarette_pack, street_lamp_01, ...) | Poly Haven authors | polyhaven.com | CC0 |
| Old Car - VAZ 2107 (car.vaz2107) | Arkady Gribachev (prephonat) | https://sketchfab.com/3d-models/old-car-vaz-2107-91270dab9d1a47c7ba7ffaaf8c8b0beb | CC BY 4.0 |
| VAZ-2104 FREE (car.vaz2104) | sMoKi (vsevolod_smoki) | https://sketchfab.com/3d-models/vaz-2104-free-ba563a31b4754a66a5f0e7f893145922 | CC BY 4.0 |
| Gaz 24 (car.volga24) | Sergey Egelsky (egelsky) | https://sketchfab.com/3d-models/gaz-24-8492f930a3b64b52a24b7c4dff9f7b4f | CC BY 4.0 |
| PAZ 3205 (bus.paz3205) | Ford mondeo (tnikita) | https://sketchfab.com/3d-models/paz-3205-95fa1547a7c845bfb9106a5c65a2a15c | CC BY 4.0 |
| Old Soviet Bus Stop (prop.bus_shelter_ussr) | Coozy (GameDevNick) | https://sketchfab.com/3d-models/old-soviet-bus-stop-fe4d132434c24e1c8447a6d1190e8c6d | CC BY 4.0 |
| Autumn maple (tree.maple_autumn) | MasterOfTheMadWorld | https://sketchfab.com/3d-models/autumn-maple-fe8ce41c430140c1bf125ea830fe5907 | CC BY 4.0 |
| Birch Tree - Proto Series - Free (tree.birch_autumn) | BitGem | https://sketchfab.com/3d-models/birch-tree-proto-series-free-f0203eb84beb4d638d148e2116f5dbf7 | CC BY 4.0 |
| Retro CRT Computer (1990s Desktop PC) (flat.crt_pc) | MadeByYeshe | https://sketchfab.com/3d-models/retro-crt-computer-1990s-desktop-pc-ea9faf1298d24497b916c27a4ea38636 | CC BY 4.0 |

## Runtime traffic / pedestrians (2026-11-08)
- Traffic_Car_A/B (ADvorTrafficCar) reuse the VAZ-2104 FREE meshes above (sMoKi, CC BY 4.0, attribution required); no new download.
- Pedestrians Ped_1..5 (ADvorPedestrian) use the UE 5.8 template Mannequin (SKM_Manny_Simple / SKM_Quinn_Simple, MF_Unarmed_Walk_Fwd, MM_Idle) already present in Content/Characters/Mannequins (Epic template content, Unreal Engine EULA). PLACEHOLDER art, not final characters.
- D:\asset\1 (chair, hands, cigarette; CC BY 4.0) is NOT imported yet.
## First-person hands (stage 5)
- Arms: Epic Games UE5 Mannequin `SKM_Manny_Simple` (template content, placeholder only; Epic content licence / UE EULA). Procedural IK animation is own code (DvorHands.cpp).
- Props (cigarette, lighter, flame, bottle, smoke): own primitives built from Engine BasicShapes with existing project material instances; beer label = project's own generated `T_Groc_Beer` (fictional brand).
- Not used in this stage: norgeotloic hands scan (static, not rigged), localyany cigarette GLB (orientation unverified). Both remain only in D:\asset\1 with their CC BY 4.0 notes.

## SovietWorldMegaPack (Stage 6)
- Source: user-provided local pack D:\asset\SovietWorldMegaPack (Content/PostSovietWorld). No licence file found in the pack — licence/terms MUST be verified by the user before any distribution.
- Used selectively: 179 packages (benches, trashcan, playground pieces, fences, flowerbed, gas cylinder, canister, maple/birch trees, LuAZ, pillar streetlights + their materials/textures). Textures downsized to <=2048 (normals <=1024) in the D work copy before copying to /Game/PostSovietWorld (393 MB).

## Stage 7 (2026-11-08) - interior props, CC BY 4.0 (Sketchfab, downloaded via the official Download API; files in D:\asset\stage7, SHA256 verified against kitchen_/stairwell_SHA256SUMS.txt)
Changes made for Dvor2007 (CC BY "indicate changes"): imported as glTF/GLB to /Game/Dvor2007/ThirdParty/Stage7, rescaled to real-world size, partially used, LODs generated, collision replaced by simple hidden boxes.
- "Metal door with intercom || Gameready PBR" by ebuchij animeshnik - https://sketchfab.com/3d-models/metal-door-with-intercom-gameready-pbr-ad33c57cfcd047bea0853d47a7d44f62 - CC BY 4.0. Used: main leaf (mirrored, scaled 1.12x1.09 to the 99x219 entrance opening, on Door_Entrance hinge) + intercom panel/buttons on the facade. Frame and second leaf not used.
- "Soviet Era Apartment Building Mailbox" by TomasKiniulis - https://sketchfab.com/3d-models/soviet-era-apartment-building-mailbox-ccbdc1432d4b4433a02e42490a473a9e - CC BY 4.0. Two banks in the lobby; LOD1 30% / LOD2 8% on the bent doors; upper bank uses a closed door instead of the second ajar one.
- "Old-style radiator" by Vishchun - https://sketchfab.com/3d-models/old-style-radiator-e60c9859c0354bb18841d4bab0e93323 - CC BY 4.0. Assembled radiator only, scale 0.46, LODs 30%/8%.
- "Soviet Vintage Kitchen Cabinet (PBR Lowpoly)" by Vitalii.Sandula - https://sketchfab.com/3d-models/soviet-vintage-kitchen-cabinet-pbr-lowpoly-154bb3f924b64cdd935f2e196fa8a1e8 - CC BY 4.0. Kitchen buffet, scale 0.6 (181 cm tall).
- "Old Soviet Gas Stove" by shaqsh - https://sketchfab.com/3d-models/old-soviet-gas-stove-0958b0ab4e2344cc847e14355f196512 - CC BY 4.0 (author NoAI note: no dataset/training use). Oven mesh only (display background imported but not placed), scale 1.12.
- "Old soviet table || Gameready PBR" by ebuchij animeshnik - https://sketchfab.com/3d-models/old-soviet-table-gameready-pbr-6097e8347ee74a2393bc4dd3d16015cd - CC BY 4.0. Kitchen table + drawer, scale 0.375.
- SovietWorldMegaPack (D:\asset\SovietWorldMegaPack): distribution licence still UNKNOWN / not documented in the pack - do not redistribute until clarified.
- Notice textures T_S7_Notice_* : original, generated by D:\dvor2007_work\scripts\gen_s7_notices.py (fictional text, PT Sans/system fonts).

## Stage 8 (2026-11-08) - packs from D:\asset, licences NOT documented in the packs
- SovietKitchen (D:\asset\SovietKitchen -> /Game/SovietKitchen): kitchen furniture BPs, appliances, crockery, curtains, radiator, chandelier, fridge. Licence unknown (likely Fab) - clarify before any distribution.
- SovietMisc (D:\asset\SovietMisc -> /Game/SovietMisc): small props (vacuum, iron, ironing board, plants, heater, shoes, dumbbells, suitcase...). Licence unknown.
- Panelki / PostSovietWorld (D:\asset\PostSoviet\PostSovietWorld, 174-file subset -> /Game/PostSovietWorld): Door02_Enterance, Door01, EnteranceDoor01, CagedLamp(On), LampCeiling01A-C, Streetlight01/02, PipeWater01-06, trashbags, shoes, ashtrays, TV01, teapot, vase, book, skirting, dumpster, bench, wardrobe, mirror, toilet. Provenance/licence unknown, no manifest.
- M_Dvor_RainStreak / M_Dvor_RainSplash: original (scripts\s8_rain.py).
- CC-BY "Old Soviet Gas Stove" (shaqsh) and "Old soviet table" (ebuchij animeshnik) are no longer placed in the kitchen as of Stage 8 (assets remain in Content).
## Stage 15 (2026-11-09)
Cars (from D:\asset\car, no licence files shipped with the downloads; sources identified by name/face count, please double-check):
- Daewoo Matiz (drivable) - Sketchfab "Daewoo-matiz" (likely elijahforonda631, uid 61be0476f0d64a9d8b37e4cdbc430fff), CC BY 4.0 (to confirm)
- Lada 2110 - "Lada - 2110" by kostja334567 (cf0683a8d0e64d24a2d45e198c1320ad), CC BY 4.0
- GAZ-3102 Volga - artemfesenko7 (156d3329c0644057b9becce591b98fa2), CC BY 4.0
- VAZ-2106 - mirvaliyev_3d (fe54951ce9b64b4f9cee3168ab477aae) or domhathair (a73b3cdeddd846209bf7c73d5f04d20f), CC BY 4.0
- GAZ-24 (textured re-import) - egelsky (8492f930a3b64b52a24b7c4dff9f7b4f), CC BY 4.0
- Covered car - Poly Haven "covered_car", CC0
- UAZ-469 - source unknown (licence unverified)
- Mercedes W124 - Meshy-AI generated file (Meshy terms, licence unverified)
Modifications: decimated, re-oriented, rescaled to real size, wheels split/merged, materials recoloured.
Arms: MakeHuman / MPFB2 system assets (male base mesh, game_engine rig, skin middleage_caucasian_male, clothes male_casualsuit02), CC0 - https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html
Smoke sprites: Kenney "Smoke Particles" (whitePuff00/06/12/18), CC0 - https://opengameart.org/content/smoke-particle-assets

## Stage 15b — Autumn leaves (Quixel Megascans via Fab)

Licence: Fab Standard License (Quixel Megascans, listed free on Fab, Nov 2026). UE-project use only; source files are not redistributed with the project. Textures were downscaled on import (decals 4096 px, surfaces/atlases 2048 px), colour-graded darker/desaturated and given a wetness term in our own materials (`M_DvorLeafDecal`, `M_DvorLeafCard`). Content path: `/Game/Dvor2007/ThirdParty/Megascans/Autumn/`.

| Asset (Megascans id) | Type | Used as | Fab listing |
|---|---|---|---|
| Poplar Leaf Patches (shdiqqh) | decal | `MI_LeafDecal_Poplar` — patches on asphalt at entrances, car gaps, corners | https://www.fab.com/listings/10597155-1c81-4f9a-a4ac-57946a5f64e6 |
| Dry Leaves Litter (sg3mgln) | decal strip | `MI_LeafDecal_DryLitter` — strips along kerbs | https://www.fab.com/listings/a04910ae-dd3b-473c-842a-30c0dab5031e |
| Autumn Leaves Scatter (sj2n22l) | decal | `MI_LeafDecal_Scatter` — sparse blown leaves | https://www.fab.com/listings/bf8bc613-0637-4aba-acaf-ed3565214554 |
| Moist Fallen Leaves (rmqlw0p0) | surface | `MI_LeafBlend_Moist` — wet litter at puddle rims / doorsteps | https://www.fab.com/listings/1eb8ff02-d0f9-4ac7-ac7b-bf6ded352635 |
| Fallen Autumn Leaves (udroceikw) | surface | `MI_LeafBlend_Fallen` — lawn edges, under maples | https://www.fab.com/listings/932dfb39-eceb-4ec3-b803-660c58a54d96 |
| Birch Autumn Leaves (tigpdd0aw) | surface | `MI_LeafBlend_Birch` — lawn edges, under birches | https://www.fab.com/listings/de80b955-e034-46a8-9785-1b615ea15136 |
| Forest Mulch (tjmnaerdy) | surface | `MI_LeafBlend_Mulch` — island benches, block D | https://www.fab.com/listings/160a3f7f-fa82-48e9-b886-e4b4ebcb1040 |
| Wet Soil Ground (shqnchva) | surface | `MI_LeafBlend_WetSoil` — block D entrances | https://www.fab.com/listings/bfae5e52-8e11-47b9-9863-efc977f70577 |
| Maple Leaf (qkgmI2) | atlas | `MI_LeafCard_Maple` — 3D leaf cards (ISM) | https://www.fab.com/listings/2b60baaa-f960-43a2-acb9-2f6c8d0b73ea |
| Birch (rhrjktp2) | atlas | `MI_LeafCard_Birch` — 3D leaf cards (ISM) | https://www.fab.com/listings/9711b5f3-072a-4158-9776-dfd7d9646ae5 |

Replaced: the procedural placeholder leaf decals (`LeafDecal_*`, `S11_LeafDecal_*`, generated `T_LeafDecal_Cluster_*`) are hidden in the level; the old `Leaves_ISM_*` cards now use the Megascans maple/birch atlases.

## Excluded assets (stage 16)
- EXCLUDED - 'AK-47' by Lokeig, https://sketchfab.com/3d-models/ak-47-384565b1779c450b90397232163e4e6d - licence CC BY-NC (Attribution-NonCommercial), non-commercial only. Per the owner's decision it is NOT used, NOT imported and must not be added to the project (downloaded files on D:\asset\combat are left untouched). A commercially usable AK model must be sourced separately before any combat work.


## Stage 16 (code + apartment items)
- T_Blood_Splat0..3 (/Game/Dvor2007/FX/Blood): own procedural textures generated for this project (no third-party source). Test blood, placeholder.
- M_DvorBloodDecal / MI_Blood_Splat0..3 / M_DvorBloodDrop / M_DvorScreen / M_DvorCarPBR2 / T_DvorWhiteMask / T_DvorBlackMask: own materials/textures.
- CRT screen text ("Wake up, Seregga...", "The Matrix has you...", "Follow the white rabbit.", "Knock, knock, Seregga."): short homage lines to The Matrix (1999), rendered at runtime with the engine font DroidSansMono; no film assets used.
- Picture_OverBed (+_part01) removed from L_Flat (the oval frame on the wall carpet).
