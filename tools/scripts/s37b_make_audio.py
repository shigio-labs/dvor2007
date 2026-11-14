# Stage 37b: game sounds cut from free recordings (all CC0 1.0, Freesound; the list with authors and links is written to
# out/_sources.json and goes into the report). Replaces the synthesised stand-ins of stage 37 under the same asset names
# and adds new ones. Output: D:\dvor2007_work\gen\s37b_audio\out\S37_*.wav (44.1 kHz, 16 bit, mono).
# Run: python -I s37b_make_audio.py
import json
import sys

sys.path.insert(0, 'D:/dvor2007_work/scripts')
import numpy as np
from scipy import signal

from s37b_audio_lib import *

SOURCES = {}
for kind in ('alarm', 'steps', 'cat', 'dog'):
    try:
        for line in open('%s/%s/sources.tsv' % (DL, kind), encoding='utf-8'):
            p = line.rstrip('\n').split('\t')
            if len(p) >= 7:
                SOURCES[p[0]] = {'id': p[0], 'author': p[1], 'title': p[2], 'licence': p[3], 'url': p[4], 'bytes': int(p[6])}
    except OSError:
        pass


def src(sid):
    return SOURCES.get(str(sid), {'id': str(sid)})


# ------------------------------------------------------------------ the car alarm: a real six-tone siren
def alarm():
    x = decode('alarm/fs_165257.mp3')                       # the original is an 8 kHz phone recording: nothing above 4 kHz
    e = envelope(bp(x, 700, 3900), 25)
    # the cycle starts where the slow up-down wail begins (loud after the quieter "pew-pew" tone): near 89.75 s and 146.4 s
    def jump(t_from, t_to):
        a, b = int(t_from * SR), int(t_to * SR)
        w = int(0.12 * SR)
        best, at = -1.0, a
        for i in range(a, b, 220):
            before, after = e[i - w:i].mean(), e[i:i + w].mean()
            sc = after - before
            if sc > best:
                best, at = sc, i
        return at
    i0 = jump(89.2, 90.4)
    seg0 = bp(x[i0:i0 + int(6 * SR)], 700, 3900)
    # cycle length: where the same 6 seconds come again
    best, at = -1.0, 0
    for i in range(int(145.6 * SR), int(147.2 * SR), 110):
        seg1 = bp(x[i:i + len(seg0)], 700, 3900)
        sc = float(np.dot(envelope(seg0, 20), envelope(seg1, 20)))
        if sc > best:
            best, at = sc, i
    cyc = at - i0
    y = x[i0:i0 + cyc].copy()
    # a piezo siren is full of overtones: rebuild the lost top from the tone itself (quiet), not from noise
    band = bp(y, 1500, 3900, 3)
    harm = hp(np.tanh(band / (np.abs(band).max() + 1e-9) * 6.0), 4300, 4)
    harm = lp(harm, 11000, 2)
    y = y + harm * (np.abs(y).max() * 0.11)
    y = hp(y, 500, 2)
    # the yard answers: the sound comes back from the panel houses
    wet = echo(y, [(0.085, 0.34, 3400), (0.21, 0.2, 2400), (0.37, 0.1, 1700)])[:len(y)]
    tail = echo(y[-int(0.5 * SR):], [(0.085, 0.34, 3400), (0.21, 0.2, 2400), (0.37, 0.1, 1700)])[int(0.5 * SR):]
    wet[:len(tail)] += tail                                  # the echoes of the end land on the start of the loop
    save('S37_CarAlarm', loopify(wet, 0.03), 0.9, True, src(165257))
    REPORT['S37_CarAlarm']['cycle_sec'] = round(cyc / SR, 2)
    REPORT['S37_CarAlarm']['start_sec'] = round(i0 / SR, 2)
    # the key fob: two chirps
    c = cut(decode('alarm/fs_532820.mp3'), 0.09, 1.1)
    c = fade(hp(c, 350), 0.003, 0.25)
    c = echo(c, [(0.085, 0.3, 3400), (0.21, 0.16, 2400)], 0.25)
    save('S37_AlarmChirp', fade(c, 0.002, 0.2), 0.8, False, src(532820))


# ------------------------------------------------------------------ steps: four floors
def pick_steps(rel, gap, count, t_min=0.0, t_max=1e9, length=0.36, hp_f=70.0, gate_db=None, tail=0.09, rel_thr=0.2):
    x = hp(decode(rel), hp_f)
    st, pk = onsets(x, rel_thr, gap)
    keep = [(s, p) for s, p in zip(st, pk) if t_min <= s / SR <= t_max]
    med = np.median([p for _, p in keep])
    keep.sort(key=lambda sp: abs(np.log(sp[1] / med)))      # the most ordinary steps, no stumbles and no scuffs
    chosen = sorted(keep[:count])
    out = []
    for s, _ in chosen:
        nxt = [t for t in st if t > s]
        end = min(s + int(length * SR), (nxt[0] - int(0.03 * SR)) if nxt else len(x))
        seg = x[max(0, s - int(0.006 * SR)):end].copy()
        if gate_db is not None:
            seg = gate(seg, gate_db)
        out.append(fade(seg, 0.003, tail))
    return out


def steps():
    # the yard: shoes on asphalt / concrete, dry (no splash - the old synthesised step sounded like walking in water)
    for i, s in enumerate(pick_steps('steps/fs_455056.mp3', 0.3, 5, 1.0, 38.0, 0.34), 1):
        save('S37_StepOut%d' % i, s, 0.8, False, src(455056))
    # the flat: sneakers on linoleum
    for i, s in enumerate(pick_steps('steps/fs_546826.mp3', 0.45, 5, 0.3, 16.5, 0.4, tail=0.12), 1):
        save('S37_StepIn%d' % i, lp(s, 9000), 0.8, False, src(546826))
    # the stairwell: hard asphalt steps in a bare concrete well
    for i, s in enumerate(pick_steps('steps/fs_637556.mp3', 0.3, 5, 0.5, 8.5, 0.34), 1):
        r = reverb(s, 1.1, 0.5, 60 + i, 0.018, 2600.0)
        save('S37_StepStair%d' % i, fade(r, 0.003, 0.35), 0.8, False, src(637556))
    # the shop: the same shoes on tile in a hall (short bright answer of the room)
    for i, s in enumerate(pick_steps('steps/fs_455056.mp3', 0.3, 5, 20.0, 39.0, 0.3), 1):
        r = reverb(hp(s, 180), 0.45, 0.32, 80 + i, 0.008, 6000.0)
        save('S37_StepShop%d' % i, fade(r, 0.003, 0.2), 0.8, False, src(455056))


# ------------------------------------------------------------------ the cat
def breath_period(x, lo=0.7, hi=2.2):
    e = envelope(x, 6)
    e = e - e.mean()
    ac = signal.fftconvolve(e, e[::-1])[len(e) - 1:]
    a, b = int(lo * SR), int(hi * SR)
    return a + int(np.argmax(ac[a:b]))


def cat():
    p = decode('cat/fs_449926.mp3')
    p = hp(p, 25)
    per = breath_period(p)
    n = per * int((len(p) - int(1.2 * SR)) / per)           # a whole number of breaths
    start = int(0.5 * SR)
    seg = p[start:start + n + int(0.35 * SR)]
    save('S37_CatPurr', loopify(seg, 0.35), 0.8, True, src(449926))
    REPORT['S37_CatPurr']['breath_sec'] = round(per / SR, 2)
    for name, sid, t0, t1 in [('S37_CatMeow1', 110011, 0.1, 1.5), ('S37_CatMeow2', 412017, 0.2, 1.05), ('S37_CatMeow3', 479272, 0.0, 0.9),
                              ('S37_CatTrill1', 508686, 0.14, 0.62), ('S37_CatTrill2', 508686, 0.98, 1.5), ('S37_CatHiss', 146963, 0.15, 1.4)]:
        m = cut(decode('cat/fs_%d.mp3' % sid), t0, t1)
        save(name, fade(hp(m, 180), 0.006, 0.12), 0.8, False, src(sid))


# ------------------------------------------------------------------ the dog
def dog():
    b = hp(decode('dog/fs_832435.mp3'), 90)
    far_taps = [(0.11, 0.3, 2200), (0.27, 0.17, 1500)]
    for i, (t0, t1) in enumerate([(3.2, 4.0), (5.45, 6.3), (11.27, 12.1)], 1):
        y = echo(lp(fade(cut(b, t0, t1), 0.004, 0.25), 3200), far_taps, 0.3)   # somewhere behind the houses
        save('S37_DogBark%d' % i, fade(y, 0.002, 0.3), 0.75, False, src(832435))
    save('S37_DogNear', fade(cut(b, 0.55, 2.0), 0.004, 0.3), 0.85, False, src(832435))       # three barks, close
    save('S37_DogNear2', fade(cut(b, 8.08, 9.7), 0.004, 0.3), 0.85, False, src(832435))
    save('S37_DogWoof', fade(cut(b, 14.76, 15.6), 0.004, 0.3), 0.8, False, src(832435))       # one bark
    p = hp(decode('dog/fs_479419.mp3'), 120)
    seg = cut(p, 8.0, 12.6)
    per = breath_period(seg, 0.2, 0.6)
    n = per * int((len(seg) - int(0.3 * SR)) / per)
    save('S37_DogPant', loopify(seg[:n + int(0.12 * SR)], 0.12), 0.7, True, src(479419))
    REPORT['S37_DogPant']['breath_sec'] = round(per / SR, 2)
    w = hp(decode('dog/fs_118970.mp3'), 150)
    save('S37_DogWhine1', fade(cut(w, 0.18, 1.05), 0.006, 0.12), 0.7, False, src(118970))
    save('S37_DogWhine2', fade(cut(w, 1.58, 2.55), 0.006, 0.12), 0.7, False, src(118970))
    s = hp(decode('dog/fs_118965.mp3'), 150)
    save('S37_DogSniff', fade(cut(s, 0.05, 2.5), 0.01, 0.2), 0.6, False, src(118965))


alarm()
steps()
cat()
dog()
used = {}
for name, r in REPORT.items():
    s = r.get('src') or {}
    if s.get('id'):
        used.setdefault(s['id'], dict(s, sounds=[]))['sounds'].append(name)
json.dump({'sounds': REPORT, 'sources': list(used.values())}, open(OUT + '/_sources.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for name in sorted(REPORT):
    r = REPORT[name]
    print('%-16s %5.2fs peak %.2f rms %.3f %s %s' % (name, r['sec'], r['peak'], r['rms'], 'loop' if r['loop'] else '', (r.get('src') or {}).get('id', '')))
print('sources used:', len(used))
