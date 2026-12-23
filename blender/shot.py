"""由 .blend 算圖。用法：blender -b 檔.blend -P shot.py -- 輸出資料夾 取樣 寬 視角..."""
import math
import os
import sys

import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
O, SP, WD, views = a[0], int(a[1]), int(a[2]), a[3:]
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
c = sc.cycles
c.samples, c.use_denoising, c.max_bounces = SP, True, 6
c.transparent_max_bounces = 12
c.sample_clamp_indirect = 4
c.use_adaptive_sampling, c.adaptive_threshold = True, .03
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Base Contrast'
sc.view_settings.exposure = .1
if 'nocar' in views:
    views.remove('nocar')
    for o in [bpy.data.objects['ES300h']] + list(bpy.data.objects['ES300h'].children_recursive):
        o.hide_render = True
if sc.world is None:
    sc.world = bpy.data.worlds.new('w')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
V = dict(wipt=((2.6, .55, 2.0), (1.06, .25, 1.08), 95), fold=((.05, 1.75, 1.02), (.78, .94, .79), 62), user=((-.35, 2.05, 1.22), (1.25, .90, .66), 34), tl2=((-4.3, -1.9, .85), (-2.45, -.62, .62), 95), tail1=((-4.9, -2.3, 1.15), (-2.45, -.35, .72), 62), tail2=((-4.6, 3.2, 1.0), (-2.3, .3, .70), 60), tail3=((-6.2, 0, 1.0), (-2.5, 0, .72), 75), wipf=((4.3, -1.5, 1.75), (1.0, -.05, 1.10), 95), trim=((2.75, 2.75, 1.22), (.15, .93, .62), 62), trimf=((3.6, 1.55, .95), (.2, .95, .55), 90), trimr=((-2.6, 2.3, .8), (.3, .95, .55), 85), trimlo=((.9, 2.6, .28), (.2, .95, .55), 60), fang=((5.9, -2.35, .95), (2.18, -.72, .52), 120), fang2=((4.4, 2.1, .85), (2.2, .74, .53), 105), dia=((5.7, -3.75, 1.95), (2.40, -.50, .43), 190), dia2=((4.6, .9, .75), (2.40, .50, .43), 110), dot=((2.3, -2.2, .42), (.95, -.90, .24), 40), pan=((-.02, .62, 1.17), (.62, .36, .96), 24), rdoor=((-1.0, .25, 1.10), (-.42, -.85, .86), 26), wip=((3.2, -.9, 1.75), (1.0, .05, 1.05), 50), tl=((-4.6, -1.9, 1.15), (-2.35, -.42, .74), 46), cup=((-.06, .20, 1.22), (.30, -.01, .62), 34), p3=((5.7, -3.75, 1.95), (.25, 0, .66), 37), p7=((-5.5, -2.95, 1.35), (-1.75, -.28, .78), 44), p5=((-.20, .47, 1.37), (.62, .05, .80), 17), p8=((.98, 1.13, 1.27), (-.16, .18, .80), 24), p9=((-.22, 1.02, 1.26), (-1.05, -.35, .74), 20), p7b=((-5.5, -2.95, .95), (-1.75, -.28, .78), 44), intake=((4.3, -.75, .62), (2.4, -.12, .47), 62), intakef=((5.2, 0, .60), (2.4, 0, .50), 70), fq=((5.5, -4.1, 1.45), (.15, .1, .72), 34), rq=((-5.5, -4.2, 1.5), (-.2, .1, .78), 34), side=((0, -4.9, 1.15), (0, 0, .78), 24), f=((5.9, .0, 1.05), (0, 0, .85), 38), r=((-6.2, 0, 1.2), (0, 0, .85), 38),
         room=((5.7, -4.7, 1.75), (-2.6, 1.6, 1.35), 20), g2=((5.7, 4.7, 1.75), (-2.6, -1.6, 1.35), 20), g3=((-1.5, -4.6, 1.8), (-1.0, 5, 1.5), 19), room2=((-5.8, -4.7, 2.3), (1.2, .8, .9), 21), high=((4.6, -4.4, 2.95), (0, 0, .5), 30), drv=((-.13, .385, 1.215), (.80, .20, .93), 16), dash=((-.42, .0, 1.20), (.8, 0, .88), 17),
         rseat=((.18, 0, 1.20), (-1.2, 0, .80), 17), over=((-.62, 0, 1.33), (1.0, 0, .93), 15), cons=((-.10, .12, 1.20), (.42, -.02, .62), 24), seat=((.62, -.62, 1.10), (-.20, .32, .74), 20), wheelin=((.02, .385, 1.12), (.46, .385, .92), 26), rback=((-1.02, -.30, 1.10), (-.35, .12, .66), 18), rear=((.05, .42, 1.22), (-1.15, -.35, .72), 17), door=((.05, -.10, 1.12), (.38, .95, .74), 22), bseat=((-1.25, .42, 1.14), (.3, -.20, .78), 16), open=((1.6, 4.4, 1.5), (-.15, .3, .72), 30), head=((4.0, -1.8, 1.0), (2.1, -.45, .62), 50), tail=((-4.4, -1.5, 1.15), (-2.3, -.3, .75), 44), mir=((2.1, -2.1, 1.35), (.75, -.95, 1.12), 70), corner=((-3.3, -1.3, 1.5), (-2.38, -.62, 1.08), 60), lamp=((-3.9, -1.75, 1.05), (-2.40, -.66, .72), 62), hatch=((-3.6, -.2, 1.7), (-2.35, -.15, 1.05), 40), trunk=((-4.6, -1.4, 1.75), (-2.0, 0, .85), 38), wheel=((2.3, -3.2, .6), (1.4, -.9, .42), 50))
ob = bpy.data.objects
for v in views:
    op = v in ('open', 'p8', 'p9')
    for n, s, ang in (('左前門', 1, -62), ('左後門', 1, -62)):
        ob[n].rotation_euler = (0, 0, math.radians(ang) * s * op)
    ob['尾蓋'].rotation_euler = (0, math.radians(62) * (v == 'trunk'), 0)
    p, t, f = V[v]
    cam.location = p
    cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens, cam.data.clip_start = f, .02
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = WD, int(WD * .56), 100
    r.filepath = f'{O}/x_{v}.png'
    r.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
