# Stage 35: source files for the craft beer «НЯ!» - the label wrap and an original cute music loop.
#   gen/beer/T_BeerLabel_Nya.png     pastel pink wrap, bubble letters, a chibi raccoon (the furries' own brewery)
#   gen/kawaii/S_KawaiiLoop.wav      12.8 s seamless loop, 150 BPM, C major (I-V-vi-IV), music box + soft square lead + bouncy bass
#   gen/kawaii/S_KawaiiStart.wav     0.8 s sparkle run-up played once when the world flips
#   gen/kawaii/S_KawaiiEnd.wav       0.9 s deflating slide when it ends
import os, wave, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ label
OUT_B = r'D:\dvor2007_work\gen\beer'; os.makedirs(OUT_B, exist_ok=True)
W, H = 1024, 512
def font(size, name='impact.ttf'):
    for n in (name, 'arialbd.ttf', 'arial.ttf'):
        p = os.path.join(r'C:\Windows\Fonts', n)
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
def centered(d, cx, y, text, f, fill, stroke=0, sfill=None):
    b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    d.text((cx - (b[2] - b[0]) / 2 - b[0], y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
def heart(d, cx, cy, s, fill):
    d.ellipse((cx - s, cy - s * 0.9, cx, cy + s * 0.1), fill=fill); d.ellipse((cx, cy - s * 0.9, cx + s, cy + s * 0.1), fill=fill)
    d.polygon([(cx - s * 0.96, cy - s * 0.2), (cx + s * 0.96, cy - s * 0.2), (cx, cy + s)], fill=fill)
def raccoon(d, cx, cy, r):
    grey, dark, white, pink = (150, 150, 160), (52, 50, 60), (250, 250, 250), (255, 150, 190)
    for sx in (-1, 1):   # ears
        d.ellipse((cx + sx * r * 0.72 - r * 0.34, cy - r * 1.02, cx + sx * r * 0.72 + r * 0.34, cy - r * 0.36), fill=dark)
        d.ellipse((cx + sx * r * 0.72 - r * 0.17, cy - r * 0.86, cx + sx * r * 0.72 + r * 0.17, cy - r * 0.50), fill=pink)
    d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=grey)
    d.ellipse((cx - r * 0.55, cy - r * 0.05, cx + r * 0.55, cy + r * 0.72), fill=white)                 # muzzle
    for sx in (-1, 1):                                                                                   # mask + eyes
        d.ellipse((cx + sx * r * 0.42 - r * 0.36, cy - r * 0.42, cx + sx * r * 0.42 + r * 0.36, cy + r * 0.12), fill=dark)
        d.ellipse((cx + sx * r * 0.40 - r * 0.13, cy - r * 0.28, cx + sx * r * 0.40 + r * 0.13, cy - r * 0.02), fill=white)
        d.ellipse((cx + sx * r * 0.40 - r * 0.06, cy - r * 0.22, cx + sx * r * 0.40 + r * 0.06, cy - r * 0.10), fill=dark)
        d.ellipse((cx + sx * r * 0.70 - r * 0.14, cy + r * 0.20, cx + sx * r * 0.70 + r * 0.14, cy + r * 0.40), fill=pink)   # cheeks
    d.ellipse((cx - r * 0.10, cy + r * 0.12, cx + r * 0.10, cy + r * 0.28), fill=dark)                  # nose
    d.arc((cx - r * 0.2, cy + r * 0.22, cx, cy + r * 0.46), 0, 180, fill=dark, width=3)
    d.arc((cx, cy + r * 0.22, cx + r * 0.2, cy + r * 0.46), 0, 180, fill=dark, width=3)
def nya():
    im = Image.new('RGB', (W, H), (236, 120, 170)); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(7)
    for _ in range(140):   # glitter in the "glass"
        x, y, s = int(rng.integers(0, W)), int(rng.integers(0, H)), int(rng.integers(2, 5))
        d.ellipse((x - s, y - s, x + s, y + s), fill=(255, 205, 228))
    for k in range(2):
        x0 = k * 512 + 26; x1 = x0 + 460; cx = (x0 + x1) / 2
        d.rounded_rectangle((x0, 104, x1, 414), 44, fill=(255, 246, 250), outline=(255, 92, 158), width=8)
        for hx, hy, hs in ((x0 + 46, 150, 16), (x1 - 46, 150, 16), (x0 + 50, 372, 13), (x1 - 50, 372, 13)):
            heart(d, hx, hy, hs, (255, 110, 170))
        raccoon(d, x0 + 118, 246, 62)
        centered(d, cx + 78, 132, 'НЯ!', font(150), (255, 70, 150), 8, (255, 255, 255))
        centered(d, cx + 70, 294, 'клубничный', font(36, 'arialbd.ttf'), (230, 60, 130))
        centered(d, cx + 70, 334, 'крафтовый эль', font(31, 'arialbd.ttf'), (230, 60, 130))
        centered(d, cx, 380, 'сварено с любовью  ·  «Гармония-Фарм»', font(21, 'arial.ttf'), (190, 110, 150))
    im.save(os.path.join(OUT_B, 'T_BeerLabel_Nya.png'))

# ------------------------------------------------------------------ music
OUT_S = r'D:\dvor2007_work\gen\kawaii'; os.makedirs(OUT_S, exist_ok=True)
SR = 44100
def hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
def save(name, st):
    st = st / max(1e-9, np.abs(st).max()) * 0.72
    pcm = (np.clip(st, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT_S, name), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
def env(n, a, d, s, r):
    t = np.arange(n) / SR; total = n / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / d))
    return e * np.clip((total - t) / r, 0, 1)
def box(f, dur):    # music box: sine with a bright partial, fast decay
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 18)) * np.exp(-t * 7.5) * np.clip(t / 0.003, 0, 1)
def lead(f, dur):   # soft square with a little vibrato
    n = int(dur * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * f * t + 0.12 * np.sin(2 * np.pi * 6.0 * t) * np.clip(t / 0.12, 0, 1)
    w = sum(np.sin(k * ph) / k for k in (1, 3, 5, 7))
    return w * env(n, 0.006, 0.09, 0.55, 0.04)
def tri(f, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    w = sum(((-1) ** i) * np.sin((2 * i + 1) * 2 * np.pi * f * t) / (2 * i + 1) ** 2 for i in range(5))
    return w * env(n, 0.004, 0.12, 0.6, 0.03)
def kick():
    n = int(0.16 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (48 * t + 60 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 20)
def noise(dur, decay, hp, seed):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.random.default_rng(seed).standard_normal(n)
    if hp: x = np.diff(x, prepend=0.0)
    return x * np.exp(-t * decay)
def add(buf, x, at, gain, pan=0.0):
    i = int(at * SR) % buf.shape[0]
    idx = (i + np.arange(len(x))) % buf.shape[0]      # wrap the tails: seamless loop
    np.add.at(buf[:, 0], idx, x * gain * (1 - max(0, pan)))
    np.add.at(buf[:, 1], idx, x * gain * (1 + min(0, pan)))
def loop():
    beat = 60.0 / 150.0; e8 = beat / 2
    bars = 8; n = int(round(bars * 4 * beat * SR)); buf = np.zeros((n, 2))
    mel = [[76, 79, 84, 79, 76, 79, 84, None], [74, 79, 83, 79, 74, 79, 83, None], [72, 76, 81, 76, 84, 81, 76, None], [81, 77, 84, 81, 79, 77, 76, 74],
           [76, 76, 79, None, 84, None, 79, 76], [74, 74, 79, None, 83, None, 79, 74], [77, 81, 84, 81, 77, 81, 84, 88], [86, 83, 79, 83, 86, None, 79, None]]
    roots = [48, 43, 45, 41, 48, 43, 41, 43]
    chords = [[60, 64, 67], [59, 62, 67], [57, 60, 64], [57, 60, 65], [60, 64, 67], [59, 62, 67], [57, 60, 65], [59, 62, 67]]
    rng = np.random.default_rng(3)
    for b in range(bars):
        t0 = b * 4 * beat
        for i, m in enumerate(mel[b]):
            if m is None: continue
            add(buf, lead(hz(m), e8 * 0.92), t0 + i * e8, 0.20, -0.15)
            if i % 2 == 0: add(buf, box(hz(m + 12), 0.5), t0 + i * e8, 0.26, 0.25)
        for i in range(8):   # bouncy bass: root / octave
            add(buf, tri(hz(roots[b] + (12 if i % 2 else 0)), e8 * 0.8), t0 + i * e8, 0.42 if i % 2 == 0 else 0.26)
        for i in range(4):   # chord plucks on the off-beats
            for m in chords[b]: add(buf, box(hz(m + 12), 0.3), t0 + i * beat + e8, 0.07, 0.0)
        for i in (0, 2): add(buf, kick(), t0 + i * beat, 0.55)
        for i in (1, 3): add(buf, noise(0.11, 34, False, 11 + i), t0 + i * beat, 0.11)
        for i in range(8): add(buf, noise(0.03, 150, True, 40 + i), t0 + i * e8, 0.05 if i % 2 else 0.03, 0.3)
        for _ in range(3):   # sparkles
            add(buf, box(hz(int(rng.choice([96, 98, 100, 103, 105, 108]))), 0.35), t0 + int(rng.integers(0, 16)) * e8 / 2, 0.06, float(rng.uniform(-0.6, 0.6)))
    save('S_KawaiiLoop.wav', buf)
    return n / SR
def start():
    n = int(0.85 * SR); buf = np.zeros((n, 2))
    for i, m in enumerate([84, 88, 91, 96, 100, 103, 108]):
        x = box(hz(m), 0.5); idx = int(i * 0.055 * SR); L = min(len(x), n - idx)
        buf[idx:idx + L, 0] += x[:L] * 0.5 * (1 - i / 9.0); buf[idx:idx + L, 1] += x[:L] * 0.5 * (0.4 + i / 9.0)
    sh = noise(0.6, 6, True, 5) * 0.05; buf[:len(sh), 0] += sh; buf[:len(sh), 1] += sh
    save('S_KawaiiStart.wav', buf)
def end():
    n = int(0.9 * SR); t = np.arange(n) / SR
    f = 880 * np.exp(-t * 3.2) + 70          # a toy slide whistle running out of air
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.exp(-t * 2.2) * np.clip(t / 0.01, 0, 1)
    save('S_KawaiiEnd.wav', np.stack([x, x], 1))

nya(); secs = loop(); start(); end()
print('kawaii assets', os.listdir(OUT_S), 'loop_seconds', round(secs, 3))
