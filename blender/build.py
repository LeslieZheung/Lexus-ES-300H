"""完整組裝：車身＋內裝＋車庫，存成 .blend。用法：blender -b -P build.py -- 輸出.blend 快取資料夾"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
import details as D
import exterior as X
import garage as G
import interior as I
from core import empty

a = sys.argv[sys.argv.index('--') + 1:]
TX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tex').replace('\\', '/')
t0 = time.time()
D.materials()
root = empty('ES300h')
P = D.pivots(root)
R = X.build(root, a[1] if len(a) > 1 else None)
L = R['線']
D.panels(R, P)
D.shells(P, L)
D.side_trim(P)
D.under(P)
D.front(P)
D.rear(P)
D.mirrors_(P)
D.cowl(P)
D.fuel(P)
D.place_wheels(root, D.wheels(root))
I.build(P, L, TX)
G.build(TX)
G.lights()
G.cabin_lights()
import json
import numpy as np
seams = []
import surfaces as S


def runs(v, n):
    """輪拱開口裡的線段拿掉"""
    ok = np.ones(len(v), bool)
    for cx, r in ((S.FX, S.ARCH_F), (S.RX, S.ARCH_R)):
        ok &= ~((np.hypot(v[:, 0] - cx, v[:, 2] - S.WR) < r + .001) & (v[:, 1] > .6))
    for k in np.split(np.arange(len(v)), np.where(np.diff(ok.astype(int)))[0] + 1):
        if ok[k[0]] and len(k) > 1:
            yield v[k], n[k]


for v, n, w in [(a_, b_, w) for v, n, w in R['縫'] for a_, b_ in runs(v, n)]:
    for y in (1, -1):
        if len(v) > 1:
            q, m = v * [1, y, 1], n * [1, y, 1]
            c = v.mean(0)
            closed = np.linalg.norm(v[0] - v[-1]) < .002
            small = closed and np.ptp(v[:, 0]) < .3 and c[2] > .75 and c[1] > .85     # 門把外框跟著車門走
            seams.append(dict(ax=('左' if y > 0 else '右') + ('前門' if c[0] > -.1 else '後門') if small else '車身', w=w, p=q.round(5).tolist(), n=m.round(4).tolist()))
v, n, w = X.fold_line()
for s, y in (('左', 1), ('右', -1)):                              # 門板摺線的柔邊陰影，跟著前門走
    seams.append(dict(ax=s + '前門', w=w.round(5).tolist(), soft=.62, p=(v * [1, y, 1]).round(5).tolist(), n=(n * [1, y, 1]).round(4).tolist()))
json.dump(seams, open(os.path.splitext(os.path.abspath(a[0]))[0] + '_seam.json', 'w', encoding='utf-8'), ensure_ascii=False)
bpy.context.view_layer.update()
sc = bpy.context.scene
sc.unit_settings.system = 'METRIC'
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[0]), compress=True)
print('build %.1fs' % (time.time() - t0), len(bpy.data.objects), 'objects')
