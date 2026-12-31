"""Takes the photograph's light out of a figure's colour map: python3 blender/delight.py SRC_DIR OUT_DIR god...
For every texel the surface direction is known from the mesh. Within each kind of material (grouped by hue) brightness is fitted against direction with nine
spherical harmonics; what follows direction is light, what does not is paint. The light is divided out in linear space, limited to 0.5-2 times."""
import sys,json,struct,io,numpy as np,numba as nb
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt
from scipy.cluster.vq import kmeans2
A,O,*G=sys.argv[1:];SZ=1024
def load(p):
  b=open(p,'rb').read();n=struct.unpack('<I',b[12:16])[0];return json.loads(b[20:20+n]),bytearray(b[28+n:])
def acc(j,B,i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}[a['componentType']];c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);s=v.get('byteStride',0);z=np.dtype(t).itemsize*c
  if s and s!=z: r=np.stack([np.frombuffer(B,t,c,o+k*s) for k in range(a['count'])])
  else: r=np.frombuffer(B,t,a['count']*c,o).reshape(-1,c)
  r=r.astype(np.float64)
  if a.get('normalized'): r=np.maximum(r/np.iinfo(t).max,-1)
  return r
@nb.njit
def ras(uv,ix,n,sz):
  out=np.zeros((sz,sz,3),np.float32);m=np.zeros((sz,sz),np.uint8)
  for k in range(len(ix)//3):
    a,b,c=ix[k*3],ix[k*3+1],ix[k*3+2];x0,y0,x1,y1,x2,y2=uv[a,0]*sz,uv[a,1]*sz,uv[b,0]*sz,uv[b,1]*sz,uv[c,0]*sz,uv[c,1]*sz;d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
    if abs(d)<1e-9: continue
    for y in range(max(0,int(min(y0,y1,y2))),min(sz-1,int(max(y0,y1,y2)))+1):
      for x in range(max(0,int(min(x0,x1,x2))),min(sz-1,int(max(x0,x1,x2)))+1):
        px,py=x+.5,y+.5;w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d;w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d;w0=1-w1-w2
        if w0>=-.02 and w1>=-.02 and w2>=-.02:
          for e in range(3): out[y,x,e]=n[a,e]*w0+n[b,e]*w1+n[c,e]*w2
          m[y,x]=1
  return out,m
def sh(n): x,y,z=n.T;return np.stack([x,y,z,x*y,y*z,x*z,x*x-y*y,3*z*z-1],1)
for g in G:
  j,B=load(f'{A}/{g}.glb');im=next(i for i in j['images'] if i.get('name')=='ai_c');v=j['bufferViews'][im['bufferView']];raw=bytes(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]);pic=Image.open(io.BytesIO(raw)).convert('RGB');c=np.asarray(pic).astype(np.float32)/255.
  mi=next(i for i,m in enumerate(j['materials']) if m.get('name')=='figure');pr=next(p for m in j['meshes'] for p in m['primitives'] if p.get('material')==mi);uv=acc(j,B,pr['attributes']['TEXCOORD_0']);n=acc(j,B,pr['attributes']['NORMAL']);ix=acc(j,B,pr['indices']).astype(np.int64).ravel()
  N,m=ras(uv,ix,n,SZ);N/=np.maximum(np.linalg.norm(N,axis=2),1e-6)[...,None];s=np.asarray(pic.resize((SZ,SZ),Image.BOX)).astype(np.float32)/255.;lin=s**2.2;Y=lin@[.2126,.7152,.0722]
  M=m>0;y=np.log(np.maximum(Y[M],.004));ch=lin[M]/(lin[M].sum(1,keepdims=True)+1e-4);np.random.seed(1);sub=np.random.permutation(len(y))[:60000];cen,_=kmeans2(ch[sub],8,minit='++',seed=1);lab=np.argmin(((ch[:,None]-cen[None])**2).sum(2),1);S=sh(N[M]);X=np.concatenate([np.eye(8)[lab],S],1)
  w=np.ones(len(y))
  for _ in range(6):
    Q=X[sub]*w[sub,None];be=np.linalg.solve(Q.T@X[sub]+np.diag([1e-3]*8+[len(sub)*.004]*8),Q.T@y[sub]);r=y-X@be;w=1/(1+(r/.45)**2)
  sd=S@be[8:];sd-=np.median(sd);F=np.zeros((SZ,SZ),np.float32);F[M]=sd;idx=distance_transform_edt(~M,return_distances=False,return_indices=True);F=F[tuple(idx)];F=gaussian_filter(F,2.0);gain=np.exp(np.clip(-F*.85,np.log(.5),np.log(2)))
  gi=np.asarray(Image.fromarray(gain).resize(pic.size,Image.BICUBIC));o=np.clip((c**2.2)*gi[...,None],0,1)**(1/2.2)
  # lifting must not wash out: keep the brightest skin and marble-white cloth below full white
  o=np.where(o>.92,.92+(o-.92)*.5,o);q=io.BytesIO();Image.fromarray((o*255+.5).astype(np.uint8)).save(q,'WEBP',quality=90,method=4);q=q.getvalue()
  print(g,'light found: brightest side',be[8:11].round(2),'spread',np.exp(np.percentile(sd,95)-np.percentile(sd,5)).round(2),'x; bytes',len(raw),'->',len(q),flush=True)
  # write back
  vs=j['bufferViews'];new=bytearray();ti=im['bufferView']
  for k,vw in enumerate(vs):
    d=q if k==ti else bytes(B[vw.get('byteOffset',0):vw.get('byteOffset',0)+vw['byteLength']])
    while len(new)%4:new.append(0)
    vw['byteOffset']=len(new);vw['byteLength']=len(d);new+=d
  im['mimeType']='image/webp'
  while len(new)%4:new.append(0)
  j['buffers'][0]['byteLength']=len(new);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4);open(f'{O}/{g}.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(new))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(new),b'BIN\0')+new)
