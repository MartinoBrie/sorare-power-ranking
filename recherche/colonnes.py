import pickle,sys;sys.path.insert(0,".");import pandas as pd,numpy as np
P,W=pickle.load(open("banque/dom.pkl","rb"));c=[x for x in W.columns];
for i in range(0,len(c),28):print("RES",c[i:i+28])
G=W[W.comp.isin(["premier-league-gb-eng","laliga-es","bundesliga-de","ligue-1-fr"])&(W.gameStarted==1)]
n=G.groupby(["gid","eq"]).slug.nunique();print("RES titulaires connus par équipe et match",n.describe().round(1).to_dict(),"depuis 08/2025",n[n.index.get_level_values(0).isin(G[G.date>"2025-08-01"].gid)].describe().round(1).to_dict())
print("RES par saison",G.groupby(G.date.dt.strftime("%Y")).size().to_dict())
