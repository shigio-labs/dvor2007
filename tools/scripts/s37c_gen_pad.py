# Stage 37c: the cloth of the mouse pad (own, generated): dark blue weave, a worn lighter middle, a stitched edge.
import numpy as np
from PIL import Image, ImageFilter
N = 512
rng = np.random.default_rng(3773)
y, x = np.mgrid[0:N, 0:N].astype(np.float32)
weave = 0.5 + 0.25 * np.sin(x * 2 * np.pi / 4.0) * np.sin(y * 2 * np.pi / 4.0) + 0.12 * np.sin((x + y) * 2 * np.pi / 2.0)
noise = np.asarray(Image.fromarray((rng.random((N, N)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), dtype=np.float32) / 255.0
blot = np.asarray(Image.fromarray((rng.random((N // 16, N // 16)) * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), dtype=np.float32) / 255.0
u = (x / N - 0.5) * 2; v = (y / N - 0.5) * 2
wear = np.exp(-((u * 1.15) ** 2 + ((v + 0.1) * 1.5) ** 2) * 2.2)          # where the mouse and the wrist rub
base = np.array([0.028, 0.036, 0.07], dtype=np.float32)
col = base[None, None, :] * (0.72 + 0.4 * weave[..., None] + 0.25 * (noise[..., None] - 0.5) + 0.2 * (blot[..., None] - 0.5))
col = col * (1.0 + 0.3 * wear[..., None]) + np.array([0.02, 0.022, 0.02], dtype=np.float32)[None, None, :] * wear[..., None]
edge = np.minimum(np.minimum(x, N - 1 - x), np.minimum(y, N - 1 - y))
stitch = ((edge > 9) & (edge < 13) & (((x + y) // 7) % 2 == 0)).astype(np.float32)
col = col * (1 - 0.5 * stitch[..., None]) + np.array([0.02, 0.02, 0.025], dtype=np.float32)[None, None, :] * stitch[..., None]
img = np.clip(col ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
import os
os.makedirs('D:/dvor2007_work/gen/s37c_tex', exist_ok=True)
Image.fromarray(img).save('D:/dvor2007_work/gen/s37c_tex/T_S37C_MousePad.png')
print('pad ok')
