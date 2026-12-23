"""外觀：照官網側視圖、正面照的量測點，把曲面切成板件、燈具、車窗與飾條。"""
import math

import numpy as np

import surfaces as S
from core import Part, Patch, attach, cut, empty, mat, obj, resample, ribbon, rounded, skin, smooth, sstep

BELT, HOOD, GREEN = S.BELT, S.HOOD, S.GREEN
GAP = .0036
FINE = 2.2     # 一格內法線轉超過幾度就加密
SEAM = []      # 板縫中心線，給網頁畫連續細線


def _iter(patch, conv, axes, mask):
    y = np.full(1, .9)
    for _ in range(4):
        T = conv(y)
        p = patch.inv(axes, T, mask)
        y = patch.f(p)
    return p


def bs(pts, patch=BELT):
    """官網側視圖像素 → 曲面參數（含鏡頭透視修正）"""
    P = np.asarray(pts, float)
    m = (lambda g: g[:, 1] > .45) if patch is BELT else (lambda g: (g[:, 1] > .52))

    def conv(q):
        k = (5.288 - .198 * (q[:, 1] if q.ndim == 2 else .9)) * 1e-3
        return np.stack([(P[:, 0] - 594) * k - .064, 1.307 + (114.4 - P[:, 1]) * k], 1)
    return _iter(patch, conv, (0, 2), m)


# 進氣壩兩側菱形的中心（官網正面照像素）：外排 4、中排 3、內排 4
GEM = [(147.4, 425.9), (137.9, 442.1), (127.8, 458.5), (118.0, 474.4), (161.4, 435.3), (151.9, 451.3), (142.5, 467.0), (178.4, 427.2), (168.0, 444.7), (158.0, 460.8), (147.9, 475.4)]


# 車頭兩側黑飾板：燈室開口、下方導風片（官網正面照像素；第三個數字是圓角）
LAMP = [(15.5, 318.5, 4), (21.5, 311.8, 4), (69, 314.5, 2), (107.5, 342.6, 2), (102.5, 352.4, 1.5), (60, 347.2), (14.5, 340.2, 1.5)]
SLOT = [(23, 418.3, 1.5), (50, 420.8), (87, 426, 1.5), (72, 442, 3), (40, 438.2), (23, 437, 2)]
# 飾板外側邊（官網側視圖像素），正面照裡落在 x = 10.5
EDGE = [(1030.6, 231), (1029.6, 244), (1026.6, 270), (1021.2, 298), (1018.4, 312.6)]

# 車側黑飾條的外緣、內緣（官網側視圖像素，兩條的折點一一對應）
TRIM_O = [(788.2, 205.4), (727.5, 288.2, 10), (472.5, 288.4, 16), (417, 311.8), (397, 312.3)]
TRIM_I = [(778.5, 204.4), (720.8, 277.8, 9), (456.5, 282.4, 16), (412, 301.1), (396.5, 307.6)]


def trim_pieces():
    """黑飾條沿車門縫切成三段：[(部位, 外緣, 內緣, 稜線位置)]，外緣與內緣是曲面參數"""
    O, I = rounded(TRIM_O, seg=14), rounded(TRIM_I, seg=14)
    k = np.arange(len(O))
    at = lambda L, t: np.stack([np.interp(t, k, L[:, 0]), np.interp(t, k, L[:, 1])], 1)
    tx = lambda L, x: float(np.interp(-x, -L[:, 0], k))
    ln = np.linalg.norm(np.diff(O, axis=0), axis=1)
    knots = np.concatenate([a + np.linspace(0, 1, max(1, int(l / 7)) + 1)[:-1] for a, l in zip(k, ln)] + [[k[-1]]])
    cuts = [(0, 0), *[((tx(O, x + d), tx(I, x + d))) for x, d in ((578.6, .4), (578.6, -.4), (411.3, .4), (411.3, -.4))], (k[-1], k[-1])]
    out = []
    for z, a, b in (('前門', cuts[0], cuts[1]), ('後門', cuts[2], cuts[3]), ('車身', cuts[4], cuts[5])):
        t = np.concatenate([[a[0]], knots[(knots > a[0] + .02) & (knots < b[0] - .02)], [b[0]]])
        f = (t - a[0]) / (b[0] - a[0])
        ti = np.clip(t + (a[1] - a[0]) * (1 - f) + (b[1] - b[0]) * f, 0, k[-1])
        out.append((z, bs(at(O, t)), bs(at(I, ti)), np.interp(t, [0, 1, 15, 16, 31, 32], [.68, .67, .38, .36, .42, .45])))
    return out


def bf(pts, patch=BELT):
    """官網 ES 300h 正面照像素 → 曲面參數"""
    P = np.asarray(pts, float)
    m = (lambda g: g[:, 0] > 1.72) if patch is BELT else None

    def conv(q):
        x = q[:, 0] if q.ndim == 2 else 2.4
        k = 2.59e-3 * (1 + (2.506 - x) / 12.2)
        return np.stack([(333 - P[:, 0]) * k, 1.0 + (211 - P[:, 1]) * k], 1)
    return _iter(patch, conv, (1, 2), m)


def bc(pts):
    """車頭黑飾板專用的正面照像素 → 曲面參數：靠近轉角時改用外側邊定位，避免斜看時變形"""
    P = np.asarray(pts, float)
    e = bs(EDGE)
    q = bf(np.stack([np.maximum(P[:, 0], 40), P[:, 1]], 1))
    o = np.argsort(e[:, 1])
    ue = np.interp(q[:, 1], e[o, 1], e[o, 0])
    k = np.minimum((P[:, 0] - 40) / 29.5, 0)
    return np.stack([q[:, 0] + (ue - q[:, 0]) * -k, q[:, 1]], 1)


def br(pts):
    """車尾 (y, z) 公尺 → 曲面參數"""
    return BELT.inv((1, 2), pts, lambda g: g[:, 0] < -2.0)


def uz(pts):
    """(沿車身周長 u, 高度 z) → 曲面參數"""
    v = np.linspace(0, S.VH, 500)
    out = []
    for u, z in pts:
        q = BELT.f(np.stack([np.full(500, u), v], 1))[:, 2]
        out.append((u, np.interp(z, q, v)))
    return np.array(out)


def rs(p, step=.012, closed=True):
    return resample(p, step, closed)


def sm(pts, n=60, closed=False):
    return smooth(pts, n, closed)


VT = S.VH + .05  # 超出上緣，讓切線貫穿到邊


def pack(fn, P):
    """快取只存純數字陣列（不用 pickle，讀檔時不會執行任何程式碼）"""
    d = {}
    for k in ('側', '蓋', '頂'):
        for (z, n), (p, t) in P[k].items():
            d[f'{k}|{z}|{n}|p'], d[f'{k}|{z}|{n}|t'] = p, t
    for k, v in P['線'].items():
        d[f'線|{k}'] = np.asarray(v, float)
    for i, (v, n, w) in enumerate(P['縫']):
        d[f'縫|{i}|v'], d[f'縫|{i}|n'], d[f'縫|{i}|w'] = v, n, np.array(w)
    np.savez(fn, **d)


def unpack(fn):
    P = {'側': {}, '蓋': {}, '頂': {}, '線': {}, '縫': []}
    with np.load(fn, allow_pickle=False) as d:
        for k in d.files:
            q = k.split('|')
            if q[0] == '線':
                P['線'][q[1]] = d[k]
            elif q[0] == '縫':
                if q[2] == 'v':
                    P['縫'].append((d[k], d[f'縫|{q[1]}|n'], float(d[f'縫|{q[1]}|w'])))
            elif q[3] == 'p':
                P[q[0]][(q[1], q[2])] = (d[k], d['|'.join(q[:3]) + '|t'])
    return P


def build(root=None, cache=None):
    """cache：預覽時把切好的板件存檔，程式沒改就直接讀"""
    import hashlib, os
    if cache:
        d = os.path.dirname(os.path.abspath(__file__))
        h = hashlib.sha256(b''.join(open(os.path.join(d, f), 'rb').read() for f in ('core.py', 'surfaces.py', 'exterior.py'))).hexdigest()[:16]
        fn = os.path.join(cache, f'panels_{h}.npz')
        if os.path.exists(fn):
            return unpack(fn)
    P = {}
    # ================= 側圍 =================
    arch = []
    for cx, r in ((S.FX, S.ARCH_F), (S.RX, S.ARCH_R)):
        t = np.linspace(-.42, math.pi + .42, 64)
        q = BELT.inv((0, 2), np.stack([cx + r * np.cos(t), S.WR + r * np.sin(t)], 1), lambda g: g[:, 1] > .7)
        q[0, 1] = q[-1, 1] = -.05
        arch.append(q)
    # 車門
    fd = bs(sm([(789, 163.4), (793.5, 169), (796, 185), (797, 200), (795, 230), (791, 265), (787, 300), (785, 311.5)], 50))
    bl = bs(sm([(570, 156), (574, 175), (577, 195), (578.6, 230), (578.4, 260), (578.6, 290), (578, 311)], 46))
    rd = bs(sm([(358, 151.8), (352, 158), (347, 169), (347, 181), (352, 191.5), (362, 202.5), (375, 216), (390, 232), (400, 246), (407, 262), (411, 285), (411.5, 311)], 70))
    for q in (fd, bl, rd):
        q[0, 1] = VT
    db_f = bs(np.stack([np.linspace(785, 578, 40), np.linspace(311.5, 311, 40)], 1))
    db_r = bs(np.stack([np.linspace(578, 411.5, 34), np.full(34, 311)], 1))
    door_f = np.vstack([fd, db_f[1:-1], bl[::-1]])
    door_r = np.vstack([bl, db_r[1:-1], rd[::-1]])
    # 車側黑色飾條
    trim = np.vstack([bs(rs(rounded(TRIM_I, seg=14), 6, False)), bs(rs(rounded(TRIM_O, seg=14), 6, False))[::-1]])
    # 摺線上下各切一道，網格邊才會順著線走，不會變成鋸齒
    cx = np.linspace(.925, .16, 60)
    cz = lambda q: BELT.inv((0, 2), np.stack([cx, S.crease_z(cx) - q], 1), lambda g: g[:, 1] > .7)
    folds = [np.vstack([cz(a), cz(b)[::-1]]) for a, b in ((-.0022, .0022), (.0022, .009), (.009, .020))]
    # 門把
    hf = bs(sm([(585, 192), (589, 188.8), (630, 189.9), (636, 192.4), (637, 197), (633, 200), (591, 199.6), (586, 197)], 60, True))
    hr = bs(sm([(371, 184), (374.5, 180.8), (417, 182.4), (421.5, 185.4), (422, 189), (418, 191.2), (377, 190.6), (372, 188)], 60, True))
    sf = bs(rs(rounded([(588, 191.4), (616, 192.4), (617.6, 198.8), (589.5, 198.2)], 2.2, True), 2))
    sr = bs(rs(rounded([(374, 183), (401, 183.7), (403, 189.6), (376, 188.9)], 2.2, True), 2))
    # 頭燈、日行燈、黑色飾板
    head = bf(rs(rounded([(20, 250, 2), (27, 260, 6), (50, 269, 10), (94, 280, 5), (108, 274.6, 6), (124, 279, 8), (142, 301, 6), (160, 320, 5), (176, 326, 0), (120, 315.6, 0), (66, 304.6, 4), (31, 303, 7), (22, 284, 8)], closed=True), 4))
    drl = bf(rs(rounded([(22.5, 262, 1), (31, 270, 5), (60, 278.5), (121, 293, 0), (109.5, 281, 0), (118, 281.8, 0), (141, 303.6, 0), (90, 292), (58, 284.2), (31, 276.4, 5), (24, 269, 2)], closed=True), 3))
    turn = bf(rs(rounded([(27, 280, 2), (46, 287.4), (43, 291, 0), (100, 301.4), (146, 309.8, 0), (149, 312.4, 0), (100, 305.4), (52, 298.6), (34, 295, 2)], closed=True), 3))
    fang_in = bc(rs(rounded([(70, 306), (114.2, 340.8, 4), (104.5, 355, 5), (50, 419), (41, 436), (26.5, 468)], closed=False), 5, False))
    fang = np.vstack([bs(EDGE)[::-1], bc([(12.4, 312.6), (15.6, 309), (20.5, 306.2), (30, 303.4), (48, 302.8)]), fang_in])
    lampbox = bc(rs(rounded(LAMP, closed=True), 2.5))
    crease = bf([(87.6, 427.4), (104, 429), (121, 430.8)])       # 導風片尖端往外延伸的細摺線
    slot = bc(rs(rounded(SLOT, closed=True), 3))
    radar = bf(rs(rounded([(131, 364, 4), (163, 365, 4), (153, 390, 4), (119, 389, 4)], closed=True), 3))
    sonar = bf([(200.5 + 4 * math.cos(t), 366.5 + 4 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]])  # 前雷達
    slit = bf(rs(rounded([(333, 338.2), (230, 336), (186, 333.4), (170, 333, 2), (190, 349, 6), (240, 350.4), (333, 351.4)], closed=False), 5, False))
    slit[0, 0] = slit[-1, 0] = -.01
    # 保桿內緣就是最外排四顆菱形的內半邊：尖角往內、兩顆之間黑底往外凹
    zig = [(149.6, 421)]
    for n_, (px, py) in enumerate(GEM[:4]):
        zig += ([(px - .4, py - 5.0)] if n_ else []) + [(px + 12.4, py), (px - .4, py + 5.0)]
    zig += [(118.3, 480.3)]
    grille = np.vstack([bf([(333, 421), (290, 421), (240, 421), (191, 421)]), bf(zig), bf([(150, 481), (200, 481.6), (260, 482.2), (333, 482.5)])])
    grille[0, 0] = grille[-1, 0] = -.01
    mesh = np.vstack([bf([(191, 421)]), bf(zig), bf([(136, 480.7), (154.6, 481), (166, 461.4), (177.5, 441.5)])])
    lip = np.vstack([bf([(333, 482.5), (260, 482.2), (200, 481.6), (150, 481), (118.3, 480.3), (70, 475.4), (30, 470)]), bs([(1017, 313.2), (1000, 314), (978, 315), (960, 315.4)])])
    lip[0, 0] = -.01
    lipz = np.vstack([lip, [[lip[-1, 0], -.05], [-.01, -.05]]])
    # 前保桿與葉子板接縫、引擎蓋側緣
    seam_f = bs(sm([(966, 206.8), (944, 229), (936, 237)], 12))
    hood_s = bs(sm([(815, 151.5), (822, 158.5), (833, 169), (846, 177), (858, 183.6), (868, 186.2), (900, 190.2), (940, 195.6), (963, 199)], 60))
    hood_s[0, 1] = VT
    # 尾部
    lid_s = bs(sm([(196, 141), (192, 147), (189.6, 153), (180, 169), (177, 176.6)], 24))
    lid_s[0, 1] = VT
    # 貫穿燈：中段較薄，外側三成上緣加厚一階；尾蓋與葉子板的燈在 y=.605 分開
    zt, zm, zb, ys = .985, .970, .918, .605
    side = [(135, 176.2), (155, 176.6), (185, 177), (212, 177.4), (218.5, 178.4), (211, 183), (193, 188.8), (170, 189.6), (150, 189.8), (135, 189.6)]
    lamp = np.vstack([br(np.stack([np.linspace(-.01, .385, 18), np.full(18, zm)], 1)), br(np.stack([np.linspace(.425, .74, 16), np.full(16, zt)], 1)), bs(side),
                      br(np.stack([np.linspace(.74, -.01, 34), np.full(34, zb)], 1))])
    lamp[0, 0] = lamp[-1, 0] = S.UMAX + .01
    lipline = br(np.stack([np.linspace(-.01, .425, 30), np.full(30, zt)], 1))   # 尾蓋下緣的細縫；縫與燈之間是車身色斜面
    lipline[0, 0] = S.UMAX + .01
    # 直立燈往上延伸的摺線：網格邊順著線走
    fz = np.linspace(.755, .93, 26)
    finfold = [uz([(float(S.fin_u(z)) + a, z) for z in fz] + [(float(S.fin_u(z)) + b, z) for z in fz[::-1]]) for a, b in ((-.012, -.004), (-.004, .004), (.004, .012))]
    red = br(np.vstack([np.stack([np.linspace(.138, ys - .008, 28), np.full(28, .9520)], 1), np.stack([np.linspace(ys - .008, .138, 28), np.full(28, .9458)], 1)]))
    r0 = br([(ys + .009, .9745), (ys + .009, .9685), (ys + .009, .9515), (ys + .009, .9450)])
    red_a = np.vstack([r0[:1], bs(rs(np.array([(134, 179.6), (149.0, 179.8), (147.6, 181.0), (134, 180.9)]), 2, False)), r0[1:2]])
    red_b = np.vstack([r0[2:3], bs(rs(rounded([(134, 184.3), (152, 184.3, 2), (158.5, 181.2, 1), (161.2, 181.2), (153.6, 185.6, 2), (134, 185.6)], closed=False), 2, False)), r0[3:]])
    amber = bs(rs(rounded([(161, 186.4), (168.5, 180.9), (199, 180.9, 1), (191, 186.0, 2)], closed=True), 2))
    lid_low = br(rs(rounded([(ys, .915), (.604, .85), (.590, .755, .10), (.530, .662, .045), (.2, .658), (-.01, .658)], closed=False), .012, False))
    lid_low[-1, 0] = S.UMAX + .01
    split = br([(ys, .995), (ys, .950), (ys, .915)])
    lid = np.vstack([lid_s, br(np.stack([np.linspace(.76, ys, 10), np.full(10, zt)], 1)), split, lid_low[1:], [[S.UMAX + .02, VT]]])
    # 直立 L 燈：獨立燈具，長在車尾轉角的摺線上；底部往車中央折成收尖的腳
    fo = lambda z: float(S.fin_u(z))
    tip = br([(.545, .424)])[0]
    zl = np.linspace(.445, .762, 14)
    out = [(fo(z) + .001, z) for z in zl]
    zi = np.linspace(.790, .530, 12)
    inn = [(fo(z) + .050, z) for z in zi]
    foot = lambda k0, k1, n: [(fo(.44) + .001 + (tip[0] - fo(.44)) * k, .436 + (.424 - .436) * k) for k in np.linspace(k0, k1, n)]
    c0 = (fo(.53) + .062, .512)
    ftop = lambda n: [(c0[0] + (tip[0] - c0[0]) * k, c0[1] + (.4275 - c0[1]) * (k ** .92)) for k in np.linspace(0, 1, n)]
    vlamp = uz(out + inn + ftop(16) + foot(1, 0, 16))
    m = .0075
    vred = uz([(fo(z) + .0135, z) for z in np.linspace(.520, .744, 12)] + [(fo(z) + .0335, z) for z in np.linspace(.758, .530, 12)])
    fb = [(fo(z) + .010, z) for z in (.447, .47, .49, .512)]
    vfoot = uz(fb + [(fo(.53) + .050 - m, .524), (c0[0] + .004, c0[1] - m)] + [(u, z - m) for u, z in ftop(16)[1:12]] + [(u, z + .007) for u, z in foot(.74, .02, 14)])
    # 保桿下方亮黑飾板，兩端順著 L 燈的腳往下收
    band = np.vstack([br(np.stack([np.linspace(-.01, .545, 30), np.linspace(.418, .420, 30)], 1)), br([(.505, .392), (.462, .364), (.425, .340)]), br(np.stack([np.linspace(.42, -.01, 24), np.full(24, .3365)], 1))])
    band[0, 0] = band[-1, 0] = S.UMAX + .01
    rlow = np.vstack([bs([(262, 308.4), (237, 305.6), (200, 301.4), (170, 298), (155, 296.4)]), br([(.765, .378), (.70, .356), (.60, .342), (.45, .336), (-.01, .336)])])
    rlow[-1, 0] = S.UMAX + .01
    rlowz = np.vstack([rlow, [[S.UMAX + .01, -.05], [rlow[0, 0], -.05]]])
    sill = np.vstack([bs([(812, 314.6), (785, 313.6), (680, 312.6), (578, 312.2), (411, 312.2), (396, 312.2)])])
    sillz = np.vstack([[[sill[0, 0] - .12, sill[0, 1]]], sill, [[sill[-1, 0] + .03, sill[-1, 1]], [sill[-1, 0] + .03, -.05], [sill[0, 0] - .12, -.05]]])
    seam_r = bs(sm([(181, 190.5), (186, 197.6), (222, 215.8), (262, 236)], 30))
    qline = bs(sm([(396, 312), (398, 309)], 6))

    regions = [('漆面', None), *[('漆面', f) for f in folds + finfold], ('下飾', lipz), ('下飾', sillz), ('下飾', rlowz), ('黑飾板', band), ('立燈', vlamp), ('立燈紅', vred), ('立燈腳', vfoot),
               ('飾條', trim), ('門把槽', sf), ('門把槽', sr), ('前黑飾', fang), ('燈室', lampbox), ('側導風', slot), ('頭燈', head), ('日行燈', drl), ('方向燈', turn),
               ('孔', slit), ('孔', grille), ('網格底', mesh), ('尾燈', lamp), ('尾燈紅', red), ('尾燈紅', red_a), ('尾燈紅', red_b), ('尾燈黃', amber), ('孔', arch[0]), ('孔', arch[1])]
    gaps = [(rs(fd, .012, False), GAP, False), (rs(bl, .012, False), GAP, False), (rs(rd, .012, False), GAP, False), (rs(np.vstack([db_f, db_r[1:]]), .015, False), GAP, False),
            (hf, .0046, True), (hr, .0046, True), (seam_f, .0026, False), (hood_s, GAP, False), (radar, .0018, True), (sonar, .0014, True), (crease, .0010, False), (seam_r, .0026, False), (lipline, .0022, False),
            (np.vstack([lid_s, lid[len(lid_s):-1]]), GAP, False)]
    zones = [('前門', door_f), ('後門', door_r), ('尾蓋', lid)]
    P['側'] = _zoned(BELT, regions, gaps, zones, .024)

    # ================= 引擎蓋 =================
    hl = bf(sm([(333, 283), (260, 283), (186, 283.2), (150, 282.8), (118, 280), (80, 272)], 40), HOOD)
    hl[0, 0] = -.01
    P['蓋'] = _zoned(HOOD, [('漆面', None)], [(hl, .003, False)], [], .026)

    # ================= 座艙 =================
    dlo = bs(rs(rounded([(252, 135, 4), (275, 126.2), (300, 118.2), (325, 110.6), (350, 103.8), (375, 97.6), (400, 92), (430, 87), (480, 81.6), (530, 79.2), (580, 79.6), (620, 83), (660, 92), (700, 108), (740, 127), (760, 138), (778, 150),
                         (790, 160.4, 5), (786, 163.4, 2), (740, 162.4), (650, 159.6), (570, 156.6), (480, 154.4), (400, 152.4), (350, 151.4), (320, 149), (290, 144), (264, 138.4)], closed=True), 5), GREEN)
    gf = bs(rs(rounded([(575, 84.4, 1), (620, 87.4), (660, 96), (700, 112), (735, 129), (760, 142.4), (782, 157.6, 3), (740, 158.6), (650, 156.4), (590.5, 154.4, 1.5), (584, 122)], closed=True), 5), GREEN)
    gr = bs(rs(rounded([(546, 83.4, 1), (480, 85.6), (430, 91), (410, 95, 2), (380, 149.4, 2), (400, 149.6), (480, 151), (551, 152.4, 1.5), (549, 118)], closed=True), 5), GREEN)
    gq = bs(rs(rounded([(397, 97, 2), (350, 108), (300, 122), (270, 132.6, 4), (290, 140.6), (320, 145.8), (359, 148.2, 3), (380, 118)], closed=True), 5), GREEN)
    bl2 = bs(np.array([(560, 78), (561, 84), (563.5, 105), (566.4, 130), (570, 155.6), (570.2, 158)]), GREEN)
    cl2 = bs(np.array([(407, 89.5), (404, 95), (381, 122), (358, 152.6)]), GREEN)
    far = [[1.5, .1], [1.5, -.2]]
    zf = np.vstack([bl2, [[bl2[-1, 0] + .2, bl2[-1, 1]], [bl2[-1, 0] + .2, -.1], [bl2[0, 0], -.1]]])
    zr = np.vstack([cl2, [[cl2[-1, 0] + .2, cl2[-1, 1]]], [[bl2[-1, 0] + .2, bl2[-1, 1]]], bl2[::-1]])
    # 前擋、後擋、天窗：用 (x, y) 定位
    top = lambda q, r=0: GREEN.inv((0, 1), rs(rounded(q, r, False), .02, False), lambda g: g[:, 1] < g[:, 1] + 1)
    xs = np.linspace(.90, .26, 12)
    ws = np.vstack([[[-.01, .035]], [[GREEN.inv((0, 1), [(1.10, .30)])[0, 0], .035]], GREEN.inv((0, 1), [(x, S.rail_y(x) - .012) for x in xs]),
                    GREEN.inv((0, 1), [(.285, .50), (.335, .36), (.36, .18)]), [[-.01, GREEN.inv((0, 1), [(.365, .001)])[0, 1]]]])
    ws = rounded([(p[0], p[1], .05 if i in (2, 13) else 0) for i, p in enumerate(ws)])
    xr = np.linspace(-1.16, -1.98, 14)
    rg = np.vstack([[[-.01, GREEN.inv((0, 1), [(-1.10, .001)])[0, 1]]], GREEN.inv((0, 1), [(-1.105, .2), (-1.12, .38)]), GREEN.inv((0, 1), [(x, S.rail_y(x) - .055 - .02 * sstep(-1.7, -2.0, x)) for x in xr]),
                    GREEN.inv((0, 1), [(-2.045, .38), (-2.065, .2)]), [[-.01, GREEN.inv((0, 1), [(-2.07, .001)])[0, 1]]]])
    rg = rounded([(p[0], p[1], .05 if i in (3, 16) else 0) for i, p in enumerate(rg)])
    sun = GREEN.inv((0, 1), rs(rounded([(.06, -.0), (.045, .30), (.02, .425, .05), (-.60, .425, .05), (-.62, .30), (-.63, 0)]), .02, False))
    sun[0, 0] = sun[-1, 0] = -.01
    # 黑色車頂：從前擋上緣一路連到天窗後方，兩側貼齊白色車頂邊框（照實車俯角照）
    xf = np.linspace(.36, -.66, 26)
    hdr = np.vstack([[[-.01, GREEN.inv((0, 1), [(.40, .001)])[0, 1]]], GREEN.inv((0, 1), [(.40, .22), (.38, .42)]), GREEN.inv((0, 1), [(x, S.rail_y(x) - .012) for x in xf]),
                     GREEN.inv((0, 1), [(-.692, .54), (-.704, .40), (-.710, .20)]), [[-.01, GREEN.inv((0, 1), [(-.712, .001)])[0, 1]]]])
    a2 = ws[np.argmin(np.abs(GREEN.f(np.clip(ws, 0, None))[:, 0] - .90))]
    wip = np.array([[-.01, -.1], [a2[0] + .02, -.1], [a2[0] + .02, a2[1]], [a2[0] - .06, a2[1] + .02], [.30, .06], [-.01, .06]])
    gx = GREEN.f(np.clip(rg, 0, None))[:, 0]
    y1 = float(S.rail_y(-1.92) - .055 - .02 * sstep(-1.7, -2.0, -1.92))
    rgl = GREEN.inv((0, 1), [(-1.905 - .012 * (1 - (y / y1) ** 2), y) for y in np.linspace(.001, y1, 14)])
    rgl[0, 0] = -.01
    rgp = np.vstack([rgl, rg[gx < -1.912]])
    lidg = GREEN.inv((0, 1), sm([(-2.115, 0), (-2.115, .25), (-2.112, .42), (-2.112, .55), (-2.12, .67)], 30))
    lidg[0, 0] = -.01
    lidg = np.vstack([lidg, [[S.GA + .05, bs([(196, 141)], GREEN)[0, 1]]]])
    lidz = np.vstack([lidg, [[S.GA + .05, S.GB + .1], [-.01, S.GB + .1]]])
    ditch = GREEN.inv((0, 1), [(x, S.rail_y(x) - .012) for x in np.linspace(.25, -1.13, 40)])
    cowl = GREEN.inv((0, 1), [(1.03, .55), (.93, .74)])
    regions = [('漆面', None), ('窗框', dlo), ('玻璃前', gf), ('玻璃後', gr), ('玻璃角', gq), ('雨刷底', wip), ('黑頂', hdr), ('前擋', ws), ('後擋', rg), ('後擋飾板', rgp), ('天窗', sun)]
    gaps = [(rs(ws, .02, False), .004, False), (rs(rg, .02, False), .004, False), (rs(rgl, .02, False), .003, False), (sun, .005, False), (rs(lidg, .02, False), GAP, False), (ditch, .008, False),
            (rs(bl2, .01, False), GAP, False), (rs(cl2, .01, False), GAP, False), (dlo, .0022, True)]
    P['頂'] = _zoned(GREEN, regions, gaps, [('前門', zf), ('後門', zr), ('尾蓋', lidz)], .028, only={'前門': ('窗框', '玻璃前', '玻璃後'), '後門': ('窗框', '玻璃前', '玻璃後')})
    # 給車室與門殼用的輪廓
    P['縫'] = [seam_xyz(*q) for q in SEAM]
    P['線'] = dict(前門=door_f, 後門=door_r, 窗框=dlo, 玻璃前=gf, 玻璃後=gr, 玻璃角=gq, 前擋=ws, 後擋=rg, 天窗=sun, 尾蓋=lid, 尾蓋頂=lidz, 前輪拱=arch[0], 後輪拱=arch[1], 前窗區=zf, 後窗區=zr)
    if cache:
        pack(fn, P)
    return P


def fold_line():
    """前門摺線下緣的陰影：(點, 法線, 每點寬度)，靠飾條最寬，往門把漸細"""
    x = np.linspace(.900, .20, 48)
    at = lambda q: BELT.inv((0, 2), np.stack([x, S.crease_z(x) - q], 1), lambda g: g[:, 1] > .7)
    t = (x[0] - x) / (x[0] - x[-1])
    return BELT.f(at(.0035)), BELT.normal(at(.018)), .0095 * (1 - t) ** .75 + .0004


def seam_xyz(patch, L, w, closed):
    """板縫中心線 → 空間折線與法線"""
    q = np.vstack([L, L[:1]]) if closed else L
    q = resample(q, .012, False)
    b = patch.box
    q = q[(q[:, 0] >= b[0] - 1e-6) & (q[:, 0] <= b[1] + 1e-6) & (q[:, 1] >= b[2] - 1e-6) & (q[:, 1] <= b[3] + 1e-6)]
    return patch.f(q), patch.normal(q), w


def _zoned(patch, regions, gaps, zones, step, only=None):
    """先切板件，再依可動部位（車門、尾蓋）分組"""
    from core import inside
    out = cut(patch, regions, gaps, step, fine=FINE)
    SEAM.extend((patch, np.asarray(L, float), w, c) for L, w, c in gaps)
    res = {}
    for nm, (p, tri) in out.items():
        if nm in ('孔', 'base'):
            continue
        cen = p[tri].mean(1)
        z = np.zeros(len(tri), int)
        for i, (zn, poly) in enumerate(zones):
            if only and zn in only and nm not in only[zn]:
                continue
            z[inside(poly, cen)] = i + 1
        for i in np.unique(z):
            t = tri[z == i]
            ids, inv = np.unique(t, return_inverse=True)
            res[('車身' if i == 0 else zones[i - 1][0], nm)] = (p[ids], inv.reshape(-1, 3))
    return res
