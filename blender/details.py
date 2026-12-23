"""外觀細節：燈具內部、水箱罩、輪圈輪胎、後視鏡、車標、車牌、門殼、輪拱內襯。"""
import math

import numpy as np
from mathutils import Matrix, Vector

import exterior as X
import surfaces as S
from core import Part, attach, cut, empty, inside, mat, obj, resample, rounded, skin, smooth
from kit import box, frame, grid, lathe, loft, mirror, prism, rot, text, tube

FONT = 'C:/Windows/Fonts/bahnschrift.ttf'


def materials():
    mat('漆面', (.82, .82, .80), .32, 0, 1, .02)  # LFA白 (083)
    mat('亮黑', (.010, .010, .011), .18, 0, .8, .03)
    mat('霧黑', (.018, .018, .019), .62)
    mat('深灰塑膠', (.035, .035, .037), .55)
    mat('鍍鉻', (.86, .87, .88), .12, 1)
    mat('銘牌銀', (.30, .30, .31), .25, 1)
    mat('霧銀', (.55, .56, .58), .30, 1)
    mat('輪圈亮面', (.80, .81, .83), .22, 1, .4)
    mat('輪圈暗面', (.055, .057, .062), .35, .7, .5)
    mat('輪胎', (.016, .016, .017), .82)
    mat('煞車碟', (.36, .36, .37), .34, 1)
    mat('卡鉗', (.20, .20, .21), .45, .6)
    mat('車窗玻璃', (.018, .021, .022), .03, 0, 0, alpha=.42, spec=.6)
    mat('隱私玻璃', (.010, .011, .012), .03, 0, 0, alpha=.66, spec=.6)
    mat('前擋玻璃', (.022, .027, .027), .03, 0, 0, alpha=.22, spec=.6)
    mat('天窗玻璃', (.008, .009, .010), .04, 0, 0, alpha=.60, spec=.6)
    mat('燈罩', (.02, .02, .022), .03, 0, 0, alpha=.18, spec=.7)
    mat('日行燈', (.95, .97, 1), .35, emit=(.93, .97, 1), power=5)
    mat('近燈', (.30, .32, .35), .05, 0, 1, emit=(1, .98, .94), power=.25)
    mat('方向燈', (.16, .155, .15), .22, .5, .8)
    mat('立尾燈', (.42, .012, .012), .25, 0, .6, emit=(1, .004, .003), power=.10)
    mat('燻銀', (.24, .24, .25), .24, .8, .8)
    mat('尾燈', (.55, .010, .010), .30, 0, .5, emit=(1, .004, .003), power=1.5)
    mat('尾燈字', (.8, .05, .04), .35, 0, .5, emit=(1, .02, .015), power=2.4)
    mat('尾燈罩', (.022, .002, .003), .10, 0, 1)
    mat('反光片', (.55, .55, .57), .22, .7, 1)
    mat('紅反光片', (.30, .012, .012), .15, 0, 1)
    mat('車牌', (.80, .80, .79), .5)
    mat('車牌字', (.05, .05, .055), .5)
    mat('鏡面', (.92, .93, .94), .02, 1)
    mat('門框漆', (.70, .70, .69), .40, 0, .6)
    mat('膠條', (.012, .012, .012), .85)
    mat('底板', (.020, .020, .021), .9)


GLASS = {'玻璃前': '車窗玻璃', '玻璃後': '隱私玻璃', '玻璃角': '隱私玻璃', '前擋': '前擋玻璃', '後擋': '隱私玻璃', '天窗': '天窗玻璃'}


def wall(patch, L, d0, d1, closed=False, flip=False):
    """沿曲面上的線，做一道從外往內的側壁（門框、開口的厚度）"""
    p = np.asarray(L, float)
    v, n = patch.f(patch.clip(p)), patch.normal(patch.clip(p))
    a, b = v + n * d0, v + n * d1
    k = len(p)
    F, N = [], []
    t = np.gradient(v, axis=0)
    nn = np.cross(t, n)
    nn /= np.linalg.norm(nn, axis=1)[:, None] + 1e-12
    if flip:
        nn = -nn
    for i in range(k if closed else k - 1):
        j = (i + 1) % k
        F.append((i, j, j + k, i + k) if flip else (i, i + k, j + k, j))
    return Part(np.vstack([a, b]), F, np.vstack([nn, nn]))


def pivots(root):
    """可動部位的轉軸"""
    P = {'車身': root}
    for s, y in (('左', 1), ('右', -1)):
        P[s + '前門'] = empty(f'{s}前門', (.955, y * .885, .70), parent=root)
        P[s + '後門'] = empty(f'{s}後門', (-.200, y * .895, .70), parent=root)
    P['尾蓋'] = empty('尾蓋', (-2.02, 0, 1.19), parent=root)
    P['天窗'] = empty('天窗', (-.29, 0, 1.53), parent=root)
    return P


def panels(R, P):
    """曲面板件 → 物件。車門左右分開，其餘左右合併"""
    M = {'漆面': ('漆面', 0, .014), '下飾': ('霧黑', -.004, .02), '立燈': ('亮黑', -.0025, .014), '黑飾板': ('亮黑', -.006, .02), '網格底': ('亮黑', -.0125, .028),
         '雨刷底': ('霧黑', -.004, .012), '黑頂': ('亮黑', -.0004, .012), '後擋飾板': ('亮黑', -.004, .008), 
         '前黑飾': ('亮黑', -.006, .02), '側導風': ('亮黑', -.0135, .004), '窗框': ('亮黑', -.0012, .010)}
    for key, patch in (('側', X.BELT), ('蓋', X.HOOD), ('頂', X.GREEN)):
        for (z, n), pc in R[key].items():
            jobs = []
            if n == '飾條':
                continue                                          # 黑飾條另外做成有稜線的立體件（side_trim）
            if n in M:
                jobs = [(n, *M[n], None)]
            elif n in GLASS:
                jobs = [(n, GLASS[n], -.005 if n not in ('天窗',) else -.002, .004, None)]
            elif n == '門把槽':
                jobs = [('門把底', '霧黑', -.030, 0, None)]
            elif n in ('頭燈', '日行燈', '方向燈'):
                jobs = [('頭燈罩', '燈罩', -.002, .003, None)]
                jobs += [{'頭燈': ('頭燈底', '亮黑', -.032, 0, None), '日行燈': ('日行燈', '日行燈', -.017, .012, None), '方向燈': ('方向燈', '方向燈', -.020, .010, None)}[n]]
            elif n == '燈室':
                jobs = [('燈室底', '亮黑', -.046, 0, None)]
            elif n in ('立燈紅', '立燈腳'):
                jobs = [('立燈罩', '燈罩', -.002, .003, None), ('立尾燈', '立尾燈', -.011, .008, None) if n == '立燈紅' else ('立燈腳', '燻銀', -.015, .012, None)]
            elif n in ('尾燈', '尾燈紅', '尾燈黃'):
                jobs = [('尾燈罩', '燈罩', -.002, .003, None)]
                jobs += [{'尾燈': ('尾燈底', '亮黑', -.016, 0, None), '尾燈紅': ('尾燈', '尾燈', -.008, .008, None), '尾燈黃': ('尾方向燈', '反光片', -.009, .007, None)}[n]]
            for nm, m, off, dep, _ in jobs:
                q = skin(patch, pc, off, dep)
                pre = '' if z in ('車身', '尾蓋') else z
                if z in ('前門', '後門'):
                    obj(f'左{z}_{nm}', q, m, P['左' + z])
                    obj(f'右{z}_{nm}', q.mirrored(), m, P['右' + z])
                else:
                    par = P['天窗'] if n == '天窗' else P[z]
                    obj(f'{z}_{nm}_{key}', q.both(), m, par)


def side_trim(P):
    """車側黑飾條（照實車）：前緣、下緣是漆面薄邊，黑面從薄邊內側往外升到稜線，再斜落到內凹的門板"""
    for z, qo, qi, sr in X.trim_pieces():
        A, B = X.BELT.f(qo), X.BELT.f(qi)
        na = X.BELT.normal(X.BELT.clip(qo))
        t = np.gradient((A + B) / 2, axis=0)
        n = np.cross(t, B - A)                                     # 垂直於飾條的平均朝外方向
        n /= np.linalg.norm(n, axis=1)[:, None]
        n *= np.sign((n * na).sum(1))[:, None]
        w = np.linalg.norm(B - A, axis=1)
        R = []
        for i in range(len(A)):
            r = sr[i]
            dep = max(0., float((A[i] - B[i]) @ na[i]))
            hr = dep * r - .0015
            prof = [(-.05, -.0130), (-.03, -.0066), (.06, -.0050), (r * .55, -.0050 + (hr + .0050) * .60), (r - .09, hr - .0010), (r - .025, hr), (r + .035, hr - .0003),
                    (r + .10, hr * .80 - .0012), ((1 + r) / 2 + .04, hr * .42 - .0016), (.97, -.0020), (1.03, -.0050), (1.05, -.0130)]
            R.append([tuple(A[i] + (B[i] - A[i]) * s_ + n[i] * h) for s_, h in prof])
        o = loft(f'左{z}_飾條', R, '亮黑', cap=True, parent=P['車身'] if z == '車身' else P['左' + z], angle=24)
        mirror(o, f'右{z}_飾條', P['車身'] if z == '車身' else P['右' + z])


def rail_box(patch, poly, off, step=.05, flipn=False, hole=()):
    """在曲面內側鋪一層（門內板、車室內襯）"""
    r = cut(patch, [('有', poly)] + [('無', h) for h in hole], [], step)
    return r['有']


def shells(P, L):
    """門殼、門框、開口側壁、B 柱與門檻：開門時才看得到的部分"""
    B, G = X.BELT, X.GREEN
    for z in ('前門', '後門'):
        poly = L[z]
        c = poly.mean(0)
        inner = rail_box(B, poly, 0)
        q = skin(B, inner, -.050, 0)
        q.n = -q.n
        q.f = [t[::-1] for t in q.f]
        w = wall(B, resample(poly, .03, True), -.012, -.050, True)
        for s, fn in (('左', lambda a: a), ('右', lambda a: a.mirrored())):
            obj(f'{s}{z}_門殼', fn(q), '門框漆', P[s + z])
            o = obj(f'{s}{z}_門緣', fn(w), '門框漆', P[s + z])
        # 車身開口的側壁與膠條
        w2 = wall(B, resample(poly, .03, True), -.012, -.085, True)
        obj(f'車身_{z}開口', w2.both(), '門框漆', P['車身'])
        f = L[{'前門': '玻璃前', '後門': '玻璃後'}[z]]
        w3 = wall(G, resample(f, .03, True), -.008, -.034, True)
        for s, fn in (('左', lambda a: a), ('右', lambda a: a.mirrored())):
            obj(f'{s}{z}_窗緣', fn(w3), '霧黑', P[s + z])
        w4 = wall(G, resample(f, .03, True), -.008, -.060, True)
        obj(f'車身_{z}窗開口', w4.both(), '膠條', P['車身'])


def under(P):
    """底部只做一片封板（使用者指定不含底盤），加輪拱內襯"""
    root = P['車身']
    u = np.linspace(0, S.UMAX, 160)
    e = X.BELT.f(np.stack([u, np.zeros_like(u)], 1))
    e[:, 1] = np.where(((np.abs(e[:, 0] - S.FX) < .45) | (np.abs(e[:, 0] - S.RX) < .45)), np.minimum(e[:, 1], .62), e[:, 1] - .01)
    V, F = [], []
    for i, p in enumerate(e):
        V += [(p[0], p[1], p[2] + .012), (p[0], -p[1], p[2] + .012)]
        if i:
            k = 2 * i
            F.append((k - 2, k, k + 1, k - 1))
    obj('底部封板', Part(V, F, np.tile([0, 0, -1.], (len(V), 1))), '底板', root)
    for cx, r in ((S.FX, S.ARCH_F), (S.RX, S.ARCH_R)):
        def f(a, b, cx=cx, r=r):
            t = -.36 + a * (math.pi + .72)
            y = .695 + b * .207
            rr = r + .004 + .018 * math.sin(math.pi * min(1, b * 1.1))
            return (cx + rr * math.cos(t), y, S.WR + rr * math.sin(t))
        o = grid(f'輪拱內襯_{"前" if cx > 0 else "後"}左', f, 36, 6, '底板', root, flip=False)
        mirror(o, o.name.replace('左', '右'), root)
        t = np.linspace(-.40, math.pi + .40, 40)
        v = [(cx, .695, S.WR)] + [(cx + (r + .02) * math.cos(q), .695, max(.215, S.WR + (r + .02) * math.sin(q))) for q in t]
        d = obj(f'輪拱內壁_{"前" if cx > 0 else "後"}左', Part(v, [(0, i + 2, i + 1) for i in range(len(t) - 1)], np.tile([0, 1., 0], (len(v), 1))), '底板', root)
        mirror(d, d.name.replace('左', '右'), root)


def front(P):
    root = P['車身']
    # 水箱罩：底、橫條、兩側箭形網格
    gy, gz = np.linspace(0, .66, 34), np.linspace(.27, .70, 24)
    G = np.array([(y, z) for y in gy for z in gz])
    gx = X.BELT.f(X.BELT.inv((1, 2), G, lambda g: g[:, 0] > 1.7))[:, 0].reshape(34, 24)

    def fx(y, z, d):
        a, b = min(abs(y) / .66 * 33, 32.999), min(max((z - .27) / .43 * 23, 0), 22.999)
        i, j = int(a), int(b)
        a, b = a - i, b - j
        return float((gx[i, j] * (1 - a) + gx[i + 1, j] * a) * (1 - b) + (gx[i, j + 1] * (1 - a) + gx[i + 1, j + 1] * a) * b - d)

    def strip(name, z0, z1, dz, d0, d1, m, ymax):
        yy = np.linspace(-ymax, ymax, 40)
        ring = []
        for y in yy:
            x0 = fx(y, (z0 + z1) / 2, d0)
            ring.append([(x0, y, z0), (x0, y, z1), (x0 - d1, y, z1 + dz), (x0 - d1, y, z0 + dz)])
        return loft(name, ring, m, parent=root, angle=30)
    strip('水箱罩底', .285, .475, 0, .085, .01, '底板', .57)
    strip('上開口底', .625, .690, 0, .050, .01, '底板', .47)
    for i, z in enumerate((.342, .377, .412)):                       # 三條細橫條，前緣一道細亮線
        w = .462 - .022 * i
        strip(f'水箱罩橫條{i}', z, z + .0045, .003, .030, .050, '霧黑', w)
        strip(f'水箱罩橫條亮線{i}', z + .0034, z + .0052, 0, .0292, .003, '燻銀', w)
    for i, y in enumerate((-.36, -.24, -.12, .12, .24, .36)):        # 直隔板：下寬上窄，略斜
        ring = [[(fx(y * k, z, .046) - q, y * k + e, z) for q, e in ((0, -.0016), (0, .0016), (.035, .0016), (.035, -.0016))] for z, k in ((.300, 1.10), (.385, 1.0), (.462, .90))]
        loft(f'水箱罩直隔{i}', ring, '霧黑', parent=root, angle=30)
    for i, y in enumerate(np.linspace(-.385, .385, 8)):
        x0 = fx(y, .655, .022)
        box(f'上開口隔板{i}', (x0 - .02, y, .655), (.03, .003, .05), '霧黑', .0005, parent=root)
    # 兩側菱形格紋（照實車）：外排四顆是保桿往內長出的尖角，外側漸漸沒入漆面；中排、內排浮在黑底上，圓角、下緣斜面較寬
    KP = .00259
    sm_ = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    for i, (px, py) in enumerate(X.GEM):
        kind = 0 if i < 4 else 1 if i < 7 else 2
        wl, wr, h, r, top, bot = ((.0470, .0355, .0146, .0030, .0026, -.0160), (.0262, .0262, .0131, .0040, -.0012, -.0150), (.0202, .0202, .0110, .0036, -.0018, -.0150))[kind]
        o_ = X.rs(np.array(rounded([(-wl, 0, .0004 if kind == 0 else r), (0, h, r), (wr, 0, r), (0, -h, r)], 0, True, 6)), .0016)
        fade = sm_(-wl, -.10 * wl, o_[:, 0]) if kind == 0 else np.ones(len(o_))
        rings = []
        for sc, k_ in ((1, None), (1, .45), (.95, .78), (.84, 1), (.5, 1.04), (.18, 1.06)):
            q = o_ * sc + [0, h * .34 * min(1 - sc, .16)]                  # 頂面往上偏：下緣斜面較寬
            fd = sm_(-wl, -.10 * wl, q[:, 0]) if kind == 0 else fade
            if k_ is None:
                d = -.0012 + (bot + .0012) * sm_(-.12 * wl, .10 * wr, o_[:, 0]) if kind == 0 else np.full(len(o_), bot)
            elif kind == 0:
                d = .0002 + (top - .0002) * fd * k_
            else:
                d = top - .0062 * (1 - min(k_, 1)) + .0004 * max(k_ - 1, 0) * 10
            u = X.bf(np.stack([px + q[:, 0] / KP, py - q[:, 1] / KP], 1))
            rings.append([tuple(v) for v in X.BELT.f(u) + X.BELT.normal(u) * np.broadcast_to(d, len(o_))[:, None]])
        o = loft(f'菱形格紋{i}左', rings, '漆面', parent=root, angle=38)
        mirror(o, f'菱形格紋{i}右', root)
    # 車牌下方的黑色梯形飾蓋、車牌框
    ring = [[(fx(y, z, .004) - q, y, z) for y, q in ((-w, 0), (-w * .5, 0), (0, 0), (w * .5, 0), (w, 0), (w, .04), (-w, .04))] for z, w in ((.372, .121), (.378, .126), (.420, .133), (.466, .139))]
    loft('前飾蓋', ring, '亮黑', parent=root, angle=40)
    x = fx(0, .392, .004)
    lathe('前飾蓋鏡頭', [(0, .0010), (.0042, .0008), (.0052, 0)], '鍍鉻', 16, Matrix.Translation((x, .070, .412)) @ rot('Z', -90), root)
    x = 2.512
    box('前牌座', (x - .005, 0, .526), (.016, .408, .192), '亮黑', .006, parent=root)
    box('前牌', (x + .004, 0, .521), (.004, .380, .160), '車牌', .006, parent=root)
    text('前牌字', 'ES 300h', .098, '車牌字', frame((x + .0063, 0, .520), (0, 1, 0), (1, 0, 0)), .0006, root, font=FONT, sx=.86)
    # 車標
    p = X.HOOD.inv((1, 2), [(0, .772)])
    emblem('前車標', X.HOOD.f(p)[0], X.HOOD.normal(p)[0], (0, 1, 0), .058, root)
    # ---- 車頭兩側黑飾板（照實車近照）----
    def loop(poly, off, h, step=1.6):
        """正面照像素輪廓往外推 off 像素，貼著車身曲面、離表面 h 公尺"""
        q = X.rs(np.array(rounded(poly, closed=True)), step)
        t = np.roll(q, -1, 0) - np.roll(q, 1, 0)
        n_ = np.stack([t[:, 1], -t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-9)
        if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0:
            n_ = -n_
        u = X.bc(q + n_ * off)
        return q, X.BELT.f(u) + X.BELT.normal(u) * np.broadcast_to(h, len(q))[:, None]

    def rim(name, poly, prof, m, **k):
        o = loft(name + '左', [[tuple(v) for v in loop(poly, a, h)[1]] for a, h in prof], m, cap=False, parent=root, **{'angle': 38, **k})
        return mirror(o, name + '右', root)

    def pane(name, poly, h, m, dome=0):
        """順著車身弧度的一片面：燈殼、亮條"""
        c = np.array([p[:2] for p in poly], float).mean(0)
        R = []
        for k_ in (1, .75, .5, .25, .04):
            u = X.bc(c + (X.rs(np.array(rounded(poly, closed=True)), 1.6) - c) * k_)
            R.append([tuple(v) for v in X.BELT.f(u) + X.BELT.normal(u) * (h + dome * (1 - k_ * k_))])
        o = loft(name + '左', R, m, parent=root, angle=60)
        return mirror(o, name + '右', root)

    def line(name, pts, h, r, m, seg=8):
        u = X.bc(X.rs(np.array(rounded(pts, closed=False)), 2, False))
        o = tube(name + '左', [tuple(v) for v in X.BELT.f(u) + X.BELT.normal(u) * h], r, m, seg, parent=root)
        return mirror(o, name + '右', root)
    # 燈室外框：亮黑厚邊＋往內收的側壁
    rim('燈室外框', X.LAMP, ((3.6, -.0075), (2.9, -.0035), (1.4, -.0015), (.2, -.0030), (-.3, -.0090), (-1.2, -.0450)), '亮黑')
    # 下緣棚架：往內上斜的檯面、前緣唇邊、唇上一道亮線
    LIP = [(12.6, 341.6), (60, 348.6), (102.5, 354)]
    R = []
    for dy, h in ((0, -.0030), (-2.2, -.0050), (-6.4, -.0420)):
        u = X.bc(X.rs(np.array(LIP) + [0, dy], 3, False))
        R.append([tuple(v) for v in X.BELT.f(u) + X.BELT.normal(u) * h])
    mirror(loft('燈室檯面左', R, '亮黑', cap=False, closed=False, parent=root, angle=30), '燈室檯面右', root)
    line('燈室棚架', LIP, -.0008, .0036, '亮黑', 10)
    line('燈室棚架亮線', [(x, y + .9) for x, y in LIP], .0016, .0011, '燻銀')
    # 近燈模組：獨立透明燈殼、上排四格、下排細燈、右側反光片。整排平行於轉角的弦，斜看才不會有幾格被吃掉
    SHELL = [(19.5, 315.2, 4), (66, 318, 3), (83, 332, 4), (79.5, 342, 3), (19, 336.4, 3)]
    rim('近燈殼框', SHELL, ((1.5, -.0220), (1.3, -.0125), (.4, -.0112), (-.3, -.0125), (-.5, -.0400)), '亮黑')
    pane('近燈殼罩', SHELL, -.0135, '燈罩', .0012)
    A_, B_ = X.BELT.f(X.bc([(29, 326), (62, 327)]))
    t_ = np.array([A_[0] - B_[0], A_[1] - B_[1], 0])
    span = float(np.linalg.norm(t_))
    t_ = t_ / span
    d_ = np.array([t_[1], -t_[0], 0])
    M_ = X.BELT.f(X.bc([(45, 326)]))[0]

    def cell(name, a, dz, w, h, dep, m, r=.003, dx=0):
        """a：沿弦的位置（外正內負，公尺）；dz：高度；dx：往外"""
        c = Vector(M_ + t_ * a + d_ * (dx - .034) + [0, 0, dz])
        M = frame(c, tuple(t_), tuple(d_))
        o = box(name + '左', (0, 0, 0), (w, h, dep), m, r, rot=M, parent=root)
        mirror(o, name + '右', root)
    cell('近燈座', 0, .002, span + .014, .030, .012, '燻銀', .004)
    pt = span / 4
    for i in range(4):
        a = pt * (1.5 - i)
        cell(f'近燈格{i}', a, .002, pt * .86, .0225, .006, '近燈', .002, .0070)
        for k_ in (-1, 1):                                        # 每格左右各一片細反射稜
            cell(f'近燈稜{i}{k_}', a + pt * .21 * k_, .002, .0011, .0225, .003, '燻銀', 0, .0112)
    cell('近燈隔板', -.004, -.0190, span + .030, .0040, .024, '亮黑', .001)
    cell('近燈下格', .002, -.0270, span * .62, .0060, .006, '近燈', .0015, .003)
    cell('近燈側反光', -span / 2 - .022, -.012, .0130, .0150, .004, '燻銀', .003)
    # 棚架下方的圓形雷達
    u = X.bc([(58.8, 358.4)])
    c, n = X.BELT.f(u)[0], X.BELT.normal(u)[0]
    M = Matrix.Translation(Vector(c) - Vector(n) * .0060) @ Vector((0, 1, 0)).rotation_difference(Vector(n)).to_matrix().to_4x4()
    for nm, prof, m in (('環', [(.0074, .0004), (.0080, .0014), (.0094, .0014), (.0101, 0)], '燻銀'), ('心', [(0, .0004), (.0074, .0004)], '霧黑')):
        mirror(lathe(f'前角雷達{nm}左', prof, m, 28, M, root), f'前角雷達{nm}右', root)
    # 下方導風片：亮黑外框、內凹底、一條亮條，左下角金屬亮邊
    rim('導風片框', X.SLOT, ((1.0, -.0080), (.7, -.0002), (-.4, .0012), (-2.0, .0002), (-3.2, -.0060), (-3.5, -.0130)), '亮黑')
    pane('導風片亮條', [(47, 431.4), (69, 434.6), (68, 436.4), (47, 433.2)], -.0105, '燻銀')
    line('導風片亮邊', [(22.2, 432), (22.2, 437.8, 1.8), (40.5, 439.4)], -.0012, .0013, '鍍鉻')


def emblem(name, o, n, right, r, parent):
    """橢圓環＋斜體 L"""
    M = frame(Vector(o) + Vector(n) * .002, right, n)
    k = 64
    ring = [M @ Vector((r * math.cos(2 * math.pi * i / k), r * .70 * math.sin(2 * math.pi * i / k), 0)) for i in range(k)]
    tube(name + '環', ring, .0036, '鍍鉻', 8, True, parent, up=n, flat=(1, .8))
    a, b = r, r * .70
    L = [(.18 * a, .84 * b), (-.02 * a, .90 * b), (-.56 * a, -.22 * b), (-.60 * a, -.46 * b), (-.42 * a, -.58 * b), (.60 * a, -.58 * b), (.70 * a, -.34 * b), (-.22 * a, -.34 * b), (-.26 * a, -.20 * b)]
    prism(name + 'L', L, -.0015, .0030, '鍍鉻', 'xy', .0007, 1, parent, rot=M)


def rear(P):
    root, lid = P['車身'], P['尾蓋']

    def bx_(y, z, d=0):
        p = X.BELT.inv((1, 2), [(abs(y), z)], lambda g: g[:, 0] < -2.0)
        return float(X.BELT.f(p)[0, 0] - d), X.BELT.normal(p)[0]
    x, n = bx_(0, .9488)
    M = frame((x - .0045, 0, .9488), (0, -1, 0), n)
    text('尾燈字', 'LEXUS', .030, '尾燈字', M, .0016, lid, space=1.75, sx=1.45, font=FONT)
    x, n = bx_(0, .785)
    tl = math.degrees(math.atan2(n[2], -n[0]))
    o0, nv = Vector((x, 0, .785)), Vector((n[0], 0, n[2])).normalized()
    # 車殼是弧面：取車牌範圍內最凸的高度，車牌剛好浮在上面，不會被蓋住也不會太厚
    gy, gz = np.meshgrid(np.linspace(0, .195, 14), np.linspace(-.086, .086, 14))
    q = X.BELT.f(X.BELT.inv((1, 2), np.stack([gy.ravel() + .001, .785 + gz.ravel()], 1), lambda g: g[:, 0] < -2.0))
    hp = max(0., float(((q - np.array(o0)) @ np.array(nv)).max()))
    box('後牌座', o0 + nv * (hp - .006), (.014, .388, .168), '霧黑', .006, rot=rot('Y', tl), parent=lid)
    box('後牌', o0 + nv * (hp + .0025), (.004, .380, .160), '車牌', .006, rot=rot('Y', tl), parent=lid)
    text('後牌字', 'ES 300h', .098, '車牌字', frame(o0 + nv * (hp + .0048), (0, -1, 0), nv), .0006, lid, font=FONT, sx=.86)
    x, n = bx_(0, .905)
    box('後鏡頭座', (x + .002, 0, .898), (.05, .26, .022), '亮黑', .008, parent=lid)
    lathe('後鏡頭', [(0, .006), (.007, .004), (.009, 0), (.009, -.01)], '亮黑', 20, Matrix.Translation((x - .020, .03, .892)) @ rot('Z', 90), lid)
    # 銘牌逐點貼著車殼的弧度，字才不會一頭陷進去
    o = text('車型銘牌', 'ES300h', .037, '銘牌銀', frame((0, -.452, .715), (0, -1, 0), (-1, 0, 0)), .0018, lid, font=FONT, sx=1.75, space=1.08)
    vs = o.data.vertices
    q = X.BELT.inv((1, 2), [(abs(v.co.y), v.co.z) for v in vs], lambda g: g[:, 0] < -2.0)
    for v, c, n in zip(vs, X.BELT.f(q), X.BELT.normal(q)):
        h = .0014 - v.co.x
        v.co = (c[0] + n[0] * h, -c[1] - n[1] * h, c[2] + n[2] * h)
    for i, y in enumerate((.20, .57)):
        x, n = bx_(y, .555)
        o = lathe(f'後雷達{i}左', [(0, .0012), (.0085, .001), (.0095, 0)], '漆面', 20, Matrix.Translation((x, y, .555)) @ Vector((0, 1, 0)).rotation_difference(Vector(n)).to_matrix().to_4x4(), root)
        mirror(o, f'後雷達{i}右', root)
    # 下飾板中間的亮稜線
    ring = []
    for y in np.linspace(-.44, .44, 44):
        x = bx_(y, .366)[0]
        ring.append([(x - .001, y, .372), (x - .007, y, .3685), (x - .007, y, .3645), (x + .004, y, .360)])
    loft('後下飾稜線', ring, '亮黑', parent=root, angle=40)
    # 第三煞車燈：後擋玻璃下緣內側一排小格（平常不亮）
    q = X.GREEN.inv((0, 1), [(-1.865, .001)])
    c, n = X.GREEN.f(q)[0], X.GREEN.normal(q)[0]
    M = frame(Vector((c[0], 0, c[2])) - Vector((n[0], 0, n[2])) * .016, (0, -1, 0), (n[0], 0, n[2]))
    box('高位煞車燈座', (0, 0, -.004), (.205, .016, .008), '亮黑', .003, rot=M, parent=root)
    for i in range(12):
        box(f'高位煞車燈{i}', (-.088 + .016 * i, 0, .0012), (.0125, .0068, .004), '紅反光片', .001, rot=M, parent=root)
    # 鯊魚鰭天線
    rings = []
    for t in np.linspace(0, 1, 12):
        xx = -1.18 - .175 * t
        zb = float(S.roof_c(xx)) - .004
        h = .003 + .066 * (math.sin(math.pi * min(1, t * .62)) ** 1.3) * (1 if t < .93 else .75)
        w = .004 + .026 * math.sin(math.pi * min(1, .12 + t * .70))
        rings.append([(xx - .012 * (1 - abs(math.cos(a))) * t, w * math.cos(a) * (1 if math.sin(a) < .15 else (1 - .72 * math.sin(a))), zb + max(0, math.sin(a)) * h) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)])
    loft('天線', rings, '亮黑', parent=root, angle=60)


def mirrors_(P):
    """後視鏡（跟著前門開）"""
    par = P['左前門']
    rings = []
    # 外殼：沿 Y 方向由內往外放樣
    for t in np.concatenate([.10 * (1 - np.cos(np.linspace(0, math.pi / 2, 7))), np.linspace(.13, .84, 9), 1 - .14 * (1 - np.sin(np.linspace(0, math.pi / 2, 9)))[1:]]):
        y = .872 + .212 * t
        c = 1.0
        if t < .10:
            c = math.sqrt(max(0, 1 - ((.10 - t) / .10) ** 2))
        elif t > .86:
            c = math.sqrt(max(0, 1 - ((t - .86) / .14) ** 2))
        c = max(c, .01)
        # 上緣平、下緣往外側上收，外端是圓角直邊
        zt, zb_ = 1.209 - .012 * t, 1.066 + .030 * t
        zc, hz = (zt + zb_) / 2, (zt - zb_) / 2 * (.62 + .38 * c if t > .5 else .50 + .50 * c) * (c ** .35)
        xb = .662 - .010 * t                     # 鏡面側（平）
        dx = (.118 - .034 * t) * c ** .6
        ring = []
        for a in np.linspace(0, 2 * math.pi, 32, endpoint=False):
            ca, sa = math.cos(a), math.sin(a)
            sx = math.copysign(abs(ca) ** (.80 if ca > 0 else .22), ca)
            sz = math.copysign(abs(sa) ** (.62 if ca > 0 else .40), sa)
            ring.append((xb + .022 + (sx * dx * .80 if ca > 0 else sx * .022), y, zc + sz * hz))
        rings.append(ring)
    a = loft('左前門_後視鏡殼', rings, '漆面', parent=par, angle=70)
    low = [[(p[0] + .0012, p[1] + (.0012 if i > len(rings) - 4 else 0), min(p[2], 1.100 + .10 * (p[1] - .872)) - .0012) for p in r] for i, r in enumerate(rings)]
    b = loft('左前門_後視鏡下殼', low, '亮黑', parent=par, angle=50)
    c = tube('左前門_後視鏡座', [(.755, .845, 1.045), (.745, .872, 1.062), (.725, .905, 1.085), (.708, .945, 1.108)], [.040, .036, .030, .030], '亮黑', 14, parent=par, flat=(1.1, .55), up=(0, 0, 1))
    tri = X.bs([(750, 161.3), (783, 161.3), (761, 144.5)], X.GREEN)
    q = X.GREEN.f(tri)
    n = X.GREEN.normal(tri).mean(0)
    poly = [Vector(v) + Vector(n) * .003 for v in q]
    d = loft('左前門_三角座', [[p - Vector(n) * .02 for p in poly], poly], '亮黑', parent=par, angle=20)
    m = []
    for r in rings[3:-2]:
        xs = min(p[0] for p in r)
        zs = [p[2] for p in r]
        m.append([(xs - .0010, r[0][1], min(zs) + .009), (xs - .0010, r[0][1], max(zs) - .009)])
    g = loft('左前門_鏡面', m, '鏡面', closed=False, cap=False, parent=par)
    t = tube('左前門_後視鏡方向燈', [(rings[i][0][0] + .0005, rings[i][0][1], rings[i][0][2] - .020) for i in range(8, len(rings) - 3)], .0028, '反光片', 8, parent=par)
    for o in (a, b, c, d, g, t):
        mirror(o, o.name.replace('左', '右'), P['右前門'])


def wheels(root):
    """18 吋多幅式鋁圈（ES 300h 專屬）＋235/60 R18 輪胎。只做一輪，四輪共用網格"""
    R, r0 = S.WR, .2286
    w = .235
    prof = []
    # 輪胎剖面（外側為 +Y）
    sec = [(r0 - .006, .098), (r0 + .006, .106), (r0 + .030, .1165), (r0 + .070, .1175), (r0 + .105, .112), (R - .016, .1005), (R - .005, .088), (R - .0012, .070)]
    for y in (.052, .0165, -.0165, -.052):
        sec += [(R, y + .0035), (R - .0075, y + .003), (R - .0075, y - .003), (R, y - .0035)]
    sec += [(R - .0012, -.070), (R - .005, -.088), (R - .016, -.1005), (r0 + .105, -.112), (r0 + .070, -.1175), (r0 + .030, -.1165), (r0 + .006, -.106), (r0 - .006, -.098)]
    hub = empty('輪_原型', (0, 0, 0))
    lathe('輪胎', sec, '輪胎', 96, parent=hub, angle=32)
    # 胎側文字環與胎肩溝
    for i in range(72):
        a = 2 * math.pi * i / 72
        for s in (1, -1):
            pass
    lathe('輪框', [(r0 + .008, .1035), (r0 + .0075, .1065), (r0 + .003, .1075), (r0 - .004, .1045), (r0 - .010, .094), (r0 - .016, .070), (r0 - .030, .035), (r0 - .032, -.09), (r0 + .004, -.104)], '輪圈暗面', 96, parent=hub, angle=50)
    lathe('輪框亮邊', [(r0 + .0068, .1072), (r0 + .002, .1082), (r0 - .0045, .1052), (r0 - .0052, .1040)], '輪圈亮面', 96, parent=hub)

    # 20 支輻條：粗細交錯，外端較高、往中心凹
    def spoke(i, wide):
        a = 2 * math.pi * i / 20 + math.pi / 2
        c, s = math.cos(a), math.sin(a)
        rs = np.linspace(.040 if wide else .062, r0 - .004, 14)
        rows, face = [], []
        for q in rs:
            t = (q - rs[0]) / (rs[-1] - rs[0])
            hw = (.0068 + .0052 * t) if wide else (.0032 + .0050 * t ** .8)
            y = .078 + .026 * t ** 1.5 - (.0 if wide else .006 * (1 - t))
            dep = .040 - .014 * t
            pr = lambda u, v: (q * c - u * s, v, q * s + u * c)
            rows.append([pr(-hw, y - .0022), pr(-hw * .82, y), pr(hw * .82, y), pr(hw, y - .0022), pr(hw * 1.25, y - dep), pr(-hw * 1.25, y - dep)])
            face.append([pr(-hw * .80, y + .0004), pr(hw * .80, y + .0004)])
        loft(f'輻條{i}', rows, '輪圈暗面', parent=hub, angle=40)
        loft(f'輻條亮面{i}', face, '輪圈亮面', closed=False, cap=False, parent=hub)
    for i in range(20):
        spoke(i, i % 2 == 0)
    lathe('輪轂', [(0, .0745), (.034, .0745), (.0375, .076), (.040, .0755), (.060, .0745), (.072, .071), (.084, .060), (.088, .030)], '輪圈暗面', 60, parent=hub)
    lathe('輪轂蓋', [(0, .0800), (.026, .0800), (.0305, .0785), (.032, .0745)], '亮黑', 40, parent=hub)
    emblem('輪標', (0, .0795, 0), (0, 1, 0), (-1, 0, 0), .020, hub)
    for i in range(5):
        a = 2 * math.pi * i / 5 + math.pi / 2
        M = Matrix.Translation((.0572 * math.cos(a), 0, .0572 * math.sin(a)))
        lathe(f'螺帽座{i}', [(.0145, .076), (.0125, .0705), (.0125, .06)], '輪圈暗面', 20, M, hub)
        lathe(f'螺帽{i}', [(0, .0830), (.006, .0826), (.0095, .080), (.0098, .066)], '鍍鉻', 12, M, hub, angle=60)
    lathe('煞車碟', [(.060, .010), (.158, .010), (.158, -.016), (.060, -.016)], '煞車碟', 64, parent=hub, closed=True, angle=30)
    lathe('碟盤中心', [(0, .030), (.070, .030), (.075, .010)], '卡鉗', 40, parent=hub)
    return hub


def place_wheels(root, hub):
    """合併成一個網格後放到四個輪位"""
    import bpy
    from core import coll
    parts = [o for o in hub.children]
    dg = {}
    for o in parts:
        dg.setdefault(o.data.materials[0].name, []).append(o)
    pro = {}
    for m, os in dg.items():
        for q in bpy.context.selected_objects:
            q.select_set(False)
        for q in os:
            q.select_set(True)
        bpy.context.view_layer.objects.active = os[0]
        if len(os) > 1:
            bpy.ops.object.join()
        pro[m] = bpy.context.view_layer.objects.active
    out = []
    for nm, x, y in (('左前輪', S.FX, .8275), ('右前輪', S.FX, -.8275), ('左後輪', S.RX, .8465), ('右後輪', S.RX, -.8465)):
        e = empty(nm, (x, y, S.WR), parent=root)
        if y < 0:
            e.rotation_euler = (0, 0, math.pi)
        for m, o in pro.items():
            if m in ('煞車碟', '卡鉗'):
                continue
            q = bpy.data.objects.new(f'{nm}_{m}', o.data)
            coll('車輪').objects.link(q)
            q.parent = e
        for m in ('煞車碟', '卡鉗'):
            if m in pro:
                q = bpy.data.objects.new(f'{nm}_{m}', pro[m].data)
                coll('車輪').objects.link(q)
                q.parent = root
                q.location = (x, y, S.WR)
                if y < 0:
                    q.rotation_euler = (0, 0, math.pi)
        s = 1 if y > 0 else -1
        a0 = math.pi * (.88 if x > 0 else .12)
        ring = []
        for t in np.linspace(-.42, .42, 10):
            a = a0 + t
            ring.append([(x + rr * math.cos(a), y + s * yy, S.WR + rr * math.sin(a)) for rr, yy in ((.105, .045), (.172, .045), (.172, -.050), (.105, -.050))])
        loft(f'{nm}_卡鉗體', ring, '卡鉗', parent=root, collection='車輪', angle=30)
        out.append(e)
    for o in list(pro.values()):
        bpy.data.objects.remove(o)
    bpy.data.objects.remove(hub)
    return out


def cowl(P):
    root = P['車身']
    # 前擋下方飾板＋雨刷
    yy = np.linspace(-.80, .80, 40)

    def ln(y, k):
        x = 1.150 - .22 * (abs(y) / .865) ** 2.2
        z = 1.083 - .026 * (abs(y) / .865) ** 2
        return (x + .012, y, z - .010) if k == 0 else (x - .055, y, z - .014) if k == 1 else (x - .10, y, z - .05)
    loft('雨刷蓋板', [[ln(y, 0), ln(y, 1), ln(y, 2)] for y in yy], '霧黑', closed=False, cap=False, parent=root)
    for i, (y0, y1) in enumerate(((.62, .02), (-.02, -.60))):
        pts = []
        for t in np.linspace(0, 1, 16):
            y = y0 + (y1 - y0) * t
            q = X.GREEN.inv((0, 1), [(1.139 - .010 * t - .22 * (abs(y) / .865) ** 2.2, abs(y))])
            v, n = X.GREEN.f(q)[0], X.GREEN.normal(q)[0]
            if y < 0:
                v, n = v * [1, -1, 1], n * [1, -1, 1]
            pts.append(tuple(v + n * .007))
        tube(f'雨刷{i}', pts, .0055, '霧黑', 8, parent=root, flat=(.7, 1.2))
        # 支臂：從蓋板的轉軸斜著搭到刷片中段，實車從引擎蓋後緣只露出這一小截
        yb = y0 - .045
        piv = Vector((1.150 - .22 * (abs(yb) / .865) ** 2.2 - .012, yb, 1.083 - .026 * (abs(yb) / .865) ** 2 - .004))
        mid = Vector(pts[8])
        up_ = Vector((.35, 0, 1)).normalized()
        tube(f'雨刷支臂{i}', [piv + up_ * .010, piv.lerp(mid, .25) + up_ * .017, piv.lerp(mid, .7) + up_ * .015, mid + up_ * .009], [.0085, .0075, .0058, .0050], '霧黑', 10, parent=root, flat=(1.3, .7))
        lathe(f'雨刷轉軸{i}', [(0, .016), (.009, .0155), (.0115, .012), (.0125, 0), (.0125, -.006)], '霧黑', 20, Matrix.Translation(piv), root)
    for i, y in enumerate((.30, -.30)):                            # 噴水頭
        box(f'噴水頭{i}', (1.150 - .22 * (abs(y) / .865) ** 2.2 - .016, y, 1.083 - .026 * (abs(y) / .865) ** 2 - .002), (.016, .024, .009), '霧黑', .003, parent=root)


def fuel(P):
    """油箱蓋（油電車在左後葉子板）"""
    q = X.bs(X.rs(rounded([(214, 186.5), (243, 185.4), (243.6, 203), (216, 204)], 4, True), 2))
    from core import ribbon
    a, b = ribbon(q, .0020, True)
    k = len(q)
    v = np.vstack([X.BELT.f(a) + X.BELT.normal(a) * .0004, X.BELT.f(b) + X.BELT.normal(b) * .0004])
    F = [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)]
    n = np.vstack([X.BELT.normal(a), X.BELT.normal(b)])
    if np.cross(v[1] - v[0], v[k] - v[0]) @ n[0] < 0:
        F = [f[::-1] for f in F]
    obj('油箱蓋縫', Part(v, F, n), '膠條', P['車身'])
