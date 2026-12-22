"""檢查：從外面往車子打光線，第一個碰到的若是車室零件或內襯，就是穿出外殼。"""
import collections
import math
import bpy
import numpy as np
from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get()
sc = bpy.context.scene
for o in bpy.data.collections['車庫'].objects: o.hide_viewport = True
dg.update()
bad = {o.name for o in bpy.data.collections['車室'].objects} | {o.name for o in bpy.data.objects if any(k in o.name for k in ('內襯', '內壁', '封板', '門殼', '門緣', '開口', '窗緣'))}
hit = collections.defaultdict(list)
def shoot(o, d):
    ok, p, n, i, ob, m = sc.ray_cast(dg, o, d, distance=9)
    if ok and ob.name in bad: hit[ob.name].append(tuple(round(c, 3) for c in p))
st = .012
for x in np.arange(-2.66, 2.54, st):
    for z in np.arange(.40, 1.56, st): shoot(Vector((x, 2, z)), Vector((0, -1, 0)))
    for y in np.arange(0, .96, st): shoot(Vector((x, y, 2.5)), Vector((0, 0, -1)))
for y in np.arange(0, .96, st):
    for z in np.arange(.40, 1.56, st):
        for s in (1, -1): shoot(Vector((s * 4, y, z)), Vector((-s, 0, 0)))
for a in (35, 60, 120, 145):
    d = Vector((-math.cos(math.radians(a)), -math.sin(math.radians(a)), -.22)).normalized()
    u = d.cross(Vector((0, 0, 1))).normalized(); w = u.cross(d)
    for i in np.arange(-2.7, 2.7, st * 1.5):
        for j in np.arange(-.55, .75, st * 1.5): shoot(Vector((0, 0, .85)) + u * i + w * j - d * 4, d)
for k, v in sorted(hit.items(), key=lambda t: -len(t[1])):
    q = np.array(v); print(k, len(v), 'min', q.min(0), 'max', q.max(0))
print('total', sum(map(len, hit.values())))
