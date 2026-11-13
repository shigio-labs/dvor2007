# Stage 8 notes (2026-11-08, UTC+4)
Rebuild order (editor Python, after the Stage 7 opening build):
1. s8_kitchen.py (DVOR_STAGE8K) 2. s8_flat.py (DVOR_STAGE8F) 3. s8_stair.py (DVOR_STAGE8S) 4. s8_exterior.py (DVOR_STAGE8E)
5. s8_light.py (env DVOR_S8L) 6. s8_rain.py 7. s8_fixups.py 8. s8_checks.py (verification only). Helpers: s8_lib.py. All in D:\dvor2007_work\scripts.
C++: DvorRain (splashes, thinner drops), DvorAutoPilot (new shots/route). build.ps1 uses -NoHotReloadFromIDE (editor LiveCoding running).
Lighting preset overcast_day in build_lighting.py updated to the Stage 8 values (sun 1.5, sky 0.7, fog 0.045, bias -0.65, glow 0.1).
Pending: yard compaction, panel facade seams/windows pass, puddle/wet materials, visual check of Door02 outer face.