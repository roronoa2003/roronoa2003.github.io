"""Eight figures in still poses, thinned for use as marble statues, plus the pieces from fx_models.py -> public/env/fx.glb"""
import bpy,os,sys
from mathutils import Matrix
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S=dict(jupiter=('Idle_Loop',10),neptune=('Idle_Loop',30),pluto=('Spell_Simple_Idle_Loop',8),mars=('Sword_Block',8),mercury=('Idle_Loop',22),vulcan=('Idle_Loop',5),diana=('Sword_Block',10),minerva=('Idle_Shield_Loop',10)); D=[]
for g,(ac,fr) in S.items():
    bpy.ops.wm.open_mainfile(filepath=f'{ROOT}/blend/{g}.blend'); rig=bpy.data.objects['rig']; a=bpy.data.actions.get(ac)
    if not rig.animation_data: rig.animation_data_create()
    rig.animation_data.action=a
    try: rig.animation_data.action_slot=a.slots[0]
    except Exception: pass
    bpy.context.scene.frame_set(fr); dg=bpy.context.evaluated_depsgraph_get(); ms=[]
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        e=o.evaluated_get(dg); m=bpy.data.meshes.new_from_object(e); m.transform(e.matrix_world); m.materials.clear(); n=bpy.data.objects.new('s',m); ms.append((o.name,n))
    for o in list(bpy.data.objects): 
        if o.name not in [n.name for _,n in ms]: bpy.data.objects.remove(o)
    for _,n in ms: bpy.context.scene.collection.objects.link(n)
    bpy.ops.object.select_all(action='DESELECT'); [n.select_set(True) for _,n in ms]; bpy.context.view_layer.objects.active=ms[0][1]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; o.name='statue_'+g; o.data.name=o.name
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.object.mode_set(mode='OBJECT'); d=o.modifiers.new('d','DECIMATE'); d.ratio=min(1,19000/len(o.data.polygons)); bpy.ops.object.modifier_apply(modifier='d'); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); print(g,len(o.data.polygons),[round(x,2) for x in o.dimensions]); f=f'/tmp/st_{g}.blend'; bpy.data.libraries.write(f,{o}); D.append((f,o.name))
bpy.ops.wm.open_mainfile(filepath='/tmp/fxm.blend')
for f,n in D:
    with bpy.data.libraries.load(f) as (a,b): b.objects=[n]
    for o in b.objects: bpy.context.scene.collection.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/blend/fx.blend',compress=True)
bpy.ops.export_scene.gltf(filepath=ROOT+'/public/env/fx.glb',export_format='GLB',export_yup=True,export_materials='NONE',export_animations=False,export_apply=True); print('MB',os.path.getsize(ROOT+'/public/env/fx.glb')/1e6)
