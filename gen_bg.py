import os
import numpy as np
from PIL import Image

W, H = 1170, 2532
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], dtype=np.float32)

# 세로 그라데이션 (CSS linear-gradient 178deg 근사)
stops = [(0.00, hexc('070c16')), (0.34, hexc('0b1424')), (0.52, hexc('0d182a')),
         (0.78, hexc('080e19')), (1.00, hexc('05080f'))]
t = (yy / (H - 1)).astype(np.float32)
img = np.zeros((H, W, 3), dtype=np.float32)
for i in range(len(stops) - 1):
    p0, c0 = stops[i]
    p1, c1 = stops[i + 1]
    m = (t >= p0) & (t <= p1)
    f = ((t - p0) / (p1 - p0))[..., None]
    img[m] = (c0 + (c1 - c0) * f[m])

def glow(cx, cy, rx, ry, color, strength):
    d = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    fall = np.clip(1 - d, 0, 1) ** 2.1
    return fall[..., None] * color * strength

glows = 0
glows = glows + glow(140, -130, 700, 760, hexc('6084c4'), 0.26)
glows = glows + glow(1120, 300, 620, 620, hexc('7868b4'), 0.20)
glows = glows + glow(585, 2700, 800, 640, hexc('3a60a0'), 0.16)
img = img + glows

# 아주 미세한 노이즈 (밴딩 방지용 디더)
rng = np.random.default_rng(20261204)
noise = rng.normal(0, 1.1, (H, W, 1)).astype(np.float32)
img = np.clip(img + noise, 0, 255)

HERE = os.path.dirname(os.path.abspath(__file__))
Image.fromarray(img.round().astype(np.uint8), 'RGB').save(os.path.join(HERE, 'bg.png'))

# 검증용 프로파일
g = np.asarray(Image.open(os.path.join(HERE, 'bg.png')).convert('L'), dtype=np.float32)
prof = g[:320].mean(axis=0)
d = np.abs(np.diff(prof))
print('max column step (top band):', round(float(d.max()), 3), 'at x =', int(d.argmax()))
print('row mean brightness at y=0,300,600,900,1200,2000,2500:',
      [round(float(g[y].mean()), 1) for y in (0, 300, 600, 900, 1200, 2000, 2500)])
