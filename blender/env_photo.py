"""Photo-scanned CC0 sources (Poly Haven, cgbookcase) -> game maps. Writes public/env/*.webp. Usage: env_photo.py [surf] [sky]"""
import sys,numpy as np,cv2,math,scipy.ndimage as ndi
from PIL import Image
sys.path.insert(0,__file__.rsplit('/',1)[0]); import tex
O=__file__.rsplit('/',2)[0]+'/public/env/'; G='/home/claude/src_assets/gh/'; PC=G+'playcanvas_engine/examples/assets/textures/'; FI=G+'google_filament/third_party/'
W=sys.argv[1:] or ['surf','sky']
def rd(p,n=1024): a=np.asarray(Image.open(p).convert('RGB').resize((n,n),Image.LANCZOS),np.float32)/255; return a
def web(a,f,q=88): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(O+f,quality=q,method=6)
gb=lambda a,s:np.stack([ndi.gaussian_filter(a[...,i],s,mode='wrap') for i in range(a.shape[2])],-1)
L=lambda a:(a*np.array([.2126,.7152,.0722])).sum(-1,keepdims=True)
def flat(c,s,k): # take out the big light/dark patches so the tile never shows
    l=gb(c,s); return c*(L(c).mean()/np.maximum(L(l),.01))**k
def recol(c,mean,sat): # keep the photographed contrast, move the hue
    l=L(c); q=l+(c-l)*sat; q=q/q.mean((0,1)); return q*np.array(mean)
def nrm(p,rough,n=1024,k=1): a=rd(p,n)*2-1; a[...,:2]*=k; return np.stack([a[...,0]*.5+.5,a[...,1]*.5+.5,np.clip(rough,0,1)],-1)
if 'surf' in W:
    T=PC+'terrain/'
    rf=tex.lin(rd(T+'rock_face_03_diff_1k.jpg')); d=flat(rf,70,.85)
    l=L(d)/L(d).mean(); hp=l/gb(l,14)
    # pale weathered limestone: scanned rock relief and grain, desaturated, with iron staining kept
    c=recol(d,[.56,.505,.425],.55)*np.clip(hp,.4,1.5)**.35; c=c**.80*(np.array([.56,.505,.425])**.20); web(tex.srgb(c),'stone_c.webp',90)
    web(nrm(T+'rock_face_03_nor_1k.jpg',.74-.30*(l[...,0]-1)*.6),'stone_n.webp',90)
    c=recol(flat(rf,90,.7),[.36,.325,.275],.7); web(tex.srgb(c),'rock_c.webp',88); web(nrm(T+'rock_face_03_nor_1k.jpg',.86-.2*(l[...,0]-1)),'rock_n.webp',88)
    g=tex.lin(rd(T+'sparse_grass_diff_1k.jpg')); g=flat(g,60,.6); web(tex.srgb(recol(g,[.165,.150,.075],.85)),'turf_c.webp',86); web(nrm(T+'sparse_grass_nor_1k.jpg',.92+0*g[...,0]),'turf_n.webp',86)
    a=tex.lin(rd(T+'aerial_rocks_02_diff_1k.jpg')); a=flat(a,110,.5); a=a*np.array([1.12,1.0,1.25]); web(tex.srgb(recol(a,[.235,.215,.155],.62)),'cliff_c.webp',88); web(nrm(T+'aerial_rocks_02_nor_1k.jpg',.88+0*a[...,0]),'cliff_n.webp',86)
    a=tex.lin(rd(T+'aerial_grass_rock_diff_1k.jpg')); a=flat(a,110,.6); web(tex.srgb(recol(a,[.150,.155,.070],.60)),'mead_c.webp',86)
    c=tex.lin(rd(FI+'textures/Sandy_gravel_01/Sandy_gravel_01_Color.png')); r=rd(FI+'textures/Sandy_gravel_01/Sandy_gravel_01_Roughness.png')[...,0]; ao=rd(FI+'textures/Sandy_gravel_01/Sandy_gravel_01_AO.png')[...,:1]; web(tex.srgb(recol(flat(c,80,.7)*ao,[.30,.235,.165],.9)),'gravel_c.webp',86); web(nrm(FI+'textures/Sandy_gravel_01/Sandy_gravel_01_Normal.png',r),'gravel_n.webp',86)
    # worn metal: dent and scratch normals, tarnish mask, roughness
    M=FI+'textures/Dirty_gold_01/Dirty_gold_01_'; c=L(tex.lin(rd(M+'Color.png')))[...,0]; t=np.clip((c.mean()*.86-c)/(c.mean()*.7),0,1); r=rd(M+'Roughness.png')[...,0]; n=rd(M+'Normal.png'); web(np.stack([n[...,0],n[...,1],np.clip(r*.62+.38*t,0,1)],-1),'metal_n.webp',88); print('surf',t.mean(),r.mean())
if 'sky' in W:
    H_,W_=1120,4096
    def sky(p,k,az,elmin,gain,sharp,post=None,flip=False):
        a=cv2.imread(p,-1)[...,::-1].astype(np.float32); 
        if 'fire' in p: # paint the street lamps out of the photograph
            y0,y1=int(a.shape[0]*.28),int(a.shape[0]*.46); b=np.log(np.maximum(a[y0:y1],1e-4)); lo_=b.min(); sc=255/(b.max()-lo_); q=np.clip((b-lo_)*sc,0,255).astype('u1'); g=q.mean(-1); m=((cv2.morphologyEx(g.astype(np.float32),cv2.MORPH_CLOSE,np.ones((3,25)))-g)>9).astype('u1'); m=cv2.dilate(m,np.ones((7,7))); q=cv2.inpaint(q,m,9,cv2.INPAINT_TELEA); a=a.copy(); r=np.exp(q.astype(np.float32)/sc+lo_); a[y0:y1]=np.where(m[...,None]>0,r,a[y0:y1])
        if flip:a=a[:,::-1]
        a=np.clip(a,1e-4,np.percentile(L(a),50)*150); h,w=a.shape[:2]; lum=L(a)[...,0]; su=ndi.gaussian_filter(np.minimum(lum,200)[:h//2],w/200); sx=np.unravel_index(su.argmax(),su.shape)[1]/w; 
        v=1-(np.arange(H_)+.5)/H_; el=np.pi/2*v**1.5; u=((np.arange(W_)+.5)/W_-(az/360+.5)+sx)%1
        em=np.radians(elmin(((u-sx+.5)%1)-.5)); E=em[None]+el[:,None]*(np.pi/2-em[None])/(np.pi/2)
        my=((.5-E/np.pi)*h-.5).astype(np.float32); mx=np.broadcast_to((u*w)[None],my.shape).astype(np.float32); lg=np.log(np.maximum(a,1e-4)); lg=np.concatenate([lg[:,-8:],lg,lg[:,:8]],1)
        o=cv2.remap(lg,mx+7.5,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
        if 'umhlanga' in p: # the beach-front side of the photograph is replaced near the horizon by the open-sea side
            d=((u-sx+.5)%1)-.5; mx2=np.broadcast_to((((sx-d)%1)*w)[None],my.shape).astype(np.float32); o2=cv2.remap(lg,mx2+7.5,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); t=np.clip((np.radians(17)-el)/np.radians(7),0,1)[:,None]*np.clip((-d-.035)/.04,0,1)[None]; t=(t*t*(3-2*t))[...,None]; o=o*(1-t)+o2*t
        s=W_/w; lo=cv2.GaussianBlur(o,(0,0),s*1.6); act=cv2.GaussianBlur(np.abs(o-cv2.GaussianBlur(o,(0,0),s*7)).mean(-1),(0,0),s*4)
        n=sum(b*(tex.noise(4096,c,s2,3)[:H_]-.5) for c,s2,b in((42,3,1.),(17,5,.7),(8,9,.45))); o=o+(o-lo)*sharp+(n*np.clip(act*3.2,0,.55)*.55)[...,None]
        o=np.exp(o)*gain/np.exp(np.log(np.maximum(L(np.exp(o)),1e-4)).mean()); 
        if post is not None:o=post(o,el)
        e=np.sqrt(o/(o+k)); e+=(np.random.default_rng(1).random(e.shape)-.5)/255; return e,o
    ev=G+'BabylonJS_Assets/ibl/evening_road_01_puresky_1k.hdr'; um=G+'BabylonJS_Assets/ibl/umhlanga_sunrise_1k.hdr'; fi=FI+'environments/the_sky_is_on_fire_2k.hdr'
    flat0=lambda d:0*d+1.0; high=lambda d:0*d+15.5
    def city(d): return 0*d+3.0
    def day(o,el): l=L(o); w=np.clip((o[...,2:]/np.maximum(o[...,:1],1e-3)-1.05)/1.2,0,1); return (l+(o-l)*(1+.45*w))*np.array([1.0,1.0,1.03])
    def dusk(o,el): l=L(o); return (l+(o-l)*1.12)*np.array([1.05,1.0,.95])
    def stm(o,el): l=L(o); m=np.exp(np.log(l).mean()); q=m*(l/m)**2.3; q=q/(1+q*.55); return q*np.array([.92,1.0,1.12])
    for n_,args in dict(day=(ev,1.0,152,flat0,.62,.9,day),sunset=(um,1.0,152,city,.36,.9,dusk),storm=(fi,.6,150,high,.30,.9,stm,True)).items():
        e,o=sky(*args); web(e,f'sky_{n_}.webp',90); print(n_,o.max(),o.mean((0,1)))
        q=o*(1.4 if n_!='storm' else 2.5); Image.fromarray((np.clip(tex.srgb(np.clip(q/(1+q*.5),0,1)),0,1)*255).astype('u1')).resize((1600,438),Image.LANCZOS).save(f'/tmp/sky_{n_}.png')
