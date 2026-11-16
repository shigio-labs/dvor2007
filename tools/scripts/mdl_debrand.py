# Stage 43: takes brand marks off the downloaded cars BEFORE the engine import - real trademarks must not be in the game.
#   python -I mdl_debrand.py            (rewrites D:\dvor2007_work\models\ready\<key>\<key>.glb, the original is kept as .orig.glb)
# What it knows (found by looking at the textures and at close frames from the game):
#   car_niva   - "GOODYEAR" in raised white letters on the tyre wall (texture of the chassis material)
#   car_nexia  - the maker's emblem in the middle of the alloy wheel
# A mark is removed in the colour picture by inpainting (OpenCV) and flattened in the relief and roughness pictures of the
# same material, so no ghost of the letters stays in the highlights. Crops "before / after" go to models\brand\ for a look.
# After it: delete Content\Dvor2007\Models43\<key> and run mdl_ue_both.py again (the engine cannot replace assets in the commandlet).
import io, json, os, shutil, struct, sys
import cv2
import numpy as np

READY = r'D:\dvor2007_work\models\ready'
DBG = r'D:\dvor2007_work\models\brand'


def load(path):
    f = open(path, 'rb')
    f.read(12)
    clen, _ = struct.unpack('<I4s', f.read(8))
    g = json.loads(f.read(clen))
    blen, _ = struct.unpack('<I4s', f.read(8))
    b = f.read(blen)
    f.close()
    return g, b


def save(path, g, views):
    # views: bytes of every bufferView in order; offsets are rebuilt (4-byte aligned)
    out = bytearray()
    for i, bv in enumerate(g['bufferViews']):
        while len(out) % 4:
            out.append(0)
        bv['byteOffset'] = len(out)
        bv['byteLength'] = len(views[i])
        out += views[i]
    while len(out) % 4:
        out.append(0)
    g['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(g, separators=(',', ':')).encode('utf-8')
    while len(js) % 4:
        js += b' '
    total = 12 + 8 + len(js) + 8 + len(out)
    f = open(path, 'wb')
    f.write(struct.pack('<4sII', b'glTF', 2, total))
    f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js)
    f.write(struct.pack('<I4s', len(out), b'BIN\x00')); f.write(out)
    f.close()


def images_of(g, mat):
    for m in g['materials']:
        if m['name'] == mat:
            pbr = m.get('pbrMetallicRoughness', {})
            src = lambda t: g['textures'][t['index']]['source'] if t else None
            return src(pbr.get('baseColorTexture')), src(m.get('normalTexture')), src(pbr.get('metallicRoughnessTexture'))
    raise SystemExit('no material ' + mat)


def decode(g, views, i):
    return cv2.imdecode(np.frombuffer(views[g['images'][i]['bufferView']], np.uint8), cv2.IMREAD_UNCHANGED)


def encode(g, views, i, img):
    mime = g['images'][i].get('mimeType', 'image/png')
    ok, buf = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 95]) if 'jpeg' in mime else cv2.imencode('.png', img, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    views[g['images'][i]['bufferView']] = buf.tobytes()


def flatten(img, mask, sigma):
    """Inside the mask: a strongly blurred copy (keeps the big shape of the surface, loses the letters)."""
    blur = cv2.GaussianBlur(img, (0, 0), sigma)
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3.0)[..., None] if img.ndim == 3 else cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 3.0)
    return (img.astype(np.float32) * (1 - m) + blur.astype(np.float32) * m).astype(img.dtype)


def crop_pair(name, before, after, box):
    x0, y0, x1, y1 = box
    a = before[y0:y1, x0:x1, :3]; b = after[y0:y1, x0:x1, :3]
    cv2.imwrite(os.path.join(DBG, name + '.jpg'), np.concatenate([a, b], axis=1), [cv2.IMWRITE_JPEG_QUALITY, 92])


def band_fill(img, cx, cy, r0, r1, feather=5.0, flat=False):
    """The ring r0..r1 around (cx, cy) repainted with what the ring is "on average": for every radius the median over
    all directions (letters cover less than half of any circle, so the median is bare rubber). flat=True: one value for
    the whole ring (relief pictures: a wall without letters is flat)."""
    h, w = img.shape[:2]
    x0, x1, y0, y1 = int(max(0, cx - r1 - 8)), int(min(w, cx + r1 + 8)), int(max(0, cy - r1 - 8)), int(min(h, cy + r1 + 8))
    sub = img[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    out = sub.copy()
    n = int(r1 - r0) + 1
    prof = np.zeros((n,) + sub.shape[2:], np.float32)
    for k in range(n):
        sel = (d >= r0 + k - 0.5) & (d < r0 + k + 0.5)
        if sel.any():
            prof[k] = np.median(sub[sel], axis=0)
    if flat:
        prof[:] = np.median(prof, axis=0)
    idx = np.clip(np.round(d - r0).astype(np.int32), 0, n - 1)
    fill = prof[idx]
    a = np.clip((d - r0) / feather, 0, 1) * np.clip((r1 - d) / feather, 0, 1)
    if sub.ndim == 3:
        a = a[..., None]
    out = sub * (1 - a) + fill * a
    res = img.copy()
    res[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(img.dtype)
    return res


def niva_tyre(g, views):
    base, nrm, orm = images_of(g, 'niva_chassis')
    img = decode(g, views, base)
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2GRAY)
    # the wheel disc: the largest very light blob of the picture; the tyre wall is the ring around it
    _, lightmask = cv2.threshold(gray, 185, 255, cv2.THRESH_BINARY)
    n, lab, st, cen = cv2.connectedComponentsWithStats(lightmask, 8)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    cx, cy = cen[k]
    r = (st[k, cv2.CC_STAT_WIDTH] + st[k, cv2.CC_STAT_HEIGHT]) / 4.0
    r0, r1 = r * 1.12, r * 1.49           # the wall between the rim and the tread blocks (those start at 1.52 r): the letters run in it
    out = band_fill(img[..., :3], cx, cy, r0, r1)
    box = (int(cx - r * 2.2), int(cy - r * 2.2), int(cx + r * 2.2), int(cy + r * 2.2))
    crop_pair('niva_tyre_colour', img, out, box)
    encode(g, views, base, out)
    for idx, nm in ((nrm, 'normal'), (orm, 'rough')):
        if idx is None:
            continue
        t = decode(g, views, idx)
        sc = t.shape[1] / float(w)
        t2 = band_fill(t, cx * sc, cy * sc, r0 * sc, r1 * sc, feather=5.0 * sc, flat=(nm == 'normal'))
        b2 = tuple(int(v * sc) for v in box)
        crop_pair('niva_tyre_' + nm, t if t.ndim == 3 else cv2.cvtColor(t, cv2.COLOR_GRAY2BGR), t2 if t2.ndim == 3 else cv2.cvtColor(t2, cv2.COLOR_GRAY2BGR), b2)
        encode(g, views, idx, t2)
    return 'tyre wall: hub at (%d, %d) r %d, ring %d..%d repainted' % (cx, cy, r, r0, r1)


def nexia_hub(g, views):
    base, nrm, orm = images_of(g, 'Wheel')
    img = decode(g, views, base)
    h, w = img.shape[:2]
    # the alloy wheel sits in the top right quarter of the picture: its middle is the centre of the light disc there
    gray = cv2.cvtColor(img[..., :3], cv2.COLOR_BGR2GRAY)
    sub = gray[0:h // 2, w // 2:w]
    _, lm = cv2.threshold(cv2.GaussianBlur(sub, (0, 0), 3), 105, 255, cv2.THRESH_BINARY)
    n, lab, st, cen = cv2.connectedComponentsWithStats(lm, 8)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    x0, y0, bw, bh = st[k, cv2.CC_STAT_LEFT], st[k, cv2.CC_STAT_TOP], st[k, cv2.CC_STAT_WIDTH], st[k, cv2.CC_STAT_HEIGHT]
    cx, cy = w // 2 + x0 + bw / 2.0, y0 + bh / 2.0
    R = (bw + bh) / 4.0
    r = R * 0.38                                # the cap in the middle of the wheel, where the emblem is pressed
    mask = np.zeros((h, w), np.uint8)
    cv2.circle(mask, (int(cx), int(cy)), int(r), 255, -1)
    out = flatten(img[..., :3], mask > 0, 22.0)
    box = (int(cx - R * 0.5), int(cy - R * 0.5), int(cx + R * 0.5), int(cy + R * 0.5))
    crop_pair('nexia_hub_colour', img, out, box)
    encode(g, views, base, out)
    for idx, nm in ((nrm, 'normal'), (orm, 'rough')):
        if idx is None:
            continue
        t = decode(g, views, idx)
        sc = t.shape[1] / float(w)
        mm = np.zeros(t.shape[:2], np.uint8)
        cv2.circle(mm, (int(cx * sc), int(cy * sc)), int(r * sc * 1.15), 255, -1)
        t2 = flatten(t, mm > 0, 22.0 * sc)
        crop_pair('nexia_hub_' + nm, t if t.ndim == 3 else cv2.cvtColor(t, cv2.COLOR_GRAY2BGR), t2 if t2.ndim == 3 else cv2.cvtColor(t2, cv2.COLOR_GRAY2BGR), tuple(int(v * sc) for v in box))
        encode(g, views, idx, t2)
    return 'hub emblem: wheel at (%d, %d) R %d, disc r %d repainted' % (cx, cy, R, r)


JOBS = {'car_niva': [niva_tyre], 'car_nexia': [nexia_hub]}
only = sys.argv[1:]
os.makedirs(DBG, exist_ok=True)
for key, fns in JOBS.items():
    if only and key not in only:
        continue
    path = os.path.join(READY, key, key + '.glb')
    orig = os.path.join(READY, key, key + '.orig.glb')
    if not os.path.exists(orig):
        shutil.copy2(path, orig)
    g, b = load(orig)                       # always from the untouched download, so a second run does not pile changes up
    views = [bytes(b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]) for bv in g['bufferViews']]
    notes = [fn(g, views) for fn in fns]
    save(path, g, views)
    print('DEBRAND %s: %s -> %d bytes' % (key, '; '.join(notes), os.path.getsize(path)))
