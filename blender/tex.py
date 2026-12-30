"""UV-space baking and 2K texture painting (numpy/numba)."""
import numpy as np, numba as nb
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
@nb.njit(cache=True)
def raster(uv,at,res,out,cov):
    # uv [T,3,2] pixel coords; at [T,3,C]
    C=at.shape[2]
    for t in range(uv.shape[0]):
        x0,y0=uv[t,0];x1,y1=uv[t,1];x2,y2=uv[t,2]
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-9: continue
        a=int(max(0,np.floor(min(x0,x1,x2)-1)));b=int(min(res-1,np.ceil(max(x0,x1,x2)+1)))
        c=int(max(0,np.floor(min(y0,y1,y2)-1)));e=int(min(res-1,np.ceil(max(y0,y1,y2)+1)))
        for y in range(c,e+1):
            for x in range(a,b+1):
                u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d; v=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d; w=1-u-v
                if u>=-1e-3 and v>=-1e-3 and w>=-1e-3:
                    for k in range(C): out[y,x,k]=u*at[t,0,k]+v*at[t,1,k]+w*at[t,2,k]
                    cov[y,x]=1
def bake(uv,at,res):
    out=np.zeros((res,res,at.shape[2]),np.float32);cov=np.zeros((res,res),np.uint8)
    p=uv.astype(np.float64).copy();p[...,0]*=res;p[...,1]=(1-p[...,1])*res
    raster(p,at.astype(np.float64),res,out,cov); return out,cov
def pad(img,cov):
    i=ndi.distance_transform_edt(cov==0,return_distances=False,return_indices=True); return img[i[0],i[1]]
def noise(res,cell,seed,octaves=4):
    r=np.random.default_rng(seed); o=np.zeros((res,res),np.float32);a=1;s=0
    for k in range(octaves):
        n=max(2,int(res/cell*2**k)); 
        if n>res: break
        g=r.random((n,n)).astype(np.float32); g=np.pad(g,2,mode='wrap')
        z=ndi.zoom(g,res/n,order=1 if n>res/3 else 3); c=int(2*res/n); z=z[c:c+res,c:c+res]; o+=a*z; s+=a; a*=.5
    return o/s
def p3noise(P,freq,seed):
    """cheap 3D value noise on a position map"""
    r=np.random.default_rng(seed).random((32,32,32)).astype(np.float32)
    q=(P*freq)%32; return ndi.map_coordinates(r,[q[...,0],q[...,1],q[...,2]],order=1,mode='grid-wrap')
def fbm(P,freq,seed,o=4): 
    s=0;a=.5;t=0
    for k in range(o): s=s+a*p3noise(P,freq*2**k,seed+k);t+=a;a*=.5
    return s/t
def height_normal(h,mpt,strength=1):
    gx=ndi.sobel(h,1)/8;gy=ndi.sobel(h,0)/8
    nx=-gx/mpt*strength; ny=gy/mpt*strength; l=np.sqrt(nx*nx+ny*ny+1)
    return np.stack([nx/l,ny/l,1/l],-1)*.5+.5
def srgb(l): l=np.clip(l,0,1); return np.where(l<.0031308,l*12.92,1.055*l**(1/2.4)-.055)
def lin(s): s=np.asarray(s,np.float32); return np.where(s<.04045,s/12.92,((s+.055)/1.055)**2.4)
def save(a,f,q=88):
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(f,quality=q,method=4)
def emblem(kind,n=512):
    im=Image.new('L',(n,n),0);d=ImageDraw.Draw(im);s=n/100
    P=lambda pts,v=255:d.polygon([(x*s,y*s) for x,y in pts],fill=v)
    L=lambda pts,w,v=255:d.line([(x*s,y*s) for x,y in pts],fill=v,width=int(w*s),joint='curve')
    E=lambda x,y,r,v=255:d.ellipse([(x-r)*s,(y-r)*s,(x+r)*s,(y+r)*s],fill=v)
    def wing(cx,cy,sg,k=1):
        for i in range(7):
            a=-.25+i*.23; l=(34-i*2.6)*k; import math
            dx,dy=math.cos(a)*sg,-math.sin(a)*.9+.35
            px,py=-dy,dx; w=3.2*k; bx,by=cx+sg*i*.6,cy+i*2.2*k
            P([(bx-px*w,by-py*w),(bx+dx*l*.7-px*w,by+dy*l*.7-py*w),(bx+dx*l,by+dy*l),(bx+dx*l*.7+px*w,by+dy*l*.7+py*w),(bx+px*w,by+py*w)],170+i*12)
    if kind=='bolt':
        wing(56,42,1,.95);wing(44,42,-1,.95);P([(58,8),(36,52),(48,52),(40,92),(66,42),(53,42)])
    if kind=='trident':
        L([(50,20),(50,92)],5);L([(28,24),(28,44),(36,54),(64,54),(72,44),(72,24)],5);P([(50,6),(43,24),(57,24)]);P([(28,12),(21,28),(35,28)]);P([(72,12),(65,28),(79,28)])
        for i in range(3): L([(18+x*2,72+i*7+(3 if x%4<2 else -3)) for x in range(33)],2.4,180)
    if kind=='key':
        E(50,26,18);E(50,26,10,0);L([(50,42),(50,92)],6);L([(50,80),(66,80)],6);L([(50,68),(62,68)],6);L([(32,50),(68,50)],4,190)
    if kind=='spear':
        E(50,52,33,150);E(50,52,28,0);E(50,52,24,120);E(50,52,8,255);L([(20,92),(80,12)],5);L([(80,92),(20,12)],5);P([(88,2),(72,14),(82,24)]);P([(12,2),(28,14),(18,24)])
    if kind=='wing': wing(54,44,1,1.15);wing(46,44,-1,1.15);L([(50,18),(50,90)],4);E(50,16,5)
    if kind=='hammer':
        P([(24,18),(76,18),(82,30),(76,42),(24,42),(18,30)]);L([(50,42),(50,92)],8)
        for i in range(8):
            import math; a=math.pi*(i+.5)/8; L([(50+math.cos(a)*30,60+math.sin(a)*22),(50+math.cos(a)*42,60+math.sin(a)*32)],3,170)
    if kind=='crescent':
        E(50,50,36);E(50,38,31,0)
        for x,y,r in((50,30,5),(30,18,2.5),(70,18,2.5),(50,10,2)): E(x,y,r)
    if kind=='owl':
        P([(26,20),(36,30),(64,30),(74,20),(76,56),(66,84),(50,94),(34,84),(24,56)],190);E(39,42,11);E(61,42,11);E(39,42,5,60);E(61,42,5,60);P([(50,44),(45,54),(50,62),(55,54)]);wing(66,62,1,.8);wing(34,62,-1,.8)
    a=np.asarray(im,np.float32)/255; return ndi.gaussian_filter(a,n/170)
