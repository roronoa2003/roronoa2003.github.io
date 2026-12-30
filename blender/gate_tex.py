# carves the Gates of Heaven: bronze doors with the eight gods in relief, a marble pediment and a running band, all from the game's own figures
import numpy as np,cv2
S='/home/claude/web/tmp/';OUT='public/env/'
rng=np.random.default_rng(5)
def noise(h,w,s,seed=0):
  r=np.random.default_rng(seed);a=np.zeros((h,w),'f4');amp=1
  for o in range(5):
    k=max(2,int(s/2**o));g=r.normal(size=(h//k+3,w//k+3)).astype('f4');a+=cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC)*amp;amp*=.55
  return a/1.6
def god(i,h):
  n=cv2.imread(f'{S}fz_{i}_0.png',-1).astype('f4');m=(n[...,3]>110).astype('f4');ys,xs=np.where(m>.5);n=n[ys.min():ys.max()+1,xs.min():xs.max()+1];m=m[ys.min():ys.max()+1,xs.min():xs.max()+1]
  k=h/n.shape[0];n=cv2.resize(n,None,fx=k,fy=k,interpolation=cv2.INTER_AREA);m=cv2.resize(m,(n.shape[1],n.shape[0]),interpolation=cv2.INTER_AREA)
  v=np.dstack([n[...,2],n[...,1],n[...,0]])/127.5-1 # x right, y up, z out
  c=cv2.imread(f'{S}fz_{i}_1.png',-1).astype('f4');c=c[ys.min():ys.max()+1,xs.min():xs.max()+1,:3].mean(2);c=cv2.resize(c,(n.shape[1],n.shape[0]),interpolation=cv2.INTER_AREA);return v,m,c
class Relief:
  def __init__(s,h,w):s.h=np.zeros((h,w),'f4');s.n=np.zeros((h,w,3),'f4');s.w=np.zeros((h,w),'f4')
  def add(s,i,x,y,hh,flip=False,depth=16,clip=None):
    v,m,c=god(i,hh)
    if clip and m.shape[1]>(clip[1]-clip[0]):hh=int(hh*(clip[1]-clip[0])/m.shape[1]);v,m,c=god(i,hh)
    if flip:v=v[:,::-1]*np.array([-1,1,1],'f4');m=m[:,::-1];c=c[:,::-1]
    H,W=m.shape;x0=int(x-W/2);y0=int(y-H);X0,Y0=max(0,x0),max(0,y0);X1,Y1=min(s.h.shape[1],x0+W),min(s.h.shape[0],y0+H);q=(slice(Y0-y0,Y1-y0),slice(X0-x0,X1-x0));p=(slice(Y0,Y1),slice(X0,X1))
    d=cv2.distanceTransform((m>.5).astype('u1'),cv2.DIST_L2,5);r=np.clip(d/(.045*hh),0,1);up=np.sqrt(1-(1-r)**2)*depth
    det=cv2.GaussianBlur(c,(0,0),1.2)-cv2.GaussianBlur(c,(0,0),7) # carved lines from cloth and armour
    a=m[q];s.h[p]=np.maximum(s.h[p]*(1-a*.0),(up+np.clip(det,-30,30)*.05*(m>.6))[q]*(a>.4));s.n[p]=s.n[p]*(1-a[...,None])+v[q]*a[...,None];s.w[p]=np.maximum(s.w[p],cv2.GaussianBlur(cv2.erode((m>.6).astype('f4'),np.ones((5,5))),(0,0),1.5)[q])
  def normal(s,k=1.0,fig=.62):
    g=cv2.GaussianBlur(s.h,(0,0),.9);gx=cv2.Sobel(g,cv2.CV_32F,1,0,scale=1/8)*k;gy=cv2.Sobel(g,cv2.CV_32F,0,1,scale=1/8)*k;n=np.dstack([-gx,gy,np.ones_like(gx)])
    f=s.n.copy();f[...,2]=np.maximum(f[...,2],.25);f[...,:2]/=f[...,2:3];w=s.w[...,None]*fig;n[...,:2]+=f[...,:2]*w;n/=np.linalg.norm(n,axis=2,keepdims=True);return n
def key(h,w,u,depth,vert=False):
  t=np.zeros((u,int(u*1.2)),'f4');T=t.shape[1];lw=max(2,int(u*.13));p=lambda *q:cv2.polylines(t,[np.array([(int(a*T),int(b*u)) for a,b in q],np.int32)],False,1.,lw,cv2.LINE_AA)
  p((0,.9),(.12,.9),(.12,.1),(.88,.1),(.88,.7),(.42,.7),(.42,.4),(.62,.4));p((.12,.9),(1,.9));t=np.clip(t,0,1)
  if vert:t=cv2.rotate(t,cv2.ROTATE_90_CLOCKWISE);k=max(1,round(h/T));t=cv2.resize(t,(w,h//k));o=np.tile(t,(k+1,1))[:h]
  else:k=max(1,round(w/T));t=cv2.resize(t,(w//k,h));o=np.tile(t,(1,k+1))[:,:w]
  return cv2.GaussianBlur(o,(0,0),1.0)*depth
def save(name,n,col,orm):
  for t,a,q in(('n',(n*.5+.5)*255,90),('c',col,88),('m',orm,84)):cv2.imwrite(f'{OUT}{name}_{t}.webp',np.clip(a,0,255).astype('u1')[...,::-1],[cv2.IMWRITE_WEBP_QUALITY,q])
# ---- doors: two leaves side by side, four gods on each
W,H=1536,3072;R=Relief(H,W);lw=W//2;order=[[0,1,3,5],[7,2,6,4]]
for L in(0,1):
  x0=L*lw;b=64;R.h[:,x0:x0+lw]+=10;R.h[8:H-8,x0+8:x0+lw-8]+=4
  ph=(H-b)//4
  for j in range(4):
    y0=b//2+j*ph+22;y1=b//2+(j+1)*ph-22;xa=x0+b;xb=x0+lw-b
    k=44;fr=np.zeros((y1-y0,xb-xa),'f4');fr[:]=9;hh,ww=fr.shape
    fr[:k]+=key(k,ww,k,6);fr[-k:]+=key(k,ww,k,6);fr[k:-k,:k]+=key(hh-2*k,k,k,6,True);fr[k:-k,-k:]+=key(hh-2*k,k,k,6,True)
    fr[k+8:-k-8,k+8:-k-8]=0
    # rounded moulding round the field
    m=np.zeros_like(fr);cv2.rectangle(m,(k+15,k+15),(ww-k-16,hh-k-16),1.,14);d=cv2.distanceTransform((m>.5).astype('u1'),cv2.DIST_L2,5);fr+=np.sqrt(np.clip(1-(1-np.clip(d/7,0,1))**2,0,1))*9
    R.h[y0:y1,xa:xb]=fr+2
    R.add(order[L][j],(xa+xb)/2,y1-k-26,hh-2*k-70,flip=L==1,depth=17,clip=(xa+k-16,xb-k+16))
    for cx in(x0+34,x0+lw-34):
      for cy in np.linspace(y0+20,y1-20,5):
        yy,xx=np.ogrid[:H,:W];r=np.hypot(yy[int(cy)-20:int(cy)+20]-cy,xx[:,int(cx)-20:int(cx)+20]-cx);R.h[int(cy)-20:int(cy)+20,int(cx)-20:int(cx)+20]=np.maximum(R.h[int(cy)-20:int(cy)+20,int(cx)-20:int(cx)+20],14+np.sqrt(np.clip(1-(r/15)**2,0,1))*13)
n1=noise(H,W,240,1);n2=noise(H,W,34,2);R.h+=n2*.35
n=R.normal(1.35);cav=cv2.GaussianBlur(R.h,(0,0),14)-R.h;cav=np.clip(cav/11,-1,1.3);cav=cav+cv2.GaussianBlur(np.clip(-n[...,1],0,1),(0,0),3)*.6
hi=np.clip(.55-cav*1.1+n1*.12,0,1);pat=np.clip(cav*.95+n1*.34+n2*.12-.10,0,1)
c=np.array([176,112,46.])*(1-hi[...,None])+np.array([255,206,118.])*hi[...,None];c=c*(1+n2[...,None]*.05);c=c*(1-pat[...,None]*.82)+np.array([46,62,48.])*pat[...,None]*.82
save('gate_d',n,c,np.dstack([np.clip(255-np.clip(cav,0,1)*150,60,255),(.26+pat*.46+n2*.03)*255,(1-pat*.75)*255]))
# ---- pediment: Jupiter in the middle, the others falling away to the corners
W,H=2560,640;R=Relief(H,W);mid=W/2;R.add(0,mid,H-34,520,depth=24)
for i,(g,x,hh) in enumerate([(7,480,400),(1,-450,390),(3,800,270),(2,-770,290),(6,1040,170),(5,-1010,190)]):R.add(g,mid+x,H-34,hh,flip=x>0,depth=18)
R.h[-34:]+=12;fg=cv2.GaussianBlur(np.clip((R.h-1.2)/2.2,0,1),(0,0),.9);n2=noise(H,W,40,4);n1=noise(H,W,300,3);R.h+=n2*.45;n=R.normal(1.5);cav=np.clip((cv2.GaussianBlur(R.h,(0,0),16)-R.h)/12,-1,1.2)
c=np.array([232,224,206.])*(1-np.clip(cav,0,1)[...,None]*.50)*(1+n1[...,None]*.035+n2[...,None]*.02);F3=fg[...,None];lap=np.array([28,58,120.])*(1+n1[...,None]*.22+n2[...,None]*.10)*(1-np.clip(cav,0,1)[...,None]*.45);gd=np.array([246,196,112.])*(1-np.clip(cav,0,1)[...,None]*.55)*(1+n2[...,None]*.05);c=lap*(1-F3)+gd*F3;save('gate_p',n,c,np.dstack([np.clip(255-np.clip(cav,0,1)*140,70,255),(.62*(1-fg)+.30*fg+n2*.03)*255,fg*235]))
# ---- running band: key pattern over egg-and-dart
W,H=2048,256;h=np.zeros((H,W),'f4');h[20:150]=key(130,W,130,15);h[8:16]+=10;h[154:164]+=10
for i in range(32):
  x=i*64+32;yy,xx=np.mgrid[168:H,0:W];r=((xx-x)/21)**2+((yy-206)/38)**2;h[168:H]=np.maximum(h[168:H],np.sqrt(np.clip(1-r,0,1))*15);cv2.line(h,(x+32,172),(x+32,240),11.,5,cv2.LINE_AA)
R=Relief(H,W);n2=noise(H,W,30,6);R.h=cv2.GaussianBlur(h,(0,0),1.1)+n2*.4;n=R.normal(1.5);cav=np.clip((cv2.GaussianBlur(R.h,(0,0),9,borderType=cv2.BORDER_WRAP if 0 else cv2.BORDER_REFLECT)-R.h)/9,-1,1);g=np.zeros((H,W),'f4');g[20:150]=np.clip(h[20:150]/11,0,1)
c=np.array([232,224,206.])*(1-np.clip(cav,0,1)[...,None]*.45);c=c*(1-g[...,None])+np.array([244,184,88.])*(1+n2[...,None]*.05)*g[...,None];save('gate_b',n,c,np.dstack([np.clip(255-np.clip(cav,0,1)*130,70,255),(.52*(1-g)+.27*g+n2*.03)*255,g*245]))
a=cv2.imread(OUT+'gate_d_c.webp');b=cv2.imread(OUT+'gate_d_n.webp');p=cv2.imread(OUT+'gate_p_c.webp');q=cv2.imread(OUT+'gate_p_n.webp')
Z=np.zeros((1536,2200,3),'u1');Z[:,:768]=cv2.resize(a,(768,1536));Z[:,768:1536]=cv2.resize(b,(768,1536));Z[:166,1536:2200]=cv2.resize(p,(664,166));Z[170:336,1536:2200]=cv2.resize(q,(664,166));Z[360:900,1536:2200]=cv2.resize(a[0:760,0:768],(664,540)) if 1 else 0;cv2.imwrite('/tmp/gd.jpg',Z)
