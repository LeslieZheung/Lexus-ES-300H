"""自製貼圖：打洞皮革、弦影雷雕飾板、中控與儀表畫面、木紋、地坪。"""
import math, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
O = sys.argv[1]; os.makedirs(O, exist_ok=True)
F = lambda s, b=0: ImageFont.truetype('C:/Windows/Fonts/' + ('msjhbd.ttc' if b else 'msjh.ttc'), s)
E = lambda s: ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', s)
# 打洞皮革（可接續）
n = 256; k = 8
im = Image.new('L', (n * 4, n * 4), 255); d = ImageDraw.Draw(im); s = n * 4 / k
for i in range(k + 1):
    for j in range(-1, k + 1):
        for o in (0, .5):
            x, y = (j + o) * s, (i + o) * s
            d.ellipse([x - s * .13, y - s * .13, x + s * .13, y + s * .13], fill=96)
a = np.asarray(im.resize((n, n), Image.LANCZOS)) / 255.
rng = np.random.default_rng(3)
Image.fromarray((np.clip(a[..., None] * np.array([.905, .898, .872]) , 0, 1) * 255).astype('u1')).save(O + '/perf.png')
# 弦影雷雕：細斜線，疏密漸變
y, x = np.mgrid[0:512, 0:512] / 512.
l = .5 + .5 * np.sin(2 * np.pi * (y * 22 + x * 4))
l2 = .5 + .5 * np.sin(2 * np.pi * (y * 22 - x * 3 + .3 * np.sin(2 * np.pi * x)))
v = .52 + .34 * np.where(l > .55, 1, 0) * (.65 + .35 * l2)
v = np.asarray(Image.fromarray((v * 255).astype('u1')).filter(ImageFilter.GaussianBlur(.8))) / 255.
Image.fromarray((np.stack([v * .97, v * .98, v], -1) * 255).astype('u1')).save(O + '/laser.png')

# 門板雷雕：奶油白皮面上的平行細溝，幾個方向交疊（照實車門板）。範圍 1.15 m × 0.23 m
w, h = 2048, 410
y, x = np.mgrid[0:h, 0:w].astype('f4'); X, Y = x / w * 1.15, y / h * .23
def groove(th, p):
    q = (Y * np.cos(th) - X * np.sin(th)) / p; q = q - np.floor(q)
    return np.where(q < .5, q * 2, 1) * np.clip((1 - q) * 9, 0, 1)      # 斜面＋陡邊，像壓紋
A, B_, C_ = groove(-.10, .0092), groove(.34, .0092), groove(-.52, .0092)
m1 = Y > .23 * .06 + (X - .50) * .62; m2 = (X > .72) & (Y < .23 * 1.0 - (X - .72) * .75)
g = np.where(m2, C_, np.where(m1, A, B_))
v = .800 + .125 * g
v = np.asarray(Image.fromarray((v * 255).astype('u1')).filter(ImageFilter.GaussianBlur(1.0))) / 255.
Image.fromarray((np.stack([v, v * .992, v * .962], -1) * 255).astype('u1')).save(O + '/door.png')
# 鞍座側邊的細格紋、排檔撥片的網紋
n = 256; y, x = np.mgrid[0:n, 0:n]
v = np.where(((x // 16) + (y // 16)) % 2 == 0, 78, 34) + 18 * (((x % 16) < 3) | ((y % 16) < 3))
Image.fromarray(np.stack([v, v, v + 3], -1).astype('u1')).save(O + '/weave.png')

def glow(im, xy, r, col, w):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(lay)
    q.arc([xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r], 150, 390, fill=col + (255,), width=w)
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(9))); im.alpha_composite(lay)
# 14 吋中控：深色地圖，左側功能列、下方空調列
w, h = 1600, 1000
im = Image.new('RGBA', (w, h), (9, 14, 26, 255)); d = ImageDraw.Draw(im); r = np.random.default_rng(21)
for k in range(46):
    p = np.array([r.uniform(-100, w + 100), r.uniform(-60, 860)]); a = r.uniform(0, 6.28); L = [tuple(p)]
    for _ in range(26):
        a += r.normal() * .28; p = p + 44 * np.array([np.cos(a), np.sin(a)]); L.append(tuple(p))
    big = k % 9 == 0
    d.line(L, fill=(76, 124, 196) if big else (36, 62, 104), width=9 if big else 4, joint='curve')
for k in range(9):
    x, y = r.uniform(200, w), r.uniform(60, 800); q = [(x + r.uniform(30, 75) * np.cos(t), y + r.uniform(20, 50) * np.sin(t)) for t in np.linspace(0, 6.28, 9)[:-1]]
    d.polygon(q, fill=(20, 58, 92) if k % 2 else (18, 46, 44))
rt = [(850, 860), (842, 700), (880, 590), (870, 470), (960, 360), (1010, 220), (1120, 120), (1180, -10)]
d.line(rt, fill=(120, 190, 255), width=16, joint='curve'); d.polygon([(850, 640), (822, 712), (850, 694), (878, 712)], fill=(255, 255, 255))
d.rectangle([0, 0, 96, h], fill=(6, 8, 13))
for i, t in enumerate(('⌂', '➤', '♪', '☎', '⚙')):
    d.text((48, 130 + i * 140), t, font=ImageFont.truetype('C:/Windows/Fonts/seguisym.ttf', 50), fill=(222, 228, 238) if i != 1 else (110, 180, 255), anchor='mm')
d.rounded_rectangle([1190, 90, 1560, 330], 20, fill=(20, 26, 38), outline=(58, 70, 92), width=2)
d.text((1220, 112), '回家', font=F(50, 1), fill=(240, 244, 250)); d.text((1220, 184), '18 分　12.4 公里', font=F(36), fill=(160, 188, 226)); d.text((1220, 250), '油電 25.4 km/L', font=F(34), fill=(130, 214, 170))
d.text((w - 46, 40), '10:50', font=E(44), fill=(236, 240, 248), anchor='rm')
d.rectangle([0, 868, w, h], fill=(5, 7, 11))
for x, t in ((190, '22.5'), (520, 'AUTO'), (1440, '25.0')): d.text((x, 934), t, font=E(56), fill=(228, 233, 242), anchor='mm')
for i in range(7): d.rectangle([820 + i * 26, 952 - i * 6, 834 + i * 26, 958], fill=(120, 176, 240) if i < 3 else (62, 72, 90))
for x in (330, 1290): d.rounded_rectangle([x - 26, 908, x + 26, 960], 8, outline=(110, 180, 255), width=5)
d.text((1110, 934), 'A/C', font=E(44), fill=(110, 180, 255), anchor='mm')
im.convert('RGB').save(O + '/screen.png')
# 12.3 吋儀表：深藍底、中央大圓環
w, h = 1600, 500
t = np.hypot((np.arange(w)[None] - w / 2) / 620, (np.arange(h)[:, None] - 270) / 300)[..., None]
im = Image.fromarray((np.array([22, 48, 98]) * np.clip(1 - t, 0, 1) + np.array([4, 7, 16])).clip(0, 255).astype('u1')).convert('RGBA'); d = ImageDraw.Draw(im)
glow(im, (w / 2, 268), 196, (120, 160, 220), 6); d = ImageDraw.Draw(im)
d.line([(w / 2, 60), (w / 2, 92)], fill=(226, 234, 246), width=6)
d.text((w / 2 + 20, 250), '0', font=E(150), fill=(248, 250, 253), anchor='mm'); d.text((w / 2 + 20, 344), 'km/h', font=E(36), fill=(176, 190, 214), anchor='mm')
d.rounded_rectangle([w / 2 - 128, 216, w / 2 - 68, 284], 8, outline=(236, 240, 247), width=5); d.text((w / 2 - 98, 250), 'P', font=E(48), fill=(236, 240, 247), anchor='mm')
d.text((350, 66), '32°C', font=E(40), fill=(206, 216, 232), anchor='mm'); d.text((1260, 66), '10:50', font=E(44), fill=(236, 240, 248), anchor='mm')
for i, (p, q) in enumerate((('駕駛訊息', ''), ('啟動後行駛距離', '15.6 km'), ('平均油耗', '25.4 km/L'))):
    d.text((330, 150 + i * 92), p, font=F(28), fill=(150, 168, 200), anchor='mm'); d.text((330, 188 + i * 92), q, font=E(36), fill=(238, 242, 250), anchor='mm')
d.text((w / 2 - 206, 330), 'ECO', font=E(30), fill=(120, 220, 170), anchor='mm'); d.text((w / 2 + 208, 330), 'PWR', font=E(30), fill=(170, 184, 206), anchor='mm')
d.polygon([(1190, 380), (1225, 190), (1275, 190), (1310, 380)], fill=(26, 40, 66)); d.rounded_rectangle([1216, 250, 1284, 330], 16, fill=(196, 206, 222)); d.rectangle([1222, 300, 1278, 312], fill=(220, 40, 40))
d.text((1250, 440), '805 km', font=E(38), fill=(220, 228, 240), anchor='mm'); d.text((w / 2, 446), 'READY', font=E(32), fill=(120, 220, 170), anchor='mm')
im.convert('RGB').save(O + '/cluster.png')
# 深胡桃木（直紋帶山形紋，1.2 m × 2.4 m，可接續）
r = np.random.default_rng(11)
def noise(h, w, sy, sx, sd=None):
    q = np.random.default_rng(sd) if sd is not None else r
    a = q.normal(size=(h, w)).astype('f4'); f = np.fft.rfft2(a)
    fy = np.fft.fftfreq(h)[:, None] * h; fx = np.fft.rfftfreq(w)[None] * w
    f *= np.exp(-(fy / sy) ** 2 - (fx / sx) ** 2); a = np.fft.irfft2(f, s=(h, w)); a -= a.mean(); return a / a.std()
hh, ww = 2048, 1024
yy, xx = np.mgrid[0:hh, 0:ww].astype('f4'); yy /= hh; xx /= ww
wx = xx + .010 * noise(hh, ww, 3, 5) + .0035 * noise(hh, ww, 9, 14)
np_, tone, ring = 5, np.zeros_like(xx), np.zeros_like(xx)
pid = np.floor(xx * np_).astype(int)
for k in range(np_):
    m = pid == k
    dx = wx - (k + .5 + r.uniform(-.18, .18)) / np_
    ph = r.uniform(0, 6.28)
    hgt = dx * dx * r.uniform(330, 620) + r.uniform(1.1, 2.0) * np.cos(2 * np.pi * yy + ph) + .35 * np.cos(4 * np.pi * yy + 2 * ph) + abs(dx) * 34
    ring[m] = hgt[m]; tone[m] = r.uniform(-1, 1)
ring = ring + .22 * noise(hh, ww, 5, 24)
g = .5 + .5 * np.sin(2 * np.pi * ring * .85)
g = g ** 1.7
fib = noise(hh, ww, 14, 330); fib2 = noise(hh, ww, 5, 130); pore = np.clip(noise(hh, ww, 26, 420) - 1.35, 0, 2)
cloud = noise(hh, ww, 2.5, 4)
t = .50 + .20 * (g - .4) + .060 * fib + .075 * fib2 + .055 * tone + .065 * cloud - .17 * pore
t = np.clip(t, 0, 1)[..., None]
c0, c1, c2 = np.array([48, 30, 21]), np.array([99, 67, 47]), np.array([146, 105, 76])
c = np.where(t < .5, c0 + (c1 - c0) * t * 2, c1 + (c2 - c1) * (t - .5) * 2)
Image.fromarray(np.clip(c, 0, 255).astype('u1')).save(O + '/wood.png')
# 鏝光水泥地坪（6.4 m 見方，可接續）
n = 2048
sm = lambda a, b, s: noise(n, n, a, b, s)
def orient(th, la, lb, s):
    a = np.random.default_rng(s).normal(size=(n, n)).astype('f4'); f = np.fft.rfft2(a)
    fy = np.fft.fftfreq(n)[:, None] * n; fx = np.fft.rfftfreq(n)[None] * n
    p, q = fx * np.cos(th) + fy * np.sin(th), -fx * np.sin(th) + fy * np.cos(th)
    f *= np.exp(-(p / la) ** 2 - (q / lb) ** 2); a = np.fft.irfft2(f, s=(n, n)); return a / a.std()
K = 7; ws = [np.exp(2.6 * sm(5, 5, 40 + k)) for k in range(K)]; W = sum(ws)
trowel = sum(w * orient(.3 + k * np.pi / K, 7, 46, 60 + k) for k, w in enumerate(ws)) / W
fine = sum(w * orient(.3 + k * np.pi / K, 30, 170, 80 + k) for k, w in enumerate(ws)) / W
cl = .62 * sm(5, 5, 24) + .50 * sm(13, 13, 25) + .62 * trowel + .38 * fine + .24 * sm(70, 70, 26) + .20 * sm(300, 300, 27)
edge = np.clip(1 - np.abs(trowel) * 9, 0, 1) * np.clip(sm(8, 8, 28) - .55, 0, 1.2)
v = 151 + 6.6 * cl - 9 * edge + 1.8 * sm(900, 900, 29)
warm = .8 * sm(4, 4, 30)
Image.fromarray(np.stack([v + 1.8 + warm, v - 1.2, v - 9.5 - warm], -1).clip(0, 255).astype('u1')).save(O + '/floor.png')
print(os.listdir(O))
