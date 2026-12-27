"""Replica de Palafox y Ortiz-Monasterio (2020): 3 clases, 251 colonias centrales, red 15-7 sigmoide + softmax y explicacion local tipo LIME.
Diferencias: Softec (precio/m2 historico) es privado -> valor catastral actual; la lista de 'no gentrificables' no se publico -> colonias acomodadas (cuartil alto de SES 2010 fuera de la Tabla I).
Requiere haber corrido 04_ranking.py una vez (usa colonias.pkl)."""
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd,geopandas as gpd
from scipy.spatial import cKDTree
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold,GroupKFold,cross_val_predict
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score,average_precision_score
S,O=sys.argv[1:3]
C=pd.read_pickle(f'{S}/pq/colonias.pkl'); A=pd.read_pickle(f'{S}/pq/ageb.pkl').dropna(subset=['esc','esc_10','pob','pob_10']); G=pd.read_pickle(f'{S}/pq/m_gent.pkl')
XY=C[['x','y']].values; j,i=cKDTree(A[['cx','cy']].values).query(XY,k=3); w=1/np.maximum(j,100); w/=w.sum(1,keepdims=True); W=lambda v:(v.fillna(v.median()).values[i]*w).sum(1)
T={'lavanderias':'8122','discotecas_bares':'7224','artistas_cultura':'711|712','cafeterias':'722515','restaurantes':'72251[1-4]','gimnasios':'71394','esteticas':'8121','hoteles':'7211','inmobiliarias':'531','abarrotes':'46111','talleres':'8111','coworking_oficinas':'5611|5415'}
N={}
for y in('15','19','26'):
    d=pd.read_pickle(f'{S}/pq/d{y}.pkl').dropna(subset=['lat','lon']); a=d.act.str.strip()
    for k,rx in T.items():
        q=d[a.str.match(f'({rx})')]; p=gpd.GeoSeries(gpd.points_from_xy(q.lon,q.lat),crs=4326).to_crs(32614); N[k,y]=cKDTree(np.c_[p.x,p.y]).query_ball_point(XY,500,return_length=True)
    del d
def F(a,b):
    X=pd.DataFrame({'precio_suelo':np.log(C.suelo.values)})
    for k in T: X['cambio_'+k]=np.log1p(N[k,b])-np.log1p(N[k,a]); X['nivel_'+k]=np.log1p(N[k,b])
    for v in('esc','posbas','auto','nacotra','desoc','hogtam','ocup'): X['cambio_'+v]=W(A[v]-A[v+'_10'])
    X['cambio_poblacion']=W(np.log(A.pob/A.pob_10).clip(-1,1)); X['pob_ocupada']=W(A.ocup); X['escolaridad']=W(A.esc); X['densidad']=W(A.dens); return X
X0,X1=F('15','19'),F('19','26')
lista=r'^(ALAMOS|CENTRO|CONDESA|CUAUHTEMOC|DOCTORES|ESCANDON|HIPODROMO|HIPODROMO CONDESA|HIPODROMO DE LA CONDESA|IRRIGACION|JUAREZ|OBRERA|ROMA NORTE|ROMA SUR|SAN RAFAEL|SANTA MARIA LA RIBERA|TABACALERA)$'
g1=C.zona.str.match(lista)&C.alc.isin(['CUAUHTEMOC','BENITO JUAREZ','MIGUEL HIDALGO']); print('Tabla I encontradas:',sorted(C[g1].zona.unique()),g1.sum())
c0=XY[g1].mean(0); dist=np.hypot(*(XY-c0).T); cen=np.zeros(len(C),bool); cen[np.argsort(dist)[:251]]=True; cen|=g1.values
ses=pd.Series(W(G.reindex(A.index).ses10)); y=np.where(g1,2,np.where(ses>ses[cen].quantile(.6),0,1)); X,Y=X0[cen],y[cen]; print('clases (no gentrificable, no en proceso, en proceso):',np.bincount(Y),'mayoria',round(np.bincount(Y).max()/len(Y),3))
M={'red (articulo)':lambda:make_pipeline(StandardScaler(),MLPClassifier((15,7),activation='logistic',batch_size=50,max_iter=200,learning_rate_init=.01,random_state=0)),'bosque':lambda:RandomForestClassifier(300,min_samples_leaf=3,class_weight='balanced',random_state=0),'logistica':lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.05,max_iter=2000,class_weight='balanced'))}
gr=((XY[cen]-c0)//2000).astype(int); gr=gr[:,0]*100+gr[:,1]; R={}
for m,f in M.items():
    for nom,cv in(('3 pliegues',StratifiedKFold(3,shuffle=True,random_state=0)),('espacial',GroupKFold(5))):
        p=cross_val_predict(f(),X,Y,groups=gr,cv=cv,method='predict_proba'); r=dict(exactitud=accuracy_score(Y,p.argmax(1)),balanceada=balanced_accuracy_score(Y,p.argmax(1)),auc_en_proceso=roc_auc_score(Y==2,p[:,2]),ap=average_precision_score(Y==2,p[:,2])); R[f'{m}|{nom}']=r; print(m,nom,{k:round(v,3) for k,v in r.items()})
d=-dist[cen]; print('referencia: solo cercania al centro AUC',round(roc_auc_score(Y==2,d),3)); R['solo cercania']=dict(auc_en_proceso=roc_auc_score(Y==2,d)); R['clases']=np.bincount(Y).tolist()
fin=[M['red (articulo)']().fit(X,Y),M['logistica']().fit(X,Y)]; C['p_pal']=np.mean([f.predict_proba(X1)[:,2] for f in fin],0)
co=pd.Series(fin[1][-1].coef_[2],X.columns).sort_values(key=abs,ascending=False); print(co.head(12).round(3)); co.to_csv(f'{O}/palafox_variables.csv')
# LIME: perturbar, ponderar por cercania, ajustar regresion lineal local sobre la red
s=X.std().values; rng=np.random.default_rng(0); L=[]
for z in('VERONICA ANZURES','CUAUHTEMOC','INSURGENTES MIXCOAC','DOCTORES'):
    k=np.where((C.zona==z)&C.alc.isin(['CUAUHTEMOC','MIGUEL HIDALGO','BENITO JUAREZ']))[0][0]; x=X1.values[k]; e=rng.normal(size=(3000,len(s))); q=fin[0].predict_proba(pd.DataFrame(x+e*s,columns=X.columns))[:,2]; b=Ridge(1).fit(e,q,sample_weight=np.exp(-(e**2).sum(1)/(.75**2*len(s)))).coef_; t=pd.Series(b*(x-X.mean().values)/s,X.columns).sort_values(key=abs,ascending=False).head(5); print(z,round(C.p_pal[k],2),t.round(3).to_dict()); L+=[dict(zona=z,variable=a,contribucion=v) for a,v in t.items()]
pd.DataFrame(L).to_csv(f'{O}/palafox_lime.csv',index=False); json.dump(R,open(f'{O}/palafox_metricas.json','w'),indent=1); C[['CVEUT','p_pal']].assign(centro=cen,lista=g1).to_pickle(f'{S}/pq/m_pal.pkl')
