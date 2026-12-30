"""Retargets the CC0 Quaternius Universal Animation Library onto the 17-bone god rig -> public/env/anims.bin"""
import json,struct,sys,os
import numpy as np
from scipy.spatial.transform import Rotation as Ro, Slerp
S='/home/claude/src_assets/ual/'; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BN=['hips','spine','chest','neck','head','armU_L','armF_L','hand_L','armU_R','armF_R','hand_R','thigh_L','shin_L','foot_L','thigh_R','shin_R','foot_R']
PAR=[-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14,15]
SRC=['pelvis','spine_02','spine_03','neck_01','Head']+[f'{b}_{s}' for s in 'lr' for b in('upperarm','lowerarm','hand')]+[f'{b}_{s}' for s in 'lr' for b in('thigh','calf','foot')]
CLIPS={1:"Idle_Loop Idle_Tired_Loop Walk_Loop Jog_Fwd_Loop Jog_Bwd_Loop Jog_Left_Loop Jog_Right_Loop Jog_Fwd_L_Loop Jog_Fwd_R_Loop Jog_Bwd_L_Loop Jog_Bwd_R_Loop Sprint_Loop Jump_Start Jump_Loop Jump_Land Roll Dodge_Left Dodge_Right BackFlip Hit_Chest Hit_Head Hit_Shoulder_L Hit_Shoulder_R Hit_Stomach Death01 Death02 Kick Punch_Cross Punch_Jab Spell_Double_Enter Spell_Double_Idle_Loop Spell_Double_Shoot_Loop Spell_Simple_Enter Spell_Simple_Idle_Loop Spell_Simple_Shoot Spell_Simple_Exit Swim_Fwd_Loop Sword_Idle Sword_Attack Celebration Crouch_Idle_Loop".split(),
2:"Hit_Knockback Idle_Shield_Break Idle_Shield_Loop KipUp LayToIdle LiftAir LiftAir_Fall LiftAir_Fall_Air_Loop LiftAir_Fall_Impact LiftAir_Hit_L LiftAir_Hit_R LiftAir_Idle_Loop Melee_Combo Melee_Hook Melee_Hook_Rec Melee_Knee Melee_Uppercut MonsterTransformation NinjaJump_Double NinjaJump_Idle_Loop NinjaJump_Land NinjaJump_Start OverhandThrow Shield_Dash Shield_OneShot Slide_Start Sword_Aerial_A Sword_Aerial_A_Rec Sword_Aerial_B Sword_Aerial_Combo_Loop Sword_Aerial_Idle_Loop Sword_Block Sword_Dash Sword_GroundPound Sword_Heavy_A Sword_Heavy_A_Rec Sword_Heavy_B Sword_Heavy_B_Rec Sword_Heavy_C Sword_Heavy_C_Rec Sword_Heavy_Combo Sword_Heavy_D Sword_Light_A Sword_Light_A_Rec Sword_Light_B Sword_Light_B_Rec Sword_Light_C Sword_Light_C_Rec Sword_Light_D Sword_Regular_A Sword_Regular_A_Rec Sword_Regular_B Sword_Regular_B_Rec Sword_Regular_C Sword_UpperCut Yes Walk_Bwd_Loop Walk_Fwd_Loop Walk_L_Loop Walk_R_Loop".split()}
class GLB:
    def __init__(s,f):
        b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; s.j=json.loads(b[20:20+n]); s.b=b[28+n:]; s.N=s.j['nodes']
        s.par={c:i for i,x in enumerate(s.N) for c in x.get('children',[])}; sk=s.j['skins'][0]; s.id={s.N[i]['name']:i for i in sk['joints']}
        ib=s.acc(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1); s.rest={i:np.linalg.inv(m) for i,m in zip(sk['joints'],ib)}
    def acc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        assert a['componentType']==5126 and v.get('byteStride',0) in(0,4*c); return np.frombuffer(s.b,'<f4',a['count']*c,o).reshape(-1,c).astype(float)
    def clip(s,name,fps=30):
        a=next(x for x in s.j['animations'] if x['name']==name); T={}
        dur=max(s.acc(x['input']).max() for x in a['samplers']); ts=np.arange(int(round(dur*fps))+1)/fps
        for c in a['channels']:
            q=a['samplers'][c['sampler']]; t=s.acc(q['input'])[:,0]; v=s.acc(q['output']); p=c['target']['path']
            if q.get('interpolation')=='CUBICSPLINE': v=v.reshape(len(t),3,-1)[:,1]
            u=np.clip(ts,t[0],t[-1])
            if p=='rotation': r=Slerp(t,Ro.from_quat(v))(u).as_quat() if len(t)>1 else np.repeat(v,len(ts),0)
            else: r=np.stack([np.interp(u,t,v[:,k]) for k in range(v.shape[1])],1)
            T[(c['target']['node'],p)]=r
        W={}; n=len(ts)
        def world(i):
            if i in W: return W[i]
            x=s.N[i]; R=T.get((i,'rotation'),np.tile(x.get('rotation',[0,0,0,1]),(n,1))); t=T.get((i,'translation'),np.tile(x.get('translation',[0,0,0]),(n,1))); sc=np.array(x.get('scale',[1,1,1]))
            M=np.zeros((n,4,4)); M[:,:3,:3]=Ro.from_quat(R).as_matrix()*sc; M[:,:3,3]=t; M[:,3,3]=1
            if i in s.par: M=world(s.par[i])@M
            W[i]=M; return M
        return {k:world(i) for k,i in s.id.items()}
def nrm(v): return v/np.linalg.norm(v,axis=-1,keepdims=True)
def rotm(M): return M[...,:3,:3]/np.linalg.norm(M[...,:3,:3],axis=-2,keepdims=True)
def arc(a,b): # rotation taking a to b
    a,b=nrm(a),nrm(b); v=np.cross(a,b); c=a@b; s=np.linalg.norm(v); return Ro.from_rotvec(v/s*np.arctan2(s,c)).as_matrix() if s>1e-6 else np.eye(3)
def basis(f,u): f=nrm(f); r=nrm(np.cross(u,f)); return np.stack([r,np.cross(f,r),f],1)
def main():
    meta=json.load(open('/tmp/god_mars/meta.json')); JT={k:np.array(v) for k,v in meta['joints'].items()}; hand=meta['hand']
    out=[];blob=b'';HT_={}
    for lib,names in CLIPS.items():
        g=GLB(S+f'UAL{lib}.glb'); rp={k:g.rest[i][:3,3] for k,i in g.id.items()}; rr={k:rotm(g.rest[i]) for k,i in g.id.items()}
        if lib==1: print({k:rp[k].round(2) for k in('pelvis','Head','hand_l','foot_l','ball_l')})
        A={i:np.eye(3) for i in range(17)}
        for s,q in(('L','l'),('R','r')):
            for a,b,c,d in(('armU_','armF_','upperarm_','lowerarm_'),('armF_','hand_','lowerarm_','hand_'),('thigh_','shin_','thigh_','calf_'),('shin_','foot_','calf_','foot_')): A[BN.index(a+s)]=arc(JT[b+s]-JT[a+s],rp[d+q]-rp[c+q])
            hs=basis(rp['middle_01_'+q]-rp['hand_'+q],rp['index_01_'+q]-rp['pinky_01_'+q]); ht=basis(np.array(hand[s][0]),np.array(hand[s][1])); A[BN.index('hand_'+s)]=hs@ht.T
        legS=rp['thigh_l'][1]-rp['foot_l'][1]
        for n in names:
            W=g.clip(n); F=len(W['pelvis']); D=np.zeros((F,17,3,3))
            for i,b in enumerate(SRC): D[:,i]=rotm(W[b])@rr[b].T@A[i]
            L=np.zeros((F,17,4))
            for i in range(17): 
                m=D[:,i] if PAR[i]<0 else D[:,PAR[i]].transpose(0,2,1)@D[:,i]; q=Ro.from_matrix(m).as_quat()
                for f in range(1,F):
                    if q[f]@q[f-1]<0: q[f]*=-1
                L[:,i]=q
            hp=(W['pelvis'][:,:3,3]-rp['pelvis'])/legS; cd=[]
            for q in 'lr':
                off=W['upperarm_'+q][:,:3,3]-W['spine_03'][:,:3,3]; cd.append(np.einsum('fji,fj->fi',D[:,2],off)-(rp['upperarm_'+q]-rp['spine_03']))
            J=JT; O=np.array([J[b]-(J[BN[PAR[k]]] if PAR[k]>=0 else 0) for k,b in enumerate(BN)]); pw=np.zeros((F,17,3)); pw[:,0]=J['hips']+hp*(J['thigh_L'][1]-J['foot_L'][1])
            for k in range(1,17): pw[:,k]=pw[:,PAR[k]]+np.einsum('fij,j->fi',D[:,PAR[k]],O[k])
            def peak(b,ax,l):
                tp=pw[:,b]+np.einsum('fij,j->fi',D[:,b],np.array(ax)*l); v=np.linalg.norm(np.gradient(tp,axis=0),axis=1)*30; v=v*(tp[:,2]>.15); k=int(v.argmax()); return k/30,float(v.max())
            hr=peak(10,hand['R'][1],.75); hl=peak(7,hand['L'][0],.1); fr=max((peak(13,[0,0,1],.15),peak(16,[0,0,1],.15)),key=lambda q:q[1])
            HT_[n]=(round(hr[0],3),round(hl[0],3),round(fr[0],3)); row=np.concatenate([np.round(L.reshape(F,-1)*32767),np.round(np.concatenate([hp,*cd],1)*8000)],1).astype('<i2'); out.append(dict(n=n,f=F,o=len(blob))); blob+=row.tobytes()
    h=json.dumps(dict(bones=BN,parents=PAR,stride=77,fps=30,clips=[dict(c,h=HT_[c['n']]) for c in out])).encode(); h+=b' '*((-len(h))%4)
    open(ROOT+'/public/env/anims.bin','wb').write(struct.pack('<I',len(h))+h+blob); print({c['n']:(round(c['f']/30,2),)+HT_[c['n']] for c in out}); print(len(out),'clips',len(blob)/1e3,'KB')
def load():
    b=open(ROOT+'/public/env/anims.bin','rb').read(); n=struct.unpack('<I',b[:4])[0]; h=json.loads(b[4:4+n]); C={}
    for c in h['clips']: C[c['n']]=np.frombuffer(b,'<i2',c['f']*77,4+n+c['o']).reshape(-1,77).astype(float)
    return h,C
if __name__=='__main__': main()
