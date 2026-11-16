# Stage 42 (the yard outbreak): synthesised sounds, own work (numpy / scipy), nothing downloaded.
#   python s42_gen_audio.py  -> D:\dvor2007_work\gen\s42_audio\out\S42_*.wav (44.1 kHz, 16 bit, mono) + _report.json
# S42_Fire   loop  a car burning: low roar, hiss, crackle
# S42_Siren  loop  a two-tone siren far away behind houses
# S42_Crash        metal and glass (reserved for a crash staged later)
# S42_Puff         the "vaccination": a soft burst of air with a sugary chime on top
# Placeholder quality on purpose, like the stage 37 set: the game loads them by name from /Game/Dvor2007/Audio/S42 and
# each can be replaced by a recording later.
import json, os, wave
import numpy as np
from scipy import signal

SR = 44100
OUT = r'D:\dvor2007_work\gen\s42_audio\out'
os.makedirs(OUT, exist_ok=True)
REPORT = {}
RNG = np.random.default_rng(42)


def tt(dur): return np.arange(int(dur * SR)) / SR
def norm(x, peak=0.8):
    m = np.abs(x).max()
    return x if m < 1e-9 else x / m * peak
def save(name, x, peak=0.8, loop=False):
    x = norm(np.asarray(x, dtype=np.float64), peak)
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    REPORT[name] = {'sec': round(len(x) / SR, 2), 'rms': round(float(np.sqrt(np.mean(x ** 2))), 3), 'loop': loop, 'seam': round(float(abs(x[0] - x[-1])), 4) if loop else None}
def sos(kind, f, order=2): return signal.butter(order, np.asarray(f) / (SR / 2), btype=kind, output='sos')
def lp(x, f, order=2): return signal.sosfilt(sos('low', f, order), x)
def hp(x, f, order=2): return signal.sosfilt(sos('high', f, order), x)
def bp(x, f1, f2, order=2): return signal.sosfilt(sos('band', [f1, f2], order), x)
def white(n): return RNG.standard_normal(int(n))
def pink(n):
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]; a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, white(n))
def env_ad(n, a, d):
    t = np.arange(int(n)) / SR
    return np.clip(t / max(a, 1e-4), 0, 1) * np.exp(-np.maximum(t - a, 0) / d)
def loopify(x, xf=0.4):
    n = int(xf * SR)
    head, tail = x[:n], x[-n:]
    k = np.linspace(0, 1, n)
    return np.concatenate([head * np.sqrt(k) + tail * np.sqrt(1 - k), x[n:-n]])
def reverb(x, t60=0.8, wet=0.3, tone=3500.0):
    n = int(t60 * SR)
    ir = lp(white(n) * np.exp(-6.9 * np.arange(n) / n), tone)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = signal.fftconvolve(x, ir)[:len(x) + n]
    out = np.zeros(len(y)); out[:len(x)] += x * (1 - wet * 0.5)
    return out + y * wet
def put(buf, x, at, gain=1.0):
    i = int(at * SR)
    if i < len(buf):
        n = min(len(x), len(buf) - i)
        buf[i:i + n] += x[:n] * gain


def fire():
    dur = 8.0
    n = int(dur * SR)
    t = tt(dur)
    # the roar breathes slowly; the hiss sits over it
    breath = 0.75 + 0.25 * lp(white(n), 1.2) / 0.02
    breath = np.clip(breath, 0.4, 1.3)
    roar = lp(pink(n), 190) * 9.0 * breath
    hiss = bp(white(n), 700, 3200) * 0.10 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.31 * t + 1.0))
    x = roar + hiss
    # crackle: snaps of every size, a few loud pops
    for i in range(190):
        at = RNG.uniform(0.05, dur - 0.3)
        d = RNG.uniform(0.0015, 0.012)
        k = int(max(d * 8, 0.01) * SR)
        f1 = RNG.uniform(1200, 3500)
        snap = bp(white(k), f1, f1 * RNG.uniform(1.6, 2.6)) * env_ad(k, 0.0003, d)
        put(x, snap, at, RNG.uniform(0.25, 1.0) ** 2 * 2.2)
    for i in range(9):
        at = RNG.uniform(0.2, dur - 0.5)
        k = int(0.09 * SR)
        pop = lp(white(k), 900) * env_ad(k, 0.0005, 0.018)
        put(x, pop, at, RNG.uniform(1.6, 3.0))
    save('S42_Fire', loopify(x, 0.5), 0.7, True)


def siren():
    dur = 6.0
    t = tt(dur)
    # two tones, half a second each, heard through a few hundred metres of wet air and round a corner
    f = np.where((t * 1.0) % 1.0 < 0.5, 650.0, 870.0)
    f = lp(f, 18)                                  # the horn does not jump from tone to tone
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.22 * np.sin(3 * ph)
    x = bp(x, 400, 1500)
    x = reverb(x, 1.6, 0.6, 1400.0)[:len(t)]
    x += lp(pink(len(t)), 300) * 0.5               # the air itself
    save('S42_Siren', loopify(x, 0.5), 0.5, True)


def crash():
    dur = 1.8
    n = int(dur * SR)
    x = np.zeros(n)
    put(x, lp(white(int(0.3 * SR)), 170) * env_ad(int(0.3 * SR), 0.002, 0.07), 0.0, 5.0)        # the body of the blow
    put(x, bp(white(int(0.5 * SR)), 900, 6000) * env_ad(int(0.5 * SR), 0.001, 0.05), 0.0, 1.3)  # the tear of metal
    t = tt(dur)
    for i in range(11):                                                                           # a panel rings
        f = RNG.uniform(170, 3600)
        x += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6.28)) * np.exp(-t / RNG.uniform(0.07, 0.45)) * RNG.uniform(0.08, 0.3)
    for i in range(22):                                                                           # glass comes down
        at = RNG.uniform(0.06, 1.1)
        f = RNG.uniform(3200, 9500)
        k = int(0.12 * SR)
        tk = np.arange(k) / SR
        put(x, np.sin(2 * np.pi * f * tk) * np.exp(-tk / RNG.uniform(0.008, 0.04)), at, RNG.uniform(0.05, 0.22))
    save('S42_Crash', reverb(x, 0.9, 0.25), 0.85, False)


def puff():
    dur = 0.9
    n = int(dur * SR)
    x = bp(white(n), 500, 5200) * env_ad(n, 0.012, 0.16)
    x += lp(white(n), 350) * env_ad(n, 0.02, 0.10) * 1.5
    t = tt(dur)
    for i, f in enumerate((1568.0, 2093.0, 2637.0, 3136.0)):                                        # the sugar on top
        at = 0.05 + i * 0.055
        k = int(0.5 * SR)
        tk = np.arange(k) / SR
        put(x, (np.sin(2 * np.pi * f * tk) + 0.3 * np.sin(2 * np.pi * f * 2.01 * tk)) * np.exp(-tk / 0.11), at, 0.16)
    save('S42_Puff', reverb(x, 0.5, 0.2), 0.75, False)


fire(); siren(); crash(); puff()
json.dump({'sounds': REPORT}, open(os.path.join(OUT, '_report.json'), 'w', encoding='utf-8'), indent=1)
for k, v in REPORT.items():
    print(k, v)
