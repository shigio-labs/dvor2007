# Stage 37b: helpers for turning downloaded recordings into game sounds (decode through ffmpeg, slice, clean, save).
import os
import subprocess
import wave

import numpy as np
from scipy import signal

SR = 44100
DL = 'D:/dvor2007_work/gen/s37b_audio/dl'
OUT = 'D:/dvor2007_work/gen/s37b_audio/out'
REPORT = {}


def decode(rel, sr=SR, stereo=False):
    path = rel if os.path.isabs(rel) or ':' in rel else DL + '/' + rel
    ch = 2 if stereo else 1
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    return x.reshape(-1, 2) if stereo else x


def sos(kind, f, order=2):
    return signal.butter(order, np.asarray(f) / (SR / 2), btype=kind, output='sos')


def lp(x, f, order=2):
    return signal.sosfilt(sos('low', f, order), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(sos('high', f, order), x, axis=0)


def bp(x, f1, f2, order=2):
    return signal.sosfilt(sos('band', [f1, f2], order), x, axis=0)


def envelope(x, f=40.0):
    return signal.sosfiltfilt(sos('low', f, 2), np.abs(x))


def fade(x, a=0.004, r=0.05):
    x = x.copy()
    na, nr = min(int(a * SR), len(x) // 2), min(int(r * SR), len(x) // 2)
    if na > 0:
        k = np.linspace(0, 1, na)
        x[:na] = (x[:na].T * k).T
    if nr > 0:
        k = np.linspace(1, 0, nr) ** 1.5
        x[-nr:] = (x[-nr:].T * k).T
    return x


def cut(x, t0, t1):
    return x[int(t0 * SR):int(t1 * SR)].copy()


def norm(x, peak=0.85):
    m = np.abs(x).max()
    return x if m < 1e-9 else x / m * peak


def loopify(x, xf=0.25):
    """Seamless loop: the tail is cross-faded into the head (equal power)."""
    n = int(xf * SR)
    if len(x) < 3 * n:
        return x
    head, tail = x[:n], x[-n:]
    k = np.linspace(0, 1, n)
    if x.ndim > 1:
        k = k[:, None]
    mix = head * np.sqrt(k) + tail * np.sqrt(1 - k)
    return np.concatenate([mix, x[n:-n]], axis=0)


def delay(x, sec, gain, tone=None):
    n = int(sec * SR)
    y = np.zeros(len(x) + n)
    y[n:] = x * gain
    if tone:
        y = lp(y, tone)
    return y


def echo(x, taps, tail=0.0):
    """Dry signal plus delayed, darker copies: [(sec, gain, lowpass Hz), ...]."""
    n = len(x) + int(tail * SR) + int(max(t[0] for t in taps) * SR)
    out = np.zeros(n)
    out[:len(x)] += x
    for sec, gain, tone in taps:
        d = delay(x, sec, gain, tone)
        out[:min(n, len(d))] += d[:min(n, len(d))]
    return out


def reverb(x, t60=0.8, wet=0.3, seed=1, pre=0.012, tone=3500.0):
    n = int(t60 * SR)
    ir = np.random.default_rng(seed).standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir = lp(ir, tone)
    ir = np.concatenate([np.zeros(int(pre * SR)), ir])
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    y = signal.fftconvolve(x, ir)[:len(x) + n]
    out = np.zeros(len(y))
    out[:len(x)] += x
    return out + y * wet


def gate(x, floor_db=-46.0, f=30.0):
    """Soft downward expander: what is under the floor is pushed further down (hides the room hiss between hits)."""
    e = envelope(x, f)
    ref = np.percentile(e, 99.5) + 1e-9
    lvl = 20 * np.log10(e / ref + 1e-9)
    g = np.clip((lvl - floor_db) / 12.0 + 1.0, 0.0, 1.0)
    return x * g


def onsets(x, rel=0.22, min_gap=0.3, f=35.0):
    """Starts of separate hits: peaks of the envelope above rel * loud level, at least min_gap apart."""
    e = envelope(x, f)
    ref = np.percentile(e, 99.7)
    peaks, _ = signal.find_peaks(e, height=ref * rel, distance=int(min_gap * SR))
    starts = []
    for p in peaks:
        thr = e[p] * 0.07
        i = p
        lim = max(0, p - int(0.12 * SR))
        while i > lim and e[i] > thr:
            i -= 1
        starts.append(i)
    return np.array(starts), e[peaks]


def save(name, x, peak=0.85, loop=False, src=None):
    os.makedirs(OUT, exist_ok=True)
    x = norm(np.asarray(x, dtype=np.float64), peak)
    ch = 1 if x.ndim == 1 else x.shape[1]
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    mono = x if x.ndim == 1 else x.mean(axis=1)
    REPORT[name] = {'sec': round(len(mono) / SR, 2), 'ch': ch, 'peak': round(float(np.abs(mono).max()), 3),
                    'rms': round(float(np.sqrt(np.mean(mono ** 2))), 3), 'loop': loop, 'src': src}
