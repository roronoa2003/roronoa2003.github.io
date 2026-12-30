"""Puts the source photographs back on a generated figure: python3 reproject.py mars
The 3D conversion softens faces and cloth. This lines the front and back photographs up with the mesh, straightens the face to match the photograph, and bakes a sharper colour map.
Reads src_assets/ai/NAME.glb + NAME_f.png + NAME_b.png, writes src_assets/ai/re/NAME.npz (moved vertices) and NAME_c.png, NAME_n.png."""
import sys,os,json,struct,io
import numpy as np,cv2,numba as nb
from PIL import Image
NAME=sys.argv[1]; AI='/home/claude/src_assets/ai/'; OUT=AI+'re/'; os.makedirs(OUT,exist_ok=True); SZ=4096
b=open(AI+NAME+'.glb','rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); B=b[28+n:]
def acc(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']];t={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];return np.frombuffer(B,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
p=j['meshes'][0]['primitives'][0]; P=acc(p['attributes']['POSITION']).astype(float); N=acc(p['attributes']['NORMAL']).astype(float); UV=acc(p['attributes']['TEXCOORD_0']).astype(float)%1.0000001; F=acc(p['indices']).reshape(-1,3).astype(np.int64)
def im(i): v=j['bufferViews'][j['images'][j['textures'][i]['source']]['bufferView']]; return np.asarray(Image.open(io.BytesIO(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB'))
mt=j['materials'][0]; C=im(mt['pbrMetallicRoughness']['baseColorTexture']['index']); NM=im(mt['normalTexture']['index']); ORM=im(mt['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
turn=lambda q:np.stack([-q[:,2],q[:,1],q[:,0]],1); P=turn(P); N=turn(N); P0=P.copy()
@nb.njit(cache=True)
def raster(S,Z,A,F,W,H):
    """S screen xy, Z depth (larger is nearer), A attributes"""
    zb=np.full((H,W),-1e9); out=np.zeros((H,W,A.shape[1])); tri=np.full((H,W),-1,np.int64)
    for f in range(F.shape[0]):
        a,b,c=F[f]; x0,y0=S[a];x1,y1=S[b];x2,y2=S[c]; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-12: continue
        for y in range(max(0,int(np.ceil(min(y0,y1,y2)-.5))),min(H-1,int(np.floor(max(y0,y1,y2)-.5)))+1):
            for x in range(max(0,int(np.ceil(min(x0,x1,x2)-.5))),min(W-1,int(np.floor(max(x0,x1,x2)-.5)))+1):
                px,py=x+.5,y+.5; w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d; w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d; w0=1-w1-w2
                if w0<-1e-4 or w1<-1e-4 or w2<-1e-4: continue
                z=w0*Z[a]+w1*Z[b]+w2*Z[c]
                if z>zb[y,x]:
                    zb[y,x]=z; tri[y,x]=f
                    for k in range(A.shape[1]): out[y,x,k]=w0*A[a,k]+w1*A[b,k]+w2*A[c,k]
    return zb,out,tri
def fit(photo):
    a=photo.astype(float); bg=cv2.GaussianBlur(a[:,[8]*1],(1,61),0); d=np.abs(a-(a[:,6:14].mean(1,keepdims=True)*np.linspace(1,0,a.shape[1])[None,:,None]+a[:,-14:-6].mean(1,keepdims=True)*np.linspace(0,1,a.shape[1])[None,:,None])).sum(-1); return d
def view(sign,file):
    """camera on +Z (sign 1) or -Z; returns photo resampled into the model's own front view, at photo scale"""
    ph=np.asarray(Image.open(AI+file).convert('RGB')); H,W=ph.shape[:2]; d=fit(ph); m=(d>48).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8)); k,lb,st,_=cv2.connectedComponentsWithStats(m); keep=np.isin(lb,1+np.where(st[1:,4]>.04*st[1:,4].max())[0]); xs=np.where(keep.sum(0)>5)[0]; ys=np.where(keep.sum(1)>5)[0]; ys=ys[ys<H*.985]
    f=cv2.morphologyEx(((d>44)&keep).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); k,lb,st,_=cv2.connectedComponentsWithStats(1-f); f[np.isin(lb,1+np.where(st[1:,4]<9000)[0])&(lb>0)]=1; global FG; FG=cv2.GaussianBlur(cv2.erode(cv2.morphologyEx(f,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)),np.ones((7,7),np.uint8)).astype(np.float32),(0,0),1.5)
    return ph,(xs[0],xs[-1],ys[0],ys[-1])
def register(sign,file):
    ph,(x0,x1,y0,y1)=view(sign,file); H,W=ph.shape[:2]
    sx=P[:,0]*sign; s=(x1-x0)/np.ptp(sx); s2=(y1-y0)/np.ptp(P[:,1]); s=s2 if abs(s/s2-1)>.03 else (s+s2)/2; S=np.stack([(x0+x1)/2+(sx-(sx.min()+sx.max())/2)*s,y0+(P[:,1].max()-P[:,1])*s],1)
    print(NAME,file,'scale x/y',round(((x1-x0)/np.ptp(sx))/s2,3),'px per unit',round(s))
    zb,uv,tri=raster(S,P[:,2]*sign,UV,F,W,H); m=tri>=0; T=C.shape[0]; r=cv2.remap(C,(uv[...,0]*T-.5).astype(np.float32),(uv[...,1]*T-.5).astype(np.float32),cv2.INTER_LINEAR)
    bg=np.median(ph[:80,:80].reshape(-1,3),0); r=np.where(m[...,None],r,bg.astype(np.uint8)).astype(np.uint8)
    # dense flow from model view to photograph, coarse to fine
    g=lambda a:cv2.createCLAHE(2.0,(12,16)).apply(cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)); a_,b_=g(r),g(ph)
    fl=np.zeros((H,W,2),np.float32)
    for sc,sm in(((.25,9),(.5,7),(1,5)) if sign>0 else ((.25,12),(.5,16))):
        A_,B_=[cv2.resize(q,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA) for q in(a_,b_)]; f0=cv2.resize(fl,(A_.shape[1],A_.shape[0]))*sc; h,w=A_.shape; gx,gy=np.meshgrid(np.arange(w),np.arange(h)); Bw=cv2.remap(B_,(gx+f0[...,0]).astype(np.float32),(gy+f0[...,1]).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setVariationalRefinementAlpha(30); dis.setVariationalRefinementGamma(12); d=dis.calc(A_,Bw,None); d=np.stack([cv2.medianBlur(d[...,k],5) for k in(0,1)],-1); mm=cv2.resize(m.astype(np.float32),(w,h)); K=(0,0); d=cv2.GaussianBlur(d*mm[...,None],K,sm)/(cv2.GaussianBlur(mm,K,sm)[...,None]+1e-4); f0=f0+d; fl=cv2.resize(f0,(W,H))/sc
    gx,gy=np.meshgrid(np.arange(W),np.arange(H)); wp=cv2.remap(ph,(gx+fl[...,0]).astype(np.float32),(gy+fl[...,1]).astype(np.float32),cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_REPLICATE)
    return dict(S=S,s=s,zb=zb,m=m,r=r,fl=fl,wp=wp,ph=ph,sign=sign)
if __name__=='__main__' and '--look' in sys.argv:
    R=register(1,NAME+'_f.png'); y0=int(R['S'][:,1].min()); cx=int(R['S'][:,0].mean()); box=(cx-230,y0-10,cx+230,y0+500); f=lambda a:Image.fromarray(a).crop(box).resize((460,510)); O=Image.new('RGB',(1840,510)); [O.paste(f(q),(460*i,0)) for i,q in enumerate((R['r'],R['ph'],R['wp'],((R['wp'].astype(int)+R['r'])//2).astype(np.uint8)))]; O.save(f'/tmp/lk_{NAME}.png'); print('flow in face',np.abs(R['fl'][y0:y0+400,cx-150:cx+150]).mean())

sst=lambda a,b_,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b_-a),0,1))
def main():
    T=C.shape[0]; base=cv2.resize(C,(SZ,SZ),interpolation=cv2.INTER_CUBIC).astype(np.float32); S=np.stack([UV[:,0]*SZ,UV[:,1]*SZ],1)
    Nn=N/np.linalg.norm(N,axis=1,keepdims=True); _,at,tri=raster(S,np.zeros(len(P)),np.concatenate([P,Nn],1),F,SZ,SZ); cov=tri>=0; pos=at[...,:3][cov]; nor=at[...,3:][cov]; num=np.zeros((len(pos),3),np.float32); den=np.zeros(len(pos),np.float32); hn=np.zeros(len(pos),np.float32)
    for sign,file in((1,NAME+'_f.png'),(-1,NAME+'_b.png')):
        R=register(sign,file); H,W=R['m'].shape; m=R['m'].astype(np.float32); K=(0,0); bl=lambda a,sg:cv2.GaussianBlur(a.astype(np.float32)*m[...,None],K,sg)/(cv2.GaussianBlur(m,K,sg)[...,None]+1e-4)
        lo_r,lo_w=bl(R['r'],11),bl(R['wp'],11); col=np.clip(R['wp']+(lo_r-lo_w)*(.75 if sign>0 else .12),0,255).astype(np.float32); bad=np.abs(lo_r-lo_w).sum(-1); ok=1-sst(90,190,bad) if sign>0 else np.ones_like(bad)
        fg=cv2.remap(FG,*[(q+R['fl'][...,k]).astype(np.float32) for k,q in enumerate(np.meshgrid(np.arange(W),np.arange(H)))],cv2.INTER_LINEAR); ok*=sst(.5,.98,fg); jump=np.abs(np.gradient(R['fl'][...,0])[1])+np.abs(np.gradient(R['fl'][...,1])[0]); ok*=1-sst(.35,.9,cv2.GaussianBlur(jump.astype(np.float32),K,2))
        er=cv2.erode(R['m'].astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32); ok=cv2.GaussianBlur((ok*er).astype(np.float32),K,1.5)
        lum=R['wp'].astype(np.float32)@np.array([.3,.59,.11],np.float32); hf=cv2.GaussianBlur(lum,K,.7)-cv2.GaussianBlur(lum,K,3.5); sd=cv2.GaussianBlur(np.abs(hf),K,12)+2.5; hf=np.clip(hf/sd,-2.5,2.5)*np.minimum(sd,7)
        sx=pos[:,0]*sign; x0=R['S'][0,0]-P[0,0]*sign*R['s']; y0=R['S'][0,1]+P[0,1]*R['s']; u=(x0+sx*R['s']-.5).astype(np.float32); v=(y0-pos[:,1]*R['s']-.5).astype(np.float32); q=lambda a,i=cv2.INTER_LINEAR:np.concatenate([cv2.remap(a,u[k:k+30000,None],v[k:k+30000,None],i) for k in range(0,len(u),30000)])
        zf=np.where(R['zb']<-1e8,-9,R['zb']).astype(np.float32); vis=sst(-.022,-.010,pos[:,2]*sign-q(zf,cv2.INTER_NEAREST).ravel()); w=sst(.18,.52,nor[:,2]*sign)*vis*q(ok).ravel(); w=w.astype(np.float32); num+=q(col,cv2.INTER_CUBIC).reshape(-1,3)*w[:,None]; hn+=q(hf).ravel()*w; den+=w
        print(NAME,file,'covered',round(float((w>.5).mean()),3))
    k=np.minimum(1,den)[:,None]; 
    # carry the corrected tone round to the parts neither photograph sees: match by place and by colour
    from scipy.spatial import cKDTree
    ij=np.clip((UV*SZ).astype(int),0,SZ-1); full=np.zeros((SZ,SZ),np.float32); full[cov]=den; tmp=np.zeros((SZ,SZ,3),np.float32); tmp[cov]=num/np.maximum(den,1e-3)[:,None]; bb=cv2.GaussianBlur(base,(0,0),3); tb=cv2.GaussianBlur(tmp*(full>.6)[...,None],(0,0),3)/(cv2.GaussianBlur((full>.6).astype(np.float32),(0,0),3)[...,None]+1e-3)
    vb=bb[ij[:,1],ij[:,0]]; g_=full[ij[:,1],ij[:,0]]>.6; ft=np.concatenate([P*3,vb/255*2.4],1); dv=(tb[ij[:,1],ij[:,0]]-vb); tr=cKDTree(ft[g_]); ds,ix_=tr.query(ft,k=24); ww=np.exp(-ds*6)+1e-6; dl=(dv[g_][ix_]*ww[...,None]).sum(1)/ww.sum(1,keepdims=True); _,da,_=raster(S,np.zeros(len(P)),np.clip(dl,-90,90),F,SZ,SZ); base[cov]+=da[cov].astype(np.float32)*.9
    out=base.copy(); out[cov]=base[cov]*(1-k)+num/np.maximum(den,1e-3)[:,None]*k; h=np.zeros((SZ,SZ),np.float32); h[cov]=hn/np.maximum(den,1)
    from scipy import ndimage as ndi
    dd,ix=ndi.distance_transform_edt(~cov,return_indices=True); g=(dd>0)&(dd<14); out[g]=out[ix[0][g],ix[1][g]]; h[g]=h[ix[0][g],ix[1][g]]
    Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save(OUT+NAME+'_c.png',compress_level=1)
    h2=cv2.resize(h,(2048,2048),interpolation=cv2.INTER_AREA); nm=cv2.resize(NM,(2048,2048)).astype(np.float32)/127.5-1; gx=cv2.Sobel(h2,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(h2,cv2.CV_32F,0,1,ksize=3)/8; nm[...,0]-=gx*.085; nm[...,1]+=gy*.085; nm/=np.linalg.norm(nm,axis=-1,keepdims=True); Image.fromarray(np.clip((nm*.5+.5)*255,0,255).astype(np.uint8)).save(OUT+NAME+'_n.png',compress_level=1)
    if '--sheet' in sys.argv: # model's own view with the new colour
        r2=[]
        for sign in(1,-1):
            W,H=900,1200; s=H*.96/np.ptp(P[:,1]); Q=np.stack([W/2+P[:,0]*sign*s,H*.02+(P[:,1].max()-P[:,1])*s],1); _,uv,t_=raster(Q,P[:,2]*sign,UV,F,W,H); im_=cv2.remap(out,(uv[...,0]*SZ-.5).astype(np.float32),(uv[...,1]*SZ-.5).astype(np.float32),cv2.INTER_AREA); im_[t_<0]=200; r2.append(im_.astype(np.uint8))
        Image.fromarray(np.concatenate(r2,1)).save(f'/tmp/re_{NAME}.jpg',quality=90)
if __name__=='__main__' and '--look' not in sys.argv: main()
