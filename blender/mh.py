"""MakeHuman CC0 base-mesh loader: shape targets, joints, weights, clothes-style proxies, face poses."""
import gzip,json,struct,os
import numpy as np
A=os.environ.get('MH_ASSETS','/home/claude/src_assets/npm/ara/package/assets')
MH=os.environ.get('MH_RAW','/home/claude/src_assets/mh')
def pack(f):
    b=gzip.open(f,'rb').read(); n=struct.unpack('<I',b[4:8])[0]; h=json.loads(b[8:8+n].decode()); o=8+n; o+=(-o)%4
    T={'Uint32Array':'<u4','Float32Array':'<f4','Uint8Array':'u1','Uint16Array':'<u2','Int16Array':'<i2','Int8Array':'i1','Int32Array':'<i4'}
    return h['meta'],{a['name']:np.frombuffer(b,T[a['type']],a['length'],o+a['offset']) for a in h['arrays']}
class Base:
    def __init__(s):
        V=[];VT=[];F=[];FT=[];G=[];g=''
        for l in open(MH+'/base.obj'):
            p=l.split()
            if not p: continue
            if p[0]=='v': V.append([float(x) for x in p[1:4]])
            elif p[0]=='vt': VT.append([float(x) for x in p[1:3]])
            elif p[0]=='g': g=p[1]
            elif p[0]=='f':
                q=[x.split('/') for x in p[1:]]; F.append([int(x[0])-1 for x in q]); FT.append([int(x[1])-1 for x in q]); G.append(g)
        s.V0=np.array(V); s.VT=np.array(VT); s.F=np.array(F); s.FT=np.array(FT); s.G=np.array(G)
        s.tm,s.ta=pack(A+'/targets.pack')
        s.skel=json.load(open(MH+'/default.mhskel')); s.w=json.load(open(MH+'/weights.mhw'))['weights']
        s.bones=list(s.w); W=np.zeros((len(s.V0),len(s.bones)))
        for i,b in enumerate(s.bones):
            for v,x in s.w[b]: W[int(v),i]=x
        s.W=W/np.maximum(W.sum(1,keepdims=True),1e-9)
    def target(s,V,name,amt):
        if name not in s.tm['targets']: raise KeyError(name)
        o,n,sc=s.tm['targets'][name]; a=s.ta; sl=slice(o,o+n)
        d=np.stack([(a[c+'lo'][sl].astype(np.int32)|(a[c+'hi'][sl].astype(np.int32)<<8)) for c in 'xyz'],1)
        d=np.cumsum(d,0)&65535; d=np.where(d>32767,d-65536,d)*sc
        V[np.cumsum(a['idx'][sl].astype(np.int64))]+=d*amt
    def joint(s,V,name): return V[s.skel['joints'][name]].mean(0)
    def bone(s,V,name):
        b=s.skel['bones'][name]; return s.joint(V,b['head']),s.joint(V,b['tail'])
    def proxy(s,V,f):
        m,a=pack(A+'/proxies/'+f+'.pack'); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); o=a['offsets'].reshape(-1,3)
        sc=np.array([abs(V[i,k]-V[j,k])/d for k,(i,j,d) in enumerate(m['scale'])])
        P=(V[r]*w[:,:,None]).sum(1)+o*sc
        W=(s.W[r]*np.abs(w[:,:,None])).sum(1); W/=np.maximum(W.sum(1,keepdims=True),1e-9)
        return m,a,P,W
if __name__=='__main__':
    b=Base(); t=b.tm['targets']; print(len(t)); 
    import collections; g=collections.defaultdict(list)
    for k in t: g[k.rsplit('/',1)[0] if '/' in k else ''].append(k.rsplit('/',1)[-1])
    for k,v in g.items(): print(k,len(v),' '.join(v)[:1500])
    print(b.bones); print(b.G[:3],[k for k in b.tm if k!='targets'])
    m,a=pack(A+'/proxies/hair_long01.pack'); print([ (k,v.shape) for k,v in a.items()], np.bincount(a['faceSizes']))
