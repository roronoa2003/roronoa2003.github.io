import numpy as np, json, struct, bpy
from scipy.spatial.transform import Rotation as Ro
import anim
def add_actions(rig,ROOT):
    """every clip as a Blender action on the rig"""
    h,C=anim.load(); A=rig.data; K=np.array([[1,0,0],[0,0,-1],[0,1,0]],float); leg=(A.bones['thigh_L'].head_local-A.bones['foot_L'].head_local).length
    for pb in rig.pose.bones: pb.rotation_mode='QUATERNION'
    rig.animation_data_create()
    for name,c in C.items():
        F=len(c); act=bpy.data.actions.new(name); act.use_fake_user=True; sl=act.slots.new('OBJECT','rig'); cb=act.layers.new('base').strips.new(type='KEYFRAME').channelbag(sl,ensure=True); fr=np.arange(F)*.8+1
        def put(path,vals):
            for k in range(vals.shape[1]):
                fc=cb.fcurves.new(path,index=k); fc.keyframe_points.add(F); fc.keyframe_points.foreach_set('co',np.stack([fr,vals[:,k]],1).astype(np.float32).ravel()); fc.update()
        for i,b in enumerate(h['bones']):
            R=np.array(A.bones[b].matrix_local.to_3x3()); m=R.T@(K@Ro.from_quat(c[:,i*4:i*4+4]).as_matrix()@K.T)@R; q=Ro.from_matrix(m).as_quat()[:,[3,0,1,2]]
            for f in range(1,F):
                if q[f]@q[f-1]<0: q[f]*=-1
            put(f'pose.bones["{b}"].rotation_quaternion',q)
            if b=='hips': put(f'pose.bones["hips"].location',(c[:,68:71]/8000*leg)@K.T@R)
        if name=='Sword_Idle': rig.animation_data.action=act; rig.animation_data.action_slot=sl
    bpy.context.scene.render.fps=24; bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=60
def inject(f,ROOT,meta):
    """append all clips to the GLB as glTF animations, plus meta in asset.extras"""
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); bl=bytearray(b[28+n:]); 
    N=j['nodes']; par={c:i for i,x in enumerate(N) for c in x.get('children',[])}; ids={x['name']:i for i,x in enumerate(N) if 'name' in x}
    def wr(i): r=Ro.from_quat(N[i].get('rotation',[0,0,0,1])).as_matrix(); return wr(par[i])@r if i in par else r
    def acc(a,t):
        while len(bl)%4: bl.append(0)
        q=t=='VEC4'; a=np.round(np.asarray(a)*32767).astype('<i2') if q else np.asarray(a,'<f4'); j['bufferViews'].append(dict(buffer=0,byteOffset=len(bl),byteLength=a.nbytes)); bl.extend(a.tobytes()); d=dict(bufferView=len(j['bufferViews'])-1,componentType=5122 if q else 5126,count=len(a),type=t)
        if q: d['normalized']=True
        if t=='SCALAR': d['min']=[float(a.min())]; d['max']=[float(a.max())]
        j['accessors'].append(d); return len(j['accessors'])-1
    h,C=anim.load(); J=meta['joints']; leg=J['thigh_L'][1]-J['foot_L'][1]; j['animations']=[]; tc={}
    RW={x:wr(ids[x]) for x in h['bones']}; RP={x:(wr(par[ids[x]]) if ids[x] in par else np.eye(3)) for x in h['bones']}
    for name,c in C.items():
        F=len(c); 
        if F not in tc: tc[F]=acc(np.arange(F)/30,'SCALAR')
        an=dict(name=name,channels=[],samplers=[])
        def put(node,path,a,t): an['samplers'].append(dict(input=tc[F],output=acc(a,t),interpolation='LINEAR')); an['channels'].append(dict(sampler=len(an['samplers'])-1,target=dict(node=node,path=path)))
        for i,x in enumerate(h['bones']):
            q=Ro.from_matrix(RP[x].T@Ro.from_quat(c[:,i*4:i*4+4]).as_matrix()@RW[x]).as_quat()
            for k in range(1,F):
                if q[k]@q[k-1]<0: q[k]*=-1
            put(ids[x],'rotation',q,'VEC4')
            if x=='hips': put(ids[x],'translation',np.array(N[ids[x]].get('translation',[0,0,0]))+(c[:,68:71]/8000*leg)@RP[x],'VEC3')
        j['animations'].append(an)
    j['asset']['extras']=meta; j['asset']['copyright']="Figures generated on the owner's Higgsfield account (Nano Banana 3 images, Tripo H3.1 meshes), rigged for Aftertide. Hands: MakeHuman (CC0). Motion: Quaternius Universal Animation Library (CC0)."
    while len(bl)%4: bl.append(0)
    j['buffers'][0]['byteLength']=len(bl); s=json.dumps(j,separators=(',',':')).encode(); s+=b' '*((-len(s))%4)
    open(f,'wb').write(struct.pack('<III',0x46546C67,2,28+len(s)+len(bl))+struct.pack('<II',len(s),0x4E4F534A)+s+struct.pack('<II',len(bl),0x4E4942)+bytes(bl))
