"""Supervivencia de cafeterias independientes. Validacion espacial (bloques 3 km) y temporal (2015-19 -> 2019-26)."""
import sys,json,warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer,StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import GroupKFold,cross_val_predict
from sklearn.metrics import roc_auc_score
from sklearn.inspection import permutation_importance
S,O,PARTE=sys.argv[1:4]  # PARTE: vive | vive_marca | final
a=pd.read_pickle(f'{S}/pq/sup_15_19.pkl'); b=pd.read_pickle(f'{S}/pq/sup_19_26.pkl'); a,b=a[~a.cadena],b[~b.cadena]
X=[c for c in a.columns[a.columns.get_loc('vive_marca')+1:] if c not in('ecobici_400',)]
bl=lambda d:(d.x//3000).astype(int).astype(str)+'_'+(d.y//3000).astype(int).astype(str)
M={'logistica':lambda:make_pipeline(QuantileTransformer(output_distribution='normal',n_quantiles=200),LogisticRegression(C=.05,max_iter=500)),
'bosque':lambda:RandomForestClassifier(120,min_samples_leaf=20,max_features=.3,n_jobs=1,random_state=0),
'red':lambda:make_pipeline(QuantileTransformer(output_distribution='normal',n_quantiles=200),MLPClassifier((16,),alpha=5,early_stopping=True,max_iter=300,random_state=0))}
R={}
for y in([PARTE] if PARTE!='final' else []):
    for set_,cols in(('sitio',X),('sitio+tamano',X+['emp'])):
        for m,f in M.items():
            p=cross_val_predict(f(),b[cols],b[y],groups=bl(b),cv=GroupKFold(5),method='predict_proba')[:,1]; t=f().fit(a[cols],a[y]).predict_proba(b[cols])[:,1]
            rng=np.random.default_rng(0); Y=b[y].values; bs=[roc_auc_score(Y[i],t[i]) for i in (rng.integers(0,len(Y),len(Y)) for _ in range(200))]
            R[f'{y}|{set_}|{m}']=dict(espacial=roc_auc_score(Y,p),temporal=roc_auc_score(Y,t),ic=[*np.percentile(bs,[2.5,97.5])]); print(y,set_,m,{k:np.round(v,3).tolist() for k,v in R[f'{y}|{set_}|{m}'].items()})
if PARTE!='final': json.dump(R,open(f'{O}/supervivencia_metricas_{PARTE}.json','w'),indent=1); sys.exit()
c=pd.concat([a.assign(c=0),b.assign(c=1)]); Z=make_pipeline(QuantileTransformer(output_distribution='normal',n_quantiles=200),StandardScaler()).fit_transform(c[X]); 
import statsmodels.api as sm
u=[]
for i,k in enumerate(X):
    r=[]
    for h in(0,1):
        s=(c.c==h).values; g=sm.Logit(c.vive.values[s],sm.add_constant(Z[s,i])).fit(disp=0); r+=[np.exp(g.params[1]),g.pvalues[1]]
    u.append([k]+r)
u=pd.DataFrame(u,columns=['var','OR_15_19','p_15_19','OR_19_26','p_19_26']); u['consistente']=((u.OR_15_19>1)==(u.OR_19_26>1))&(u[['p_15_19','p_19_26']].max(axis=1)<.05); print(u.sort_values('OR_19_26').round(3).to_string())
u.to_csv(f'{O}/supervivencia_variables.csv',index=False)
# aplicar a la malla (logistica + bosque promediados, entrenados con las dos cohortes)
g=pd.read_pickle(f'{S}/pq/malla_26.pkl'); g['empleo_400']=g.empleo_400.fillna(0); g['p_sup']=(M['logistica']().fit(c[X],c.vive).predict_proba(g[X])[:,1]+M['bosque']().fit(c[X],c.vive).predict_proba(g[X])[:,1])/2
g[['p_sup']].to_pickle(f'{S}/pq/m_sup.pkl'); print(g.p_sup.describe())
