import ctypes as C,numpy as np,subprocess,os
subprocess.run("gcc -O3 -march=native -shared -fPIC -o /tmp/paliers.so recherche/paliers.c -lm",shell=True,check=True);lib=C.CDLL("/tmp/paliers.so");LM=200
class G(C.Structure):_fields_=[(k,C.c_int) for k in("n","arcade","nba","cap")]+[(k,C.c_void_p) for k in("pos","jou","eq","adv","in_","et","pm","mu","va","sd","cm","cf")]
lib.eval.restype=lib.cherche.restype=C.c_double;D=C.c_double
MEME=np.array([[0,.31,.11,0],[.31,.22,.1,0],[.11,.1,.07,.05],[0,0,.05,.07]]);FACE=np.array([[0,-.03,-.1,-.25],[-.03,-.05,-.12,-.17],[-.1,-.12,-.09,-.1],[-.25,-.17,-.1,-.02]])
Q=np.array([.05,.1,.2,.35,.5,.65,.8,.9,.95])
def pmf(q,mul,hi,extra=None,ps=1.):
    a,b=max(0.,q[0]-.9*(q[2]-q[0])),min(hi,q[-1]+.9*(q[-1]-q[-3]));x=np.concatenate([[a],q,[b]])*mul;x=np.maximum.accumulate(x+np.arange(11)*1e-6);p=np.diff(np.interp(np.arange(LM+1)-.5,x,np.concatenate([[0],Q,[1]]),left=0,right=1))
    if extra is not None:
        p=p*ps;v,w=extra
        for z,u in zip(v,w):p[min(LM-1,int(round(z*mul)))]+=(1-ps)*u
    return p
class Gal:
    def __init__(s,pos,jou,eq,adv,inn,et,qs,bo,arcade=1,nba=0,cap=32,ps=None,banc=None,hi=100.,cm=MEME,cf=FACE):
        n=len(pos);s.a=[np.ascontiguousarray(x,np.int32) for x in(pos,jou,eq,adv,inn,et)];g=np.arange(LM);s.pm=np.zeros((n,2,LM));sd0=(qs[:,6]-qs[:,2])/1.683;s.sd=np.zeros((n,2))
        for i in range(n):
            for f in(0,1):s.pm[i,f]=pmf(qs[i],bo[i]+.5*f,hi,None if ps is None else banc[pos[i]],1. if ps is None else ps[i]);s.sd[i,f]=sd0[i]*(bo[i]+.5*f)*(1. if ps is None else ps[i])
        s.mu=s.pm@g;s.va=s.pm@(g**2.)-s.mu**2;s.cm,s.cf=cm.copy(),cf.copy();s.b=[s.pm,s.mu,s.va,s.sd,s.cm,s.cf];s.g=G(n,arcade,nba,cap,*[x.ctypes.data for x in s.a+s.b]);s.n=n;s.nba=nba
    def ev(s,L,k,T):return lib.eval(C.byref(s.g),np.ascontiguousarray(L,np.int32).ctypes.data_as(C.c_void_p),int(k),D(T))
    def best(s,deps,ks,T,h=None,pl=0.):
        d=np.ascontiguousarray(deps,np.int32);k=np.ascontiguousarray(ks,np.int32);o=np.zeros(5,np.int32);ko=C.c_int();p=lib.cherche(C.byref(s.g),d.ctypes.data_as(C.c_void_p),k.ctypes.data_as(C.c_void_p),len(k),D(T),o.ctypes.data_as(C.c_void_p),C.byref(ko),C.byref(h.g) if h else None,D(pl));return p,o,ko.value
def departs(pos,v,sd,bo,jou,inn,arcade,lam=(0,-.02,.02)):
    "équipes de départ : meilleures sommes, prudentes, risquées"
    R,K=[],[]
    for l in lam:
        w=v*bo+l*(sd*bo)**2;L=[];cl=0
        for q in range(5):
            c=[i for i in np.argsort(-w) if (pos[i]==q if q<4 else pos[i]!=0) and jou[i] not in {jou[z] for z in L} and (arcade or inn[i] or cl==0)]
            if not c:return None
            L.append(c[0]);cl+=not inn[c[0]]
        R.append(L);K.append(int(np.argmax([v[i]+l*sd[i]**2*(2*bo[i]+.5) for i in L])))
    return R,K
