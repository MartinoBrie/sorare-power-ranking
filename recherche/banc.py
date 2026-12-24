import pickle,numpy as np,glob
s,sc=pickle.load(open("banque/st.pkl","rb"));e=sc[sc>0];print("RES zéro %.3f"%np.mean(sc<=0),"moyenne",sc.mean(),"quantiles des entrés",np.quantile(e,(np.arange(20)+.5)/20).round(0).astype(int).tolist())
