"""把整個場景合併、烘焙光影、輸出成網頁用的二進位檔。
用法：blender -b --factory-startup ES300h.blend -P bake.py -- 輸出資料夾 取樣數
每個頂點存 8 個位元組的光：lit0=(嵌燈 R,G,B,線燈)、lit1=(車室燈,開門後嵌燈,開門後線燈,保留)，都是開根號後的值。"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

a = sys.argv[sys.argv.index('--') + 1:]
OUT, SP = a[0], int(a[1])
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
sc = bpy.context.scene
AX = ('左前門', '右前門', '左後門', '右後門', '尾蓋', '天窗', '左前輪', '右前輪', '左後輪', '右後輪', '方向盤')
SCALE = 2.0   # 光量上限（存檔時除以它再開根號）


def axis(o):
    p = o.parent
    while p:
        if p.name in AX:
            return p.name
        p = p.parent
    return '車庫' if o.users_collection[0].name == '車庫' else '車身'


def principled(m):
    for n in m.node_tree.nodes if m.use_nodes else ():
        if n.type == 'BSDF_PRINCIPLED':
            return n


# ---------- 1. 依（轉軸, 材質）合併，頂點依位置＋法線＋貼圖座標去重 ----------
G = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or not len(o.data.polygons):
        continue
    me = o.data
    me.calc_loop_triangles()
    n = len(me.loops)
    vi, co, nr = np.empty(n, 'i'), np.empty(len(me.vertices) * 3, 'f'), np.empty(n * 3, 'f')
    me.loops.foreach_get('vertex_index', vi)
    me.vertices.foreach_get('co', co)
    me.corner_normals.foreach_get('vector', nr)
    M = np.array(o.matrix_world)
    p = co.reshape(-1, 3)[vi] @ M[:3, :3].T + M[:3, 3]
    q = nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
    q /= np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]
    uv = np.zeros(n * 2, 'f')
    if me.uv_layers:
        me.uv_layers[0].data.foreach_get('uv', uv)
    T = np.empty(len(me.loop_triangles) * 3, 'i')
    me.loop_triangles.foreach_get('loops', T)
    T = T.reshape(-1, 3)
    if np.linalg.det(M[:3, :3]) < 0:
        T = T[:, ::-1]
    G.setdefault((axis(o), me.materials[0].name), []).append((p, q, uv.reshape(-1, 2), T))
groups, P, N, F, FM = [], [], [], [], []
off = 0
mats = sorted({k[1] for k in G})
for (ax, mt), L in sorted(G.items()):
    p, q, uv = (np.vstack([l[i] for l in L]) for i in range(3))
    s, T = 0, []
    for l in L:
        T.append(l[3] + s)
        s += len(l[0])
    T = np.vstack(T)
    hasuv = np.ptp(uv, axis=0).max() > 1e-6
    key = np.hstack([np.round(p * 2e4), np.round(q * 90)] + ([np.round(uv * 2048)] if hasuv else [])).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    T = inv[T]
    T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    # 依第一次使用的順序重排，壓縮率與快取命中都比較好
    order = np.unique(T.ravel(), return_index=True)
    seq = order[0][np.argsort(order[1])]
    mp = np.full(len(idx), -1)
    mp[seq] = np.arange(len(seq))
    T, idx = mp[T], idx[seq]
    groups.append(dict(ax=ax, mat=mt, v=len(idx), t=len(T), uv=bool(hasuv), _uv=uv[idx], _o=off))
    P.append(p[idx]); N.append(q[idx]); F.append(T + off); FM.append(np.full(len(T), mats.index(mt)))
    off += len(idx)
P, N, F, FM = np.vstack(P), np.vstack(N), np.vstack(F), np.concatenate(FM)
N[np.linalg.norm(N, axis=1) < .5] = (0, 0, 1)        # 退化面的零法線
print('MERGE %.1fs' % (time.time() - t0), len(groups), 'groups', len(P), 'verts', len(F), 'tris', flush=True)

# ---------- 2. 烘焙用的簡化材質（漫射、平均色），玻璃讓光穿過去 ----------
GLASS = {'車窗玻璃': .75, '前擋玻璃': .85, '隱私玻璃': .35, '天窗玻璃': .40, '燈罩': .9}
bm = {}
for nm in mats:
    m, pr = bpy.data.materials[nm], None
    pr = principled(m)
    c = (.5, .5, .5)
    if pr:
        i = pr.inputs['Base Color']
        c = tuple(i.default_value)[:3]
        if i.is_linked:
            im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)
            if im:
                px = np.empty(len(im.pixels), 'f')
                im.pixels.foreach_get(px)
                c = tuple(float(v) for v in px.reshape(-1, im.channels)[::97, :3].mean(0) ** 1.0)
                if im.colorspace_settings.name == 'sRGB':
                    c = tuple(v ** 2.2 if v > .04 else v / 12.92 for v in c)
    b = bpy.data.materials.new('烘_' + nm)
    b.use_nodes = True
    nt = b.node_tree
    nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    if nm in GLASS:
        s = nt.nodes.new('ShaderNodeBsdfTransparent')
        s.inputs[0].default_value = (GLASS[nm],) * 3 + (1,)
    else:
        s = nt.nodes.new('ShaderNodeBsdfDiffuse')
        s.inputs[0].default_value = tuple(min(.86, max(.01, v)) for v in c) + (1,)
        if nm == '線燈':
            e = nt.nodes.new('ShaderNodeEmission')
            e.name = 'EM'
            s0 = s
            s = nt.nodes.new('ShaderNodeAddShader')
            nt.links.new(s0.outputs[0], s.inputs[0])
            nt.links.new(e.outputs[0], s.inputs[1])
    nt.links.new(s.outputs[0], o.inputs[0])
    bm[nm] = b
for o in list(bpy.data.objects):
    if o.type == 'MESH':
        bpy.data.objects.remove(o)
print('漆面頂點', sum(g['v'] for g in groups if g['mat'] == '漆面'), flush=True)
me = bpy.data.meshes.new('全部')
me.from_pydata(P.tolist(), [], F.tolist())
for nm in mats:
    me.materials.append(bm[nm])
me.polygons.foreach_set('material_index', FM.astype('i'))
me.update()
me.shade_smooth()
me.normals_split_custom_set_from_vertices(N.tolist())
at = me.color_attributes.new('lit', 'FLOAT_COLOR', 'POINT')
me.color_attributes.active_color = at
big = bpy.data.objects.new('全部', me)
sc.collection.objects.link(big)
bpy.context.view_layer.objects.active = big
big.select_set(True)
sc.render.engine = 'CYCLES'
c = sc.cycles
c.samples, c.max_bounces, c.diffuse_bounces, c.transparent_max_bounces = SP, 5, 5, 12
c.use_adaptive_sampling = False
c.sample_clamp_indirect = 3
sc.render.bake.target = 'VERTEX_COLORS'
if sc.world is None:
    sc.world = bpy.data.worlds.new('w')
sc.world.color = (0, 0, 0)
EM = bm['線燈'].node_tree.nodes['EM']
# 平滑用的相鄰邊（只在同一片連續曲面內）
E = np.unique(np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
E = E[(N[E[:, 0]] * N[E[:, 1]]).sum(1) > .8]
W = 1 / np.maximum(np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1), .004)

VM = np.zeros(len(P), bool)
for g in groups:
    if g['mat'] in ('漆面', '門框漆'):
        VM[g['_o']:g['_o'] + g['v']] = True
k = VM[E].all(1) & ((N[E[:, 0]] * N[E[:, 1]]).sum(1) > .94)
EP, WP = E[k], W[k]
PW = np.where(VM, 25., 1.)


def bake(tag, down, strip, cabin):
    t = time.time()
    if not SP:                                           # 取樣 0：只看外形與倒影，不烘焙
        return np.full((len(P), 3), .05 if strip else .3 if down else .02)
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            g = o.users_collection[0].name
            o.hide_render = not (down if g == '嵌燈光' else cabin)
    EM.inputs[1].default_value = 9.0 if strip else 0.0
    EM.inputs[0].default_value = (1, 1, 1, 1)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
    v = np.empty(len(P) * 4, 'f')
    me.color_attributes['lit'].data.foreach_get('color', v)
    v = np.nan_to_num(v.reshape(-1, 4)[:, :3]).astype('f8')
    for _ in range(2):
        s, w = v * 60, np.full(len(P), 60.)
        for i, j in ((0, 1), (1, 0)):
            np.add.at(s, E[:, i], v[E[:, j]] * W[:, None])
            np.add.at(w, E[:, i], W)
        v = s / w[:, None]
    for _ in range(14):                                  # 漆面再多磨幾次：新車白漆上不能有任何雜點
        s, w = v * PW[:, None], PW.copy()
        for i, j in ((0, 1), (1, 0)):
            np.add.at(s, EP[:, i], v[EP[:, j]] * WP[:, None])
            np.add.at(w, EP[:, i], WP)
        v = s / w[:, None]
    print('BAKE', tag, '%.1fs' % (time.time() - t), 'p50 %.3f p99 %.3f max %.2f' % (np.median(v), np.percentile(v, 99), v.max()), flush=True)
    return v


lum = lambda v: v @ [.2126, .7152, .0722]
enc = lambda v: np.clip(np.sqrt(np.clip(v / SCALE, 0, 1)) * 255 + .5, 0, 255).astype('u1')
A1 = bake('嵌燈', 1, 0, 0)
A2 = bake('線燈', 0, 1, 0)
A3 = bake('車室燈', 0, 0, 1)

# ---------- 3. 地坪貼圖（1024²） ----------
fl = next(g for g in groups if g['mat'] == '地坪')
fp = P[fl['_o']:fl['_o'] + fl['v']]
fx0, fy0, fx1, fy1 = fp[:, 0].min(), fp[:, 1].min(), fp[:, 0].max(), fp[:, 1].max()
fz = float(fp[:, 2].max())
uvl = me.uv_layers.new(name='地')
pm = bpy.data.meshes.new('地坪烘')
pm.from_pydata([(fx0, fy0, fz + .0008), (fx1, fy0, fz + .0008), (fx1, fy1, fz + .0008), (fx0, fy1, fz + .0008)], [], [(0, 1, 2, 3)])
u = pm.uv_layers.new(name='u')
u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
mt = bpy.data.materials.new('地烘')
mt.use_nodes = True
nt = mt.node_tree
nt.nodes.clear()
d = nt.nodes.new('ShaderNodeBsdfDiffuse')
d.inputs[0].default_value = (.4, .39, .37, 1)
nt.links.new(d.outputs[0], nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
RES = 768
im = bpy.data.images.new('地', RES, RES, float_buffer=True)
tn = nt.nodes.new('ShaderNodeTexImage')
tn.image = im
nt.nodes.active = tn
pm.materials.append(mt)
po = bpy.data.objects.new('地坪烘', pm)
sc.collection.objects.link(po)
big.select_set(False)
po.select_set(True)
bpy.context.view_layer.objects.active = po
sc.render.bake.target = 'IMAGE_TEXTURES'
c.samples = max(48, SP)
fb = []
for down, strip in ((1, 0), (0, 1)):
    t = time.time()
    for o in bpy.data.objects:
        if o.type == 'LIGHT':
            o.hide_render = not (down and o.users_collection[0].name == '嵌燈光')
    EM.inputs[1].default_value = 9.0 * strip
    if SP:
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
    px = np.empty(RES * RES * 4, 'f')
    im.pixels.foreach_get(px)
    v = px.reshape(RES, RES, 4)[:, :, :3].astype('f8')
    for _ in range(3):                                  # 小範圍平滑去雜點
        q = np.pad(v, ((1, 1), (1, 1), (0, 0)), 'edge')
        v = (q[1:-1, 1:-1] * 4 + (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) * 2 + q[:-2, :-2] + q[2:, 2:] + q[:-2, 2:] + q[2:, :-2]) / 16
    fb.append(v)
    print('FLOOR %.1fs' % (time.time() - t), v.min(), v.max(), flush=True)
np.save(OUT + '/floor.npy', np.dstack([lum(fb[0]), lum(fb[1])]).astype('f4'))
bpy.data.objects.remove(po)

# ---------- 4. 開門、開尾、天窗打開的狀態 ----------
piv = {o.name: np.array(o.matrix_world.translation) for o in bpy.data.objects if o.type == 'EMPTY'}
Q, NQ = P.copy(), N.copy()
for g in groups:
    r = {'左前門': ('Z', -62), '左後門': ('Z', -62), '右前門': ('Z', 62), '右後門': ('Z', 62), '尾蓋': ('Y', 62)}.get(g['ax'])
    if r:
        R = np.array(Matrix.Rotation(math.radians(r[1]), 3, r[0]))
        s = slice(g['_o'], g['_o'] + g['v'])
        Q[s] = (P[s] - piv[g['ax']]) @ R.T + piv[g['ax']]
        NQ[s] = N[s] @ R.T
me.vertices.foreach_set('co', Q.astype('f').ravel())
me.update()
me.normals_split_custom_set_from_vertices(NQ.tolist())
big.select_set(True)
bpy.context.view_layer.objects.active = big
sc.render.bake.target = 'VERTEX_COLORS'
me.color_attributes.active_color = me.color_attributes['lit']
c.samples = SP
B1 = bake('開門嵌燈', 1, 0, 0)
B2 = bake('開門線燈', 0, 1, 0)

# ---------- 5. 輸出 ----------
L0 = np.hstack([enc(A1), enc(lum(A2))[:, None]])
L1 = np.stack([enc(lum(A3)), enc(lum(B1)), enc(lum(B2)), np.zeros(len(P), 'u1')], 1)
buf, meta = bytearray(), []


def put(x):
    while len(buf) % 4:
        buf.append(0)
    o = len(buf)
    buf.extend(x.tobytes())
    return o


SHINY = {'漆面', '門框漆', '亮黑', '車窗玻璃', '隱私玻璃', '前擋玻璃', '天窗玻璃', '燈罩', '尾燈罩', '輪圈亮面', '鍍鉻', '鏡面'}
for g in groups:
    s = slice(g['_o'], g['_o'] + g['v'])
    p = P[s] - (piv[g['ax']] if g['ax'] in AX else 0)
    lo, hi = p.min(0), p.max(0)
    sz = np.maximum(hi - lo, 1e-5)
    d = dict(ax=g['ax'], mat=g['mat'], n=g['v'], lo=lo.round(6).tolist(), sz=sz.round(6).tolist())
    q = np.round((p - lo) / sz * 65535).astype('u2')
    d['p'] = put(np.hstack([q, np.zeros((len(q), 1), 'u2')]))
    if g['mat'] in SHINY:                                # 會映出倒影的材質用 16 位元法線，線條才不會抖
        d['nr'], d['hn'] = put(np.hstack([np.round(N[s] * 32767).astype('i2'), np.zeros((len(q), 1), 'i2')])), 1
    else:
        d['nr'] = put(np.hstack([np.round(N[s] * 127).astype('i1'), np.zeros((len(q), 1), 'i1')]))
    if g['uv']:
        uv = g['_uv']
        ul, uh = uv.min(0), np.maximum(np.ptp(uv, axis=0), 1e-5)
        d['uv'], d['ul'], d['us'] = put(np.round((uv - ul) / uh * 65535).astype('u2')), ul.round(6).tolist(), uh.round(6).tolist()
    d['l0'], d['l1'] = put(L0[s]), put(L1[s])
    f = (F[(F[:, 0] >= g['_o']) & (F[:, 0] < g['_o'] + g['v'])] - g['_o']).ravel()
    d['i'], d['c'], d['w'] = put(f.astype('u2' if g['v'] < 65536 else 'u4')), len(f), 2 if g['v'] < 65536 else 4
    meta.append(d)
open(OUT + '/model.bin', 'wb').write(buf)
seams = json.load(open(os.path.splitext(bpy.data.filepath)[0] + '_seam.json', encoding='utf-8'))
for q in seams:
    if q['ax'] in AX:
        q['p'] = (np.array(q['p']) - piv[q['ax']]).round(5).tolist()
json.dump(dict(seams=seams, scale=SCALE, groups=meta, pivots={k: piv[k].round(5).tolist() for k in AX}, floor=[float(v) for v in (fx0, fy0, fx1, fy1, fz)]), open(OUT + '/model.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('DONE %.1fs' % (time.time() - t0), len(buf) / 1e6, 'MB', flush=True)
