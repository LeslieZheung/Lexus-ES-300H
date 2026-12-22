import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector

def cam_side(res=(1103,527)):
    """跟官網側視圖同一個取景：鏡頭高 1.307 m、距中線 26.7 m、每像素 5.288 mm"""
    s=bpy.context.scene
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera=c
    d=26.7; c.data.sensor_width=36; c.data.lens=36*d/(res[0]*.005288); c.data.clip_end=200
    # 影像左邊是車尾：從 -Y 側看，右手邊是 +X
    c.location=(-.064+(594-594)*.005288,-d,1.307); c.rotation_euler=(math.pi/2,0,0)
    c.data.shift_x=-(594-res[0]/2)/res[0]; c.data.shift_y=(114.4-res[1]/2)/res[0]
    s.render.resolution_x,s.render.resolution_y=res
    return c
def cam(loc,tgt,lens=50,res=(1000,520)):
    s=bpy.context.scene
    c=bpy.data.objects.get('cam') or bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))
    if c.name not in s.collection.objects: s.collection.objects.link(c)
    s.camera=c; c.data.lens=lens; c.data.shift_x=c.data.shift_y=0; c.data.clip_start=.02; c.data.clip_end=200
    c.location=loc; c.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    s.render.resolution_x,s.render.resolution_y=res
    return c
def studio(strength=.55):
    s=bpy.context.scene
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.85,1); w.node_tree.nodes['Background'].inputs[1].default_value=strength
    for i,(l,sz,p) in enumerate([((0,0,4.5),(1.2,7),260),((0,-6,3),(8,.5),200),((0,6,3),(8,.5),200),((7,0,2.5),(.5,5),120),((-7,0,2.5),(.5,5),120)]):
        L=bpy.data.lights.new('a%d'%i,'AREA'); L.shape='RECTANGLE'; L.size,L.size_y=sz; L.energy=p
        o=bpy.data.objects.new('a%d'%i,L); s.collection.objects.link(o); o.location=l
        o.rotation_euler=(Vector((0,0,.6))-Vector(l)).to_track_quat('-Z','Y').to_euler()
    me=bpy.data.meshes.new('gnd'); me.from_pydata([(-15,-15,0),(15,-15,0),(15,15,0),(-15,15,0)],[],[(0,1,2,3)])
    g=bpy.data.objects.new('gnd',me); s.collection.objects.link(g)
    m=bpy.data.materials.new('gnd'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.35,.35,.36,1); me.materials.append(m)
def render(path,samples=24):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=samples; s.cycles.use_denoising=True
    s.cycles.max_bounces=6; s.view_settings.view_transform='AgX'; s.render.filepath=path; s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True)
