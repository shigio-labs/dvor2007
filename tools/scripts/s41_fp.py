# Stage 41: the hero's first-person swings - designed in the view, previewed without the game, baked into a C++ table.
#
# Why not recorded motion here: the libraries in the project (Quaternius) are third-person key animation - a straight arm
# that goes behind the back and a blow that lasts two frames (see s41_dump.py / s41_view.py). From the eyes that is an
# empty screen. So the swings are laid out in camera space (x forward, y right, z up, cm; the view is 90 degrees wide,
# 16:9) with this rule: the weapon is seen side-on while it crosses the middle of the view during the hit window, and it
# never leaves the frame for long. Nothing here touches who gets hit: the game still tests hits on the old keyed path
# (kit_old() below is a copy of it); these keys are only what the player sees.
#
#   python -I s41_fp.py preview <out.jpg> <name>[,<name>...] [frames] [tile width]
#        name = a move of s41_moves.py, or old:<LegA|LegB|...> (the keyed move the game had)
#        each a row of frames as the hero's eyes see it; green = the hit window
#   python -I s41_fp.py info <name>[,...]   speed and extent of a move
#   python -I s41_fp.py bake                -> Source\Dvor2007\DvorHeroMovesData.h
import math, os, sys
import numpy as np

try:
    import cv2
except Exception:               # bake does not need it
    cv2 = None

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = r'E:\dvor2007\Dvor2007\Source\Dvor2007\DvorHeroMovesData.h'
SH = {'r': np.array([-8.2, 18.9, -28.5]), 'l': np.array([-8.2, -18.9, -28.5])}     # the hero's shoulders in camera space (game log)
ARM = 54.0                                                                           # shoulder -> wrist, cm
REST = {'leg': ((38.0, 19.0, -19.0), (70.0, -8.0, -14.0)), 'knife': ((33.0, 16.0, -17.0), (24.0, -32.0, -78.0))}
REACH = {'leg': (-9.0, 34.0), 'knife': (-6.0, 17.0)}
# order of UDvorMeleeKit::EMove
EMOVE = ['LegA', 'LegB', 'LegHeavy', 'LegHeavyQuick', 'KnifeSlash', 'KnifeStab', 'Finisher', 'LegC', 'ShoveMove', 'Takedown']


# ---------------------------------------------------------------- small maths
def rot_matrix(pitch, yaw, roll):
    """Unreal's FRotator -> matrix whose columns are the X (forward), Y (right), Z (up) axes."""
    p, y, r = (math.radians(a) for a in (pitch, yaw, roll))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    x = np.array([cp * cy, cp * sy, sp])
    yv = np.array([sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp])
    z = np.array([-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp])
    return np.stack([x, yv, z], axis=1)


def mat_to_quat(m):
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def quat_to_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, u):
    d = float(a @ b)
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + (b - a) * u
        return q / np.linalg.norm(q)
    th = math.acos(max(-1.0, min(1.0, d)))
    return (math.sin((1 - u) * th) * a + math.sin(u * th) * b) / math.sin(th)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def norm(v):
    return v / max(1e-9, np.linalg.norm(v))


# ---------------------------------------------------------------- the new moves (keys in s41_moves.py)
# MOVES[name] = dict(weapon='leg'|'knife', keys=[(t, (x, y, z), (pitch, yaw, roll)), ...], old='LegA' (whose hit window it serves))
# The first key is the rest pose (in the game it is replaced by the pose the hand really has), the last one the rest pose again.
MOVES = {}


def move(name, weapon, keys, old=None):
    MOVES[name] = dict(weapon=weapon, keys=[(float(t), np.array(p, dtype=float), tuple(float(a) for a in r)) for t, p, r in keys], old=old or name)


def hermite(p0, m0, p1, m1, dt, u):
    u2, u3 = u * u, u * u * u
    return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * dt * m0 + (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * dt * m1


def tangents(ts, P):
    """Catmull-Rom tangents that know the time between keys (so the speed does not jump at a key); still at both ends."""
    n = len(ts)
    M = [np.zeros_like(P[0]) for _ in range(n)]
    for i in range(1, n - 1):
        M[i] = (P[i + 1] - P[i - 1]) / max(1e-4, ts[i + 1] - ts[i - 1])
    return M


def eval_keys(keys, t):
    """Position and rotation matrix of the weapon grip at time t: Hermite through the keys for the position and for two
    axes of the weapon (along the handle and across it), so the turn has no stop at every key."""
    ts = [k[0] for k in keys]
    P = [k[1] for k in keys]
    R = [rot_matrix(*k[2]) for k in keys]
    X = [r[:, 0] for r in R]
    Z = [r[:, 2] for r in R]
    if t <= ts[0]:
        return P[0], R[0]
    if t >= ts[-1]:
        return P[-1], R[-1]
    i = 0
    while i < len(ts) - 2 and t > ts[i + 1]:
        i += 1
    dt = ts[i + 1] - ts[i]
    u = (t - ts[i]) / max(1e-4, dt)
    MP, MX, MZ = tangents(ts, P), tangents(ts, X), tangents(ts, Z)
    pos = hermite(P[i], MP[i], P[i + 1], MP[i + 1], dt, u)
    x = norm(hermite(X[i], MX[i], X[i + 1], MX[i + 1], dt, u))
    z = hermite(Z[i], MZ[i], Z[i + 1], MZ[i + 1], dt, u)
    z = norm(z - x * float(z @ x))
    y = np.cross(z, x)
    return pos, np.stack([x, y, z], axis=1)


# ---------------------------------------------------------------- the keyed moves the game had (the hit tests still use them)
def kit_old():
    L, R = REST['leg']
    K = {}
    K['LegA'] = ('leg', [(0, L, R), (.075, (23, 30, -4), (78, 38, -38)), (.135, (47, 6, -13), (8, -28, -24)), (.20, (35, -21, -27), (-28, -72, 8)), (.40, L, R)], .085, .18)
    K['LegB'] = ('leg', [(0, L, R), (.075, (26, -15, -6), (70, -58, 42)), (.135, (46, 13, -11), (4, 26, 28)), (.20, (35, 31, -21), (-22, 62, 18)), (.42, L, R)], .085, .18)
    K['LegC'] = ('leg', [(0, L, R), (.10, (18, 38, 4), (22, 84, -70)), (.17, (50, 10, -6), (2, -6, -84)), (.25, (32, -36, -16), (-12, -82, -72)), (.52, L, R)], .11, .24)
    K['LegHeavyQuick'] = ('leg', [(0, L, R), (.12, (19, 12, 5), (116, 8, -12)), (.21, (50, 4, -23), (-34, -4, -6)), (.28, (41, 0, -33), (-58, -10, 0)), (.58, L, R)], .15, .25)
    K['LegHeavy'] = ('leg', [(0, (19, 12, 5), (118, 8, -12)), (.09, (50, 4, -23), (-34, -4, -6)), (.16, (41, 0, -33), (-58, -10, 0)), (.48, L, R)], .025, .13)
    K['ShoveMove'] = ('leg', [(0, L, R), (.06, (26, 6, -8), (6, -70, -12)), (.12, (46, 4, -9), (4, -76, -10)), (.30, L, R)], -1, -1)
    L, R = REST['knife']
    K['KnifeSlash'] = ('knife', [(0, L, R), (.05, (25, 27, -9), (12, 48, -120)), (.11, (41, -4, -12), (4, -36, -100)), (.17, (32, -22, -20), (-2, -70, -90)), (.30, L, R)], .06, .15)
    K['KnifeStab'] = ('knife', [(0, L, R), (.08, (20, 14, -14), (6, -6, -85)), (.14, (58, 3, -9), (2, -4, -85)), (.20, (54, 3, -10), (2, -4, -85)), (.36, L, R)], .11, .19)
    return K


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def eval_old(name, t):
    weapon, K, _f, _t = kit_old()[name]
    K = [(k[0], np.array(k[1], dtype=float), np.array(k[2], dtype=float)) for k in K]
    if t <= K[0][0]:
        return K[0][1], rot_matrix(*K[0][2])
    if t >= K[-1][0]:
        return K[-1][1], rot_matrix(*K[-1][2])
    i = 0
    while i < len(K) - 2 and t > K[i + 1][0]:
        i += 1
    u = (t - K[i][0]) / max(1e-4, K[i + 1][0] - K[i][0])

    def at(j):
        return K[max(0, min(len(K) - 1, j))][1]
    p0, p1 = (K[0][1], K[0][1]) if i == 0 else (at(i - 1), at(i))
    pos = catmull(p0, p1, at(i + 1), at(i + 2), u)
    q = slerp(mat_to_quat(rot_matrix(*K[i][2])), mat_to_quat(rot_matrix(*K[i + 1][2])), smooth(u))
    return pos, quat_to_mat(q)


# ---------------------------------------------------------------- drawing
def elbow_of(pos, side='r'):
    """A plausible elbow for the picture: on the shoulder-wrist axis, pushed out and down (the game's own arm solver draws the real one)."""
    sh = SH[side]
    d = pos - sh
    dist = min(float(np.linalg.norm(d)), ARM * 0.995)
    a = norm(d)
    h = math.sqrt(max(0.0, (ARM / 2) ** 2 - (dist / 2) ** 2))
    out = norm(np.array([0.0, 1.0 if side == 'r' else -1.0, -1.2]) - a * float(np.array([0.0, 1.0 if side == 'r' else -1.0, -1.2]) @ a))
    return sh + a * dist / 2 + out * h


def draw_tile(w, pos, R, weapon, label, mark=None):
    h = int(w * 9 / 16)
    img = np.full((h, w, 3), 228, np.uint8)
    if mark:
        img[:] = mark
    cx, cy = w // 2, h // 2
    cv2.line(img, (cx - 4, cy), (cx + 4, cy), (140, 140, 140), 1)
    cv2.line(img, (cx, cy - 4), (cx, cy + 4), (140, 140, 140), 1)

    def scr(p):
        x = max(float(p[0]), 3.0)
        return int(cx + (p[1] / x) * w / 2), int(cy - (p[2] / x) * w / 2)

    def thick(p, cm):
        return max(1, int(cm / max(float(p[0]), 6.0) * w / 2))

    def seg(a, b, col, cm):
        a, b = np.array(a, dtype=float), np.array(b, dtype=float)
        if a[0] < 5 and b[0] < 5:
            return
        if a[0] < 5:
            a = b + (a - b) * ((b[0] - 5) / (b[0] - a[0]))
        if b[0] < 5:
            b = a + (b - a) * ((a[0] - 5) / (a[0] - b[0]))
        cv2.line(img, scr(a), scr(b), col, thick((a + b) / 2, cm), cv2.LINE_AA)
    wrist = pos - R[:, 2] * 0.0 - norm(pos - SH['r']) * 7.0          # the wrist sits about 7 cm behind the middle of the fist
    el = elbow_of(wrist)
    seg(SH['r'], el, (95, 95, 95), 9)
    seg(el, wrist, (115, 115, 115), 7)
    if pos[0] > 5:
        cv2.circle(img, scr(pos), thick(pos, 5), (150, 175, 215), -1, cv2.LINE_AA)
    a, b = REACH[weapon]
    x = R[:, 0]
    seg(pos + x * a, pos + x * b, (40, 60, 110) if weapon == 'leg' else (70, 70, 70), 4.5 if weapon == 'leg' else 2.6)
    cv2.rectangle(img, (0, 0), (w - 1, h - 1), (90, 90, 90), 1)
    cv2.putText(img, label, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
    return img


def preview(outp, names, n=16, w=200):
    h = int(w * 9 / 16)
    sheet = np.full(((h + 16) * len(names), w * n, 3), 255, np.uint8)
    for row, name in enumerate(names):
        y = row * (h + 16) + 16
        if name.startswith('old:'):
            key = name[4:]
            weapon, K, f, t_ = kit_old()[key]
            length = K[-1][0]
            fn = lambda t: eval_old(key, t)
        else:
            m = MOVES[name]
            weapon, length = m['weapon'], m['keys'][-1][0]
            f, t_ = kit_old()[m['old']][2], kit_old()[m['old']][3]
            fn = lambda t: eval_keys(m['keys'], t)
        for i in range(n):
            t = length * i / (n - 1)
            pos, R = fn(t)
            sheet[y:y + h, i * w:(i + 1) * w] = draw_tile(w, pos, R, weapon, '%.2f' % t, (205, 225, 205) if f <= t <= t_ else None)
        cv2.putText(sheet, '%s  %.2fs, hit window %.3f-%.3f (green)' % (name, length, f, t_), (4, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(outp, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(outp, sheet.shape)


def info(names):
    for name in names:
        m = MOVES[name]
        length = m['keys'][-1][0]
        f, t_ = kit_old()[m['old']][2], kit_old()[m['old']][3]
        ts = np.arange(0, length + 1e-6, 1 / 240.0)
        P = np.array([eval_keys(m['keys'], t)[0] for t in ts])
        a, b = REACH[m['weapon']]
        Tip = np.array([eval_keys(m['keys'], t)[0] + eval_keys(m['keys'], t)[1][:, 0] * b for t in ts])
        v = np.linalg.norm(np.diff(Tip, axis=0), axis=1) * 240.0
        d = np.linalg.norm(P - SH['r'], axis=1)
        i = int(np.argmax(v))
        # how long the weapon is out of the frame (its middle point outside the view)
        Mid = (P + Tip) / 2
        out = (np.abs(Mid[:, 1]) > Mid[:, 0]) | (np.abs(Mid[:, 2]) > 0.5625 * Mid[:, 0]) | (Mid[:, 0] < 5)
        print('%-14s len %.2f  tip fastest %.0f cm/s @%.3f (window %.3f-%.3f)  grip from shoulder max %.0f cm  out of frame %.2f s  x %.0f..%.0f y %.0f..%.0f z %.0f..%.0f' % (
            name, length, v[i], ts[i], f, t_, d.max(), float(out.sum()) / 240.0, P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()))


def bake():
    rows = []
    for name in EMOVE:
        if name not in MOVES:
            continue
        m = MOVES[name]
        for t, p, r in m['keys']:
            rows.append('\t{ %d, %.3ff, %.1ff, %.1ff, %.1ff, %.1ff, %.1ff, %.1ff },' % (EMOVE.index(name), t, p[0], p[1], p[2], r[0], r[1], r[2]))
        rows[-1] += '   // ' + name
    txt = ('// Stage 41: what the player sees of a swing of the chair leg / the knife (camera space: x forward, y right, z up, cm;\n'
           '// rotation = pitch, yaw, roll of the weapon, +X along it to the tip). Written by tools/scripts/s41_fp.py bake from\n'
           '// tools/scripts/s41_moves.py - change the keys there, look at them with "s41_fp.py preview", bake again.\n'
           '// The hit tests do not use this table: they still run on the keyed moves of UDvorMeleeKit::BuildMoves.\n'
           '#pragma once\n\n'
           'struct FDvorVisKeyData { int32 Move; float T, X, Y, Z, Pitch, Yaw, Roll; };\n\n'
           'static const FDvorVisKeyData GDvorVisKeys[] =\n{\n' + '\n'.join(rows) + '\n};\n')
    open(HEADER, 'w', encoding='utf-8', newline='\n').write(txt)
    print(HEADER, len(rows), 'keys')


exec(compile(open(os.path.join(HERE, 's41_moves.py'), encoding='utf-8').read(), 's41_moves.py', 'exec'))

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'preview':
        preview(sys.argv[2], [k for k in sys.argv[3].split(',') if k], int(sys.argv[4]) if len(sys.argv) > 4 else 16, int(sys.argv[5]) if len(sys.argv) > 5 else 200)
    elif cmd == 'info':
        info([k for k in sys.argv[2].split(',') if k])
    elif cmd == 'bake':
        bake()
    else:
        print('preview | info | bake')
