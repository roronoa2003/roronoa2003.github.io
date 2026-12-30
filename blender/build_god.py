"""Builds one god: python3 build_god.py jupiter [--preview]. Output: public/figures/NAME.glb, blend/NAME.blend"""
import sys,os,math,json,struct,time
import numpy as np
import bpy,bmesh
from mathutils import Vector,Matrix
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image
import mh,tex
from gods import G
NAME=sys.argv[1]; R=G[NAME]; PREVIEW='--preview' in sys.argv; SKIPTEX='--notex' in sys.argv
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TMP=f'/tmp/god_{NAME}'; os.makedirs(TMP,exist_ok=True)
HT=dict(jupiter=1.95,neptune=1.96,pluto=1.98,mars=1.93,mercury=1.80,vulcan=1.85,diana=1.78,minerva=1.84)[NAME]
rng=np.random.default_rng(sum(map(ord,NAME))); RES=2048; T0=time.time()
def log(*a): print(f'[{time.time()-T0:5.1f}s]',*a,flush=True)
B=mh.Base(); S=R['sex']; FEM=S=='female'
# ---------- shape ----------
def macro(V):
    a=R['age']*.45; ages=[('young',1-a),('old',a)]; m=R['muscle'];w=R['weight'];h=R['height']
    mm=[('maxmuscle',max(0,m*2-1)),('averagemuscle',1-abs(m*2-1)),('minmuscle',max(0,1-m*2))]
    ww=[('maxweight',max(0,w*2-1)),('averageweight',1-abs(w*2-1)),('minweight',max(0,1-w*2))]
    for ag,x in ages:
        if x>0: B.target(V,f'macrodetails/caucasian-{S}-{ag}',x)
        for mu,y in mm:
            for we,z in ww:
                k=x*y*z
                if k<=0: continue
                B.target(V,f'macrodetails/universal-{S}-{ag}-{mu}-{we}',k)
                B.target(V,f'macrodetails/height/{S}-{ag}-{mu}-{we}-maxheight',k*max(0,h-.4))
                B.target(V,f'macrodetails/proportions/{S}-{ag}-{mu}-{we}-idealproportions',k*.85)
    if FEM:
        for s in 'lr':
            B.target(V,f'armslegs/{s}-upperarm-muscle-incr',.25)
    else:
        for s in 'lr':
            for t,x in(('upperleg-muscle-incr',.7),('lowerleg-muscle-incr',.6),('upperarm-muscle-incr',.6),('lowerarm-muscle-incr',.6),('upperarm-shoulder-muscle-incr',.5)): B.target(V,f'armslegs/{s}-{t}',x*(R['muscle']-.4)/.6)
        B.target(V,'torso/torso-vshape-incr',.45); B.target(V,'torso/torso-muscle-pectoral-incr',.3)
    B.target(V,'head/head-age-incr',R['age']*.8)
    for k,x in R['face'].items(): B.target(V,k,x)
    for k,x in(('eyes/l-eye-corner1-up',.18),('cheek/l-cheek-volume-incr',.16),('mouth/mouth-trans-in',.10),('nose/nose-trans-out',.08),('ears/r-ear-rot-backward',.2),('expression/units/caucasian/eyebrows-left-up',.10)): B.target(V,k,x*(.6+.8*rng.random()))
    return V
V=macro(B.V0.copy())
bodyV=np.unique(B.F[B.G=='body'])
def expr(d):
    U=V.copy()
    for k,x in d.items(): B.target(U,'expression/units/caucasian/'+k,x)
    return U-V
EX={'blink':expr({'eye-left-closure':1.0,'eye-right-closure':1.0}),
 'shout':expr({'mouth-open':.85,'eyebrows-left-down':.5,'eyebrows-right-down':.5,'mouth-retraction':.25,'nose-left-elevation':.5,'nose-right-elevation':.5,'neck-platysma':.7,'eye-left-opened-up':.3,'eye-right-opened-up':.3}),
 'rage':expr({'eyebrows-left-down':1.0,'eyebrows-right-down':1.0,'nose-left-elevation':.9,'nose-right-elevation':.9,'mouth-parling':.7,'mouth-retraction':.35,'nose-compression':.5,'eye-left-slit':.35,'eye-right-slit':.35,'neck-platysma':.8})}
# scale to metres, feet on the ground
lo=V[bodyV,1].min(); hi=V[bodyV,1].max(); KS=HT/(hi-lo)
def norm(P): return (P-np.array([0,lo,0]))*KS
JR={}
def J(n,e): return norm(B.joint(V,B.skel['bones'][n][e]))
BONES=[('hips',None,'root','head'),('spine','hips','spine04','head'),('chest','spine','spine02','head'),('neck','chest','neck01','head'),('head','neck','head','head')]
for s,q in(('L','.L'),('R','.R')):
    BONES+=[('armU_'+s,'chest','upperarm01'+q,'head'),('armF_'+s,'armU_'+s,'lowerarm01'+q,'head'),('hand_'+s,'armF_'+s,'wrist'+q,'head')]
for s,q in(('L','.L'),('R','.R')):
    BONES+=[('thigh_'+s,'hips','upperleg01'+q,'head'),('shin_'+s,'thigh_'+s,'lowerleg01'+q,'head'),('foot_'+s,'shin_'+s,'foot'+q,'head')]
BN=[b[0] for b in BONES]; BI={n:i for i,n in enumerate(BN)}
H=np.array([J(b[2],b[3]) for b in BONES]); H[0]=[0,(J('upperleg01.L','head')[1]+.02),H[0][2]]
JH=dict(zip(BN,H))
def collapse(b):
    q='_'+b[-1] if b[-2:] in('.L','.R') else ''; r=b.split('.')[0]
    if r in('root','pelvis'): return {'hips':1}
    if r=='spine05': return {'hips':.6,'spine':.4}
    if r=='spine04': return {'hips':.12,'spine':.88}
    if r=='spine03': return {'spine':.55,'chest':.45}
    if r in('spine02','spine01','breast','clavicle'): return {'chest':1}
    if r=='shoulder01': return {'chest':.55,'armU'+q:.45}
    if r.startswith('upperarm'): return {'armU'+q:1}
    if r.startswith('lowerarm'): return {'armF'+q:1}
    if r.startswith(('wrist','metacarpal','finger')): return {'hand'+q:1}
    if r.startswith('upperleg'): return {'thigh'+q:1}
    if r.startswith('lowerleg'): return {'shin'+q:1}
    if r.startswith(('foot','toe')): return {'foot'+q:1}
    if r in('neck01','neck02'): return {'neck':1}
    if r=='neck03': return {'neck':.5,'head':.5}
    return {'head':1}
C=np.zeros((len(B.bones),17))
for i,b in enumerate(B.bones):
    for n,x in collapse(b).items(): C[i,BI[n]]=x
W17=B.W@C
# ---------- bake finger pose with the full 163-bone weights ----------
P=norm(V)
def rot(ax,a): return np.array(Matrix.Rotation(a,3,Vector(ax)))
GRIP={}
for s,q in(('L','.L'),('R','.R')):
    grip=(s=='R') or R['off'] is not None or R['weapon'] in('sceptre','trident','scythe','hammer')
    wr=J('wrist'+q,'head'); f=lambda a,b,e='head':J(f'finger{a}-{b}{q}',e)
    idx,pin=f(2,1),f(5,1); fd=f(3,1)-wr; fd/=np.linalg.norm(fd)
    ac=idx-pin; ac/=np.linalg.norm(ac)                   # pinky -> index
    pn=np.cross(fd,ac); pn/=np.linalg.norm(pn)
    th=f(1,2)-wr
    if np.dot(pn,(f(3,3)-f(3,1))-fd*np.dot(f(3,3)-f(3,1),fd))<0: pn=-pn  # palm side
    M={}
    for d in(2,3,4,5):
        cur=np.eye(4); ang=((68,78,50) if grip else (18+d*3,22+d*3,12))
        for j in(1,2,3):
            p=f(d,j); fdj=f(d,j,'tail')-p; fdj/=np.linalg.norm(fdj); ax=np.cross(fdj,pn); ax/=np.linalg.norm(ax)
            r=np.eye(4); r[:3,:3]=rot(ax,math.radians(ang[j-1])); t=np.eye(4);t[:3,3]=p; ti=np.eye(4);ti[:3,3]=-p
            cur=cur@t@r@ti; M[f'finger{d}-{j}{q}']=cur.copy()
    cur=np.eye(4)
    for j,a in((1,28 if grip else 6),(2,38 if grip else 10),(3,40 if grip else 8)):
        p=f(1,j); fdj=f(1,j,'tail')-p; fdj/=np.linalg.norm(fdj); tgt=(pn*.8+fd*.35-ac*.15) if j==1 else (pn*.35-ac*.75); ax=np.cross(fdj,tgt); ax/=np.linalg.norm(ax)
        r=np.eye(4); r[:3,:3]=rot(ax,math.radians(a)); t=np.eye(4);t[:3,3]=p; ti=np.eye(4);ti[:3,3]=-p
        cur=cur@t@r@ti; M[f'finger1-{j}{q}']=cur.copy()
    Q=np.zeros_like(P); P4=np.c_[P,np.ones(len(P))]; ws=np.zeros(len(P))
    for b,m in M.items():
        w=B.W[:,B.bones.index(b)]; Q+=(P4@m.T)[:,:3]*w[:,None]; ws+=w
    P=np.where(ws[:,None]>0,P*(1-ws[:,None])+Q,P)
    GRIP[s]=(wr+fd*np.linalg.norm(f(3,1)-wr)*.93+pn*.034,ac,pn,fd)
EXm={n:e*KS for n,e in EX.items()}
import scipy.sparse as sp
_f=B.F[B.G=='body']; _e=np.concatenate([_f[:,[0,1]],_f[:,[1,2]],_f[:,[2,3]],_f[:,[3,0]]]); _A=sp.coo_matrix((np.ones(len(_e)*2),(np.r_[_e[:,0],_e[:,1]],np.r_[_e[:,1],_e[:,0]])),shape=(len(P),len(P))).tocsr(); _A.data[:]=1; _D=np.maximum(np.asarray(_A.sum(1)).ravel(),1)
def lap(Q,n,f=.6):
    Q=Q.copy()
    for _ in range(n): Q+=f*((_A@Q)/_D[:,None]-Q)
    return Q
_lim=W17[:,[BI[x] for x in('spine','chest','armU_L','armU_R','armF_L','armF_R','thigh_L','thigh_R','shin_L','shin_R')]].sum(1); _lim=ndi_l=(_A@_lim/_D+_lim)/2; _lim*=np.isin(np.arange(len(P)),bodyV)
_rel=lap(P,1)-lap(P,26); P=P+_rel*(_lim*(0.25 if FEM else .55))[:,None]
Pcui=P+_rel*(1.1 if R['cuirass']=='muscle' else .3)*_lim[:,None]
log('shape',NAME,'verts',len(bodyV))
# ---------- blender helpers (glTF Y-up -> Blender Z-up) ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scn=bpy.context.scene
def b3(p): p=np.asarray(p); return np.stack([p[...,0],-p[...,2],p[...,1]],-1)
def y3(p): p=np.asarray(p); return np.stack([p[...,0],p[...,2],-p[...,1]],-1)
def material(name,col=(1,1,1),metal=0,rough=.6,imgs=None,alpha=None,emit=None,ds=False,nstr=1.):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*col,1); bs.inputs['Metallic'].default_value=metal; bs.inputs['Roughness'].default_value=rough
    if emit: bs.inputs['Emission Color'].default_value=(*emit,1); bs.inputs['Emission Strength'].default_value=1
    m.use_backface_culling=not ds
    if imgs:
        def im(f,nc):
            n=nt.nodes.new('ShaderNodeTexImage'); i=bpy.data.images.load(f); i.pack(); n.image=i
            if nc: i.colorspace_settings.name='Non-Color'
            return n
        if 'c' in imgs:
            n=im(imgs['c'],False); nt.links.new(n.outputs['Color'],bs.inputs['Base Color'])
            if alpha=='mask':
                mt=nt.nodes.new('ShaderNodeMath'); mt.operation='GREATER_THAN'; mt.inputs[1].default_value=.42; nt.links.new(n.outputs['Alpha'],mt.inputs[0]); nt.links.new(mt.outputs[0],bs.inputs['Alpha'])
        if 'n' in imgs:
            n=im(imgs['n'],True); nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=nstr; nt.links.new(n.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        if 'o' in imgs:
            n=im(imgs['o'],True); sp=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(n.outputs['Color'],sp.inputs[0]); nt.links.new(sp.outputs[1],bs.inputs['Roughness']); nt.links.new(sp.outputs[2],bs.inputs['Metallic'])
    return m
ALL=[]
def mesh(name,Pv,F,mat,uv=None,W=None,morph=None,smooth=True):
    """Pv Y-up verts; F list of faces; uv per-corner list aligned with F; W [n,17]; morph {name:delta}"""
    me=bpy.data.meshes.new(name); me.from_pydata(b3(Pv).tolist(),[],[list(map(int,f)) for f in F]); 
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.concatenate([np.asarray(u).reshape(-1) for u in uv]).astype(np.float32))
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); me.materials.append(mat)
    o=bpy.data.objects.new(name,me); scn.collection.objects.link(o); ALL.append(o)
    if W is not None: weights(o,W)
    if morph:
        o.shape_key_add(name='Basis',from_mix=False)
        for n,d in morph.items():
            kb=o.shape_key_add(name=n,from_mix=False); kb.data.foreach_set('co',b3(Pv+d).astype(np.float32).reshape(-1)); kb.value=0
    return o
def weights(o,W):
    W=W.copy(); s=np.sort(W,1)[:,-4:-3]; W[W<s]=0; W[W<.01]=0; W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    for i,n in enumerate(BN):
        g=o.vertex_groups.new(name=n); nz=np.nonzero(W[:,i])[0]
        for x in np.unique(np.round(W[nz,i],2)): 
            if x>0: g.add(nz[np.round(W[nz,i],2)==x].tolist(),float(x),'REPLACE')
# ---------- region measures ----------
def seg(a,b,P): 
    d=JH[b]-JH[a] if isinstance(b,str) else b-JH[a]; L=np.linalg.norm(d); return (P-JH[a])@d/L/L
tri=B.F[B.G=='body']; triT=B.FT[B.G=='body']
vn=np.zeros_like(P)
for a,b_,c in((0,1,2),(0,2,3)):
    n=np.cross(P[tri[:,b_]]-P[tri[:,a]],P[tri[:,c]]-P[tri[:,a]])
    for i in(a,b_,c): np.add.at(vn,tri[:,i],n)
vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9)
dom=W17.argmax(1)
yw=JH['spine'][1]; ych=JH['chest'][1]; yn=JH['neck'][1]; ycr=JH['thigh_L'][1]-.085; eyeY=norm(B.joint(V,B.skel['bones']['eye.L']['head']))[1]
hd=P[(dom==BI['head'])&np.isin(np.arange(len(P)),bodyV)]
hc=np.array([0,eyeY+.03,(hd[:,2].min()+hd[:,2].max())/2-.01])
# ---------- textures ----------
MAT={}
SK=mh.A+'/textures/'
def paint():
    uvq=B.VT[triT]; T=np.concatenate([np.arange(len(tri))]*2)
    ix=np.array([[0,1,2],[0,2,3]]); uv3=np.concatenate([uvq[:,i] for i in ix]); vi=np.concatenate([tri[:,i] for i in ix])
    at=np.concatenate([P[vi],vn[vi],W17[vi]],-1); M,cov=tex.bake(uv3,at,RES)
    M=tex.pad(M,cov); Pm=M[...,:3]; Nm=M[...,3:6]; Wm=M[...,6:]; dm=Wm.argmax(-1)
    gx=np.linalg.norm(np.gradient(ndi.gaussian_filter(Pm,(1,1,0)),axis=1),axis=-1); mpt=np.clip(ndi.gaussian_filter(gx,4),2e-4,4e-3)
    # skin -------------------------------------------------
    im=Image.open(SK+'skin_'+R['skin']+'_bare.jpg').convert('RGB').resize((RES,RES),Image.LANCZOS); c=np.asarray(im,np.float32)/255
    lum=c.mean(-1); hp=lum-ndi.gaussian_filter(lum,5)
    c=tex.lin(c)*np.array(R['tone'])
    if NAME=='vulcan': c=c*.55+tex.lin(np.array([.45,.27,.18]))*.25
    face=(dm==BI['head'])&(Pm[...,2]>hc[2]-.02)
    blot=tex.fbm(Pm,22,3); vein=tex.fbm(Pm,60,9)
    c=c*(1+(blot-.5)[...,None]*np.array([.22,.34,.30]))*(1+(vein-.5)[...,None]*.12)
    # warm, sun-worn tint on nose, cheeks, knuckles, elbows, knees
    cav=np.clip(-ndi.gaussian_laplace(Pm[...,2],3)*60,-1,1)
    dirt=np.clip(tex.fbm(Pm,7,21)-.52,0,1)*2.2*np.clip(1-(Pm[...,1]/1.2),.15,1); c=c*(1-dirt[...,None]*np.array([.30,.36,.40]))
    if NAME=='vulcan':
        soot=np.clip(tex.fbm(Pm,5,33)-.45,0,1)*2.; c=c*(1-soot[...,None]*.55)
    # beard shadow and scalp hair paint
    chinY=P[(dom==BI['head'])][:,1].min(); mouthY=norm(B.joint(V,B.skel['bones']['jaw']['tail']))[1]
    rx=Pm-hc
    if not FEM:
        bm=np.clip((mouthY+.028-Pm[...,1])/.02,0,1)*np.clip((Pm[...,2]-(hc[2]-.005))/.03,0,1)*(dm==BI['head'])
        side=np.clip((abs(Pm[...,0])-.052)/.012,0,1)*np.clip((eyeY-.005-Pm[...,1])/.02,0,1)*np.clip((Pm[...,2]-hc[2]+.01)/.02,0,1)*np.clip((hc[2]+.055-Pm[...,2])/.02,0,1)*(dm==BI['head']); bm=np.maximum(bm,side)
        st=np.clip(tex.noise(RES,2.2,5,2)*2-.55,0,1); k=(.75 if R['beard'] else .28)
        c=c*(1-(bm*k*(.55+.45*st))[...,None])+np.array(R['hairc'])*.35*(bm*k*.5)[...,None]
    scalp=np.clip((Pm[...,1]-(eyeY+.055)-np.clip(Pm[...,2]-hc[2],0,1)*.35)/.02,0,1)*(dm==BI['head'])
    if NAME!='vulcan': c=c*(1-scalp[...,None]*.8)+np.array(R['hairc'])*.5*scalp[...,None]*.8
    else: c=c*(1-scalp[...,None]*.18)
    # eyebrows painted through the CC0 eyebrow card layout projected in UV space
    m,a=mh.pack(mh.A+'/proxies/eyebrows_'+R['brow']+'.pack'); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3)
    v2t=np.zeros(len(P),int); v2t[tri.reshape(-1)]=triT.reshape(-1)
    bu=(B.VT[v2t[r]]*w[:,:,None]).sum(1); fv=a['faceVerts'].reshape(-1,4); fu=a['faceUVs'].reshape(-1,4); uvp=a['uvs'].reshape(-1,2)
    e,ec=tex.bake(np.concatenate([bu[fv[:,i]] for i in ix]),np.concatenate([uvp[fu[:,i]] for i in ix]),RES)
    bt=np.asarray(Image.open(SK+'eyebrows_'+R['brow']+'.png').convert('RGBA'),np.float32)/255
    al=ndi.map_coordinates(bt[...,3],[(1-e[...,1])*(bt.shape[0]-1),e[...,0]*(bt.shape[1]-1)],order=1)*ec
    al=np.clip(ndi.gaussian_filter(al,.6)*1.25,0,1)*.93; c=c*(1-al[...,None])+np.array(R['browc'])*al[...,None]
    if FEM: # kohl line and lip tone
        pass
    # pores, creases, muscle striations
    pr=tex.noise(RES,3.2,11,2)-.5; pr2=tex.noise(RES,7,12,3)-.5
    h=(hp*.0011*(~face*.6+.9)+pr*.00020*(face*1.1+.6)+pr2*.00018); h+=al*.0004
    nrm=tex.height_normal(h.astype(np.float32),mpt,1.0)
    oil=face*np.clip(Nm[...,2]*.6+Nm[...,1]*.4,0,1); rough=.62-.13*oil+(pr2)*.22+dirt*.25-.05*blot
    orm=np.stack([np.clip(1-np.maximum(0,-hp)*3,.6,1),np.clip(rough,.32,.9),np.zeros_like(rough)],-1)
    tex.save(tex.srgb(c),TMP+'/skin_c.webp',84); tex.save(nrm,TMP+'/skin_n.webp',72); tex.save(orm,TMP+'/skin_o.webp',62)
    log('skin painted')
    # armour ------------------------------------------------
    met=np.array(R['metal']);m2=np.array(R['metal2']);lea=np.array(R['leather'])
    h=np.zeros((RES,RES),np.float32); gold=np.zeros_like(h); metalmask=np.ones_like(h); 
    legs=np.isin(dm,[BI[x] for x in('foot_L','foot_R')]); hips=(Pm[...,1]<yw+.0)&np.isin(dm,[BI[x] for x in('hips','thigh_L','thigh_R')])
    metalmask[legs]=0
    torso=np.isin(dm,[BI[x] for x in('hips','spine','chest','neck')])
    ang=np.arctan2(Pm[...,0],Pm[...,2]-JH['spine'][2]); y=Pm[...,1]
    # emblem on breastplate front
    em=tex.emblem(R['emblem']); sz=.23 if not FEM else .17; cy=ych+(.075 if not FEM else -.02)
    if R['cuirass']=='muscle': cy=ych+.10; sz=.17
    ex=np.clip((Pm[...,0]/sz+.5),0,1)*511; ey=np.clip(((cy-Pm[...,1])/sz+.5),0,1)*511
    E_=ndi.map_coordinates(em,[ey,ex],order=1)*torso*(Nm[...,2]>.15); h+=E_*.0032; gold=np.maximum(gold,E_>.25)
    if R['cuirass']=='scale':
        q=y/.022; row=np.floor(q); u=(ang*JH['chest'][1]*.0+ang*.155)/.024+(row%2)*.5; fx=(u%1)-.5; fy=q%1
        sc=np.sqrt(fx**2+(fy-.55)**2*.6); sch=np.clip(.52-sc,0,1)*np.clip(1.15-fy*.55,0,1); h+=torso*sch*.0065*(1-np.clip(E_*2,0,1)); 
        shade=np.clip(.55+sch*1.3,0,1.1)
    else: shade=np.ones_like(h)
    # meander + bead bands: arms, shins, waist, collar
    def band(coord,arc,lo,hi):
        """Greek key in a band"""
        t=(coord-lo)/(hi-lo); ins=(t>0)&(t<1); g=np.zeros_like(h); u=(arc/(hi-lo))%1.0
        key=((t>.2)&(t<.3))|((t>.7)&(t<.8)&(u<.8))|((u>.72)&(u<.82)&(t>.2)&(t<.8))|((u>.02)&(u<.12)&(t>.42)&(t<.8))|((t>.42)&(t<.52)&(u<.5))|((u>.4)&(u<.5)&(t>.42)&(t<.62))
        rail=((t<.09)|(t>.91)); g[ins&(key|rail)]=1; return g
    yhem=ycr+.10
    bd=band(y,ang*.16,yw-.045,yw-.005)*torso
    for s in 'LR':
        t=seg('armF_'+s,'hand_'+s,Pm); d=(JH['hand_'+s]-JH['armF_'+s]); d/=np.linalg.norm(d); q=Pm-JH['armF_'+s]; q=q-(q@d)[...,None]*d; e1=np.cross(d,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(d,e1); a2=np.arctan2(q@e1,q@e2); fm=(dm==BI['armF_'+s])
        bd=np.maximum(bd,band(t,a2*.33,.80,.92)*fm); bd=np.maximum(bd,band(t,a2*.40,.22,.32)*fm)
        t=seg('shin_'+s,'foot_'+s,Pm); q=Pm-JH['shin_'+s]; a2=np.arctan2(q[...,0],q[...,2]); sm=(dm==BI['shin_'+s]); bd=np.maximum(bd,band(t,a2*.13,.12,.18)*sm); bd=np.maximum(bd,band(t,a2*.10,.80,.86)*sm)
        # raised spine of the greave + scrolls
        h+=sm*np.exp(-(a2/.10)**2)*.0025*(t<.8)*(t>.18); sw=np.sin(t*34+np.sin(t*17)*1.5)*.5; bd=np.maximum(bd,sm*(abs(abs(a2)-.45-sw*.16)<.035)*(t>.22)*(t<.76))
    bd=ndi.gaussian_filter(bd.astype(np.float32),.8); h+=bd*.0013; gold=np.maximum(gold,(bd>.45)*.9)
    # hammering, scratches, dents, corrosion
    ham=tex.fbm(Pm,42,40,2); h+=(ham-.5)*.0012*metalmask*(1.7 if R['cuirass']=='plate' else .8); scr=np.zeros_like(h)
    rs=np.random.default_rng(4)
    from PIL import ImageDraw
    si=Image.new('L',(RES,RES),0); sd=ImageDraw.Draw(si)
    for _ in range(900):
        x0,y0=rs.random(2)*RES; an=rs.normal(.8,.7); l=rs.exponential(26)+6; sd.line([(x0,y0),(x0+math.cos(an)*l,y0+math.sin(an)*l)],fill=int(rs.integers(70,255)),width=1)
    scr=np.asarray(si,np.float32)/255; h-=scr*.0004
    grime=np.clip(tex.fbm(Pm,11,50)*1.5-.45,0,1); cav=np.clip(ndi.gaussian_filter(h,5)-h,0,.002)/.002
    col=met*(1-gold[...,None])+m2*gold[...,None]; col=col*shade[...,None]*(.86+.28*tex.fbm(Pm,30,55)[...,None])
    pat=np.clip(grime*.55+cav*1.0,0,1)[...,None]; pcol=np.array([.10,.07,.05]) if NAME!='neptune' else np.array([.05,.16,.14]); 
    # edge wear: convex ridges and rims rub through to bare bright metal, hollows keep their tarnish
    curv=np.clip(ndi.gaussian_filter(h,1.2)-ndi.gaussian_filter(h,7),0,None); curv/=np.percentile(curv,99)+1e-9; geo=np.zeros_like(h)
    lapv=np.einsum('ij,ij->i',P-lap(P,6),vn); g3,_=tex.bake(uv3,lapv[vi][...,None],RES); geo=np.clip(ndi.gaussian_filter(g3[...,0],3)/.004,0,1)
    chipn=tex.fbm(Pm,95,71,3); wearm=np.clip((np.clip(curv,0,1)*.9+geo*1.1+scr*.5)*1.25-(1.05-chipn*1.25),0,1)*metalmask; bare=np.clip(met*.55+np.array([.62,.60,.56]),0,1)
    col=col*(1-wearm[...,None]*.75)+bare*wearm[...,None]*.75; pat_k=1-wearm*.9
    pat=pat*pat_k[...,None]
    ism=metalmask[...,None]; col=col*(1-pat*.72)+pcol*pat*.72
    grain=tex.noise(RES,9,61,4); lc=lea*(.6+.8*grain[...,None])*(1-cav[...,None]*.6)
    h+=(1-metalmask)*(tex.noise(RES,6,62,3)-.5)*.0011
    col=col*ism+lc*(1-ism); rough=(.29+.32*pat[...,0]+scr*.12+(ham-.5)*.16-wearm*.12)*metalmask+(1-metalmask)*(.62+.2*grain); mt=metalmask*(1-pat[...,0]*.35)
    if R['cuirass']=='plate': rough+=.10
    tex.save(tex.srgb(col),TMP+'/arm_c.webp',78); tex.save(tex.height_normal(h.astype(np.float32),mpt,1.0),TMP+'/arm_n.webp',74); tex.save(np.stack([1-cav*.6,np.clip(rough,.16,1),mt],-1),TMP+'/arm_o.webp',62)
    log('armour painted')
if not SKIPTEX or not os.path.exists(TMP+'/arm_o.webp'): paint()
MAT['skin']=material('skin',imgs=dict(c=TMP+'/skin_c.webp',n=TMP+'/skin_n.webp',o=TMP+'/skin_o.webp'))
MAT['armour']=material('armour',imgs=dict(c=TMP+'/arm_c.webp',n=TMP+'/arm_n.webp',o=TMP+'/arm_o.webp'),ds=True)
MAT['trim']=material('trim',R['metal2'],1,.28); MAT['steel']=material('steel',R['metal'],1,.33); MAT['leather']=material('leather',tuple(x*.55 for x in R['leather']),0,.62)
MAT['wood']=material('wood',(.16,.085,.04),0,.6); MAT['linen']=material('linen',(.62,.56,.46),0,.92,ds=True); MAT['blade']=material('blade',(.80,.82,.85),1,.19); MAT['glow']=material('glow',(.02,.02,.02),0,.5,emit=R['glow'])
def strand_tex(col,fn,n=512,seed=1,dens=150,wav=6):
    """tileless hair-card texture: strands with alpha"""
    rs=np.random.default_rng(seed); a=np.zeros((n,n),np.float32); l=np.zeros((n,n),np.float32); ys=np.arange(n)
    for i in range(dens):
        x0=rs.uniform(.06,.94)*n; amp=rs.uniform(0,wav); ph=rs.uniform(0,6.28); L=rs.uniform(.55,1.0)*n; w=rs.uniform(1.0,2.6); br=rs.uniform(.45,1.25)
        sq=1-.45*(ys/n)**2; xs=n/2+(x0-n/2)*sq+np.sin(ys/n*rs.uniform(3,8)+ph)*amp*(ys/n)
        for dx in range(-3,4):
            q=np.clip(w*(1-ys/L*.8)-abs(dx),0,1)*(ys<L); xi=np.clip((xs+dx).astype(int),0,n-1); m=q>a[ys,xi]*.9; a[ys[m],xi[m]]=np.maximum(a[ys[m],xi[m]],q[m]); l[ys[m],xi[m]]=br*(1-.35*abs(dx)/3)
    root=np.clip(1.15-ys/n*.35,0,2)[:,None]; c=np.clip(np.array(col)*(l*root)[...,None]+np.array(col)*.25,0,1)
    out=np.concatenate([tex.srgb(c),np.clip(a*1.3,0,1)[...,None]],-1); Image.fromarray((np.clip(out,0,1)*255).astype('u1'),'RGBA').save(fn,quality=88,method=4)
# ---------- armature ----------
arm=bpy.data.armatures.new('rig'); rig=bpy.data.objects.new('rig',arm); scn.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
kids={b[0]:[x[0] for x in BONES if x[1]==b[0]] for b in BONES}
for n,p,_,_ in BONES:
    e=arm.edit_bones.new(n); h=JH[n]; ks=kids[n]
    if n=='hips': t=JH['spine']
    elif n=='chest': t=JH['neck']
    elif n=='head': t=h+np.array([0,.2,.02])
    elif n.startswith('hand'): t=GRIP[n[-1]][0]
    elif n.startswith('foot'): t=np.array([h[0]*1.06,.02,h[2]+.17])
    else: t=JH[ks[0]]
    e.head=Vector(b3(h)); e.tail=Vector(b3(t)); e.roll=0
    if p: e.parent=arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
# ---------- shells cut from the body ----------
def body_bm(facemask,Pv=None):
    Pv=P if Pv is None else Pv
    bm=bmesh.new(); dl=bm.verts.layers.deform.new('d'); uvl=bm.loops.layers.uv.new('UVMap'); vs={}
    for fi in np.nonzero(facemask)[0]:
        q=[]
        for v in tri[fi]:
            if v not in vs:
                x=bm.verts.new(b3(Pv[v])); vs[v]=x
                for i in np.nonzero(W17[v]>.01)[0]: x[dl][int(i)]=float(W17[v,i])
            q.append(vs[v])
        try: fc=bm.faces.new(q)
        except ValueError: continue
        for l,t in zip(fc.loops,triT[fi]): l[uvl].uv=B.VT[t]
    return bm
def fmask(vm): return vm[tri].all(1)
def shell(name,vm,planes=(),off=.012,thick=.004,smooth=3,mat='armour',bead=.0045,Pv=None,gapfix=True,rigid=None,flare=None,beadmat='trim',keepbig=True,bsm=6):
    bm=body_bm(vm[tri].any(1),Pv)
    for co,no in planes:
        bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=Vector(b3(co)),plane_no=Vector(b3(no)),clear_outer=True)
    if keepbig and bm.faces:
        seen=set();best=[]
        for f0 in bm.faces:
            if f0 in seen: continue
            st=[f0];comp=[];seen.add(f0)
            while st:
                x=st.pop();comp.append(x)
                for ed in x.edges:
                    for y in ed.link_faces:
                        if y not in seen: seen.add(y);st.append(y)
            if len(comp)>len(best): best=comp
        bs=set(best); bmesh.ops.delete(bm,geom=[x for x in bm.faces if x not in bs],context='FACES')
    if not bm.faces: bm.free(); log('EMPTY SHELL',name); return
    bm.normal_update()
    N=[v.normal.copy() for v in bm.verts]
    # relax interior, keep silhouettes
    for it in range(smooth):
        bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if not v.is_boundary],factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    for it in range(bsm):
        new={}
        for v in bm.verts:
            if v.is_boundary:
                nb=[e.other_vert(v).co for e in v.link_edges if e.is_boundary]
                if len(nb)==2: new[v]=v.co.lerp((nb[0]+nb[1])/2,.5)
        for v,c in new.items(): v.co=c
    bm.normal_update()
    tree=cKDTree(P[bodyV])
    for v in bm.verts:
        p=y3(np.array(v.co)); d=off(p) if callable(off) else off
        # keep clear of the skin below after smoothing
        n=np.array(v.normal); v.co=v.co+Vector(n*d)
        p=y3(np.array(v.co)); _,i=tree.query(p); q=bodyV[i]; gap=(p-P[q])@vn[q]
        if gapfix and gap<d*.75: v.co=v.co+Vector(b3(vn[q]*(d*.75-gap)))
        if flare is not None: v.co=Vector(b3(flare(y3(np.array(v.co)))))
    dl=bm.verts.layers.deform.verify()
    if rigid:
        for v in bm.verts:
            v[dl].clear()
            for n,x in rigid.items(): v[dl][BI[n]]=x
    # bead along open edges
    beads=[]
    if bead:
        bed=[e for e in bm.edges if e.is_boundary]; adj={}
        for e in bed:
            for v in e.verts: adj.setdefault(v,[]).append(e)
        done=set()
        for e in bed:
            if e in done: continue
            path=[e.verts[0],e.verts[1]];done.add(e);cur=e.verts[1]
            while True:
                nx=[x for x in adj[cur] if x not in done]
                if not nx: break
                done.add(nx[0]);cur=nx[0].other_vert(cur);path.append(cur)
            closed=path[0]==path[-1]; 
            if closed: path=path[:-1]
            if len(path)>3: beads.append(([np.array(v.co) for v in path],[dict(v[dl].items()) for v in path],closed))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(MAT[mat]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); scn.collection.objects.link(o)
    for n in BN: o.vertex_groups.new(name=n)
    m=o.modifiers.new('s','SOLIDIFY'); m.thickness=thick; m.offset=-1; m.use_rim=True
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me2=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg); o.modifiers.clear(); o.data=me2; me2.name=name; ALL.append(o)
    for pts,ws,closed in beads: tube(name+'_rim',[y3(p) for p in pts],bead,beadmat,closed=closed,Wl=ws)
    return o
def tube(name,pts,r,mat,closed=False,seg_=6,Wl=None,bone=None,caps=True):
    pts=np.array(pts); n=len(pts); V_=[];F_=[];Ws=[]
    if closed:
        for _ in range(2): pts=(np.roll(pts,1,0)+2*pts+np.roll(pts,-1,0))/4
    up=np.array([0,1,.01])
    for i in range(n):
        t=(pts[(i+1)%n]-pts[i-1]) if closed else (pts[min(i+1,n-1)]-pts[max(i-1,0)]); t=t/max(np.linalg.norm(t),1e-9)
        a=np.cross(t,up); 
        if np.linalg.norm(a)<.1: a=np.cross(t,[1,0,0])
        a/=np.linalg.norm(a); b=np.cross(t,a); rr=r[i] if hasattr(r,'__len__') else r
        for s in range(seg_): g=2*math.pi*s/seg_; V_.append(pts[i]+(a*math.cos(g)+b*math.sin(g))*rr)
        if Wl: 
            w=np.zeros(17); 
            for j,x in Wl[i].items(): w[j]=x
            Ws+= [w]*seg_
    m=n if closed else n-1
    for i in range(m):
        for s in range(seg_): a0=i*seg_+s;b0=i*seg_+(s+1)%seg_;c0=((i+1)%n)*seg_+(s+1)%seg_;d0=((i+1)%n)*seg_+s; F_.append([a0,b0,c0,d0])
    if not closed and caps: F_.append(list(range(seg_))[::-1]); F_.append([ (n-1)*seg_+s for s in range(seg_)])
    W_=np.array(Ws) if Wl else np.eye(17)[[BI[bone]]*len(V_)]
    return mesh(name,np.array(V_),F_,MAT[mat],W=W_)
UPV=np.array([0,1,0.]); FW=np.array([0,0,1.])
def armdir(s,a,b): d=JH[b+s]-JH[a+s]; return d/np.linalg.norm(d)
cov_del=np.zeros(len(P),bool)   # body verts hidden under solid kit
# linen undergarment first
vm=(P[:,1]<yw-.02)&(P[:,1]>ycr-.12)&np.isin(dom,[BI[x] for x in('hips','spine','thigh_L','thigh_R')])
def lp(s): # leg opening, angled
    return [(JH['thigh_'+s]+np.array([0,-.085,0]),-1)]
hipn=np.array([0,-1,0])
shell('undergarment',vm,[((0,yw-.04,0),(0,1,0)),((0,ycr-.055,0),(0,-1,0))],off=.006,thick=.002,smooth=4,mat='linen',bead=0,bsm=3)
cov_del|=(P[:,1]<yw-.05)&(P[:,1]>ycr-.03)&np.isin(dom,[BI['hips'],BI['thigh_L'],BI['thigh_R']])
# cuirass
isT=np.isin(dom,[BI[x] for x in('hips','spine','chest','neck','armU_L','armU_R')])&np.isin(np.arange(len(P)),bodyV)
kind=R['cuirass']; neckc=JH['neck']
shx=JH['armU_L'][0]
sd=armdir('L','armU_','armF_')
low=yw-(.035 if kind!='light' else .0)
pl=[((0,low,0),(0,-1,0)),((neckc[0],yn+.012,neckc[2]),(0,.93,.42 if not FEM else .5))]
inset=.012 if not FEM else .02
for sg in(1,-1): pl.append(((sg*(shx-inset),JH['armU_L'][1],JH['armU_L'][2]),(sg*.93,.28 if not FEM else .2,0)))
sm=dict(muscle=2,scale=5,plate=8,light=4)[kind]+(9 if FEM else 0)
offc=dict(muscle=.015,scale=.014,plate=.019,light=.011)[kind]
def fl(p):
    t=max(0,(yw+.02-p[1])/.06); r=np.array([p[0],0,p[2]-JH['spine'][2]]); return p+r*.10*t*t
if True:
    shell('cuirass',isT,pl,mat='leather' if NAME=='vulcan' else 'armour',off=offc,thick=.005,smooth=sm,flare=fl,bsm=12,Pv=None if FEM else Pcui)
    cov_del|=isT&(P[:,1]>low+.03)&(P[:,1]<yn-.055)&(abs(P[:,0])<shx-.055)
else: # smith: leather apron over a bare chest, heavy harness plate
    shell('apron',isT|np.isin(dom,[BI['hips']]),[((0,low-.03,0),(0,-1,0)),((0,ych+.13,0),(0,1,.0)),((0,0,JH['spine'][2]+.00),(0,0,-1))],off=.016,thick=.006,smooth=8,mat='leather',bsm=10)
    shell('harness',isT,[((0,ych+.02,0),(0,-1,0)),((0,ych+.165,0),(0,1,.25)),((0,0,JH['chest'][2]+.07),(0,0,-1)),((shx-.06,0,0),(1,0,0)),((-shx+.06,0,0),(-1,0,0))],off=.028,thick=.007,smooth=8,bsm=12)
# belt with buckle
def ring(y,off=.02,n=48,ycoord=None):
    """closed loop round the torso at height y"""
    q=P[isT|np.isin(dom,[BI['hips']])]; q=q[abs(q[:,1]-y)<.02]; c=np.array([0,y,q[:,2].mean()]); a=np.arctan2(q[:,0],q[:,2]-c[2]); r=np.hypot(q[:,0],q[:,2]-c[2]); L=[]
    for i in range(n):
        g=2*math.pi*i/n-math.pi; d=abs((a-g+math.pi)%(2*math.pi)-math.pi); L.append(r[d<.2].max() if (d<.2).any() else np.nan)
    L=np.array(L); L[np.isnan(L)]=np.nanmean(L)
    for _ in range(4): L=(np.roll(L,1)+2*L+np.roll(L,-1))/4
    return [np.array([math.sin(2*math.pi*i/n-math.pi)*(L[i]+off),y,c[2]+math.cos(2*math.pi*i/n-math.pi)*(L[i]+off)]) for i in range(n)]
def band_strip(name,loop,h,mat,bone,thick=.006):
    n=len(loop); V_=[];F_=[]
    L=np.array(loop); c=L.mean(0)
    prof=[(-.5,0),(-.42,1),(.42,1),(.5,0),(.5,-1),(-.5,-1)]
    for p in L:
        o=p-c; o[1]=0; o/=np.linalg.norm(o)
        for a,b_ in prof: V_.append(p+UPV*h*a+o*thick*b_)
    m=len(prof)
    for i in range(n):
        for s in range(m): F_.append([i*m+s,((i+1)%n)*m+s,((i+1)%n)*m+(s+1)%m,i*m+(s+1)%m])
    w=np.zeros(17); 
    for b_,x in bone.items(): w[BI[b_]]=x
    return mesh(name,np.array(V_),F_,MAT[mat],W=np.tile(w,(len(V_),1)))
bl=ring(yw-.045,.030); band_strip('belt',bl,.05,'leather',{'hips':.7,'spine':.3}); band_strip('belt_t',ring(yw-.022,.034),.010,'trim',{'hips':.7,'spine':.3}); band_strip('belt_b',ring(yw-.068,.034),.010,'trim',{'hips':.7,'spine':.3})
front=max(bl,key=lambda p:p[2]); BFR=float(front[2])
def lathe(name,prof,mat,M=np.eye(4),seg_=24,bone=None,uv=False,sq=(1,1)):
    """prof: [(radius, height)] revolved about local Y; M local->world"""
    V_=[];F_=[]
    for r,y in prof:
        for s in range(seg_): g=2*math.pi*s/seg_; V_.append([r*math.cos(g)*sq[0],y,r*math.sin(g)*sq[1]])
    for i in range(len(prof)-1):
        for s in range(seg_): F_.append([i*seg_+s,(i+1)*seg_+s,(i+1)*seg_+(s+1)%seg_,i*seg_+(s+1)%seg_])
    if prof[0][0]>1e-4: F_.append(list(range(seg_)))
    if prof[-1][0]>1e-4: F_.append([(len(prof)-1)*seg_+s for s in range(seg_)][::-1])
    V_=(np.c_[np.array(V_),np.ones(len(V_))]@np.asarray(M).T)[:,:3]
    return mesh(name,V_,F_,MAT[mat],W=np.eye(17)[[BI[bone]]*len(V_)] if bone else None)
def frame(o,x=None,y=None,z=None):
    """matrix from two given axes"""
    o=np.asarray(o,float); ax={}
    for n,v in(('x',x),('y',y),('z',z)):
        if v is not None: v=np.asarray(v,float); ax[n]=v/np.linalg.norm(v)
    if 'y' in ax and 'z' in ax: X=np.cross(ax['y'],ax['z']); X/=np.linalg.norm(X); Z=np.cross(X,ax['y']); Y=ax['y']
    elif 'y' in ax and 'x' in ax: Y=ax['y']; Z=np.cross(ax['x'],Y); Z/=np.linalg.norm(Z); X=np.cross(Y,Z)
    M=np.eye(4); M[:3,0]=X;M[:3,1]=Y;M[:3,2]=Z;M[:3,3]=o; return M
lathe('buckle',[(0,.016),(.018,.014),(.034,.008),(.040,0),(.040,-.006),(0,-.006)],'trim',frame(front+[0,0,.004],y=FW,x=[1,0,0]),bone='hips')
# limbs
for s in 'LR':
    sg=1 if s=='L' else -1
    d=armdir('_'+s,'armU','armF'); a0=JH['armU_'+s]; L=np.linalg.norm(JH['armF_'+s]-a0)
    um=np.isin(dom,[BI['armU_'+s],BI['chest']])&(P[:,0]*sg>0)&np.isin(np.arange(len(P)),bodyV)
    np_=R['paul']; 
    outw=np.array([sg*.45,.9,0]); 
    for i in range(np_):
        t0=-.17+i*.115; t1=t0+.19; up=outw-d*(outw@d); up/=np.linalg.norm(up)
        rr=.032-.004*i
        shell(f'pauldron{i}_{s}',um&(vn@up>-.75),[(a0+d*L*t0,-d),(a0+d*L*t1,d),(a0-up*.012,-up)],off=rr,thick=.004,smooth=5,rigid={'armU_'+s:1} if i>0 else {'armU_'+s:.72,'chest':.28},bsm=8,bead=.0038)
    fd=armdir('_'+s,'armF','hand'); f0=JH['armF_'+s]; fl_=np.linalg.norm(JH['hand_'+s]-f0); fm=np.isin(dom,[BI['armF_'+s],BI['hand_'+s]])&np.isin(np.arange(len(P)),bodyV)
    shell('bracer_'+s,fm,[(f0+fd*fl_*.20,-fd),(f0+fd*fl_*.94,fd)],off=.009,thick=.003,smooth=5,bsm=8)
    tt=(P-f0)@fd/fl_; cov_del|=fm&(tt>.27)&(tt<.86)
    sd_=armdir('_'+s,'shin','foot'); s0=JH['shin_'+s]; sl=np.linalg.norm(JH['foot_'+s]-s0); smk=np.isin(dom,[BI['shin_'+s],BI['foot_'+s],BI['thigh_'+s]])&np.isin(np.arange(len(P)),bodyV)
    # greave: full front, open calf
    shell('greave_'+s,smk,[(s0+sd_*sl*.02,-sd_+FW*.0),(s0+sd_*sl*.90,sd_),(s0+[0,0,-.028],-FW)],off=.011,thick=.004,smooth=4,bsm=12)
    knee=s0+FW*.062+UPV*.012
    lathe('knee_'+s,[(0,.022),(.022,.018),(.040,.004),(.047,-.012),(.040,-.016)],'steel',frame(knee,y=FW*.97+UPV*.12,x=[1,0,0]),bone='shin_'+s)
    # closed military boots lofted round the foot
    q=P[np.isin(np.arange(len(P)),bodyV)&(P[:,0]*sg>0)&(P[:,1]<JH['foot_'+s][1]+.10)&np.isin(dom,[BI['foot_'+s],BI['shin_'+s]])]; fh=JH['foot_'+s]
    z0,z1=q[:,2].min()-.010,q[:,2].max()+.012; V_=[];F_=[];nr=20;ns_=16; Vs=[]
    for i in range(ns_):
        t=i/(ns_-1); z=z0+(z1-z0)*t; c=q[abs(q[:,2]-np.clip(z,z0+.02,z1-.022))<.016]; c=c[c[:,1]<fh[1]+.01] if len(c[c[:,1]<fh[1]+.01])>4 else c
        x0,x1=c[:,0].min(),c[:,0].max(); top=min(c[:,1].max(),fh[1]+.02); e_=math.sqrt(max(0.03,1-abs(2*t-1)**(5 if t<.5 else 4))); cx=(x0+x1)/2; hw=((x1-x0)/2+.010)*(.35+.65*e_); ht=(top+.012)*(.55+.45*e_)
        Vs.append((cx,hw,ht,z))
    Vs=np.array(Vs); 
    for _ in range(2): Vs[1:-1]=(Vs[:-2]+2*Vs[1:-1]+Vs[2:])/4
    for cx,hw,ht,z in Vs:
        for k_ in range(nr):
            g=2*math.pi*k_/nr; cg,sg_=math.cos(g),math.sin(g); x=cx+hw*np.sign(cg)*abs(cg)**.8; y=(ht*abs(sg_)**.75 if sg_>0 else 0)
            y=max(.0,y) if sg_>0 else 0.; x=x if sg_>0 else cx+(x-cx)*1.0; V_.append([x,y+.004 if sg_>.0 else .0,z])
    for i in range(ns_-1):
        for k_ in range(nr): F_.append([i*nr+k_,(i+1)*nr+k_,(i+1)*nr+(k_+1)%nr,i*nr+(k_+1)%nr])
    F_+=[list(range(nr)),[(ns_-1)*nr+k_ for k_ in range(nr)][::-1]]
    mesh('boot',np.array(V_),F_,MAT['leather'],W=np.eye(17)[[BI['foot_'+s]]*len(V_)])
    # shaft, sole and laces
    ank=q[abs(q[:,1]-fh[1]-.045)<.02]; ac_=np.array([ank[:,0].mean(),0,ank[:,2].mean()]); ra=(np.ptp(ank[:,0])/2+.017,np.ptp(ank[:,2])/2+.018)
    wsh=np.zeros(17); prof=[(1.12,-.035),(1.04,.0),(1.0,.05),(1.10,.105)]; V_=[];F_=[];Wb=[]
    for r_,y_ in prof:
        for k_ in range(20): g=2*math.pi*k_/20; V_.append(ac_+[math.cos(g)*ra[0]*r_,fh[1]+y_,math.sin(g)*ra[1]*r_]); w_=np.zeros(17); u_=np.clip((y_+.035)/.09,0,1); w_[BI['foot_'+s]]=1-u_; w_[BI['shin_'+s]]=u_; Wb.append(w_)
    for i in range(3):
        for k_ in range(20): F_.append([i*20+k_,(i+1)*20+k_,(i+1)*20+(k_+1)%20,i*20+(k_+1)%20])
    mesh('boot',np.array(V_),F_,MAT['leather'],W=np.array(Wb))
    tube('sole',[np.array([Vs[i,0]+Vs[i,1]*1.03,.010,Vs[i,3]]) for i in range(ns_)]+[np.array([Vs[i,0]-Vs[i,1]*1.03,.010,Vs[i,3]]) for i in range(ns_)][::-1],.0095,'wood',closed=True,bone='foot_'+s)
    for i in(6,8,10,12):
        cx,hw,ht,z=Vs[i]; tube('lace',[np.array([cx+hw*1.05*math.cos(g),(ht+.006)*math.sin(g)**.75+.006,z+.008*math.cos(g*2)]) for g in np.linspace(.12,math.pi-.12,12)],.0048,'trim' if i in(6,12) else 'wood',bone='foot_'+s)
    cov_del|=np.isin(dom,[BI['foot_'+s]])&(P[:,1]<JH['foot_'+s][1]+.045); 
    q=P[(dom==BI['foot_'+s])]; 
    ftop=JH['foot_'+s]; 
# ---------- head pieces: radial shrink-wrap helmet ----------
hv=P[np.isin(np.arange(len(P)),bodyV)&(P[:,1]>yn+.02)&(np.abs(P[:,0])<.14)]
def headr(th,ph,cone=.965):
    d=np.array([math.sin(th)*math.cos(ph),math.sin(ph),math.cos(th)*math.cos(ph)]); q=hv-hc; r=np.linalg.norm(q,axis=1); c=(q@d)/r; m=c>cone
    return r[m].max() if m.any() else .1
print('headr',[round(headr(0,a),3) for a in(0,.4,.8,1.1,1.3,1.5,1.57)],'hc',hc,'top',hv[:,1].max(),HT)
def helmet(kind):
    nT,nP=72,40; off=.021; R_=np.zeros((nP,nT))
    phs=np.linspace(-1.12,math.pi/2-.02,nP); ths=np.linspace(-math.pi,math.pi,nT,endpoint=False)
    for i,p in enumerate(phs):
        for j,t in enumerate(ths): R_[i,j]=min(headr(t,p),.17)
    R_=ndi.gaussian_filter(R_,(2.2,2.5),mode=('nearest','wrap'))
    face_r=lambda t,p:1
    V_=np.zeros((nP,nT,3)); D=np.zeros((nP,nT,3))
    for i,p in enumerate(phs):
        for j,t in enumerate(ths): D[i,j]=[math.sin(t)*math.cos(p),math.sin(p),math.cos(t)*math.cos(p)]
    V_=hc+D*(R_+off)[...,None]
    keep=np.ones((nP,nT),bool); x=V_[...,0]; y=V_[...,1]-eyeY; z=V_[...,2]-hc[2]; fr=np.abs(np.arctan2(x,z))
    if kind=='corinthian':
        eye=(((np.abs(x)-.040)/.031)**2+((y-.004)/.021)**2<1)&(z>0); slit=(np.abs(x)<.016+.10*np.clip(-(y+.025),0,1))&(y<-.022)&(z>0); keep&=~(eye|slit); keep&=y>-.135-.02*(fr<1.2)
    elif kind=='attic':
        op=(fr<.92-.35*np.clip(-y/.09,0,1))&(y<.047); keep&=~op; keep&=(y>-.125)|((fr>2.2)&(y>-.14))
    else: # petasos cap
        keep&=y>.052
    # smooth stair-steps by projecting boundary cells: build quads
    idx=-np.ones((nP,nT),int); vl=[]; F_=[]
    for i in range(nP-1):
        for j in range(nT):
            q=[(i,j),(i,(j+1)%nT),(i+1,(j+1)%nT),(i+1,j)]
            if all(keep[a] for a in q):
                f=[]
                for a in q:
                    if idx[a]<0: idx[a]=len(vl);vl.append(V_[a])
                    f.append(idx[a])
                F_.append(f)
    top=len(vl);vl.append(hc+[0,R_[-1].mean()+off,0]); 
    for j in range(nT): F_.append([idx[nP-1,j],idx[nP-1,(j+1)%nT],top])
    vl=np.array(vl); 
    # boundary relaxation
    import collections
    ec=collections.Counter(); 
    for f in F_:
        for a,b_ in zip(f,f[1:]+f[:1]): ec[tuple(sorted((a,b_)))]+=1
    bed=[e for e,c in ec.items() if c==1]; adj=collections.defaultdict(list)
    for a,b_ in bed: adj[a].append(b_);adj[b_].append(a)
    for _ in range(5):
        nv=vl.copy()
        for a,n in adj.items():
            if len(n)==2: nv[a]=vl[a]*.4+(vl[n[0]]+vl[n[1]])*.3
        vl=nv
    if kind=='petasos': # broad brim
        pass
    inner=vl-(vl-hc)/np.linalg.norm(vl-hc,axis=1,keepdims=True)*.006; n=len(vl)
    F2=F_+[[n+i for i in f[::-1]] for f in F_]
    for a,b_ in bed: F2.append([a,b_,n+b_,n+a])
    # uv onto a quiet bronze patch of the armour atlas (torso back)
    allv=np.concatenate([vl,inner]); o=mesh('helmet',allv,F2,MAT['steel'],W=np.eye(17)[[BI['head']]*len(allv)])
    bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    done=set()
    for a in list(adj):
        if a in done: continue
        path=[a];done.add(a);cur=a
        while True:
            nx=[b_ for b_ in adj[cur] if b_ not in done]
            if not nx: break
            cur=nx[0];done.add(cur);path.append(cur)
        if len(path)>5: tube('helm_rim',vl[path],.0048,'trim',closed=True,bone='head')
    return R_,phs,ths,off
def crest(col,h=.085,w=.030,kind='mohawk'):
    fn=TMP+'/crest.webp'; strand_tex(col,fn,seed=3,dens=190,wav=3); MAT['crest']=material('crest',imgs=dict(c=fn),alpha='mask',ds=True,rough=.75)
    base=[];n=30
    for i in range(n):
        t=i/(n-1); a=.62+t*2.65; base.append((a,))  # angle from front over the crown to the nape
    V_=[];F_=[];U_=[]
    def surf(a):
        d=np.array([0,math.sin(a),math.cos(a)]); th=0 if math.cos(a)>0 else math.pi; ph=math.asin(np.clip(math.sin(a),-1,1)); return hc+d*(min(headr(th,ph,.95),.17)+.024),d
    pts=[surf(b_[0]) for b_ in base]
    for lay in(-1,-.33,.33,1):
        for i in range(n-1):
            (p,d),(q,e)=pts[i],pts[i+1]; k=len(V_); X=np.array([1,0,0]); hh=h*(1+.25*math.sin(i/n*3.1)); lean=lay*.016
            V_+=[p+X*lay*w*.45,q+X*lay*w*.45,q+e*hh+X*(lay*w*.45+lean)-[0,0,.012],p+d*hh+X*(lay*w*.45+lean)-[0,0,.012]]; u0=(i*.11)%.85;F_.append([k,k+1,k+2,k+3]);U_.append([(u0,1),(u0+.13,1),(u0+.13,0),(u0,0)])
    for i in range(0,n*2): # cross cards for volume
        j=i/(2*n)*(n-1); a=int(j); p=pts[a][0]*(1-(j-a))+pts[min(a+1,n-1)][0]*(j-a); d=pts[a][1]; k=len(V_); X=np.array([1,0,0]); hh=h*1.02*(1+.25*math.sin(j/n*3.1))
        V_+=[p-X*w*.6,p+X*w*.6,p+d*hh+X*w*1.0-[0,0,.012],p+d*hh-X*w*1.0-[0,0,.012]];F_.append([k,k+1,k+2,k+3]);u0=(i*.17)%.7;U_.append([(u0,1),(u0+.3,1),(u0+.3,0),(u0,0)])
    mesh('crest',np.array(V_),F_,MAT['crest'],uv=U_,W=np.eye(17)[[BI['head']]*len(V_)])
    tube('crest_base',[p for p,_ in pts],.010,'trim',bone='head')
def feather(name,M,L,w,mat,bone,curve=.12):
    V_=[];F_=[];n=7
    for i in range(n):
        t=i/(n-1); ww=w*(math.sin(min(1,t*1.15)**.6*math.pi*.94)*.9+.10*(1-t)+.05); z=curve*L*t*t
        for x,h_ in((-1,-.12),(0,.10),(1,-.12)): V_.append([x*ww,L*t,z+h_*w])
        for x,h_ in((-1,-.22),(0,-.10),(1,-.22)): V_.append([x*ww,L*t,z+h_*w])
    for i in range(n-1):
        a=i*6;b_=a+6
        F_+=[[a,a+1,b_+1,b_],[a+1,a+2,b_+2,b_+1],[a+4,a+3,b_+3,b_+4],[a+5,a+4,b_+4,b_+5],[a+3,a,b_,b_+3],[a+2,a+5,b_+5,b_+2]]
    V_=(np.c_[np.array(V_),np.ones(len(V_))]@M.T)[:,:3]; return mesh(name,V_,F_,MAT[mat],W=np.eye(17)[[BI[bone]]*len(V_)])
def wing(root,out,up,fwd,sc,bone,n=8,mat='steel'):
    out=np.array(out)/np.linalg.norm(out)
    for lay in(0,1):
        for i in range(n-lay*2):
            t=i/(n-1); d=out*(math.cos(t*1.25))+np.array(up)*(math.sin(t*1.25))*(-1); 
            feather('wing',frame(np.array(root)+np.array(up)*(-t*sc*.42)+out*(sc*.10*(1-t))+np.array(fwd)*.004*lay,y=d+np.array(up)*.35,z=np.array(fwd)+out*.1),sc*(1-.45*t)*(1-.42*lay),sc*.075,mat if lay==0 else 'trim',bone)
def crown(kind):
    n=44; lp=[]
    for j in range(n):
        t=2*math.pi*j/n; p=.36-.10*math.cos(t)*0+ (.0 if kind!='laurel' else -.02); r=min(headr(t,p-.05*math.cos(t)*-1),.17)+(.022 if R['hair'] else .012); lp.append(hc+r*np.array([math.sin(t)*math.cos(p),math.sin(p)+ .10*math.cos(t)*.6,math.cos(t)*math.cos(p)]))
    lp=np.array(lp)
    for _ in range(4): lp=(np.roll(lp,1,0)+2*lp+np.roll(lp,-1,0))/4
    if kind=='laurel':
        tube('wreath',lp,.004,'trim',closed=True,bone='head')
        for j in range(n):
            t=2*math.pi*j/n; o=lp[j]-hc; o/=np.linalg.norm(o); tg=lp[(j+1)%n]-lp[j]; tg/=np.linalg.norm(tg); 
            if math.sin(t)<0: tg=-tg
            tg=-tg  # leaves sweep to the front
            for s_ in(-1,1): feather('leaf',frame(lp[j],y=tg*.9+UPV*s_*.34+o*.06,z=o),.050,.0125,'trim','head',.10)
    elif kind=='coral':
        band_strip('crown',lp,.020,'trim',{'head':1},.004)
        for j in range(0,n,2):
            t=2*math.pi*j/n; f_=.5+.5*math.cos(t); o=lp[j]-hc;o[1]=0;o/=np.linalg.norm(o); L=.04+.055*f_+.012*rng.random(); pts=[lp[j]+UPV*L*u+o*(.022*u*u) for u in np.linspace(0,1,6)]; tube('coral',pts,[.0052*(1-u*.75) for u in np.linspace(0,1,6)],'trim',bone='head')
            for u,sd2 in((.35,1),(.55,-1),(.7,1)):
                b0=lp[j]+UPV*L*u+o*(.022*u*u); tn=np.cross(o,UPV)*sd2; tube('coral',[b0+(tn*.8+UPV*.9)*L*.36*v for v in(0,.5,1)],[.0036,.0026,.0008],'trim',bone='head')
    elif kind=='iron':
        band_strip('crown',lp,.026,'steel',{'head':1},.005)
        for j in range(0,n,4):
            t=2*math.pi*j/n; f_=.5+.5*math.cos(t); o=lp[j]-hc;o[1]=0;o/=np.linalg.norm(o); L=.05+.06*f_; lathe('spike',[(.0095,0),(.007,L*.35),(.0045,L*.75),(0,L)],'steel',frame(lp[j],y=UPV+o*.16,z=o),seg_=4,bone='head')
    elif kind=='crescent':
        tube('diadem',lp,.0045,'trim',closed=True,bone='head'); fp=max(lp,key=lambda p:p[2]); pts=[];rr=[]
        for u in np.linspace(-1,1,17): a=u*2.25-math.pi/2; pts.append(fp+np.array([math.cos(a)*.030,math.sin(a)*.030+.030,.009])); rr.append(.0088*(1-abs(u)**2.2)+.0008)
        tube('moon',pts,rr,'trim',bone='head')
if R['helm']:
    helmet(R['helm'])
    if R['helm']=='corinthian': crest((.34,.012,.012),.095,.034)
    if R['helm']=='attic': crest((.10,.13,.30),.075,.028)
    if R['helm']=='petasos':
        lp=[]
        for j in range(48):
            t=2*math.pi*j/48; r=headr(t,.42)+.022; lp.append([hc+r*np.array([math.sin(t)*math.cos(.42),math.sin(.42),math.cos(t)*math.cos(.42)])])
        c_=np.array([p[0] for p in lp]); 
        for _ in range(4): c_=(np.roll(c_,1,0)+2*c_+np.roll(c_,-1,0))/4
        V_=[];F_=[]
        for j in range(48):
            o=c_[j]-hc;o[1]=0;o/=np.linalg.norm(o); t=2*math.pi*j/48; w=.052+.014*math.cos(t)
            for u,dy in((0,.004),(.5,.004),(1,-.006),(1,-.010),(.5,-.002),(0,-.004)): V_.append(c_[j]+o*w*u+UPV*dy)
        for j in range(48):
            for s_ in range(6): F_.append([j*6+s_,((j+1)%48)*6+s_,((j+1)%48)*6+(s_+1)%6,j*6+(s_+1)%6])
        mesh('brim',np.array(V_),F_,MAT['steel'],W=np.eye(17)[[BI['head']]*len(V_)])
        for sg in(1,-1): wing(hc+[sg*.105,.075,-.01],[sg*.35,.75,-.75],[0,.55,-.2],[sg,0,.15],.15,'head',7)
if R['crown']: crown(R['crown'])
if NAME=='mercury':
    for s,sg in(('L',1),('R',-1)): wing(JH['foot_'+s]+[sg*.045,.09,-.02],[sg*.35,.7,-.75],[0,.5,-.3],[sg,0,.1],.15,'shin_'+s,6)
# ---------- hair, beard, eyes ----------
def proxy_mesh(name,f,mat,extra=None,filt=None,push=0,dropuv=None):
    m,a,Pp,Wp=B.proxy(V,f); Pp=norm(Pp); Wc=Wp@C; mo={}
    for n,e in EX.items(): _,_,q,_=B.proxy(V+e,f); mo[n]=norm(q)-Pp
    fv=a['faceVerts'].reshape(-1,4); fu=a['faceUVs'].reshape(-1,4); uv=a['uvs'].reshape(-1,2)
    fv=[list(dict.fromkeys(q)) for q in fv]; uvl=[[uv[u] for u,_ in {v:(t,0) for v,t in zip(fv0,fu0)}.values()] for fv0,fu0 in zip(a['faceVerts'].reshape(-1,4),fu)]
    if push: c=Pp-hc; Pp=Pp+c/np.linalg.norm(c,axis=1,keepdims=True)*push
    if filt is not None:
        kp=filt(Pp); sel=[i for i,q in enumerate(fv) if all(kp[v] for v in q)]; fv=[fv[i] for i in sel]; uvl=[uvl[i] for i in sel]
    if dropuv:
        sel=[i for i,q in enumerate(uvl) if not all(dropuv(u) for u in q)]; fv=[fv[i] for i in sel]; uvl=[uvl[i] for i in sel]
    if max(abs(d).max() for d in mo.values())<1e-4: mo=None
    return mesh(name,Pp,fv,mat,uv=uvl,W=Wc,morph=mo)
def hairmat(n,src,col,cut=.42):
    im=np.asarray(Image.open(src).convert('RGBA'),np.float32)/255; l=im[...,:3].mean(-1); a=im[...,3]; ml=np.average(l,weights=a+1e-6); l=l/ml; l=np.clip(1+(l-1)*1.9+(l-ndi.gaussian_filter(l,6))*2.5,.05,2.2); c=np.array(col)[None,None]*(.25+.75*l[...,None]**1.2)
    out=np.concatenate([tex.srgb(np.clip(c,0,1)),a[...,None]],-1); i=Image.fromarray((out*255).astype('u1'),'RGBA'); i.thumbnail((1024,1024)); fn=TMP+f'/{n}.webp'; i.save(fn,quality=88,method=4)
    return material(n,imgs=dict(c=fn),alpha='mask',ds=True,rough=.48)
if R['hair']:
    src=SK+'hair_'+R['hair']+'.png'
    if os.path.exists(SK+'hair_'+R['hair']+'_dye.png'): 
        d=Image.open(SK+'hair_'+R['hair']+'_dye.png').convert('RGB'); a_=Image.open(src).convert('RGBA').resize(d.size).getchannel('A'); d.putalpha(a_); d.save(TMP+'/hs.png'); src=TMP+'/hs.png'
    MAT['hair']=hairmat('hair',src,R['hairc'])
    filt=None
    if R['helm']=='corinthian': filt=lambda q:(q[:,1]<eyeY-.06)
    if R['helm']=='attic': filt=lambda q:(q[:,1]<eyeY-.02)&(q[:,2]<hc[2]+.02)
    if R['helm']=='petasos': filt=lambda q:q[:,1]<eyeY+.065
    if not(R['helm']=='corinthian'): proxy_mesh('hair','hair_'+R['hair'],MAT['hair'],filt=filt)
if R['beard']:
    LB,den=R['beard']; fn=TMP+'/beard.webp'; strand_tex([min(1,x*1.0) for x in R['hairc']],fn,n=512,seed=8,dens=95,wav=26); MAT['beard']=material('beard',imgs=dict(c=fn),alpha='mask',ds=True,rough=.6)
    mouth=norm(B.joint(V,B.skel['joints'] and B.skel['bones']['jaw']['tail'])) ; mo_y=norm(V[[7141]])[0][1] if False else None
    # lips: centre from the mouth-open morph's strongest region
    lipz=P[(dom==BI['head'])&(abs(P[:,0])<.01)&(P[:,2]>hc[2]+.06)&(P[:,1]<eyeY-.055)&(P[:,1]>eyeY-.085)]
    d=np.linalg.norm(EXm['shout'],axis=1); lipY=eyeY-.071
    cand=np.nonzero((dom==BI['head'])&np.isin(np.arange(len(P)),np.unique(tri)))[0]; q=P[cand]; rel=q-np.array([0,eyeY,hc[2]])
    chin=(rel[:,1]<-.083)&(rel[:,2]>.012)&(vn[cand,2]>-.4); jaw=(rel[:,1]<-.03)&(abs(q[:,0])>.050-.0*rel[:,1])&(rel[:,2]>-.012)&(rel[:,2]<.075); must=(rel[:,1]<-.046)&(rel[:,1]>-.062)&(rel[:,2]>.06)&(abs(q[:,0])<.034); cor=(rel[:,1]<-.05)&(rel[:,1]>-.09)&(abs(q[:,0])>.030)&(abs(q[:,0])<.055)&(rel[:,2]>.05)
    low_=rel[:,1]>-.16
    okv=cand[(chin|jaw|must|cor)&low_&(np.linalg.norm(EXm['shout'][cand],axis=1)<.06)]
    ncard=int(900*den if LB>.03 else 700*den); pick=rng.choice(okv,ncard); V_=[];F_=[];U_=[];rt=[]
    for v in pick:
        p=P[v]+rng.normal(0,.0035,3); n=vn[v]; r=p-np.array([0,eyeY,hc[2]]); front=np.clip((r[2]-.03)/.06,0,1); isM=r[1]>-.064 and abs(p[0])<.036
        L=LB*(.45+.75*front)*rng.uniform(.6,1.1)*(np.clip((-r[1]-.02)/.08,.3,1)); 
        if isM: L=min(.034,LB*.6)
        dn=np.array([p[0]*(.6 if not isM else 9.0),-1.0,.10+.25*front]); dn/=np.linalg.norm(dn); w=(.013 if LB>.03 else .007)*rng.uniform(.8,1.3)
        if L<.02: w=.006
        t=np.cross(dn,n); 
        if np.linalg.norm(t)<1e-3: continue
        t/=np.linalg.norm(t); a_=rng.normal(0,.5); t=t*math.cos(a_)+n*math.sin(a_); k=len(V_); ns=5; cur=p-n*.002; dd=n*(.75 if not isM else .5)+dn*.6; dd/=np.linalg.norm(dd); u0=rng.uniform(0,.55); cl=rng.uniform(-.5,.5)
        for i in range(ns):
            f_=i/(ns-1); ww=w*(1-.55*f_); V_+= [cur-t*ww,cur+t*ww]; rt+=[v,v]
            dd=dd*(1-.42)+dn*.42; dd=dd+t*cl*.12*math.sin(f_*6); dd/=np.linalg.norm(dd); cur=cur+dd*L/(ns-1)
        for i in range(ns-1): F_.append([k+2*i,k+2*i+1,k+2*i+3,k+2*i+2]); y0=1-i/(ns-1);y1=1-(i+1)/(ns-1); U_.append([(u0,y0),(u0+.4,y0),(u0+.4,y1),(u0,y1)])
    rt=np.array(rt); mesh('beard',np.array(V_),F_,MAT['beard'],uv=U_,W=np.eye(17)[[BI['head']]*len(V_)],morph={n:EXm[n][rt] for n in EXm})
ei=Image.open(SK+f'eyes_{R["eyes"]}.png').convert('RGB'); ei.thumbnail((512,512)); ea=np.asarray(ei,np.float32); ei=Image.fromarray(np.clip(ea*np.array([.80,.78,.76]),0,255).astype('u1')); ei.save(TMP+'/eye.webp',quality=92)
MAT['eye']=material('eye',imgs=dict(c=TMP+'/eye.webp'),rough=.07); proxy_mesh('eyes','eyes_high-poly',MAT['eye'],dropuv=lambda u:(u[0]>.925 and u[1]<.14))
tm=[f for f in os.listdir(mh.A+'/proxies') if f.startswith('teeth_teeth_base')][0][:-5]; ti=Image.open(SK+'teeth_teeth_base.png').convert('RGB'); ti.thumbnail((256,256)); ti.save(TMP+'/teeth.webp',quality=85); MAT['teeth']=material('teeth',imgs=dict(c=TMP+'/teeth.webp'),rough=.35); proxy_mesh('teeth',tm,MAT['teeth'])
if FEM or NAME=='mercury':
    la=Image.open(SK+'eyelashes_eyelashes01.png').convert('RGBA'); la.thumbnail((256,256)); la.save(TMP+'/lash.webp',quality=90); MAT['lash']=material('lash',imgs=dict(c=TMP+'/lash.webp'),alpha='mask',ds=True,rough=.8); proxy_mesh('lashes','eyelashes_eyelashes01',MAT['lash'])
tg=[f for f in os.listdir(mh.A+'/proxies') if f.startswith('tongue')][0][:-5]; ti=Image.open(SK+'tongue_tongue01.jpg').convert('RGB'); ti.thumbnail((128,128)); ti.save(TMP+'/tongue.webp',quality=80); MAT['tongue']=material('tongue',imgs=dict(c=TMP+'/tongue.webp'),rough=.32); proxy_mesh('tongue',tg,MAT['tongue'])
log('kit built')
# ---------- body ----------
hidef=cov_del[tri].all(1); keepf=~hidef; used=np.unique(tri[keepf]); rm=-np.ones(len(P),int); rm[used]=np.arange(len(used))
body=mesh('body',P[used],[rm[q] for q in tri[keepf]],MAT['skin'],uv=[B.VT[t] for t in triT[keepf]],W=W17[used],morph={n:e[used] for n,e in EXm.items()})
# ---------- weapons ----------
WP={}
def weapon(slot,build):
    s0=len(ALL); build(); obs=ALL[s0:]; del ALL[s0:]
    for o in obs: o.select_set(False)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    if len(obs)>1: bpy.ops.object.join()
    o=obs[0]; o.name='weapon_'+slot; o.data.name=o.name; WP[slot]=o
def bladeM(name,out,mat,M,th=.006):
    """flat outline [(x,y)] symmetrical bevel, centre line raised"""
    n=len(out); c=np.mean(out,0); V_=[[x,y,0] for x,y in out]+[[x*.62+c[0]*.0,y if 0<i<n-1 else y,th] for i,(x,y) in enumerate(out)]+[[x*.62,y,-th] for x,y in out]; F_=[]
    for i in range(n): j=(i+1)%n; F_+=[[i,j,n+j,n+i],[j,i,2*n+i,2*n+j]]
    F_+=[list(range(n,2*n)),list(range(2*n,3*n))[::-1]]; V_=(np.c_[np.array(V_,float),np.ones(len(V_))]@M.T)[:,:3]; return mesh(name,V_,F_,MAT[mat],smooth=False)
def T(x=0,y=0,z=0): m=np.eye(4);m[:3,3]=[x,y,z];return m
def Rz(a): m=np.eye(4);m[:3,:3]=rot([0,0,1],a);return m
def Rx(a): m=np.eye(4);m[:3,:3]=rot([1,0,0],a);return m
I=np.eye(4)
def shaft(lo,hi,r,mat='wood'): lathe('sh',[(r*.9,lo),(r,lo+.05),(r,hi-.05),(r*.9,hi)],mat,I,12); [lathe('g',[(r*1.0,y),(r*1.32,y+.006),(r*1.32,y+.016),(r*1.0,y+.022)],'trim',I,12) for y in(lo+.06,-.10,.09,hi-.08)]; lathe('grip',[(r*1.12,-.08),(r*1.18,0),(r*1.12,.08)],'leather',I,12)
def spearhead(y,L,w,mat='blade'): bladeM('head',[(0,L),(-w*.55,L*.62),(-w,L*.30),(-w*.45,.03),(-w*.3,0),(w*.3,0),(w*.45,.03),(w,L*.30),(w*.55,L*.62)],mat,T(0,y),.009)
def W_sceptre():
    shaft(-.42,.62,.0135,'trim'); lathe('orb',[(0,.60),(.03,.615),(.044,.65),(.044,.68),(.03,.715),(0,.73)],'trim',I,16)
    z=[(.012,.70),(-.055,.83),(-.012,.83),(-.040,.99),(.055,.81),(.014,.81),(.045,.70)]; bladeM('bolt',z,'glow',I,.012); 
    for a in(0,1,2,3): feather('w',Rz(0)@T(0,.66)@np.block([[rot([0,1,0],a*math.pi/2),np.zeros((3,1))],[np.zeros((1,3)),np.ones((1,1))]])@T(.02,0,0)@Rz(-.7),.13,.02,'trim','hips')
    lathe('pom',[(0,-.47),(.02,-.455),(.024,-.43),(.014,-.41)],'trim',I,12)
def W_trident():
    shaft(-.75,.80,.0145,'steel'); lathe('hub',[(.014,.77),(.030,.79),(.034,.82),(.02,.85)],'trim',I,14)
    for x in(-1,0,1):
        L=.36 if x==0 else .29
        if x: tube('pr',[np.array([x*t*.105,.80+.10*math.sin(t*1.45)-.06*t+.03,0]) for t in np.linspace(0,1,8)],.0095,'trim',bone='hips'); 
        bladeM('tine',[(0,L),(-.011,L*.8),(-.026,L*.72),(-.010,L*.70),(-.009,0),(.009,0),(.010,L*.70),(.026,L*.72),(.011,L*.8)],'blade',T(x*.105,.84),.008)
    lathe('butt',[(0,-.86),(.012,-.80),(.017,-.75)],'trim',I,10); lathe('gem',[(0,.80),(.02,.815),(.02,.83),(0,.845)],'glow',T(0,0,.022),8)
def W_scythe():
    shaft(-.70,.78,.0145,'steel'); out=[];inn=[]
    for t in np.linspace(0,1,14): a=.35+t*1.75; out.append((-.02-.52*math.sin(a)*1.05*t**.85,.80+.17*math.sin(t*2.4)-.26*t*t)); w=.075*(1-t)**.75; inn.append((out[-1][0]+.012*t,out[-1][1]-w))
    n=len(out); V_=[];F_=[]
    for (x,y),(u,v_) in zip(out,inn): V_+=[[x,y,.0065],[u,v_,0],[x,y,-.0065]]
    for i in range(n-1): a=i*3;b_=a+3; F_+=[[a,a+1,b_+1,b_],[a+1,a+2,b_+2,b_+1],[a+2,a,b_,b_+2]]
    F_+=[[0,2,1]]; mesh('bl',np.array(V_),F_,MAT['blade'],smooth=False); tube('edge',[np.array([x+.004,y-.004,0]) for x,y in inn],.0028,'glow',bone='hips'); lathe('hub',[(.014,.72),(.032,.75),(.032,.80),(.012,.86),(0,.93)],'trim',I,8)
def W_pilum():
    shaft(-.62,.45,.016); lathe('blk',[(.018,.40),(.030,.42),(.030,.52),(.012,.56)],'steel',I,4); lathe('sh',[(.0075,.54),(.0065,1.02)],'steel',I,8); spearhead(1.0,.13,.019); lathe('b',[(0,-.72),(.008,-.68),(.017,-.61)],'steel',I,8)
def W_harpe():
    lathe('grip',[(.013,-.075),(.0155,0),(.013,.07)],'leather',I,10); lathe('pom',[(0,-.108),(.02,-.098),(.022,-.085),(.012,-.075)],'trim',I,10); lathe('gd',[(.012,.066),(.036,.074),(.036,.082),(.012,.09)],'trim',I,16,sq=(1.35,.6)); out=[];inn=[]
    for t in np.linspace(0,1,16): x=-.13*math.sin(t*2.2)*t; y=.085+.52*t; w=.040*(1-t**2.6)**.7*(1+.35*math.sin(t*3)); out.append((x-w*.5,y));inn.append((x+w*.5,y))
    V_=[];F_=[];n=16
    for (x,y),(u,v_) in zip(out,inn): V_+=[[x,y,0],[(x+u)/2,(y+v_)/2,.0055],[u,v_,0],[(x+u)/2,(y+v_)/2,-.0055]]
    for i in range(n-1):
        for s_ in range(4): a=i*4;F_.append([a+s_,a+(s_+1)%4,a+4+(s_+1)%4,a+4+s_])
    mesh('bl',np.array(V_),F_,MAT['blade'],smooth=False)
def W_hammer():
    shaft(-.36,.58,.019,'steel'); 
    def bx(n,x0,x1,h,d,mat,bev=.012):
        V_=[];F_=[]
        for x,s_ in((x0,.86),(x0+(x1-x0)*.12,1),(x0+(x1-x0)*.88,1),(x1,.86)):
            for a in range(8): g=math.pi/8+a*math.pi/4; V_.append([x,.62+math.sin(g)*h*s_,math.cos(g)*d*s_])
        for i in range(3):
            for a in range(8): F_.append([i*8+a,i*8+(a+1)%8,(i+1)*8+(a+1)%8,(i+1)*8+a])
        F_+=[list(range(8))[::-1],list(range(24,32))]; return mesh(n,np.array(V_),F_,MAT[mat],smooth=False)
    bx('h',-.17,.17,.092,.082,'steel'); bx('b1',-.128,-.098,.099,.089,'trim'); bx('b2',.098,.128,.099,.089,'trim'); bx('core',-.02,.02,.0985,.0885,'glow'); lathe('cap',[(.03,.70),(.036,.715),(.02,.74),(0,.75)],'trim',I,8); lathe('pom',[(0,-.42),(.026,-.40),(.03,-.37),(.018,-.35)],'trim',I,8)
def W_moon():
    lathe('grip',[(.012,-.07),(.0145,0),(.012,.07)],'leather',I,10)
    out=[];inn=[]
    for t in np.linspace(-1,1,25): a=t*1.30; out.append((-.33*math.cos(a)+.24,.36*math.sin(a))); w=.105*(1-abs(t)**2.2); inn.append((out[-1][0]+w*math.cos(a)+.001,out[-1][1]-w*.25*math.sin(a)))
    V_=[];F_=[];n=25
    for (x,y),(u,v_) in zip(out,inn): V_+=[[x,y,0],[(x+u)/2,(y+v_)/2,.005],[u,v_,0],[(x+u)/2,(y+v_)/2,-.005]]
    for i in range(n-1):
        for s_ in range(4): a=i*4;F_.append([a+s_,a+(s_+1)%4,a+4+(s_+1)%4,a+4+s_])
    mesh('bl',np.array(V_),F_,MAT['blade'],smooth=False)
    for y in(-.07,.07): tube('arm',[np.array([0,y,0]),np.array([-.03,y*1.12,0]),np.array([-.055,y*1.25,0])],.0065,'trim',bone='hips')
    tube('line',[np.array([(x+u)/2,(y+v_)/2,0]) for (x,y),(u,v_) in zip(out,inn)][3:-3],.0060,'glow',bone='hips')
def W_spear(): shaft(-.80,.78,.0145,'wood'); lathe('sock',[(.015,.74),(.023,.76),(.014,.84)],'trim',I,12); spearhead(.82,.30,.034); lathe('b',[(0,-.92),(.010,-.86),(.018,-.79)],'trim',I,8)
def disc(em,rad,mat,domeh=.075):
    def f_():
        prof=[(0,domeh)]+[(rad*.88*math.sin(t*1.45)/math.sin(1.45),domeh*math.cos(t*1.45)) for t in np.linspace(.1,1,9)]
        V_=[];F_=[];U_=[];n=64;rr=[p[0] for p in prof]+[rad*.90,rad,rad*1.0,rad*.88,0]; hh=[p[1] for p in prof]+[.016,.010,-.004,-.004,domeh-.012]
        for r_,h_ in zip(rr,hh):
            for s_ in range(n): g=2*math.pi*s_/n; V_.append([r_*math.cos(g),r_*math.sin(g),h_])
        for i in range(len(rr)-1):
            for s_ in range(n):
                q=[i*n+s_,(i+1)*n+s_,(i+1)*n+(s_+1)%n,i*n+(s_+1)%n]; F_.append(q); U_.append([(.5+V_[v][0]/rad*.5,.5+V_[v][1]/rad*.5) for v in q])
        mesh('disc',np.array(V_),F_,MAT['shield'],uv=U_); tube('rim',[np.array([rad*math.cos(g),rad*math.sin(g),.005]) for g in np.linspace(0,2*math.pi,64,endpoint=False)],.0105,'trim',closed=True,seg_=8,bone='hips'); tube('hold',[np.array([-.10,0,-.0]),np.array([-.09,0,-.05]),np.array([.09,0,-.05]),np.array([.10,0,-.0])],.009,'leather',bone='hips')
    n=1024; yy,xx=np.mgrid[0:n,0:n]/n*2-1; r=np.hypot(xx,yy); a=np.arctan2(yy,xx); E_=ndi.zoom(tex.emblem(em),2,order=1); k_=.62; E2=ndi.map_coordinates(E_,[np.clip((yy/k_+1)/2,0,1)*(n-1),np.clip((xx/k_+1)/2,0,1)*(n-1)],order=1)
    rays=np.clip(np.cos(a*16)*.5+.5,0,1)**.6*(r>.66)*(r<.84); key=((np.floor(a/(2*math.pi)*72)%2==0)&(r>.875)&(r<.925)).astype(np.float32); bossring=np.exp(-((r-.645)/.012)**2)+np.exp(-((r-.855)/.012)**2)+np.exp(-((r-.945)/.012)**2)
    if em=='owl': sc=(np.sin(r*70)*np.cos(a*24+np.floor(r*22)%2*math.pi))*.5+.5; rays=np.maximum(rays,sc*.45*(r<.62)*(E2<.1))
    h=ndi.gaussian_filter(np.maximum(np.maximum(E2,rays*.6),np.maximum(key*.5,bossring*.7)).astype(np.float32),1.6)*.007+(tex.noise(n,40,2,3)-.5)*.0025; g=np.clip(E2*1.4+bossring+key*.8+rays*.35,0,1)[...,None]
    gr=np.clip(tex.noise(n,120,7,5)*1.6-.55,0,1)[...,None]; field=np.array([.30,.03,.02]) if em=='spear' else np.array(R['metal'])*.75; c=field*(1-g)+np.array(R['metal2'])*g; c=c*(1-gr*.55); me_=np.clip(g[...,0]+(.0 if em=='spear' else 1),0,1)
    tex.save(tex.srgb(c),TMP+'/sh_c.webp',88); tex.save(tex.height_normal(h,2*rad/n,1.0),TMP+'/sh_n.webp',90); tex.save(np.stack([np.ones((n,n)),.30+.35*gr[...,0]+.12*(1-me_),me_*(1-.3*gr[...,0])],-1),TMP+'/sh_o.webp',82)
    MAT['shield']=material('shield',imgs=dict(c=TMP+'/sh_c.webp',n=TMP+'/sh_n.webp',o=TMP+'/sh_o.webp'),ds=True); return f_
KIT=dict(sceptre=W_sceptre,trident=W_trident,scythe=W_scythe,pilum=W_pilum,harpe=W_harpe,hammer=W_hammer,moonblade=W_moon,spear=W_spear)
def attach(o,bone,M):
    """place weapon (modelled about its grip, +Y along shaft) and parent to a bone"""
    Bm=np.eye(4); Bm[:3,:3]=[[1,0,0],[0,0,-1],[0,1,0]]; W=Matrix((Bm@M@np.linalg.inv(Bm)).tolist())
    o.parent=rig; o.parent_type='BONE'; o.parent_bone=bone; bpy.context.view_layer.update(); o.matrix_world=W
g,ac,pn,fdir=GRIP['R']; weapon('R',KIT[R['weapon']]); 
# in the hand the shaft follows the closed fist: index side is the weapon's head; blade edge faces the knuckles
attach(WP['R'],'hand_R',frame(g,y=ac,x=-fdir if R['weapon'] in('scythe',) else -fdir))
if R['off']:
    g,ac,pn,fdir=GRIP['L']
    if R['off'] in KIT: weapon('L',KIT[R['off']]); attach(WP['L'],'hand_L',frame(g,y=ac,x=-fdir))
    else:
        weapon('L',disc('spear' if NAME=='mars' else 'owl',.36 if NAME=='mars' else .33,'shield')); d=armdir('_L','armF','hand'); out=-pn; out=out-d*(out@d); out/=np.linalg.norm(out)
        attach(WP['L'],'armF_L',frame(JH['armF_L']+d*.17+out*.075,y=np.cross(out,d),z=out))
# ---------- join by material, skin ----------
groups={}
for o in ALL: groups.setdefault(o.data.materials[0].name,[]).append(o)
final=[]
for mname,obs in groups.items():
    keepsep=[o for o in obs if o.data.shape_keys]; obs=[o for o in obs if not o.data.shape_keys]
    if obs:
        bpy.ops.object.select_all(action='DESELECT'); 
        for o in obs:
            if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
            o.select_set(True)
        bpy.context.view_layer.objects.active=obs[0]
        if len(obs)>1: bpy.ops.object.join()
        obs[0].name=mname; obs[0].data.name=mname; final.append(obs[0])
    final+=keepsep
for o in final:
    if o.name in('steel','trim','leather','wood','linen'): bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
    o.parent=rig; m=o.modifiers.new('rig','ARMATURE'); m.object=rig
tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in final+list(WP.values())); log('objects',[o.name for o in final],'tris',tris)
json.dump(dict(grip={s:[float(x) for x in GRIP[s][0]-JH['hand_'+s]] for s in 'LR'},hand={s:[[float(x) for x in GRIP[s][3]],[float(x) for x in GRIP[s][1]]] for s in 'LR'},joints={n:JH[n].round(5).tolist() for n in BN},height=HT,waist=[float(yw-.045),BFR,float(max(p[0] for p in bl))],belt=[[float(x) for x in p] for p in bl],cloth=R['leather'],emblem=R['emblem'],glow=R['glow'],
  tip=dict(sceptre=.95,trident=1.2,scythe=.95,pilum=1.1,harpe=.6,hammer=.68,moonblade=.36,spear=1.1)[R['weapon']],shoulder=[float(shx),float(JH['armU_L'][1]),float(JH['armU_L'][2])],tris=tris),open(TMP+'/meta.json','w'))
import shutil
if '--noexport' not in sys.argv:
    from anim_blender import add_actions
    add_actions(rig,ROOT)
    bpy.ops.object.select_all(action='SELECT')
    out=f'{ROOT}/public/figures/{NAME}.glb'
    bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='AUTO',export_keep_originals=False,export_image_quality=80,export_yup=True,export_apply=False,export_skins=True,export_morph=True,export_morph_normal=False,export_animations=False,export_extras=True,export_tangents=False)
    from anim_blender import inject; inject(out,ROOT,json.load(open(TMP+'/meta.json')))
    bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/blend/{NAME}.blend',compress=True); log('exported',os.path.getsize(out)/1e6,'MB; blend',os.path.getsize(f'{ROOT}/blend/{NAME}.blend')/1e6)
if PREVIEW:
    for m in bpy.data.materials: m.use_backface_culling=False
    w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.42,.55,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
    def sun(r,e,c): l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=c; l.angle=.05; o=bpy.data.objects.new('s',l); o.rotation_euler=r; scn.collection.objects.link(o)
    sun((.9,0,.7),4.2,(1,.86,.7)); sun((1.1,0,-2.4),2.2,(.6,.75,1))
    cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); scn.collection.objects.link(co); scn.camera=co
    scn.render.engine='CYCLES'; scn.cycles.samples=20; scn.cycles.use_denoising=True; scn.render.film_transparent=False; scn.view_settings.view_transform='AgX'
    def shot(fn,pos,tgt,lens,rx,ry):
        cam.lens=lens; co.location=Vector(b3(pos)); co.rotation_euler=(Vector(b3(tgt))-Vector(b3(pos))).to_track_quat('-Z','Y').to_euler(); scn.render.resolution_x=rx; scn.render.resolution_y=ry; scn.render.filepath=fn; bpy.ops.render.render(write_still=True)
    shot(f'/tmp/pv_{NAME}_a.png',[1.5,1.25,4.2],[0,.98,0],62,560,860); shot(f'/tmp/pv_{NAME}_b.png',[.35,HT-.12,1.15],[0,HT-.18,0],70,560,860); shot(f'/tmp/pv_{NAME}_c.png',[-2.2,1.4,-3.8],[0,.98,0],62,560,860)
    ims=[Image.open(f'/tmp/pv_{NAME}_{x}.png').convert('RGB') for x in 'abc']; o=Image.new('RGB',(1680,860)); [o.paste(i,(560*j,0)) for j,i in enumerate(ims)]; o.save(f'/tmp/pv_{NAME}.jpg',quality=90); log('preview')
