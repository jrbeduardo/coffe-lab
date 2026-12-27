import csv,sys,pickle,glob
import pandas as pd
y=sys.argv[1]; D=sys.argv[2]
f=[x for x in glob.glob(f'{D}/data/denue{y}/**/*',recursive=True) if 'denue_inegi_09' in x.lower() and x.endswith('.csv')][0]
enc='utf-8' if y=='15' else 'latin-1'
h=next(csv.reader(open(f,encoding=enc)))
norm={c:c.strip().lower().replace('\ufeff','').replace('ï»¿','') for c in h}
if y=='15': print(h)
print(y,len(h),list(norm.values())[:6],list(norm.values())[-6:])
def pick(*k):
    for c,n in norm.items():
        if any(n==x for x in k): return c
m={'id':pick('id'),'clee':pick('clee'),'nom':pick('nom_estab','nombre de la unidad económica','nombre de la unidad económica'.encode().decode('latin-1')),
'act':pick('codigo_act','código de la clase de actividad scian','código de la clase de actividad scian'.encode().decode('latin-1')),'per':pick('per_ocu','descripcion estrato personal ocupado'),
'mun':pick('cve_mun','clave municipio'),'loc':pick('cve_loc','clave localidad'),'ageb':pick('ageb','área geoestadística básica','área geoestadística básica '),
'mza':pick('manzana'),'lat':pick('latitud'),'lon':pick('longitud'),'alta':pick('fecha_alta','fecha de incorporación al denue'),'raz':pick('raz_social')}
m={k:v for k,v in m.items() if v}; print(y,m)
d=pd.read_csv(f,encoding=enc,usecols=list(m.values()),dtype=str).rename(columns={v:k for k,v in m.items()})
for c in('lat','lon'): d[c]=pd.to_numeric(d[c],errors='coerce')
d.to_pickle(f'{D}/pq/d{y}.pkl'); print(y,d.shape); print(d[d.act=='722515'].head(2).T)
