"""基本造型：倒角方塊、車削、放樣、掃掠、擠出、文字、皮革座椅外形。"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from core import MATS, attach, coll


def finish(name, bm, material, parent=None, collection='車身', angle=38, uv=None, flat=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces) if not getattr(bm, '_keep', False) else None
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if not flat:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
    me.materials.append(MATS[material])
    if uv:
        lay = me.uv_layers.new(name='UVMap')
        co = np.array([me.vertices[l.vertex_index].co for l in me.loops])
        nr = np.array([p.normal for p in me.polygons for _ in p.loop_indices])
        lay.data.foreach_set('uv', np.asarray(uv(co, nr), 'f').ravel())
    o = bpy.data.objects.new(name, me)
    coll(collection).objects.link(o)
    if parent:
        attach(o, parent)
    return o


def box(name, c, size, material, r=.004, seg=2, rot=None, parent=None, collection='車身', taper=None, **k):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if taper:
            taper(v)
    if r > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(r, min(size) * .49), segments=seg, profile=.5, affect='EDGES')
    M = Matrix.Translation(Vector(c))
    if rot:
        M = M @ rot
    bm.transform(M)
    return finish(name, bm, material, parent, collection, **k)


def prism(name, poly, d0, d1, material, plane='xz', r=.0, seg=2, parent=None, collection='車身', rot=None, at=(0, 0, 0), **k):
    """平面多邊形擠出；plane 決定多邊形兩軸，d0~d1 是第三軸範圍"""
    bm = bmesh.new()
    ax = {'xz': (0, 2, 1), 'yz': (1, 2, 0), 'xy': (0, 1, 2)}[plane]
    vs = []
    for p in poly:
        q = [0, 0, 0]
        q[ax[0]], q[ax[1]], q[ax[2]] = p[0], p[1], d0
        vs.append(bm.verts.new(q))
    f = bm.faces.new(vs)
    e = bmesh.ops.extrude_face_region(bm, geom=[f])
    d = [0, 0, 0]
    d[ax[2]] = d1 - d0
    bmesh.ops.translate(bm, verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)], vec=d)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if r > 0:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and any(len(f.verts) > 4 or f.calc_area() > 0 for f in e.link_faces) and e.calc_face_angle(0) > .6]
        bmesh.ops.bevel(bm, geom=ed, offset=r, segments=seg, profile=.5, affect='EDGES')
    big = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=big)
    M = Matrix.Translation(Vector(at))
    if rot:
        M = M @ rot
    bm.transform(M)
    return finish(name, bm, material, parent, collection, **k)


def lathe(name, prof, material, seg=64, M=None, parent=None, collection='車身', closed=False, **k):
    """prof：[(半徑, 軸向)]，繞 Y 軸"""
    bm = bmesh.new()
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        rows.append([bm.verts.new((r * math.cos(a), y, r * math.sin(a))) for r, y in prof])
    n = len(prof)
    for i in range(seg):
        a, b = rows[i], rows[(i + 1) % seg]
        for j in range(n if closed else n - 1):
            q = [a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]]
            try:
                bm.faces.new(q)
            except ValueError:
                pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    if M:
        bm.transform(M)
    return finish(name, bm, material, parent, collection, **k)


def loft(name, rings, material, cap=True, closed=True, parent=None, collection='車身', M=None, keep=False, **k):
    bm = bmesh.new()
    R = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(R[0])
    for a, b in zip(R, R[1:]):
        for j in range(n if closed else n - 1):
            try:
                bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
            except ValueError:
                pass
    if cap and closed:
        for r in (R[0], R[-1]):
            c = bm.verts.new(sum((v.co for v in r), Vector()) / n)
            for j in range(n):
                bm.faces.new((r[j], r[(j + 1) % n], c))
    if M:
        bm.transform(M)
    return finish(name, bm, material, parent, collection, **k)


def tube(name, path, r, material, seg=10, closed=False, parent=None, collection='車身', flat=(1, 1), up=(0, 0, 1), **k):
    """沿路徑掃掠圓（flat 可壓扁）；r 可為數列"""
    P = [Vector(p) for p in path]
    n = len(P)
    rr = r if hasattr(r, '__len__') else [r] * n
    rings, U = [], Vector(up)
    for i, p in enumerate(P):
        a = P[i - 1] if (i or closed) else P[0]
        b = P[(i + 1) % n] if (i < n - 1 or closed) else P[-1]
        t = (b - a).normalized()
        s = t.cross(U)
        if s.length < 1e-4:
            s = t.cross(Vector((0, 1, 0)))
        s.normalize()
        u = s.cross(t).normalized()
        rings.append([p + s * math.cos(2 * math.pi * j / seg) * rr[i] * flat[0] + u * math.sin(2 * math.pi * j / seg) * rr[i] * flat[1] for j in range(seg)])
    if closed:
        rings.append(rings[0])
    return loft(name, rings, material, cap=not closed, parent=parent, collection=collection, **k)


def text(name, s, size, material, M, depth=.001, parent=None, collection='車身', space=1.0, sx=1.0, font=None, align='CENTER'):
    c = bpy.data.curves.new(name, 'FONT')
    c.body, c.size, c.extrude, c.space_character = s, size, depth, space
    c.align_x, c.align_y = align, 'CENTER'
    c.resolution_u = 4
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new(name, c)
    coll(collection).objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    me.transform(M @ Matrix.Diagonal((sx, 1, 1, 1)))
    me.name = name
    me.materials.clear()
    me.materials.append(MATS[material])
    o = bpy.data.objects.new(name, me)
    coll(collection).objects.link(o)
    if parent:
        attach(o, parent)
    return o


def frame(o, x, z):
    """由原點與兩個方向（文字的右方、面向）組出矩陣：X=右、Z=面向、Y=上"""
    X, Z = Vector(x).normalized(), Vector(z).normalized()
    Y = Z.cross(X).normalized()
    X = Y.cross(Z).normalized()
    M = Matrix((X, Y, Z)).transposed().to_4x4()
    M.translation = Vector(o)
    return M


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def grid(name, f, nu, nv, material, parent=None, collection='車身', flip=False, uv=None, closed_u=False, **k):
    """參數曲面格網 f(u,v)，u、v 為 0~1"""
    bm = bmesh.new()
    V = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + (0 if closed_u else 1))]
    for i in range(nu):
        for j in range(nv):
            a, b = V[i], V[(i + 1) % len(V)]
            q = (a[j], b[j], b[j + 1], a[j + 1])
            bm.faces.new(q[::-1] if flip else q)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    me.materials.append(MATS[material])
    if uv:
        lay = me.uv_layers.new(name='UVMap')
        co = np.array([me.vertices[l.vertex_index].co for l in me.loops])
        lay.data.foreach_set('uv', np.asarray(uv(co, None), 'f').ravel())
    o = bpy.data.objects.new(name, me)
    coll(collection).objects.link(o)
    if parent:
        attach(o, parent)
    return o


def mirror(o, name=None, parent=None):
    """左右鏡射（Y → -Y）"""
    me = o.data.copy()
    me.transform(o.matrix_world @ Matrix.Identity(4))
    n = [tuple(c.vector) for c in me.corner_normals]
    me.transform(Matrix.Diagonal((1, -1, 1, 1)))
    me.flip_normals()
    q = bpy.data.objects.new(name or o.name.replace('左', '右'), me)
    coll(o.users_collection[0].name).objects.link(q)
    if parent:
        attach(q, parent)
    return q
