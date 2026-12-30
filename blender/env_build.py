"""Ruined plaza kit: Doric order, rotunda, tower, balustrades, trees, distant buildings; Voronoi pre-fracture. -> public/env/arena.glb, far.glb, layout.json, blend/environment.blend"""
import bpy,bmesh,math,json,numpy as np
from mathutils import Vector,Matrix
ROOT='/home/claude/aftertide'; rng=np.random.default_rng(7); TAU=2*math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); scn=bpy.context.scene
def b3(p): return Vector((p[0],-p[2],p[1]))
class M:
    """tiny Y-up mesh builder, vertex colour = (cavity, interior, tone)"""
    def __init__(s): s.v=[];s.f=[];s.c=[];s.uv=None
    def add(s,V,F,c=(1,0,.5)): o=len(s.v); s.v+=[tuple(v) for v in V]; s.f+=[[i+o for i in f] for f in F]; s.c+= [c]*len(V) if not isinstance(c,list) else c; return s
def box(m,x0,x1,y0,y1,z0,z1,c=(1,0,.5),fn=None):
    V=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]; V=[fn(v) if fn else v for v in V]; return m.add(V,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]],c)
def lathe(m,prof,n=24,c=(1,0,.5),rf=None,cap=True):
    V=[];F=[]
    for r,y in prof:
        for k in range(n): a=TAU*k/n; q=rf(a,r,y) if rf else r; V.append((math.cos(a)*q,y,math.sin(a)*q))
    for i in range(len(prof)-1):
        for k in range(n): F.append([i*n+k,(i+1)*n+k,(i+1)*n+(k+1)%n,i*n+(k+1)%n])
    if cap: F+=[list(range(n)),[(len(prof)-1)*n+k for k in range(n)][::-1]]
    return m.add(V,F,c)
MATS={}
def mat(n,col=(.6,.54,.45),met=0,ro=.8):
    if n not in MATS: a=bpy.data.materials.new(n); a.use_nodes=True; b=a.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Metallic'].default_value=met; b.inputs['Roughness'].default_value=ro; MATS[n]=a
    return MATS[n]
def obj(name,m,material='stone',coll=None,bev=0,smooth=35):
    me=bpy.data.meshes.new(name); me.from_pydata([b3(v) for v in m.v],[],m.f); me.materials.append(mat(material))
    ca=me.color_attributes.new('Color','FLOAT_COLOR','POINT'); 
    for i,c in enumerate(m.c): ca.data[i].color=(*c,1)
    if m.uv: l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array(m.uv,np.float32).ravel())
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces) if material not in('foliage',) else None
    if bev:
        ed=[e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0)>1.0]; bmesh.ops.bevel(bm,geom=ed,offset=bev,segments=1,affect='EDGES',profile=.5)
        cl=bm.verts.layers.float_color.get('Color')
        for v in bm.verts:
            for k in range(3): v.co[k]+=0
    if smooth:
        for f in bm.faces: f.smooth=True
        for e in bm.edges:
            if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(smooth): e.smooth=False
    bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); (coll or scn.collection).objects.link(o); return o
KIT=bpy.data.collections.new('kit'); scn.collection.children.link(KIT); FRA=bpy.data.collections.new('fracture'); scn.collection.children.link(FRA); FAR=bpy.data.collections.new('far'); scn.collection.children.link(FAR)
def chip(o,amt,seed):
    """break the arrises: random plane cuts at corners"""
    r=np.random.default_rng(seed); bm=bmesh.new(); bm.from_mesh(o.data); cs=[v.co.copy() for v in bm.verts]; c=sum(cs,Vector())/len(cs); cl=bm.verts.layers.float_color.get('Color'); ext=max((v-c).length for v in cs)
    for _ in range(amt):
        q=cs[r.integers(len(cs))]; n=(q-c)+Vector(r.normal(0,.35,3)*ext); n.normalize(); d=max((v-c).dot(n) for v in cs); g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=c+n*(d-r.uniform(.02,.09)*ext),plane_no=n,clear_outer=True); ed=[e for e in g['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
        if ed:
            f=bmesh.ops.edgeloop_fill(bm,edges=ed).get('faces',[]); 
            for x in f:
                x.smooth=False
                for v in x.verts: v[cl]=(.9,.6,.5,1)
    bm.to_mesh(o.data); bm.free()
def fracture(o,n,seed,aniso=(1,1,1)):
    r=np.random.default_rng(seed); me=o.data; P=np.array([v.co for v in me.vertices]); lo,hi=P.min(0),P.max(0); S=lo+(hi-lo)*(r.random((n,3))*.86+.07); S=[Vector(s) for s in S]; k=0; A=Vector(aniso)
    for i,s in enumerate(S):
        bm=bmesh.new(); bm.from_mesh(me); cl=bm.verts.layers.float_color.get('Color'); ok=True
        for j,t in enumerate(S):
            if i==j or not bm.faces: continue
            n_=(t-s); mid=(s+t)/2; no=n_.normalized(); no=(no+Vector(r.normal(0,.0,3))).normalized(); g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=mid,plane_no=no,clear_outer=True); ed=[e for e in g['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
            if ed:
                try: fs=bmesh.ops.triangle_fill(bm,use_beauty=True,use_dissolve=True,edges=ed)['geom']
                except Exception: fs=[]
                nv=set()
                for f in fs:
                    if isinstance(f,bmesh.types.BMFace): f.smooth=False; nv|=set(f.verts); [setattr(e,'smooth',False) for e in f.edges]
        if len(bm.faces)<4: bm.free(); continue
        # interior faces: split them off so they carry their own colour
        inner=[f for f in bm.faces if not f.smooth]; 
        if inner: bmesh.ops.split(bm,geom=inner); 
        for f in bm.faces:
            if not f.smooth:
                for v in f.verts: v[cl]=(.92,1,.5,1)
        c=sum((v.co for v in bm.verts),Vector())/len(bm.verts); bmesh.ops.translate(bm,verts=bm.verts,vec=-c); m2=bpy.data.meshes.new(f'{o.name}_c{k}'); bm.to_mesh(m2); bm.free(); m2.materials.append(me.materials[0]); q=bpy.data.objects.new(m2.name,m2); FRA.objects.link(q); q.location=c; k+=1
    return k
LAY=[]; PIECES={}
def put(piece,pos,yaw=0,scale=1,sup=None,hp=1.,tag='',tilt=(0,0),st=1): LAY.append(dict(p=piece,x=[round(float(a),4) for a in pos],r=round(float(yaw),5),s=round(float(scale),4) if not hasattr(scale,'__len__') else [round(float(a),4) for a in scale],u=sup if sup is not None else -1,hp=hp,t=tag,q=[round(float(a),4) for a in tilt],st=st)); return len(LAY)-1
def vnoise(p,f,sd):
    r=np.random.default_rng(sd).random((16,16,16)); q=np.asarray(p)*f+50; i=np.floor(q).astype(int); t=q-i; t=t*t*(3-2*t); o=0
    for a in(0,1):
        for b_ in(0,1):
            for c in(0,1): o=o+r[(i[:,0]+a)%16,(i[:,1]+b_)%16,(i[:,2]+c)%16]*np.abs(1-a-t[:,0])*np.abs(1-b_-t[:,1])*np.abs(1-c-t[:,2])
    return o
# ---------------- Doric order (lower radius .62 m, height 6.9 m, 20 flutes, entasis) ----------------
RL,RU,HS=.62,.475,6.05; ND=5
def rad(y): t=y/HS; return RL+(RU-RL)*t+ .030*math.sin(math.pi*min(1,t*1.02))**1.0*(1-t*.35)
def flute(a,r,y): 
    u=(a/TAU*20)%1; s=(u-.5)*2; return r*(1-.052*math.sqrt(max(0,1-s*s)))
for i in range(ND):
    m=M(); y0,y1=i*HS/ND,(i+1)*HS/ND; ys=np.linspace(y0,y1,9); prof=[(rad(y0)*.985,0)]+[(rad(y),y-y0) for y in ys if 0<1]; prof[1]=(rad(y0+.012),.012); prof[-1]=(rad(y1-.012),y1-y0-.012); prof.append((rad(y1)*.985,y1-y0)); n=160
    lathe(m,prof,n,rf=flute); m.c=[((.55+.45*(math.hypot(v[0],v[2])/rad(min(HS,y0+v[1])))**9) ,0,.4+.05*i) for v in m.v]
    q_=np.array(m.v); c_=np.hypot(q_[:,0],q_[:,2])>.2; hh_=HS/ND; ed=np.minimum(q_[:,1],hh_-q_[:,1]); n1=vnoise(q_,6,200+i);n2=vnoise(q_,17,210+i); bite=np.exp(-ed/.05)*(.05*np.clip(n1-.55,0,1)*2.4)+.006*(n2-.5); q_[:,[0,2]]*=(1-bite*c_/np.maximum(np.hypot(q_[:,0],q_[:,2]),.2))[:,None]; m.v=[tuple(v) for v in q_]
    o=obj(f'drum{i}',m,coll=KIT,smooth=28); PIECES[o.name]=fracture(o,6,10+i)
m=M(); g=.04
prof=[(RU*.985,0),(RU,.02),(RU,.10),(RU*.975,.105),(RU*.975,.118),(RU,.123),(RU,.140),(RU*1.045,.150),(RU*1.045,.163),(RU*1.075,.170),(RU*1.075,.183),(RU*1.11,.192)]
for t in np.linspace(.08,1,9): prof.append((RU*1.11+(.76-RU*1.11)*math.sin(t*1.42)/math.sin(1.42)*(.35+.65*t),.192+.235*t))
prof.append((.735,.45)); lathe(m,prof,60); box(m,-.78,.78,.45,.70,-.78,.78); o=obj('capital',m,coll=KIT,bev=.012); PIECES['capital']=fracture(o,6,31)
HC=HS+.70
# ---------------- entablature bay, radial plan ----------------
RC=18.4; NB=38; DA=TAU/NB; BAY=2*RC*math.sin(DA/2)
def bay(m,a0,a1,r0,r1,y0,y1,c=(1,0,.5),seg=3):
    V=[];F=[]
    for i in range(seg+1):
        a=a0+(a1-a0)*i/seg
        for r,y in((r0,y0),(r1,y0),(r1,y1),(r0,y1)): V.append((math.sin(a)*r,y,math.cos(a)*r-RC))
    for i in range(seg):
        for k in range(4): F.append([i*4+k,i*4+(k+1)%4,(i+1)*4+(k+1)%4,(i+1)*4+k])
    F+=[[0,1,2,3],[seg*4+3,seg*4+2,seg*4+1,seg*4]]; m.add(V,F,c)
def entab(m):
    h=DA/2*.9985; i,ou=RC-.52,RC+.52
    bay(m,-h,h,i,ou,0,.62); bay(m,-h,h,i-.035,ou+.035,.62,.70)            # architrave, taenia
    bay(m,-h,h,i+.03,ou-.03,.70,1.38,(.8,0,.42))                              # frieze ground
    trig=.31/RC
    for ce in(-h+trig/2+.0002,0,h-trig/2-.0002):
        w=trig
        for s,(ri,ro) in((-1,(i-.03,i+.06)),(1,(ou-.06,ou+.03))):
            for k in(-1,0,1): bay(m,ce+k*w/3-w*.115,ce+k*w/3+w*.115,ri,ro,.70,1.30,(1,0,.55),1)
            bay(m,ce-w/2,ce+w/2,ri,ro,1.29,1.38,(1,0,.55),1); bay(m,ce-w/2,ce+w/2,(i-.035 if s<0 else ou-.02),(i+.02 if s<0 else ou+.035),.565,.622,(1,0,.55),1)
            for k in range(6): a=ce+(k-2.5)*w/6.2; bay(m,a-w*.05,a+w*.05,(i-.03 if s<0 else ou-.0),(i if s<0 else ou+.03),.525,.566,(.9,0,.5),1)
    bay(m,-h,h,i-.10,ou+.10,1.38,1.46); 
    for k in range(5):
        ce=(-2+k)*DA*.2; bay(m,ce-trig*.42,ce+trig*.42,i-.40,ou+.40,1.44,1.505,(.8,0,.5),1)
    bay(m,-h,h,i-.46,ou+.46,1.50,1.70); bay(m,-h,h,i-.52,ou+.52,1.70,1.80,(1,0,.6)); bay(m,-h,h,i-.50,ou+.50,1.80,1.84,(1,0,.6))
m=M(); entab(m); o=obj('entab',m,coll=KIT); 
# a clean solid hull drives the fracture, so chunks are watertight
m=M(); h=DA/2*.9985; i_,ou=RC-.52,RC+.52; bay(m,-h,h,i_,ou,0,1.42); f1=obj('entabA',m,coll=FRA); nA=fracture(f1,8,41); m=M(); bay(m,-h,h,i_-.46,ou+.46,1.42,1.84); f2=obj('entabB',m,coll=FRA); nB=fracture(f2,6,42)
k=0
for nm,nn in(('entabA',nA),('entabB',nB)):
    for j in range(nn): q=bpy.data.objects[f'{nm}_c{j}']; q.name=f'entab_c{k}'; q.data.name=q.name; k+=1
for f in(f1,f2): bpy.data.objects.remove(f)
PIECES['entab']=k
# stylobate step block under each bay
m=M(); bay(m,-DA/2,DA/2,RC-.95,RC+1.05,-.34,.34); bay(m,-DA/2,DA/2,RC-1.35,RC+1.45,-.34,.17); obj('step',m,coll=KIT,bev=.02)
# ---------------- ashlar: curved rotunda and tower blocks ----------------
def ash(name,R,da,h,th,seed,proj=0):
    """dense block: every face is a grid, arrises are worn back by noise, faces are tooled and pitted"""
    nx,ny,nz=11,6,5; idx={}; V=[];F=[]
    def edge(u): return np.sign(u-.5)*(abs(u-.5)*2)**.72*.5+.5   # cluster cells near the arrises
    def vid(i,j,k):
        if (i,j,k) not in idx: idx[(i,j,k)]=len(V); V.append((edge(i/nx),edge(j/ny),edge(k/nz)))
        return idx[(i,j,k)]
    for i in range(nx):
        for j in range(ny): F.append([vid(i,j,0),vid(i,j+1,0),vid(i+1,j+1,0),vid(i+1,j,0)]); F.append([vid(i,j,nz),vid(i+1,j,nz),vid(i+1,j+1,nz),vid(i,j+1,nz)])
    for i in range(nx):
        for k in range(nz): F.append([vid(i,0,k),vid(i+1,0,k),vid(i+1,0,k+1),vid(i,0,k+1)]); F.append([vid(i,ny,k),vid(i,ny,k+1),vid(i+1,ny,k+1),vid(i+1,ny,k)])
    for j in range(ny):
        for k in range(nz): F.append([vid(0,j,k),vid(0,j,k+1),vid(0,j+1,k+1),vid(0,j+1,k)]); F.append([vid(nx,j,k),vid(nx,j+1,k),vid(nx,j+1,k+1),vid(nx,j,k+1)])
    U=np.array(V); W_=R*da; g_=.005; S=np.array([W_-2*g_,h-.008,th]); L_=(U-.5)*S; d=np.sort(S/2-np.abs(L_),1); e2=d[:,1] # distance to the nearest arris
    n1=vnoise(L_,5,seed);n2=vnoise(L_,13,seed+1);n3=vnoise(L_,2.2,seed+2); wear=np.exp(-e2/.045)*(.010+.030*n1**2+.05*np.clip(n3-.62,0,1)*2.2)+.010*(n2-.5)*np.clip(1-np.exp(-e2/.02),0,1); dirn=-np.sign(L_)*np.exp(-(S/2-np.abs(L_))/.03); L_=L_+dirn*wear[:,None]; V=[]
    for x,y,z in L_: a=x/R; r=R+th/2+z; V.append((math.sin(a)*r,y+h/2,math.cos(a)*r-R-th/2))
    m=M(); m.add(V,F,(1,0,.5)); obj(name,m,coll=KIT,smooth=50); PIECES[name]=0
RW,NW,HW,TW=21.0,92,.56,.78; RT,NT_,HT,TT=2.75,15,.60,.72
for k in range(4): ash(f'ash{k}',RW,TAU/NW,HW,TW,60+k); ash(f'tow{k}',RT,TAU/NT_,HT,TT,70+k)
# pilaster, lintel, niche slab
m=M(); box(m,-.42,.42,0,.18,-.16,.16); box(m,-.34,.34,.18,4.9,-.11,.11); box(m,-.40,.40,4.9,5.02,-.15,.15); box(m,-.46,.46,5.02,5.20,-.20,.20)
for x in(-.2,0,.2): box(m,x-.055,x+.055,.5,4.7,-.135,-.10,(.9,0,.6))
o=obj('pilaster',m,coll=KIT,bev=.012); PIECES['pilaster']=fracture(o,7,81)
m=M(); box(m,-2.05,2.05,0,.62,-.46,.46); box(m,-2.2,2.2,.62,.78,-.56,.56); o=obj('lintel',m,coll=KIT,bev=.02); PIECES['lintel']=fracture(o,6,82)
# ---------------- balustrade ----------------
m=M(); L=2.3; box(m,-L/2,L/2,0,.16,-.20,.20); box(m,-L/2,L/2,.86,1.02,-.21,.21); box(m,-L/2,L/2,.82,.87,-.16,.16)
bp=[(.10,.16),(.10,.20),(.065,.22),(.075,.26),(.115,.36),(.118,.42),(.09,.52),(.055,.64),(.05,.70),(.075,.72),(.075,.745),(.055,.76),(.10,.79),(.10,.83)]
for k in range(6): q=M(); lathe(q,bp,12); x=-L/2+.38*(k+.55); m.add([(v[0]+x,v[1],v[2]) for v in q.v],q.f,q.c)
box(m,L/2-.24,L/2+.02,0,1.10,-.24,.24); o=obj('balus',m,coll=KIT,bev=.0); 
pts=[]
def comp(name,ms):
    for k,mm in enumerate(ms):
        c=np.mean(np.array(mm.v),0); mm.v=[tuple(np.array(v)-c) for v in mm.v]; q=obj(f'{name}_c{k}',mm,coll=FRA); q.location=b3(c)
    PIECES[name]=len(ms)
ms=[]
for a,b_ in((-L/2,-.45),(-.45,.4),(.4,L/2-.24)): 
    q=M();box(q,a,b_,.82,1.02,-.21,.21,(1,.3,.5));ms.append(q); q=M();box(q,a,b_,0,.16,-.20,.20,(1,.3,.5));ms.append(q)
for k in range(6): q=M(); lathe(q,bp,10); x=-L/2+.38*(k+.55); q.v=[(v[0]+x,v[1],v[2]) for v in q.v]; ms.append(q)
q=M(); box(q,L/2-.24,L/2+.02,0,1.10,-.24,.24); ms.append(q); comp('balus',ms)
# fallen blocks and rubble
for k in range(5):
    m=M(); s=rng.uniform(.5,1,3); box(m,-.5*s[0],.5*s[0],-.35*s[1],.35*s[1],-.4*s[2],.4*s[2],(.95,.7,.5)); o=obj(f'rub{k}',m,coll=KIT,smooth=20); chip(o,9,90+k); PIECES[o.name]=0
# bronze tripod brazier
m=M(); lathe(m,[(.05,.95),(.30,1.0),(.46,1.14),(.50,1.25),(.53,1.27),(.53,1.31),(.47,1.31),(.42,1.18),(.02,1.10)],24,cap=False)
for k in range(3):
    a=TAU*k/3
    for i in range(6): t0,t1=i/6,(i+1)/6; q=M(); r0=.40+.10*math.sin(t0*3.1)*-1; r1=.40+.10*math.sin(t1*3.1)*-1; lathe(q,[(.028,t0*1.06),(.028,t1*1.06)],8); m.add([(v[0]+math.cos(a)*(r0+(r1-r0)*(v[1]-t0*1.06)/(1.06/6)),v[1],v[2]+math.sin(a)*(r0+(r1-r0)*(v[1]-t0*1.06)/(1.06/6))) for v in q.v],q.f,q.c)
lathe(m,[(.33,.42),(.36,.42),(.36,.46),(.33,.46)],24,cap=False); obj('brazier',m,'bronze',coll=KIT); mat('bronze',(.42,.26,.12),1,.42)
for k,(pr,hd) in enumerate((([(.03,0),(.05,.05),(.13,.20),(.20,.42),(.215,.58),(.17,.72),(.075,.80),(.062,.90),(.085,.95),(.085,.975),(.055,.975),(.045,.90)],(.60,.90,.085)),([(.10,0),(.12,.03),(.26,.30),(.31,.55),(.27,.76),(.17,.86),(.16,.90),(.20,.93),(.20,.95),(.15,.95),(.14,.88)],None))):
    m=M(); lathe(m,pr,28,rf=lambda a,r,y:r*(1+.012*math.sin(a*3+y*9)),cap=False); m.f.append(list(range(28)))
    if hd:
        for sg in(1,-1):
            pts=[(sg*(.06+.11*math.sin(t*math.pi)**.7+.04*(1-t)),hd[0]+.10+(hd[1]-hd[0]-.10)*t,0) for t in np.linspace(0,1,9)]
            for a_,b_ in zip(pts,pts[1:]): q=M(); lathe(q,[(.016,0),(.016,1)],7,cap=False); m.add([(a_[0]+(b_[0]-a_[0])*v[1]+v[0],a_[1]+(b_[1]-a_[1])*v[1],v[2]) for v in q.v],q.f,q.c)
    m.c=[(2.5,0,.3+.4*k)]*len(m.v); o=obj(f'jar{k}',m,coll=KIT,smooth=50); PIECES[o.name]=fracture(o,6,120+k)
# ---------------- layout ----------------
def ring(r,a): return (math.sin(a)*r,math.cos(a)*r)   # a=0 -> +Z (sea side), pi -> -Z rotunda
# columns on the bays outside the rotunda arc
colidx=[k for k in range(NB) if abs((k*DA+math.pi)%TAU-math.pi)<math.radians(118) and abs((k*DA+math.pi)%TAU-math.pi)>math.radians(27)]
full={}; tops={}
for n,k in enumerate(colidx):
    a=k*DA; x,z=ring(RC,a); brk={3:2,4:1,9:3,12:2,17:1,18:3}.get(n,5) if True else 5; sup=None; y=.34
    for d in range(brk): sup=put(f'drum{d}',(x,y,z),a+rng.integers(0,20)*TAU/20,1,sup,1.6,'col'); y+=HS/ND
    if brk==5: sup=put('capital',(x,y,z),a,1,sup,1.2,'col'); full[k]=sup
    tops[k]=(brk,y)
for k in range(NB):
    a=(k+.5)*DA
    if k in tops or (k+1)%NB in tops or k in full: 
        x,z=ring(RC,a); 
    if k in full and (k+1)%NB in full: 
        x,z=ring(RC,a); put('entab',(x,.34+HC,z),a,1,[full[k],full[(k+1)%NB]],2.2,'ent')
for k in range(NB):
    a=k*DA; x,z=ring(RC,a); aa=abs((a+math.pi)%TAU-math.pi)
    if math.radians(26)<aa<math.radians(121): put('step',(x,0,z),a,1,None,99,'static')
# fallen drums
for x,z,i,yw in((14.6,3.6,3,.4),(-15.2,1.2,2,1.9),(-14.1,6.4,4,.9),(15.4,-4.2,1,2.5)): put(f'drum{i}',(x,.55 if i<3 else .5,z),yw,1,None,1.2,'fallen',(math.pi/2,0))
put('capital',(-13.7,.72,3.6),.5,1,None,1.2,'fallen',(2.5,.3)); put('capital',(14.9,.66,6.6),2.2,1,None,1.2,'fallen',(2.2,-.4))
# rotunda wall, doorway in the middle
arc=math.radians(56); prev={}; ncol=int(arc*2/(TAU/NW))
for c in range(13):
    cur={}
    for j in range(ncol):
        a=math.pi-arc+(j+.5+(c%2)*.5)*TAU/NW; off=(a-math.pi)/arc
        top=11.3-3.8*abs(off)**1.6+1.5*math.sin(off*7.3)+.9*math.sin(off*17+2)+(-2.6 if .38<off<.55 else 0)
        if c>top or a>math.pi+arc: continue
        door=abs((a-math.pi)*RW)<1.45 and c<8
        if door: continue
        x,z=ring(RW+TW/2,a); s=prev.get(j); s=[q for q in(prev.get(j),prev.get(j+(1 if c%2 else -1))) if q is not None] if c else None
        if c and not s and c>8 : s=[cur.get(j-1)] if cur.get(j-1) is not None else s
        cur[j]=put(f'ash{(j*7+c*3)%4}',(x,-.1+c*HW,z),a,1,s or None,.9,'wall')
    prev=cur
x,z=ring(RW+TW/2,math.pi); put('lintel',(x,-.1+7*HW+.02,z),math.pi,1,None,2.,'wall')
for off in(-.80,-.52,-.24,.24,.52,.80): x,z=ring(RW-.04,math.pi+off*arc); put('pilaster',(x,-.05,z),math.pi+off*arc,1,None,1.2,'wall')
# tower
tx,tz=17.5,-23.5; prev={}
for c in range(25):
    cur={}
    for j in range(NT_):
        a=(j+(c%2)*.5)*TAU/NT_; top=20.5+3.5*math.sin(a*1+.6)+1.2*math.sin(a*3)
        if c>top or (c in(9,10,11,16,17,18) and j in(2,9)): continue
        x,z=ring(RT+TT/2,a); s=[q for q in(prev.get(j),prev.get((j+(1 if c%2 else -1))%NT_)) if q is not None] if c else None; cur[j]=put(f'tow{(j*5+c)%4}',(tx+x,-.4+c*HT,tz+z),a,1,s or None,1.1,'tower')
    prev=cur
# balustrades on the sea side
nb_=22
for j in range(-nb_//2,nb_//2+1):
    a=j*2.34/19.6
    if abs(a)<math.radians(30) and j not in(4,): x,z=ring(19.6,a); put('balus',(x,0,z),a,1,None,.7,'balus')
for j in range(26):
    a=rng.random()*TAU; r=rng.uniform(17.2,20.2); x,z=ring(r,a); 
    if abs((a+math.pi)%TAU-math.pi)<.55: continue
    s=rng.uniform(.35,.95); put(f'rub{j%5}',(x,.24*s,z),rng.random()*6,s,None,.5,'rubble',(rng.uniform(-.4,.4),rng.uniform(-.4,.4)))
for j,(a,r) in enumerate(((.95,17.3),(.99,17.45),(1.03,17.25),(-1.15,17.35),(-1.19,17.5),(1.95,17.2),(1.99,17.4),(-1.98,17.3),(-2.02,17.1),(-2.35,17.6),(2.42,17.5))): x,z=ring(r,a); fl=j%4==3; put(f'jar{j%2}',(x,.02 if not fl else .24,z),rng.random()*6,rng.uniform(.95,1.25),None,.3,'jar',(1.52,0) if fl else (0,0))
for a in(.62,-.62,2.05,-2.05): x,z=ring(16.4,a); put('brazier',(x,0,z),a,1,None,99,'brazier')
json.dump(dict(pieces=PIECES,items=LAY,RC=RC,sites=json.load(open('/tmp/sites.json'))),open(ROOT+'/public/env/layout.json','w'),separators=(',',':'))
print('pieces',PIECES,'items',len(LAY))
# ---------------- trees ----------------
CELL=dict(cyp=(0,.5),olive=(.5,.5),pine=(0,0),grass=(.5,0))
def card(m,c,ux,uy,cell,sh):
    u0,v0=CELL[cell]; k=len(m.v); c=np.array(c);ux=np.array(ux);uy=np.array(uy); m.v+=[tuple(c-ux-uy),tuple(c+ux-uy),tuple(c+ux+uy),tuple(c-ux+uy)]; m.c+=[(sh,0,.5)]*4; m.f.append([k,k+1,k+2,k+3]); m.uv+=[(u0+.006,v0+.006),(u0+.494,v0+.006),(u0+.494,v0+.494),(u0+.006,v0+.494)]
def trunk(name,paths,n=7):
    m=M()
    for pts,rs in paths:
        pts=np.array(pts); V=[];F=[]
        for i,p in enumerate(pts):
            t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; t=t/np.linalg.norm(t); a=np.cross(t,[.1,.2,1.]); a/=np.linalg.norm(a); b_=np.cross(t,a)
            for k in range(n): g_=TAU*k/n; V.append(p+(a*math.cos(g_)+b_*math.sin(g_))*rs[i]*(1+.18*math.sin(g_*3+i)))
        for i in range(len(pts)-1):
            for k in range(n): F.append([i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k])
        m.add(V,F,(.8,0,.5))
    return obj(name,m,'bark',coll=KIT,smooth=80)
mat('bark',(.16,.12,.085),0,.95); mat('foliage',(.3,.35,.2),0,.9)
r=np.random.default_rng(3)
for v in range(2):
    H=9.5-v*1.5; m=M(); m.uv=[]; R0=.95-.1*v
    for i in range(150): 
        t=(i+.5)/150; y=.5+t*(H-1.0); rr=R0*(math.sin(min(1,t*3.4+.25)*math.pi/2))*(1-t**2.1)**.8; a=r.random()*TAU; q=rr*r.uniform(.45,.85); o_=np.array([math.sin(a),0,math.cos(a)]); s=r.uniform(.50,.78)*(1-.45*t); tn=np.cross([0,1,0],o_); card(m,o_*q+[0,y+s*.6,0],tn*s*.72+o_*r.normal(0,.1),np.array([0,1,0])*s*1.45+o_*.14,'cyp',.42+.58*q/R0)
    obj(f'cypress{v}_leaf',m,'foliage',coll=KIT,smooth=0); trunk(f'cypress{v}_bark',[([(0,-.3,0),(0,1.2,0),(.03,H*.7,0)],[.20,.15,.05])])
for v in range(2):
    m=M(); m.uv=[]; paths=[]; base=[(0,-.3,0),(.12*(1-2*v),.5,.05),(-.05,1.1,.12),(.05,1.6,0)]; paths.append((base,[.36,.30,.24,.20])); tips=[]
    for k in range(7):
        a=TAU*k/7+r.normal(0,.3); L=r.uniform(1.1,1.9); d=np.array([math.sin(a),r.uniform(.45,1.0),math.cos(a)]); p0=np.array(base[-1]) if k%2 else np.array(base[-2]); p1=p0+d*L*.5+r.normal(0,.12,3); p2=p0+d*L*np.array([1,.9,1]); paths.append(([p0,p1,p2],[.13,.08,.03])); tips+=[p1,p2,p2]
    for t in tips:
        for _ in range(8): c=t+r.normal(0,.42,3)*[1,.62,1]; a=r.random()*TAU; n_=r.normal(0,1,3); ux=np.cross(n_,[0,1,0]); ux/=np.linalg.norm(ux); uy=np.cross(ux,n_); uy/=np.linalg.norm(uy); s=r.uniform(.42,.66); card(m,c,ux*s,uy*s,'olive',np.clip(.55+(c[1]-2.2)*.28,.35,1))
    obj(f'olive{v}_leaf',m,'foliage',coll=KIT,smooth=0); trunk(f'olive{v}_bark',paths,8)
m=M(); m.uv=[]; paths=[([(0,-.4,0),(.15,2.5,.1),(.05,5.2,.25),(.3,7.4,.2)],[.30,.23,.18,.11])]
for k in range(11):
    a=TAU*k/11*2.4; L=r.uniform(1.6,2.9); p0=np.array([.2,5.2+k*.22,.2]); p1=p0+np.array([math.sin(a)*L,1.0+r.random()*.5,math.cos(a)*L]); paths.append(([p0,(p0+p1)/2+[0,-.1,0],p1],[.09,.06,.03]))
    for _ in range(11): c=p1+r.normal(0,1,3)*[.75,.24,.75]; n_=np.array([r.normal(0,.55),1,r.normal(0,.55)]); ux=np.cross(n_,[math.sin(a),0,math.cos(a)]); ux/=np.linalg.norm(ux); uy=np.cross(ux,n_); uy/=np.linalg.norm(uy); s=r.uniform(.75,1.15); card(m,c,ux*s,uy*s,'pine',np.clip(.7+(c[1]-7.8)*.35,.4,1))
obj('pine0_leaf',m,'foliage',coll=KIT,smooth=0); trunk('pine0_bark',paths)
m=M(); m.uv=[]
for k in range(3): a=TAU*k/6; card(m,(0,.30,0),(math.cos(a)*.34,0,math.sin(a)*.34),(0,.31,0),'grass',1)
obj('grass0_leaf',m,'foliage',coll=KIT,smooth=0)
# ---------------- distance ----------------
def temple(name,nx,nz):
    m=M(); D=2.4; w,d=(nx-1)*D/2+1.1,(nz-1)*D/2+1.1; [box(m,-w-.9+.45*k,w+.9-.45*k,-1.5+.42*k,-1.08+.42*k,-d-.9+.45*k,d+.9-.45*k) for k in range(3)]; y=-.24
    for i in range(nx):
        for j in range(nz):
            if 0<i<nx-1 and 0<j<nz-1: continue
            q=M(); lathe(q,[(.52,0),(.40,5.2),(.42,5.25),(.62,5.5)],10,cap=False); x,z=(i-(nx-1)/2)*D,(j-(nz-1)/2)*D; m.add([(v[0]+x,v[1]+y,v[2]+z) for v in q.v],q.f,q.c); box(m,x-.64,x+.64,y+5.5,y+5.72,z-.64,z+.64)
    box(m,-w+.45,w-.45,y+5.72,y+6.9,-d+.45,d-.45); box(m,-w-.1,w+.1,y+6.9,y+7.2,-d-.1,d+.1); box(m,-w+3,w-3,y,y+5.7,-d+3.4,d-3.4,(.6,0,.4)); ap=y+7.2+w*.36
    m.add([(-w-.1,y+7.2,-d-.1),(w+.1,y+7.2,-d-.1),(0,ap,-d-.1),(-w-.1,y+7.2,d+.1),(w+.1,y+7.2,d+.1),(0,ap,d+.1)],[[0,2,1],[3,4,5],[0,3,5,2],[1,2,5,4]],(1,0,.9)); obj(name,m,coll=FAR,smooth=40)
temple('temple_a',6,11); temple('temple_b',6,9)
hf=np.load('/tmp/hfar.npy'); cs=1400/1024
def H(x,z): i=int((x+700)/cs);j=int((z+700)/cs); return float(hf[np.clip(j,0,1023),np.clip(i,0,1023)])
mt=M(); mr=M(); mw=M(); st=json.load(open('/tmp/sites.json')); cx,cz=200,-240; hs=0; occ=[]
for _ in range(9000):
    x=cx+r.normal(0,34);z=cz+r.normal(0,24); y=H(x,z)
    if y<-7.6 or y>34 or hs>230: continue
    if any((x-a)**2+(z-b)**2<(5.4)**2 for a,b in occ): continue
    occ.append((x,z)); hs+=1; w,d=r.uniform(2.2,3.6),r.uniform(2.6,4.4); hh=r.choice([3.2,5.6,5.8,8.2],p=[.35,.3,.2,.15]); ya=math.atan2(-x,-z)+r.integers(0,4)*math.pi/2+r.normal(0,.12); cy,sy=math.cos(ya),math.sin(ya); T=lambda v:(x+v[0]*cy+v[2]*sy,y+v[1],z-v[0]*sy+v[2]*cy); tn=r.uniform(.2,.9); box(mt,-w,w,-3,hh,-d,d,(1,0,tn),T); e=.35; ri=hh+w*.38; mr.add([T(v) for v in((-w-e,hh-.1,-d-e),(w+e,hh-.1,-d-e),(0,ri,-d-e),(-w-e,hh-.1,d+e),(w+e,hh-.1,d+e),(0,ri,d+e))],[[0,2,1],[3,4,5],[0,3,5,2],[1,2,5,4],[0,1,4,3]],(1,0,r.uniform(.2,.8)))
    for fl in range(int(hh//2.6)):
        for s_ in(-1,1):
            for k in(-.5,.5): box(mw,k*w-.32,k*w+.32,1.0+fl*2.5,2.1+fl*2.5,s_*d-.04,s_*d+.04,(1,0,r.random()),T); box(mw,s_*w-.04,s_*w+.04,1.0+fl*2.5,2.1+fl*2.5,k*d-.32,k*d+.32,(1,0,r.random()),T)
print('houses',hs)
for k in range(3): # quays and moles
    x0,z0=170+k*26,-196+k*4; box(mt,x0-1.8,x0+1.8,-14,-7.7,z0-4,z0+26,(.8,0,.3))
obj('town',mt,'plaster',coll=FAR,smooth=0); obj('town_roof',mr,'tile',coll=FAR,smooth=0); obj('town_window',mw,'window',coll=FAR,smooth=0); mat('plaster',(.62,.55,.45)); mat('tile',(.42,.17,.09)); mat('window',(.05,.05,.06))
# lighthouse (tiered, Pharos-like)
lx,lz,ly=st['light']; m=M(); ly=H(lx,lz)-1; print('light',ly)
T=lambda q:[(v[0]+lx,v[1]+ly,v[2]+lz) for v in q]
q=M(); box(q,-6,6,-6,2,-6,6); m.add(T(q.v),q.f,q.c); q=M(); lathe(q,[(5.0,2),(3.8,17),(4.4,17.2),(4.4,18.2)],4); m.add(T(q.v),q.f,q.c); q=M(); lathe(q,[(3.0,18),(2.5,27),(3.0,27.2),(3.0,28)],8); m.add(T(q.v),q.f,q.c); q=M(); lathe(q,[(1.7,28),(1.5,29.2)],12); m.add(T(q.v),q.f,q.c)
for k in range(6): a=TAU*k/6; q=M(); lathe(q,[(.2,29),(.2,31.5)],6); m.add([(v[0]+math.cos(a)*1.3,v[1],v[2]+math.sin(a)*1.3) for v in T(q.v)],q.f,q.c)
q=M(); lathe(q,[(1.9,31.5),(1.5,32.4),(.1,34)],12); m.add(T(q.v),q.f,q.c); obj('lighthouse',m,coll=FAR,smooth=30); json.dump(dict(lamp=[lx,ly+30,lz]),open('/tmp/lamp.json','w'))
# broken causeway from the island towards the north-west shore
m=M(); a=math.radians(-138); dx,dz=math.sin(a),math.cos(a); R0,R1=34,205; n_=int((R1-R0)/8.5)
for k in range(n_+1):
    t=R0+k*8.5; x,z=dx*t,dz*t; ya=a; cy,sy=math.cos(ya),math.sin(ya); T=lambda v,x=x,z=z:(x+v[0]*cy+v[2]*sy,v[1],z-v[0]*sy+v[2]*cy); gone=k in(3,4,5,10,11,15)
    top=-3.2 if not gone else -7.6+r.random()*2.2; box(m,-2.6,2.6,-34,top-1.0,-1.25,1.25,(.8,0,.4),T)
    if not gone and k<n_ and k+1 not in(3,4,5,10,11,15):
        seg=7
        for i in range(seg): # arch rings and deck
            a0,a1=math.pi*i/seg,math.pi*(i+1)/seg; y0,y1=-7.6+math.sin(a0)*3.0,-7.6+math.sin(a1)*3.0; z0,z1=4.25-math.cos(a0)*3.0,4.25-math.cos(a1)*3.0; m.add([T(v) for v in((-2.5,y0,z0),(2.5,y0,z0),(2.5,y1,z1),(-2.5,y1,z1),(-2.5,-3.0,z0),(2.5,-3.0,z0),(2.5,-3.0,z1),(-2.5,-3.0,z1))],[[0,1,2,3],[4,7,6,5],[0,3,7,4],[1,5,6,2],[0,4,5,1],[3,2,6,7]],(.9,0,.45))
        box(m,-2.7,2.7,-3.0,-2.6,-.2,8.7,(1,0,.6),T); box(m,-2.7,-2.3,-2.6,-1.8,-.2,8.7,(1,0,.6),T); box(m,2.3,2.7,-2.6,-1.8,-.2,8.7,(1,0,.6),T)
obj('causeway',m,coll=FAR,smooth=30)
L=json.load(open(ROOT+'/public/env/layout.json')); L['lamp']=json.load(open('/tmp/lamp.json'))['lamp']; json.dump(L,open(ROOT+'/public/env/layout.json','w'),separators=(',',':'))
# the colossus of the bay and a fallen head near the plaza, cut from the same CC0 body
import mh
Bm=mh.Base(); SV=Bm.V0.copy()
for t_,x_ in(('macrodetails/caucasian-male-old',.35),('macrodetails/caucasian-male-young',.65),('macrodetails/universal-male-young-maxmuscle-averageweight',1),('macrodetails/proportions/male-young-maxmuscle-averageweight-idealproportions',1),('torso/torso-vshape-incr',.5),('nose/nose-greek-incr',.8),('head/head-square',.4)): Bm.target(SV,t_,x_)
bf=Bm.F[Bm.G=='body']; bv=np.unique(bf); lo=SV[bv,1].min(); SV=(SV-[0,lo,0])/np.ptp(SV[bv,1]); 
def swing(prefix,side,ax,ang,V):
    jn=Bm.skel['bones'][prefix+'.'+side]['head']; J_=V[Bm.skel['joints'][jn]].mean(0); w=Bm.W[:,[i for i,b in enumerate(Bm.bones) if b.endswith('.'+side) and b.split('.')[0].startswith(('upperarm','lowerarm','wrist','metacarpal','finger') if prefix=='upperarm01' else ('lowerarm','wrist','metacarpal','finger'))]].sum(1); R_=np.array(Matrix.Rotation(ang,3,Vector(ax))); return V+((V-J_)@R_.T+J_-V)*w[:,None]
SV=swing('upperarm01','L',(0,0,1),-.62,SV); SV=swing('upperarm01','R',(0,0,1),-1.55,SV); SV=swing('lowerarm01','R',(0,0,1),-.9,SV)
hairw=SV[:,1]>.945
def stat(name,keepf,xf,col,tone):
    m=M(); u=np.unique(keepf); rm={v:i for i,v in enumerate(u)}; P_=SV[u]; n_=vnoise(P_*40,1,5)*.5+vnoise(P_*110,1,6)*.5; P_=P_*(1+(n_[:,None]-.5)*.0025); m.add([xf(p) for p in P_],[[rm[a] for a in f] for f in keepf],[(float(.70+.3*q),0,tone) for q in n_]); obj(name,m,coll=col,smooth=80)
ix,iz=-128.,150.; gy_=H(ix,iz); ca,sa=math.cos(2.45),math.sin(2.45); sc=33.
broke=lambda f:not any((SV[v,0]>.165 and SV[v,1]>.40+.05*math.sin(SV[v,0]*90)) for v in f)  # left arm lost above the elbow
stat('colossus',[list(map(int,f)) for f in bf if broke(f)],lambda p:(ix+(p[0]*ca+p[2]*sa)*sc,gy_+5.6+p[1]*sc,iz+(-p[0]*sa+p[2]*ca)*sc),FAR,.62)
m=M(); [box(m,-11+k*1.4,11-k*1.4,-8+k*3.4,-4.4+k*3.4,-8+k*1.2,8-k*1.2) for k in range(4)]; m.v=[(ix+(v[0]*ca+v[2]*sa)*.66,gy_+5.8+(v[1]-5.8)*.66,iz+(-v[0]*sa+v[2]*ca)*.66) for v in m.v]; obj('plinth',m,coll=FAR,smooth=20)
# simple stone kilt so the figure reads as a clothed votive statue
m=M(); hipc=SV[Bm.skel['joints'][Bm.skel['bones']['root']['head']]].mean(0); V=[];F=[]; nk=64
for i in range(9):
    t=i/8; y=.585-t*.235; 
    for k in range(nk): g_=TAU*k/nk; fold=1+.05*t*math.sin(g_*13)+.02*math.sin(g_*31); V.append((math.sin(g_)*(.098+.045*t)*fold,y,hipc[2]+math.cos(g_)*(.078+.05*t)*fold))
for i in range(8):
    for k in range(nk): F.append([i*nk+k,(i+1)*nk+k,(i+1)*nk+(k+1)%nk,i*nk+(k+1)%nk])
F.append(list(range(8*nk,9*nk))); m.add([(ix+(p[0]*ca+p[2]*sa)*sc,gy_+5.6+p[1]*sc,iz+(-p[0]*sa+p[2]*ca)*sc) for p in V],F,(.8,0,.55)); obj('kilt',m,coll=FAR,smooth=60)
hi_=np.load('/tmp/hisle.npy'); a_=math.radians(-62); fx_,fz_=math.sin(a_)*25.2,math.cos(a_)*25.2; fy_=float(hi_[int((fz_+64)*4),int((fx_+64)*4)]); hdc=np.array([0,.93,.0]); R1=np.array((Matrix.Rotation(a_+math.pi,3,'Y')@Matrix.Rotation(-1.15,3,'X')@Matrix.Rotation(.35,3,'Z')))
stat('fallen_head',[list(map(int,f)) for f in bf if all(SV[v,1]>.845+.012*math.sin(SV[v,0]*160) and abs(SV[v,0])<.09 for v in f)],lambda p:tuple(np.array([fx_,fy_+1.05,fz_])+R1@((np.array(p)-hdc)*22.)),FAR,.5)
def export(cols,fn):
    bpy.ops.object.select_all(action='DESELECT')
    for c in cols:
        for o in c.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=fn,export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_vertex_color='ACTIVE',export_all_vertex_colors=True)
export([KIT,FRA],ROOT+'/public/env/arena.glb'); export([FAR],ROOT+'/public/env/far.glb')
# assembled scene for the .blend
for n,k,ya in(('temple_a','temple1',.7),('temple_b','temple2',.1),('temple_b','temple3',-.9)):
    x,z,y=st[k]; o=bpy.data.objects[n]; q=o.copy(); FAR.objects.link(q); q.matrix_world=Matrix.Translation(b3((x,y+1.4,z)))@Matrix.Rotation(ya,4,'Z')
for n in('temple_a','temple_b'): bpy.data.objects[n].hide_render=True; bpy.data.objects[n].hide_viewport=True
ASM=bpy.data.collections.new('assembled'); scn.collection.children.link(ASM)
for i,it in enumerate(LAY):
    s=bpy.data.objects[it['p']]; o=bpy.data.objects.new(f"{it['p']}.{i}",s.data); s_=it['s']; o.scale=(s_,)*3; o.matrix_world=Matrix.Translation(b3(it['x']))@Matrix.Rotation(it['r'],4,'Z')@Matrix.Rotation(it['q'][0],4,'X')@Matrix.Rotation(-it['q'][1],4,'Y')@Matrix.Scale(s_,4); ASM.objects.link(o)
def terr(name,f,S,step):
    h=np.load(f)[::step,::step]; n=len(h); t=(np.arange(n)*step+.5)/(n*step)*S-S/2; X,Z=np.meshgrid(t,t); V=np.stack([X,-Z,h],-1).reshape(-1,3); q=np.arange(n*n).reshape(n,n); F=np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]],-1).reshape(-1,4); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(F)); me.materials.append(mat('terrain',(.25,.24,.17))); o=bpy.data.objects.new(name,me); scn.collection.objects.link(o)
terr('coast','/tmp/hfar.npy',1400,4); terr('island','/tmp/hisle.npy',128,2)
KIT.hide_render=True;FRA.hide_render=True;FRA.hide_viewport=True
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'/blend/environment.blend',compress=True)
# preview
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.4,.5,.65,1)
l=bpy.data.lights.new('s','SUN'); l.energy=4; l.color=(1,.85,.68); o=bpy.data.objects.new('s',l); o.rotation_euler=(.95,0,.6); scn.collection.objects.link(o); cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); scn.collection.objects.link(co); scn.camera=co; cam.lens=24; cam.clip_end=2000
scn.render.engine='CYCLES'; scn.cycles.samples=12; scn.cycles.use_denoising=True; scn.render.resolution_x=1100; scn.render.resolution_y=560; scn.view_settings.view_transform='AgX'
for k,(p,t) in enumerate((((9,3.4,11),(-3,3,-12)),((0,30,46),(0,0,-10)))): co.location=b3(p); co.rotation_euler=(b3(t)-b3(p)).to_track_quat('-Z','Y').to_euler(); scn.render.filepath=f'/tmp/env{k}.png'; bpy.ops.render.render(write_still=True)
