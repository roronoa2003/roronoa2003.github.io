"""Sculpted pieces for the special moves and the eight marble statues: python3 fx_models.py  -> public/env/fx.glb
Shapes are signed-distance sculptures turned into meshes, a MakeHuman (CC0) forearm and hand, and the eight figures in still poses."""
import sys,os,math,json
import numpy as np,bpy
from mathutils import Vector,Matrix
from skimage.measure import marching_cubes
from scipy import ndimage as ndi
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=[]
r_=np.random.default_rng(12)
V=[np.random.default_rng(s).random((c,c,c)).astype(np.float32) for s,c in((1,8),(2,16),(3,32),(4,64))]
def noise(X,Y,Z,f=1.,oct=4,ridge=False):
    n=0;a=1.;t=0
    for i in range(oct):
        z=V[min(3,i)]; c=z.shape[0]; s=ndi.map_coordinates(z,[(X*f/8+.13*i)*c,(Y*f/8+.37*i)*c,(Z*f/8+.71*i)*c],order=1,mode='grid-wrap'); s=1-abs(2*s-1) if ridge else s; n=n+a*s; t+=a; a*=.55
    return n/t
def grid(lo,hi,h):
    ax=[np.arange(a,b+h,h,dtype=np.float32) for a,b in zip(lo,hi)]; return (*np.meshgrid(*ax,indexing='ij'),h,lo)
def mesh(D,h,lo,name,target,smooth=True):
    v,f,_,_=marching_cubes(D,0.); v=v*h+np.array(lo); add(name,v,f[:,::-1],target,smooth)
def add(name,v,f,target=None,smooth=True):
    m=bpy.data.meshes.new(name); m.from_pydata([(p[0],-p[2],p[1]) for p in v],[],f.tolist()); m.update(); o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o
    if target and len(f)>target: d=o.modifiers.new('d','DECIMATE'); d.ratio=target/len(f); bpy.ops.object.modifier_apply(modifier='d')
    o.data.polygons.foreach_set('use_smooth',np.full(len(o.data.polygons),smooth)); OUT.append(o); print(name,len(o.data.polygons)); return o
smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1)); smax=lambda a,b,k:-smin(-a,-b,k)
def cap(X,Y,Z,a,b,ra,rb):
    a=np.array(a,float);b=np.array(b,float);d=b-a; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1); return np.sqrt((X-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(ra+(rb-ra)*t)
ell=lambda X,Y,Z,c,r:(lambda k:(k-1)*min(r))(np.sqrt(((X-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2))
bpy.ops.wm.read_factory_settings(use_empty=True)
# ---------- rocks: faceted by random cuts, then weathered
def rock(name,seed,R=(1,1,1),cuts=16,target=2600,h=.045):
    g=np.random.default_rng(seed); X,Y,Z,h,lo=grid((-1.35,)*3,(1.35,)*3,h); D=ell(X,Y,Z,(0,0,0),R)
    for _ in range(cuts):
        n=g.normal(size=3);n/=np.linalg.norm(n); D=smax(D,X*n[0]+Y*n[1]+Z*n[2]-np.linalg.norm(n*np.array(R))*g.uniform(.62,.90),.03)
    D+=(noise(X+seed,Y,Z,3.2,4)-.5)*.20+(noise(X,Y+seed,Z,9,3,True)-.5)*.06; mesh(D,h,lo,name,target)
for i in range(3): rock(f'boulder{i}',20+i,(1,.86+.1*i,.92))
for i in range(5): rock(f'rubble{i}',60+i,(1,.62+.08*(i%3),.78+.06*(i%2)),11,340,.075)
# ---------- spires: a cluster of split basalt blades
def spire(name,seed,n,target=5200):
    g=np.random.default_rng(seed); X,Y,Z,h,lo=grid((-.95,-.35,-.95),(.95,2.95,.95),.034); D=np.full(X.shape,9.,np.float32); base=noise(X,Y*.45,Z,5,4)-.5; rd=noise(X+3,Y*.25,Z,9,3,True)-.5
    for k in range(n):
        an=k*2.4+g.uniform(-.3,.3); rr=0 if k==0 else g.uniform(.22,.48); H=2.75 if k==0 else g.uniform(1.0,2.1); t=(math.cos(an)*rr*1.55,H,math.sin(an)*rr*1.55); b=(math.cos(an)*rr*.7,-.4,math.sin(an)*rr*.7); w=.30 if k==0 else g.uniform(.15,.24)
        u=np.clip((Y+.4)/(H+.4),0,1.2); cx=b[0]+(t[0]-b[0])*u; cz=b[2]+(t[2]-b[2])*u; q=np.full(X.shape,-9.,np.float32); m=g.integers(5,7)
        for j in range(m): a=j/m*6.283+g.uniform(-.25,.25); q=np.maximum(q,(X-cx)*math.cos(a)+(Z-cz)*math.sin(a)-w*g.uniform(.75,1.1)*np.clip(1.08-u,0,1)**.72)
        D=np.minimum(D,q)
    D+=base*.13+rd*.075; mesh(D,h,lo,name,target)
for i,n in enumerate((6,5,7)): spire(f'spire{i}',40+i,n)
# ---------- sea serpent head, jaws open, facing +Z
def serpent():
    X,Y,Z,h,lo=grid((-.85,-.95,-1.15),(.85,1.15,1.75),.030); A=abs(X)
    sk=ell(X,Y,Z,(0,.18,.0),(.50,.40,.70)); sk=smin(sk,cap(X,Y,Z,(0,.20,.3),(0,.06,1.35),.36,.17),.20); sk=smin(sk,cap(A,Y,Z,(.24,.36,.10),(.13,.22,.95),.13,.07),.10) # brow to snout ridge
    sk=smin(sk,ell(A,Y,Z,(.12,.13,1.34),(.10,.09,.13)),.06); sk=smin(sk,cap(X,Y,Z,(0,.10,-1.4),(0,.16,-.2),.44,.44),.20)
    sk=smax(sk,-ell(A,Y,Z,(.36,.28,.46),(.13,.10,.16)),.05); sk=np.minimum(sk,ell(A,Y,Z,(.315,.275,.455),(.095,.085,.105)))
    sk=smax(sk,-ell(A,Y,Z,(.075,.19,1.47),(.035,.03,.05)),.02)
    jaw=cap(X,Y,Z,(0,-.18,.02),(0,-.60,1.02),.30,.13); jaw=smin(jaw,cap(A,Y,Z,(.22,-.12,.0),(.10,-.55,.95),.11,.06),.08)
    mouth=(lambda y0:y0)(Y-(-.02-.36*np.clip(Z,0,1.6)*.55)); cut=cap(X,Y,Z,(0,-.16,.10),(0,-.30,1.7),.14,.40); D=smin(sk,jaw,.09); D=smax(D,-cut,.05)
    for zt,ln in((.45,.13),(.62,.16),(.80,.18),(.97,.20),(1.13,.22),(1.27,.17)): # teeth
        k=(zt-.0)/1.35; D=np.minimum(D,cap(A,Y,Z,(.27-.15*k,.02-.06*k,zt),(.245-.14*k,.02-.06*k-ln,zt+.03),.030,.004)); D=np.minimum(D,cap(A,Y,Z,(.235-.13*k,-.20-.33*k,zt*.80),(.215-.12*k,-.20-.33*k+ln*.9,zt*.80+.02),.027,.004))
    D=smin(D,cap(X,Y,Z,(0,-.24,.2),(0,-.40,.98),.075,.035),.03) # tongue
    for (a,b,c,ra) in (((.26,.46,-.10),(.50,.92,-.72),0,.095),((.40,.24,-.15),(.76,.46,-.80),0,.075),((.34,-.02,-.10),(.66,-.10,-.70),0,.055)): D=smin(D,cap(A,Y,Z,a,b,ra,.008),.05)
    for i in range(7): z=.75-.26*i; D=smin(D,cap(X,Y,Z,(0,.36+.05*min(i,3),z),(0,.56+.10*min(i,3),z-.20),.05,.006),.05)
    s=(np.sin(X*31+Z*8)*np.sin(Y*27+X*6)*np.sin(Z*29)); D+=(noise(X,Y,Z,7,3)-.5)*.045+.006*s; mesh(D,h,lo,'serpent',15000)
serpent()
# ---------- hammer head for the forge ultimate: war hammer block with collars, bosses and chipped faces
def hammer():
    X,Y,Z,h,lo=grid((-3.3,-1.95,-1.95),(3.3,1.95,1.95),.066); bx=lambda cx,rx,ry,rz,bv:(lambda q:np.sqrt(np.maximum(q[0],0)**2+np.maximum(q[1],0)**2+np.maximum(q[2],0)**2)+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-bv)((abs(X-cx)-rx+bv,abs(Y)-ry+bv,abs(Z)-rz+bv))
    oc=lambda r:np.maximum(np.maximum(abs(Y),abs(Z)),(abs(Y)+abs(Z))*.7071)-r; u=abs(X); D=np.maximum(oc(1.26-.10*np.cos(X*1.1)),u-2.9); D=np.minimum(D,smax(oc(1.62),abs(u-2.45)-.42,.06)); D=np.minimum(D,smax(oc(1.48),abs(u-1.55)-.13,.04)); D=np.minimum(D,smax(oc(1.50),u-.52,.05))
    a=np.arctan2(Z,Y); D-=.10*np.clip(1-np.sqrt((np.mod(a+math.pi/8,math.pi/4)-math.pi/8)**2*2.2+(u-.0)**2)/.17,0,1)*(u<.5); D+=.055*(np.abs(np.sin(a*4)*1.)<.12)*(abs(u-2.45)<.30); D+=(noise(X,Y,Z,2.2,4)-.5)*.10+np.clip(noise(X+5,Y,Z,3.1,3,True)-.70,0,1)*.45*(u>1.9); mesh(D,h,lo,'hammer',12000)
hammer()
# ---------- hand reaching up: MakeHuman forearm and hand with bent fingers
import mh
b=mh.Base(); P=b.V0.copy(); bw=b.F[b.G=='body']; J={k:(b.bone(P,k)) for k in b.bones if k.endswith('.L')}
fing=[k for k in J if k.startswith('finger')]; wr=J['wrist.L'][0]; el=J['lowerarm01.L'][0]; W=b.W; idx=[b.bones.index(k) for k in b.bones if k.endswith('.L') and (k.startswith('finger') or k.startswith('metacarpal') or k.startswith('wrist') or k.startswith('lowerarm'))]; keep=W[:,idx].sum(1)>.55
ax=(wr-el)/np.linalg.norm(wr-el); pn=np.cross(J['metacarpal1.L'][1]-wr,J['metacarpal4.L'][1]-wr); pn/=np.linalg.norm(pn)
def rot(a,t): a=a/np.linalg.norm(a);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def posed(curl,spread,seed):
    g=np.random.default_rng(seed); T={}
    Q=np.zeros_like(P); acc=np.zeros(len(P))
    Mx={k:(np.eye(3),np.zeros(3)) for k in b.bones}
    for d in range(1,6):
        R=np.eye(3); t=np.zeros(3); chain=[f'finger{d}-{q}.L' for q in(1,2,3)]
        for q,k in enumerate(chain):
            h,tl=J[k]; dr=(tl-h)/np.linalg.norm(tl-h); hinge=np.cross(dr,pn) if d>1 else np.cross(dr,pn*.6+ax*.0+np.cross(ax,pn)*.6); A=(curl[q] if d>1 else curl[q]*.55)*g.uniform(.75,1.2)
            L=rot(hinge,-A); 
            if q==0 and d>1: L=rot(pn,(d-3.5)*spread)@L
            h2=R@h+t; R=R@L; t=h2-R@h; Mx[k]=(R.copy(),t.copy())
    for i,k in enumerate(b.bones):
        w=W[:,i:i+1]; R,t=Mx[k]; Q+=w*(P@R.T+t)
    f=bw[keep[bw].all(1)]; u=np.unique(f); mp=-np.ones(len(P),int); mp[u]=np.arange(len(u)); v=Q[u]; y=ax; z=-pn*(1 if 1 else -1); x=np.cross(y,z); z=np.cross(x,y); v=(v-el)@np.stack([x/np.linalg.norm(x),y,z/np.linalg.norm(z)],1); v=v/np.linalg.norm(wr-el); f=mp[f]; return v,np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
for i,(c,s) in enumerate((((.45,.75,.55),.10),((.15,.55,.7),.16),((.75,.95,.6),.05))):
    v,f=posed(c,s,i+3); o=add(f'hand{i}',v,f,None); m=o.modifiers.new('s','SUBSURF'); m.levels=2; bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier='s'); print('hand',v.min(0).round(2),v.max(0).round(2),len(o.data.polygons))
# ---------- owl: body, then feathers laid over it like tiles
def owl():
    v,f,uv=[],[],[]
    def feather(p,d,n,L,Wd,cv=.12,seg=5):
        d=np.array(d,float);d/=np.linalg.norm(d);n=np.array(n,float);n-=d*(n@d);n/=np.linalg.norm(n)+1e-9;s=np.cross(d,n);b0=len(v)
        for i in range(seg+1):
            t=i/seg; w=Wd*(math.sin(min(1,t*1.25+.12)*math.pi*.5))*(1-max(0,t-.72)**2*9); w=max(w,.002); c=np.array(p)+d*L*t-n*cv*L*t*t
            for q in(-1,0,1): v.append(c+s*w*q-n*abs(q)*Wd*.18); uv.append(((q+1)/2,t))
        for i in range(seg):
            for q in(0,1): a=b0+i*3+q; f.append((a,a+1,a+4,a+3))
    Rb=np.array([.155,.165,.30])
    for r in range(13): # body rows from tail to head
        u=1-r/12*2; z=u*-.93; ring=math.sqrt(max(0,1-z*z)); m=max(5,int(26*ring))
        for k in range(m): a=(k+.5*(r%2))/m*6.283; n=np.array([math.sin(a)*ring/Rb[0],math.cos(a)*ring/Rb[1],z/Rb[2]]); p=np.array([math.sin(a)*ring*Rb[0],math.cos(a)*ring*Rb[1],z*Rb[2]]); feather(p,(0,-.05,-1),n,.115,.030,.10,3)
    for r in range(8): # head
        u=r/7; z=.95-1.9*u; ring=math.sqrt(max(0,1-z*z)); m=max(6,int(22*ring))
        for k in range(m): a=(k+.5*(r%2))/m*6.283; n=np.array([math.sin(a)*ring,math.cos(a)*ring,z]); p=np.array([0,.085,.315])+n*np.array([.128,.120,.112]); feather(p,(n[0]*.5,n[1]*.5,-1),n,.068,.022,.12,3)
    for k in range(9): feather((.012*(k-4),-.02,-.24),(.075*(k-4),-.06,-1),(0,1,0),.24,.034,.05,4) # tail
    nb=len(v)
    body=(np.array(v),list(f),list(uv)); v,f,uv=[],[],[]
    return body
b_=owl()
def wing(): # right wing along +X, hinge at origin
    v,f,uv=[],[],[]
    def fe(p,d,L,Wd,cv,y): 
        d=np.array(d,float);d/=np.linalg.norm(d); n=np.array([0,1.,0]); s=np.cross(d,n); b0=len(v)
        for i in range(7):
            t=i/6; w=max(.002,Wd*math.sin(min(1,t*1.6+.15)*math.pi*.5)*(1-max(0,t-.75)**2*11)); c=np.array(p)+d*L*t-n*(cv*L*t*t-y)
            for q in(-1,0,1): v.append(c+s*w*q-n*abs(q)*Wd*.14); uv.append(((q+1)/2,t))
        for i in range(6):
            for q in(0,1): a=b0+i*3+q; f.append((a,a+1,a+4,a+3))
    for k in range(10): u=k/9; fe((.42+.10*u,0,.05-.03*u),(.25+1.5*u,0,-1.05+.75*u),.46-.05*abs(u-.6),.036,.10,-.002*k)
    for k in range(12): u=k/11; fe((.05+.37*u,0,.03+.02*u),(.06+.18*u,0,-1),.30+.04*u,.038,.12,.004)
    for row,(ln,wd,yy) in enumerate(((.17,.030,.010),(.11,.024,.017),(.075,.020,.023))):
        for k in range(18-row): u=k/(17-row); fe((.03+.50*u,0,.055+.02*u-row*-.012),(.12+.55*u*u,0,-1),ln*(1-.25*u),wd,.12,yy)
    return np.array(v),f,uv
def addq(name,v,f,uv):
    m=bpy.data.meshes.new(name); m.from_pydata([(p[0],-p[2],p[1]) for p in v],[],[list(q) for q in f]); m.update(); l=m.uv_layers.new(name='UVMap'); li=np.empty(len(m.loops),np.int32); m.loops.foreach_get('vertex_index',li); l.data.foreach_set('uv',np.array(uv)[li].astype(np.float32).ravel()); m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool)); o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o); OUT.append(o); print(name,len(f))
addq('owl_body',*b_); addq('owl_wing',*wing())
X,Y,Z,h,lo=grid((-.2,-.2,-.35),(.2,.28,.52),.014); D=ell(X,Y,Z,(0,0,0),(.150,.160,.29)); D=smin(D,ell(X,Y,Z,(0,.085,.315),(.122,.114,.106)),.05); D=smax(D,-ell(abs(X),Y,Z,(.052,.105,.435),(.046,.046,.028)),.012); D=np.minimum(D,np.sqrt((abs(X)-.050)**2+(Y-.105)**2+(Z-.400)**2)-.026); D=smin(D,cap(X,Y,Z,(0,.085,.41),(0,.045,.455),.020,.004),.012); D=smin(D,cap(abs(X),Y,Z,(.06,.18,.33),(.10,.27,.30),.026,.004),.02); mesh(D,h,lo,'owl_core',2600)
for o in OUT: o['k']=1
bpy.ops.wm.save_as_mainfile(filepath='/tmp/fxm.blend')
print('PIECES',len(OUT))
