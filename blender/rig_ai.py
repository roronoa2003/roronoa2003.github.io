"""Rigs a generated character mesh for the game: python3 rig_ai.py mars [--preview]
Reads src_assets/ai/NAME.glb and blend/NAME.blend (skeleton, weapons, gripping hands). Writes public/figures/NAME.glb and blend/NAME.blend."""
import sys,os,json,struct,math,io
import numpy as np,bpy
from mathutils import Vector,Matrix
from scipy.spatial import cKDTree
import scipy.sparse as sp
from PIL import Image
NAME=sys.argv[1]; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); AI='/home/claude/src_assets/ai/'; TMP=f'/tmp/god_{NAME}'; SRCB=f'/home/claude/src_assets/base_blend/{NAME}.blend'
HT=dict(jupiter=1.95,neptune=1.96,pluto=1.98,mars=1.93,mercury=1.80,vulcan=1.88,diana=1.78,minerva=1.84)[NAME]
# landmarks in thousandths of the model box, seen from the front: crown, chin, neck base, then (side offset, depth down) pairs
LM=dict(mars=(75,205,215,(115,250),(175,378),(217,512),(52,515),(87,752),(101,935)),
 jupiter=(12,168,190,(125,228),(189,372),(262,448),(50,500),(81,728),(101,938)),
 neptune=(20,158,195,(122,238),(189,375),(248,484),(52,505),(84,730),(105,936)),
 pluto=(70,172,205,(112,250),(212,370),(287,474),(50,505),(77,735),(91,935)),
 vulcan=(0,112,172,(135,228),(222,366),(292,470),(62,500),(84,730),(111,933)),
 mercury=(18,155,175,(112,214),(196,378),(241,488),(50,497),(70,732),(91,930)),
 diana=(6,146,166,(112,208),(203,342),(287,440),(48,482),(70,727),(80,930)),
 minerva=(88,225,255,(107,292),(175,406),(249,498),(48,545),(70,752),(80,934)))[NAME]
SKIRT=dict(mars=(500,680),jupiter=(470,700),neptune=(480,705),pluto=(470,770),vulcan=(470,680),mercury=(470,635),diana=(470,645),minerva=(505,700))[NAME]
CAPE=NAME in('mars','pluto','minerva','neptune')
# ---------- read the generated mesh ----------
b=open(AI+NAME+'.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];return np.frombuffer(B,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
p=j['meshes'][0]['primitives'][0]; P0=acc(p['attributes']['POSITION']).astype(float); N0=acc(p['attributes']['NORMAL']).astype(float); UV=acc(p['attributes']['TEXCOORD_0']).astype(float); F=acc(p['indices']).reshape(-1,3).astype(int)
def im(i): v=j['bufferViews'][j['images'][j['textures'][i]['source']]['bufferView']]; return Image.open(io.BytesIO(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]))
mt=j['materials'][0]; TX={k:im(q) for k,q in(('c',mt['pbrMetallicRoughness']['baseColorTexture']['index']),('o',mt['pbrMetallicRoughness']['metallicRoughnessTexture']['index']),('n',mt['normalTexture']['index']))}; 
if os.path.exists(AI+f're/{NAME}_c.png'): TX['c']=Image.open(AI+f're/{NAME}_c.png'); TX['n']=Image.open(AI+f're/{NAME}_n.png')
print({k:v.size for k,v in TX.items()})
turn=lambda q:np.stack([-q[:,2],q[:,1],q[:,0]],1) # faces +X -> faces +Z
P0=turn(P0); N0=turn(N0); K=HT/(1-LM[0]/1000); P=P0.copy(); P[:,1]+=.5; P*=K
Y=lambda d:(1-d/1000)*K; X=lambda d:d/1000*K
meta=json.load(open(TMP+'/meta.json')); JR={k:np.array(v) for k,v in meta['joints'].items()}; BN=list(JR); PAR=[-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14,15]; BI={k:i for i,k in enumerate(BN)}
# ---------- joints in the photographed pose ----------
def mid(x,y,r=.035):
    m=(abs(P[:,0]-x)<r)&(abs(P[:,1]-y)<r); z=P[m,2]; return float((np.percentile(z,3)+np.percentile(z,97))/2)
A={}
hipY=Y(LM[6][1])
for s,g in(('L',1),('R',-1)):
    for nm,k in(('armU_',3),('armF_',4),('hand_',5),('thigh_',6),('shin_',7),('foot_',8)):
        x,y=g*X(LM[k][0]),Y(LM[k][1]); A[nm+s]=np.array([x,y,mid(x,y)])
    A['foot_'+s][2]-=.012; A['armF_'+s][2]-=.008; A['thigh_'+s][2]=mid(0,Y(LM[6][1]),.06)
r=lambda a,q,b_:(JR[q][1]-JR[a][1])/(JR[b_][1]-JR[a][1])
nk=Y(LM[2])-.005; A['hips']=np.array([0,hipY+.02,A['thigh_L'][2]])
for q in('spine','chest'): y=A['hips'][1]+(nk-A['hips'][1])*r('hips',q,'neck'); A[q]=np.array([0,y,mid(0,y,.05)-.03])
A['neck']=np.array([0,nk,mid(0,nk+.02,.04)-.02]); A['head']=np.array([0,Y(LM[1])+.035,A['neck'][2]+.012])
AJ=np.array([A[k] for k in BN])
# ---------- weights: segments first, then smoothed over the surface ----------
SEG=[('hips',A['hips'],A['spine'],.17),('spine',A['spine'],A['chest'],.17),('chest',A['chest'],A['neck'],.19),('neck',A['neck'],A['head'],.075),('head',A['head'],A['head']+[0,.2,.02],.12)]
hd=lambda s:A['hand_'+s]+(A['hand_'+s]-A['armF_'+s])/np.linalg.norm(A['hand_'+s]-A['armF_'+s])*.16
for s in 'LR': SEG+=[('armU_'+s,A['armU_'+s],A['armF_'+s],.062),('armF_'+s,A['armF_'+s],A['hand_'+s],.05),('hand_'+s,A['hand_'+s],hd(s),.045),('thigh_'+s,A['thigh_'+s],A['shin_'+s],.088),('shin_'+s,A['shin_'+s],A['foot_'+s],.06),('foot_'+s,A['foot_'+s],A['foot_'+s]+[0,-.06,.15],.05)]
SEG=[SEG[[q[0] for q in SEG].index(k)] for k in BN]
def sd(Q,a,b_): d=b_-a; t=np.clip(((Q-a)@d)/(d@d),0,1); return np.linalg.norm(Q-a-t[:,None]*d,axis=1),t
nv=len(P); D=np.stack([sd(P,a,b_)[0]/r_ for _,a,b_,r_ in SEG],1); W=np.exp(-(D-D.min(1,keepdims=True))*7.5); 
# soft joints along each limb
def ramp(t,w): return np.clip(.5+t/(2*w),0,1)
sm=lambda t:t*t*(3-2*t)
TX['c']=TX['c'].convert('RGB'); C=np.asarray(TX['c'].convert('RGB').resize((1024,1024)),float)/255; vc=C[np.clip((UV[:,1]%1*1024).astype(int),0,1023),np.clip((UV[:,0]%1*1024).astype(int),0,1023)]
x,y,z=P.T; side=np.where(x>=0,'L','R')
near=D.argmin(1)
for s,g in(('L',1),('R',-1)):
    for a,b_,wd in(('armU_','armF_',.055),('armF_','hand_',.028),('thigh_','shin_',.075),('shin_','foot_',.045)):
        ia,ib=BI[a+s],BI[b_+s]; q=A[b_+s]; ax=(q-A[a+s]);ax/=np.linalg.norm(ax); nx=(hd(s) if b_=='hand_' else A['hand_'+s] if b_=='armF_' else A['foot_'+s] if b_=='shin_' else A['foot_'+s]+np.array([0,-.06,.15]))-q; nx/=np.linalg.norm(nx); ax=ax+nx; ax/=np.linalg.norm(ax); k=sm(ramp((P-q)@ax,wd)); tot=W[:,ia]+W[:,ib]; m=np.isin(near,(ia,ib)); W[m,ia]=(tot*(1-k))[m]; W[m,ib]=(tot*k)[m]
    # nothing crosses the body's centre line
    for a in('armU_','armF_','hand_','thigh_','shin_','foot_'): W[:,BI[a+s]]*=np.clip(.5+g*x/.03,0,1) if a in('thigh_','shin_','foot_') else np.clip((g*x-.07)/.05,0,1)
    # arm only takes over beyond the armpit; plates ride half on the chest, half on the arm
    sx=X(LM[3][0]); k=sm(np.clip((g*x-(sx-.055))/.13,0,1)); up=(y>Y(LM[3][1])-.02); W[:,BI['armU_'+s]]=np.where(up,W[:,BI['armU_'+s]]*k+W[:,BI['chest']]*0,W[:,BI['armU_'+s]])
W[:,BI['neck']]*=np.where(abs(x)<.13,1,.0); W[:,BI['head']]*=np.where(y>nk-.02,1,0)
# head, helmet, hair and beard
hy0,hy1=nk+.01,A['head'][1]+.01; k=sm(np.clip((y-hy0)/(hy1-hy0),0,1)); hm=(abs(x)<.17)&(y>nk-.02)&(np.isin(near,(BI['neck'],BI['head'],BI['chest'])))
top=y>A['head'][1]+.03; W[top]=0; W[top,BI['head']]=1
fr=hm&~top; W[fr]=W[fr]*(1-k[fr])[:,None]; W[fr,BI['head']]+=k[fr]*.75; W[fr,BI['neck']]+=k[fr]*.25
hang=(abs(x)<.13)&(y<=nk+.02)&(y>nk-.20)&((z>mid(0,nk-.1,.04)+.10)|(z<A['neck'][2]-.10)); lum=None
W/=W.sum(1,keepdims=True)
# weld duplicated seam vertices for smoothing
key=np.round(P/1e-5).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); m=inv.max()+1; e=inv[np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]])]; e=e[e[:,0]!=e[:,1]]; Ad=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(m,m)).tocsr(); Ad.data[:]=1; dg=np.maximum(np.asarray(Ad.sum(1)).ravel(),1); S=sp.diags(1/dg)@Ad
G=sp.coo_matrix((np.ones(nv),(inv,np.arange(nv))),shape=(m,nv)).tocsr(); cnt=np.asarray(G.sum(1)).ravel(); w=np.asarray(G@W)/cnt[:,None]
for _ in range(26): w=.5*w+.5*(S@w)
W=w[inv]
# the skull, jaw, beard and helmet are one solid piece: nothing on a face may follow the neck
cy=Y(140 if NAME=='vulcan' else LM[1]); fz_=(abs(x)<.03)&(abs(y-cy-.03)<.02); zf=np.percentile(z[fz_],97); hr=np.zeros(nv,bool); hr[(y>cy-.02)&(abs(x)<.30)&(D[:,BI['head']]<9)]=True
yb=cy-.012+np.clip(zf-z,-.05,.24)*.26; hw=sm(np.clip((y-yb)/.045+1,0,1))
arms_=np.isin(near,[BI[q+t] for q in('armU_','armF_','hand_') for t in 'LR']); hw[arms_]*=(y[arms_]>cy+.05)
if NAME in('jupiter','neptune','pluto','mars','vulcan'): # beards hang from the chin
    sC=np.median(vc[(abs(x)<.035)&(abs(y-cy)<.022)&(z>zf-.05)],0); bd=(abs(x)<.085)&(y<cy+.01)&(y>nk-.17)&(z>zf-.085)&(np.linalg.norm(vc-sC,axis=1)<.17); reg=np.asarray(G@((abs(x)<(.052 if NAME=='pluto' else .085))&(y<cy+.02)&(y>nk-.19)&(z>zf-(.050 if NAME=='pluto' else .10))).astype(float)).ravel()/cnt>.5; q_=np.asarray(G@bd.astype(float)).ravel()/cnt>.5; dgr=np.maximum(np.asarray(Ad.sum(1)).ravel(),1)
    for _ in range(10): q_=reg&((np.asarray(Ad@q_.astype(float)).ravel()/dgr>.34)|q_)
    for _ in range(4): q_=reg&(np.asarray(Ad@q_.astype(float)).ravel()/dgr+.2*q_>.55)
    ch_=np.asarray(G@((abs(x)<.03)&(abs(y-cy)<.03)&(z>zf-.05)).astype(float)).ravel()>0; q_|=ch_; co=Ad.tocoo(); ed=q_[co.row]&q_[co.col]
    from scipy.sparse.csgraph import connected_components
    cc=connected_components(sp.coo_matrix((np.ones(ed.sum()),(co.row[ed],co.col[ed])),shape=(m,m)),False)[1]; bd=(q_&np.isin(cc,np.unique(cc[ch_])))[inv]
    hw=np.maximum(hw,np.where(bd,1-.45*np.clip((cy-.06-y)/.14,0,1),0)); print('beard',int(bd.sum()))
hx=np.asarray(G@hw).ravel()/cnt; full=hx>.999
for _ in range(6): q_=.5*hx+.5*np.asarray(S@hx).ravel(); hx=np.where(full,1,q_)
hx=hx[inv]; R_=W.copy(); R_[:,BI['head']]=0; t_=R_.sum(1,keepdims=True); R_=np.where(t_>.02,R_/np.maximum(t_,1e-6),0); R_[t_[:,0]<=.02,BI['neck']]=1; W=R_*(1-hx)[:,None]; W[:,BI['head']]+=hx
if '--headmap' in sys.argv: np.save(f'/tmp/hw_{NAME}.npy',hx)
# ---------- skirt: eight sprung bones around the hips ----------
sy0,sy1=Y(SKIRT[0]),Y(SKIRT[1]); a_=np.arctan2(x,z-A['hips'][2]); rh=np.hypot(x,z-A['hips'][2])
dl=np.minimum(*[sd(P,A['thigh_'+s],A['shin_'+s])[0] for s in 'LR']); arm_=W[:,[BI[q+s] for q in('armU_','armF_','hand_') for s in 'LR']].sum(1)
band=(y<sy0)&(y>sy1-.012)&(arm_<.25)
# cloth or leg? a random walk over the surface: it crosses smooth, same-coloured skin easily and creases or colour edges hardly at all
from scipy.sparse.linalg import cg
PW=np.zeros((m,3)); PW[inv]=P; NW=np.asarray(G@N0); NW/=np.maximum(np.linalg.norm(NW,axis=1,keepdims=True),1e-9); CW=np.asarray(G@vc)/cnt[:,None]; aw=np.asarray(G@arm_)/cnt; yw=PW[:,1]; rw=np.hypot(PW[:,0],PW[:,2]-A['hips'][2])
zone=(yw<sy0+.01)&(yw>sy1-.14)&(aw<.25); eu_=np.unique(np.sort(e,1),axis=0); eu_=eu_[zone[eu_].all(1)]; i_,k_=eu_.T; dp=PW[k_]-PW[i_]; L_=np.linalg.norm(dp,axis=1)+1e-9; conc=np.maximum(0,-np.einsum('ij,ij->i',NW[k_]-NW[i_],dp)/L_); dc=np.linalg.norm(CW[k_]-CW[i_],axis=1)
we=np.exp(-(dc/.10)**2)*np.exp(-conc*5)+2e-3
hemmed=yw<sy1-.045; nearleg=np.minimum(*[sd(PW,A['thigh_'+q],A['shin_'+q])[0] for q in 'LR']); inner=np.minimum(sd(PW,A['shin_L'],A['foot_L'])[0],sd(PW,A['shin_R'],A['foot_R'])[0])
seedL=zone&hemmed&(np.minimum(nearleg,inner)<.13); seedC=zone&(yw>sy0-.05)
cL=cKDTree(CW[seedL][::3]); 
outer=np.zeros(m,bool); ab=((np.arctan2(PW[:,0],PW[:,2]-A['hips'][2])+math.pi)/(2*math.pi)*36).astype(int)%36
for yy in np.arange(sy1+.02,sy0,.02):
    q=zone&(abs(yw-yy)<.012)
    for b_ in range(36):
        z_=np.where(q&(ab==b_))[0]
        if len(z_): outer[z_[rw[z_]>rw[z_].max()-.012]]=True
cC=cKDTree(CW[outer|seedC][::3]); dL=cL.query(CW,k=6)[0].mean(1); dC=cC.query(CW,k=6)[0].mean(1); un=np.tanh((dL-dC)/.05)
fz=np.where(zone)[0]; mpz=-np.ones(m,int); mpz[fz]=np.arange(len(fz)); nz=len(fz); I_,K_=mpz[i_],mpz[k_]
uC=np.where(outer[fz],.25,0)+.06*np.maximum(0,un[fz])+seedC[fz]*40; uL=.10*np.maximum(0,-un[fz])*(~outer[fz])+seedL[fz]*40
Lp=sp.coo_matrix((np.r_[-we,-we],(np.r_[I_,K_],np.r_[K_,I_])),shape=(nz,nz)).tocsr(); Lp=Lp+sp.diags(-np.asarray(Lp.sum(1)).ravel()+uC+uL+1e-6); pz,info=cg(Lp,uC,x0=np.full(nz,.5),rtol=1e-6,maxiter=6000,M=sp.diags(1/Lp.diagonal())); lab=pz>.5
Az=sp.coo_matrix((np.ones(len(I_)*2),(np.r_[I_,K_],np.r_[K_,I_])),shape=(nz,nz)).tocsr(); dz=np.maximum(np.asarray(Az.sum(1)).ravel(),1)
for _ in range(8): lab=(np.asarray(Az@lab.astype(float)).ravel()/dz+lab*.3)>.65
print('zone',nz,'leg seeds',int(seedL.sum()),'cloth seeds',int(seedC.sum()),'outer',int(outer.sum()),'leg',int((~lab).sum()),'cg',info)
from scipy.sparse.csgraph import connected_components # stray islands join what surrounds them
for val in(True,False):
    q=lab==val; ed=q[I_]&q[K_]; nc,cc=connected_components(sp.coo_matrix((np.ones(ed.sum()),(I_[ed],K_[ed])),shape=(nz,nz)),False); home=np.unique(cc[q&(seedC[fz] if val else (hemmed&zone)[fz])]); lab[q&~np.isin(cc,home)]=not val
isC=np.zeros(m,bool); isC[fz]=lab; isL=np.zeros(m,bool); isL[fz]=~lab; cloth_v=isC[inv]&(y<sy0); leg=isL[inv]
# a triangle that is half cloth and half leg is a false weld from the 3D conversion: cut it
xF=(isC[inv][F].any(1)&isL[inv][F].any(1)); print('cut welds',int(xF.sum())); F=F[~xF]
band=band|cloth_v
cw=cloth_v.astype(float); v_=np.clip((sy0-y)/(sy0-sy1),0,1); v_=v_**.85
NC,NS=12,3; cv_=cw>.5 # twelve columns of three joints that follow the garment's own shape
f=((a_+2*math.pi)%(2*math.pi))/(2*math.pi)*NC; i0=np.floor(f).astype(int)%NC; t=sm(f-np.floor(f)); vlin=np.clip((sy0-y)/(sy0-sy1),0,1); sg=vlin*NS; g_=np.zeros((nv,NS))
for q in range(NS):
    up_=np.clip((sg-q)/.7+.5,0,1) if q else np.ones(nv); dn_=np.clip((q+1-sg)/.7+.5,0,1) if q<NS-1 else np.ones(nv); g_[:,q]=sm(up_)*sm(dn_)
g_/=g_.sum(1,keepdims=True); SK=np.zeros((nv,NC*NS))
for q in range(NS): SK[np.arange(nv),i0*NS+q]+=(1-t)*g_[:,q]; SK[np.arange(nv),((i0+1)%NC)*NS+q]+=t*g_[:,q]
v_=sm(np.clip(vlin/.16,0,1)); GR=np.zeros((NC,NS+1,3)); hx_=A['hips']
for i in range(NC):
    an=i/NC*2*math.pi; o_=np.array([math.sin(an),0,math.cos(an)]); da=np.abs((a_-an+math.pi)%(2*math.pi)-math.pi)
    for q in range(NS+1):
        yq=sy0-(sy0-sy1)*q/NS; m_=(cv_|((q==0)&(arm_<.2)))&(da<.24)&(abs(y-yq)<.035); r0=np.percentile(rh[m_],85) if m_.sum()>3 else (np.hypot(GR[i,q-1,0]-hx_[0],GR[i,q-1,2]-hx_[2]) if q else .17); GR[i,q]=[hx_[0]+o_[0]*r0,yq,hx_[2]+o_[2]*r0]
for q in range(NS+1):
    r1=np.hypot(GR[:,q,0]-hx_[0],GR[:,q,2]-hx_[2]); r1=.5*r1+.25*(np.roll(r1,1)+np.roll(r1,-1)); an=np.arange(NC)/NC*2*math.pi; GR[:,q,0]=hx_[0]+np.sin(an)*r1; GR[:,q,2]=hx_[2]+np.cos(an)*r1
for s_ in 'LR': # below the belt the leg skin follows its own thigh only
    q=leg&(side==s_)&(y<sy0); ih=BI['hips']; t_=np.clip((A['thigh_'+s_][1]-y)/.12,0,1); W[q,BI['thigh_'+s_]]+=W[q,ih]*t_[q]; W[q,ih]*=1-t_[q]
W=np.concatenate([W*(1-cw)[:,None],SK*(cw*v_)[:,None]],1); W[:,0]+=cw*(1-v_)
# ---------- thighs under the cloth: the photographs never showed them ----------
CI=np.asarray(TX['c'].convert('RGB')); TP,TW,TF,TU,TC=[],[],[],[],[]; NR,NA=14,28
for gi_,s_ in enumerate('LR'):
    a0,b0_=A['thigh_'+s_],A['shin_'+s_]; ax=(b0_-a0)/np.linalg.norm(b0_-a0); e1=np.cross(ax,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(e1,ax); q=np.where(leg&(side==s_)&(y<sy1+.06)&(y>b0_[1]-.10))[0]; h_=(P[q]-a0)@ax; an=np.arctan2((P[q]-a0)@e2,(P[q]-a0)@e1); rd=np.hypot((P[q]-a0)@e2,(P[q]-a0)@e1); topy=np.percentile(h_,1); 
    hc_=topy+.055; ok_=abs(h_-hc_)<.03; rad=np.zeros(NA); th=np.arange(NA)/NA*2*math.pi
    for k_ in range(NA):
        d_=np.abs((an[ok_]-th[k_]+math.pi)%(2*math.pi)-math.pi); z_=np.argsort(d_)[:14]; rad[k_]=np.median(rd[ok_][z_])
    rad=np.minimum(rad,np.median(rad)*1.25); rad=(rad+np.roll(rad,1)+np.roll(rad,-1))/3*.965; hs=np.linspace(-.02,hc_+.045,NR); tr=cKDTree(np.c_[np.cos(an)*.09,np.sin(an)*.09,h_]); Wq=W[q,:17]/np.maximum(W[q,:17].sum(1,keepdims=True),1e-6); base_=len(TP); full_=.088*HT/1.9*(1.0 if NAME not in('mercury','diana','minerva') else .93)
    for r_ in range(NR):
        u_=1-r_/(NR-1); R_=rad*(1-sm(u_))+np.maximum(rad*1.06,full_)*sm(u_); mir=2*hc_-hs[r_]+.02 if hs[r_]<hc_ else hs[r_]
        for k_ in range(NA+1):
            t_=th[k_%NA]; TP.append(a0+ax*hs[r_]+(e1*math.cos(t_)+e2*math.sin(t_))*R_[k_%NA]); w_=np.zeros(17+NC*NS); wt=sm(np.clip(hs[r_]/.10+.35,0,1)); w_[BI['thigh_'+s_]]=wt; w_[0]=1-wt; nb_=Wq[tr.query([math.cos(t_)*.09,math.sin(t_)*.09,max(hs[r_],topy+.01)],k=10)[1]].mean(0); mx_=sm(np.clip((hs[r_]-(topy-.09))/.09,0,1)); w_[:17]=w_[:17]*(1-mx_)+nb_*mx_; TW.append(w_/w_.sum()); TU.append((gi_*.5+k_/NA*.5,r_/(NR-1)))
        if r_: TF+=[[base_+(r_-1)*(NA+1)+k_,base_+r_*(NA+1)+k_,base_+(r_-1)*(NA+1)+k_+1] for k_ in range(NA)]+[[base_+(r_-1)*(NA+1)+k_+1,base_+r_*(NA+1)+k_,base_+r_*(NA+1)+k_+1] for k_ in range(NA)]
    # colour: the visible part of the same leg, mirrored upward
    gg=np.meshgrid(np.arange(256)/256*2*math.pi,np.arange(256)/255); hh=hs[0]+(hs[-1]-hs[0])*gg[1]; hm=np.clip(hc_+np.abs(hc_-hh)*.45,None,h_.max()-.03); _,z_=tr.query(np.c_[np.cos(gg[0]).ravel()*.09,np.sin(gg[0]).ravel()*.09,hm.ravel()],k=4); uu=UV[q[z_]]; px_=CI[np.clip((uu[...,1]%1*CI.shape[0]).astype(int),0,CI.shape[0]-1),np.clip((uu[...,0]%1*CI.shape[1]).astype(int),0,CI.shape[1]-1)].astype(float); TC.append(np.median(px_,1).reshape(256,256,3))
TP,TW,TU,TF=np.array(TP),np.array(TW),np.array(TU),np.array(TF); fn=np.cross(TP[TF[:,1]]-TP[TF[:,0]],TP[TF[:,2]]-TP[TF[:,0]]); cen=np.array([(A['thigh_L']+A['shin_L'])/2,(A['thigh_R']+A['shin_R'])/2]); ct=TP[TF].mean(1); gc=cen[(ct[:,0]<0).astype(int)]; ra=ct-gc; ra[:,1]=0
if (np.einsum('ij,ij->i',fn,ra)).mean()<0: TF=TF[:,::-1]; fn=-fn
TN=np.zeros_like(TP); [np.add.at(TN,TF[:,k_],fn) for k_ in range(3)]
_,wi=np.unique(np.round(TP/1e-5).astype(np.int64),axis=0,return_inverse=True); wi=wi.ravel(); ac=np.zeros((wi.max()+1,3)); np.add.at(ac,wi,TN); TN=ac[wi]; TN/=np.linalg.norm(TN,axis=1,keepdims=True)
import cv2; os.makedirs(TMP,exist_ok=True); Image.fromarray(cv2.GaussianBlur(np.concatenate(TC,1).astype(np.uint8),(0,0),1.6)).save(TMP+'/thigh_c.png')
print('skirt verts',int((cw>.5).sum()),'leg verts under it',int(leg.sum()))
# ---------- bend from the photographed pose to the skeleton's rest pose ----------
RJ=[None]*17; Rm=[np.eye(3)]*17
def arc(a,b_):
    a=a/np.linalg.norm(a);b_=b_/np.linalg.norm(b_);v=np.cross(a,b_);c=a@b_;s=np.linalg.norm(v)
    if s<1e-6:return np.eye(3)
    v/=s;Kx=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+s*Kx+(1-c)*Kx@Kx
CH={'armU_':'armF_','armF_':'hand_','thigh_':'shin_','shin_':'foot_'}
for i,k in enumerate(BN):
    q=PAR[i]; RJ[i]=AJ[i].copy() if q<0 else RJ[q]+Rm[q]@(AJ[i]-AJ[q]); c=k[:-1]
    if c in CH: Rm[i]=arc(AJ[BI[CH[c]+k[-1]]]-AJ[i],JR[CH[c]+k[-1]]-JR[k])
    elif c=='hand_': Rm[i]=Rm[q]
    else: Rm[i]=np.eye(3)
low=min(RJ[BI['foot_L']][1],RJ[BI['foot_R']][1]); lift=Y(LM[8][1])-low; RJ=[q+np.array([0,lift,0]) for q in RJ]
Wb=W[:,:17].copy(); Wb[:,0]+=W[:,17:].sum(1); Q=np.zeros_like(P); NQ=np.zeros_like(P); N0=N0/np.linalg.norm(N0,axis=1,keepdims=True)
for i in range(17):
    k=Wb[:,i:i+1]; Q+=k*((P-AJ[i])@Rm[i].T+RJ[i]); NQ+=k*(N0@Rm[i].T)
NQ/=np.maximum(np.linalg.norm(NQ,axis=1,keepdims=True),1e-6)
lowest=np.percentile(Q[Wb[:,[BI['foot_L'],BI['foot_R']]].sum(1)>.6,1],.5); Q[:,1]-=lowest; RJ=[q-np.array([0,lowest,0]) for q in RJ]
TQ=np.zeros_like(TP); TNQ=np.zeros_like(TP)
for i in range(17):
    k=TW[:,i:i+1]; TQ+=k*((TP-AJ[i])@Rm[i].T+RJ[i]+np.array([0,lowest,0])); TNQ+=k*(TN@Rm[i].T)
TQ[:,1]-=lowest
# ---------- open photographed hands make way for hands that can hold a weapon ----------
cut=np.zeros(nv,bool); tone=[]
for s in 'LR':
    ax=A['hand_'+s]-A['armF_'+s]; ax/=np.linalg.norm(ax); d=(P-A['hand_'+s])@ax; h=(d>.004)&(Wb[:,[BI['hand_'+s],BI['armF_'+s]]].sum(1)>.5); cut|=h; tone.append(vc[h&(d>.03)])
tone=np.percentile(np.concatenate(tone),72,axis=0); F=F[~cut[F].any(1)]; used=np.unique(F); mp=-np.ones(nv,int); mp[used]=np.arange(len(used)); F=mp[F]; Q,NQ,UVu,W=Q[used],NQ[used],UV[used],W[used]
# four influences
o=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,o,0,1); W[W<.004]=0; W/=W.sum(1,keepdims=True)
# ---------- blender: old rig, weapons and hands; new body ----------
bpy.ops.wm.open_mainfile(filepath=SRCB); scn=bpy.context.scene; rig=bpy.data.objects['rig']; b3=lambda q:(q[0],-q[2],q[1]); y3=lambda M:np.stack([M[:,0],M[:,2],-M[:,1]],1)
rig.animation_data_clear(); [bpy.data.actions.remove(a) for a in list(bpy.data.actions)]
for pb in rig.pose.bones: pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
body=bpy.data.objects['body'] if 'body' in bpy.data.objects else [q for q in bpy.data.objects if q.type=='MESH' and q.data.materials and q.data.materials[0].name=='skin'][0]
me=body.data; HV=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',HV); HV=y3((np.array(body.matrix_world)@np.c_[HV.reshape(-1,3),np.ones(len(me.vertices))].T).T[:,:3]); HN=np.empty(len(HV)*3); me.vertices.foreach_get('normal',HN); HN=y3(HN.reshape(-1,3)); gi={g.index:g.name for g in body.vertex_groups}; HW=np.zeros((len(HV),17))
for v in me.vertices:
    for g in v.groups:
        if gi[g.group] in BI: HW[v.index,BI[gi[g.group]]]=g.weight
uvl=me.uv_layers[0].data; HP,HNo,HU,HWt,HF=[],[],[],[],[]; hv={}
def smooth_split(s):
    i,ia=BI['hand_'+s],BI['armF_'+s]; ax=JR['hand_'+s]-JR['armF_'+s]; ax/=np.linalg.norm(ax); d=(HV-JR['hand_'+s])@ax; keep=(HW[:,[i,ia]].sum(1)>.85)&(d>-.095); dl_=np.array(RJ[BI['hand_'+s]])-JR['hand_'+s]
    sc=1.0; near_=np.clip((-d)/.05,0,1); return keep,dl_,d,near_,ax
sel={s:smooth_split(s) for s in 'LR'}
for pl in me.polygons:
    for s in 'LR':
        k,dl_,d,_,ax=sel[s]
        if all(k[v] for v in pl.vertices):
            ids=[]
            for li,v in zip(pl.loop_indices,pl.vertices):
                u=tuple(np.round(uvl[li].uv,5)); q=(v,u)
                if q not in hv:
                    hv[q]=len(HP); pt=HV[v].copy(); t_=np.clip(-d[v]/.05,0,1); base=JR['hand_'+s]+ax*d[v]; pt=base+(pt-base)*(1-.16*t_); HP.append(pt+dl_); HNo.append(HN[v]); HU.append(u); w_=np.zeros(17+NC*NS); w_[:17]=HW[v]; HWt.append(w_/w_.sum())
                ids.append(hv[q])
            HF+=[[ids[0],ids[a],ids[a+1]] for a in range(1,len(ids)-1)]
            break
keepW=[q for q in bpy.data.objects if q.type=='MESH' and q.parent_type=='BONE']; old={q.name:(q.parent_bone,q.matrix_world.copy()) for q in keepW}
skm=me.materials[0]; imgs={}
for nd in skm.node_tree.nodes:
    if nd.type=='TEX_IMAGE' and nd.image: imgs[nd.image.name.split('.')[0]]=nd.image
def arr(img): a=np.empty(img.size[0]*img.size[1]*4,np.float32); img.pixels.foreach_get(a); return a.reshape(img.size[1],img.size[0],4)[::-1,:,:3]
print('skin images',list(imgs)); ck=[k for k in imgs if k.endswith('_c')][0]; nk_=[k for k in imgs if k.endswith('_n')][0]
hc=arr(imgs[ck]).copy(); hn=arr(imgs[nk_]).copy(); hu=np.array(HU); px=hc[np.clip(((1-hu[:,1])*hc.shape[0]).astype(int),0,hc.shape[0]-1),np.clip((hu[:,0]*hc.shape[1]).astype(int),0,hc.shape[1]-1)]; lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-.055)
gain=lin(tone)/np.maximum(lin(np.median(px,0)),1e-3); hc=np.clip(srgb(np.clip(lin(hc)*gain,0,1)),0,1); print('hand tone',tone.round(2),'gain',gain.round(2))
u0,u1=hu.min(0)-.01,hu.max(0)+.01; u0=np.clip(u0,0,1);u1=np.clip(u1,0,1); R0=hc.shape[0]; box=(int(u0[0]*R0),int((1-u1[1])*R0),int(u1[0]*R0),int((1-u0[1])*R0)); crop=lambda a:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).crop(box).resize((1024,1024),Image.LANCZOS); HU=(hu-u0)/(u1-u0)
os.makedirs(TMP,exist_ok=True); crop(hc).save(TMP+'/hand_c.png'); crop(hn).save(TMP+'/hand_n.png')
for q in list(bpy.data.objects):
    if q.type=='MESH' and q not in keepW: bpy.data.objects.remove(q)
if os.path.exists(AI+f'shield_{NAME}.png'): # photographed shield face, relief read from its shading
    import tex; from scipy import ndimage as ndi
    im_=Image.open(AI+f'shield_{NAME}.png').convert('RGB'); a_=np.asarray(im_,np.float32)/255; bg=a_[4:30,4:30].mean((0,1)); m_=ndi.binary_opening(np.abs(a_-bg).sum(-1)>.12,iterations=2); ys,xs=np.where(m_); cy,cx=(ys.min()+ys.max())/2,(xs.min()+xs.max())/2; r_=min(np.ptp(ys),np.ptp(xs))/2*.985; im_=im_.crop((int(cx-r_),int(cy-r_),int(cx+r_),int(cy+r_))).resize((1024,1024),Image.LANCZOS); a_=np.asarray(im_,np.float32)/255; l_=a_.mean(-1); hgt=(ndi.gaussian_filter(l_,1.2)-ndi.gaussian_filter(l_,40))*.012; nm_=tex.height_normal(hgt.astype(np.float32),.72/1024,1.0); sat=a_.max(-1)-a_.min(-1); wood=(a_[...,2]>a_[...,0]*1.05) if NAME=='minerva' else np.zeros_like(l_,bool); metal=np.where(wood,.0,np.clip(.55+sat*1.6,0,.95)); rough=np.clip(.62-.35*(l_-l_.mean()),.32,.9)
    im_.save(TMP+'/sa_c.png'); Image.fromarray((np.clip(nm_,0,1)*255).astype('u1')).save(TMP+'/sa_n.png'); Image.fromarray((np.stack([np.ones_like(l_),rough,metal],-1)*255).astype('u1')).save(TMP+'/sa_o.png')
    for nd in bpy.data.materials['shield'].node_tree.nodes:
        if nd.type=='TEX_IMAGE' and nd.image: k_=nd.image.name.split('.')[0][-1]; cs=nd.image.colorspace_settings.name; nd.image=bpy.data.images.load(f'{TMP}/sa_{k_}.png'); nd.image.colorspace_settings.name=cs
bpy.context.view_layer.objects.active=rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); eb=rig.data.edit_bones
for i,k in enumerate(BN):
    d=Vector(b3(RJ[i]-JR[k])); eb[k].use_connect=False
for i,k in enumerate(BN):
    e_=eb[k]; ln=e_.tail-e_.head; e_.head=Vector(b3(RJ[i])); e_.tail=e_.head+ln
GR=GR-AJ[0]+np.array(RJ[0]); SKJ=GR.round(5).tolist()
for i in range(NC):
    for q in range(NS): e_=eb.new(f'sk{i*NS+q}'); e_.head=Vector(b3(GR[i,q])); e_.tail=Vector(b3(GR[i,q]+[0,-.08,0])); e_.parent=eb['hips']
bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.view_layer.update()
for q in keepW:
    bn,M=old[q.name]; d=np.array(RJ[BI[bn]])-JR[bn]; q.matrix_world=Matrix.Translation(Vector(b3(d)))@M
def mk(name,V,Nn,U,F_,W_,files,metal):
    m=bpy.data.meshes.new(name); m.from_pydata([b3(v) for v in V],[],np.asarray(F_).tolist()); m.update(); u=m.uv_layers.new(name='UVMap'); li=np.empty(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',np.asarray(U)[li].astype(np.float32).ravel()); m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool)); m.normals_split_custom_set_from_vertices([b3(v) for v in Nn])
    ob=bpy.data.objects.new(name,m); scn.collection.objects.link(ob); ob.parent=rig
    for i,k in enumerate(BN+[f'sk{i}' for i in range(NC*NS)]):
        g=ob.vertex_groups.new(name=k); c=np.where(W_[:,i]>0)[0]
        for q in c: g.add([int(q)],float(W_[q,i]),'REPLACE')
    md=ob.modifiers.new('rig','ARMATURE'); md.object=rig; mat=bpy.data.materials.new(name); mat.use_nodes=True; nt=mat.node_tree; bs=nt.nodes['Principled BSDF']; nt.links
    def tx(f,cs): n_=nt.nodes.new('ShaderNodeTexImage'); n_.image=bpy.data.images.load(f); n_.image.colorspace_settings.name=cs; return n_
    nt.links.new(tx(files['c'],'sRGB').outputs[0],bs.inputs['Base Color'])
    if 'n' in files: nm=nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tx(files['n'],'Non-Color').outputs[0],nm.inputs['Color']); nt.links.new(nm.outputs[0],bs.inputs['Normal'])
    if 'o' in files: sp_=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tx(files['o'],'Non-Color').outputs[0],sp_.inputs[0]); nt.links.new(sp_.outputs['Green'],bs.inputs['Roughness']); nt.links.new(sp_.outputs['Blue'],bs.inputs['Metallic'])
    else: bs.inputs['Roughness'].default_value=.52; bs.inputs['Metallic'].default_value=0
    m.materials.append(mat); return ob
for k,v in TX.items(): v.convert('RGB').save(f'{TMP}/ai_{k}.png')
UVb=UVu.copy(); UVb[:,1]=1-UVb[:,1]
mk('figure',Q,NQ,UVb,F,W,{k:f'{TMP}/ai_{k}.png' for k in 'con'},1); mk('thighs',TQ,TNQ,np.c_[TU[:,0],1-TU[:,1]],TF,TW,dict(c=TMP+'/thigh_c.png'),0); mk('hands',np.array(HP),np.array(HNo),HU,np.array(HF),np.array(HWt),dict(c=TMP+'/hand_c.png',n=TMP+'/hand_n.png'),0)
tris=len(F)+len(HF)+len(TF); meta.update(joints={k:np.asarray(RJ[i]).round(5).tolist() for i,k in enumerate(BN)},ai=1,cape=CAPE,skirt=dict(grid=SKJ,len=float(sy0-sy1)),shoulder=[float(RJ[BI['armU_L']][0]),float(RJ[BI['armU_L']][1]),float(RJ[BI['armU_L']][2])],tris=tris,height=HT,back=float(np.percentile(Q[(abs(Q[:,1]-(RJ[BI['armU_L']][1]-.02))<.04)&(abs(Q[:,0])<.12),2],1)),backw=[float(np.percentile(Q[(abs(Q[:,1]-h_)<.03)&(abs(Q[:,0])<.12),2],1)) for h_ in np.linspace(RJ[BI['armU_L']][1],RJ[0][1],5)]); json.dump(meta,open(TMP+'/meta_ai.json','w'))
from anim_blender import add_actions,inject
sys.path.insert(0,ROOT+'/blender'); add_actions(rig,ROOT); bpy.ops.object.select_all(action='SELECT'); out=f'{ROOT}/public/figures/{NAME}.glb'
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_image_format='WEBP',export_image_quality=92,export_yup=True,export_apply=False,export_skins=True,export_morph=False,export_animations=False,export_extras=True,export_tangents=False)
inject(out,ROOT,meta); bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/blend/{NAME}.blend',compress=True); print('OK',NAME,'tris',tris,'MB',round(os.path.getsize(out)/1e6,2))
if '--preview' in sys.argv:
    w_=bpy.data.worlds.new('w');scn.world=w_;w_.use_nodes=True;w_.node_tree.nodes['Background'].inputs[0].default_value=(.8,.85,1,1); l=bpy.data.lights.new('l','SUN');l.energy=3;q=bpy.data.objects.new('l',l);q.rotation_euler=(.8,0,.6);scn.collection.objects.link(q); cam=bpy.data.cameras.new('c');cam.lens=60;co=bpy.data.objects.new('c',cam);scn.collection.objects.link(co);scn.camera=co; scn.render.engine='CYCLES';scn.cycles.samples=8;scn.render.resolution_x=420;scn.render.resolution_y=560; sl=rig.animation_data; S_=[]
    for a,fr_ in((None,1),('Sword_Idle',12),('Sprint_Loop',5),('Sword_Heavy_A',14),('Sword_Regular_C',18)):
        sl.action=bpy.data.actions[a] if a else None
        if a: sl.action_slot=bpy.data.actions[a].slots[0]
        else: [setattr(pb,'matrix_basis',Matrix.Identity(4)) for pb in rig.pose.bones]
        scn.frame_set(fr_); 
        for ps in((1.6,1.2,4.6),(-2.4,1.5,-4.1)):
            co.location=Vector(b3(ps));co.rotation_euler=(Vector(b3((0,1,0)))-co.location).to_track_quat('-Z','Y').to_euler();scn.render.filepath=f'/tmp/r_{NAME}.png';bpy.ops.render.render(write_still=True);S_.append(Image.open(f'/tmp/r_{NAME}.png').convert('RGB'))
    O=Image.new('RGB',(420*5,1120));[O.paste(i,(420*(q//2),560*(q%2))) for q,i in enumerate(S_)];O.save(f'/tmp/rg_{NAME}.jpg',quality=88)
