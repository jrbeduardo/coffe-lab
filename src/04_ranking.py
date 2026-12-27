"""Economia por colonia, puntaje compuesto y robustez a los pesos."""
import sys,re,json,unicodedata,numpy as np,pandas as pd
from scipy.spatial import cKDTree
S,O=sys.argv[1:3]; nm=lambda s:re.sub(r'\s+',' ',unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().upper()).strip()
g=pd.read_pickle(f'{S}/pq/malla_26.pkl'); g['empleo_400']=g.empleo_400.fillna(0); g['p_sup']=pd.read_pickle(f'{S}/pq/m_sup.pkl').p_sup.values
for c in('altas_esp','cafes_esp','altas_obs'): g[c]=pd.read_pickle(f'{S}/pq/m_dem.pkl')[c].values
G=pd.read_pickle(f'{S}/pq/m_gent.pkl'); i=cKDTree(G[['cx','cy']].values).query(g[['x','y']].values)[1]
for c in('p_gent','ses10','ses20','d_ses'): g[c]=G[c].values[i]
g['p_gent']=np.where(g.ses20<.75,g.p_gent,np.nan)
g=g[(g.empleo_400>=100)|(g.dens>3000)]; g=g[g.CVEUT.notna()]
num=['altas_esp','cafes_esp','altas_obs','cafes_400','cadenas_800','p_sup','p_gent','ses20','d_ses','posbas','esc','solt','nacotra','oficinas','restaurantes','empleo_400','suelo','delito_rel','metro_dist','metro_afl','mb_400','ecobici_400','dens']
C=g.groupby('CVEUT').agg({**{c:'mean' for c in num},'x':'mean','y':'mean','NOMUT':'first','NOMDT':'first','cve':'size'}).rename(columns={'cve':'puntos'}); C['p_gent']=C.p_gent.where(C.p_gent.notna(),np.nan)
C=C[C.puntos>=2].copy(); C['n']=C.NOMUT.map(nm); C['alc']=C.NOMDT.map(nm)
# renta: anuncio de la zona si existe; si no, regresion log-log con valor catastral + mediana de alcaldia
r=pd.read_csv('src/rentas.csv'); C['renta']=np.nan; C['fuente']='estimada'
for _,z in r.iterrows():
    m=C.n.str.contains(z.patron)&((C.alc==z.alcaldia)|(z.zona in('Santa Fe','Mixcoac','San Angel','Florida','Pedregal'))); C.loc[m&C.renta.isna(),'fuente']=f'anuncios {z.zona} (n={z.n})'; C.loc[m&C.renta.isna(),'renta']=z.renta_m2
AL={'MIGUEL HIDALGO':700,'CUAUHTEMOC':680,'LA MAGDALENA CONTRERAS':600,'BENITO JUAREZ':538,'ALVARO OBREGON':506,'CUAJIMALPA DE MORELOS':480,'TLALPAN':468,'COYOACAN':460,'VENUSTIANO CARRANZA':410,'AZCAPOTZALCO':396,'GUSTAVO A. MADERO':386,'IZTAPALAPA':364,'IZTACALCO':360,'XOCHIMILCO':338}
C['ral']=C.alc.map(AL).fillna(360); k=C.renta.notna(); X=np.c_[np.ones(len(C)),np.log(C.suelo),np.log(C.ral)]; b=np.linalg.lstsq(X[k],np.log(C.renta[k]),rcond=None)[0]; e=np.log(C.renta[k])-X[k]@b
print('zonas de renta con patron:',C[k].fuente.nunique(),'| R2 renta',round(1-e.var()/np.log(C.renta[k]).var(),2),'error tipico x',round(np.exp(e.std()),2),b.round(2)); C.loc[~k,'renta']=np.clip(np.exp(X@b),200,900)[~k]
print('alcaldias en datos:',sorted(C.alc.unique()))
# economia (supuestos editables): local 60 m2
E=dict(m2=60,ticket=110,iva=.16,costo_insumos=.30,comision=.03,personal=4,sueldo=12700,carga=1.35,otros=20000,dias=30)
fijo=C.renta*E['m2']+E['personal']*E['sueldo']*E['carga']+E['otros']; margen=E['ticket']/(1+E['iva'])*(1-E['costo_insumos']-E['comision']); C['equilibrio']=fijo/margen/E['dias']; C['venta_10pct']=C.renta*E['m2']/.10/(E['ticket']/(1+E['iva']))/E['dias']
# zonas = colonias agrupadas (Doctores I-V -> Doctores)
def base(n):
    n=re.sub(r'\(.*?\)','',n); n=re.sub(r'\b(1A|2A|3A|1RA|2DA|3RA|PRIMERA|SEGUNDA|TERCERA) ?(SECC?(ION)?)?\b.*$','',n); n=re.sub(r'\s+(I|II|III|IV|V|VI|VII|VIII|IX|X)$','',n.strip()); return re.sub(r'\s+',' ',n).strip()
C['zona']=C.n.map(base); C.reset_index().to_pickle(f'{S}/pq/colonias.pkl')
prom=[c for c in num if c!='p_gent']+['x','y','renta','equilibrio','venta_10pct']; w=C.puntos
Z=pd.DataFrame({c:(C[c]*w).groupby([C.zona,C.alc]).sum()/w.groupby([C.zona,C.alc]).sum() for c in prom}); Z['p_gent']=C.groupby(['zona','alc']).p_gent.mean(); Z['puntos']=w.groupby([C.zona,C.alc]).sum(); Z['fuente']=C.groupby(['zona','alc']).fuente.first(); Z['cves']=C.reset_index().groupby(['zona','alc']).CVEUT.agg(list); Z=Z.reset_index()
p=lambda s:s.rank(pct=True); pub=lambda D:(p(D.posbas)+p(D.solt)+p(D.oficinas))/3
Z['pub_ciudad'],Z['dem_ciudad']=pub(Z),p(Z.altas_esp)
V=Z[(p(Z.pub_ciudad)>=.75)&(Z.dem_ciudad>=.75)&(Z.puntos>=3)].copy(); print('zonas',len(Z),'viables',len(V))
K=pd.DataFrame({'demanda':p(V.altas_esp),'publico':pub(V),'renta':1-p(V.equilibrio),'hueco':p((V.cafes_esp-V.cafes_400)/np.sqrt(V.cafes_esp+1)),'supervivencia':p(V.p_sup),'cambio':p(V.p_gent).fillna(.5),'seguridad':1-p(V.delito_rel/(V.empleo_400+500))})
W=pd.Series(dict(demanda=.25,publico=.25,renta=.15,hueco=.15,supervivencia=.05,cambio=.10,seguridad=.05))
V['puntaje']=(K@W)*100; V=V.join(K.add_prefix('k_')); rng=np.random.default_rng(0); D=rng.dirichlet(W.values*12,4000); R=(-(K.values@D.T)).argsort(0).argsort(0)+1
V['prob_top10'],V['prob_top20']=(R<=10).mean(1),(R<=20).mean(1); V['rk_p10'],V['rk_p90']=np.percentile(R,10,axis=1),np.percentile(R,90,axis=1); V=V.sort_values('puntaje',ascending=False); V['rk']=range(1,len(V)+1)
print(V[['rk','zona','alc','puntaje','prob_top10','rk_p10','rk_p90','altas_esp','altas_obs','cafes_400','cafes_esp','renta','fuente','equilibrio','venta_10pct','p_gent']+[c for c in V if c.startswith('k_')]].head(32).round(2).to_string()); print('refs',V[V.zona.str.contains('^ROMA|CONDESA|POLANCO|JUAREZ|NARVARTE|DEL CARMEN')][['rk','zona','puntaje','prob_top10','altas_esp','cafes_400','cafes_esp','renta']].round(2).to_string())
import os; V.to_pickle(f'{S}/pq/viables.pkl'); os.path.exists(f'{S}/pq/viables_base.pkl') and os.remove(f'{S}/pq/viables_base.pkl'); Z.to_pickle(f'{S}/pq/zonas.pkl')
# contraste: observado 2019-26 dentro y fuera de zonas viables
viab={c for l in V.cves for c in l}; T=cKDTree(g[['x','y']].values); b=pd.read_pickle(f'{S}/pq/sup_19_26.pkl'); b=b[~b.cadena]; b['viable']=[c in viab for c in g.CVEUT.values[T.query(b[['x','y']].values)[1]]]
print(b.groupby('viable')[['vive','vive_marca']].agg(['mean','size']).round(3))
n=pd.read_pickle(f'{S}/pq/cafes_26.pkl'); n=n[n.cafe]; esp=n.nom.str.upper().str.contains('ESPECIALIDAD|TOSTADOR|ROAST|BARISTA|BREW|COFFEE|ESPRESSO'); v=np.array([c in viab for c in g.CVEUT.values[T.query(n[['x','y']].values)[1]]]); print('puntos de malla viables',round(g.CVEUT.isin(viab).mean(),3),'| cafes en viables',round(v.mean(),3),'| proxy especialidad en viables',round(v[esp.values].mean(),3),esp.sum())
json.dump(dict(E=E,pesos=W.to_dict(),n_zonas=len(Z),n_viables=len(V)),open(f'{O}/supuestos.json','w'),indent=1)
