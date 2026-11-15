# Scan trial (2026-11-15): the asphalt archive the author downloaded holds 8K .exr pictures, and the OpenCV build here cannot
# read .exr. Blender's own Python can (it ships OpenImageIO), so this script runs inside Blender in the background:
#   blender.exe -b --factory-startup --python-exit-code 1 --python scan_exr_lin4k.py -- <src folder> <dst folder>
# It reads the five maps the game needs, halves them to 4096 (2x2 averages of the plain file numbers, which for .exr are
# linear light) and writes them as float32 .npy (rows x columns x channels, channel order R G B) for scan_prep.py.
# The .exr files are downloaded data: they are only decoded as pictures, nothing in them is executed.
import os, sys, json, time
import numpy as np
import OpenImageIO as oiio

SIZE = 4096
MAPS = ('BaseColor', 'Normal', 'AO', 'Roughness', 'Displacement')


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    src, dst = argv[0], argv[1]
    os.makedirs(dst, exist_ok=True)
    report = {}
    for n in sorted(os.listdir(src)):
        stem, ext = os.path.splitext(n)
        if ext.lower() == '.json':
            with open(os.path.join(src, n), 'rb') as f, open(os.path.join(dst, n), 'wb') as o:
                o.write(f.read())
            continue
        if ext.lower() != '.exr':
            continue
        kind = next((m for m in MAPS if stem.lower().endswith('_' + m.lower())), None)
        if not kind:
            continue
        t0 = time.time()
        buf = oiio.ImageBuf(os.path.join(src, n))
        if buf.has_error:
            raise RuntimeError('%s: %s' % (n, buf.geterror()))
        spec = buf.spec()
        px = buf.get_pixels(oiio.FLOAT)                      # rows x columns x channels, float32
        del buf
        h, w, c = px.shape
        names = list(spec.channelnames)
        if c >= 3:
            px = px[:, :, :3]
        else:
            px = px[:, :, :1]
        if h % SIZE or w % SIZE or h != w:
            raise RuntimeError('%s: unexpected size %dx%d' % (n, w, h))
        k = h // SIZE
        cc = px.shape[2]
        small = px.reshape(SIZE, k, SIZE, k, cc).mean(axis=(1, 3), dtype=np.float32) if k > 1 else px
        del px
        out = os.path.join(dst, stem.replace('_8K_', '_4K_') + '.npy')
        np.save(out, small.astype(np.float32, copy=False))
        report[kind] = {'file': os.path.basename(out), 'source_px': [w, h], 'channels': names,
                        'min': round(float(small.min()), 4), 'max': round(float(small.max()), 4), 'mean': round(float(small.mean()), 4),
                        'colorspace': str(spec.get_string_attribute('oiio:ColorSpace')), 'seconds': round(time.time() - t0, 1)}
        print('SCAN_EXR', kind, json.dumps(report[kind]), flush=True)
        del small
    with open(os.path.join(dst, '_exr_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=1)
    missing = [m for m in MAPS if m not in report]
    if missing:
        raise RuntimeError('maps not found: %s' % missing)
    print('SCAN_EXR DONE', flush=True)


main()
