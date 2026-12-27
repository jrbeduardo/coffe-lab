"""Gentrificacion por AGEB: variables 2010 -> ascenso socioeconomico 2010-2020; luego se aplica a 2020. Red neuronal, bosque y logistica."""
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import GroupKFold,cross_val_predict
from sklearn.metrics import roc_auc_score,average_precision_score
from sklearn.inspection import permutation_importance
from scipy.spatial import cKDTree
S,O=sys.argv[1:3]
A=pd.read_pickle(f'{S}/pq/ageb.pkl'); A=A[(A['pob']>300)&(A['pob_10']>300)].copy()
V=['esc','posbas','jov','may65','ninos','nacotra','ocup','auto','pc','inter','desoc','hogtam','jefa','dens']
A=A.dropna(subset=[v+'_10' for v in V]+V); t=cKDTree(A[['cx','cy']].values); nb=t.query(A[['cx','cy']].values,k=9)[1][:,1:]
def F(s):
    X=pd.DataFrame({v:A[v+s].rank(pct=True) for v in V}); 
    for v in('esc','posbas','auto','nacotra','desoc'): X['vec_'+v]=X[v].values[nb].mean(1)
    X['centro_km']=np.hypot(A.cx-485800,A.cy-2148600)/1000; X['brecha_vecinos']=X.vec_posbas-X.posbas; return X
X0,X1=F('_10'),F('')
ses=lambda s:(A['posbas'+s].rank(pct=True)+A['pc'+s].rank(pct=True)+A['auto'+s].rank(pct=True)+A['esc'+s].rank(pct=True))/4
# auto baja en zonas centrales que se gentrifican: indice principal sin auto
ses=lambda s:(A['posbas'+s].rank(pct=True)+A['pc'+s].rank(pct=True)+A['esc'+s].rank(pct=True))/3
s0,s1=ses('_10'),ses(''); d=s1-s0; eleg=s0<s0.quantile(.75); y=(eleg&(d>=d[eleg].quantile(.8))).astype(int)
print('AGEB',len(A),'elegibles',eleg.sum(),'gentrificadas',y.sum())
g=(A.cx//3000).astype(int).astype(str)+'_'+(A.cy//3000).astype(int).astype(str)
M={'red neuronal':lambda:make_pipeline(QuantileTransformer(output_distribution='normal',n_quantiles=200),MLPClassifier((24,8),alpha=2,max_iter=400,early_stopping=True,random_state=1)),'bosque':lambda:RandomForestClassifier(150,min_samples_leaf=8,max_features=.4,n_jobs=1,random_state=0),'logistica':lambda:make_pipeline(QuantileTransformer(output_distribution='normal',n_quantiles=200),LogisticRegression(C=.1,max_iter=500))}
R={}
for m,f in M.items():
    p=cross_val_predict(f(),X0[eleg],y[eleg],groups=g[eleg],cv=GroupKFold(5),method='predict_proba')[:,1]; R[m]=dict(auc=roc_auc_score(y[eleg],p),ap=average_precision_score(y[eleg],p),base=float(y[eleg].mean()),prec_top10=float(y[eleg].values[np.argsort(-p)[:eleg.sum()//10]].mean())); print(m,{k:round(v,3) for k,v in R[m].items()})
rf=M['bosque']().fit(X0[eleg],y[eleg]); lo=M['logistica']().fit(X0[eleg],y[eleg]); im=pd.Series(permutation_importance(rf,X0[eleg],y[eleg],n_repeats=5,scoring='roc_auc',random_state=0,n_jobs=1).importances_mean,X0.columns).sort_values(ascending=False); co=pd.Series(lo[-1].coef_[0],X0.columns)
print(pd.DataFrame({'imp':im,'coef':co}).sort_values('imp',ascending=False).round(3).head(12))
A['p_gent']=(rf.predict_proba(X1)[:,1]+lo.predict_proba(X1)[:,1])/2; A['ses10'],A['ses20'],A['d_ses'],A['gent_10_20']=s0,s1,d,y
A[['cx','cy','p_gent','ses10','ses20','d_ses','gent_10_20']].to_pickle(f'{S}/pq/m_gent.pkl'); json.dump(R,open(f'{O}/gentrificacion_metricas.json','w'),indent=1); pd.DataFrame({'importancia':im,'coef':co}).to_csv(f'{O}/gentrificacion_variables.csv')
# prueba externa: se abrieron mas cafes donde subio el SES?
c19,c26=[pd.read_pickle(f'{S}/pq/cafes_{k}.pkl') for k in('19','26')]; P=A[['cx','cy']].values; n=[cKDTree(c[c.cafe][['x','y']].values).query_ball_point(P,600,return_length=True) for c in(c19,c26)]
A['dc']=n[1]-n[0]; A['c0']=n[0]; print('cambio medio de cafes a 600 m, gentrificadas vs elegibles que no:',A[eleg].groupby('gent_10_20')[['c0','dc']].mean().round(2).to_dict())
