"""15 秒廣告（450 幀、30 fps、4 個鏡頭）。
用法：blender -b --factory-startup out/ES300h.blend -P blender/ad.py -- 輸出資料夾 寬 取樣 起始幀 結束幀 [間隔]"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index('--') + 1:]
OUT, WD, SP, F0, F1 = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4])
STEP = int(a[5]) if len(a) > 5 else 1
os.makedirs(OUT, exist_ok=True)
sc, D = bpy.context.scene, bpy.data
ob = D.objects
ease = lambda t: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(1, max(0, t)))
soft = lambda t: .5 - .5 * math.cos(math.pi * min(1, max(0, t)))
mix = lambda p, q, t: Vector(p).lerp(Vector(q), t)

# ---------- 場景：車庫與原本的燈全部收起來 ----------
for o in list(ob):
    c = o.users_collection[0].name if o.users_collection else ''
    if c in ('車庫', '嵌燈光') or o.type == 'LIGHT':
        D.objects.remove(o)
col = D.collections.new('廣告')
sc.collection.children.link(col)


def emat(name, color=(1, 1, 1), cam=False):
    """發光片：沿寬度方向邊緣漸淡，漆面上的光線才柔；預設相機看不到，只留倒影"""
    m = D.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    uv, sp = t.nodes.new('ShaderNodeTexCoord'), t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(uv.outputs['UV'], sp.inputs[0])
    f = None
    for i in (0, 1):
        r = t.nodes.new('ShaderNodeValToRGB')
        r.color_ramp.interpolation = 'B_SPLINE'
        e = r.color_ramp.elements
        w = .5 if i == 1 else .16
        e[0].position, e[0].color, e[1].position, e[1].color = 0, (0, 0, 0, 1), w, (1, 1, 1, 1)
        q = e.new(1 - w if w < .5 else .5001)
        q.color = (1, 1, 1, 1)
        e.new(1).color = (0, 0, 0, 1)
        t.links.new(sp.outputs[i], r.inputs[0])
        if f is None:
            f = r.outputs[0]
        else:
            x = t.nodes.new('ShaderNodeMath')
            x.operation = 'MULTIPLY'
            t.links.new(f, x.inputs[0])
            t.links.new(r.outputs[0], x.inputs[1])
            f = x.outputs[0]
    p = t.nodes.new('ShaderNodeMath')
    p.operation, p.name = 'MULTIPLY', 'POW'
    p.inputs[1].default_value = 0
    t.links.new(f, p.inputs[0])
    em, tr, mx, o = (t.nodes.new(k) for k in ('ShaderNodeEmission', 'ShaderNodeBsdfTransparent', 'ShaderNodeMixShader', 'ShaderNodeOutputMaterial'))
    em.inputs[0].default_value = (*color, 1)
    t.links.new(p.outputs[0], em.inputs[1])
    t.links.new(f, mx.inputs[0])
    t.links.new(tr.outputs[0], mx.inputs[1])
    t.links.new(em.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], o.inputs[0])
    return m, p.inputs[1]


def panel(name, w, h, color=(1, 1, 1), cam=False):
    """w×h 的發光片，正面朝 -Z"""
    me = D.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(3, 2, 1, 0)])
    u = me.uv_layers.new()
    u.data.foreach_set('uv', [0, 1, 1, 1, 1, 0, 0, 0])
    m, p = emat(name, color)
    me.materials.append(m)
    o = D.objects.new(name, me)
    o.visible_camera, o.visible_shadow = cam, False
    col.objects.link(o)
    return o, p


def aim(o, loc, target, roll=0, fwd='-Z'):
    o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat(fwd, 'Y')
    o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()


# 地面：黑色鏡面；隧道時換成柏油的顆粒感
me = D.meshes.new('地')
me.from_pydata([(-60, -30, 0), (60, -30, 0), (60, 30, 0), (-60, 30, 0)], [], [(0, 1, 2, 3)])
gm = D.materials.new('廣告地面')
gm.use_nodes = True
gb = gm.node_tree.nodes['Principled BSDF'].inputs
gb['Base Color'].default_value, gb['Roughness'].default_value = (.006, .006, .007, 1), .16
me.materials.append(gm)
col.objects.link(D.objects.new('地', me))

sweep, PSW = panel('掃光', .34, 7.0)
top, PTOP = panel('頂光', 6.4, 2.3)
side, PSIDE = panel('側光', 7.5, .8)
rim, PRIM = panel('輪廓光', 7.0, .5)

# 隧道：左右兩排燈帶＋頂部燈格，往後移動
tun = D.objects.new('隧道', None)
col.objects.link(tun)
PER, PT = 9.0, []
for i in range(-7, 8):
    for y, z, w, h, r in ((4.6, 2.35, 5.2, .10, 90), (-4.6, 2.35, 5.2, .10, -90), (4.7, .55, 2.4, .05, 90), (-4.7, .55, 2.4, .05, -90), (0, 4.4, 1.0, 3.0, 0)):
        o, p = panel(f'燈帶{i}_{y}_{z}', w, h, (1, .90, .78) if z < 1 else (.93, .96, 1), True)
        o.location, o.rotation_euler, o.parent = (i * PER, y, z), (math.radians(-r), 0, 0), tun
        PT.append((p, 14 if z < 4 else 7))
wall = D.materials.new('隧道牆')
wall.use_nodes = True
wb = wall.node_tree.nodes['Principled BSDF'].inputs
wb['Base Color'].default_value, wb['Roughness'].default_value = (.018, .018, .020, 1), .38
walls = []
for y in (4.9, -4.9):
    me = D.meshes.new('牆')
    me.from_pydata([(-60, y, 0), (60, y, 0), (60, y, 4.6), (-60, y, 4.6)], [], [(0, 1, 2, 3)])
    me.materials.append(wall)
    o = D.objects.new('牆', me)
    col.objects.link(o)
    walls.append(o)

if sc.world is None:
    sc.world = D.worlds.new('w')
sc.world.color = (0, 0, 0)
if sc.world.use_nodes:
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND':
            n.inputs[1].default_value = 0

cam = D.objects.new('cam', D.cameras.new('cam'))
col.objects.link(cam)
sc.camera = cam
cam.data.clip_start, cam.data.sensor_width = .03, 36


def emission(name):
    for n in D.materials[name].node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n.inputs['Emission Strength'], n.inputs['Emission Strength'].default_value


LAMP = {n: emission(n) for n in ('日行燈', '近燈', '尾燈', '立尾燈', '尾燈字')}
LAMP['近燈'] = (LAMP['近燈'][0], 6)
WHEEL = {n: ob[n].matrix_basis.copy() for n in ('左前輪', '右前輪', '左後輪', '右後輪')}


def lamps(head, low, tail):
    for n, (s, p) in LAMP.items():
        s.default_value = p * (head if n == '日行燈' else low if n == '近燈' else tail)


def path(P, t):
    """通過各控制點的平滑路徑（向心 Catmull-Rom），t 0..1"""
    P = [np.array(p, float) for p in P]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    n = len(P) - 3
    i = min(int(t * n), n - 1)
    f = t * n - i
    p0, p1, p2, p3 = P[i:i + 4]
    return Vector(.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3))


SPEED = 24.0 / 30     # 每幀前進的公尺數


def pose(f):
    """把第 f 幀（可以是小數，動態模糊用）的場景擺好"""
    for p in (PSW, PTOP, PSIDE, PRIM):
        p.default_value = 0
    drive = 241 <= f < 360.99
    tun.hide_render = not drive
    for o in walls + list(tun.children):
        o.hide_render = not drive
    for p, v in PT:
        p.default_value = v if drive else 0
    gb['Roughness'].default_value = .22 if drive else .13
    spin = (f - 241) * SPEED / .37 if drive else 0
    for n, m in WHEEL.items():
        ob[n].matrix_basis = Matrix.Translation(m.translation) @ Matrix.Rotation(spin, 4, 'Y') @ m.to_3x3().to_4x4()
    d = cam.data.dof
    d.use_dof = False
    if f < 120.99:                                     # 1 光影勾勒
        t = (f - 1) / 119
        x = ease(t)
        aim(cam, mix((5.7, -2.9, .78), (5.15, -2.55, .86), soft(t)), mix((1.75, -.32, .62), (1.65, -.22, .64), soft(t)))
        cam.data.lens = 46
        k = -4.2 + 9.4 * x                            # 光從車側掃過鼻尖，再到另一側
        aim(sweep, (3.4 - .10 * k * k, k, 2.5), (1.3, k * .35, .55), math.pi / 2 * 0)
        PSW.default_value = 26 * soft(t / .12) * soft((1 - t) / .10)
        aim(rim, (-1.2, 0, 3.4), (0, 0, .8), 0)
        PRIM.default_value = 1.6 * soft((t - .55) / .4)
        g = soft((t - .34) / .40)
        lamps(g, soft((t - .72) / .2), 0)
    elif f < 240.99:                                   # 2 流線特寫
        t = (f - 121) / 119
        s = soft(t) * .985
        aim(cam, path([(2.75, -2.02, .40), (1.0, -2.42, .70), (-1.3, -2.55, .98), (-3.75, -1.95, 1.02)], s), path([(1.44, -.98, .42), (.55, -.96, .74), (-1.25, -.93, .92), (-2.50, -.50, .735)], s))
        cam.data.lens = 50 + 22 * soft((t - .55) / .45)
        d.use_dof, d.aperture_fstop = True, 2.2
        d.focus_distance = (path([(1.44, -.98, .42), (.55, -.96, .74), (-1.25, -.93, .92), (-2.50, -.50, .735)], s) - cam.location).length
        aim(top, (-.1, -.5, 3.3), (-.1, -.3, 0), 0)
        PTOP.default_value = 2.6
        aim(side, (-.4 - 1.4 * s, -4.9, 1.75), (-.4 - 1.4 * s, 0, .75), 0)
        PSIDE.default_value = 5.5
        lamps(1, 1, .55)
    elif drive:                                        # 3 動態奔馳
        t = (f - 241) / 119
        tun.location = (-((f - 241) * SPEED) % PER, 0, 0)
        shake = Vector((0, .006 * math.sin(f * .31), .005 * math.sin(f * .43 + 1)))
        aim(cam, path([(4.6, -2.75, .34), (3.7, -3.15, .42), (2.2, -3.35, .52)], soft(t)) + shake, mix((.75, -.25, .56), (.05, -.2, .62), soft(t)))
        cam.data.lens = 30
        aim(top, (0, 0, 4.2), (0, 0, 0), 0)
        PTOP.default_value = .5
        lamps(1, 1, 1)
    else:                                              # 4 定格落版
        t = (f - 361) / 89
        s = ease(t / .80)
        aim(cam, mix((4.55, -2.65, .86), (6.75, -4.55, 1.22), s), mix((1.15, -.25, .62), (-.05, -.02, .86), s))
        cam.data.lens = 44
        aim(top, (.2, -.4, 3.5), (.1, 0, 0), 0)
        PTOP.default_value = 3.0 * (.55 + .45 * soft(t / .4))
        aim(side, (2.6, -5.2, 2.3), (.8, 0, .6), 0)
        PSIDE.default_value = 2.2
        aim(rim, (-3.6, 2.6, 2.6), (-.6, .3, .9), 0)
        PRIM.default_value = 3.0
        lamps(.9, .8, .8)


# ---------- 算圖設定 ----------
r = sc.render
r.engine = 'CYCLES' if os.environ.get('AD_CYCLES') else 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = WD, WD * 9 // 16, 100
r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', .35
if r.engine == 'CYCLES':
    c = sc.cycles
    c.samples, c.use_denoising, c.max_bounces, c.transparent_max_bounces = SP, True, 5, 12
    c.use_adaptive_sampling, c.adaptive_threshold, c.sample_clamp_indirect = True, .05, 4
    r.use_persistent_data = True
else:
    e = sc.eevee
    e.taa_render_samples = SP
    e.use_raytracing, e.ray_tracing_method = True, 'SCREEN'
r.motion_blur_shutter = .55


def on_frame(s, *_):
    pose(s.frame_current + s.frame_subframe)


bpy.app.handlers.frame_change_pre.append(on_frame)
sc.frame_start, sc.frame_end, r.fps = 1, 450, 30
import time
for f in range(F0, F1 + 1, STEP):
    fn = f'{OUT}/f{f:04d}.png'
    if os.path.exists(fn) and os.path.getsize(fn) > 5000:
        continue
    t = time.time()
    r.use_motion_blur = 241 <= f <= 360
    sc.frame_set(f)
    r.filepath = fn
    bpy.ops.render.render(write_still=True)
    print('幀 %d %.1fs' % (f, time.time() - t), flush=True)
