"""Smoke and fire sprite sheets: a 3D density grid per frame, light marched through it from five sides. 8 x 8 frames.
puff_a: light from right, top, front + opacity.  puff_b: light from left, below + heat."""
import numpy as np,sys,scipy.ndimage as ndi
from PIL import Image
O=__file__.rsplit('/',2)[0]+'/public/env/'; N=144; S=256; F=64
r=np.random.default_rng(4)
def vol(c,s): # tileable value noise volume
    z=np.random.default_rng(s).random((c,c,c)).astype(np.float32); return z
def smp(z,q): c=z.shape[0]; q=[(a*c)%c for a in q]; i=[np.floor(a).astype(np.int32) for a in q]; f=[(a-b) for a,b in zip(q,i)]; f=[a*a*(3-2*a) for a in f]; o=0
def lookup(z,x,y,w): return ndi.map_coordinates(z,[(x*z.shape[0]),(y*z.shape[0]),(w*z.shape[0])],order=1,mode='grid-wrap')
V=[vol(8,1),vol(16,2),vol(32,3),vol(64,4)]
g=(np.arange(N)+.5)/N*2-1; Y,X,Z=np.meshgrid(-g,g,g,indexing='ij'); X=X.astype(np.float32);Y=Y.astype(np.float32);Z=Z.astype(np.float32)
A=np.zeros((S*8,S*8,4),np.uint8);B=np.zeros((S*8,S*8,3),np.uint8)
i_=np.arange(26)+.5; ph=np.arccos(1-2*i_/26); th=i_*2.39996; lobes=np.stack([np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)],-1)*r.uniform(.85,1.12,(26,1)); lr=r.uniform(.34,.56,26)
for k in range(F):
    t=k/(F-1); R=.44+.42*(1-np.exp(-3.0*t)); d=np.full(X.shape,-9.,np.float32)
    for (a,b,c),q in zip(lobes,lr): d=np.maximum(d,q*R*.95-np.sqrt((X-a*R*.62)**2+(Y-b*R*.55)**2+(Z-c*R*.62)**2))
    d=np.maximum(d,R*.62-np.sqrt(X*X+Y*Y+Z*Z)); s=.20/R; rr=np.sqrt(X*X+Z*Z)+1e-3; roll=.55*t; # the cloud turns over on itself as it rises
    qx,qy,qz=X*s*(1+roll*Y),Y*s-t*.10-roll*rr*s*.6,Z*s*(1+roll*Y); n=0;am=1.;fr=1.
    for i,z in enumerate(V): n=n+am*np.abs(lookup(z,qx*fr+.13*i,qy*fr+.37*i,qz*fr+.71*i)*2-1); am*=.62; fr*=1.45
    n=n/1.95; d=d/R+(n-.50)*(.62+.40*t); den=np.clip(d*9,0,1)*(1-t)**.55*(.55+.9*np.clip(n,0,1)); den*=np.clip((1-np.maximum(np.maximum(abs(X),abs(Y)),abs(Z)))*8,0,1)
    dx=2/N; tau=den*dx*15.
    T=lambda ax,fl:np.exp(-.62*(np.flip(np.cumsum(np.flip(tau,ax),ax),ax) if fl else np.cumsum(tau,ax)))
    Tv=np.exp(-(np.flip(np.cumsum(np.flip(tau,2),2),2)-tau)); a=1-np.exp(-tau); w=Tv*a
    al=w.sum(2); nn=np.maximum(al,1e-3); f=lambda q:(w*q).sum(2)/nn
    ms=.10 # a little multiple scattering keeps the shaded side alive
    R_,T_,F_,L_,D_=[ms+(1-ms)*f(T(ax,fl)) for ax,fl in((1,True),(0,False),(2,True),(1,False),(0,True))]
    core=np.clip(1.25-np.sqrt(X*X+(Y*.9)**2+Z*Z)/R*1.1,0,1); H=f(np.clip(core*1.5-n*1.25-t*1.9+.75,0,1)**1.4)
    up=lambda q:np.clip(ndi.zoom(q,S/N,order=3),0,1); y,x=k//8*S,k%8*S
    A[y:y+S,x:x+S]=(np.stack([up(q) for q in(R_,T_,F_,al)],-1)*255).astype('u1'); B[y:y+S,x:x+S]=(np.stack([up(L_),up(D_),up(H)],-1)*255).astype('u1')
Image.fromarray(A).save(O+'puff_a.webp',quality=82,method=6,exact=True); Image.fromarray(B).save(O+'puff_b.webp',quality=78,method=6)
b=Image.new('RGB',(1536,1536),(90,120,160)); lit=(A[...,1:2]*.8+A[...,0:1]*.6)/255.*np.array([1.,.93,.82])*.8+.1; h=B[...,2:]/255.; col=np.clip(lit+h*np.array([3,1.3,.3]),0,1); im=Image.fromarray(np.dstack([(col*255).astype('u1'),A[...,3]]).astype('u1'),'RGBA').resize((1536,1536)); b.paste(im,(0,0),im); b.save('/tmp/puff.jpg')
