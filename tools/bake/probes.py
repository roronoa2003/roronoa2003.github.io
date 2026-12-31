"""Bounced light for the plaza: path-traces the still scene (from tools/scenedump.mjs) into a grid of light probes, one grid for each sky.
Layout as in cinematicKit.ts: x, y, z, then red, green and blue slabs; each value is (average, x, y, z) of the light arriving. python3 tools/bake/probes.py"""
import numpy as np,json,math,sys
from PIL import Image
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
P=np.fromfile('/tmp/scene.pos',np.float32).reshape(-1,3).astype(np.float64);C=np.fromfile('/tmp/scene.col',np.uint8).reshape(-1,3)/255.
S=json.loads(open('/tmp/scene.txt').read().split('\n')[-2] if open('/tmp/scene.txt').read().endswith('\n') else open('/tmp/scene.txt').read().split('\n')[-1])
m=trimesh.Trimesh(P,np.arange(len(P)).reshape(-1,3),process=False);RI=RayMeshIntersector(m);e1=P[1::3]-P[0::3];e2=P[2::3]-P[0::3];N=np.cross(e1,e2);N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
ang=dict(day=(152,34),sunset=(152,15),storm=(150,38),moon=(150,32))
MIN=np.array([-24,.15,-24.]);SIZE=np.array([48,11.85,48.]);CNT=np.array([17,7,17]);rng=np.random.default_rng(3)
def sky(name):
  im=np.asarray(Image.open(f'public/env/sky_{name}.webp').convert('RGB'))/255.;k=S[name]['k'];e=im**2;L=k*e/np.maximum(1-e,.012);h,w=L.shape[:2]
  def f(d):
    el=np.arcsin(np.clip(d[:,1],0,1))/(np.pi/2);v=np.clip(el**(1/1.5),.002,.998);u=np.arctan2(d[:,0],d[:,2])/(2*np.pi)+.5
    c=L[np.clip(((1-v)*h).astype(int),0,h-1),np.clip((u*w).astype(int),0,w-1)];return np.minimum(c,12.)
  return f
def sphere(n): 
  z=1-2*(np.arange(n)+.5)/n;p=np.arange(n)*2.399963;r=np.sqrt(1-z*z);return np.stack([r*np.cos(p),z,r*np.sin(p)],1)
def cosdir(n):
  u=rng.random((len(n),2));r=np.sqrt(u[:,0]);p=2*np.pi*u[:,1];t=np.where(abs(n[:,:1])>.9,[[0,1,0]],[[1,0,0]]);a=np.cross(t,n);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(n,a);return a*(r*np.cos(p))[:,None]+b*(r*np.sin(p))[:,None]+n*np.sqrt(1-u[:,:1])
def hit(o,d):
  loc,ray,tri=RI.intersects_location(o,d,multiple_hits=False);t=np.full(len(o),-1);q=np.zeros_like(o);t[ray]=tri;q[ray]=loc;return t,q
R=512;D=sphere(R);g=np.stack(np.meshgrid(*[np.arange(c) for c in CNT],indexing='ij'),-1).reshape(-1,3);O=MIN+SIZE*g/(CNT-1)
o=np.repeat(O,R,0);d=np.tile(D,(len(O),1))
# geometry of the paths is shared by all four skies
paths=[];th=np.ones((len(o),3));live=np.arange(len(o));back=np.zeros(len(O))
for b in range(4):
  t=np.empty(len(o),int);q=np.empty_like(o)
  for a in range(0,len(o),400000): t[a:a+400000],q[a:a+400000]=hit(o[a:a+400000],d[a:a+400000])
  miss=t<0;n=N[t];fl=(n*d).sum(1)>0
  if b==0: back=np.bincount(live[~miss&fl]//R,minlength=len(O))/R
  n=np.where(fl[:,None],-n,n);paths.append(dict(live=live,d=d,miss=miss,q=q,n=n,t=t,th=th.copy(),fl=fl));print('bounce',b,len(o),'escaped',miss.mean().round(3),flush=True)
  if b==3:break
  k=~miss;th=th[k]*C[t[k]];live=live[k];o=q[k]+n[k]*.004;d=cosdir(n[k])
# a probe is buried when many of its rays meet the inside of a stone
bad=back>.25;print('buried probes',bad.sum(),'of',len(O))
out={}
for s in ang:
  f=sky(s);az,el=[math.radians(x) for x in ang[s]];L=np.array([math.sin(az)*math.cos(el),math.sin(el),math.cos(az)*math.cos(el)]);sun=np.array(S[s]['sun']);E=S[s]
  up=sphere(20000);up=up[up[:,1]>0];Esky=(f(up)*up[:,1:2]).mean(0)*2*np.pi;old=np.array(E['hs'])*E['hi']+E['env']*Esky;G=old/np.maximum(Esky,1e-4);below=f(sphere(4000)[:1800]).mean(0)*.20
  acc=np.zeros((len(O)*R,3))
  for p in paths:
    mi=p['miss'];dd=p['d'][mi];c=np.where(dd[:,1:2]>0,f(dd),below)*G;np.add.at(acc,p['live'][mi],p['th'][mi]*c)
    h=~mi;q=p['q'][h]+p['n'][h]*.004;nl=np.clip(p['n'][h]@L,0,None);w=np.zeros(len(q));j=np.where(nl>0)[0]
    for a in range(0,len(j),400000):
      jj=j[a:a+400000];w[jj]=~RI.intersects_any(q[jj],np.tile(L,(len(jj),1)))
    np.add.at(acc,p['live'][h],p['th'][h]*C[p['t'][h]]/np.pi*sun*(w*nl)[:,None])
  acc=np.minimum(acc,25).reshape(len(O),R,3);w=4*np.pi/R
  sh=np.stack([.25*acc.sum(1)*w]+[.5*(acc*D[None,:,a:a+1]).sum(1)*w for a in range(3)],-1) # probe, colour, 4
  sh=sh.reshape(*CNT,3,4);ok=~bad.reshape(CNT)
  while not ok.all():
    ns=np.zeros_like(sh);nw=np.zeros(CNT)
    for ax in range(3):
      for st in(-1,1):
        r=np.roll(np.where(ok[...,None,None],sh,0),st,ax);rw=np.roll(ok.astype(float),st,ax);ix=[slice(None)]*3;ix[ax]=0 if st==1 else -1;r[tuple(ix)]=0;rw[tuple(ix)]=0;ns+=r;nw+=rw
    fill=~ok&(nw>0);sh[fill]=(ns/np.maximum(nw,1)[...,None,None])[fill];ok|=fill
  tex=sh.transpose(3,2,1,0,4).astype(np.float16) # colour, z, y, x, 4
  out[s]=tex;ref=old;mid=sh[8,1,8];print(s,'open sky up, before',old.round(2),'| plaza centre up now',(mid[:,0]+mid[:,2]).round(2),'down',(mid[:,0]-mid[:,2]).round(2),'| foot of south wall, facing in',(sh[9,0,2,:,0]+sh[9,0,2,:,3]).round(2))
open('public/env/probes.bin','wb').write(b''.join(out[s].tobytes() for s in('day','sunset','storm','moon')))
