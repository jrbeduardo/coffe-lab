"""Competencia con conteos de Google: indice de presion con pesos fijos, sin entrenar. Solo guarda indicadores derivados."""
import sys,os,json,shutil,numpy as np,pandas as pd
S,O=sys.argv[1:3]; B=f'{S}/pq/viables_base.pkl'
if not os.path.exists(B): shutil.copy(f'{S}/pq/viables.pkl',B)
V=pd.read_pickle(B); V['rk_inegi']=V.rk
def lee(f):
    d=json.load(open(f'{O}/{f}'))['n']; t=pd.Series(d,dtype=float); t.index=pd.MultiIndex.from_tuples([k.split('|') for k in d]); t=t.unstack().reindex(pd.MultiIndex.from_arrays([V.zona,V.alc])); assert t.notna().all().all(),f; t.index=V.index; return t
t=lee('google_conteos.json').join(lee('google_competencia.json')); p=lambda s:s.rank(pct=True)
I=pd.DataFrame({'directa':p(t.cafes45_300),                                          # rivales buenos a 300 m
'saturacion':p((t.cafes+3)/(t.restaurantes_600+20)),                                 # cafeterias por restaurante a 600 m
'fuertes':p((t.cafes47_600+1)/(t.cafes+5)),                                          # proporcion de rivales de 4.7+
'sustitutos':p((t.panaderias_600+t.desayunos_600+t.te_postres_600+3)/(t.restaurantes_600+20)),
'cierres':p((t.cerradas_600+1)/(t.cerradas_600+t.cafes+5))})                         # cafeterias cerradas sobre el total historico
PI=pd.Series(dict(directa=.30,saturacion=.25,fuertes=.15,sustitutos=.15,cierres=.15)); V['presion']=p(I@PI)
for c in I: V['i_'+c]=I[c]
V['debiles']=p((t.cafes_debiles_600+1)/(t.cafes+5)); V['k_competencia']=1-V.presion
# competencia + hueco conservan el 15% original: en datos del INEGI, tener mas cafeterias cerca NO se asocia con mas cierres (OR 1.05 y 1.10)
W=pd.Series(dict(demanda=.25,publico=.25,renta=.15,competencia=.075,hueco=.075,cambio=.10,supervivencia=.05,seguridad=.05)); W30=pd.Series(dict(demanda=.20,publico=.20,renta=.15,competencia=.20,hueco=.10,cambio=.05,supervivencia=.05,seguridad=.05)); assert abs(W.sum()-1)<1e-9
Q=V[['k_'+c for c in W.index]]; X=Q.values; V['puntaje']=(X@W.values)*100; V['rk_comp30']=pd.Series(X@W30.values,V.index).rank(ascending=False).astype(int)
R=(-(X@np.random.default_rng(0).dirichlet(W.values*12,4000).T)).argsort(0).argsort(0)+1
V['prob_top10'],V['prob_top20']=(R<=10).mean(1),(R<=20).mean(1); V['rk_p10'],V['rk_p90']=np.percentile(R,10,axis=1),np.percentile(R,90,axis=1); V=V.sort_values('puntaje',ascending=False); V['rk']=range(1,len(V)+1)
v2=f'{S}/pq/viables_v2.pkl'; V['rk_antes']=pd.read_pickle(v2).rk.reindex(V.index) if os.path.exists(v2) else V.rk_inegi
print(V[['rk','rk_antes','rk_comp30','zona','puntaje','prob_top10','rk_p10','rk_p90','k_competencia']+['i_'+c for c in I]+['debiles','k_hueco']].head(20).round(2).to_string(index=False)); print(V[V.zona.isin(['ROMA NORTE','NARVARTE','CONDESA','NAPOLES'])][['zona','rk','rk_antes','k_competencia']].to_string(index=False))
print('correlaciones entre partes\n',I.corr('spearman').round(2)); print('zonas con cero: baratas',(t.cafes_baratas_600==0).sum(),'cerradas',(t.cerradas_600==0).sum())
# contraste externo: tasa de cierre de Google contra bajas del INEGI 2019-26 por zona
from scipy.spatial import cKDTree
b=pd.read_pickle(f'{S}/pq/sup_19_26.pkl'); b=b[~b.cadena]; ix=cKDTree(b[['x','y']].values).query_ball_point(V[['x','y']].values,600); baja=np.array([1-b.vive.values[i].mean() if len(i)>=8 else np.nan for i in ix]); m=~np.isnan(baja); tc=(t.cerradas_600/(t.cerradas_600+t.cafes)).reindex(V.index).values
from scipy.stats import spearmanr
print('cierres Google vs bajas INEGI: rho,p',np.round(spearmanr(tc[m],baja[m]),3),'zonas',m.sum(),'| tasa mediana Google',round(np.median(tc),2))
V.to_pickle(f'{S}/pq/viables.pkl'); s=json.load(open(f'{O}/supuestos.json')); s.update(pesos=W.to_dict(),pesos_presion=PI.to_dict()); json.dump(s,open(f'{O}/supuestos.json','w'),indent=1)
