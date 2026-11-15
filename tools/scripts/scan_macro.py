# Scan trial: a soft tileable cloud picture (512 px, grey) that the scan material lays over big surfaces at a scale of
# several metres, so a 2 m scan repeated across a yard does not read as a grid. Own work, made from random numbers.
#   python -I D:\dvor2007_work\scripts\scan_macro.py
import os
import numpy as np
import cv2

OUT = r'D:\dvor2007_work\megascans\ready\Macro'
N = 512
rng = np.random.default_rng(20261115)
white = rng.standard_normal((N, N))
fy = np.fft.fftfreq(N)[:, None] * N
fx = np.fft.fftfreq(N)[None, :] * N
f = np.sqrt(fx * fx + fy * fy)
f[0, 0] = 1.0
flt = 1.0 / np.power(f, 1.7)          # big blotches dominate, small ones fade
flt[f > 48] = 0.0                     # nothing finer than about 10 px: the picture is sampled without mip maps
flt[0, 0] = 0.0
img = np.real(np.fft.ifft2(np.fft.fft2(white) * flt))   # periodic by construction, so it tiles
img = (img - img.mean()) / img.std()
img = np.clip(0.5 + img * 0.19, 0.0, 1.0)
os.makedirs(OUT, exist_ok=True)
cv2.imwrite(os.path.join(OUT, 'T_Scan_Macro.png'), (img * 255.0 + 0.5).astype(np.uint8))
print('macro ok mean=%.3f min=%.3f max=%.3f' % (img.mean(), img.min(), img.max()))
