import bpy,sys,math
from mathutils import Vector
names=sys.argv[1:]
from PIL import Image
S=[]
for n in names:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'/home/claude/src_assets/ai/{n}.glb'); s=bpy.context.scene
    o=[x for x in s.objects if x.type=='MESH'][0]; bb=[o.matrix_world@Vector(c) for c in o.bound_box]; print(n,[round(min(c[i] for c in bb),3) for i in range(3)],[round(max(c[i] for c in bb),3) for i in range(3)],len(o.data.polygons))
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.85,1,1)
    l=bpy.data.lights.new('l','SUN');l.energy=3;q=bpy.data.objects.new('l',l);q.rotation_euler=(.8,0,.6);s.collection.objects.link(q)
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=1.06;k=bpy.data.objects.new('c',c);s.collection.objects.link(k);s.camera=k
    s.render.engine='CYCLES';s.cycles.samples=8;s.render.resolution_x=s.render.resolution_y=520
    for a in(0,90,180): 
        t=math.radians(a); k.location=(3*math.sin(t),-3*math.cos(t),0); k.rotation_euler=(math.pi/2,0,t); s.render.filepath=f'/tmp/pk_{n}_{a}.png'; bpy.ops.render.render(write_still=True); S.append(Image.open(s.render.filepath).convert('RGB'))
O=Image.new('RGB',(1560,520*len(names)));[O.paste(i,(520*(j%3),520*(j//3))) for j,i in enumerate(S)];O.save('/tmp/pk.jpg',quality=88)
