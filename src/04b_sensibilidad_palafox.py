"""Que pasa con el ranking si el componente 'cambio' usa la replica del articulo. No modifica el ranking principal."""
import sys,json,pandas as pd
S,O=sys.argv[1:3]; V=pd.read_pickle(f'{S}/pq/viables.pkl'); m=pd.read_pickle(f'{S}/pq/m_pal.pkl').set_index('CVEUT'); W=json.load(open(f'{O}/supuestos.json'))['pesos']
V['p_pal']=[m.p_pal.reindex(c).mean() for c in V.cves]; V['en_tabla_I']=[bool(m.lista.reindex(c).any()) for c in V.cves]; k=V.p_pal.rank(pct=True)
for n,c in(('mitad',(V.k_cambio+k)/2),('todo',k)): V['rk_'+n]=(V.puntaje+100*W['cambio']*(c-V.k_cambio)).rank(ascending=False).astype(int)
sin=V.puntaje-100*W['cambio']*V.k_cambio; V['rk_sin']=sin.rank(ascending=False).astype(int)
r=V[['rk','zona','p_pal','en_tabla_I','rk_mitad','rk_todo','rk_sin']]; print(r.head(20).round(2).to_string(index=False)); print('top10 comunes: mitad',(V.head(10).rk_mitad<=10).sum(),'todo',(V.head(10).rk_todo<=10).sum(),'sin',(V.head(10).rk_sin<=10).sum()); print(V.sort_values('rk_todo').zona.head(10).tolist()); r.round(3).to_csv(f'{O}/palafox_sensibilidad.csv',index=False)
print('correlacion p_pal con cafes a 400 m',round(V.p_pal.corr(V.cafes_400,method='spearman'),2))
