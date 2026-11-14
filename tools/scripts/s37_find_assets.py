# Stage 37: resolve asset names to /Game paths by file name and write the list for s37_thumbs.py.
#   python s37_find_assets.py Name1 Name2 ...
import glob, json, os, sys
ROOT = r'E:\dvor2007\Dvor2007\Content'
out = []
for n in sys.argv[1:]:
    hit = glob.glob(os.path.join(ROOT, '**', n + '.uasset'), recursive=True)
    if not hit:
        print('NOT FOUND', n)
        continue
    for h in hit[:1]:
        out.append('/Game' + h[len(ROOT):].replace(os.sep, '/')[:-7])
json.dump(out, open(r'D:\dvor2007_work\scripts\s37_thumbs.json', 'w'))
print(len(out), 'assets')
for o in out:
    print(o)
