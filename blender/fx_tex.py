"""Textures for the special moves: tiling energy noise, trail/shock/feather masks, engraved circle, cratered moon. python3 fx_tex.py"""
import numpy as np,math,cv2
from PIL import Image
from scipy import ndimage as ndi
O=__file__.rsplit('/',2)[0]+'/public/env/'; N=1024; g=np.random.default_rng(9)
def per(c,s,n=N): z=np.random.default_rng(s).random((c,c)); x=np.arange(n)/n*c; i=np.floor(x).astype(int);f=x-i;f=f*f*f*(f*(f*6-15)+10); a=z[np.ix_(i%c,i%c)];b=z[np.ix_(i%c,(i+1)%c)];d=z[np.ix_((i+1)%c,i%c)];e=z[np.ix_((i+1)%c,(i+1)%c)]; fx=f[None];fy=f[:,None]; return (a*(1-fx)+b*fx)*(1-fy)+(d*(1-fx)+e*fx)*fy
def fbm(c,s,o=7,k=.55,rid=False):
    n=0;a=1;t=0
    for i in range(o): p=per(c*2**i,s+i); p=1-abs(2*p-1) if rid else p; n=n+a*p;t+=a;a*=k
    return n/t
nm=lambda a,lo=1,hi=99:np.clip((a-np.percentile(a,lo))/(np.percentile(a,hi)-np.percentile(a,lo)),0,1)
yy,xx=np.mgrid[0:N,0:N].astype(np.float32); warp=lambda a,u,v,k:ndi.map_coordinates(a,[yy+(v-.5)*k,xx+(u-.5)*k],order=1,mode='grid-wrap')
w1,w2=fbm(4,50),fbm(4,70); R=nm(warp(fbm(4,1),w1,w2,220)); G=nm(warp(fbm(4,20,6,.6,True),w2,w1,300))**2.6
pts=g.random((150,2)); P=np.concatenate([pts+[a,b] for a in(-1,0,1) for b in(-1,0,1)])
from scipy.spatial import cKDTree
d,_=cKDTree(P).query(np.stack([(xx+(w1-.5)*70)/N,(yy+(w2-.5)*70)/N],-1).reshape(-1,2),k=2); B=nm((d[:,1]-d[:,0]).reshape(N,N),0,98)
Image.fromarray((np.stack([R,G,B],-1)*255).astype('u1')).save(O+'fx_noise.webp',quality=92)
# masks: R = blade streak (u along the swing, v from hand to tip), G = burst seen from above, B = feather
u=xx/N; v=yy/N; st=0
for i in range(130): c=g.random()**.55; wd=g.uniform(.0015,.012); st=st+g.uniform(.2,1)*np.exp(-((v-(1-c)-.02*np.sin(u*3+i))/wd)**2)*np.clip((g.uniform(.45,1.1)-u)*3,0,1)
sl=np.clip(nm(st,2,99.5)*.75+.6*np.exp(-((v-.03)/.02)**2)*(1-u),0,1)*(1-u)**.8
cx,cy=(xx-N/2)/(N/2),(yy-N/2)/(N/2); r=np.hypot(cx,cy); a=np.arctan2(cy,cx); jag=ndi.map_coordinates(fbm(8,90,5,.6),[np.full(r.shape,200.)+r*90,((a/math.pi+1)*N/2)%N],order=1,mode='grid-wrap'); ray=ndi.map_coordinates(fbm(16,95,4,.7),[r*30%N,((a/math.pi+1)*N/2)%N],order=1,mode='grid-wrap')
e=r+(jag-.5)*.22; bu=np.clip(1-abs(e-.80)/.055,0,1)**1.5+.75*np.clip(1-abs(e-.70)/.20,0,1)**2*ray**2*1.8+.35*np.clip(ray*2.4-1.25,0,1)*np.clip(1-abs(r-.55)/.4,0,1); bu=np.clip(bu,0,1)*np.clip((1-r)*14,0,1)
fw=.40*np.clip(np.sin(np.clip(v*1.12+.05,0,1)**.7*math.pi),0,1)**.75*(1-.25*v)+.004; q=(u-.5)/np.maximum(fw,1e-3); barb=.72+.28*np.sin((v*150+abs(q)*46)); gap=1-np.clip(np.sin(v*23+np.sign(q)*2+abs(q)*5)*8-7.2,0,1)*(abs(q)>.35); fe=np.clip((1-abs(q))*9,0,1)*barb*gap; fe=np.maximum(fe*.86,np.clip(1-abs(u-.5)/.009,0,1)*(v>.02)*(v<.97)); 
Image.fromarray((np.clip(np.stack([sl,bu,fe],-1),0,1)*255).astype('u1')).save(O+'fx_mask.webp',quality=93)
# engraved circle: meander, laurel, ticks, stars
S=2048; im=np.zeros((S,S),np.uint8); c=S//2; ln=lambda r,t:cv2.circle(im,(c,c),int(r*c),255,t,cv2.LINE_AA)
for r_,t in((.965,7),(.935,2),(.80,3),(.775,7),(.56,2),(.535,5),(.27,4),(.245,2)): ln(r_,t)
P2=lambda r_,a_:(int(c+math.cos(a_)*r_*c),int(c+math.sin(a_)*r_*c)); K=44; key=[(0,0),(0,1),(.78,1),(.78,.30),(.40,.30),(.40,.62),(.56,.62)]
for k in range(K):
    f=lambda x,y:P2(.825+.085*y,(k+x)/K*2*math.pi); pt=np.array([f(*q_) for q_ in key]+[]); cv2.polylines(im,[pt],False,255,6,cv2.LINE_AA); cv2.line(im,f(.78,0),f(1,0),255,6,cv2.LINE_AA); cv2.line(im,f(0,0),f(0,.02),255,6,cv2.LINE_AA)
for k in range(72): # laurel band
    a_=k/72*2*math.pi; s_=1 if k%2 else -1; p=P2(.667+.034*s_,a_); cv2.ellipse(im,p,(44,13),math.degrees(a_)+90+s_*32,0,360,220,-1,cv2.LINE_AA)
ln(.667,4)
for k in range(120): a_=k/120*2*math.pi; cv2.line(im,P2(.56,a_),P2(.56+(.05 if k%10==0 else .022),a_),255,3,cv2.LINE_AA)
for k in range(12): # twelve-pointed star web
    for j in(5,): cv2.line(im,P2(.53,k/12*2*math.pi),P2(.53,(k+j)/12*2*math.pi),190,3,cv2.LINE_AA)
for k in range(8): a_=k/8*2*math.pi; cv2.fillPoly(im,[np.array([P2(.235,a_),P2(.075,a_+.38),P2(.045,a_),P2(.075,a_-.38)])],235,cv2.LINE_AA)
im=cv2.resize(im,(N,N),interpolation=cv2.INTER_AREA).astype(np.float32)/255; wear=.55+.45*np.clip(R*1.6,0,1); gl=cv2.GaussianBlur(im,(0,0),9)*1.6+cv2.GaussianBlur(im,(0,0),30)*1.2
Image.fromarray((np.clip(np.stack([im*wear,gl,cv2.GaussianBlur(im,(0,0),1.2)],-1),0,1)*255).astype('u1')).save(O+'fx_rune.webp',quality=93)
# moon: power-law craters with raised rims, central peaks and rays over dark lava plains
M=2048; my,mx=np.mgrid[0:M,0:M].astype(np.float32); mx=(mx-M/2)/(M/2); my=(my-M/2)/(M/2); rr=mx*mx+my*my; mz=np.sqrt(np.clip(1-rr,0,1)); up=lambda a:cv2.resize(a.astype(np.float32),(M,M),interpolation=cv2.INTER_CUBIC)
F=up(fbm(3,200,8,.6)); F2=up(fbm(6,230,7,.62,True)); H=(F-.5)*.030+(F2-.5)*.010; ray_=np.zeros((M,M),np.float32); mare=np.clip((up(fbm(2,260,6,.5))-.50)*9,0,1)*np.clip((.86-np.sqrt(rr))*6,0,1)
rs=np.clip(.0045*(1-g.random(2600))**(-1/1.75),0,.20)
for i in np.argsort(-rs):
    R0=rs[i]; a_,z_=g.random()*6.283,1-g.random()*.985; s_=math.sqrt(1-z_*z_); C=np.array([math.cos(a_)*s_,math.sin(a_)*s_,z_]); ex=R0*2.4; x0,x1=[int(np.clip((C[0]+q_*ex+1)*M/2,0,M)) for q_ in(-1,1)]; y0,y1=[int(np.clip((C[1]+q_*ex+1)*M/2,0,M)) for q_ in(-1,1)]
    if x1-x0<3 or y1-y0<3: continue
    sl_=(slice(y0,y1),slice(x0,x1)); dd=np.sqrt((mx[sl_]-C[0])**2+(my[sl_]-C[1])**2+(mz[sl_]-C[2])**2)/R0; soft=1-.6*mare[sl_].mean(); prof=np.where(dd<1,(dd**2.6-1)*.62+.30*dd**8,.30*np.exp(-(dd-1)*4.2)); prof=np.where((R0>.045)&(dd<.22),prof+.22*(1-dd/.22),prof); H[sl_]+=prof*R0*.30*soft
    if R0>.03 and g.random()<.5: an_=np.arctan2(my[sl_]-C[1],mx[sl_]-C[0]); ray_[sl_]=np.maximum(ray_[sl_],np.clip(1.25-dd*.45,0,1)*(.5+.5*np.sin(an_*g.integers(7,13)+g.random()*6))*np.clip(dd-.7,0,1))
gx=cv2.Sobel(H,cv2.CV_32F,1,0,ksize=3)/8*M/2; gy=cv2.Sobel(H,cv2.CV_32F,0,1,ksize=3)/8*M/2; al=.60-.27*mare+.10*(F-.5)*2+.10*ray_+.05*(F2-.5); al*=1-.22*np.clip(-H*30,0,1)
al=np.clip(al,0,1); col=np.stack([al*1.02,al,al*.965],-1); Image.fromarray((np.clip(col,0,1)*255).astype('u1')).save(O+'moon_c.webp',quality=93); nn=np.stack([-gx,gy,np.ones_like(gx)],-1); nn/=np.linalg.norm(nn,axis=-1,keepdims=True); Image.fromarray(((nn*.5+.5)*255).astype('u1')).save(O+'moon_n.webp',quality=93)
# proof
sun=np.array([-.72,.45,.53]); n3=np.stack([mx-gx*1.0,-(my)+gy*1.0,mz],-1); n3/=np.linalg.norm(n3,axis=-1,keepdims=True)+1e-6; sh=np.clip(n3@sun,0,1)*(rr<1); pr=np.zeros((512,2560,3),np.uint8)
for i,q_ in enumerate((np.stack([R,G,B],-1),np.stack([sl]*3,-1),np.stack([bu]*3,-1),np.stack([im*wear]*3,-1),cv2.resize(col*sh[...,None]*1.6,(N,N)))): pr[:,512*i:512*i+512]=(np.clip(cv2.resize(q_.astype(np.float32),(512,512),interpolation=cv2.INTER_AREA),0,1)*255)
Image.fromarray(pr).save('/tmp/fxtex.jpg',quality=88)
