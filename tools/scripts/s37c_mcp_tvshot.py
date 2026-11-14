# Stage 37c (read-only): orthographic front picture of the television set, to measure its screen.
import unreal
exec(open(r'D:\dvor2007_work\scripts\s37_cap.py', encoding='utf-8').read())
out = scap('tv_front_ortho', (700.0, -4770.0, 784.5), (760.0, -4770.0, 784.5), unlit=True, ortho=50.0, w=1000, h=1000, out=r'D:\dvor2007_work\auto\s37c_views')
out2 = scap('tv_side_ortho', (768.0, -4700.0, 784.5), (768.0, -4770.0, 784.5), unlit=True, ortho=50.0, w=1000, h=1000, out=r'D:\dvor2007_work\auto\s37c_views')
result = [out, out2]
print('S37C_TVSHOT', out)
