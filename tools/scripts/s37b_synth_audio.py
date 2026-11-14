# Stage 37b: own synthesised sounds for the new scenes (numpy/scipy; nothing downloaded):
#   the computer (fan hum, disk, mouse, keys, the messenger's two-note call, send / incoming, the bin),
#   the heavy street door of the stairwell (intercom + lock + creak; the slam), the sliding doors of the shop,
#   the hum of the shop fridges, and a new rain bed (the stage 37 one had sine "drops" that tinkled like a tap).
# Output: D:\dvor2007_work\gen\s37b_audio\out\S37_*.wav + _synth.json (loop flags for the import).
import json
import sys

sys.path.insert(0, 'D:/dvor2007_work/scripts')
import numpy as np
from scipy import signal

import s37b_audio_lib as L
from s37b_audio_lib import SR, lp, hp, bp, fade, loopify, reverb, echo

L.REPORT.clear()
RNG = np.random.default_rng(3772)


def tt(sec):
    return np.arange(int(sec * SR)) / SR


def white(n, seed=None):
    return (np.random.default_rng(seed) if seed is not None else RNG).standard_normal(int(n))


def pink(n, seed=None):
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, white(n, seed))


def put(buf, x, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * gain


def ping(f, dec, sec, phase=0.0):
    t = tt(sec)
    return np.sin(2 * np.pi * f * t + phase) * np.exp(-t * dec)


def click(seed, f1=1800.0, f2=6500.0, sec=0.012, dec=420.0):
    n = int(sec * SR)
    return bp(white(n, seed), f1, f2) * np.exp(-np.arange(n) / SR * dec)


def mix(*parts):
    """Sum of pieces of different length (all start together)."""
    out = np.zeros(max(len(q) for q in parts))
    for q in parts:
        out[:len(q)] += q
    return out


def save(name, x, peak, loop=False):
    L.save(name, x, peak, loop, None)


# ------------------------------------------------------------------ the computer
def pc():
    sec = 8.0
    n = int(sec * SR)
    t = tt(sec)
    fan = bp(pink(n, 1), 140, 1300) * (0.9 + 0.1 * np.sin(2 * np.pi * 0.21 * t))
    mains = 0.05 * np.sin(2 * np.pi * 100 * t) + 0.025 * np.sin(2 * np.pi * 200 * t + 0.4)
    whine = 0.008 * np.sin(2 * np.pi * 2870 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.37 * t))
    save('S37_PcHum', loopify(fan * 0.6 + mains + whine, 0.6), 0.5, True)
    # the disk wakes: the heads seek
    n = int(1.1 * SR)
    x = np.zeros(n)
    r = np.random.default_rng(5)
    at = 0.03
    while at < 0.95:
        put(x, mix(ping(r.uniform(1900, 3200), r.uniform(500, 900), 0.02), 0.6 * click(int(at * 1000), 1500, 5000, 0.008)), at, r.uniform(0.4, 1.0))
        at += r.uniform(0.018, 0.09)
    whirr = bp(pink(n, 6), 300, 900) * np.clip(tt(1.1) / 0.3, 0, 1) * 0.12
    save('S37_PcHdd', fade(hp(x, 600) + whirr, 0.005, 0.2), 0.45)
    # the mouse button: down, up
    m = np.zeros(int(0.16 * SR))
    put(m, click(11, 2200, 7000, 0.006, 700), 0.004, 1.0)
    put(m, ping(1700, 300, 0.015), 0.004, 0.25)
    put(m, click(12, 2600, 8000, 0.005, 800), 0.075, 0.65)
    save('S37_PcClick', fade(m, 0.001, 0.03), 0.5)
    # keys of a cheap keyboard: a clack on the way down, a softer one up
    for i, (f, seed) in enumerate(((310, 21), (260, 22), (350, 23)), 1):
        k = np.zeros(int(0.2 * SR))
        put(k, mix(ping(f, 90, 0.07) * 0.8, click(seed, 1400, 5200, 0.01, 380)), 0.003, 1.0)
        put(k, ping(f * 2.7, 220, 0.03) * 0.3, 0.004, 1.0)
        put(k, click(seed + 10, 1800, 6000, 0.007, 520), 0.085 + 0.01 * i, 0.4)
        save('S37_PcKey%d' % i, fade(k, 0.001, 0.05), 0.5)
    # the messenger calls: two soft falling notes, a human-like "o-oh" made of a few harmonics through two formants
    def vowel(f0, f1, sec, formants):
        tv = tt(sec)
        f = f0 + (f1 - f0) * (tv / sec) ** 0.8
        ph = 2 * np.pi * np.cumsum(f) / SR
        v = sum(np.sin(h * ph) / h ** 1.1 for h in range(1, 9))
        y = sum(signal.lfilter(*signal.iirpeak(fc / (SR / 2), q), v) * g for fc, q, g in formants)
        return y * np.clip(tv / 0.018, 0, 1) * np.clip((sec - tv) / 0.07, 0, 1)
    u = np.zeros(int(0.75 * SR))
    put(u, vowel(640, 560, 0.2, [(620, 5, 1.0), (1050, 6, 0.5)]), 0.01, 1.0)
    put(u, vowel(450, 370, 0.3, [(480, 5, 1.0), (880, 6, 0.45)]), 0.27, 1.0)
    save('S37_PcUhOh', fade(lp(reverb(u, 0.25, 0.12, 31, tone=4000)[:len(u)], 5000), 0.003, 0.08), 0.7)
    s = np.zeros(int(0.3 * SR))
    put(s, ping(880, 28, 0.09), 0.0, 0.8)
    put(s, ping(1320, 22, 0.16), 0.07, 0.9)
    save('S37_PcSend', fade(s, 0.003, 0.06), 0.45)
    b = ping(1046.5, 11, 0.4) + 0.5 * ping(1568, 14, 0.4) + 0.2 * ping(2093, 20, 0.4)
    save('S37_PcIn', fade(b, 0.004, 0.1), 0.45)
    # into the bin: paper crumples
    n = int(0.5 * SR)
    env = np.zeros(n)
    r = np.random.default_rng(41)
    for _ in range(26):
        i = int(r.uniform(0, 0.36) * SR)
        m2 = int(r.uniform(0.006, 0.03) * SR)
        env[i:i + m2] += r.uniform(0.3, 1.0) * np.hanning(m2)[:len(env[i:i + m2])]
    c = bp(white(n, 42), 1200, 7000) * env
    put(c, ping(140, 30, 0.12), 0.34, 0.6)
    save('S37_PcTrash', fade(c, 0.003, 0.1), 0.5)


# ------------------------------------------------------------------ the street door of the stairwell
def heavy_door():
    n = int(1.7 * SR)
    x = np.zeros(n)
    # the intercom lets you out: three short beeps
    for i in range(3):
        tb = tt(0.09)
        put(x, np.sin(2 * np.pi * (1480 if i % 2 == 0 else 1760) * tb) * np.clip(tb / 0.004, 0, 1) * np.clip((0.09 - tb) / 0.01, 0, 1), 0.02 + i * 0.13, 0.22)
    # the magnet lets go
    put(x, mix(ping(95, 22, 0.25) * 0.9, click(51, 300, 2500, 0.03, 160) * 0.8), 0.44, 1.0)
    # the leaf moves: a dry creak of the hinge
    tc = tt(0.85)
    f = 230 + 90 * np.sin(2 * np.pi * 1.3 * tc) + 40 * np.sin(2 * np.pi * 7.1 * tc)
    saw = 2 * ((np.cumsum(f) / SR) % 1.0) - 1
    stick = (np.sin(2 * np.pi * 17 * tc + 0.5 * np.sin(2 * np.pi * 3 * tc)) > 0.2).astype(float)
    creak = bp(saw * stick, 500, 3200) * np.hanning(len(tc)) * 0.35
    put(x, creak, 0.6, 1.0)
    put(x, bp(pink(int(0.85 * SR), 52), 80, 500) * np.hanning(int(0.85 * SR)) * 0.25, 0.6, 1.0)
    save('S37_DoorHeavyOpen', fade(reverb(x, 1.0, 0.3, 53, tone=2600)[:n + int(0.5 * SR)], 0.003, 0.4), 0.7)
    # it falls shut behind: iron on iron, the stairwell answers
    n = int(0.9 * SR)
    y = np.zeros(n)
    put(y, mix(ping(62, 9, 0.6), 0.7 * ping(118, 14, 0.5)), 0.02, 1.0)
    for fm, dec, g in ((310, 16, 0.5), (470, 22, 0.4), (742, 30, 0.3), (1130, 45, 0.2), (1890, 70, 0.12)):
        put(y, ping(fm, dec, 0.5), 0.02, g)
    put(y, click(54, 200, 5000, 0.04, 90), 0.018, 1.2)
    put(y, mix(ping(95, 22, 0.2) * 0.5, click(55, 400, 3000, 0.02, 200) * 0.5), 0.33, 1.0)      # the magnet takes it back
    save('S37_DoorHeavyShut', fade(reverb(y, 1.5, 0.45, 56, tone=2400), 0.002, 0.5), 0.85)


# ------------------------------------------------------------------ the sliding doors of the shop
def shop_door():
    def run(opening):
        sec = 1.15
        n = int(sec * SR)
        t = tt(sec)
        speed = np.clip(t / 0.22, 0, 1) * np.clip((sec - 0.12 - t) / 0.3, 0, 1)
        f = 60 + 150 * speed
        motor = 2 * ((np.cumsum(f * 2) / SR) % 1.0) - 1
        motor = bp(motor, 150, 1800) * speed * 0.25
        rollers = bp(pink(n, 61 if opening else 62), 200, 2400) * speed * (0.75 + 0.25 * np.sin(2 * np.pi * 9 * t)) * 0.6
        x = motor + rollers
        put(x, mix(click(63, 800, 5000, 0.012, 300) * 0.6, ping(1900, 60, 0.05) * 0.2), 0.0, 1.0)            # the relay
        if opening:
            put(x, ping(120, 30, 0.14) * 0.5, sec - 0.16, 1.0)                                          # the stop
        else:
            put(x, mix(ping(90, 22, 0.2) * 0.9, bp(white(int(0.06 * SR), 64), 150, 1200) * np.exp(-np.arange(int(0.06 * SR)) / SR * 60) * 0.6), sec - 0.17, 1.0)   # rubber on rubber
        return fade(x, 0.004, 0.08)
    save('S37_ShopDoorOpen', run(True), 0.5)
    save('S37_ShopDoorClose', run(False), 0.5)


def shop_fridge():
    sec = 9.0
    n = int(sec * SR)
    t = tt(sec)
    hum = 0.5 * np.sin(2 * np.pi * 50 * t) + 0.32 * np.sin(2 * np.pi * 100 * t + 0.6) + 0.16 * np.sin(2 * np.pi * 150 * t + 1.1) + 0.06 * np.sin(2 * np.pi * 250 * t)
    hum *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.13 * t)
    fan = bp(pink(n, 71), 250, 2200) * 0.5
    rattle = bp(white(n, 72), 2500, 5200) * (np.sin(2 * np.pi * 50 * t) > 0.92) * 0.05 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    save('S37_ShopFridge', loopify(hum * 0.5 + fan + rattle, 0.7), 0.5, True)


# ------------------------------------------------------------------ rain without the tinkling
def rain():
    sec = 16.0
    n = int(sec * SR)
    t = tt(sec)

    def side(seed):
        gust = 0.8 + 0.2 * np.sin(2 * np.pi * 0.09 * t + seed) * np.sin(2 * np.pi * 0.031 * t + 1.3 * seed)
        hiss = bp(white(n, seed), 1800, 9500) * 0.5 * gust                      # the fine rain itself
        body = bp(pink(n, seed + 1), 300, 2200) * 0.9 * gust                    # on asphalt and roofs
        far = lp(pink(n, seed + 2), 260) * 0.7                                  # the wash of the whole yard
        # heavier drops: short bursts of noise (no pitch - a pitched drop sounds like a dripping tap)
        r = np.random.default_rng(seed + 3)
        pat = np.zeros(n)
        for _ in range(2600):
            m = int(r.uniform(0.003, 0.012) * SR)
            i = int(r.uniform(0, sec - 0.05) * SR)
            pat[i:i + m] += r.uniform(0.15, 0.7) * r.standard_normal(m) * np.hanning(m)
        pat = bp(pat, 700, 5200) * 0.8
        return hiss + body + far + pat

    st = np.stack([side(101), side(202)], axis=1)
    L.save('S37_RainOut', loopify(st, 1.0), 0.6, True, None)

    def inside(seed):
        dull = lp(pink(n, seed), 420, 3) * 1.0                                  # behind the glass: only the low wash
        sill = np.zeros(n)
        r = np.random.default_rng(seed + 5)
        for _ in range(110):                                                    # drops on the tin sill: dull thuds, no ring
            m = int(r.uniform(0.012, 0.03) * SR)
            i = int(r.uniform(0, sec - 0.1) * SR)
            sill[i:i + m] += r.uniform(0.2, 0.6) * r.standard_normal(m) * np.exp(-np.arange(m) / SR * 160)
        return dull + lp(bp(sill, 180, 1400), 1600) * 0.5

    st = np.stack([inside(303), inside(404)], axis=1)
    L.save('S37_RainIn', loopify(st, 1.0), 0.5, True, None)


pc()
heavy_door()
shop_door()
shop_fridge()
rain()
json.dump({'sounds': L.REPORT}, open(L.OUT + '/_synth.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for name in sorted(L.REPORT):
    r = L.REPORT[name]
    print('%-18s %5.2fs ch %d peak %.2f rms %.3f %s' % (name, r['sec'], r['ch'], r['peak'], r['rms'], 'loop' if r['loop'] else ''))
