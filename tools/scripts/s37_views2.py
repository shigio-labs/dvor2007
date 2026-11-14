# Stage 37: unlit orthographic maps of the yard + a few unlit perspective views (read-only).
import unreal
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
out = []
# maps: north is +Y; with up_yaw=90 the picture's top is +Y... (camera looks down, its "up" follows yaw)
out.append(scap('omap_all', (-800, -2000, 6000), (-800, -2000, 0), ortho=11000, up_yaw=90, w=1800, h=1012))
out.append(scap('omap_home', (500, -3900, 3000), (500, -3900, 0), ortho=3200, up_yaw=90))
out.append(scap('omap_route1', (-1500, -3900, 3000), (-1500, -3900, 0), ortho=3200, up_yaw=90))
out.append(scap('omap_route2', (-3600, -3300, 3000), (-3600, -3300, 0), ortho=3200, up_yaw=90))
out.append(scap('omap_island', (300, -2700, 3000), (300, -2700, 0), ortho=5200, up_yaw=90))
out.append(scap('u_balcony', (540, -4440, 835), (300, -2600, 60), fov=90))
out.append(scap('u_walk_west', (300, -4260, 160), (-2500, -4250, 150), fov=80))
out.append(scap('u_bedroom', (760, -4880, 840), (470, -4560, 760), fov=90))
out.append(scap('u_bed', (700, -4640, 850), (470, -4850, 730), fov=80))
out.append(scap('u_window', (600, -4750, 830), (540, -4500, 820), fov=80))
out.append(scap('u_kitchen', (1130, -4880, 840), (900, -4560, 760), fov=90))
out.append(scap('u_facade', (540, -4150, 500), (540, -4500, 820), fov=70))
result = out
print('S37_VIEWS2', len(out))
