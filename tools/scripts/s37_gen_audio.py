# Stage 37: synthesised sounds for the new opening and the living yard (own work, numpy/scipy; voices: built-in
# Windows speech as a stand-in, see s37_tts.ps1). Output: D:\dvor2007_work\gen\s37_audio\out\S37_*.wav (44.1 kHz, 16 bit).
# Everything here is a placeholder-quality layer the author can replace with recordings / AI generations one by one:
# the game loads the sounds by name from /Game/Dvor2007/Audio/S37.
import os, sys, wave, json
import numpy as np
from scipy import signal

SR = 44100
OUT = r'D:\dvor2007_work\gen\s37_audio\out'
TTS = r'D:\dvor2007_work\gen\s37_audio\tts'
os.makedirs(OUT, exist_ok=True)
REPORT = {}
RNG = np.random.default_rng(37)

# ------------------------------------------------------------------ helpers
def tt(dur): return np.arange(int(dur * SR)) / SR
def norm(x, peak=0.8):
    m = np.abs(x).max()
    return x if m < 1e-9 else x / m * peak
def save(name, x, peak=0.8, loop=False):
    x = np.asarray(x, dtype=np.float64)
    x = norm(x, peak)
    ch = 1 if x.ndim == 1 else x.shape[1]
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    mono = x if x.ndim == 1 else x.mean(axis=1)
    seam = float(abs(mono[0] - mono[-1])) if loop else None
    REPORT[name] = {'sec': round(len(mono) / SR, 2), 'ch': ch, 'rms': round(float(np.sqrt(np.mean(mono ** 2))), 3), 'loop': loop, 'seam': None if seam is None else round(seam, 4)}
def sos(kind, f, order=2):
    return signal.butter(order, np.asarray(f) / (SR / 2), btype=kind, output='sos')
def lp(x, f, order=2): return signal.sosfilt(sos('low', f, order), x, axis=0)
def hp(x, f, order=2): return signal.sosfilt(sos('high', f, order), x, axis=0)
def bp(x, f1, f2, order=2): return signal.sosfilt(sos('band', [f1, f2], order), x, axis=0)
def reson(x, f, q):
    b, a = signal.iirpeak(f / (SR / 2), q)
    return signal.lfilter(b, a, x)
def white(n, seed=None):
    return (np.random.default_rng(seed) if seed is not None else RNG).standard_normal(int(n))
def pink(n, seed=None):
    w = white(n, seed)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]; a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)
def env_ad(n, a, d):
    t = np.arange(int(n)) / SR
    return np.clip(t / max(a, 1e-4), 0, 1) * np.exp(-np.maximum(t - a, 0) / d)
def fade(x, a=0.01, r=0.01):
    x = x.copy(); na, nr = int(a * SR), int(r * SR)
    if na > 0: x[:na] = (x[:na].T * np.linspace(0, 1, na)).T
    if nr > 0: x[-nr:] = (x[-nr:].T * np.linspace(1, 0, nr)).T
    return x
def loopify(x, xf=0.25):
    """Seamless loop: the tail is cross-faded into the head (equal power)."""
    n = int(xf * SR)
    if len(x) < 3 * n: return x
    head, tail = x[:n], x[-n:]
    k = np.linspace(0, 1, n)
    if x.ndim > 1: k = k[:, None]
    mix = head * np.sqrt(k) + tail * np.sqrt(1 - k)
    return np.concatenate([mix, x[n:-n]], axis=0)
def reverb(x, t60=0.8, wet=0.3, seed=1, pre=0.012, tone=3500.0):
    n = int(t60 * SR)
    ir = white(n, seed) * np.exp(-6.9 * np.arange(n) / n)
    ir = lp(ir, tone)
    ir = np.concatenate([np.zeros(int(pre * SR)), ir]); ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = signal.fftconvolve(x, ir)[:len(x) + n]
    out = np.zeros(len(y)); out[:len(x)] += x * (1 - wet * 0.5)
    return out + y * wet
def put(buf, x, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf): return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * gain
def read_wav(path):
    with wave.open(path, 'rb') as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        d = np.frombuffer(w.readframes(n), dtype='<i2').astype(np.float64) / 32768.0
    if ch > 1: d = d.reshape(-1, ch).mean(axis=1)
    if sr != SR: d = signal.resample_poly(d, SR, sr)
    return d
def tts(name, trim=True):
    x = read_wav(os.path.join(TTS, name + '.wav'))
    if trim:
        e = np.abs(x) > 0.01
        if e.any():
            i0, i1 = np.argmax(e), len(e) - np.argmax(e[::-1])
            x = x[max(0, i0 - 400):min(len(x), i1 + 2000)]
    return norm(x, 0.9)
def repitch(x, ratio):
    """Change pitch and speed together (ratio > 1 = higher and shorter)."""
    up, down = 1000, int(round(1000 * ratio))
    return signal.resample_poly(x, up, down)
def soft(x, drive=2.5): return np.tanh(x * drive) / np.tanh(drive)
def saw(f, n, phase=0.0):
    ph = phase + np.cumsum(np.broadcast_to(f, (n,))) / SR
    return 2.0 * (ph % 1.0) - 1.0, ph
def hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)

# ------------------------------------------------------------------ flat: the wake-up
def phone_buzz():
    # a candybar phone on a wooden nightstand: 0.85 s buzz, 0.35 s gap, twice per loop
    n = int(2.4 * SR); x = np.zeros(n); t = tt(2.4)
    for t0 in (0.0, 1.2):
        m = int(0.85 * SR); tb = np.arange(m) / SR
        f = 172 + 6 * np.sin(2 * np.pi * 3.1 * tb) + 10 * np.exp(-tb * 30)       # the motor spins up
        ph = 2 * np.pi * np.cumsum(f) / SR
        motor = np.sign(np.sin(ph)) * 0.5 + np.sin(ph) * 0.5
        clicks = (np.diff(np.sign(np.sin(ph)), prepend=0) > 0).astype(float)      # the case hits the wood once per turn
        rattle = reson(clicks, 620, 9) * 0.9 + reson(clicks, 1480, 14) * 0.5 + reson(clicks, 2900, 18) * 0.25
        body = lp(motor, 700) * 0.10 + norm(rattle, 1.0) * (0.75 + 0.25 * np.sin(2 * np.pi * 11 * tb))      # ears hear the rattle more than the motor
        e = np.clip(tb / 0.03, 0, 1) * np.clip((0.85 - tb) / 0.05, 0, 1)
        put(x, body * e, t0)
    x = reverb(hp(x, 90), 0.25, 0.18, 3, tone=2500)[:n]
    save('S37_PhoneBuzz', x, 0.8, True)

def through_wall(x, f=430.0):
    y = lp(hp(x, 70), f, 4)
    y = reverb(y, 0.45, 0.35, 5, tone=900)[:len(x)]
    return y
def through_window(x, f1=170.0, f2=1900.0):
    y = bp(x, f1, f2, 2)
    return reverb(y, 0.7, 0.3, 6, tone=1800)[:len(x) + int(0.5 * SR)]

def jingle(notes, dur=0.22):
    out = np.zeros(int((len(notes) * dur + 0.8) * SR))
    for i, m in enumerate(notes):
        n = int(0.7 * SR); tb = np.arange(n) / SR
        s = (np.sin(2 * np.pi * hz(m) * tb) + 0.4 * np.sin(2 * np.pi * hz(m) * 2 * tb) + 0.2 * np.sin(2 * np.pi * hz(m) * 3 * tb)) * np.exp(-tb * 5) * np.clip(tb / 0.01, 0, 1)
        put(out, s, i * dur, 0.5)
    return out

def tv_wall():
    # the neighbours' television through the wall: news, a serial, a jingle - words are lost, the voice melody stays
    dur = 46.0; x = np.zeros(int(dur * SR))
    at = 0.4
    put(x, jingle([72, 76, 79, 84, 79, 84]), at, 0.6); at += 2.4
    for name, g in (('tv_news1', 0.8), ('tv_news2', 0.8)):
        v = tts(name); put(x, v, at, g); at += len(v) / SR + 0.7
    put(x, jingle([67, 71, 74, 71, 67]), at, 0.5); at += 2.0
    for name in ('tv_serial_f', 'tv_serial_m'):
        v = tts(name); put(x, v, at, 0.75); at += len(v) / SR + 0.9
    # a bed of studio noise and soft music under the voices
    bed = bp(pink(len(x), 11), 150, 900) * 0.05
    pad = np.zeros(len(x))
    for i, ch in enumerate([[45, 52, 57], [41, 48, 53], [43, 50, 55], [45, 52, 57]] * 3):
        n = int(4.0 * SR); tb = np.arange(n) / SR
        s = sum(np.sin(2 * np.pi * hz(m) * tb) for m in ch) * np.clip(tb / 0.8, 0, 1) * np.clip((4.0 - tb) / 0.8, 0, 1)
        put(pad, s, i * 3.8, 0.02)
    y = through_wall(x + bed + pad)
    y = y[:int(min(dur, at + 0.5) * SR)]
    save('S37_TvWall', loopify(y, 0.6), 0.8, True)

def sigh():
    # heavy breath of a man waking up: a short inhale through the nose, a long tired exhale with a little voice
    n = int(2.6 * SR); x = np.zeros(n)
    ni = int(0.75 * SR); ti = np.arange(ni) / SR
    inh = bp(white(ni, 21), 900, 3800) * np.sin(np.pi * ti / 0.75) ** 1.5 * 0.5
    put(x, inh, 0.05)
    ne = int(1.55 * SR); te = np.arange(ne) / SR
    ex = bp(white(ne, 22), 350, 2400) * (np.clip(te / 0.12, 0, 1) * np.exp(-te * 1.9))
    f = 104 - 14 * te
    s, _ = saw(f, ne)
    voiced = (reson(s, 520, 4) * 0.6 + reson(s, 1050, 5) * 0.35) * np.clip(te / 0.15, 0, 1) * np.exp(-te * 3.2)
    put(x, ex * 0.9 + lp(voiced, 1800) * 0.16, 0.95)
    save('S37_Sigh', fade(x, 0.01, 0.1), 0.6)

def bed_creak():
    # old springs under a shifting weight: stick-slip pulses through narrow resonances
    n = int(0.9 * SR); t = tt(0.9)
    rate = 55 + 45 * np.sin(np.pi * t / 0.9) + 10 * np.sin(2 * np.pi * 7 * t)
    ph = np.cumsum(rate) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float) * (0.6 + 0.4 * RNG.random(n))
    x = reson(pulses, 780, 22) + 0.7 * reson(pulses, 1320, 28) + 0.4 * reson(pulses, 2150, 30)
    x *= np.sin(np.pi * t / 0.9) ** 0.7
    x += lp(white(n, 31), 180) * 0.02 * np.sin(np.pi * t / 0.9)        # the frame takes the weight
    save('S37_BedCreak', fade(reverb(x, 0.3, 0.2, 7)[:n], 0.01, 0.08), 0.6)

def cloth():
    n = int(0.7 * SR); t = tt(0.7)
    x = bp(white(n, 41), 1200, 6500) * (0.55 * np.sin(np.pi * t / 0.7) ** 2 + 0.45 * np.abs(np.sin(2 * np.pi * 2.6 * t)) * np.sin(np.pi * t / 0.7))
    save('S37_Cloth', fade(x, 0.02, 0.1), 0.35)

def wake_ring():
    # the ear ring and the slow pulse of a bad awakening (played once in the dark)
    n = int(9.0 * SR); t = tt(9.0)
    ring = (np.sin(2 * np.pi * 5850 * t) + 0.6 * np.sin(2 * np.pi * 6020 * t + 1.0)) * np.exp(-t / 3.2) * np.clip(t / 1.5, 0, 1) * 0.10
    heart = np.zeros(n)
    for k in range(9):
        for dt, g in ((0.0, 1.0), (0.26, 0.7)):
            m = int(0.22 * SR); tb = np.arange(m) / SR
            thump = np.sin(2 * np.pi * (52 * tb + 30 * (1 - np.exp(-tb * 40)) / 40)) * np.exp(-tb * 22)
            put(heart, thump, 0.6 + k * 0.95 + dt, g * (1 - k / 14.0))
    save('S37_WakeRing', fade(ring + lp(heart, 160) * 0.8, 0.3, 1.5), 0.55)

def clock_tick():
    n = int(2.0 * SR); x = np.zeros(n)
    for t0, f, g in ((0.05, 2700, 1.0), (1.05, 2150, 0.8)):
        m = int(0.06 * SR); tb = np.arange(m) / SR
        c = white(m, int(f)) * np.exp(-tb * 190)
        put(x, reson(c, f, 12) + 0.5 * reson(c, f * 1.9, 14), t0, g)
    save('S37_ClockTick', reverb(x, 0.2, 0.15, 9)[:n], 0.5, True)

def fridge_hum():
    n = int(6.0 * SR); t = tt(6.0)
    x = 0.6 * np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 100 * t + 0.4) + 0.18 * np.sin(2 * np.pi * 150 * t) + 0.1 * np.sin(2 * np.pi * 200 * t + 1.1)
    x *= 1 + 0.06 * np.sin(2 * np.pi * 0.5 * t)
    x += bp(pink(n, 51), 200, 1200) * 0.25 + 0.05 * reson(white(n, 52), 1630, 30)
    save('S37_FridgeHum', loopify(x, 0.5), 0.5, True)

def tap_drip():
    n = int(6.0 * SR); x = np.zeros(n)
    for t0, f in ((0.4, 1150), (2.5, 1010), (4.3, 1230)):
        m = int(0.16 * SR); tb = np.arange(m) / SR
        fr = f * (1 + 0.5 * np.exp(-tb * 60))
        d = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tb * 38) * np.clip(tb / 0.002, 0, 1)
        put(x, d, t0, 1.0); put(x, bp(white(m, int(f)), 2500, 7000) * np.exp(-tb * 120), t0, 0.25)
    save('S37_TapDrip', reverb(x, 0.5, 0.3, 12, tone=5000)[:n], 0.45, True)

def lighter():
    n = int(0.9 * SR); x = np.zeros(n)
    m = int(0.09 * SR); tb = np.arange(m) / SR
    wheel = bp(white(m, 61), 2500, 9000) * (np.abs(np.sin(2 * np.pi * 38 * tb)) ** 3) * np.exp(-tb * 16)
    put(x, wheel, 0.02, 1.0)
    m2 = int(0.7 * SR); tb = np.arange(m2) / SR
    flame = bp(white(m2, 62), 150, 900) * np.clip(tb / 0.05, 0, 1) * np.exp(-tb * 2.2)
    put(x, flame, 0.10, 0.25)
    save('S37_Lighter', fade(x, 0.002, 0.1), 0.5)

def exhale():
    n = int(1.6 * SR); t = tt(1.6)
    x = bp(white(n, 71), 500, 3000) * np.clip(t / 0.15, 0, 1) * np.exp(-t * 1.7) + lp(white(n, 72), 300) * 0.3 * np.exp(-t * 2.5)
    save('S37_Exhale', fade(x, 0.02, 0.2), 0.35)

def steps():
    for i in range(4):
        # indoors: socks/slippers on old parquet - a soft low thud and a little board creak
        n = int(0.34 * SR); tb = np.arange(n) / SR
        thud = np.sin(2 * np.pi * (72 + 6 * i) * tb + 0.4) * np.exp(-tb * 34) + lp(white(n, 80 + i), 420) * np.exp(-tb * 50) * 0.9
        creak = reson((np.diff(np.floor(np.cumsum(64 + 30 * tb) / SR * 1.0), prepend=0) > 0).astype(float), 900 + 140 * i, 25) * np.exp(-((tb - 0.12) / 0.06) ** 2) * 0.10
        save('S37_StepIn%d' % (i + 1), fade(thud + creak, 0.002, 0.05), 0.5)
        # outdoors: wet asphalt - grit scuff, then the splash tick of the water film
        n = int(0.36 * SR); tb = np.arange(n) / SR
        heel = lp(white(n, 90 + i), 600) * np.exp(-tb * 45) + np.sin(2 * np.pi * 95 * tb) * np.exp(-tb * 40) * 0.6
        grit = bp(white(n, 95 + i), 1800, 6500) * np.exp(-((tb - 0.07 - 0.01 * i) / 0.045) ** 2) * 0.55
        wet = bp(white(n, 99 + i), 3500, 9000) * np.exp(-((tb - 0.15) / 0.05) ** 2) * 0.22
        save('S37_StepOut%d' % (i + 1), fade(heel + grit + wet, 0.002, 0.05), 0.5)

# ------------------------------------------------------------------ music (original)
def env(n, a, d, s, r):
    t = np.arange(n) / SR; total = n / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / d))
    return e * np.clip((total - t) / r, 0, 1)
def kick(f0=48):
    n = int(0.2 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (f0 * t + 70 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * 18)
def hat(seed, dec=120):
    n = int(0.05 * SR); t = np.arange(n) / SR
    return hp(white(n, seed), 6000) * np.exp(-t * dec)
def snare(seed):
    n = int(0.16 * SR); t = np.arange(n) / SR
    return bp(white(n, seed), 900, 5000) * np.exp(-t * 28) + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 40) * 0.5
def addw(buf, x, at, gain):
    i = int(at * SR) % len(buf); idx = (i + np.arange(len(x))) % len(buf)
    np.add.at(buf, idx, x * gain)
def reed(f, dur):
    # accordion-like reed: two slightly detuned saws, a soft low-pass, a slow tremolo
    n = int(dur * SR); t = np.arange(n) / SR
    s1, _ = saw(f * 1.004, n); s2, _ = saw(f * 0.996, n, 0.37)
    s = lp(s1 + s2, min(3200, f * 6)) * (1 + 0.12 * np.sin(2 * np.pi * 5.3 * t))
    return s * env(n, 0.03, 0.25, 0.75, 0.06)
def pluck(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) / k for k in (1, 2, 3, 4, 5))
    return s * np.exp(-t * 9) * np.clip(t / 0.004, 0, 1)
def bass(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    s, _ = saw(f, n)
    return lp(s, 420) * env(n, 0.005, 0.15, 0.6, 0.03)

def music_window():
    # a yard waltz-chanson on a tape recorder behind somebody's window: accordion, bass, a brushed beat. A minor, 96 BPM, 3/4.
    beat = 60.0 / 96.0; bars = 16; n = int(round(bars * 3 * beat * SR)); buf = np.zeros(n)
    chords = [(57, [57, 60, 64]), (57, [57, 60, 64]), (50, [57, 62, 65]), (50, [57, 62, 65]), (52, [56, 59, 64]), (52, [56, 59, 64]), (57, [57, 60, 64]), (57, [57, 60, 64]),
              (53, [57, 60, 65]), (53, [57, 60, 65]), (48, [55, 60, 64]), (48, [55, 60, 64]), (50, [57, 62, 65]), (52, [56, 59, 64]), (57, [57, 60, 64]), (52, [56, 59, 62])]
    mel = [[69, None, 72], [76, None, 74], [72, None, 69], [74, 72, 69], [71, None, 68], [64, None, 68], [69, None, None], [None, 64, 67],
           [69, None, 72], [77, None, 76], [72, None, 76], [79, 76, 72], [74, None, 77], [76, None, 71], [69, None, None], [None, None, 64]]
    for b in range(bars):
        t0 = b * 3 * beat; root, ch = chords[b]
        addw(buf, bass(hz(root - 12), beat * 0.9), t0, 0.5)
        for k in (1, 2):
            for m in ch: addw(buf, reed(hz(m), beat * 0.45), t0 + k * beat, 0.07)
            addw(buf, hat(b * 3 + k, 90), t0 + k * beat, 0.05)
        addw(buf, kick(52), t0, 0.35)
        i = 0
        while i < 3:
            m = mel[b][i]
            if m is not None:
                length = 1
                while i + length < 3 and mel[b][i + length] is None: length += 1
                addw(buf, reed(hz(m), beat * length * 0.95), t0 + i * beat, 0.22)
            i += 1
    y = buf * (1 + 0.012 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR))      # tape wow
    y = bp(soft(y * 0.7, 1.4), 190, 2300, 2)
    y = reverb(y, 0.6, 0.25, 15, tone=1500)[:n]
    save('S37_MusicWindow', loopify(y, 0.4), 0.8, True)

def radio_kitchen():
    # the kitchen radio: a 2007 dance-pop tune of our own (A minor, 128 BPM) squeezed through a tiny speaker
    beat = 60.0 / 128.0; e8 = beat / 2; bars = 16; n = int(round(bars * 4 * beat * SR)); buf = np.zeros(n)
    prog = [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [55, 60, 64]), (43, [55, 59, 62])] * 4
    arp = [0, 1, 2, 1, 0, 2, 1, 2]
    lead = [[76, None, 74, 72, None, 69, None, 72], [77, None, 76, 72, None, 69, None, None], [79, None, 76, 72, None, 76, None, 72], [74, None, 71, 67, None, 71, 74, None]]
    for b in range(bars):
        t0 = b * 4 * beat; root, ch = prog[b]
        for i in range(4):
            addw(buf, kick(50), t0 + i * beat, 0.6)
            addw(buf, hat(b * 8 + i, 110), t0 + i * beat + e8, 0.10)
        for i in (1, 3): addw(buf, snare(b * 5 + i), t0 + i * beat, 0.22)
        for i in range(8):
            addw(buf, bass(hz(root - (12 if i % 2 == 0 else 0)), e8 * 0.8), t0 + i * e8, 0.34 if i % 2 else 0.2)
            addw(buf, pluck(hz(ch[arp[i]] + 12), 0.3), t0 + i * e8, 0.10)
        if b >= 4:
            for i, m in enumerate(lead[b % 4]):
                if m is not None: addw(buf, reed(hz(m), e8 * 1.7) , t0 + i * e8, 0.16)
        for m in ch:
            nn = int(4 * beat * SR); tb = np.arange(nn) / SR
            s1, _ = saw(hz(m) * 1.006, nn); s2, _ = saw(hz(m) * 0.994, nn, 0.5)
            addw(buf, lp(s1 + s2, 1800) * np.clip(tb / 0.05, 0, 1) * np.clip((4 * beat - tb) / 0.05, 0, 1), t0, 0.035)
    y = bp(soft(buf * 0.8, 2.0), 320, 3300, 3)
    y += bp(white(n, 77), 500, 3000) * 0.006 + 0.004 * np.sin(2 * np.pi * 50 * np.arange(n) / SR)
    save('S37_RadioKitchen', loopify(y, 0.2), 0.8, True)
    dj = bp(soft(tts('radio_dj') * 1.2, 2.0), 320, 3300, 3)
    save('S37_RadioDJ', fade(dj, 0.01, 0.1), 0.8)

def football():
    # a match on somebody's television behind a window: stadium hum, the commentator, a goal
    dur = 34.0; n = int(dur * SR); t = tt(dur)
    crowd = bp(pink(n, 81), 250, 1900) * (0.5 + 0.25 * np.sin(2 * np.pi * 0.11 * t) + 0.15 * np.sin(2 * np.pi * 0.37 * t + 1))
    chant = np.zeros(n)
    for k in range(10):   # the stands chanting in rhythm
        m = int(0.5 * SR); tb = np.arange(m) / SR
        s, _ = saw(190 + 15 * (k % 3), m)
        put(chant, lp(s, 900) * np.sin(np.pi * tb / 0.5) ** 2, 4.0 + k * 0.62, 0.06)
    x = crowd * 0.5 + chant
    at = 1.0
    for name in ('football1', 'football2'):
        v = tts(name); put(x, v, at, 0.55); at += len(v) / SR + 1.6
    v = tts('football3'); goal_at = at; put(x, v, at, 0.7)
    roar = bp(pink(int(6 * SR), 83), 300, 2600) * np.clip(np.arange(int(6 * SR)) / SR / 0.5, 0, 1) * np.exp(-np.arange(int(6 * SR)) / SR / 2.5)
    put(x, roar, goal_at + 1.0, 0.9)
    wh = tt(0.9); whistle = np.sin(2 * np.pi * 2850 * wh + 4 * np.sin(2 * np.pi * 34 * wh)) * np.clip(wh / 0.02, 0, 1) * np.clip((0.9 - wh) / 0.1, 0, 1)
    put(x, whistle, goal_at - 2.2, 0.08)
    y = through_window(x, 160, 2100)[:n]
    save('S37_Football', loopify(y, 0.8), 0.8, True)

def quarrel():
    # a family row behind a lit window; the words are half lost in the wall, the tone is not
    seq = [('quarrel_m1', 1.0, 0.94), ('quarrel_f1', 1.0, 1.05), ('quarrel_m2', 1.0, 0.92), ('quarrel_f2', 1.0, 1.06), ('quarrel_m3', 1.0, 0.9), ('quarrel_f3', 1.0, 1.04), ('quarrel_m4', 1.0, 0.9)]
    parts = []; at = 0.3
    for name, g, pr in seq:
        v = soft(repitch(tts(name), pr) * 1.3, 2.2)
        parts.append((at, v * g)); at += len(v) / SR + RNG.uniform(0.15, 0.6)
    n = int((at + 3.0) * SR); x = np.zeros(n)
    for a, v in parts: put(x, v, a)
    # the door at the end
    m = int(0.5 * SR); tb = np.arange(m) / SR
    slam = np.sin(2 * np.pi * 70 * tb) * np.exp(-tb * 16) + lp(white(m, 91), 900) * np.exp(-tb * 30)
    put(x, slam, at + 0.2, 0.9)
    y = lp(hp(x, 110), 1500, 3)
    y = reverb(y, 0.55, 0.35, 21, tone=1300)[:n]
    save('S37_Quarrel', fade(y, 0.02, 0.3), 0.8)
    # two men on a stairwell landing behind an open transom window
    parts = []; at = 0.3
    for name, pr in (('stairs_a1', 0.93), ('stairs_b1', 1.07), ('stairs_a2', 0.93), ('stairs_b2', 1.07)):
        v = repitch(tts(name), pr); parts.append((at, v)); at += len(v) / SR + RNG.uniform(0.3, 0.7)
    n = int((at + 1.5) * SR); x = np.zeros(n)
    for a, v in parts: put(x, v, a)
    y = reverb(lp(hp(x, 120), 2200, 2), 1.3, 0.5, 23, tone=2000)[:n]      # the echo of a concrete stairwell
    save('S37_StairsTalk', fade(y, 0.02, 0.3), 0.8)
    for i, (name, pr) in enumerate((('alarm_yell1', 0.95), ('alarm_yell2', 0.92))):
        v = soft(repitch(tts(name), pr) * 1.4, 2.4)
        y = reverb(bp(v, 200, 3200, 2), 1.1, 0.4, 25 + i, tone=2600)       # shouted out of a window into the yard
        save('S37_AlarmYell%d' % (i + 1), fade(y, 0.01, 0.3), 0.8)

# ------------------------------------------------------------------ yard
def rain():
    dur = 14.0; n = int(dur * SR); t = tt(dur)
    def side(seed):
        hiss = bp(pink(n, seed), 900, 9000) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t + seed))
        low = lp(pink(n, seed + 1), 350) * 0.5                                          # the far wash of the yard
        drops = np.zeros(n)
        r = np.random.default_rng(seed + 2)
        for _ in range(520):                                                            # single drops on tin, leaves, asphalt
            f = r.uniform(1500, 6500); m = int(0.02 * SR); tb = np.arange(m) / SR
            put(drops, np.sin(2 * np.pi * f * tb) * np.exp(-tb * r.uniform(250, 600)), r.uniform(0, dur - 0.05), r.uniform(0.05, 0.35))
        return hiss * 0.55 + low + drops
    st = np.stack([side(101), side(202)], axis=1)
    save('S37_RainOut', loopify(st, 0.8), 0.7, True)
    # the same rain heard from a room: the wash is dull, single drops knock on the window ledge
    def inside(seed):
        dull = lp(pink(n, seed), 520, 3) * 0.9
        knocks = np.zeros(n); r = np.random.default_rng(seed + 5)
        for _ in range(70):
            f = r.uniform(600, 1500); m = int(0.05 * SR); tb = np.arange(m) / SR
            put(knocks, (np.sin(2 * np.pi * f * tb) + 0.5 * np.sin(2 * np.pi * f * 2.3 * tb)) * np.exp(-tb * r.uniform(90, 200)), r.uniform(0, dur - 0.1), r.uniform(0.08, 0.3))
        return dull + lp(knocks, 2400)
    st = np.stack([inside(303), inside(404)], axis=1)
    save('S37_RainIn', loopify(st, 0.8), 0.55, True)

def bark(seed, f0=300.0, length=0.2):
    n = int(length * SR); tb = np.arange(n) / SR
    f = f0 * (1.0 + 0.25 * np.exp(-tb * 30)) * (1 - 0.35 * tb / length)
    s, _ = saw(f, n)
    rough = 1 + 0.6 * np.sign(np.sin(2 * np.pi * 74 * tb))
    src = s * rough + white(n, seed) * 0.5
    y = reson(src, 620, 4) + 0.8 * reson(src, 1150, 5) + 0.45 * reson(src, 2500, 6)
    return y * np.clip(tb / 0.012, 0, 1) * np.exp(-tb * (7 / length))

def dog():
    pats = {1: [(0.0, 300, 0.2), (0.34, 285, 0.22)], 2: [(0.0, 310, 0.19), (0.3, 300, 0.2), (0.62, 280, 0.24), (1.3, 295, 0.2), (1.62, 280, 0.23)], 3: [(0.0, 270, 0.26)]}
    for k, pat in pats.items():
        n = int((pat[-1][0] + 1.6) * SR); x = np.zeros(n)
        for i, (t0, f0, ln) in enumerate(pat): put(x, bark(110 + k * 10 + i, f0, ln), t0, 1.0 - 0.1 * (i % 2))
        y = reverb(x, 1.3, 0.45, 30 + k, tone=2400)[:n]                 # between panel houses
        save('S37_DogBark%d' % k, fade(y, 0.002, 0.3), 0.8)
    # close: the dog on the chain by the garage (drier, with a growl before)
    n = int(2.4 * SR); x = np.zeros(n); tg = tt(0.8)
    g, _ = saw(95 + 8 * np.sin(2 * np.pi * 3 * tg), len(tg))
    growl = lp(g * (1 + 0.8 * np.sign(np.sin(2 * np.pi * 31 * tg))), 600) * np.sin(np.pi * tg / 0.8) * 0.5
    put(x, growl, 0.0)
    for i, (t0, f0, ln) in enumerate([(0.85, 250, 0.24), (1.22, 240, 0.25), (1.62, 235, 0.27)]): put(x, bark(160 + i, f0, ln), t0)
    save('S37_DogNear', fade(reverb(x, 0.5, 0.2, 35)[:n], 0.01, 0.2), 0.8)

def chain():
    n = int(1.1 * SR); x = np.zeros(n); r = np.random.default_rng(170)
    for _ in range(26):
        f = r.uniform(2200, 6800); m = int(0.06 * SR); tb = np.arange(m) / SR
        ping = (np.sin(2 * np.pi * f * tb) + 0.6 * np.sin(2 * np.pi * f * 1.47 * tb)) * np.exp(-tb * r.uniform(60, 140))
        put(x, ping, r.uniform(0, 0.8) ** 1.4, r.uniform(0.2, 1.0))
    save('S37_Chain', fade(hp(x, 800), 0.002, 0.1), 0.5)

def train():
    # a freight train far beyond the houses: a horn, then the long two-beat clatter passing by
    dur = 30.0; n = int(dur * SR); t = tt(dur)
    x = np.zeros(n)
    th = tt(2.6)
    horn = sum(a * np.sin(2 * np.pi * f * th * (1 + 0.002 * np.sin(2 * np.pi * 5 * th))) for f, a in ((311, 1.0), (370, 0.8), (622, 0.25), (740, 0.2)))
    horn *= np.clip(th / 0.15, 0, 1) * np.clip((2.6 - th) / 0.5, 0, 1)
    put(x, horn, 0.5, 0.35); put(x, horn[:int(1.2 * SR)] * np.clip((1.2 - tt(1.2)) / 0.3, 0, 1), 3.6, 0.3)
    swell = np.exp(-((t - 16.0) / 7.5) ** 2)
    rumble = lp(pink(n, 131), 140, 3) * swell * 1.2
    clack = np.zeros(n)
    k = 5.0
    while k < dur - 2:
        for dt in (0.0, 0.17, 0.62, 0.79):
            m = int(0.09 * SR); tb = np.arange(m) / SR
            c = (lp(white(m, int(k * 100 + dt * 100)), 900) + np.sin(2 * np.pi * 160 * tb)) * np.exp(-tb * 45)
            put(clack, c, k + dt, float(np.exp(-((k - 16.0) / 7.0) ** 2)))
        k += 1.24
    y = x + rumble + lp(clack, 700) * 0.9
    y = reverb(lp(y, 1100, 2), 2.2, 0.55, 40, tone=900)[:n]
    save('S37_Train', fade(y, 0.3, 2.5), 0.8)

def car_alarm():
    # the six-pattern car alarm of the 2000s; loops until somebody presses the fob
    seg = 1.5; pats = []
    def tone(f):
        ph = 2 * np.pi * np.cumsum(f) / SR
        s = np.sign(np.sin(ph)) * 0.6 + np.sin(ph) * 0.4
        return reson(s, 2900, 2.5) * 0.7 + s * 0.5
    ts = tt(seg)
    pats.append(tone(900 + 500 * np.abs(((ts * 2.7) % 1.0) * 2 - 1)))                    # slow wail
    pats.append(tone(700 + 900 * ((ts * 7.5) % 1.0)))                                     # yelp
    pats.append(tone(np.where(((ts * 3.3) % 1.0) < 0.5, 780.0, 1050.0)))                  # hi-lo
    pats.append(tone(1700 - 1100 * ((ts * 5.0) % 1.0)))                                   # falling "piu"
    pats.append(tone(1000 + 350 * np.sin(2 * np.pi * 9 * ts)))                            # warble
    pats.append(tone(np.full(len(ts), 880.0)) * (((ts * 4.6) % 1.0) < 0.55))              # beeps
    x = np.concatenate(pats)
    y = reverb(hp(x, 300), 0.9, 0.3, 50, tone=4500)[:len(x)]
    save('S37_CarAlarm', loopify(y, 0.05), 0.8, True)
    n = int(0.6 * SR); x = np.zeros(n)
    for t0 in (0.0, 0.16):
        tb = tt(0.07); put(x, tone(np.full(len(tb), 2100.0)) * np.clip(tb / 0.004, 0, 1) * np.clip((0.07 - tb) / 0.01, 0, 1), t0)
    save('S37_AlarmChirp', fade(reverb(x, 0.6, 0.3, 51, tone=5000)[:n + int(0.3 * SR)], 0.001, 0.2), 0.7)

def crows():
    def caw(seed, f0=560.0, length=0.36):
        n = int(length * SR); tb = np.arange(n) / SR
        f = f0 * (1 + 0.12 * np.sin(np.pi * tb / length)) * (1 - 0.18 * tb / length)
        s, _ = saw(f, n)
        src = s * (1 + 0.9 * np.sin(2 * np.pi * 68 * tb)) + white(n, seed) * 0.6
        y = reson(src, 1350, 5) + 0.9 * reson(src, 2300, 6) + 0.4 * reson(src, 3600, 7)
        return y * np.clip(tb / 0.02, 0, 1) * np.clip((length - tb) / 0.06, 0, 1)
    for k, pat in {1: [(0.0, 560, 0.36)], 2: [(0.0, 540, 0.34), (0.52, 560, 0.33), (1.02, 530, 0.38)], 3: [(0.0, 600, 0.3), (0.45, 590, 0.32)]}.items():
        n = int((pat[-1][0] + 1.5) * SR); x = np.zeros(n)
        for i, (t0, f0, ln) in enumerate(pat): put(x, caw(180 + k * 10 + i, f0, ln), t0)
        save('S37_CrowCaw%d' % k, fade(reverb(x, 1.1, 0.35, 60 + k, tone=3500)[:n], 0.002, 0.3), 0.75)
    n = int(1.6 * SR); x = np.zeros(n)
    for i in range(9):
        m = int(0.11 * SR); tb = np.arange(m) / SR
        put(x, bp(white(m, 190 + i), 300, 2200) * np.sin(np.pi * tb / 0.11) ** 2, 0.05 + i * (0.145 + 0.004 * i), 1.0 - i * 0.07)
    save('S37_CrowFlap', fade(x, 0.005, 0.2), 0.5)

def cat():
    for k, (f1, f2, f3, length) in enumerate(((520, 760, 480, 0.75), (600, 820, 560, 0.5)), 1):
        n = int(length * SR); tb = np.arange(n) / SR; u = tb / length
        f = np.where(u < 0.35, f1 + (f2 - f1) * u / 0.35, f2 + (f3 - f2) * (u - 0.35) / 0.65)
        s, _ = saw(f, n)
        F1 = 500 + 700 * np.sin(np.pi * u) ; y = np.zeros(n)
        # time-varying vowel: "m-i-a-o-u" as three cross-faded resonances
        y += reson(s, 2400, 7) * np.clip(1 - u * 2.2, 0, 1) + reson(s, 1150, 5) * np.sin(np.pi * u) ** 1.2 + reson(s, 620, 5) * np.clip(u * 2 - 1, 0, 1)
        y *= np.clip(tb / 0.04, 0, 1) * np.clip((length - tb) / 0.12, 0, 1)
        save('S37_CatMeow%d' % k, fade(reverb(y, 0.5, 0.2, 70 + k)[:n + int(0.2 * SR)], 0.002, 0.15), 0.6)
    n = int(0.9 * SR); tb = tt(0.9)
    hiss = bp(white(n, 75), 2500, 9000) * np.clip(tb / 0.03, 0, 1) * np.exp(-tb * 3.0)
    save('S37_CatHiss', fade(hiss, 0.002, 0.1), 0.45)

def transformer():
    n = int(6.0 * SR); t = tt(6.0)
    x = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((100, 1.0, 0), (200, 0.55, 0.7), (300, 0.42, 1.9), (400, 0.2, 0.3), (500, 0.12, 2.2), (600, 0.1, 1.0), (50, 0.25, 0.5)))
    x *= 1 + 0.05 * np.sin(2 * np.pi * 0.5 * t) + 0.03 * np.sin(2 * np.pi * 1.5 * t)
    x += reson(white(n, 201), 1200, 12) * 0.03 + bp(white(n, 202), 2000, 5000) * 0.01      # the steel case sings and crackles a little
    save('S37_Transformer', loopify(x, 0.5), 0.7, True)

def lamp():
    n = int(6.0 * SR); t = tt(6.0)
    buzz = np.abs(np.sin(2 * np.pi * 50 * t)) ** 3                                           # rectified mains through the choke
    x = hp(buzz, 150) * 0.6 + reson(buzz, 3100, 14) * 0.25 + reson(white(n, 211), 5200, 20) * 0.02
    save('S37_LampBuzz', loopify(x, 0.5), 0.5, True)
    m = int(0.25 * SR); tb = np.arange(m) / SR
    tick = reson(white(m, 212) * np.exp(-tb * 240), 3800, 8) + hp(np.abs(np.sin(2 * np.pi * 50 * tb)) ** 3, 150) * np.exp(-tb * 16) * 0.8
    save('S37_LampTick', fade(tick, 0.001, 0.05), 0.5)

def car_loop():
    # an old carburettor engine passing on a wet street (the 3D emitter rides on the car)
    n = int(4.0 * SR); t = tt(4.0)
    f = 46 * (1 + 0.015 * np.sin(2 * np.pi * 0.5 * t))
    ph = np.cumsum(f) / SR
    eng = sum(a * np.sin(2 * np.pi * k * ph + p) for k, a, p in ((1, 0.5, 0), (2, 1.0, 0.4), (3, 0.5, 1.1), (4, 0.55, 2.0), (6, 0.3, 0.3), (8, 0.18, 1.7)))
    eng *= 1 + 0.25 * np.sign(np.sin(2 * np.pi * 2 * ph))                                    # uneven idle of a tired engine
    tyre = bp(pink(n, 221), 900, 5200) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.75 * t))
    x = lp(eng, 900) * 0.6 + tyre * 0.55 + lp(white(n, 222), 200) * 0.2
    save('S37_CarLoop', loopify(x, 0.5), 0.7, True)

def door_slam():
    n = int(2.2 * SR); x = np.zeros(n)
    m = int(0.6 * SR); tb = np.arange(m) / SR
    s = np.sin(2 * np.pi * 62 * tb) * np.exp(-tb * 11) + lp(white(m, 231), 700) * np.exp(-tb * 24) + reson(white(m, 232) * np.exp(-tb * 60), 940, 14) * 0.4
    put(x, s, 0.05)
    y = reverb(x, 1.6, 0.5, 80, tone=1700)[:n]
    save('S37_DoorSlamFar', fade(y, 0.001, 0.4), 0.75)

def hood():
    # a hot engine cooling under the bonnet: sparse metal ticks, a breath of steam in the rain
    n = int(7.0 * SR); x = np.zeros(n); r = np.random.default_rng(241)
    t0 = 0.3
    while t0 < 6.7:
        f = r.uniform(2400, 5200); m = int(0.07 * SR); tb = np.arange(m) / SR
        put(x, (np.sin(2 * np.pi * f * tb) + 0.5 * np.sin(2 * np.pi * f * 1.6 * tb)) * np.exp(-tb * r.uniform(70, 130)), t0, r.uniform(0.3, 1.0))
        t0 += r.uniform(0.35, 1.3)
    x += bp(white(n, 242), 3000, 9000) * 0.012
    save('S37_HoodTick', loopify(x, 0.3), 0.4, True)

def window_creak():
    n = int(1.0 * SR); t = tt(1.0)
    rate = 30 + 70 * t
    pulses = (np.diff(np.floor(np.cumsum(rate) / SR), prepend=0) > 0).astype(float)
    x = (reson(pulses, 1100, 20) + 0.6 * reson(pulses, 1900, 25)) * np.sin(np.pi * t) ** 0.5
    m = int(0.2 * SR); tb = np.arange(m) / SR
    put(x, lp(white(m, 251), 1200) * np.exp(-tb * 30) + np.sin(2 * np.pi * 180 * tb) * np.exp(-tb * 25), 0.8, 2.0)
    save('S37_WindowOpen', fade(reverb(x, 0.9, 0.35, 90, tone=2500)[:n + int(0.4 * SR)], 0.005, 0.2), 0.6)

JOBS = [phone_buzz, tv_wall, sigh, bed_creak, cloth, wake_ring, clock_tick, fridge_hum, tap_drip, lighter, exhale, steps, music_window, radio_kitchen, football, quarrel,
        rain, dog, chain, train, car_alarm, crows, cat, transformer, lamp, car_loop, door_slam, hood, window_creak]
if __name__ == '__main__':
    only = set(sys.argv[1:])
    for j in JOBS:
        if only and j.__name__ not in only: continue
        j()
    rp = os.path.join(OUT, '_report.json')
    full = json.load(open(rp)) if os.path.exists(rp) else {}
    full.update(REPORT)
    json.dump(full, open(rp, 'w'), indent=1)
    for k, v in REPORT.items():
        print('%-18s %6.2fs ch=%d rms=%.3f%s' % (k, v['sec'], v['ch'], v['rms'], (' loop seam=%.4f' % v['seam']) if v['loop'] else ''))
    print('files', len(REPORT))
