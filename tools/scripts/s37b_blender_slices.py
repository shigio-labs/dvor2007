# Stage 37b (Blender, background): horizontal slices of an aligned animal - clusters of vertices at several heights
# (where each leg is, how thick it is), to place leg bones.
# Usage: blender -b <aligned.blend> -P s37b_blender_slices.py -- z1 z2 ...
import bpy, sys
import numpy as np

zs = [float(a) for a in sys.argv[sys.argv.index('--') + 1:]]
obj = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
co = np.array([v.co[:] for v in obj.data.vertices])
for z in zs:
    pts = co[np.abs(co[:, 2] - z) < 0.008][:, :2]
    if len(pts) == 0:
        print('z=%.2f: nothing' % z); continue
    # greedy clustering: points closer than 2.2 cm belong together
    left = list(range(len(pts))); groups = []
    while left:
        seed = [left.pop()]; grp = []
        while seed:
            i = seed.pop(); grp.append(i)
            if not left: continue
            d = np.linalg.norm(pts[left] - pts[i], axis=1)
            near = [left[k] for k in np.nonzero(d < 0.022)[0]]
            for k in near: left.remove(k)
            seed.extend(near)
        if len(grp) >= 8: groups.append(pts[grp])
    groups.sort(key=lambda g: g[:, 1].mean())
    print('z=%.2f: %s' % (z, '  '.join('[n=%d x %.3f..%.3f y %.3f..%.3f c=(%.3f,%.3f)]' % (len(g), g[:, 0].min(), g[:, 0].max(), g[:, 1].min(), g[:, 1].max(), g[:, 0].mean(), g[:, 1].mean()) for g in groups)))
