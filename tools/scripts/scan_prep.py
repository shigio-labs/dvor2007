# Scan trial (2026-11-15): unpack the Megascans surface archives and make game-ready textures out of them.
# Run isolated:   python -I D:\dvor2007_work\scripts\scan_prep.py [Key ...]
#
# The archives are downloaded files, i.e. untrusted data: each one is unpacked into its own new folder under megascans\src,
# only flat file names with known picture extensions are accepted, and nothing from there is imported or executed.
#
# Per surface it writes three 4K pictures into megascans\ready\<Key>:
#   T_Scan_<Key>_D.png    base colour, sRGB (scaled down in linear light, so dark seams do not grow)
#   T_Scan_<Key>_N.png    normal map, re-normalised after scaling
#   T_Scan_<Key>_ORD.png  R = ambient occlusion, G = roughness, B = displacement (plain numbers, no gamma)
# and megascans\ready\scan_prep.json with what it found out (which way the green channel of the normal map points, the
# size of the scanned patch from the archive's own description).
import os, sys, json, time, shutil, zipfile

os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'   # must be set before cv2 is loaded, or it refuses .exr
import numpy as np
import cv2

ROOT = r'D:\dvor2007_work\megascans'
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'ready')
SIZE = 4096
SURF = {
    'Wallpaper':    'old_wallpaper_ufimeaady_8k.zip',
    'WoodFloor':    'old_wooden_floor_ubilehxg_8k.zip',
    'Plaster':      'worn_painted_plaster_uhvkehydy_8k.zip',
    'FloorTiles':   'dirty_floor_tiles_umsladeg_8k.zip',
    'ConcreteWall': 'precast_concrete_wall_vdqhbg0_8k.zip',
    'Asphalt':      'cracked_asphalt_sivodcfa_8k_exr.zip',
    # the second wave (2026-11-15): 4K archives - the output is 4K anyway, and they download four times faster
    'Ceiling':        'flaked_paint_ceiling_tl0kafpn_4k.zip',
    'DecorWallpaper': 'old_decorative_wallpaper_uf2vbflaw_4k.zip',
    'Linoleum':       'checkered_linoleum_tiles_tmjmagcg_4k.zip',
    'Mud':            'muddy_ground_tkkncg0o_4k.zip',        # tried on the island of the yard and taken off: not in the project
    'Leaves':         'moist_fallen_leaves_rmqlw0p0_4k.zip',
}
OK_EXT = ('.jpg', '.jpeg', '.png', '.exr', '.json')


def unpack(key, zname):
    dst = os.path.join(SRC, key)
    if os.path.isdir(dst) and os.listdir(dst):
        return dst
    os.makedirs(dst, exist_ok=True)
    with zipfile.ZipFile(os.path.join(ROOT, zname)) as z:
        for info in z.infolist():
            name = info.filename
            if info.is_dir():
                continue
            base = os.path.basename(name.replace('\\', '/'))
            if base != name or base.startswith('.') or not base.lower().endswith(OK_EXT):
                print('  skipped archive entry', repr(name))
                continue
            with z.open(info) as f, open(os.path.join(dst, base), 'wb') as o:
                shutil.copyfileobj(f, o, 1 << 20)
    return dst


def find_map(folder, suffix):
    for n in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(n)
        if ext.lower() in ('.jpg', '.jpeg', '.png', '.npy') and stem.lower().endswith('_' + suffix.lower()):
            return os.path.join(folder, n)
    return None


def load(path):
    """Picture as float32 0..1 in file numbers (no gamma handling here), channels BGR or a single plane; + 'is a float file'."""
    if path.lower().endswith('.npy'):
        # made by scan_exr_lin4k.py from an .exr: float32, rows x columns x channels in R G B order, linear light
        a = np.load(path)
        if a.ndim == 3 and a.shape[2] >= 3:
            a = np.ascontiguousarray(a[:, :, 2::-1])
        elif a.ndim == 3:
            a = a[:, :, 0]
        return a.astype(np.float32, copy=False), True
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise RuntimeError('cannot read ' + path)
    if img.ndim == 3 and img.shape[2] == 4:
        img = img[:, :, :3]
    if img.dtype == np.uint8:
        return img, False
    if img.dtype == np.uint16:
        return (img.astype(np.float32) / 65535.0), False
    return img.astype(np.float32, copy=False), True


def as_float(img):
    return img.astype(np.float32) / 255.0 if img.dtype == np.uint8 else img


def gray(img):
    """One plane of a grey picture. A .jpg has three equal channels; an .exr may keep the numbers in one channel only."""
    if img.ndim != 3:
        return img
    s = img[::16, ::16].reshape(-1, img.shape[2]).astype(np.float32)
    return img[:, :, int(np.argmax(s.max(axis=0) - s.min(axis=0)))]


def down(img, size=SIZE):
    if img.shape[0] == size and img.shape[1] == size:
        return img
    return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)


LIN_LUT = np.arange(256, dtype=np.float64) / 255.0
LIN_LUT = np.where(LIN_LUT <= 0.04045, LIN_LUT / 12.92, ((LIN_LUT + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_srgb8(lin):
    lin = np.clip(lin, 0.0, 1.0)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    return (s * 255.0 + 0.5).astype(np.uint8)


def to_u8(v):
    return (np.clip(v, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def meta_of(folder):
    """What the archive says about the scanned patch; only short plain values are kept."""
    out = {}
    for n in os.listdir(folder):
        if not n.lower().endswith('.json'):
            continue
        try:
            with open(os.path.join(folder, n), 'r', encoding='utf-8', errors='replace') as f:
                j = json.load(f)
        except Exception as e:
            out['json_error'] = str(e)[:120]
            continue
        if isinstance(j, dict):
            for k in ('name', 'id', 'physicalSize', 'tags', 'categories'):
                if k in j:
                    out[k] = str(j[k])[:300]
            for m in j.get('meta', []) if isinstance(j.get('meta'), list) else []:
                if isinstance(m, dict) and 'key' in m:
                    out['meta.' + str(m.get('key'))[:40]] = str(m.get('value'))[:120]
    return out


def one(key, zname):
    t0 = time.time()
    folder = unpack(key, zname)
    # an archive of .exr pictures is first turned into linear 4K arrays by scan_exr_lin4k.py (OpenCV here has no .exr reader)
    lin = os.path.join(SRC, key + '_lin4k')
    if os.path.isdir(lin) and os.listdir(lin):
        folder = lin
    dst = os.path.join(OUT, key)
    os.makedirs(dst, exist_ok=True)
    info = {'archive': zname, 'meta': meta_of(folder)}
    paths = {s: find_map(folder, s) for s in ('BaseColor', 'Normal', 'AO', 'Roughness', 'Displacement')}
    missing = [s for s, p in paths.items() if not p]
    if missing:
        raise RuntimeError('%s: no maps %s' % (key, missing))

    # base colour: average in linear light, store as sRGB
    img, is_float = load(paths['BaseColor'])
    info['source_px'] = [int(img.shape[1]), int(img.shape[0])]
    lin = img if is_float else LIN_LUT[img]
    del img
    d = to_srgb8(down(lin))
    del lin
    cv2.imwrite(os.path.join(dst, 'T_Scan_%s_D.png' % key), d, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    cv2.imwrite(os.path.join(OUT, '_preview_%s_D.jpg' % key), cv2.resize(d, (1024, 1024), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    c = SIZE // 2 - 512
    cv2.imwrite(os.path.join(OUT, '_preview_%s_crop.jpg' % key), d[c:c + 1024, c:c + 1024], [cv2.IMWRITE_JPEG_QUALITY, 92])
    info['mean_srgb'] = [round(float(x), 1) for x in d.reshape(-1, 3).mean(axis=0)[::-1]]
    del d

    # normal map: scale, then make every pixel a unit vector again
    img, _ = load(paths['Normal'])
    n = down(as_float(img))
    del img
    v = n[:, :, ::-1] * 2.0 - 1.0                       # BGR -> x, y, z
    v = v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
    nrm = to_u8(v * 0.5 + 0.5)
    cv2.imwrite(os.path.join(dst, 'T_Scan_%s_N.png' % key), nrm[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 6])

    # ambient occlusion, roughness, displacement
    planes = {}
    for s in ('AO', 'Roughness', 'Displacement'):
        img, is_float = load(paths[s])
        planes[s] = down(as_float(gray(img)))
        del img
        if s == 'Displacement' and is_float and float(planes[s].min()) < 0.0:
            # .exr height is signed and centred on zero: squeeze it into 0..1 around 0.5 and remember the span
            span = float(max(abs(planes[s].min()), abs(planes[s].max())))
            info['displacement_exr_span'] = round(span, 4)
            planes[s] = 0.5 + planes[s] / (2.0 * span)
    ordm = np.dstack([to_u8(planes['Displacement']), to_u8(planes['Roughness']), to_u8(planes['AO'])])   # B, G, R
    cv2.imwrite(os.path.join(dst, 'T_Scan_%s_ORD.png' % key), ordm, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    info['mean_ao'] = round(float(planes['AO'].mean()), 3)
    info['mean_roughness'] = round(float(planes['Roughness'].mean()), 3)
    info['displacement_range'] = [round(float(planes['Displacement'].min()), 3), round(float(planes['Displacement'].max()), 3)]

    # which way does the green channel point? Compare the normal map with the slope of the height map.
    # red must fall where the height rises to the right (both conventions); green rising with the height going DOWN the
    # picture means the OpenGL convention (Y up), falling means DirectX (Y down, what Unreal expects).
    h = cv2.GaussianBlur(cv2.resize(planes['Displacement'], (1024, 1024), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    small = cv2.resize(v, (1024, 1024), interpolation=cv2.INTER_AREA)
    grow, gcol = np.gradient(h)
    cr = float(np.corrcoef(small[:, :, 0].ravel(), gcol.ravel())[0, 1])
    cg = float(np.corrcoef(small[:, :, 1].ravel(), grow.ravel())[0, 1])
    info['corr_red_vs_slope_right'] = round(cr, 3)
    info['corr_green_vs_slope_down'] = round(cg, 3)
    info['normal_convention'] = 'opengl' if cg > 0 else 'directx'
    info['seconds'] = round(time.time() - t0, 1)
    info['files'] = {n: os.path.getsize(os.path.join(dst, n)) for n in sorted(os.listdir(dst))}
    return info


def main():
    keys = [k for k in sys.argv[1:] if k in SURF] or list(SURF)
    os.makedirs(SRC, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    summary_path = os.path.join(OUT, 'scan_prep.json')
    summary = {}
    if os.path.isfile(summary_path):
        with open(summary_path, 'r', encoding='utf-8') as f:
            summary = json.load(f)
    for k in keys:
        print('==', k, SURF[k], flush=True)
        try:
            summary[k] = one(k, SURF[k])
            print(json.dumps(summary[k], ensure_ascii=False), flush=True)
        except Exception as e:
            print('FAILED', k, repr(e), flush=True)
            summary[k] = {'error': repr(e)}
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=1)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
