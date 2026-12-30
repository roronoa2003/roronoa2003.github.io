from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2,random
import fontTools.ttLib as F
F.TTFont('pub/fonts/gfs-neohellenic-greek-700-normal.woff2').save('tmp/g.ttf')
names=['ΖΕΥΣ','ΠΟΣΕΙΔΩΝ','ΑΙΔΗΣ','ΑΡΗΣ','ΕΡΜΗΣ','ΗΦΑΙΣΤΟΣ','ΑΡΤΕΜΙΣ','ΑΘΗΝΑ'];CL=np.array([197,108,55.]);BK=np.array([23,16,13.]);RD=np.array([120,38,24.]);H=700;S=600;W=S*8
ink=np.zeros((H,W),'f4');line=np.zeros((H,W),'f4');red=np.zeros((H,W),'f4')
for i in range(8):
  n=cv2.imread(f'tmp/fz_{i}_0.png',-1).astype('f4');c=cv2.imread(f'tmp/fz_{i}_1.png',-1).astype('f4');a=(n[...,3]>100).astype('f4');k=1.1;R=lambda x:cv2.resize(x,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
  nb=cv2.bilateralFilter(n[...,:3],9,40,5);cb=cv2.bilateralFilter(c[...,:3].astype('u1'),11,60,7).astype('f4')
  g=lambda x:np.sqrt(sum(cv2.Sobel(x[...,q],cv2.CV_32F,1,0)**2+cv2.Sobel(x[...,q],cv2.CV_32F,0,1)**2 for q in range(3)))
  inner=cv2.erode(a,np.ones((5,5)));e=np.clip((g(nb)-190)/160,0,1)+np.clip((g(cb)-210)/160,0,1)*.9;e=np.clip(e,0,1)*inner;q=(e>.35).astype('u1');nl,l,s,_=cv2.connectedComponentsWithStats(q,connectivity=8);keep=np.isin(l,1+np.where(s[1:,4]>38)[0]);e=cv2.GaussianBlur((keep*e).astype('f4'),(0,0),.8)
  hsv=cv2.cvtColor(cb.astype('u1'),cv2.COLOR_BGR2HSV);r=((hsv[...,1]>150)&(hsv[...,2]>45)&((hsv[...,0]<6)|(hsv[...,0]>174))).astype('f4')*inner;r=(cv2.GaussianBlur(r,(0,0),3)>.55).astype('f4')
  A,Eg,Rr=R(a),R(e),R(r);ys=np.where(A.max(1)>.5)[0];xs=np.where(A.max(0)>.5)[0];oy=H-10-ys.max();ox=i*S+S//2-(xs.min()+xs.max())//2
  for y in range(A.shape[0]):
    Y=y+oy
    if 0<=Y<H:
      X=(np.arange(A.shape[1])+ox)%W;ink[Y,X]=np.maximum(ink[Y,X]*(1-(A[y]>.5)*0),A[y]);line[Y,X]=np.where(A[y]>.5,Eg[y],line[Y,X]);red[Y,X]=np.maximum(red[Y,X],Rr[y])
f=ImageFont.truetype('tmp/g.ttf',34);lab=Image.new('L',(W,H),0);d=ImageDraw.Draw(lab)
for i,t in enumerate(names):
  best=None
  for x in range(i*S+6,(i+1)*S-int(d.textlength(t,f))-6,8):
    for y in range(40,330,14):
      w=int(d.textlength(t,f));o=ink[max(0,y-8):y+48,max(0,x-10):x+w+10].sum()
      o+=.35*abs(x+w/2-(i*S+S/2))+.5*abs(y-150)+(4000 if ink[max(0,y-16):y+56,max(0,x-22):x+w+22].sum()>4 else 0)
      if best is None or o<best[0]:best=(o,x,y)
  d.text(best[1:],t,255,f);ink[best[2]:best[2]+40,best[1]:best[1]+int(d.textlength(t,f))]+=0
ink=np.clip(ink+np.asarray(lab)/255.,0,1);ink=cv2.GaussianBlur(ink,(0,0),.7)
rng=np.random.default_rng(2);nz=cv2.GaussianBlur(np.tile(rng.normal(size=(H,W//2)).astype('f4'),(1,2)),(0,0),1.2)*7;big=cv2.resize(rng.normal(size=(6,16)).astype('f4'),(W,H),interpolation=cv2.INTER_CUBIC);big[:, -80:]=big[:,-80:]*np.linspace(1,0,80)+big[:,:1]*np.linspace(0,1,80)
base=np.broadcast_to(CL,(H,W,3)).copy();fig=BK*(1-red[...,None])+RD*red[...,None];fig=fig*(1-line[...,None]*.92)+CL*line[...,None]*.92;o=base*(1-ink[...,None])+fig*ink[...,None]+nz[...,None]*.45
Image.fromarray(o.clip(0,255).astype('u1')).save('pub/media/frieze.webp',quality=82,method=6)
im=Image.open('pub/media/frieze.webp');O=Image.new('RGB',(2240,1400));O.paste(im.crop((0,0,2400,700)).resize((2240,653)),(0,0));O.paste(im.crop((2400,0,4800,700)).resize((2240,653)),(0,700));O.resize((1600,1000)).save('/tmp/fz.jpg',quality=88)

o2=np.broadcast_to(BK,(H,W,3))*(1-ink[...,None])+(CL*(1-line[...,None])+BK*line[...,None]*1.0)*ink[...,None]+nz[...,None]*.3
Image.fromarray(o2.clip(0,255).astype('u1')).save('pub/media/frieze-red.webp',quality=82,method=6)
g=np.tile(rng.normal(size=(256,256)),(3,3));gr=(cv2.GaussianBlur(g.astype('f4'),(0,0),.8)*5+cv2.GaussianBlur(g.astype('f4'),(0,0),22)*150)[256:512,256:512]
Image.fromarray((CL+gr[...,None]).clip(0,255).astype('u1')).save('pub/tex/clay.webp',quality=88)
