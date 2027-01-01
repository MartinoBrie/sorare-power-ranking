"""la correction est réglée sur 2022-25 seulement, puis jugée sur 2025-27"""
import sys,time,warnings,pickle;sys.path.insert(0,".");warnings.filterwarnings("ignore")
import numpy as np,pandas as pd
from modele import nba2
t0=time.time();X,K,S,Y=pickle.load(open("banqueN/styl.pkl","rb"));X=X.reset_index(drop=True);K=K.reset_index(drop=True);j0=lambda z:(pd.Timestamp(z)-pd.Timestamp("2000-01-01")).days;O=[]
for a,b in(("2022-10-01","2023-02-01"),("2023-02-01","2023-07-01"),("2023-10-01","2024-02-01"),("2024-02-01","2024-07-01"),("2024-10-01","2025-02-01"),("2025-02-01","2025-07-01")):
    A,B=j0(a),j0(b);r=(K.d<A)&(X.n>=3);t=(K.d>=A)&(K.d<B)&(X.n>=3);p=nba2._gb(nba2.PA,X[r],K.sc[r],400).predict(X[t])*.5+.5*nba2.Reg(X[r],K.sc[r],"lin").predict(X[t])
    k=pd.concat([K[t],Y[t]],axis=1);k["v"]=p;O.append(k);print("RES appris",a,len(k),round(time.time()-t0),"s",flush=True)
A=pd.concat(O).reset_index(drop=True);b,w=pd.read_pickle("banqueN/styl_base.pkl"),pd.read_pickle("banqueN/styl_vrai.pkl");b["w"]=w.v
def f4(E):
    g=(E.y_type>=2).astype(float);h=(E.y_type==1).astype(float);l=(E.v/25).clip(0,2.2)
    return pd.DataFrame(dict(raquette=g*(E.y_d_raq-1)*l*10,grand_absent=g*E.y_dabb*l/24,rebond_face=g*(E.y_qd-7.5)*l,tirs3=h*(E.y_d_tpa-1)*l*10)).fillna(0)
def f12(E):
    l=(E.v/25).clip(0,2.2);ty=pd.get_dummies(E.y_type.fillna(0).astype(int)).reindex(columns=range(4),fill_value=0).astype(float);D={}
    for c in("y_d_raq","y_d_tpa","y_dabb","y_qd","y_rt","y_o_tpa","y_dv1"):
        for q in range(4):D[c+str(q)]=ty[q]*(E[c].fillna(b[c].mean())-b[c].mean())/b[c].std()*l
    return pd.DataFrame(D)
A=A[A.m>0];J=b[b.m>0].copy()
def reg(F,e,la):
    Z=np.c_[np.ones(len(F)),F.values];return np.linalg.solve(Z.T@Z+np.diag([0]+[la]*F.shape[1]),Z.T@e)
F=f4(A);e=(A.sc-A.v).values;th=reg(F,e,0.);Z=np.c_[np.ones(len(F)),F.values];s=np.sqrt(np.diag(np.linalg.inv(Z.T@Z))*e.var());G=f4(J);e2=(J.sc-J.v).values;t2=reg(G,e2,0.);Z2=np.c_[np.ones(len(G)),G.values];s2=np.sqrt(np.diag(np.linalg.inv(Z2.T@Z2))*e2.var())
for i,c in enumerate(F.columns):print("RES effet restant",c,"2022-25 %.2f±%.2f"%(th[i+1],2*s[i+1]),"| 2025-27 %.2f±%.2f"%(t2[i+1],2*s2[i+1]))
for y,(x,z) in {"22-23":("2022-10-01","2023-07-01"),"23-24":("2023-10-01","2024-07-01"),"24-25":("2024-10-01","2025-07-01")}.items():
    q=(A.d>=j0(x))&(A.d<j0(z));print("RES  saison",y,dict(zip(F.columns,reg(F[q],e[q.values],0.)[1:].round(2))))
def cmp(t,r,c):
    g=((t[r]-t.sc)**2-(t[c]-t.sc)**2).groupby(t.d).agg(["sum","size"]);m=g["sum"].sum()/g["size"].sum();u=((g["sum"]-m*g["size"])**2).sum()**.5/g["size"].sum();return f"{c} {((t[c]-t.sc)**2).mean()**.5:.3f} gain {m:+.2f}±{2*u:.2f}"
J["c4"]=J.v+(f4(J)-f4(J).mean()).values@th[1:];th12=reg(f12(A),e,2000.);J["c12"]=J.v+(f12(J)-f12(J).mean()).values@th12[1:];J["c4w"]=J.w+(f4(J)-f4(J).mean()).values@th[1:];J["c4d"]=J.v+.6*(J.c4-J.v)
for n,t in(("TOUT",J),*[("depuis "+p,x) for p,x in J.groupby("per")],("intérieurs",J[J.y_type>=2]),("shooteurs",J[J.y_type==1]),("projeté 20+",J[J.v>=20])):print("RES",n,len(t),f"site {((t.v-t.sc)**2).mean()**.5:.3f}",*[cmp(t,"v",c) for c in("w","c4","c4d","c12","c4w")])
d=(J.c4-J.v)[(J.y_type>=2)&(J.v>=20)];print("RES taille des corrections, intérieurs 20+",d.quantile([.01,.05,.25,.5,.75,.95,.99]).round(2).tolist())
