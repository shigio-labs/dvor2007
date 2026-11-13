# Stage 34: test runs ignore the player's saved screen filter (-DvorFilter=0).
p = r'D:\dvor2007_work\scripts\run_auto_s30.ps1'
raw = open(p, 'rb').read()
bom = raw.startswith(b'\xef\xbb\xbf')
s = raw.decode('utf-8-sig')
old = r"""'-LocalDataCachePath="E:\UE_DDC"')"""
new = r"""'-LocalDataCachePath="E:\UE_DDC"','-DvorFilter=0')"""
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
open(p, 'wb').write((b'\xef\xbb\xbf' if bom else b'') + s.encode('utf-8'))
print('ok')
