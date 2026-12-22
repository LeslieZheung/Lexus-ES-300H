"""共用工具：平滑曲線、參數曲面、在曲面上切板件（板縫、翻邊、解析法線）。
座標：X 向前、Y 向左、Z 向上，單位公尺，原點在前後軸中點的地面。"""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

MATS = {}


# ---------- 曲線 ----------
def pchip(xs, ys, q):
    xs, ys, q = np.asarray(xs, float), np.asarray(ys, float), np.asarray(q, float)
    h = np.diff(xs)
    d = np.diff(ys) / h
    m = np.zeros_like(xs)
    if len(xs) == 2:
        m[:] = d[0]
    else:
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        ok = d[1:] * d[:-1] > 0
        den = np.where(ok, w1 / np.where(d[:-1] == 0, 1, d[:-1]) + w2 / np.where(d[1:] == 0, 1, d[1:]), 1)
        m[1:-1] = np.where(ok, (w1 + w2) / den, 0)
        m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xs, q) - 1, 0, len(h) - 1)
    t = np.clip((q - xs[i]) / h[i], 0, 1)
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


class Curve:
    """一維平滑函數：保形插值後做高斯平滑，反光才會順。even0/even1 表示該端左右對稱（端點斜率為 0）。"""
    N = 4001

    def __init__(self, xs, ys, sigma=0.0, even0=False, even1=False):
        order = np.argsort(xs)
        xs, ys = np.asarray(xs, float)[order], np.asarray(ys, float)[order]
        self.a, self.b = xs[0], xs[-1]
        g = np.linspace(self.a, self.b, self.N)
        v = pchip(xs, ys, g)
        if sigma > 0:
            step = (self.b - self.a) / (self.N - 1)
            r = min(int(3.5 * sigma / step) + 1, self.N - 2)
            k = np.exp(-0.5 * (np.arange(-r, r + 1) * step / sigma) ** 2)
            k /= k.sum()
            left = v[1:r + 1][::-1] if even0 else 2 * v[0] - v[1:r + 1][::-1]
            right = v[-r - 1:-1][::-1] if even1 else 2 * v[-1] - v[-r - 1:-1][::-1]
            v = np.convolve(np.concatenate([left, v, right]), k, 'valid')
        self.v = v

    def __call__(self, q):
        q = np.asarray(q, float)
        t = np.clip((q - self.a) / (self.b - self.a), 0, 1) * (self.N - 1)
        i = np.clip(t.astype(int), 1, self.N - 3)
        f = t - i
        p0, p1, p2, p3 = self.v[i - 1], self.v[i], self.v[i + 1], self.v[i + 2]
        return p1 + 0.5 * f * (p2 - p0 + f * (2 * p0 - 5 * p1 + 4 * p2 - p3 + f * (3 * (p1 - p2) + p3 - p0)))


def bspline_basis(n, t):
    """n 個控制點、端點夾住的三次 B-spline 基底，回傳 (len(t), n)"""
    t = np.clip(np.asarray(t, float), 0, 1 - 1e-12)
    kn = np.concatenate([[0] * 3, np.linspace(0, 1, n - 2), [1] * 3])
    N = np.zeros((len(t), n + 3))
    j = np.clip(np.searchsorted(kn, t, 'right') - 1, 3, n - 1)
    N[np.arange(len(t)), j] = 1
    for p in range(1, 4):
        M = np.zeros_like(N)
        for i in range(n + 3 - p):
            d1, d2 = kn[i + p] - kn[i], kn[i + p + 1] - kn[i + 1]
            if d1 > 0:
                M[:, i] += (t - kn[i]) / d1 * N[:, i]
            if d2 > 0:
                M[:, i] += (kn[i + p + 1] - t) / d2 * N[:, i + 1]
        N = M
    return N[:, :n]


def sstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- 平面線條 ----------
def rounded(pts, r=0.0, closed=False, seg=6):
    """折線倒圓角。pts 的每點可寫 (x, y) 或 (x, y, 半徑)"""
    P = [(np.array(p[:2], float), p[2] if len(p) > 2 else r) for p in pts]
    out, n = [], len(P)
    for i, (p, rr) in enumerate(P):
        if not closed and i in (0, n - 1) or rr <= 0:
            out.append(p)
            continue
        a, b = P[i - 1][0] - p, P[(i + 1) % n][0] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        ang = math.acos(np.clip(a @ b, -1, 1))
        if ang > math.pi - 0.02:
            out.append(p)
            continue
        d = min(rr / math.tan(ang / 2), la * 0.48, lb * 0.48)
        p0, p1 = p + a * d, p + b * d
        for t in np.linspace(0, 1, seg + 1):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * p + t * t * p1)
    return np.array(out)


def smooth(pts, n=60, closed=False):
    """通過各點的平滑曲線（向心 Catmull-Rom）"""
    P = np.array([p[:2] for p in pts], float)
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    m = len(P) if closed else len(P) - 1
    out = []
    for i in range(m):
        p0, p1, p2, p3 = Q[i:i + 4]
        t1 = np.linalg.norm(p1 - p0) ** 0.5 + 1e-9
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5 + 1e-9
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5 + 1e-9
        k = max(3, int(round(n / m)))
        for t in np.linspace(t1, t2, k, endpoint=False):
            a1 = (t1 - t) / t1 * p0 + t / t1 * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / t2 * a1 + t / t2 * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(P[-1])
    return np.array(out)


def resample(P, step, closed=False):
    P = np.asarray(P, float)
    out = []
    n = len(P) if closed else len(P) - 1
    for i in range(n):
        a, b = P[i], P[(i + 1) % len(P)]
        k = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        for t in range(k):
            out.append(a + (b - a) * t / k)
    if not closed:
        out.append(P[-1])
    return np.array(out)


def inside(poly, pts):
    x, y = pts[:, 0], pts[:, 1]
    c = np.zeros(len(pts), bool)
    a, b = poly, np.roll(poly, -1, 0)
    for (x0, y0), (x1, y1) in zip(a, b):
        m = (y0 > y) != (y1 > y)
        if m.any():
            c[m] ^= x[m] < (x1 - x0) * (y[m] - y0) / (y1 - y0) + x0
    return c


def ribbon(P, w, closed=False):
    """把折線加寬成帶狀多邊形（板縫）"""
    P = np.asarray(P, float)
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
    n = np.stack([-t[:, 1], t[:, 0]], 1) * w / 2
    return P + n, P - n


# ---------- 參數曲面 ----------
class Patch:
    """f(p) 把 (N,2) 參數（約略公尺）變成 (N,3) 座標；法線用差分求得"""

    def __init__(self, f, box, flip=False, res=(160, 60)):
        self.f, self.box, self.flip = f, box, flip
        us = np.linspace(box[0], box[1], res[0])
        vs = np.linspace(box[2], box[3], res[1])
        U, V = np.meshgrid(us, vs, indexing='ij')
        self.gp = np.stack([U.ravel(), V.ravel()], 1)
        self.gx = f(self.gp)

    def clip(self, p):
        q = p.copy()
        q[:, 0] = np.clip(q[:, 0], self.box[0], self.box[1])
        q[:, 1] = np.clip(q[:, 1], self.box[2], self.box[3])
        return q

    def d(self, p, k, e=1.5e-3):
        a, b = p.copy(), p.copy()
        a[:, k] -= e
        b[:, k] += e
        a, b = self.clip(a), self.clip(b)
        return (self.f(b) - self.f(a)) / np.maximum(b[:, k] - a[:, k], 1e-9)[:, None]

    def normal(self, p):
        n = np.cross(self.d(p, 0), self.d(p, 1))
        ln = np.linalg.norm(n, axis=1)
        bad = ln < 1e-9
        if bad.any():
            c = np.array([[(self.box[0] + self.box[1]) / 2, (self.box[2] + self.box[3]) / 2]])
            q = p[bad] + (c - p[bad]) * 0.01
            n[bad] = np.cross(self.d(q, 0), self.d(q, 1))
            ln = np.linalg.norm(n, axis=1)
        n /= ln[:, None] + 1e-12
        return -n if self.flip else n

    def inv(self, axes, target, mask=None):
        """由兩個座標（例如側視圖的 x,z）反求參數；mask 限制搜尋範圍"""
        T = np.asarray(target, float)
        ax = list(axes)
        gx, gp = self.gx, self.gp
        if mask is not None:
            m = mask(gx)
            gx, gp = gx[m], gp[m]
        d2 = ((T[:, None, :] - gx[None][:, :, ax]) ** 2).sum(2)
        p = gp[d2.argmin(1)].copy()
        for _ in range(12):
            r = T - self.f(p)[:, ax]
            J0, J1 = self.d(p, 0)[:, ax], self.d(p, 1)[:, ax]
            a, b, c = (J0 * J0).sum(1) + 1e-6, (J0 * J1).sum(1), (J1 * J1).sum(1) + 1e-6
            g0, g1 = (J0 * r).sum(1), (J1 * r).sum(1)
            det = a * c - b * b + 1e-12
            s = np.stack([(c * g0 - b * g1) / det, (a * g1 - b * g0) / det], 1)
            p = self.clip(p + np.clip(s, -0.08, 0.08))
        return p


class Part:
    """網格片：頂點、面、每頂點法線"""

    def __init__(self, v, f, n):
        self.v, self.f, self.n = np.asarray(v, float).reshape(-1, 3), list(f), np.asarray(n, float).reshape(-1, 3)

    def mirrored(self):
        s = np.array([1, -1, 1])
        return Part(self.v * s, [tuple(reversed(f)) for f in self.f], self.n * s)

    def __add__(self, o):
        k = len(self.v)
        return Part(np.vstack([self.v, o.v]), self.f + [tuple(i + k for i in f) for f in o.f], np.vstack([self.n, o.n]))

    def both(self):
        return self + self.mirrored()


def flange(v, tris, n, depth, lip=0.0011, skip=None):
    """板件邊緣往內折：先一小圈圓角再往內，光線打到邊緣才會有細亮線"""
    v, n = np.asarray(v), np.asarray(n)
    cnt = {}
    for t in tris:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            cnt[(a, b)] = 1
    edges = [(a, b) for (a, b) in cnt if (b, a) not in cnt and not (skip is not None and skip(v[a]) and skip(v[b]))]
    if not edges:
        return Part(v, tris, n)
    acc = {}
    for a, b in edges:
        d = v[b] - v[a]
        t = np.cross(d, n[a])
        t /= np.linalg.norm(t) + 1e-12
        for i in (a, b):
            acc[i] = acc.get(i, 0) + t
    ids = {}
    V, N, F = [v], [n], list(tris)
    base = len(v)
    rows = []
    for i, t in acc.items():
        t = t / (np.linalg.norm(t) + 1e-12)
        ids[i] = base + len(rows) * 4
        nn = n[i]
        rows.append((np.array([v[i], v[i] + t * lip - nn * lip, v[i] + t * lip - nn * lip, v[i] + t * lip - nn * depth]),
                     np.array([nn, (nn + 2 * t) / np.linalg.norm(nn + 2 * t), t, t])))
    V.append(np.vstack([r[0] for r in rows]))
    N.append(np.vstack([r[1] for r in rows]))
    for a, b in edges:
        ia, ib = ids[a], ids[b]
        F.append((ia + 1, ib + 1, ib, ia))
        F.append((ia + 3, ib + 3, ib + 2, ia + 2))
    return Part(np.vstack(V), F, np.vstack(N))


def cut(patch, regions, gaps=(), step=0.03, box=None, rows=None, fine=0):
    """把曲面依線條切成板件。
    regions：[(名稱, 參數平面多邊形)]，後面的蓋過前面；gaps：[(折線, 寬度, 是否封閉)]。回傳 {名稱: (參數點, 三角形)}"""
    x0, x1, y0, y1 = box or patch.box
    nu, nv = max(2, int((x1 - x0) / step)), max(2, int((y1 - y0) / step))
    us = np.linspace(x0, x1, nu + 1)
    vs = rows if rows is not None else np.linspace(y0, y1, nv + 1)
    P = [np.array([(u, w) for u in us for w in vs])]
    if fine:                                                        # 法線轉得快的格子加密，漆面倒影才會是順的弧線
        for lv in (2, 4):
            h = np.array([(x1 - x0) / nu, (y1 - y0) / nv]) / lv
            g = np.stack(np.meshgrid(x0 + (np.arange(nu * lv) + .5) * h[0], y0 + (np.arange(nv * lv) + .5) * h[1], indexing='ij'), -1).reshape(-1, 2)
            t = np.maximum(*(np.degrees(np.arccos(np.clip((patch.normal(patch.clip(g + d)) * patch.normal(patch.clip(g - d))).sum(1), -1, 1))) for d in (np.array([h[0], 0]), np.array([0, h[1]]))))
            P[0] = np.vstack([P[0], g[t > fine]])
    E, k = [], len(P[0])

    def line(L, closed):
        nonlocal k
        L = np.clip(L, [x0, y0], [x1, y1])
        keep = np.ones(len(L), bool)
        keep[1:] = np.linalg.norm(np.diff(L, axis=0), axis=1) > 2e-5
        L = L[keep]
        P.append(L)
        m = len(L)
        E.extend((k + i, k + (i + 1) % m) for i in range(m if closed else m - 1))
        k += m

    line(np.array([(u, y0) for u in us] + [(x1, w) for w in vs[1:]] + [(u, y1) for u in us[::-1][1:]] + [(x0, w) for w in vs[::-1][1:-1]]), True)
    for _, poly in regions:
        if poly is not None:
            line(poly, True)
    gp = []
    for L, w, closed in gaps:
        a, b = ribbon(L, w, closed)
        if closed:
            line(a, True)
            line(b, True)
            gp.append((a, b))
        else:
            q = np.vstack([a, b[::-1]])
            line(q, True)
            gp.append((q, None))
    P0 = P[0]
    P = np.vstack(P)
    # 格點離切線太近會產生細長三角形，先拿掉
    grid_n = len(P0)
    L = P[grid_n:]
    keep = np.ones(len(P), bool)
    cell = step * 0.35
    H = {}
    for q in L:
        H.setdefault((int(q[0] // cell), int(q[1] // cell)), []).append(q)
    for i in range(grid_n):
        cx, cy = int(P[i, 0] // cell), int(P[i, 1] // cell)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for q in H.get((cx + a, cy + b), ()):
                    if abs(q[0] - P[i, 0]) + abs(q[1] - P[i, 1]) < cell:
                        keep[i] = False
    remap = np.cumsum(keep) - 1
    r = delaunay_2d_cdt([Vector(p) for p in P[keep]], [(int(remap[a]), int(remap[b])) for a, b in E], [], 1, 1e-7)
    vp = np.array([tuple(q) for q in r[0]])
    tri = np.array(r[2])
    a, b, c = vp[tri[:, 0]], vp[tri[:, 1]], vp[tri[:, 2]]
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    tri[ar < 0] = tri[ar < 0][:, ::-1]
    tri = tri[np.abs(ar) > 1e-10]
    cen = vp[tri].mean(1)
    lab = np.zeros(len(tri), int)
    names = ['base']
    for name, poly in regions:
        if name not in names:
            names.append(name)
        lab[inside(poly, cen) if poly is not None else np.ones(len(cen), bool)] = names.index(name)
    for a, b in gp:
        m = inside(a, cen)
        if b is not None:
            m ^= inside(b, cen)
        lab[m] = -1
    out = {}
    for i, nm in enumerate(names):
        t = tri[lab == i]
        if len(t):
            ids, inv = np.unique(t, return_inverse=True)
            out[nm] = (vp[ids], inv.reshape(-1, 3))
    return out


def skin(patch, piece, offset=0.0, depth=0.012, lip=0.0011, center=True, disp=None):
    """把切好的板件放回曲面：offset 為沿法線的內外偏移"""
    p, tri = piece
    v, n = patch.f(p), patch.normal(p)
    if center:
        m = np.abs(v[:, 1]) < 2e-4
        v[m, 1] = 0
        n[m, 1] = 0
        n /= np.linalg.norm(n, axis=1)[:, None]
    v = v + n * offset
    T = [tuple(int(i) for i in t) for t in tri]
    if len(T):
        a, b, c = v[tri[0]]
        if np.cross(b - a, c - a) @ n[tri[0][0]] < 0:
            T = [t[::-1] for t in T]
    if depth:
        return flange(v, T, n, depth, lip, (lambda q: abs(q[1]) < 1e-6) if center else None)
    return Part(v, T, n)


# ---------- Blender 物件 ----------
def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, coat=0.0, coat_rough=0.03, alpha=1.0, emit=None, power=0.0, trans=0.0, ior=1.45, spec=0.5):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    s = b.inputs
    s['Base Color'].default_value = (*color, 1)
    s['Roughness'].default_value = rough
    s['Metallic'].default_value = metal
    s['Coat Weight'].default_value = coat
    s['Coat Roughness'].default_value = coat_rough
    s['Alpha'].default_value = alpha
    s['IOR'].default_value = ior
    s['Specular IOR Level'].default_value = spec
    s['Transmission Weight'].default_value = trans
    if emit:
        s['Emission Color'].default_value = (*emit, 1)
        s['Emission Strength'].default_value = power
    m.diffuse_color = (*color, alpha)
    MATS[name] = m
    return m


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def obj(name, part, material, parent=None, collection='車身', uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in part.v], [], part.f)
    me.update()
    if part.n is not None and len(part.n) == len(part.v):
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([tuple(q) for q in part.n])
    me.materials.append(MATS[material] if isinstance(material, str) else material)
    if uv is not None:
        lay = me.uv_layers.new(name='UVMap')
        q = uv(np.array([part.v[l.vertex_index] for l in me.loops]))
        lay.data.foreach_set('uv', np.asarray(q, 'f').ravel())
    o = bpy.data.objects.new(name, me)
    coll(collection).objects.link(o)
    if parent:
        attach(o, parent)
    return o


def attach(o, parent):
    o.parent = parent
    o.matrix_parent_inverse = parent.matrix_world.inverted()


def empty(name, loc=(0, 0, 0), collection='車身', parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.1
    coll(collection).objects.link(e)
    e.location = loc
    bpy.context.view_layer.update()
    if parent:
        attach(e, parent)
        bpy.context.view_layer.update()
    return e
