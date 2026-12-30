"""Offline maps: hydraulically eroded coastline, ray-marched skies, travertine, flagstones, foliage. python3 env_maps.py [terrain] [sky] [stone] [leaf]"""
import sys,math,os,numpy as np,numba as nb
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
import tex
O='/home/claude/aftertide/public/env/'; os.makedirs(O,exist_ok=True); W=sys.argv[1:] or['terrain','sky','stone','leaf']
def web(a,f,q=85): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(O+f,quality=q,method=5)
def grad2(n,cells,seed):
    r=np.random.default_rng(seed); a=r.random((cells+1,cells+1))*2*np.pi; g=np.stack([np.cos(a),np.sin(a)],-1); t=np.linspace(0,cells,n,endpoint=False); i=t.astype(int); f=t-i; u=f*f*f*(f*(f*6-15)+10)
    d=lambda a_,b_:g[i+a_][:,i+b_,1]*(f-a_)[:,None]+g[i+a_][:,i+b_,0]*(f-b_)[None]
    return ((d(0,0)*(1-u[None])+d(0,1)*u[None])*(1-u[:,None])+(d(1,0)*(1-u[None])+d(1,1)*u[None])*u[:,None])
def fb(n,c,seed,o=6,ridge=False):
    s=0;a=1;t=0
    for k in range(o):
        if c*2**k>n//2: break
        v=grad2(n,c*2**k,seed+k)*1.5; v=1-abs(v)*2 if ridge else v; s=s+v*a;t+=a;a*=.5
    return s/t
@nb.njit(cache=True)
def erode(h,n,seed,cs,maxlife=48,rad=2,sea=-9.0):
    np.random.seed(seed); N=h.shape[0]; dep=np.zeros_like(h)
    for d in range(n):
        x=np.random.random()*(N-3)+1;y=np.random.random()*(N-3)+1;dx=0.;dy=0.;sp=1.;wa=1.;se=0.
        for l in range(maxlife):
            i=int(x);j=int(y);u=x-i;v=y-j
            a=h[j,i];b=h[j,i+1];c=h[j+1,i];e=h[j+1,i+1]
            gx=(b-a)*(1-v)+(e-c)*v;gy=(c-a)*(1-u)+(e-b)*u;h0=a*(1-u)*(1-v)+b*u*(1-v)+c*(1-u)*v+e*u*v
            if h0<sea-3: break
            dx=dx*.08-gx*.92;dy=dy*.08-gy*.92;q=math.sqrt(dx*dx+dy*dy)
            if q<1e-6: break
            dx/=q;dy/=q;x2=x+dx;y2=y+dy
            if x2<1 or y2<1 or x2>N-3 or y2>N-3: break
            i2=int(x2);j2=int(y2);u2=x2-i2;v2=y2-j2;h1=h[j2,i2]*(1-u2)*(1-v2)+h[j2,i2+1]*u2*(1-v2)+h[j2+1,i2]*(1-u2)*v2+h[j2+1,i2+1]*u2*v2
            dh=h1-h0; cap=max(-dh/cs,.01)*sp*wa*5.*cs
            if se>cap or dh>0:
                am=min(dh,se) if dh>0 else (se-cap)*.3; se-=am
                for jj,ii,w in((j,i,(1-u)*(1-v)),(j,i+1,u*(1-v)),(j+1,i,(1-u)*v),(j+1,i+1,u*v)): h[jj,ii]+=am*w;dep[jj,ii]+=am*w
            else:
                am=min((cap-se)*.3,-dh); ws=0.
                for jj in range(j-rad,j+rad+1):
                    for ii in range(i-rad,i+rad+1):
                        if 0<=jj<N and 0<=ii<N: ws+=max(0.,rad+.5-math.sqrt((jj-y)**2+(ii-x)**2))
                for jj in range(j-rad,j+rad+1):
                    for ii in range(i-rad,i+rad+1):
                        if 0<=jj<N and 0<=ii<N: h[jj,ii]-=am*max(0.,rad+.5-math.sqrt((jj-y)**2+(ii-x)**2))/ws
                se+=am
            sp=math.sqrt(max(.0,sp*sp-dh*4./cs*.25+.0));sp=min(sp,4.);wa*=.985;x=x2;y=y2
    return dep
def thermal(h,cs,it=20,tal=1.2):
    for _ in range(it):
        for ax in(0,1):
            d=np.diff(h,axis=ax); ex=np.sign(d)*np.maximum(abs(d)-tal*cs,0)*.22
            if ax==0: h[:-1]+=ex;h[1:]-=ex
            else: h[:,:-1]+=ex;h[:,1:]-=ex
    return h
def enc(h,lo,hi,f):
    v=np.clip((h-lo)/(hi-lo),0,1)*65535; v=np.round(v).astype(int); Image.fromarray(np.stack([v>>8,v&255,0*v],-1).astype('u1')).save(O+f,optimize=True)
SEA=-9.
if 'terrain' in W:
    N=1024;S=1400.;cs=S/N; t=(np.arange(N)+.5)/N*S-S/2; X,Z=np.meshgrid(t,t); D=np.hypot(X,Z); A=np.arctan2(X,-Z) # 0 = north (-Z)
    warp=fb(N,5,1)*90; warp2=fb(N,5,40)*90; coast=235+fb(N,7,7)*85+np.clip(abs(A)-1.75,0,9)*620; m=(np.hypot(X+warp,Z+warp2)-coast)/110; 
    base=1/(1+np.exp(-m*2.2)); inland=np.clip((D-coast)/420,0,1.2)
    rid=fb(N,4,20,7,True); hills=fb(N,8,60,6); h=-46+base*46+base*(9+inland**1.25*170*(.45+.55*np.clip(rid*.8+.35,0,1.3))+hills*26*(.25+inland))
    li=np.hypot(X-215,Z-165); isl=np.exp(-(li/38)**4)*26*(1+hills*.5); h=np.maximum(h,-46+0*h); h+=np.clip(isl*2.35,0,99)*(m<0)
    for cx,cz,r,a in((-150,120,16,58),(-128,150,9,54),(120,-150,14,56),(60,210,8,53),(-240,40,20,60)): h+=np.exp(-(np.hypot(X-cx,Z-cz)/r)**4)*a*(1+hills*.35)*(m<.3)
    h=h.astype(np.float64); print('erode',h.min(),h.max()); d=erode(h,420000,3,cs); h=thermal(h,cs,25,1.15); d2=erode(h,160000,9,cs)
    pl=np.exp(-(np.hypot(X-0,Z-0)/70)**6); h=h*(1-pl)+(-30)*pl
    # building terraces: town, temples
    sites=dict(town=(200,-240,46),temple1=(-215,-265,24),temple2=(60,-395,26),temple3=(330,-250,22),light=(215,165,9))
    st={}
    for k,(x,z,r) in sites.items():
        q=np.hypot(X-x,Z-z); 
        if k=='town': lv=-5.5; w=np.exp(-(q/r)**4)*.0; hh=float(ndi.map_coordinates(h,[[(z+S/2)/cs],[(x+S/2)/cs]],order=1)[0]); st[k]=(x,z,hh); continue
        hh=float(np.percentile(h[q<r*.7],70)); w=np.clip(1.6-q/r*1.2,0,1); w=w*w*(3-2*w); h=h*(1-w)+hh*w; st[k]=(x,z,hh)
    print(st); sl=np.hypot(*np.gradient(h,cs)); flow=np.clip(ndi.gaussian_filter(d+d2,1),0,None); flow=flow/np.percentile(flow,99)
    enc(h,-50,250,'height_far.png'); web(np.stack([np.clip(sl/1.6,0,1),np.clip(flow,0,1),np.clip((h-SEA)/200,0,1)],-1),'mask_far.webp',80)
    np.save('/tmp/hfar.npy',h); import json; json.dump({k:[float(q) for q in v] for k,v in st.items()},open('/tmp/sites.json','w'))
    # arena island at fine resolution
    M=512;S2=128.;c2=S2/M; t=(np.arange(M)+.5)/M*S2-S2/2; X,Z=np.meshgrid(t,t); D=np.hypot(X,Z); n1=fb(M,5,70);n2=fb(M,14,80,5,True); rr=33+n1*13+4*np.sin(np.arctan2(Z,X)*3+1)
    k=np.clip((rr-D)/7.5,-1.2,1); top=np.clip((D-21)/12,0,1)*(n1*3.2-.6); cl=np.where(k>0,1-(1-np.clip(k,0,1))**2.6,k*1.0); h=-13+cl*13+top*(k>0)+n2*1.9*np.clip(1-abs(k-.25)*1.2,0,1)
    h=np.where(D<21.5,-.12,h); w=np.clip((D-20.6)/2.5,0,1); h=h*w-.12*(1-w); h=np.where(k<-.3,np.maximum(-24,-13+(k)*16),h)
    h0=h.copy(); d=erode(h,60000,5,c2,40,2); h=thermal(h,c2,8,2.4); h=h*w-.12*(1-w); sl=np.hypot(*np.gradient(h,c2)); enc(h,-26,10,'height_isle.png'); web(np.stack([np.clip(sl/2.2,0,1),np.clip(ndi.gaussian_filter(d,1)*6,0,1),np.clip((h-SEA)/12,0,1)],-1),'mask_isle.webp',80); np.save('/tmp/hisle.npy',h)
    s=lambda a:Image.fromarray(((a-a.min())/np.ptp(a)*255).astype('u1')).resize((600,600)); ly=lambda h,c:np.clip(.5-np.gradient(h,c,axis=1)*.4-np.gradient(h,c,axis=0)*.3,0,1)*(h>SEA)+.1*(h<=SEA); o=Image.new('L',(1200,600)); o.paste(s(ly(np.load('/tmp/hfar.npy'),cs)),(0,0)); o.paste(s(ly(h,c2)),(600,0)); o.save('/tmp/terr.png')
# ------------------------------------------------------------------ skies
@nb.njit(cache=True,fastmath=True)
def samp(t,x,y,z):
    n=t.shape[0]; i=int(math.floor(x));j=int(math.floor(y));k=int(math.floor(z));u=x-i;v=y-j;w=z-k;i%=n;j%=n;k%=n;a=(i+1)%n;b=(j+1)%n;c=(k+1)%n
    return ((t[i,j,k]*(1-u)+t[a,j,k]*u)*(1-v)+(t[i,b,k]*(1-u)+t[a,b,k]*u)*v)*(1-w)+((t[i,j,c]*(1-u)+t[a,j,c]*u)*(1-v)+(t[i,b,c]*(1-u)+t[a,b,c]*u)*v)*w
@nb.njit(cache=True,fastmath=True)
def dens(t,p,x,y,z,det):
    lo,hi,cov,sc=p[0],p[1],p[2],p[3]; f=(y-lo)/(hi-lo)
    if f<=0 or f>=1: return 0.
    b=samp(t,x*sc,y*sc*1.3,z*sc); big=samp(t,x*sc*.23+9,3.3,z*sc*.23+5); g=min(1.,f/.12)*min(1.,(1-f)/.55); cv=cov+(big-.5)*1.1*p[5]
    d=b*.72+.28*samp(t,x*sc*3.1,y*sc*3.1,z*sc*3.1); d=(d-(1-cv*g))
    if d<=0: return 0.
    if det: d-=(1-samp(t,x*sc*8.3,y*sc*8.3,z*sc*8.3))*.16*(1-min(1.,d*2.5))
    return max(0.,d)*p[4]
@nb.njit(parallel=True,cache=True,fastmath=True)
def march(t,W_,H_,p,sun,suncol,amb1,amb2,zen,hor,glow,steps):
    out=np.zeros((H_,W_,3),np.float32)
    for yy in nb.prange(H_):
        el=(1-(yy+.5)/H_); el=el**1.5*math.pi/2; sy=math.sin(el);cy=math.cos(el)
        for xx in range(W_):
            az=(xx+.5)/W_*2*math.pi-math.pi; dx=math.sin(az)*cy;dz=math.cos(az)*cy;dy=sy; mu=dx*sun[0]+dy*sun[1]+dz*sun[2]
            hz=math.exp(-dy*p[6]); g1=max(0.,mu)**6;g2=max(0.,mu)**64
            sk=np.zeros(3)
            for c in range(3): sk[c]=zen[c]*(1-hz)+hor[c]*hz+glow[c]*(g1*.35*(.25+.75*hz)+g2*.8)
            T=1.;L=np.zeros(3)
            if dy>.012:
                a=p[0]/dy;b=p[1]/dy
                if a<42.:
                    b=min(b,a+14.); st=(b-a)/steps; jit=((xx*73856093)^(yy*19349663))%997/997.; ph=.62*(1-.55**2)/(1+.55**2-1.1*mu)**1.5*.5+.38*(1-.2**2)/(1+.2**2+.4*mu)**1.5+.5*(max(0.,mu)**24)
                    for s in range(steps):
                        r=a+(s+jit)*st; x=dx*r;y=dy*r;z=dz*r; d=dens(t,p,x+20,y,z+31,True)
                        if d>.003:
                            od=0.; q=.10
                            for l in range(6): od+=dens(t,p,x+20+sun[0]*q,y+sun[1]*q,z+31+sun[2]*q,False)*q*.9; q*=1.65
                            be=math.exp(-od*1.0)*.72+math.exp(-od*.22)*.28; pw=1-math.exp(-d*2.4)*.75; f=(y-p[0])/(p[1]-p[0]); tr=math.exp(-d*st*1.0)
                            for c in range(3): L[c]+=T*(1-tr)*(suncol[c]*be*ph*pw*1.6+amb1[c]*f+amb2[c]*(1-f))
                            T*=tr
                            if T<.01: break
                    fd=math.exp(-a*p[7]); 
                    for c in range(3): L[c]=L[c]*fd+sk[c]*(1-T)*(1-fd)
            for c in range(3): out[yy,xx,c]=sk[c]*T+L[c]
    return out
if 'sky' in W:
    r=np.random.default_rng(12); n=96; t=np.zeros((n,n,n),np.float32)
    g=np.stack(np.meshgrid(*[np.arange(n)]*3,indexing='ij'),-1).reshape(-1,3)/n; from scipy.spatial import cKDTree
    a=.6
    for c,s in((60,1),(420,2),(2600,3)): p=np.random.default_rng(s).random((c,3)); d,_=cKDTree(p,boxsize=1).query(g); d=d/np.percentile(d,97); t+=(a*(1-np.clip(d,0,1.1))).reshape(n,n,n).astype(np.float32); a*=.5
    pn=0;a=1
    for k,c in enumerate((6,12,24)): z=np.random.default_rng(50+k).random((c,c,c)); pn=pn+a*ndi.zoom(np.pad(z,2,mode='wrap'),n/c,order=3)[2*n//c:2*n//c+n,2*n//c:2*n//c+n,2*n//c:2*n//c+n]; a*=.5
    pn=(pn-pn.min())/np.ptp(pn); t=(t-t.min())/np.ptp(t); t=np.clip(t*.62+pn*.52,0,1.1).astype(np.float32); t=(t-t.mean())/t.std()*.16+.5; t=t.astype(np.float32)
    A3=lambda *x:np.array(x,np.float64)
    def sd(az,el): return A3(math.sin(az)*math.cos(el),math.sin(el),math.cos(az)*math.cos(el))
    # p: base km, top km, coverage, scale, density, big variation, horizon falloff, aerial fade
    SK=dict(sunset=(A3(1.5,3.6,.60,5.2,9.,.75,4.2,.045),sd(math.radians(152),math.radians(20)),A3(5.4,2.75,1.15),A3(.38,.40,.58),A3(.42,.27,.30),A3(.085,.16,.36),A3(1.05,.56,.33),A3(2.6,1.05,.32)),
     storm=(A3(1.0,4.2,.88,4.0,13.,.5,3.0,.05),sd(math.radians(150),math.radians(38)),A3(.95,1.02,1.15),A3(.20,.235,.29),A3(.055,.068,.088),A3(.10,.13,.18),A3(.34,.38,.43),A3(.12,.13,.15)),
     moon=(A3(1.6,3.2,.52,6.0,8.,.8,3.6,.05),sd(math.radians(150),math.radians(32)),A3(.62,.74,1.05),A3(.030,.042,.085),A3(.016,.022,.045),A3(.008,.016,.050),A3(.045,.075,.14),A3(.10,.13,.20)))
    H_=560;W_=2048; V=[]
    for k,(p,s,sc,a1,a2,z,ho,gl) in SK.items():
        im=march(t,W_,H_,p,s,sc,a1,a2,z,ho,gl,72); im=np.maximum(im,0)
        if k=='moon':
            rs=np.random.default_rng(5); star=np.zeros((H_,W_)); el=np.linspace(1,0,H_)
            for _ in range(2600): star[rs.integers(0,int(H_*.93)),rs.integers(0,W_)]+=rs.random()**5*1.5+.05
            cl=np.clip(1-(im.mean(-1)-.02)*14,0,1); im+=(ndi.gaussian_filter(star,.55)*2.2*cl*np.clip((el*3),0,1)[:,None])[...,None]*np.array([.9,.95,1.1])
        sc_=dict(sunset=1.,storm=.6,moon=.35)[k]; e=np.sqrt(im/(im+sc_)); e+=(np.random.default_rng(1).random(e.shape)-.5)/255; web(e,f'sky_{k}.webp',93); print(k,im.max(),im.mean((0,1)),flush=True); V.append(im)
    o=np.concatenate([np.clip(tex.srgb(np.clip(v*k_/(1+v*k_*.6),0,1)),0,1) for v,k_ in zip(V,(1.,1.6,6))],0); Image.fromarray((o*255).astype('u1')).resize((1536,1260)).save('/tmp/sky.jpg',quality=90)
if 'stone' in W:
    gk=np.asarray(Image.open(O+'gravel_c.webp').convert('RGB'),np.float32)/255; gn=np.asarray(Image.open(O+'gravel_n.webp').convert('RGB'),np.float32)/255 # run env_photo.py first
    # plaza: 40 m square, rings of flagstones, inlaid medallion
    n=4096;R=20.5; t=((np.arange(n)+.5)/n*2-1)*R; X,Z=np.meshgrid(t,t); X=X.astype(np.float32);Z=Z.astype(np.float32); r=np.hypot(X,Z);a=np.arctan2(Z,X); rs=np.random.default_rng(9)
    edges=[0,.55,1.5,2.6,2.95,4.1,5.3,5.65,6.8,7.95,9.1,10.25,11.4,12.0,13.2,14.4,15.6,16.8,17.35,18.6,19.9,22]; h=np.zeros((n,n),np.float32);tone=np.zeros((n,n),np.float32);joint=np.zeros((n,n),np.float32);kind=np.zeros((n,n),np.uint8); tint=np.zeros((n,n),np.float32)
    wob=((ndi.zoom(rs.random((130,130)),n/130,order=1)[:n,:n]-.5)*.05).astype(np.float32); r2=r+wob
    for i in range(len(edges)-1):
        e0,e1=edges[i],edges[i+1]; m=(r2>=e0)&(r2<e1); mid=(e0+e1)/2; thin=(e1-e0)<.62 and i>0
        ns=1 if i==0 else int(round(2*math.pi*mid/(1.35 if not thin else .62))); u=(a[m]/(2*np.pi)+.5)*ns+rs.random()+ (wob[m]*6/ mid); s=np.floor(u).astype(int)%ns; f=u-np.floor(u); 
        dj=np.minimum(np.minimum(r2[m]-e0,e1-r2[m]),np.minimum(f,1-f)*2*math.pi*r2[m]/ns if ns>1 else 9.); tl=rs.random(ns); lv=rs.normal(0,.006,ns); tx=rs.normal(0,.010,ns);tz=rs.normal(0,.010,ns)
        joint[m]=dj; tone[m]=tl[s]; h[m]=lv[s]+(f-.5)*tx[s]+((r2[m]-mid)/(e1-e0))*tz[s]; kind[m]=1 if thin else 0; tint[m]=rs.random(ns)[s]
    chip=ndi.zoom(rs.random((900,900)).astype(np.float32),n/900,order=1)[:n,:n]; j=np.clip((joint-.004-chip*.013)/.016,0,1); jw=np.clip((joint-.01)/.06,0,1); wear=tex.noise(n,900,21,5); wear2=tex.noise(n,260,22,5); mo=np.clip((1-jw)*.8+(wear-.56)*2.6+(wear2-.5)*1.2-(.50-.018*r),0,1)*np.clip(r/9-.1,.25,1); 
    cr=np.zeros((n//2,n//2),np.uint8); im=Image.fromarray(cr); d=ImageDraw.Draw(im)
    for _ in range(150):
        an=rs.random()*6.28; q=math.sqrt(rs.random())*n*.24; x=n//4+math.cos(an)*q;y=n//4+math.sin(an)*q; an=rs.random()*6.28
        for k in range(rs.integers(6,30)): x2=x+math.cos(an)*14;y2=y+math.sin(an)*14; d.line([(x,y),(x2,y2)],fill=int(rs.integers(140,255)),width=int(rs.integers(1,3))); x,y=x2,y2; an+=rs.normal(0,.55)
    crk=ndi.zoom(ndi.gaussian_filter(np.asarray(im,np.float32)/255,.5),2,order=1)[:n,:n]
    # medallion inlay: sixteen-ray wave rose and a running-wave ring in serpentine and porphyry
    ray=np.clip(1-abs(((a/(2*np.pi)*16)%1)-.5)*2/np.clip(1.12-r/2.55,.02,1),0,1); inl=((ray>.32)&(r<2.45)&(r>.6)); inl2=((a/(2*np.pi)*8)%1<.5)&inl
    u=(a/(2*np.pi)*44)%1; rr=(r-5.32)/.32; wave=(rr>.08)&(rr<.92)&(rr<.35+.5*np.exp(-((u-.42)/.22)**2)-.18*np.exp(-((u-.75)/.12)**2)); u=(a/(2*np.pi)*64)%1; rr=(r-11.42)/.56; mk=((rr>.05)&(rr<.16))|((rr>.84)&(rr<.95))|((rr>.3)&(rr<.7)&(abs(u-.5)+abs(rr-.5)*.7<.30)); u=(a/(2*np.pi)*90)%1; rr=(r-16.85)/.46; bk=(rr>.12)&(rr<.88)&(u<.5)
    st_=np.asarray(Image.open(O+'stone_c.webp').convert('RGB'),np.float32)/255; st_=tex.lin(st_); reps=0; fade=np.clip((wear2-.40)*2.6+(tex.noise(n,120,77,4)-.5)*1.6,.06,.72); C0=None
    ux=((X/1.7*1024+tone*4000)%1024).astype(int);uz=((Z/1.7*1024+tint*4000)%1024).astype(int); sw=tint>.5; c=np.where(sw[...,None],st_[uz,ux],st_[ux,uz]); del ux,uz
    c=c*(.80+.36*tone[...,None])*(1+np.stack([(tint-.5)*.10,0*tint,(.5-tint)*.12],-1)); g=(.7+.6*wear2)[...,None]
    c0=c.copy()
    c=np.where((kind==1)[...,None],c*np.array([.80,.72,.66]),c); c=np.where(inl[...,None],np.array([.085,.15,.115])*g,c); c=np.where(inl2[...,None],np.array([.20,.055,.05])*g,c); c=np.where((wave|bk)[...,None],np.array([.075,.12,.10])*g,c); c=np.where(mk[...,None],np.array([.20,.07,.06])*g,c)
    c=c0+(c-c0)*np.where((kind==1)&~(wave|mk|bk),.8,fade)[...,None]; del c0
    dt=np.clip((1-j)*1.0+crk*.8,0,1)[...,None]; c=c*(1-dt*.80)+np.array([.06,.05,.036])*dt*.4; c*=(.86+.14*jw)[...,None]; gt=tex.lin(ndi.zoom(gk[...,:3],(1,1,1))); gx=((X/3*1024)%1024).astype(int);gz=((Z/3*1024)%1024).astype(int); c=c*(1-mo[...,None]*.88)+gt[gz,gx]*np.array([.92,.92,.80])*mo[...,None]*.88
    c*=(1-.30*np.clip(wear-.5,0,1)*2)[...,None]; web(tex.srgb(c),'floor_c.webp',84); del c
    pol=(tex.noise(n,14,30,3)-.5)*.0016; hh=(h+j*.014-crk*.010+mo*.010*(.5+tex.noise(n,10,31,2))+pol).astype(np.float32); nm=tex.height_normal(hh,2*R/n,1.0); rg=np.clip(.56+.18*(1-j)+.42*mo+(wear2-.5)*.35-.10*(inl|wave|mk|bk),.18,1); web(np.stack([nm[...,0],nm[...,1],rg],-1),'floor_n.webp',78); print('floor')
if 'leaf' in W:
    rs=np.random.default_rng(2); n=1024; im=Image.new('RGBA',(n*2,n*2),(60,70,40,0)); d=ImageDraw.Draw(im)
    def cyp(ox,oy):
        for _ in range(900):
            t=rs.random()**.8; y=oy+n-20-t*(n-60); w=(1-t)**.6*n*.36*min(1,t*7+.35); x=ox+n/2+rs.normal(0,.45)*w; an=-math.pi/2+(x-ox-n/2)/w*.8+rs.normal(0,.3); l=rs.uniform(40,95); g=rs.uniform(.45,1.1); c=(int(44*g),int(66*g),int(34*g),255)
            for k in range(9): f=k/8; px=x+math.cos(an)*l*f;py=y+math.sin(an)*l*f; q=(1-f)*9+2; d.ellipse([px-q*.5,py-q,px+q*.5,py+q],fill=c); s=rs.choice([-1,1]); d.line([(px,py),(px+math.cos(an+s*.7)*18,py+math.sin(an+s*.7)*18)],fill=c,width=5)
    def olive(ox,oy):
        for _ in range(95): # many fine twigs with narrow silver-green leaves
            q0=rs.random()**.6*n*.30; a0=rs.random()*6.28; x,y=ox+n/2+math.cos(a0)*q0,oy+n/2+math.sin(a0)*q0; an=a0+rs.normal(0,.7)
            for k in range(20):
                x+=math.cos(an)*9;y+=math.sin(an)*9;an+=rs.normal(0,.16)
                if math.hypot(x-ox-n/2,y-oy-n/2)>n*.465: break
                d.line([(x,y),(x-math.cos(an)*9,y-math.sin(an)*9)],fill=(74,64,50,255),width=3)
                for s in(-1,1):
                    a2=an+s*rs.uniform(.45,1.0); l=rs.uniform(20,34); g=rs.uniform(.55,1.2); sil=rs.random()<.33; c=(int((132 if sil else 84)*g),int((142 if sil else 99)*g),int((116 if sil else 60)*g),255); px,py=x+math.cos(a2)*l,y+math.sin(a2)*l; q=(-math.sin(a2)*3.4,math.cos(a2)*3.4); mx,my=(x+px)/2,(y+py)/2; d.polygon([(x,y),(mx+q[0],my+q[1]),(px,py),(mx-q[0],my-q[1])],fill=c)
    def pine(ox,oy):
        for _ in range(60):
            an0=rs.random()*6.28; q=rs.random()**.5*n*.32; x=ox+n/2+math.cos(an0)*q;y=oy+n/2+math.sin(an0)*q; 
            for k in range(70): an=rs.random()*6.28; l=rs.uniform(50,110); g=rs.uniform(.55,1.15); d.line([(x,y),(x+math.cos(an)*l,y+math.sin(an)*l)],fill=(int(62*g),int(88*g),int(42*g),255),width=3)
    def grass(ox,oy):
        for i in range(130):
            x=ox+rs.uniform(.12,.88)*n; L=rs.uniform(.35,.95)*n; b=rs.normal(0,.22)*L; g=rs.uniform(.6,1.2); dry=rs.random()<.4; c0=np.array((150,138,84) if dry else (92,112,48))*g; w=rs.uniform(7,15); p=[(x+b*(k/10)**2,oy+n-L*k/10) for k in range(11)]
            for k in range(10): f=k/10; q=w*(1-f)+1; q2=w*(1-(k+1)/10)+1; c=tuple(int(v*(.45+.65*f)) for v in c0)+(255,); d.polygon([(p[k][0]-q,p[k][1]),(p[k][0]+q,p[k][1]),(p[k+1][0]+q2,p[k+1][1]),(p[k+1][0]-q2,p[k+1][1])],fill=c)
    cyp(0,0);olive(n,0);pine(0,n);grass(n,n); a=np.asarray(im).copy(); al=a[...,3]>0; idx=ndi.distance_transform_edt(~al,return_distances=False,return_indices=True); rgb=a[...,:3][idx[0],idx[1]]; o=Image.fromarray(np.dstack([rgb,a[...,3]])).resize((n,n),Image.LANCZOS); o.save(O+'foliage.webp',quality=86,method=5); b=Image.new('RGB',(n,n),(140,170,200)); b.paste(o,(0,0),o); b.save('/tmp/leaf.jpg')
    # linen / wool weave for the simulated cloth
    n=512; yy,xx=np.mgrid[0:n,0:n]; f=2*np.pi/8; we=np.where(((xx//4+yy//4)%2)==0,np.sin(xx*f)**2,np.sin(yy*f)**2); nn=tex.noise(n,60,4); h=we*.0004+(nn-.5)*.0016; nm=tex.height_normal(h.astype(np.float32),.35/n,1); web(np.stack([nm[...,0],nm[...,1],.75+.25*(we*.5+nn*.5)],-1),'cloth_n.webp',86)
