"""車室：依官網 ES 300h 頂級版內裝照（左駕、14 吋中控、12.3 吋儀表、煥映白豪華皮革、弦影雷雕飾板、環景 LED）。"""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

import exterior as X
import surfaces as S
from core import MATS, Part, attach, cut, empty, mat, obj, resample, ribbon, rounded, skin, smooth, sstep
from seats import seat_front, seat_rear
from kit import box, frame, grid, lathe, loft, mirror, prism, rot, text, tube

FONT = 'C:/Windows/Fonts/bahnschrift.ttf'
PER = .020  # 打洞皮革貼圖一格的尺寸（公尺）


def tex(material, png, inp='Base Color', emit=0):
    m = MATS[material]
    nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(png, check_existing=True)
    b = nt.nodes['Principled BSDF']
    nt.links.new(t.outputs['Color'], b.inputs[inp])
    if emit:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit


def materials(tx):
    mat('皮革', (.74, .73, .69), .48, spec=.4)
    mat('皮革打洞', (.72, .71, .67), .55, spec=.35)
    mat('縫線', (.42, .41, .38), .7)
    mat('內裝深色', (.042, .044, .049), .60, spec=.35)
    mat('內裝軟質', (.046, .049, .055), .66, spec=.32)
    mat('方向盤皮', (.060, .062, .067), .50, spec=.4)
    mat('鞍座灰', (.115, .118, .125), .46, .15, spec=.4)
    mat('儀表麂皮', (.270, .270, .274), .58, spec=.35)
    mat('格紋', (.2, .2, .2), .5)
    mat('門飾板', (.72, .71, .67), .55, spec=.35)
    mat('標示藍', (.05, .22, .60), .5, emit=(.15, .5, 1), power=.8)
    mat('安全帶白', (.62, .61, .57), .80, spec=.25)
    mat('深銀', (.26, .26, .265), .30, 1)
    mat('頂篷', (.042, .042, .045), .92, spec=.2)
    mat('地毯', (.030, .041, .046), .97, spec=.1)
    mat('內裝亮黑', (.010, .010, .011), .12, 0, .6)
    mat('內裝銀', (.62, .63, .65), .28, 1)
    mat('飾板', (.60, .61, .62), .38, .25, .2)
    mat('氛圍燈', (.55, .80, 1), .4, emit=(.25, .62, 1), power=2.2)
    mat('螢幕', (0, 0, 0), .12, 0, .5)
    mat('儀表', (0, 0, 0), .12, 0, .5)
    mat('內裝標示', (.75, .77, .80), .5, emit=(.8, .85, .9), power=.5)
    mat('警示紅', (.55, .03, .02), .4)
    mat('安全帶', (.20, .20, .19), .85)
    mat('照後鏡面', (.75, .77, .79), .03, 1)
    tex('皮革打洞', tx + '/perf.png')
    tex('飾板', tx + '/laser.png')
    tex('門飾板', tx + '/door.png')
    tex('格紋', tx + '/weave.png')
    tex('螢幕', tx + '/screen.png', emit=.9)
    tex('儀表', tx + '/cluster.png', emit=.9)


def planar(ax, s, o=(0, 0)):
    return lambda co, n: np.stack([co[:, ax[0]] / s + o[0], co[:, ax[1]] / s + o[1]], 1)


# ---------- 座椅 ----------
def pad(name, spine, prof, material, parent, seg=40, cap=6, uvs=None, capf=.06, **k):
    """皮革軟墊：spine=[(x,z)] 由下往上的中心線；prof(t)→(半寬, 前厚, 後厚, 側翼高, 側翼寬比例)"""
    n = 34
    if abs(spine[-1][0] - spine[0][0]) > abs(spine[-1][1] - spine[0][1]) and spine[-1][0] > spine[0][0]:
        spine, prof0 = spine[::-1], prof
        prof = lambda t: prof0(1 - t)
    C = smooth(spine, n, False)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    T = d / d[-1]
    tg = np.gradient(C, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None]
    rings = []
    ts = (1 - np.cos(np.linspace(0, math.pi / 2, cap))) * capf
    TT = np.concatenate([ts, np.linspace(capf + .015, .985 - capf, 22), 1 - ts[::-1]])
    for t in TT:
        c = np.array([np.interp(t, T, C[:, 0]), np.interp(t, T, C[:, 1])])
        g = np.array([np.interp(t, T, tg[:, 0]), np.interp(t, T, tg[:, 1])])
        nn = np.array([g[1], -g[0]])  # 朝前（坐的那一面）
        w, f, b, h, wr = prof(t)
        e = min(t, 1 - t) / capf
        q = math.sqrt(max(0, 1 - (1 - min(1, e)) ** 2))
        q = .10 + .90 * q
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ca, sa = math.cos(a), math.sin(a)
            y = math.copysign(abs(ca) ** .55, ca)
            s = math.copysign(abs(sa) ** .62, sa)
            yy = y * (w - (1 - q) * .035)
            bol = h * sstep(wr, wr + .22, abs(y)) * (1 - .55 * sstep(.90, 1.0, abs(y))) if sa > 0 else 0
            # 中央墊與側翼之間的縫線凹溝
            grv = -.0065 * math.exp(-((abs(y) - wr) / .035) ** 2) * (1 if sa > .3 else 0) * min(1, e)
            off = s * (f if sa > 0 else b) * q + (bol + grv) * q * max(0, sa) ** .5
            p = c + nn * off
            ring.append((p[0], yy, p[1]))
        rings.append(ring)
    o = loft(name, rings, material, parent=parent, angle=80, uv=uvs, **k)
    return o


def belts(par):
    """安全帶：前座從 B 柱導環垂下；後座從椅背肩部的出口貼著椅背往下到扣舌"""
    k = dict(parent=par, collection='車室')
    for s, n in ((1, '左'), (-1, '右')):
        P = [(-.262, .712, 1.215), (-.255, .728, 1.00), (-.248, .742, .72), (-.240, .748, .45)]
        V = [[Vector((p[0] - .024, s * p[1], p[2])), Vector((p[0] + .024, s * p[1], p[2]))] for p in P]
        loft(f'前安全帶{n}', V, '安全帶白', closed=False, cap=False, **k)
        box(f'前安全帶座{n}', (-.262, s * .728, 1.225), (.082, .016, .170), '內裝深色', .012, 3, **k)
        box(f'前安全帶導環{n}', (-.262, s * .708, 1.232), (.070, .022, .040), '內裝亮黑', .010, 3, **k)
        box(f'前安全帶舌片{n}', (-.250, s * .733, .800), (.058, .012, .034), '內裝深色', .005, 3, **k)
    BK = np.array([(-1.150, .50), (-1.215, .66), (-1.300, .86), (-1.385, 1.040)])
    for y0, y1, y2, n in ((.560, .565, .600, '左'), (-.560, -.565, -.600, '右'), (.205, .225, .235, '中')):
        C = smooth(BK, 40, False)
        d = np.gradient(C, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        nn = np.stack([d[:, 1], -d[:, 0]], 1)
        R = []
        for t in np.linspace(.13, .985, 26):
            i = t * (len(C) - 1)
            c = np.array([np.interp(i, range(len(C)), C[:, q]) for q in (0, 1)]) + np.array([np.interp(i, range(len(C)), nn[:, q]) for q in (0, 1)]) * (.076 - .010 * t)
            y = np.interp(t, [.13, .6, .985], [y2, y1, y0])
            R.append([(c[0], y - .023, c[1]), (c[0], y + .023, c[1])])
        R.append([(-1.415, y0 - .023, 1.070), (-1.415, y0 + .023, 1.070)])
        loft(f'後安全帶{n}', R, '安全帶白', closed=False, cap=False, **k)
        c = R[1]
        box(f'後安全帶舌片{n}', ((c[0][0] + .006), (c[0][1] + c[1][1]) / 2, c[0][2] + .02), (.012, .060, .034), '內裝深色', .005, 3, rot=rot('Y', 22), **k)
        box(f'後安全帶出口{n}', (-1.402, y0, 1.066), (.050, .066, .014), '內裝深色', .005, 3, rot=rot('Y', 12), **k)


# ---------- 儀表台 ----------
def dash(par):
    k = dict(parent=par, collection='車室')
    # 上半：柔軟深色；用 (x,z) 剖面沿 Y 放樣，兩側往後彎
    def sweep(name, prof, material, ymax=.775, n=44, lift=None, **kw):
        rings = []
        for y in np.linspace(-ymax, ymax, n):
            a = abs(y) / .775
            dx = -.055 * a ** 3
            dz = -.012 * a ** 2
            ring = [(x + dx, y, z + dz + (lift(x, y) if lift else 0)) for x, z in prof]
            rings.append(ring)
        return loft(name, rings, material, angle=35, **{**k, **kw})
    sweep('儀表台上部', rounded([(1.12, 1.030), (1.00, 1.052), (.80, 1.052), (.665, 1.030, .02), (.640, .985, .02), (.655, .930), (.80, .900), (1.12, .90)], .03, True), '內裝軟質', lift=lambda x, y: .010 * math.exp(-((y - .385) / .25) ** 2) if x < .95 else 0)
    # 出風口／飾條凹槽
    sweep('儀表台凹槽', rounded([(.70, .938), (.652, .938), (.652, .888), (.70, .888)], .002, True), '內裝亮黑')
    sweep('儀表台層板', rounded([(.72, .892), (.628, .892, .010), (.606, .880, .008), (.606, .858, .008), (.632, .846, .006), (.72, .846)], 0, True), '內裝深色', ymax=.770)
    # 副駕側光條（弦影雷雕飾條＋環景 LED）
    yy = np.linspace(-.735, -.155, 24)

    def fx(y, x0):
        a = abs(y) / .775
        return x0 - .055 * a ** 3, -.012 * a ** 2
    for nm, z0, z1, x0, m in (('飾條', .902, .914, .6480, '飾板'), ('氛圍燈_飾條', .9175, .9195, .6478, '氛圍燈'), ('出風口葉片1', .924, .9265, .648, '內裝深色'), ('出風口葉片2', .930, .9325, .648, '內裝深色')):
        R = []
        for y in yy:
            x, dz = fx(y, x0)
            R.append([(x, y, z0 + dz), (x, y, z1 + dz), (x + .02, y, z1 + dz), (x + .02, y, z0 + dz)])
        loft('儀表台_' + nm, R, m, angle=30, uv=planar((1, 2), .12), **k)
    yy = np.linspace(.60, .745, 8)
    for i, z in enumerate((.903, .911, .919, .927)):
        R = []
        for y in yy:
            x, dz = fx(y, .649)
            R.append([(x, y, z + dz), (x, y, z + .003 + dz), (x + .02, y, z + .003 + dz), (x + .02, y, z + dz)])
        loft(f'左出風口葉片{i}', R, '內裝深色', angle=30, **k)
    # 下半：淺色皮革＋手套箱
    sweep('儀表台下部', rounded([(.80, .850), (.640, .848, .012), (.622, .800, .035), (.665, .715, .04), (.80, .660)], 0, True), '皮革', ymax=.765, uv=planar((1, 2), .1))
    box('手套箱縫', (.628, -.44, .795), (.004, .43, .003), '縫線', 0, rot=rot('Y', 0), **k)
    sweep('儀表台底', rounded([(1.10, .66), (.78, .665), (.76, .56), (1.10, .50)], .02, True), '內裝深色', ymax=.75)
    # 中央出風口＋啟動鈕＋警示燈
    box('中央出風口', (.612, .010, .815), (.050, .40, .046), '內裝亮黑', .010, 3, rot=rot('Y', -12), **k)
    for i, z in enumerate((.803, .813, .823)):
        box(f'中央出風口葉片{i}', (.590, .010, z), (.020, .37, .0022), '內裝深色', 0, rot=rot('Y', -12), **k)
    box('警示燈鈕', (.584, -.020, .814), (.012, .042, .032), '內裝深色', .004, rot=rot('Y', -12), **k)
    prism('警示燈三角', [(-.012, -.009), (.012, -.009), (0, .012)], -.0055, -.0065, '警示紅', 'yz', at=(.584, -.020, .814), rot=rot('Y', -12), **k)
    lathe('啟動鈕', [(0, .009), (.0155, .009), (.0165, .007), (.0165, -.004)], '內裝亮黑', 32, Matrix.Translation((.592, .232, .818)) @ rot('Z', 90), **k)
    lathe('啟動鈕環', [(.0165, .008), (.0185, .0085), (.020, .006), (.020, -.004)], '內裝銀', 32, Matrix.Translation((.592, .232, .818)) @ rot('Z', 90), **k)
    text('啟動鈕字', 'POWER', .0052, '內裝標示', frame((.5825, .232, .820), (0, -1, 0), (-1, 0, 0)), .0002, par, '車室', font=FONT)
    # 觸控層板上的隱藏按鈕與旋鈕
    box('音量旋鈕座', (.603, 0, .871), (.016, .070, .020), '內裝銀', .005, 3, **k)
    for nm, za, zb, xa, m, ylim in (('層板銀線', .8925, .8950, .6235, '內裝銀', .765), ('層板格紋', .8925, .8932, .6275, '格紋', .765)):
        rr = []
        for y in np.linspace(-ylim, ylim, 40):
            x, dz = fx(y, xa)
            wd = .0035 if m == '內裝銀' else .022
            rr.append([(x, y, za + dz), (x, y, zb + dz), (x + wd, y, zb + dz), (x + wd, y, za + dz)])
        loft(nm, rr, m, angle=30, uv=planar((1, 0), .024), **k)
    lathe('音量旋鈕', [(0, .026), (.0085, .026), (.009, .024), (.009, -.024), (.0085, -.026), (0, -.026)], '內裝銀', 24, Matrix.Translation((.599, 0, .874)), **k)
    for i, (y, c) in enumerate(((.150, 1), (.118, 2), (.082, 0), (-.082, 0), (-.118, 1), (-.150, 2), (.50, 0), (.55, 0), (.60, 0), (.65, 0))):
        x, dz = fx(y, .6045)
        box(f'觸控圖示{i}', (x, y, .869 + dz), (.002, .009, .0045), {0: '內裝標示', 1: '標示藍', 2: '警示紅'}[c], .0008, **k)
    # 14 吋中控螢幕
    R = rot('Y', 9)
    c = Vector((.600, .012, .985))
    box('中控螢幕殼', c + Vector((.008, 0, 0)), (.014, .332, .216), '內裝亮黑', .006, 3, rot=R, **k)
    q = grid('中控螢幕', lambda u, v: tuple(Matrix.Translation(c) @ R @ Vector((-.0006, .161 - .322 * u, -.103 + .206 * v))), 1, 1, '螢幕', flip=False, uv=lambda co, n: np.stack([(.012 + .161 - co[:, 1]) / .322, (co[:, 2] - co[:, 2].min()) / (co[:, 2].max() - co[:, 2].min())], 1), **k)
    box('中控螢幕座', (.640, .012, .955), (.060, .20, .09), '內裝深色', .010, rot=R, **k)
    # 12.3 吋儀表（梯形）與遮罩
    yc = .385
    tr = [(-.172, .908), (-.180, .955), (-.150, 1.012), (.150, 1.012), (.180, .955), (.172, .908)]
    x0 = .618
    prism('儀表底', rounded([(yc + a, b) for a, b in tr], .014, True), x0, x0 + .02, '內裝亮黑', 'yz', .002, **k)
    P = rounded([(yc + a * .955, .960 + (b - .960) * .90) for a, b in tr], .012, True)
    me = Part([(x0 - .0012, a, b) for a, b in P], [tuple(range(len(P)))], [(-1, 0, 0)] * len(P))
    obj('儀表螢幕', me, '儀表', par, '車室', uv=lambda co: np.stack([(yc + .172 - co[:, 1]) / .344, (co[:, 2] - .906) / .104], 1))
    # 儀表周圍的淺灰大飾板：下緣高過左出風口、往車門側延伸，外圈一條銀線（照實車）
    dx_ = lambda y: -.055 * (abs(y) / .775) ** 3
    face = lambda z: float(np.interp(z, [.930, .985, 1.030], [.655, .640, .665]))
    out_ = np.array(rounded([(-.205, .900), (-.222, .935), (-.205, .992), (-.150, 1.024), (.150, 1.024), (.212, 1.006), (.285, .982), (.306, .952), (.292, .9410), (.206, .9400), (.190, .900)], .010, True))
    in_ = np.array(rounded([(a_ * .985, .960 + (b_ - .960) * .97) for a_, b_ in tr], .013, True))

    def ray(poly, th, c=(0, .958)):
        d = np.array([math.cos(th), math.sin(th)])
        best = 0
        for p, q in zip(poly, np.roll(poly, -1, 0)):
            p, q = p - c, q - c
            e_ = q - p
            den = d[0] * e_[1] - d[1] * e_[0]
            if abs(den) > 1e-12:
                r_, u_ = (p[0] * e_[1] - p[1] * e_[0]) / den, (p[0] * d[1] - p[1] * d[0]) / den
                if r_ > 0 and -1e-9 <= u_ <= 1 + 1e-9:
                    best = max(best, r_)
        return best
    th = np.unique(np.concatenate([np.linspace(-math.pi, math.pi, 120, endpoint=False), np.arctan2(out_[:, 1] - .958, out_[:, 0]), np.arctan2(in_[:, 1] - .958, in_[:, 0])]))
    ro, ri = np.array([ray(out_, t) for t in th]), np.array([ray(in_, t) for t in th])

    def pt_(i, k, d=0):
        r_ = ri[i] + (ro[i] - ri[i]) * k
        y, z = yc + r_ * math.cos(th[i]), .958 + r_ * math.sin(th[i])
        yo, zo = yc + ro[i] * math.cos(th[i]), .958 + ro[i] * math.sin(th[i])
        return ((x0 - .0015) * (1 - k) + (face(zo) + dx_(yo) - .008) * k + d, y, z)
    ids = range(len(th))
    loft('儀表飾板', [[pt_(i, 1, .024) for i in ids]] + [[pt_(i, k_) for i in ids] for k_ in (1, .97, .75, .5, .25, .03, 0)] + [[pt_(i, 0, .016) for i in ids]], '儀表麂皮', cap=False, angle=35, **k)
    side_ = [i for i in ids if ro[i] * math.cos(th[i]) > .150]
    tube('儀表銀線', [pt_(i, 1, -.0010) for i in side_], .0017, '內裝銀', 6, **k)
    # 遮罩：平頂梯形，左肩往下順到飾板外緣
    hp = np.array(rounded([(-.238, .962), (-.207, 1.014), (-.150, 1.054), (.150, 1.054), (.220, 1.026), (.288, .996)], .030, False))
    ln_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(hp, axis=0), axis=1))])
    hd = []
    for t in np.linspace(0, 1, 48):
        y, z = yc + np.interp(t * ln_[-1], ln_, hp[:, 0]), float(np.interp(t * ln_[-1], ln_, hp[:, 1]))
        yi, zi = yc + (y - yc) * .925, .925 + (z - .925) * .82
        xf = .574 + .020 * abs(2 * t - 1) ** 3 + .6 * dx_(y)
        hd.append([(xf + .008, yi, zi), (xf, (y + yi) / 2, (z + zi) / 2 + .003), (xf + .010, y, z), (.76 + dx_(y), yc + (y - yc) * .98, z - .006), (.70 + dx_(y), yi, zi - .002)])
    loft('儀表遮罩', hd, '內裝軟質', cap=False, angle=50, **k)
    # 抬頭顯示器開口
    box('抬頭顯示器', (.80, .385, 1.0665), (.13, .20, .004), '內裝亮黑', .0018, **k)
    lathe('中置喇叭', [(0, .003), (.030, .003), (.034, 0)], '內裝深色', 36, Matrix.Translation((.93, 0, 1.049)) @ rot('X', 90), **k)
    for s in (1, -1):
        lathe(f'A柱喇叭{s}', [(0, .003), (.024, .0025), (.028, 0)], '內裝深色', 32, Matrix.Translation((.86, s * .69, 1.034)) @ rot('X', 90), **k)


def steering(par):
    T = Matrix.Translation((.452, .385, .925)) @ rot('Y', 24)  # 盤面朝向駕駛
    e = empty('方向盤', (.452, .385, .925), '車室', par)
    k = dict(parent=e, collection='車室')
    n = 80
    ring = [T @ Vector((0, .183 * math.cos(2 * math.pi * i / n), .181 * math.sin(2 * math.pi * i / n) * (1 if math.sin(2 * math.pi * i / n) > 0 else .975))) for i in range(n)]
    tube('方向盤環', ring, .0165, '方向盤皮', 16, True, flat=(1, 1.02), up=(-.9, 0, .4), **k)
    # 中央蓋：圓角六邊形
    hx = [(-.062, -.050), (-.078, .012), (-.055, .052), (.055, .052), (.078, .012), (.062, -.050), (.030, -.074), (-.030, -.074)]
    H = rounded(hx, .022, True)
    rings = []
    for f, x in ((1.02, .030), (1.02, .004), (1.0, -.012), (.94, -.021), (.80, -.026), (.4, -.028), (.02, -.0285)):
        rings.append([T @ Vector((x + .012, y * f, z * f - .004 * (1 - f))) for y, z in H])
    loft('方向盤中央', rings, '方向盤皮', angle=50, **k)
    text('方向盤字', 'LEXUS', .0125, '內裝銀', T @ frame((-.0166, 0, .010), (0, -1, 0), (-1, 0, 0)), .0022, e, '車室', space=1.9, sx=1.5, font=FONT)
    ord_ = lambda p, s: p if s > 0 else p[::-1]
    for s in (1, -1):
        sp = [(s * .058, .046), (s * .172, .036, .014), (s * .174, -.012, .014), (s * .120, -.032), (s * .058, -.036)]
        prism(f'方向盤輻{s}', ord_(rounded(sp, .006, True), s), -.009, .014, '方向盤皮', 'yz', .003, 2, rot=T, **k)
        fr = [(s * .078, .038), (s * .145, .032), (s * .143, -.010), (s * .083, -.013)]
        prism(f'方向盤鍵框{s}', ord_(rounded(fr, .009, True), s), -.0135, -.007, '內裝銀', 'yz', .0012, 2, rot=T, **k)
        c = np.mean(np.array(fr), 0)
        prism(f'方向盤鍵區{s}', ord_(rounded([tuple(c + (np.array(p) - c) * [.93, .88]) for p in fr], .007, True), s), -.0150, -.010, '方向盤皮', 'yz', .001, rot=T, **k)
        for i, (dy, dz) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            box(f'方向盤刻線{s}{i}', (0, 0, 0), (.0010, .0125, .0020), '深銀', .0004, rot=T @ Matrix.Translation((-.0152, c[0] + dy * .0125, c[1] + dz * .0085)) @ rot('X', 38 * dy * dz), **k)
        tube(f'方向盤滾輪{s}', [T @ Vector((-.0125, s * .084, -.0225)), T @ Vector((-.0125, s * .138, -.0185))], .0040, '內裝銀', 10, **k)
        bar = [(s * .021, -.066), (s * .034, -.066), (s * .029, -.150, .006), (s * .016, -.166), (0, -.166), (0, -.146), (s * .012, -.146), (s * .018, -.132)]
        prism(f'方向盤下輻{s}', ord_(rounded(bar, 0, True), s), -.0125, .006, '內裝銀', 'yz', .0012, 2, rot=T, **k)
        prism(f'方向盤下輻底{s}', ord_([(0, -.060), (s * .040, -.060), (s * .034, -.160), (0, -.160)], s), -.006, .010, '內裝深色', 'yz', .002, rot=T, **k)
        st = Matrix.Translation((.520, .385, .930)) @ rot('Y', 24)
        tube(f'撥桿{s}', [st @ Vector((0, s * .035, .015)), st @ Vector((-.008, s * .100, .030)), st @ Vector((-.014, s * .165, .038))], [.0075, .0085, .0115], '內裝深色', 12, parent=par, collection='車室')
        a, b = st @ Vector((-.0138, s * .163, .0378)), st @ Vector((-.0148, s * .1705, .0390))
        tube(f'撥桿銀{s}', [a, b], .0105, '內裝銀', 6, parent=par, collection='車室')
    tube('轉向柱', [(.475, .385, .915), (.60, .385, .858), (.72, .385, .80)], [.048, .056, .062], '內裝深色', 24, parent=par, collection='車室')
    return e


def console(par):
    k = dict(parent=par, collection='車室')
    # 主體：由儀表台往後，兩側淺色飾邊
    def body(name, ys, zf, x0, x1, m, n=16, **kw):
        R = []
        for t in np.linspace(0, 1, n):
            x = x0 + (x1 - x0) * t
            R.append([(x, y, z) for y, z in zf(t)])
        return loft(name, R, m, angle=40, **{**k, **kw})
    top = lambda t: .690 - .055 * t ** .8
    zc = lambda x: top(1 - min(1, max(0, (x + .42) / 1.08)))
    body('中央鞍座', 0, lambda t: rounded([(-.106, .33), (-.112, top(1 - t) - .090, .012), (.112, top(1 - t) - .090, .012), (.106, .33)], 0, True), -.42, .66, '內裝深色')
    body('中央鞍座後段', 0, lambda t: rounded([(-.106, .50), (-.110, zc(-.42 + .54 * t) - .008, .010), (.110, zc(-.42 + .54 * t) - .008, .010), (.106, .50)], 0, True), -.42, .118, '內裝深色', n=8)
    for s in (1, -1):
        zz = lambda t: zc(-.30 + .955 * t)
        low = lambda t: .062 + .150 * float(sstep(.66, .93, t))   # 側邊奶油白飾帶，前端往下張開成翼片
        body(f'鞍座飾邊{s}', 0, lambda t: rounded([(s * .110, zz(t) - low(t)), (s * .109, zz(t) + .007, .004), (s * .124, zz(t) + .006, .008), (s * .131, zz(t) - low(t) * .9, .010)], 0, True), -.30, .655, '皮革', n=24)
        body(f'鞍座格紋{s}', 0, lambda t: [(s * .098, zc(.10 + .555 * t) + .0015), (s * .1095, zc(.10 + .555 * t) + .0062), (s * .1095, zc(.10 + .555 * t) - .012), (s * .098, zc(.10 + .555 * t) - .012)], .10, .655, '格紋', uv=planar((0, 1), .030))
        body(f'鞍座內壁{s}', 0, lambda t: [(s * .0975, zc(.10 + .555 * t) - .002), (s * .106, zc(.10 + .555 * t) - .002), (s * .106, zc(.10 + .555 * t) - .10), (s * .0975, zc(.10 + .555 * t) - .10)], .10, .655, '內裝深色')

    def plate(name, x0, x1, y0, y1, h0, h1, m, r=.0, ed=.0012, poly=None, **kw):
        """貼著鞍座斜面的平板"""
        P = poly or rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, True)
        o = prism(name, P, h0, h1, m, 'xy', ed, 2, **{**k, **kw})
        for v in o.data.vertices:
            v.co.z += zc(v.co.x)
        return o
    G = '鞍座灰'
    for i, q in enumerate(((.402, .428, -.098, .098), (.112, .402, -.098, -.087), (.112, .402, .013, .036), (.112, .402, .081, .098))):
        plate(f'鞍座面板{i}', *q, -.014, 0, G, ed=.0010)
    # 換檔區：亮黑面板、P 鈕、銀色撥桿、V 形飾線
    plate('換檔面板', .262, .402, .036, .081, -.012, -.002, '內裝亮黑', ed=.0005)
    plate('P檔框', .372, .396, .0425, .0745, -.004, .0012, '內裝銀', .004, .0006)
    plate('P檔鈕', .3735, .3945, .0440, .0730, -.003, .0022, '內裝亮黑', .003, .0008)
    lab = lambda nm, tx_, x, y, h, up=.0026: text(nm, tx_, h, '內裝標示', frame((x, y, zc(x) + up), (0, -1, 0), (0, 0, 1)), .0002, par, '車室', font=FONT)
    lab('P檔字', 'P', .384, .0585, .010)
    lab('檔位字1', 'R', .3655, .056, .0062, -.0016)
    lab('檔位字2', 'N', .3580, .054, .0062, -.0016)
    lab('檔位字3', 'D/B', .3505, .056, .0062, -.0016)
    M = Matrix.Translation((.312, .0585, zc(.312) + .016)) @ rot('Y', 24)
    prism('排檔撥桿', rounded([(-.0155, -.020), (.0155, -.020), (.0185, .019, .005), (-.0185, .019, .005)], 0, True), -.010, .009, '內裝銀', 'yz', .0025, 3, rot=M, **k)
    prism('排檔撥桿網紋', [(-.0110, -.016), (.0110, -.016), (.0135, .0140), (-.0135, .0140)], -.0112, -.0095, '格紋', 'yz', .0004, rot=M, uv=planar((1, 2), .010), **k)
    for j in range(4):
        for a in (1, -1):
            tube(f'排檔V線{j}{a}', [(.2635 + .0034 * j, .0585, zc(.265) - .0005), (.2745 + .0034 * j, .0585 + a * .0215, zc(.275) - .0005)], .0007, '內裝銀', 5, **k)
    # 三顆按鍵：手煞車、HOLD、EV；旁邊直紋
    plate('按鍵底', .112, .262, .036, .081, -.013, -.0035, G, ed=.0005)
    for j, y in enumerate((.0385, .0405, .0425, .0745, .0765, .0785)):
        plate(f'按鍵直紋{j}', .114, .258, y - .0006, y + .0006, -.004, -.0022, '內裝深色', ed=0)
    plate('按鍵凹槽', .232, .252, .045, .072, -.0060, -.0030, '內裝亮黑', .004, .0004)
    for j, (x, tx_) in enumerate(((.211, '(P)'), (.173, 'HOLD'), (.135, 'EV'))):
        plate(f'鞍座按鍵{j}', x - .0165, x + .0165, .045, .072, -.006, .0010, '內裝深色', .002, .0012)
        lab(f'鞍座按鍵字{j}', tx_, x, .0585, .0085 if j != 1 else .0062, .0014)
    # 杯架：前後兩個圓形杯筒（照實車，拉蓋收在後方），銀色把手在最後面
    from core import coll
    cy, r = -.037, .0375
    for i, (x0, x1) in enumerate(((.268, .402), (.134, .268))):
        cx = (x0 + x1) / 2
        rc = [(x1, a) for a in np.linspace(-.087, .013, 9)] + [(b, .013) for b in np.linspace(x1, x0, 9)[1:]] + [(x0, a) for a in np.linspace(.013, -.087, 9)[1:]] + [(b, -.087) for b in np.linspace(x0, x1, 9)[1:-1]]
        V, F = [], []
        for x, y in rc:
            a = math.atan2(y - cy, x - cx)
            joint = abs(x - .268) < 1e-6 and -.086 < y < .012        # 兩杯之間不立牆，連成一片
            V += [(x, y, zc(x) - .016), (cx + r * math.cos(a), cy + r * math.sin(a), zc(cx + r * math.cos(a)) - .018), (cx + r * .93 * math.cos(a), cy + r * .93 * math.sin(a), zc(cx) - .086), (x, y, zc(x) - (.016 if joint else 0))]
        nn = len(rc)
        for j in range(nn):
            a, b = 4 * j, 4 * ((j + 1) % nn)
            F += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2)]
            if abs(V[a][0] - .268) > 1e-6 or abs(V[b][0] - .268) > 1e-6:        # 兩杯相接的那一邊不立牆
                F.append((a + 3, b + 3, b, a))
        V.append((cx, cy, zc(cx) - .086))
        F += [(4 * j + 2, 4 * ((j + 1) % nn) + 2, len(V) - 1) for j in range(nn)]
        me = bpy.data.meshes.new(f'杯架{i}')
        me.from_pydata(V, [], F)
        me.materials.append(MATS['內裝深色'])
        o = bpy.data.objects.new(f'杯架{i}', me)
        coll('車室').objects.link(o)
        attach(o, par)
        ring = [(cx + (r + .0012) * math.cos(t), cy + (r + .0012) * math.sin(t), zc(cx + r * math.cos(t)) - .0172) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        tube(f'杯架亮邊{i}', ring, .0011, '內裝銀', 6, True, **k)
        for a in (60, 180, 300):
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            box(f'杯架卡榫{i}{a}', (cx + c_ * (r - .004), cy + s_ * (r - .004), zc(cx) - .036), (.010, .010, .030), '內裝軟質', .003, rot=rot('Z', a), **k)
    plate('杯架拉蓋', .112, .134, -.0865, .0125, -.012, -.0015, '內裝軟質', ed=.0008)
    M = Matrix.Translation((.1330, cy, zc(.1330) + .0035)) @ rot('Y', -14)
    prism('拉蓋把手', rounded([(-.007, -.048), (.004, -.046), (.0075, -.030), (.0075, .030), (.004, .046), (-.007, .048)], .003, True), -.005, .0045, '內裝銀', 'xy', .0016, 2, rot=M, **k)
    prism('拉蓋把手網紋', [(-.0035, -.026), (.0045, -.026), (.0045, .026), (-.0035, .026)], .0045, .0051, '格紋', 'xy', 0, rot=M, uv=planar((1, 0), .010), **k)
    # 前方兩片無線充電座
    plate('充電槽底', .428, .600, -.098, .098, -.030, -.020, '內裝深色', ed=.0005)
    plate('充電槽後緣', .422, .430, -.098, .098, -.030, -.004, G, ed=.001)
    for s in (1, -1):
        plate(f'無線充電座{s}', .440, .580, *sorted((s * .008, s * .090)), -.021, -.0165, '內裝軟質', .008, .0014)
        box(f'USB{s}', (.628, s * .022, .735), (.006, .020, .009), '內裝銀', .002, **k)
    # 中央扶手箱
    b = pad('中央扶手', [(-.405, .690), (-.25, .708), (-.08, .708), (.112, .694)], lambda t: (.114 - .005 * t, .036, .030, 0, 2), '皮革', par, uvs=planar((0, 1), .1), collection='車室')
    box('中央扶手扣', (.103, .094, .690), (.030, .012, .016), '內裝銀', .003, **k)
    # 後座出風口：斜面座、銀色框、橫葉片、USB 列
    prism('後座出風口座', rounded([(-.400, .36), (-.455, .40), (-.492, .575, .020), (-.448, .668, .012), (-.400, .668)], .004, True), -.108, .108, '內裝深色', 'xz', .006, 2, **k)
    M = Matrix.Translation((-.4705, 0, .622)) @ rot('Y', 25.3)
    prism('後出風口框', rounded([(-.090, -.034), (.090, -.034), (.094, .036), (-.094, .036)], .006, True), -.0045, .004, '內裝銀', 'yz', .0022, 2, rot=M, **k)
    prism('後出風口內', rounded([(-.074, -.016), (.074, -.016), (.078, .030), (-.078, .030)], .004, True), -.0052, .004, '內裝亮黑', 'yz', 0, rot=M, **k)
    box('後出風口橫葉', (0, 0, 0), (.004, .150, .0045), '內裝銀', .001, rot=M @ Matrix.Translation((-.0070, 0, .010)), **k)
    for s in (1, -1):
        box(f'後出風口撥片{s}', (0, 0, 0), (.006, .016, .006), '內裝深色', .0015, rot=M @ Matrix.Translation((-.0068, s * .036, -.002)), **k)
        box(f'後座USB{s}', (0, 0, 0), (.003, .014, .006), '內裝亮黑', .001, rot=M @ Matrix.Translation((-.0040, s * .066, -.046)), **k)
        box(f'後座USB框{s}', (0, 0, 0), (.002, .018, .0095), '深銀', .002, rot=M @ Matrix.Translation((-.0030, s * .066, -.046)), **k)
    box('後出風口電熱鍵', (0, 0, 0), (.004, .034, .011), '內裝亮黑', .002, rot=M @ Matrix.Translation((-.0035, 0, -.046)), **k)


# ---------- 門板 ----------
def door_card(z, L, P):
    """門內板：上緣深色、中段皮革與弦影雷雕飾板、扶手、下段深色"""
    front = z == '前門'
    poly = L[z]
    B = X.BELT
    # 縮進 14 mm 的輪廓
    c = B.f(B.clip(poly))
    m = poly.mean(0)
    q = poly.copy()
    d = q - m
    ln = np.linalg.norm(d, axis=1)[:, None]
    q = m + d * (1 - .014 / ln)
    q[:, 1] = np.minimum(q[:, 1], S.VH)
    par = P['左' + z]
    x0, x1 = (-.165, .925) if front else (-1.10, -.215)
    zb = lambda x: B.f(B.inv((0, 2), [(x, 1.0)], lambda g: g[:, 1] > .6))[0, 2]
    mask = lambda g: g[:, 1] > .6
    xs = np.linspace(x0 - .1, x1 + .1, 16)

    def line(f, n=26):
        a = np.linspace(x0 - .16, x1 + .16, n)
        return B.inv((0, 2), np.stack([a, [f(v) for v in a]], 1), mask)
    if front:
        zu = lambda x: 1.010 - .012 * (x - .1)
        za = lambda x: .905 - .045 * (x - x0) + .10 * sstep(.45, .90, x) * .3
        zd = lambda x: .800 - .060 * sstep(.2, .9, x)
        zl = lambda x: .690 - .010 * sstep(.1, .9, x)
    else:
        zu = lambda x: 1.040 - .02 * (x + .6)
        za = lambda x: .925
        zd = lambda x: .815
        zl = lambda x: .690
    lu, la, ld, ll = line(zu), line(za), line(zd), line(zl)
    top_ = [[lu[-1, 0], S.VH + .1], [lu[0, 0], S.VH + .1]]
    if front:
        dp = [(.99, .100), (.80, .084), (.60, .062), (.40, .038), (.24, .014), (.17, .0)]
    else:
        dp = [(-.10, .150), (-.30, .122), (-.48, .084), (-.68, .046), (-.86, .016), (-.94, .0)]
    dp = smooth(dp, 40, False)
    sp = B.inv((0, 2), np.stack([dp[:, 0], np.full(len(dp), 1.0)], 1), mask)
    sl_ = B.f(np.stack([sp[:, 0], np.full(len(sp), S.VH)], 1))[:, 2]            # 該處窗台高度
    sp = B.inv((0, 2), np.stack([dp[:, 0], sl_ - np.maximum(dp[:, 1], .0005)], 1), mask)
    sp[-1, 1] = S.VH + .002
    up = np.vstack([sp, [[sp[-1, 0], S.VH + .1], [sp[0, 0], S.VH + .1]]])
    if front:
        lu = np.stack([ld[:, 0], np.full(len(ld), S.VH + .05)], 1)
    else:                                                        # 後門：前緣留一段深色，奶油白皮板斜切
        c_ = B.inv((0, 2), np.array([(-.300, .925), (-.268, .860), (-.285, .800)]), mask)
        keep = ld[:, 0] < c_[2, 0] if B.f(ld)[0, 0] < B.f(ld)[-1, 0] or True else None
        xs3 = B.f(ld)[:, 0]
        ld = ld[xs3 < -.285]
        ll = ll[B.f(ll)[:, 0] < -.285]
        lu = np.vstack([np.stack([ld[:, 0], np.full(len(ld), S.VH + .05)], 1), c_[:1] + [0, .3], c_])
    mid = np.vstack([lu, ld[::-1]])
    low = np.vstack([ld, ll[::-1]])
    # 飾板：往車頭收尖的帶狀
    if front:
        T = [(.91, .968), (.66, .958), (.42, .930), (.22, .885), (.06, .838), (-.12, .800), (-.13, .772), (.20, .776), (.60, .786), (.91, .800)]
    else:
        T = [(-.475, .908), (-.62, .920), (-.82, .922), (-1.00, .908), (-1.03, .870), (-1.00, .832), (-.70, .826), (-.51, .826), (-.435, .848)]
    i_ = 6 if front else 5
    Ts = np.vstack([smooth(T[:i_], 44, False), smooth(T[i_:], 30, False)])
    trim = B.inv((0, 2), resample(Ts, .016, True), mask)
    rg = [('有', q), ('中', mid), ('上', up), ('下', low), ('飾', trim)]
    r = cut(B, rg, [], .034)
    inq = lambda t, p: t
    from core import inside
    dep = {'有': -.078, '上': -.105, '中': -.100, '下': -.092, '飾': -.0925}
    mt = {'有': '內裝深色', '上': '內裝軟質', '中': '皮革', '下': '皮革', '飾': '門飾板'}

    def inward(pt, off, dd):
        s = skin(B, pt, -off, 0)
        s.n = -s.n
        s.f = [t[::-1] for t in s.f]
        from core import flange
        return flange(s.v, s.f, s.n, dd, .004)
    for nm, (p, tri) in r.items():
        k = inside(q, p[tri].mean(1))
        if nm == 'base' or not k.any():
            continue
        t = tri[k]
        ids, inv = np.unique(t, return_inverse=True)
        s = inward((p[ids], inv.reshape(-1, 3)), -dep[nm] if False else abs(dep[nm]), .035 if nm != '有' else .02)
        o = obj(f'左{z}_內板{nm}', s, mt[nm], par, '車室', uv=(lambda co: np.stack([(co[:, 0] + .20) / 1.15 if front else (-co[:, 0] - .20) / 1.15, (co[:, 2] - .760) / .23], 1)) if nm == '飾' else (lambda co: np.stack([co[:, 0] / .12, co[:, 2] / .12], 1)))
        mirror(o, None, P['右' + z])
    # 氛圍燈：沿飾板上緣
    e = B.inv((0, 2), smooth([(a, b + .003) for a, b in T[:5 if front else 4]], 40), mask)
    v = B.f(e) - B.normal(e) * .1012
    o = tube(f'左{z}_氛圍燈', [tuple(a) for a in v], .0018, '氛圍燈', 8, parent=par, collection='車室')
    mirror(o, None, P['右' + z])
    # 扶手
    ya = lambda x: float(B.f(B.inv((0, 2), [(x, .76)], mask))[0, 1])
    R = []
    a0, a1 = (-.150, .640) if front else (-1.03, -.30)
    for t in np.linspace(0, 1, 26):
        x = a0 + (a1 - a0) * t
        w = .088 * (1 - .50 * sstep(.88, 1, t) - .10 * sstep(.2, .6, 1 - t)) * (.70 + .30 * sstep(0, .06, t))
        z0 = (.735 + .035 * sstep(.35, 1, t)) if front else .752
        y = ya(x) - .092
        h = .096 * (1 - (.45 if front else .30) * sstep(.60, 1, t if front else t))
        R.append([(x, yy, zz) for yy, zz in rounded([(y + .01, z0 - h), (y - w * .72, z0 - h * .72, .02), (y - w, z0 - .006, .012), (y - w * .9, z0 + .004, .010), (y + .01, z0 + .006)], 0, True)])
    o = loft(f'左{z}_扶手', R, '皮革', angle=60, parent=par, collection='車室')
    mirror(o, None, P['右' + z])
    xs_ = .30 if front else -.50
    zz = .7480 if front else .7565
    y = ya(xs_) - .128
    ztop = (lambda x: .735 + .035 * float(sstep(.35, 1, (x - a0) / (a1 - a0)))) if front else (lambda x: .752)
    yw_ = lambda x, d: ya(x) - .092 - d
    if front:                                   # 窗控：四片銀邊按鍵＋後視鏡調整鈕
        xs_ = .455
        parts = [box(f'左{z}_窗控面板', (xs_, yw_(xs_, .040), ztop(xs_) + .0045), (.170, .056, .006), '內裝亮黑', .0025, rot=rot('Y', -2.5), parent=par, collection='車室')]
        for i, (dx, dy) in enumerate(((-.052, .012), (-.052, -.012), (-.012, .012), (-.012, -.012))):
            parts.append(box(f'左{z}_窗控鍵{i}', (xs_ + dx, yw_(xs_, .040) + dy, ztop(xs_ + dx) + .0090), (.032, .019, .006), '深銀', .0025, rot=rot('Y', 1), parent=par, collection='車室'))
        parts.append(box(f'左{z}_後視鏡鈕', (xs_ + .048, yw_(xs_, .040), ztop(xs_ + .048) + .0085), (.036, .036, .004), '內裝深色', .010, 3, parent=par, collection='車室'))
        xp = .245
        parts.append(box(f'左{z}_拉手槽', (xp, yw_(xp, .016), ztop(xp) + .0025), (.155, .030, .010), '內裝亮黑', .007, 3, parent=par, collection='車室'))
    else:
        xs_ = -.42
        parts = [box(f'左{z}_窗控面板', (xs_, yw_(xs_, .040), .7575), (.090, .034, .005), '內裝亮黑', .0025, parent=par, collection='車室'),
                 box(f'左{z}_窗控鍵', (xs_, yw_(xs_, .040), .7625), (.034, .020, .008), '深銀', .003, parent=par, collection='車室')]
        xp = -.62
        parts.append(box(f'左{z}_拉手槽', (xp, yw_(xp, .016), .7560), (.150, .028, .008), '內裝亮黑', .006, 3, parent=par, collection='車室'))
    # e-Latch 門把：扶手側面的梯形銀框
    xh = .360 if front else -.560
    yh = yw_(xh, .088 if front else .080)
    hz = ztop(xh) - .040
    tl = math.degrees(math.atan2(ya(xh + .06) - ya(xh - .06), .12))
    M = Matrix.Translation((xh, yh, hz)) @ rot('Z', tl) @ rot('X', -14)
    tz = [(-.062, .016), (.062, .016), (.040, -.018), (-.040, -.018)]
    parts.append(prism(f'左{z}_門把座', rounded(tz, .006, True), -.004, .014, '內裝銀', 'xz', .0014, 2, rot=M, parent=par, collection='車室'))
    parts.append(prism(f'左{z}_門把凹', rounded([(a * .86, b * .78) for a, b in tz], .005, True), -.0046, .010, '內裝亮黑', 'xz', 0, rot=M, parent=par, collection='車室'))
    parts.append(prism(f'左{z}_門把鈕', rounded([(-.030, .008), (.040, .008), (.030, -.009), (-.020, -.009)], .005, True), -.0075, .004, '深銀', 'xz', .0015, 2, rot=M, parent=par, collection='車室'))
    # 喇叭網與置物槽
    xsn = .62 if front else -.40
    parts.append(lathe(f'左{z}_喇叭', [(0, .004), (.070, .0035), (.080, 0), (.080, -.01)], '內裝深色', 48, Matrix.Translation((xsn, ya(xsn) - .084, .545)) @ rot('X', 180), parent=par, collection='車室'))
    parts.append(box(f'左{z}_置物槽', (.13 if front else -.72, ya(.13 if front else -.72) - .098, .470), (.55 if front else .40, .050, .115), '內裝深色', .018, 3, parent=par, collection='車室'))
    if not front:                                # 前上角的梯形喇叭網
        xc, zc_ = -.352, .866
        y = lambda x: float(B.f(B.inv((0, 2), [(x, zc_)], mask))[0, 1])
        M = Matrix.Translation((xc, y(xc) - .1015, zc_)) @ rot('Z', math.degrees(math.atan2(y(xc + .05) - y(xc - .05), .1)))
        for nm, k_, d0, m in (('框', 1, -.0030, '內裝深色'), ('網', .90, -.0042, '格紋')):
            parts.append(prism(f'左{z}_高音{nm}', rounded([(a_ * k_, b_ * k_) for a_, b_ in ((-.062, .028), (.056, .028), (.046, -.028), (-.044, -.030))], .008, True), d0, .012, m, 'xz', .0008, rot=M, uv=planar((0, 2), .014), parent=par, collection='車室'))
    for o in parts:
        mirror(o, None, P['右' + z])


# ---------- 襯板、頂篷、地板 ----------
def liners(L, P):
    root = P['車身']
    G, B = X.GREEN, X.BELT

    def grow(poly, d):
        m = poly.mean(0)
        a = np.roll(poly, -1, 0) - np.roll(poly, 1, 0)
        a /= np.linalg.norm(a, axis=1)[:, None] + 1e-12
        n = np.stack([a[:, 1], -a[:, 0]], 1)
        if ((poly + n * 1e-3 - m) ** 2).sum() < ((poly - m) ** 2).sum():
            n = -n
        return poly + n * d
    ws, rg, sun = L['前擋'].copy(), L['後擋'].copy(), L['天窗'].copy()
    cl = lambda q: np.vstack([q, [[-.02, q[-1, 1]], [-.02, q[0, 1]]]])
    keep = np.array([(0, .02), (S.GA - .01, .02), (S.GA - .01, 3.12), (0, 3.12)])
    r = cut(G, [('篷', keep), ('孔', cl(ws)), ('孔', cl(rg)), ('孔', cl(sun)), ('孔', L['玻璃前']), ('孔', L['玻璃後']), ('孔', L['玻璃角'])], [], .036)
    s = skin(G, r['篷'], -.052, 0)
    s.n, s.f = -s.n, [t[::-1] for t in s.f]
    from core import flange
    s = flange(s.v, s.f, s.n, -.045, .003, skip=lambda q: abs(q[1]) < 1e-4)
    obj('頂篷', s.both(), '頂篷', root, '車室')
    # 側圍內襯（門以外）：深色
    r = cut(B, [('襯', None), ('孔', grow(L['前門'], -.034)), ('孔', grow(L['後門'], -.034)), ('孔', L['前輪拱']), ('孔', L['後輪拱']),
                ('孔', np.array([(-.1, -.1), (1.95, -.1), (1.95, 1.2), (-.1, 1.2)])), ('孔', np.array([(4.98, -.1), (6.6, -.1), (6.6, 1.2), (4.98, 1.2)]))], [], .045)
    s = skin(B, r['襯'], -.088, 0)
    s.n, s.f = -s.n, [t[::-1] for t in s.f]
    t = skin(B, r['襯'], -.084, 0)
    obj('側圍內襯', (s + t).both(), '內裝深色', root, '車室')
    k = dict(parent=root, collection='車室')
    # 地板、前隔板、後擋平台、椅背後隔板
    yw = lambda x: .80 if -1.02 < x < 1.02 else .60
    R = []
    for x, z, w in ((1.36, .78, .58), (1.24, .46, .60), (1.05, .335, .66), (.90, .318, .78), (.30, .318, .80), (-.60, .330, .80), (-.66, .345, .80), (-1.10, .36, .78)):
        R.append([(x, w, z + .02), (x, w - .03, z), (x, .13, z), (x, -.13, z), (x, -w + .03, z), (x, -w, z + .02)])
    loft('地毯', R, '地毯', closed=False, cap=False, **k)
    prism('前隔板', [(1.30, .30), (1.36, .78), (1.16, 1.03), (1.12, 1.03), (1.22, .30)], -.68, .68, '內裝深色', 'xz', 0, **k)
    for s in (1, -1):
        prism(f'門檻內飾{s}', rounded([(-.98, .30), (.92, .30), (.92, .360), (-.98, .372)], .01, True), s * .795, s * .885, '內裝深色', 'xz', .006, **k)
        box(f'迎賓踏板{s}', (.36, s * .868, .3705), (.70, .042, .004), '內裝銀', .0015, **k)
        text(f'迎賓踏板字{s}', 'LEXUS', .020, '內裝深色', frame((.36, s * .868, .3728), (-s, 0, 0), (0, 0, 1)), .0002, root, '車室', space=1.7, sx=1.4, font=FONT)
        box(f'B柱下飾板{s}', (-.215, s * .775, .72), (.105, .045, .78), '內裝深色', .018, 3, **k)
        box(f'B柱出風{s}', (-.215, s * .748, 1.02), (.060, .010, .12), '內裝亮黑', .008, 3, **k)
        q = rounded([(-1.100, .655, .02), (-1.165, .80), (-1.268, 1.030, .04), (-1.52, 1.036), (-1.52, .845), (-1.27, .805, .04), (-1.150, .705, .02)], 0, True)  # 避開後輪拱
        prism(f'後座側翼{s}', q, *sorted((s * .672, s * .772)), '皮革', 'xz', .026, 4, **k)
        box(f'後輪拱內飾{s}', (-1.40, s * .800, .930), (.26, .07, .19), '內裝深色', .03, 3, **k)
    R = []
    for x, z in ((-1.40, 1.045), (-1.62, 1.040), (-1.98, 1.060), (-2.03, 1.10)):
        w = float(np.interp(x, [-2.05, -1.80, -1.40], [.60, .70, .76]))
        R.append([(x, y, z - .010 * (abs(y) / w) ** 2) for y in np.linspace(-w, w, 14)])
    loft('後擋平台', R, '內裝軟質', closed=False, cap=False, **k)
    box('第三煞車燈座', (-1.95, 0, 1.072), (.06, .26, .022), '內裝深色', .008, **k)
    prism('後座背隔板', [(-1.24, .36), (-1.42, 1.045), (-1.47, 1.045), (-1.40, .36)], -.685, .685, '地毯', 'xz', 0, **k)
    # 行李廂
    tw = lambda x: float(np.interp(x, [-2.40, -2.25, -2.05, -1.40], [.46, .53, .57, .56]))
    xs = np.linspace(-2.40, -1.44, 10)
    loft('行李廂地板', [[(x, y, .475) for y in np.linspace(-tw(x), tw(x), 6)] for x in xs], '地毯', closed=False, cap=False, **k)
    for s in (1, -1):
        loft(f'行李廂側{s}', [[(x, s * tw(x), .475), (x, s * (tw(x) + .02), .75), (x, s * (tw(x) + .03), float(np.interp(x, [-2.5, -2.3, -2.0], [.90, 1.0, 1.04])))] for x in xs], '地毯', closed=False, cap=False, **k)
    loft('行李廂門檻', [[(-2.47, y, .475), (-2.50, y, .655), (-2.535, y, .663), (-2.565, y, .650), (-2.565, y, .60)] for y in np.linspace(-.56, .56, 8)], '內裝深色', closed=False, cap=False, angle=40, **k)
    lathe('行李廂鎖扣', [(.012, .002), (.012, -.002), (.016, -.002), (.016, .002)], '內裝銀', 24, Matrix.Translation((-2.535, 0, .670)), closed=True, **k)
    # 尾蓋內板
    LB = P['尾蓋']
    r = cut(G, [('有', np.vstack([[[-.01, L['尾蓋頂'][0, 1] + .05]], [[S.GA * .80, L['尾蓋頂'][0, 1] + .05]], [[S.GA * .80, S.GB - .06], [-.01, S.GB - .06]]]))], [], .06)
    s = skin(G, r['有'], -.045, 0)
    s.n, s.f = -s.n, [t[::-1] for t in s.f]
    obj('尾蓋內板上', s.both(), '內裝深色', LB, '車室')
    ys, zs = np.linspace(0, .535, 14), np.linspace(.70, 1.05, 10)
    q = np.array([(y * (1 - .10 * (z < .75)), z) for y in ys for z in zs])
    pq = X.BELT.inv((1, 2), q, lambda g: g[:, 0] < -2.0)
    v = X.BELT.f(pq) - X.BELT.normal(pq) * .055
    v[:, 1] = np.maximum(v[:, 1], 0)
    F = [(i * 10 + j, (i + 1) * 10 + j, (i + 1) * 10 + j + 1, i * 10 + j + 1) for i in range(13) for j in range(9)]
    pt = Part(v, F, np.tile([1., 0, 0], (len(v), 1)))
    obj('尾蓋內板後', pt.both(), '內裝深色', LB, '車室')
    # 鵝頸鉸鏈（跟著尾蓋轉）與行李廂後壁的椅背釋放蓋板
    for sg in (1, -1):
        a = smooth([(-2.02, 1.010), (-1.90, .985), (-1.86, .90), (-1.93, .835), (-2.10, .880), (-2.26, .985), (-2.36, 1.030)], 26)
        tube(f'尾蓋鉸鏈{sg}', [(x, sg * .545, z) for x, z in a], .014, '內裝深色', 10, parent=LB, collection='車室', flat=(1, .8), up=(0, 1, 0))
    prism('行李廂蓋板', rounded([(-.085, .78), (.085, .78), (.085, .92), (-.085, .92)], .012, True), -1.505, -1.492, '內裝深色', 'yz', .003, **k)
    # 天窗框
    sf = L['天窗']
    from details import wall
    obj('天窗框', wall(G, sf, -.004, -.056).both(), '內裝亮黑', root, '車室')


def overhead(par):
    k = dict(parent=par, collection='車室')
    rz = lambda x: float(S.roof_c(x)) - .055
    R = []
    for t in np.linspace(0, 1, 10):
        x = .30 - .23 * t
        w = .085 - .012 * t
        z = rz(x)
        R.append([(x, yy, zz) for yy, zz in rounded([(-w, z + .01), (-w * .85, z - .026, .012), (w * .85, z - .026, .012), (w, z + .01)], 0, True)])
    loft('頂置控制台', R, '內裝深色', angle=50, **k)
    for s in (1, -1):
        box(f'閱讀燈{s}', (.215, s * .040, rz(.215) - .0275), (.040, .036, .004), '內裝標示', .002, rot=rot('Y', 10), **k)
        V = []
        for u in np.linspace(0, 1, 10):
            y = s * (.115 + .46 * u)
            zz = float(X.GREEN.f(X.GREEN.inv((0, 1), [(.20, abs(y))]))[0, 2]) - .070
            V.append([(.300 - .03 * u, y, zz - .035), (.302 - .03 * u, y, zz - .043), (.12, y, zz + .002), (.12, y, zz + .012)])
        loft(f'遮陽板{s}', V, '頂篷', angle=30, **k)
        for i, x in enumerate((-.05, -.86)):
            y = s * (S.rail_y(x) - .055)
            z = float(S.rail_z(x)) - .078
            tube(f'頂把手{s}{i}', [(x - .09, y + s * .012, z + .018), (x - .075, y, z - .004), (x, y - s * .003, z - .010), (x + .075, y, z - .004), (x + .09, y + s * .012, z + .018)], .008, '內裝深色', 10, flat=(1, .8), **k)
    box('後座頂燈', (-.93, 0, rz(-.93) - .004), (.070, .150, .010), '內裝深色', .004, **k)
    for s in (1, -1):
        box(f'後座頂燈片{s}', (-.93, s * .040, rz(-.93) - .0095), (.044, .046, .003), '內裝標示', .002, **k)
    # 車內後視鏡
    box('車內後視鏡座', (.375, 0, 1.392), (.055, .050, .070), '內裝深色', .016, 3, rot=rot('Y', 35), **k)
    box('車內後視鏡', (.315, 0, 1.335), (.026, .245, .066), '內裝亮黑', .012, 4, rot=rot('Y', -10), **k)
    grid('車內後視鏡面', lambda u, v: tuple(Matrix.Translation((.315, 0, 1.335)) @ rot('Y', -10) @ Vector((-.0135, .112 - .224 * u, -.026 + .052 * v))), 1, 1, '照後鏡面', **k)
    box('前攝影機', (.455, 0, 1.388), (.09, .10, .036), '內裝深色', .010, 3, rot=rot('Y', 28), **k)


def pedals(par):
    k = dict(parent=par, collection='車室')
    box('煞車踏板', (.905, .335, .475), (.012, .105, .060), '內裝亮黑', .006, 3, rot=rot('Y', -32), **k)
    tube('煞車臂', [(.912, .335, .49), (.985, .335, .60), (1.02, .335, .74)], .009, '內裝深色', 10, **k)
    box('油門踏板', (.930, .235, .430), (.012, .052, .175), '內裝亮黑', .006, 3, rot=rot('Y', -34), **k)
    box('休息踏板', (.900, .610, .420), (.014, .085, .230), '內裝深色', .008, 3, rot=rot('Y', -36), **k)
    for s in (1, -1):
        for nm, x0, x1, z in (('前', .33, .84, .3225), ('後', -.60, -.18, .334)):
            box(f'{nm}腳踏墊{s}', ((x0 + x1) / 2, s * .43, z), (x1 - x0, .46, .010), '內裝軟質', .004, 2, **k)


def build(P, L, tx):
    root = P['車身']
    materials(tx)
    seat_front('駕駛座椅', .385, root, 1)
    seat_front('副駕座椅', -.385, root, -1)
    seat_rear(root)
    belts(root)
    dash(root)
    steering(root)
    console(root)
    for z in ('前門', '後門'):
        door_card(z, L, P)
    liners(L, P)
    overhead(root)
    pedals(root)
