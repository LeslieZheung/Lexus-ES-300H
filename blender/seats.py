"""座椅：依官網 360 度環景與實車照片的裁片、車縫線重建（煥映白豪華皮革）。

quilt()：在「寬度 × 弧長」的平面上畫輪廓、車縫線與打洞裁片，用限制式三角化切開後再包到座椅曲線上，
所以裁片邊界與縫線都是銳利的，不靠貼圖硬畫。"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

from core import MATS, attach, coll, empty, inside, resample, rounded, smooth, sstep
from kit import box, loft, prism, rot, tube

PER = .020


def sym(half):
    """右半邊折線（y≥0，由中線開始到中線結束）→ 左右對稱的封閉輪廓"""
    H = np.asarray(half, float)
    L = H[::-1] * [-1, 1]
    if abs(H[-1, 0]) < 1e-9:
        L = L[1:]
    if abs(H[0, 0]) < 1e-9:
        L = L[:-1]
    return np.vstack([H, L])


def both(line):
    a = np.asarray(line, float)
    return [a, a * [-1, 1]]


def dist(P, L, closed=False):
    a = np.asarray(L, float)
    b = np.roll(a, -1, 0) if closed else a[1:]
    a = a if closed else a[:-1]
    d = b - a
    q = np.maximum((d ** 2).sum(1), 1e-12)
    t = np.clip(((P[:, None] - a[None]) * d[None]).sum(2) / q, 0, 1)
    return np.linalg.norm(P[:, None] - (a[None] + t[..., None] * d[None]), axis=2).min(1)


def offset(L, w, closed):
    a = np.asarray(L, float)
    t = np.roll(a, -1, 0) - np.roll(a, 1, 0) if closed else np.gradient(a, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    return a + np.stack([-t[:, 1], t[:, 0]], 1) * w


def quilt(name, spine, outline, parent, seams=(), panels=(), raised=(), crown=None, base='皮革', R=.040, back=.05, step=.022, side=1, y0=0, shrink=.965):
    """seams=[(折線, 深度, 半寬)]；panels=[(封閉多邊形, 材質)]；raised=[(封閉多邊形, 高度, 過渡寬)]；crown(y,s)=離中心曲線的厚度"""
    C = smooth(spine, 90, False)
    sl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    g = np.gradient(C, axis=0)
    g /= np.linalg.norm(g, axis=1)[:, None]
    O = resample(smooth(outline, 160, True), step * .7, True)
    if (O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1]).sum() < 0:
        O = O[::-1]
    P, E, n = [O], [(i, (i + 1) % len(O)) for i in range(len(O))], len(O)
    soft = []

    def add(L, closed):
        nonlocal n
        L = resample(L, step * .8, closed)
        P.append(L)
        E.extend((n + i, n + (i + 1) % len(L)) for i in range(len(L) if closed else len(L) - 1))
        n += len(L)
        return L
    S = []
    for L, d, w in seams:
        L = add(L, False)
        S.append((L, d, w))
        for k in (.9, 2.0):
            soft += [offset(L, k * w, False), offset(L, -k * w, False)]
    Q = [(add(p, True), m) for p, m in panels]
    U = []
    for p, h, w in raised:
        p = add(p, True)
        U.append((p, h, w))
        soft += [offset(p, w, True), offset(p, -w * .5, True)]
    for k in (.08, .28, .58, .95):
        soft.append(offset(O, R * k, True))
    # 內部格點
    lo, hi = O.min(0), O.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step))
    G = np.stack([gx.ravel() + (np.arange(gx.size) // gx.shape[1] % 2) * step * .5, gy.ravel()], 1)
    hard = np.vstack(P)
    F = np.vstack(soft)
    F = F[inside(O, F) & (dist(F, O, True) > .0022)]
    k = np.min(np.linalg.norm(F[:, None] - hard[None], axis=2), 1) > .0022
    F = F[k]
    keepers = np.vstack([hard, F])
    G = G[inside(O, G) & (dist(G, O, True) > R)]
    G = G[np.min(np.linalg.norm(G[:, None] - keepers[None], axis=2), 1) > step * .45] if len(G) else G
    A = np.vstack([hard, F, G])
    r = delaunay_2d_cdt([Vector(p) for p in A], E, [], 1, 1e-6)
    V = np.array([tuple(q) for q in r[0]])
    T = np.array(r[2])
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    T[ar < 0] = T[ar < 0][:, ::-1]
    cen = V[T].mean(1)
    T = T[(np.abs(ar) > 1e-9) & inside(O, cen)]
    cen = V[T].mean(1)
    # 厚度：邊緣圓角 × 隆起 − 縫線凹溝
    D = dist(V, O, True)
    roll = np.sqrt(np.maximum(0, 1 - (1 - np.clip(D / R, 0, 1)) ** 2))
    H = np.array([crown(abs(y), s) for y, s in V]) if crown else np.full(len(V), .05)
    for p, h, w in U:
        H = H + h * inside(p, V) * np.array([sstep(0, w, d) for d in dist(V, p, True)])
    for L, d, w in S:
        H = H - d * np.exp(-(dist(V, L) / w) ** 2)
    off = H * roll - .004 * (1 - roll)

    def world(ys, o):
        s = np.clip(ys[:, 1], 0, sl[-1])
        c = np.stack([np.interp(s, sl, C[:, 0]), np.interp(s, sl, C[:, 1])], 1)
        t = np.stack([np.interp(s, sl, g[:, 0]), np.interp(s, sl, g[:, 1])], 1)
        nn = np.stack([t[:, 1], -t[:, 0]], 1) * side
        c = c + nn * o[:, None] + t * (ys[:, 1] - s)[:, None]
        return np.stack([c[:, 0], ys[:, 0] + y0, c[:, 1]], 1)
    W = world(V, off)
    # 邊界往後收：找出輪廓點對應的頂點
    key = {(round(p[0], 5), round(p[1], 5)): i for i, p in enumerate(V)}
    ring = [key.get((round(p[0], 5), round(p[1], 5))) for p in O]
    ring = [i if i is not None else int(np.argmin(np.linalg.norm(V - p, axis=1))) for i, p in zip(ring, O)]
    m = O.mean(0)
    X, faces, mats = [W], [tuple(t) for t in T], []
    lab = np.zeros(len(T), int)
    names = [base]
    for p, mt in Q:
        if mt not in names:
            names.append(mt)
        lab[inside(p, cen)] = names.index(mt)
    mats = list(lab)
    prev, cnt = ring, len(W)
    for f, q in ((.35, 1.0), (.8, .5 + shrink / 2), (1.0, shrink)):
        Y = m + (O - m) * q
        X.append(world(Y, np.full(len(Y), -.004 - back * f)))
        cur = list(range(cnt, cnt + len(Y)))
        for i in range(len(O)):
            j = (i + 1) % len(O)
            faces.append((prev[j], prev[i], cur[i], cur[j]))
            mats.append(0)
        prev, cnt = cur, cnt + len(Y)
    X = np.vstack(X)
    # 車寬 y 與弧長 s 的朝向依 side 而定：讓法線朝外
    t0 = np.array([X[i] for i in faces[len(T) // 2][:3]])
    nz = np.cross(t0[1] - t0[0], t0[2] - t0[0])
    ref = world(np.array([[0, sl[-1] * .5]]), np.array([.1]))[0] - world(np.array([[0, sl[-1] * .5]]), np.array([0.]))[0]
    sgn = sum(np.sign(np.cross(X[f[1]] - X[f[0]], X[f[2]] - X[f[0]]) @ ref) for f in faces[:len(T):7])
    if sgn < 0:
        faces = [f[::-1] for f in faces]
    # 頂點法線先整片算好，再依材質拆開，裁片交界的光影才會連續
    N = np.zeros_like(X)
    for f in faces:
        q = X[list(f)]
        nn = np.cross(q[1] - q[0], q[2] - q[0]) if len(f) == 3 else np.cross(q[2] - q[0], q[3] - q[1])
        for i in f:
            N[i] += nn
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    full = np.vstack([V, np.zeros((len(X) - len(V), 2))])
    full[len(V):, 0] = X[len(V):, 1] - y0
    full[len(V):, 1] = X[len(V):, 2]
    out = []
    mats = np.array(mats)
    for i, mt in enumerate(names):
        fs = [faces[j] for j in np.nonzero(mats == i)[0]]
        if not fs:
            continue
        ids = sorted({v for f in fs for v in f})
        mp = {v: q for q, v in enumerate(ids)}
        me = bpy.data.meshes.new(name if i == 0 else f'{name}_{mt}')
        me.from_pydata([tuple(X[v]) for v in ids], [], [[mp[v] for v in f] for f in fs])
        me.update()
        me.shade_smooth()
        me.normals_split_custom_set_from_vertices([tuple(N[v]) for v in ids])
        me.materials.append(MATS[mt])
        lay = me.uv_layers.new(name='UVMap')
        lay.data.foreach_set('uv', np.array([full[ids[l.vertex_index]] / (PER * 4) for l in me.loops], 'f').ravel())
        o = bpy.data.objects.new(me.name, me)
        coll('車室').objects.link(o)
        attach(o, parent)
        out.append(o)
    return out


def head(name, parent, y, z0, z1, W, front, rear, seam, mat='皮革', cup=0., n=20):
    """頭枕：逐層的切面。W／front／rear 都是 h∈[0,1] 的函數；seam＝縫線位置（佔半寬比例）"""
    R = []
    hs = np.concatenate([np.linspace(0, .10, 5), np.linspace(.18, .86, n), 1 - .14 * (1 - np.sin(np.linspace(0, math.pi / 2, 7))) + 0])
    for h in hs:
        w, xf, xr = W(h), front(h), rear(h)
        e = min(h / .10, (1 - h) / .14, 1)
        q = math.sqrt(max(0, 1 - (1 - e) ** 2))
        c = (xf + xr) / 2
        k = .30 + .70 * q
        xf, xr, w = c + (xf - c) * k, c + (xr - c) * k, w - .030 * (1 - q)
        cu = cup * q
        H = [(xf, 0), (xf + cu * .1, .30 * w), (xf + cu * .5, seam * w - .009), (xf + cu * .5 - .0042 * q, seam * w), (xf + cu * .6 - .001, seam * w + .009),
             (xf + cu - .010, .86 * w), (xf + cu - .030, .985 * w), (c - .005, w), (xr + .018, .93 * w), (xr + .003, .70 * w), (xr, .35 * w), (xr, 0)]
        H = np.array([(a, b) for a, b in H])
        ring = np.vstack([H, H[1:-1][::-1] * [1, -1]])
        ring = smooth(ring, len(ring) * 3, True)
        z = z0 + (z1 - z0) * h
        R.append([(a, b + y, z) for a, b in ring])
    return loft(name, R, mat, angle=70, parent=parent, collection='車室')


BK = [(-.150, .50), (-.205, .66), (-.268, .86), (-.345, 1.075)]


def seat_front(name, y, par, belt=1):
    e = empty(name, (0, y, 0), '車室', par)
    bpy.context.view_layer.update()
    k = dict(parent=e, collection='車室')
    perf = '皮革打洞'
    # ---- 椅墊 ----
    out = sym([(0, 0), (.150, 0), (.215, .008), (.246, .045), (.258, .15), (.262, .30), (.254, .43), (.225, .505), (.150, .528), (0, .534)])
    U = [(.170, 0), (.166, .12), (.163, .28), (.156, .40), (.147, .54)]
    u = smooth(U, 30)
    um = lambda s: float(np.interp(s, u[:, 1], u[:, 0]))
    ins = sym([(0, .062)] + [(um(s) - .001, s) for s in np.linspace(.066, .362, 12)] + [(0, .366)])
    seams = [(l, .0075, .0055) for l in both(u)]
    seams += [(np.array([(-um(s), s), (0, s + b), (um(s), s)]), .006, .005) for s, b in ((.062, 0), (.205, .004), (.366, .006))]
    seams += [(l, .004, .004) for l in both(smooth([(.236, .035), (.243, .16), (.246, .30), (.238, .43), (.205, .50)], 30))]
    cr = lambda a, s: .060 + .010 * s / .5 + .030 * float(sstep(.145, .215, a) * (1 - sstep(.34, .50, s))) * float(sstep(0, .08, s)) - .006 * float(1 - sstep(.05, .16, a))
    quilt(name + '_椅墊', [(-.115, .515), (.06, .535), (.24, .560), (.340, .566), (.386, .553), (.412, .515)], out, e, seams, [(ins, perf)], [], cr, R=.050, back=.055, side=-1, y0=y)
    # ---- 椅背 ----
    out = sym([(0, 0), (.150, 0), (.212, .018), (.236, .08), (.256, .18), (.268, .28), (.262, .38), (.244, .46), (.226, .53), (.186, .583), (.110, .603), (0, .607)])
    bib = sym([(0, .232), (.055, .236), (.098, .258), (.128, .312), (.160, .395), (.190, .460), (.205, .520), (.196, .580), (.120, .640), (0, .640)])
    bib = resample(smooth(bib, 120, True), .016, True)
    inn = sym([(0, .254), (.050, .257), (.084, .277), (.110, .325), (.137, .405), (.158, .470), (.160, .530), (.146, .640), (0, .640)])
    inn = resample(smooth(inn, 110, True), .016, True)
    bs = smooth([(.140, 0), (.152, .09), (.160, .19), (.176, .29), (.203, .38), (.236, .45), (.262, .50)], 40)
    bm = lambda s: float(np.interp(s, bs[:, 1], bs[:, 0]))
    low = sym([(0, .012)] + [(bm(s), s) for s in np.linspace(.014, .43, 16)] + [(0, .45)])
    cut_ = lambda L: np.array([p for p in L if inside(out, np.array([p]))[0]])
    seams = [(cut_(l), .0085, .006) for l in both(bs)]
    seams += [(np.array([(-bm(.125), .125), (0, .122), (bm(.125), .125)]), .007, .0055)]
    top = [p for p in inn if p[1] < .60]
    i0 = int(np.argmax([np.linalg.norm(np.subtract(top[i], top[i - 1])) for i in range(len(top))]))
    seams += [(np.array(top[i0:] + top[:i0]), .0045, .0045)]
    seams += [(l, .0035, .010) for l in both([(.046, .262), (.050, .40), (.058, .598)])]
    seams += [(l, .004, .004) for l in both(smooth([(.196, .03), (.222, .12), (.240, .22), (.247, .32), (.236, .42)], 30))]

    def cr(a, s):
        b = float(sstep(.140, .215, a) * sstep(0, .10, s) * (1 - sstep(.34, .50, s)))
        return .060 - .016 * s / .6 + .040 * b + .006 * math.exp(-((s - .17) / .10) ** 2) * (1 - b)
    quilt(name + '_椅背', BK, out, e, seams, [(low, perf), (bib, '皮革'), (inn, perf)], [(bib, .0125, .012)], cr, R=.046, back=.052, side=1, y0=y)
    # ---- 椅背後殼：外圈皮革包邊、中間深色硬殼與置物袋 ----
    shell = sym([(0, .030), (.140, .030), (.196, .050), (.214, .12), (.232, .25), (.234, .36), (.216, .455), (.186, .520), (.135, .556), (.060, .566), (0, .566)])
    ridge = [(-.190, .055), (-.198, .20), (-.202, .33), (-.190, .43), (-.158, .497), (-.112, .527), (-.082, .512), (-.055, .505), (0, .505)]
    ridge = np.vstack([smooth(ridge, 50), (smooth(ridge, 50) * [-1, 1])[::-1][1:]])
    pocket = np.array([(-.199, .235), (0, .228), (.199, .235)])
    pk = np.vstack([[(-.196, .05)], pocket * [.98, 1], [(.196, .05), (0, .036)]])
    quilt(name + '_背殼', [(a - .046, b) for a, b in BK], shell, e, [(ridge, .0065, .0055), (smooth(pocket, 16), .0075, .0040)], [], [(resample(pk, .02, True), .0065, .010)],
          lambda a, s: .022 - .010 * (a / .23) ** 2, base='內裝軟質', R=.026, back=.024, step=.028, side=-1, y0=y)
    # ---- 頭枕：前緣近乎垂直、後緣斜收 ----
    ip = lambda xs, ys: (lambda h: float(np.interp(h, xs, ys)))
    t = np.linspace(0, 1, 40)
    sm = lambda xs, ys: ip(t, np.interp(t, *smooth(list(zip(xs, ys)), 40).T))
    head(name + '_頭枕', e, y, 1.040, 1.322, sm([0, .15, .35, .6, .82, 1], [.126, .142, .137, .112, .086, .070]),
         sm([0, .3, .65, 1], [-.292, -.288, -.296, -.318]), sm([0, .2, .5, .8, 1], [-.402, -.412, -.398, -.378, -.366]), .56, cup=-.012)
    # ---- 座椅底座、側飾板、電動調整鈕、滑軌 ----
    side = rounded([(-.235, .455, .03), (-.215, .560, .03), (-.120, .560, .05), (-.020, .492, .10), (.200, .500, .08), (.365, .527, .02), (.388, .470, .03), (.350, .395, .02), (-.150, .395, .04)], 0, True)
    for s in (1, -1):
        a, b = y + s * .222, y + s * .276
        prism(name + f'_側飾板{s}', side, min(a, b), max(a, b), '內裝深色', 'xz', .012, 3, **k)
    b = y + belt * .282
    box(name + '_調整鈕凹槽', (.170, b - belt * .007, .452), (.250, .008, .062), '內裝軟質', .006, 3, **k)
    box(name + '_調整鈕1', (.225, b, .450), (.098, .016, .024), '內裝亮黑', .007, 3, rot=rot('Y', -2), **k)
    box(name + '_調整鈕2', (.135, b, .456), (.022, .016, .052), '內裝亮黑', .007, 3, rot=rot('Y', 12), **k)
    box(name + '_腰靠鈕', (.075, b, .455), (.036, .014, .036), '內裝亮黑', .012, 3, **k)
    box(name + '_底座', (.08, y, .440), (.46, .43, .10), '內裝深色', .02, 2, **k)
    for s in (1, -1):
        box(name + f'_滑軌{s}', (.08, y + s * .17, .372), (.56, .034, .030), '內裝深色', .004, **k)
    yb = y - belt * .286
    box(name + '_扣座', (-.085, yb, .588), (.040, .024, .100), '內裝深色', .007, 3, rot=rot('Y', -18), **k)
    box(name + '_扣鈕', (-.101, yb, .640), (.026, .016, .007), '警示紅', .002, rot=rot('Y', -18), **k)
    box(name + '_標籤', (-.205, y + belt * .243, .600), (.030, .004, .016), '內裝深色', .001, rot=rot('Y', 18), **k)
    return e


def seat_rear(par):
    e = empty('後座椅', (0, 0, 0), '車室', par)
    k = dict(parent=e, collection='車室')
    perf = '皮革打洞'
    # ---- 椅墊（整張，中間與兩側以縫線分開）----
    out = sym([(0, 0), (.50, 0), (.625, .010), (.668, .06), (.684, .18), (.686, .42), (.672, .525), (.600, .572), (.40, .582), (0, .584)])
    mid = smooth([(.178, 0), (.200, .08), (.222, .18), (.214, .30), (.182, .40), (.170, .583)], 40)
    osd = smooth([(.590, .012), (.597, .16), (.602, .32), (.598, .46), (.580, .565)], 34)
    m1 = lambda s: float(np.interp(s, mid[:, 1], mid[:, 0]))
    o1 = lambda s: float(np.interp(s, osd[:, 1], osd[:, 0]))
    ins = [(m1(s) + .034, s) for s in np.linspace(.075, .372, 12)] + [(o1(s) - .030, s) for s in np.linspace(.372, .075, 12)]
    P, seams = [], []
    for s in (1, -1):
        q = np.array(ins) * [s, 1]
        P.append((q, perf))
        seams += [(mid * [s, 1], .0095, .006), (osd * [s, 1], .0055, .005), (np.vstack([q, q[:1]]), .0050, .0050)]
        seams += [(np.array([(s * (m1(c) + .034), c), (s * .41, c + .005), (s * (o1(c) - .03), c)]), .0050, .0050) for c in (.215,)]
    cr = lambda a, s: .068 + .008 * float(sstep(.57, .63, a)) - .007 * math.exp(-((a - .41) / .11) ** 2) * float(sstep(.02, .10, s) * (1 - sstep(.34, .46, s))) + .004 * float(1 - sstep(.10, .20, a))
    quilt('後座椅墊', [(-1.165, .500), (-1.00, .512), (-.82, .538), (-.680, .552), (-.622, .540), (-.592, .497)], out, e, seams, P, [], cr, R=.050, back=.085, step=.032, side=-1, shrink=.985)
    # ---- 椅背 ----
    out = sym([(0, 0), (.50, 0), (.640, .012), (.678, .07), (.688, .20), (.684, .36), (.655, .470), (.590, .540), (.500, .572), (.30, .580), (0, .574)])
    gap = np.array([(.166, 0), (.168, .20), (.166, .40), (.160, .577)])
    bib = smooth([(.168, .372), (.215, .372), (.27, .346), (.34, .330), (.41, .326), (.48, .333), (.545, .355), (.60, .398), (.655, .455)], 46)
    b1 = lambda a: float(np.interp(a, bib[:, 0], bib[:, 1]))
    w1 = smooth([(.262, b1(.262)), (.238, .43), (.226, .50), (.222, .579)], 18)
    w2 = smooth([(.572, b1(.572)), (.575, .45), (.556, .51), (.520, .567)], 18)
    osd = smooth([(.585, 0), (.598, .12), (.606, .25), (.606, b1(.606))], 24)
    seams, P = [], []
    for s in (1, -1):
        seams += [(gap * [s, 1], .0130, .0065), (bib * [s, 1], .0085, .006), (w1 * [s, 1], .0045, .0045), (w2 * [s, 1], .0045, .0045), (osd * [s, 1], .0065, .0055)]
        seams += [(np.array([(s * .168, .062), (s * .41, .058), (s * .592, .066)]), .006, .005)]
        lowr = [(.172, .066), (.41, .062), (.590, .070)] + [(float(np.interp(c, osd[:, 1], osd[:, 0])) - .002, c) for c in np.linspace(.09, .37, 8)] + [tuple(p) for p in bib[::-1] if .172 < p[0] < .60]
        P.append((np.array(lowr) * [s, 1], perf))
        for a, b in ((w1, None), (w2, None)):
            pass
    seams += [(np.array([(-.165, c), (0, c + .002), (.165, c)]), .0055, .0042) for c in (.062, .408, .430)]

    def cr(a, s):
        c = .056 - .010 * s / .6 + .022 * float(sstep(.575, .640, a) * (1 - sstep(.36, .50, s)))
        c += .007 * float(sstep(b1(min(max(a, .168), .655)), b1(min(max(a, .168), .655)) + .03, s)) * float(a > .168)
        return c + .008 * float(1 - sstep(.150, .168, a))
    quilt('後座椅背', [(-1.150, .50), (-1.215, .66), (-1.300, .86), (-1.385, 1.040)], out, e, seams, P, [], cr, R=.046, back=.06, step=.032, side=1, shrink=.985)
    # ---- 頭枕：兩側寬、中間低 ----
    c_ = lambda v: (lambda h: v)
    for s, n in ((1, '左'), (-1, '右')):
        head(f'後座頭枕{n}', e, s * .400, 1.030, 1.196, lambda h: .122 + .016 * h, lambda h: -1.318 - .030 * h, lambda h: -1.412 - .018 * h, .60, cup=.012)
        # 安全帶扣、ISOFIX 蓋、束帶扣
        for i, (a, d) in enumerate(((.292, 0), (.528, 0))):
            box(f'後座ISOFIX蓋{n}{i}', (-1.112, s * a, .592), (.006, .040, .050), '皮革', .004, 2, rot=rot('Y', 22), **k)
            tube(f'後座ISOFIX圈{n}{i}', [(-1.107 + .008 * math.sin(q) * -.4, s * a + .009 * math.cos(q), .592 + .009 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 17)[:-1]], .0012, '內裝深色', 5, closed=True, **k)
    head('後座頭枕中', e, 0, 1.012, 1.118, lambda h: .118 + .004 * h, lambda h: -1.312 - .018 * h, lambda h: -1.392 - .012 * h, .97, cup=0)
    box('後座扶手標籤', (-1.3125, .118, .985), (.0035, .030, .038), '內裝深色', .001, rot=rot('Y', 23), **k)
    for i, (a, w) in enumerate(((.185, 1), (-.185, 2))):
        for j in range(w):
            yy = a + (j - (w - 1) / 2) * .030
            box(f'後座扣座{i}{j}', (-1.062, yy, .606), (.030, .024, .050), '內裝深色', .006, 3, rot=rot('Y', -34), **k)
            box(f'後座扣鈕{i}{j}', (-1.0735, yy, .6300), (.021, .015, .006), '警示紅', .002, rot=rot('Y', -34), **k)
    # ---- 座墊下方深色飾板 ----
    prism('後座底座', rounded([(-1.16, .335), (-.640, .335, .02), (-.612, .470, .02), (-1.16, .480)], 0, True), -.672, .672, '內裝深色', 'xz', .012, 3, **k)
    return e
