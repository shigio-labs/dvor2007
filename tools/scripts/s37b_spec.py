# Stage 37b: "listen" to recordings by picture. For every audio file: decode with ffmpeg (mono 22.05 kHz), draw a
# spectrogram 0..FMAX Hz (log magnitude) with second ticks, print duration / peak / RMS / spectral centroid.
# Usage: python -I s37b_spec.py out.png [-f fmax] [-w width] file file ...
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

SR = 22050


def decode(path, sr=SR):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def spec(x, n=1024, hop=256):
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    w = np.hanning(n).astype(np.float32)
    frames = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(frames)[:, None]
    return np.abs(np.fft.rfft(x[idx] * w, axis=1)).T  # [bins, frames]


def main():
    args = sys.argv[1:]
    out = args.pop(0)
    fmax, width = 8000.0, 1500
    while args and args[0] in ('-f', '-w'):
        k = args.pop(0)
        v = args.pop(0)
        if k == '-f':
            fmax = float(v)
        else:
            width = int(v)
    h = 200
    rows = []
    for path in args:
        try:
            x = decode(path)
        except Exception as e:
            print('%s: decode failed %s' % (path, e))
            continue
        dur = len(x) / SR
        s = spec(x)
        bins = int(s.shape[0] * fmax / (SR / 2))
        s = s[:bins]
        db = 20 * np.log10(s + 1e-6)
        top = db.max()
        db = np.clip((db - (top - 70)) / 70, 0, 1)
        img = Image.fromarray((db[::-1] * 255).astype(np.uint8)).resize((width, h), Image.BILINEAR).convert('RGB')
        d = ImageDraw.Draw(img)
        step = 1 if dur <= 30 else (5 if dur <= 120 else 20)
        t = 0
        while t < dur:
            px = int(t / dur * width)
            d.line([(px, h - 8), (px, h)], fill=(255, 80, 80))
            if step > 1 or int(t) % 2 == 0:
                d.text((px + 2, h - 20), '%d' % t, fill=(255, 160, 160))
            t += step
        for f in range(1000, int(fmax), 1000):
            py = h - int(f / fmax * h)
            d.line([(0, py), (6, py)], fill=(120, 200, 255))
            d.text((8, py - 6), '%dk' % (f // 1000), fill=(120, 200, 255))
        mag = spec(x)
        freqs = np.linspace(0, SR / 2, mag.shape[0])
        cen = float((mag.sum(axis=1) * freqs).sum() / max(mag.sum(), 1e-9))
        name = path.replace('\\', '/').split('/')[-1]
        label = '%s  %.2fs  peak %.2f  rms %.3f  centroid %.0f Hz' % (name, dur, float(np.abs(x).max()), float(np.sqrt((x * x).mean())), cen)
        print(label)
        d.rectangle([0, 0, width, 14], fill=(0, 0, 0))
        d.text((4, 1), label, fill=(255, 255, 255))
        rows.append(img)
    if rows:
        sheet = Image.new('RGB', (width, (h + 4) * len(rows)), (40, 40, 40))
        for i, im in enumerate(rows):
            sheet.paste(im, (0, i * (h + 4)))
        sheet.save(out)
        print('saved', out)


main()
