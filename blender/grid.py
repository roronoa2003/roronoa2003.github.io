import bpy,sys,math
from PIL import Image,ImageDraw
names=sys.argv[1:]; O=Image.new('RGB',(2000,1000)); 
for i,n in enumerate(names):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'/home/claude/src_assets/ai/{n}.glb'); s=bpy.context.scene
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.9,1,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.3
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=1.0;k=bpy.data.objects.new('c',c);s.collection.objects.link(k);s.camera=k
    s.render.engine='CYCLES';s.cycles.samples=6;s.render.resolution_x=s.render.resolution_y=1000
    k.location=(3,0,0);k.rotation_euler=(math.pi/2,0,math.pi/2);s.render.filepath=f'/tmp/gr_{n}.png';bpy.ops.render.render(write_still=True)
    im=Image.open(s.render.filepath).convert('RGB');d=ImageDraw.Draw(im)
    for q in range(0,1001,50): d.line([(0,q),(1000,q)],fill=(255,255,0) if q%100==0 else (90,160,160));d.line([(q,0),(q,1000)],fill=(255,255,0) if q%100==0 else (90,160,160))
    for q in range(0,1000,100): d.text((152,q+1),str(q),fill=(255,0,0));d.text((q+2,2),str(q),fill=(255,0,0))
    O.paste(im.crop((150,0,850,1000)).resize((500*1,714)),(i*500,0))
O.crop((0,0,2000,714)).save('/tmp/grid.jpg',quality=90)
