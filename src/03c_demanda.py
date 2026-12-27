"""Demanda: cafes esperados a 400 m segun el entorno (2019 -> altas netas 2019-26) y brecha de oferta."""
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold,cross_val_predict
from scipy.stats import spearmanr
from scipy.spatial import cKDTree
S,O=sys.argv[1:3]
a,b=[pd.read_pickle(f'{S}/pq/malla_{k}.pkl') for k in('19','26')]; c19,c26=[pd.read_pickle(f'{S}/pq/cafes_{k}.pkl') for k in('19','26')]
ent=c26[c26.cafe&~c26.id.isin(c19.id)]; n=cKDTree(ent[['x','y']].values).query_ball_point(a[['x','y']].values,400,return_length=True)
X=[c for c in a.columns[a.columns.get_loc('y')+1:] if c not in('cafes_400','cafes_150','ecobici_400','cadenas_800')]
g=(a.x//3000).astype(int).astype(str)+'_'+(a.y//3000).astype(int).astype(str)
rf=lambda:RandomForestRegressor(60,min_samples_leaf=10,max_features=.35,n_jobs=1,random_state=0)
def ndcg(y,p,k): d=1/np.log2(np.arange(2,k+2)); return (y[np.argsort(-p)[:k]]*d).sum()/(np.sort(y)[::-1][:k]*d).sum()
sub=((a.x//250+a.y//250)%2==0).values; R={}
for nom,cols in(('entorno',X),('entorno+cafes',X+['cafes_400','cadenas_800'])):
    p=cross_val_predict(rf(),a.loc[sub,cols],n[sub],groups=g[sub],cv=GroupKFold(5)); n_=n; n=n_[sub]; R[nom]=dict(r2=1-((n-p)**2).sum()/((n-n.mean())**2).sum(),spearman=spearmanr(n,p)[0],ndcg100=ndcg(n,p,100)); n=n_; print(nom,R[nom])
R['solo cafes_400']=dict(spearman=spearmanr(n,a.cafes_400)[0],ndcg100=ndcg(n,a.cafes_400.values.astype(float),100)); R['azar']=dict(ndcg100=float(np.mean([ndcg(n,np.random.default_rng(i).random(len(n)),100) for i in range(20)]))); print(R)
m=rf().fit(a[X],n); print(pd.Series(m.feature_importances_,X).sort_values(ascending=False).round(3).head(12)); pd.Series(m.feature_importances_,X).sort_values(ascending=False).to_csv(f'{O}/demanda_variables.csv')
b['altas_esp']=m.predict(b[X]); b['cafes_esp']=cross_val_predict(rf(),b[X],b.cafes_400,groups=g,cv=GroupKFold(5)); print('cafes esperados vs reales R2',1-((b.cafes_400-b.cafes_esp)**2).sum()/((b.cafes_400-b.cafes_400.mean())**2).sum())
b['altas_obs']=n; b[['altas_esp','cafes_esp','altas_obs']].to_pickle(f'{S}/pq/m_dem.pkl'); json.dump(R,open(f'{O}/demanda_metricas.json','w'),indent=1,default=float)
