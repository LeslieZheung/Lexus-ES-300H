"""把貼圖與地坪光影圖壓成網頁用的小檔。用法：python prep.py 資料夾(含 floor.npy)"""
import os
import sys

import numpy as np
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
T, A, D = os.path.join(H, '..', 'tex'), os.path.join(H, 'assets'), sys.argv[1]
os.makedirs(A, exist_ok=True)


def gray(n, out, size, q=86):
    """皮革類貼圖轉成亮度比例，網頁才能換內裝色"""
    a = np.asarray(Image.open(f'{T}/{n}').convert('RGB'), 'f') / 255
    a = a / np.percentile(a.reshape(-1, 3), 90, axis=0)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')).resize(size, Image.LANCZOS).save(f'{A}/{out}.webp', quality=q, method=6)


gray('perf.png', 'perf', (128, 128), 92)
gray('door.png', 'door', (1536, 308))
gray('weave.png', 'weave', (128, 128), 90)
gray('laser.png', 'laser', (256, 256))
for n, s, q in (('wood', (768, 1536), 80), ('floor', (1280, 1280), 72), ('screen', (1280, 800), 88), ('cluster', (1200, 376), 88)):
    Image.open(f'{T}/{n}.png').convert('RGB').resize(s, Image.LANCZOS).save(f'{A}/{n}.webp', quality=q, method=6)
f = np.load(f'{D}/floor.npy')
f = np.sqrt(np.clip(f / 2.0, 0, 1))
im = np.zeros((*f.shape[:2], 3), 'u1')
im[..., 0], im[..., 1] = f[..., 0] * 255 + .5, f[..., 1] * 255 + .5
Image.fromarray(im[::-1]).save(f'{A}/floorlit.webp', quality=95, method=6)
print({n: os.path.getsize(f'{A}/{n}') // 1024 for n in sorted(os.listdir(A))})
