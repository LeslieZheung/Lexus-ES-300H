"""車庫：照使用者參考圖重畫——深胡桃木格柵與平板、黑天花嵌燈與軌道燈、暖色線燈、鏝光水泥地坪、黑色鐵捲門、門洞。"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from core import MATS, coll, empty, mat, rounded
from kit import box, frame, lathe, prism, rot, text, tube

X0, X1, Y0, Y1, H = -6.7, 6.1, -5.2, 5.2, 3.4
ZJ = 2.56                    # 木板橫向分割線
DW, DH = 4.5, 2.72           # 鐵捲門寬、高
GX0, GX1, GH = 2.05, 3.10, 2.38  # 門洞（在 Y0 牆）
WARM = (1, .60, .30)
FLOOR = .56                  # 地坪貼圖亮度係數
FONT = 'C:/Windows/Fonts/bahnschrift.ttf'


class Quads:
    """累積四邊形，一次做成一個網格"""

    def __init__(self):
        self.v, self.f, self.n, self.uv = [], [], [], []

    def add(self, o, a, b, na, nb, uv0=(0, 0), uv1=(1, 1)):
        """平面格網：原點 o、兩邊向量 a、b；法線＝a×b"""
        o, a, b = (np.asarray(k, float) for k in (o, a, b))
        n = np.cross(a, b)
        n /= np.linalg.norm(n)
        k = len(self.v)
        for i in range(na + 1):
            for j in range(nb + 1):
                self.v.append(o + a * i / na + b * j / nb)
                self.n.append(n)
                self.uv.append((uv0[0] + (uv1[0] - uv0[0]) * i / na, uv0[1] + (uv1[1] - uv0[1]) * j / nb))
        for i in range(na):
            for j in range(nb):
                q = k + i * (nb + 1) + j
                self.f.append((q, q + nb + 1, q + nb + 2, q + 1))

    def make(self, name, material, parent):
        uv = np.array(self.uv)
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        me.normals_split_custom_set_from_vertices([tuple(p) for p in self.n])
        lay = me.uv_layers.new(name='UVMap')
        li = np.empty(len(me.loops), 'i')
        me.loops.foreach_get('vertex_index', li)
        lay.data.foreach_set('uv', uv[li].astype('f').ravel())
        me.materials.append(MATS[material])
        o = bpy.data.objects.new(name, me)
        coll('車庫').objects.link(o)
        o.parent = parent
        return o


def emit_mat(name, color, cam, real, gloss):
    """相機看到的亮度壓在不過曝的範圍，實際照明另計"""
    mat(name, (1, 1, 1), .5, emit=color, power=1)
    nt = MATS[name].node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    lp = nt.nodes.new('ShaderNodeLightPath')
    m1, m2 = nt.nodes.new('ShaderNodeMix'), nt.nodes.new('ShaderNodeMix')
    m1.inputs[2].default_value, m1.inputs[3].default_value = real, gloss
    nt.links.new(lp.outputs['Is Glossy Ray'], m1.inputs[0])
    m2.inputs[3].default_value = cam
    nt.links.new(m1.outputs[0], m2.inputs[2])
    nt.links.new(lp.outputs['Is Camera Ray'], m2.inputs[0])
    nt.links.new(m2.outputs[0], b.inputs['Emission Strength'])


def materials(tx):
    from interior import tex
    mat('胡桃木', (.10, .06, .035), .50, spec=.35)
    tex('胡桃木', tx + '/wood.png')
    mat('木底', (.012, .008, .006), .85, spec=.2)
    mat('天花板', (.0125, .0118, .0112), .92, spec=.2)
    mat('地坪', (.31, .30, .27), .34, spec=.5)
    nt = MATS['地坪'].node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(tx + '/floor.png', check_existing=True)
    mp, tc = nt.nodes.new('ShaderNodeMapping'), nt.nodes.new('ShaderNodeTexCoord')
    mp.inputs['Scale'].default_value = ((X1 - X0) / 6.4, (Y1 - Y0) / 6.4, 1)
    nt.links.new(tc.outputs['UV'], mp.inputs[0])
    nt.links.new(mp.outputs[0], t.inputs[0])
    b = nt.nodes['Principled BSDF']
    hs = nt.nodes.new('ShaderNodeHueSaturation')
    hs.inputs['Value'].default_value = FLOOR
    nt.links.new(t.outputs[0], hs.inputs['Color'])
    nt.links.new(hs.outputs[0], b.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMapRange')
    rr.inputs[1].default_value, rr.inputs[2].default_value, rr.inputs[3].default_value, rr.inputs[4].default_value = .22, .40, .46, .24
    nt.links.new(t.outputs[0], rr.inputs[0])
    nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    mat('地坪縫', (.045, .043, .040), .8)
    mat('鐵捲門', (.0155, .0155, .0148), .40, .30)
    mat('黑鐵件', (.010, .010, .010), .36, .4)
    mat('黃銅', (.62, .40, .18), .30, 1)
    emit_mat('線燈', WARM, 2.6, 26, 9)
    emit_mat('嵌燈面', (1, .965, .91), 3.2, 0, 16)


def build(tx):
    materials(tx)
    g = empty('車庫', (0, 0, 0), '車庫')
    rng = np.random.default_rng(7)
    W, B, L, C, S, F, J, D = (Quads() for _ in range(8))
    ROWS = [(.125, .55, 9), (.55, ZJ - .004, 11), (ZJ + .004, H, 7)]
    TW, TH = 1.2, 2.4
    k = dict(parent=g, collection='車庫')

    def wall(o, a, n_in, plan, skip=()):
        """plan：[(種類, 起點, 終點)]；格＝格柵，板＝平板（中間自動分縫），燈右／燈左＝板邊的直立線燈"""
        o, a, n_in = (np.asarray(q, float) for q in (o, a, n_in))
        fl = np.cross(a, [0, 0, 1]) @ n_in < 0

        def face(p, e, up, na, nb, u0, u1):
            # p 起點、e 水平向量；自動把法線轉向室內
            q = np.cross(e, up) @ want < 0
            if q:
                W.add(p + e, -e, up, na, nb, (u1[0], u0[1]), (u0[0], u1[1]))
            else:
                W.add(p, e, up, na, nb, u0, u1)
        length = max(p[2] for p in plan)
        # 底板（縫裡看到的深色）
        for z0, z1 in ((0, H),):
            cuts = sorted({0, length} | {v for s in skip for v in s[:2]})
            for s0, s1 in zip(cuts, cuts[1:]):
                zz = next((s[2] for s in skip if s[0] <= s0 and s1 <= s[1]), 0)
                e = a * (s1 - s0)
                if fl:
                    B.add(o + a * s1 + [0, 0, zz], -e, (0, 0, H - zz), max(2, int((s1 - s0) / .4)), 8)
                else:
                    B.add(o + a * s0 + [0, 0, zz], e, (0, 0, H - zz), max(2, int((s1 - s0) / .4)), 8)
        for kind, s0, s1 in plan:
            zmin = next((s[2] for s in skip if s[0] - .02 <= s0 and s1 <= s[1] + .02), 0)
            rows = [(max(z0, zmin + .012), z1, nb) for z0, z1, nb in ROWS if z1 > zmin + .1]
            base = '低' in kind   # 平板直落地面
            if base:
                rows[0] = (.004, .55, 11)
            up = lambda z0, z1: np.array([0, 0, z1 - z0])
            if '格' in kind:
                pit, w, d0, d1 = .088, .054, .012, .058
                cnt = max(1, round((s1 - s0) / pit))
                pit = (s1 - s0) / cnt
                for i in range(cnt):
                    s = s0 + (i + .5) * pit - w / 2
                    u, vv = rng.random(), rng.random()
                    for z0, z1, nb in rows:
                        v0, v1 = vv + z0 / TH, vv + z1 / TH
                        want = n_in
                        face(o + a * s + n_in * d1 + [0, 0, z0], a * w, up(z0, z1), 1, nb, (u, v0), (u + w / TW, v1))
                        want = -a
                        face(o + a * s + n_in * d0 + [0, 0, z0], n_in * (d1 - d0), up(z0, z1), 1, nb, (u - .03, v0), (u, v1))
                        want = a
                        face(o + a * (s + w) + n_in * d0 + [0, 0, z0], n_in * (d1 - d0), up(z0, z1), 1, nb, (u + .06, v0), (u + .09, v1))
            if '板' in kind:
                cnt = max(1, round((s1 - s0) / 1.02))
                for i in range(cnt):
                    p0, p1 = s0 + (s1 - s0) * i / cnt + .004, s0 + (s1 - s0) * (i + 1) / cnt - .004
                    u, vv = rng.random(), rng.random()
                    for z0, z1, nb in rows:
                        want = n_in
                        face(o + a * p0 + n_in * .024 + [0, 0, z0], a * (p1 - p0), up(z0, z1), max(3, int((p1 - p0) / .055)), nb, (u, vv + z0 / TH), (u + (p1 - p0) / TW, vv + z1 / TH))
            # 直立線燈：裝在格柵側邊、照向平板
            for tag, s, sd in (('燈左', s0, 1), ('燈右', s1, -1)):
                if tag in kind:
                    q = o + a * s + [0, 0, .01]
                    e = n_in * .030
                    p = q + n_in * .024 - a * sd * .002
                    nn = a * sd
                    if np.cross(e, [0, 0, 1]) @ nn > 0:
                        L.add(p, e, (0, 0, H - .02), 1, 24)
                    else:
                        L.add(p + e, -e, (0, 0, H - .02), 1, 24)
                    e = a * .016
                    p = q + n_in * .056 - a * (.018 if sd > 0 else -.002)
                    if np.cross(e, [0, 0, 1]) @ n_in > 0:
                        L.add(p, e, (0, 0, H - .02), 1, 24)
                    else:
                        L.add(p + e, -e, (0, 0, H - .02), 1, 24)
            # 踢腳板與其上、下的線燈
            if not base and zmin == 0:
                ln, m = s1 - s0, max(2, int((s1 - s0) / .12))
                u = rng.random()
                P = o + a * s0
                want = n_in
                face(P + n_in * .078 + [0, 0, .016], a * ln, np.array([0, 0, .078]), m, 1, (u, 0), (u + .065, ln / TH))
                # 木紋橫走：把 uv 對調
                cntv = (m + 1) * 2
                for t in range(len(W.uv) - cntv, len(W.uv)):
                    uu, v_ = W.uv[t]
                    W.uv[t] = (u + v_ / (ln / TH) * .065 if ln else 0, (uu - u) / .065 * ln / TH)
                t0 = P + n_in * .010 + [0, 0, .094]
                e, w_ = a * ln, n_in * .068
                (W.add(t0, e, w_, m, 1, (u, 0), (u + .05, .4)) if np.cross(e, w_)[2] > 0 else W.add(t0 + e, -e, w_, m, 1, (u, 0), (u + .05, .4)))
                e2 = a * ln
                q = P + n_in * .020 + [0, 0, .099]
                (L.add(q, e2, (0, 0, .018), m, 1) if np.cross(e2, [0, 0, 1]) @ n_in > 0 else L.add(q + e2, -e2, (0, 0, .018), m, 1))
                q = P + n_in * .052 + [0, 0, .015]
                w_ = n_in * .020
                (L.add(q, e2, w_, m, 1) if np.cross(e2, w_)[2] < 0 else L.add(q + e2, -e2, w_, m, 1))

    lx, ly = X1 - X0, Y1 - Y0
    # +Y 長牆（主背景）：平板｜格柵｜燈｜平板…
    wall((X0, Y1, 0), (1, 0, 0), (0, -1, 0), [('板', 0, 2.05), ('板低燈右', 2.05, 2.95), ('格', 2.97, 7.85), ('板低燈左', 7.87, 8.95), ('格', 8.97, lx)])
    # +X 端牆
    wall((X1, Y0, 0), (0, 1, 0), (-1, 0, 0), [('板', 0, 1.15), ('板低燈右', 1.15, 2.70), ('格', 2.72, 7.68), ('板低燈左', 7.70, 9.25), ('板', 9.25, ly)])
    # -Y 長牆：有門洞
    a0, a1 = GX0 - X0, GX1 - X0
    wall((X0, Y0, 0), (1, 0, 0), (0, 1, 0), [('板', 0, 1.35), ('板低燈右', 1.35, 2.15), ('格', 2.17, a0 - .03), ('格', a0 - .03, a1 + .03), ('板', a1 + .03, a1 + 1.13), ('格', a1 + 1.15, lx)], skip=[(a0 - .03, a1 + .03, GH)])
    # -X 端牆：鐵捲門兩側平板、上方平板
    dy = DW / 2
    c0, c1 = ly / 2 - dy, ly / 2 + dy
    wall((X0, Y0, 0), (0, 1, 0), (1, 0, 0), [('板', 0, c0 - .10), ('板', c0 - .10, c1 + .10), ('板', c1 + .10, ly)], skip=[(c0 - .10, c1 + .10, DH + .05)])
    # 天花板
    C.add((X0, Y1, H), (lx, 0, 0), (0, -ly, 0), 64, 52)
    # 地坪與切割縫
    F.add((X0, Y0, 0), (lx, 0, 0), (0, ly, 0), 8, 8, (0, 0), (1, 1))
    for x in (-4.1, -1.05, 2.0, 5.05):
        J.add((x - .003, Y0, .0006), (.006, 0, 0), (0, ly, 0), 1, 40)
    for y in (-2.75, .35, 3.45):
        J.add((X0, y - .003, .0006), (lx, 0, 0), (0, .006, 0), 48, 1)
    # 鐵捲門：弧形門片
    pitch, prof = .078, [(0, .000), (.006, .010), (.022, .019), (.044, .021), (.062, .015), (.072, .004), (.078, .0)]
    n = int(DH / pitch) + 1
    pts = [(z + i * pitch, d) for i in range(n) for z, d in prof[:-1]]
    pts = [(z, d) for z, d in pts if z <= DH + .03]
    for (za, da), (zb, db) in zip(pts, pts[1:]):
        S.add((X0 + .01 + da, dy - DW, za), (0, DW, 0), (db - da, 0, zb - za), 14, 1)
    W.make('胡桃木牆', '胡桃木', g)
    for q, nm, m in ((B, '木牆底', '木底'), (C, '天花板', '天花板'), (S, '鐵捲門', '鐵捲門'), (F, '地坪', '地坪'), (J, '地坪縫', '地坪縫'), (L, '線燈', '線燈')):
        q.make(nm, m, g)
    # 門軌、捲門箱、馬達、控制盒
    for s in (1, -1):
        box(f'門軌{s}', (X0 + .045, s * (dy + .045), DH / 2), (.10, .10, DH), '黑鐵件', .006, **k)
        box(f'捲門箱端板{s}', (X0 + .19, s * (dy + .125), DH + .17), (.40, .022, .40), '黑鐵件', .012, **k)
    R = [[(X0 + .01 + x, y, z) for x, z in rounded([(.0, DH + .36), (.24, DH + .36, .05), (.36, DH + .26, .05), (.36, DH + .02, .03), (.0, DH - .02)], 0, True)] for y in np.linspace(-dy - .115, dy + .115, 8)]
    from kit import loft
    loft('捲門箱', R, '黑鐵件', angle=30, **k)
    box('捲門馬達', (X0 + .20, -dy - .20, DH + .19), (.24, .14, .22), '黑鐵件', .02, 3, **k)
    tube('捲門線', [(X0 + .06, -dy - .24, DH + .10), (X0 + .055, -dy - .27, 2.2), (X0 + .045, -dy - .30, 1.42)], .006, '黑鐵件', 8, **k)
    box('控制盒', (X0 + .050, -dy - .30, 1.32), (.05, .085, .20), '黑鐵件', .012, 3, **k)
    for i, z in enumerate((1.375, 1.32, 1.265)):
        lathe(f'控制鈕{i}', [(0, .008), (.013, .007), (.015, 0)], '黑鐵件' if i != 1 else '黃銅', 20, Matrix.Translation((X0 + .075, -dy - .30, z)) @ rot('Z', -90), **k)
    box('門底條', (X0 + .025, 0, .035), (.05, DW, .07), '黑鐵件', .006, **k)
    # 門洞：木框、走道、開著的門
    for x, nm in ((GX0 - .012, '左'), (GX1 + .012, '右')):
        box(f'門框{nm}', (x, Y0 - .02, GH / 2), (.034, .22, GH), '黑鐵件', .003, **k)
    box('門框上', ((GX0 + GX1) / 2, Y0 - .02, GH + .015), (GX1 - GX0 + .058, .22, .034), '黑鐵件', .003, **k)
    Q = Quads()
    d = 1.7
    w = GX1 - GX0 + .5
    Q.add((GX0 - .01, Y0 - .05, 0), (0, -d, 0), (0, 0, GH + .1), 14, 10, (0, 0), (d / TW, 1))
    Q.add((GX0 - .01 + w, Y0 - .05 - d, 0), (0, d, 0), (0, 0, GH + .1), 14, 10, (.3, 0), (.3 + d / TW, 1))
    Q.add((GX0 - .01, Y0 - .05 - d, 0), (w, 0, 0), (0, 0, GH + .1), 10, 10, (.6, 0), (.6 + w / TW, 1))
    Q.make('走道牆', '胡桃木', g)
    D.add((GX0 - .01, Y0 - .05 - d, .001), (w, 0, 0), (0, d + .2, 0), 8, 10)
    D.make('走道地板', '走道地', g) if '走道地' in MATS else (mat('走道地', (.27, .26, .24), .5), D.make('走道地板', '走道地', g))
    T = Matrix.Translation((GX0 + .03, Y0 - .10, 0)) @ rot('Z', -74)
    box('木門', (0, 0, 0), (.98, .045, GH - .02), '胡桃木', .003, rot=T @ Matrix.Translation((.49, 0, GH / 2)), uv=lambda co, nr: np.stack([(co[:, 0] * .3 + co[:, 1]) / TW, co[:, 2] / TH], 1), **k)
    for s in (1, -1):
        box(f'門把座{s}', (0, 0, 0), (.028, .010, .16), '黑鐵件', .004, rot=T @ Matrix.Translation((.90, s * .027, 1.05)), **k)
        tube(f'門把手{s}', [T @ Vector((.90, s * .03, 1.06)), T @ Vector((.90, s * .068, 1.06)), T @ Vector((.79, s * .070, 1.06))], .009, '黑鐵件', 10, **k)
    # 黃銅標示牌
    x = GX1 + .62
    y = Y0 + .030
    M = Matrix.Translation((x - .235, y, 1.52))
    lathe('標示圓環', [(.044, .0), (.044, .006), (.054, .006), (.054, .0)], '黃銅', 40, M, **k)
    text('標示ES', 'ES', .040, '黃銅', frame((x - .235, y + .001, 1.518), (-1, 0, 0), (0, 1, 0)), .002, g, '車庫', font=FONT)
    fr = rounded([(-.165, -.036), (.165, -.036), (.165, .036), (-.165, .036)], .008, True)
    tube('標示框', [(x + .04 + p, y + .003, 1.52 + q) for p, q in fr], .0032, '黃銅', 6, True, up=(0, 1, 0), **k)
    text('標示字', 'GARAGE', .040, '黃銅', frame((x + .04, y + .001, 1.518), (-1, 0, 0), (0, 1, 0)), .002, g, '車庫', font=FONT, space=1.35)
    # 嵌燈
    for i, (x, y) in enumerate(DOWN):
        M = Matrix.Translation((x, y, H)) @ rot('X', -90)
        lathe(f'嵌燈圈{i}', [(.078, .010), (.078, .002), (.081, .0), (.095, .0), (.098, .004)], '黑鐵件', 40, Matrix.Translation((x, y, H - .004)) @ rot('X', 90), **k)
        lathe(f'嵌燈面{i}', [(0, .0), (.0775, .0)], '嵌燈面', 32, Matrix.Translation((x, y, H - .003)) @ rot('X', 90), **k)
    # 線型出風口
    for i, (x, y, v) in enumerate(((-3.2, 1.75, 0), (.1, 1.75, 0), (3.2, 1.75, 0), (-3.2, -1.75, 0), (.1, -1.75, 0), (3.2, -1.75, 0))):
        for j in range(3):
            box(f'出風口{i}{j}', (x, y + (j - 1) * .048, H - .004), (1.7, .022, .012), '黑鐵件', .002, **k)
    # 軌道燈
    for i, (p, q, aim) in enumerate(TRACKS):
        p, q = np.array(p), np.array(q)
        m, ln = (p + q) / 2, np.linalg.norm(q - p)
        hx = abs(q[0] - p[0]) > .1
        box(f'燈軌{i}', (m[0], m[1], H - .035), (ln if hx else .034, .034 if hx else ln, .030), '黑鐵件', .003, **k)
        for j, t in enumerate(np.linspace(.08, .92, 5 if hx else 4)):
            c = p + (q - p) * t
            d = Vector((aim[0], aim[1], -1.15)).normalized()
            Rm = Vector((0, 1, 0)).rotation_difference(d).to_matrix().to_4x4()
            box(f'軌道燈座{i}{j}', (c[0], c[1], H - .068), (.09 if hx else .030, .030 if hx else .09, .036), '黑鐵件', .004, **k)
            tube(f'軌道燈桿{i}{j}', [(c[0], c[1], H - .08), (c[0], c[1], H - .150)], .007, '黑鐵件', 8, **k)
            lathe(f'軌道燈頭{i}{j}', [(0, -.075), (.030, -.075), (.034, -.068), (.036, .075), (.031, .075), (.029, .045), (0, .040)], '黑鐵件', 24, Matrix.Translation((c[0], c[1], H - .165)) @ Rm, **k)
    return g


TRACKS = (((-5.4, 4.15), (4.4, 4.15), (0, 1)), ((-5.4, -4.15), (4.4, -4.15), (0, -1)), ((5.05, -3.4), (5.05, 3.4), (1, 0)))
DOWN = [(x, y) for x in (-4.9, -1.75, 1.40, 4.55) for y in (-3.05, 0, 3.05)]


def _area(nm, loc, sx, sy, e, col, shape='RECTANGLE', r=(0, 0, 0), spread=math.pi, group='嵌燈光'):
    l = bpy.data.lights.new(nm, 'AREA')
    l.shape, l.size, l.energy, l.color, l.spread = shape, sx, e, col, spread
    if shape == 'RECTANGLE':
        l.size_y = sy
    o = bpy.data.objects.new(nm, l)
    o.location, o.rotation_euler = loc, r
    o.visible_camera = o.visible_glossy = False
    coll(group).objects.link(o)


def lights():
    """嵌燈的實際光源：做成直徑 1.1 m 的大面積柔光，再加整片天花板的補光，
    車底與椅子下只留淡淡的接觸陰影，不會有一圈圈硬邊的影子。燈面本身仍是小圓燈，倒影才清楚。"""
    for i, (x, y) in enumerate(DOWN):
        _area(f'嵌燈光{i}', (x, y, H - .012), 1.10, 0, 34, (1, .95, .88), 'DISK', spread=math.radians(180))
    _area('補光頂', (0, 0, H - .05), 11, 8.6, 190, (1, .96, .91))
    # 軌道燈往牆面打的洗牆光（木紋才看得出來）
    for i, (p, q, aim) in enumerate(TRACKS):
        hx = abs(q[0] - p[0]) > .1
        for j, t in enumerate(np.linspace(.08, .92, 5 if hx else 4)):
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            d = Vector((aim[0], aim[1], -1.15)).normalized()
            _area(f'洗牆光{i}{j}', (x + d.x * .1, y + d.y * .1, H - .165 + d.z * .1), .06, 0, 17, (1, .90, .78), 'DISK', r=d.to_track_quat('-Z', 'Y').to_euler(), spread=math.radians(120))
    for y in (-3.6, 3.6):
        d = Vector((-1, 0, -1.1)).normalized()
        _area(f'洗牆光門{y}', (-5.5, y, H - .2), .06, 0, 17, (1, .90, .78), 'DISK', r=d.to_track_quat('-Z', 'Y').to_euler(), spread=math.radians(120))


def cabin_lights():
    for nm, loc, e in (('車室燈前', (.28, 0, 1.345), 5), ('車室燈後', (-.78, 0, 1.365), 5), ('行李廂燈', (-1.85, 0, .98), 2)):
        _area(nm, loc, .30, .70, e, (1, .97, .92), group='車室光')
