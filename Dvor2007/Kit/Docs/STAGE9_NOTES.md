# STAGE 9 — applied map checkpoint, 2026-11-09 01:23 Europe/Astrakhan (UTC+4)

Status: maps applied and regression-tested. NOT a declaration that every t33u requirement is complete: preventive seat camera sweep / dynamic stand-space revalidation and eyes-on visual approval remain outstanding.

## Backup and scope
Pre-change backup: D:\dvor2007_work\backups\stage9_20261109_002640 (1730 files, about 592 MB, sha256.csv).
Project: E:\dvor2007\Dvor2007. UE 5.8.4: D:\UE_5.8.
No full old-generator rebuild. New scripts are guarded against repeating their initial placement. Do not rerun initial placement blindly; later fix scripts deliberately adjust their own Stage9 actors.
No source files were read via an alternate tool after the 00:52 correction. Only new scripts, map objects and generated test metadata were used. No screenshot root restriction bypass, no image attachment reads, no outside assets, no unknown executable, no process termination, no CUDA changes.

## Applied
- Kitchen furniture and authored assembly preserved. Table, both stools and chair position audit: exact original transforms. Added local ceiling fixture and switch linkage, not a kitchen rearrangement.
- Authored Panelki SM_Bed_Base/Mattress/Blanket01/Pillow01 replace five old bed actors reversibly. New bed footprint approximately x414.8..507.8 y-4914.7..-4706.0 cm, frame head height126.7 cm. Wake camera (461,-4880,770), existing 2.2 s get-up retained and tested.
- Bathroom carved out only within existing Core1d: 2.94 x 2.48 m clear envelope, floor680 ceiling945. Bathtub/shower, sink, toilet, mirror, towel, ceiling/walls/floor, local light. 80 x205 cm moving DvorDoor aperture. Core split into retaining pieces; fixed trims stay separate. Door reaches -100 degrees. Walk in, close, reopen, walk out tested.
- Corridor shoes, boots, suitcase at wall, no route blockage.
- N400 neighbour door rotated180 about its existing centre, not its corner. Stair lamps capped115 intensity, temperature3200K. Apt/bath fixed trim actors audited unparented (9).
- 49 vertical Plane posters/signs corrected per actor normal; measured mesh U=local+X,V=local+Y. U now horizontal/viewer-right, V down, old height/width scales swapped. Includes flat calendar/band poster and outdoor/shop notices. Debug UV sign hidden. This is transform/normal validation, NOT eyes-on text/UV confirmation.
- 57 laundry actors/ISM buckets hidden (53 existing +4 copied with closure), 52 seated primitive NPC parts hidden; reversible, not deleted. All5 walking pedestrians retained.
- REAL courtyard compaction: western closure cloned from detailed existing 40m panel block, 82 components transformed180degrees; native core collision kept. D bounds x-3650..-2450,y-3950..50,z0..2720 cm. Existing eastern B moved5m west, associated benches/trash followed.
- Yard before94x45m, after63.5x45m, width/area reduction32.4%, 4230 ->2857.5m2. SW gap5.5m, SE gap5m. This is somewhat wider than suggested40–60m target, but is a real32.4% reduction plus physical/visual closure, not just camera composition. Doors/cars remain human scale.
- 34 low props in new-block footprint hidden, five walking patrols adjusted. Ped2/Ped3 final routes use player-route-proven clear lanes after first test reported stuck events.
- Overcast autumn pass: sun1.15 soft angle9, sky0.85 with cool diffuse fill; global exposure bias-.40,saturation.78,contrast.96; fog.037. Indoor PP volumes unchanged. No claim of visual approval.
- 5 local switches: Room, Desk, Kitchen, Hall, Bathroom. Only assigned local lights and fixture slots; sunlight/environment not linked. Final room plate at(600,-4911,820), moved clear of open door,TV and west-wall furniture after real test failures.
- 3 active seats: kitchen StoolA, BenchA, BenchIsland. E sit/stand, Space stand, movement/sprint lock, short reach, occupancy, spam guard. C full smoke and B sip/boost complete while seated. Capsule stays at original standing point; no seat teleport.
- Chair and StoolB interactions were actually tested and failed approach/clearance. Their interaction hitboxes were disabled, furniture untouched. Do not count those2 as working seats. Failure logs retained.

## Tests and evidence
- Final interact:86 PASS,0 FAIL. auto\stage9_interact_final_20261109_011044\auto_interact.json. Contains local switch visibility counts, bathroom cycle, E/Space/spam, occupied seat denial, seated camera height, sampled camera/capsule overlaps, standing position unchanged, release and walking exit, complete seated C/B. Test-only TP positioning explicitly logged; it is not evidence of walking the whole route.
- Full final walking route:37 waypoint segments,STUCK0,no fallback relocation; get-up2.2042s. auto\stage9_route_final_20261109_012041\auto_route.json. Room/kitchen/hall/corridor/stair/lobby/under-canopy rain counts0 in sampled checks.
- Existing hands regression:57 PASS,0 FAIL; boost refresh/no stacking/expiry. auto\stage9_hands_20261109_010546\auto_hands.json.
- Final walkers:5 present,moving traffic0; all5 travelled about10.0–14.4m during observation,stuck0. auto\stage9_walkers_final_20261109_011906\auto_traffic.json.
- Structural audit:21 PASS,0 FAIL. auto\ed_S9CHECKS_FINAL_20261109_011801\stage9_checks.json. Terrain-aligned human capsules clear at5 entrances,SW/SE passages,D approach,bath aisle; closure collision QUERY_AND_PHYSICS;49 poster-plane axes upright;9 trims unparented; kitchen transforms unchanged. Earlier audit failures were test setup issues (capsule feet inside raised lawns, counting non-plane backing cubes); those logs retained, corrected method explicit in s9_checks.py.
- Perf1280x720,RTX4070,DX12,40s samples: label flat85.37fps,p95 13.94ms; yard77.57fps,p95 14.26ms. IMPORTANT perf's 'flat' sample pawn was(1036.8,-5338.6,770.2), inside the new bathroom, not main room; do not represent it as main-room performance. auto\stage9_perf_20261109_011311\auto_perf.json.
- Initial failed interaction runs retained: stage9_interact,interact2,interact3. Failures not hidden; final active scope excludes2 failed extra spots.

## Screenshots (not viewed / not transferred)
Runtime created PNGs in auto\stage9_interact_final_20261109_011044: new bed lying/standing,lights off/on,kitchen seated+beer+smoke,corridor,bath interior/door,bench+beer,two yard corners,island seat.
Better poster/door viewpoints: auto\stage9_detailshots_20261109_011955: calendar,band poster,outdoor notice,shop poster,apartment door from flat and landing,N400 neighbour door from its accessible landing.
The earlier 's9_13_stair_door_other_side' screenshot is NOT a valid opposite-side N400 view: TP was adjusted to an upper floor because behind N400 is solid/nonplayable. Do not use it to claim both N400 faces were visually checked. New apartment-door two-side shots are correctly positioned; N400 opposite-side visual remains unavailable.
Additional route screenshots: auto\stage9_route_final_20261109_012041.
No image pixels have been read. No claim of beauty, upright readable text, correct quilted face, or finished lighting without eyes-on review.

## Remaining blockers / limitations
1. Compiled seat implementation has NO active swept camera collision avoidance and NO revalidation if a dynamic object enters the preserved stand spot. Sampled clear overlaps/entry-exit tests do not replace prevention. Current3 static placements pass their tested approaches, but generalized collision-safe sitting is not complete. Need sanctioned native source access to E:\dvor2007\Dvor2007\Source\Dvor2007\DvorCharacter.h/.cpp and relevant Seat/AutoPilot files, then reviewed change/build/tests. Earlier structured Read denial was 'Path is outside the allowed local-exec root'; do not read that source via Shell/UE/Python/staging/copy. User must adjust the allowed native local-exec scope if this is to continue; no bypass.
2. Visual review of bed/mood/poster lettering/front faces still needed through an approved screenshot access path or owner's review. D/E screenshot transfer restrictions remain; do not route around them.
3. Chair/StoolB are decorative only (interactions disabled). Only stool+bench types active.
4. N400 reverse-side screenshot is not valid/available from playable space. Existing staircase foreground railing loop not reshaped in this pass.
5. build_lighting.py preset not updated because source access is restricted; applied map values are saved, an old full generator would undo work and must NOT be run.

## Assets, licence, state
Selective Panelki additions already copied earlier:62 packages,about258MB,copy log inventory\stage9_copy_log.txt. Bed,bath fixtures,balconies are local pack subset; no additional pack import in this continuation. Panelki/PostSoviet pack licence remains UNKNOWN; no redistribution clearance claimed. Pack inspected previously: modular facade kit, no procedural builder scripts/plugins. Closure uses existing authored project block, not an unknown executable.
Map hash inventory: inventory\stage9_final_map_sha256.csv (recorded before final no-geometry ped-path change; refresh at close).
Latest observed free space:C about2.9GB,E5609MB,D about577GB. NVIDIA DXCache824MB,unchanged from Stage8; no cache cleanup.
UE editor and automated games all exited. User game was NOT launched at finish. Foreign applications/jobs untouched.