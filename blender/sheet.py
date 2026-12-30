import bpy,sys,math
from mathutils import Vector
from PIL import Image,ImageDraw
g=sys.argv[1]; items=[x.split(':') for x in sys.argv[2:]]
bpy.ops.wm.open_mainfile(filepath=f'/home/claude/aftertide/blend/{g}.blend'); sc=bpy.context.scene; rig=bpy.data.objects['rig']
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.42,.55,1)
l=bpy.data.lights.new('s','SUN'); l.energy=4; o=bpy.data.objects.new('s',l); o.rotation_euler=(.9,0,.7); sc.collection.objects.link(o)
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=50
co.location=Vector((2.6,-3.4,1.4)); co.rotation_euler=(Vector((0,0,.95))-co.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=6; sc.cycles.use_denoising=True; sc.render.resolution_x=300; sc.render.resolution_y=340
ims=[]
for n,t in items:
    a=bpy.data.actions[n]; rig.animation_data.action=a; rig.animation_data.action_slot=a.slots[0]; L=a.frame_range; f=1+float(t)*(L[1]-1); sc.frame_set(int(f),subframe=f%1); sc.render.filepath='/tmp/s.png'; bpy.ops.render.render(write_still=True); i=Image.open('/tmp/s.png').convert('RGB'); ImageDraw.Draw(i).text((4,4),f'{n} {t}',fill=(255,255,0)); ims.append(i)
c=6; r=math.ceil(len(ims)/c); O=Image.new('RGB',(300*c,340*r)); [O.paste(i,(300*(k%c),340*(k//c))) for k,i in enumerate(ims)]; O.save('/tmp/sheet.jpg',quality=88)
