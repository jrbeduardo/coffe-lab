"""Competencia por zona viable con Places Aggregate API (13 conteos). Uso: 06b_google_competencia.py DIR resultados [--prueba]
Reanudable. Los conteos se guardan maximo 30 dias, solo para calcular el puntaje propio."""
import sys,os,json,time,datetime as dt,requests,pandas as pd,geopandas as gpd
from concurrent.futures import ThreadPoolExecutor,as_completed
S,O=sys.argv[1:3]; PRUEBA='--prueba' in sys.argv; TOPE=2400
K=next(l.split('=',1)[1].strip().strip('"\'') for l in open('.env') if l.strip().startswith('GOOGLE_MAPS_API_KEY=')); C=['coffee_shop','cafe']; ses=requests.Session()
Q={'cafes_300':dict(t=C,d=300),'cafes45_300':dict(t=C,d=300,lo=4.5),'cafes_1000':dict(t=C,d=1000),'cafes47_600':dict(t=C,lo=4.7),'cafes_debiles_600':dict(t=C,hi=4.0),'solo_cafe_600':dict(pt=['coffee_shop']),'cafes_baratas_600':dict(t=C,p=['PRICE_LEVEL_INEXPENSIVE']),'cerradas_600':dict(t=C,e='PERMANENTLY_CLOSED'),
'panaderias_600':dict(pt=['bakery']),'desayunos_600':dict(t=['breakfast_restaurant','brunch_restaurant']),'te_postres_600':dict(t=['tea_house','dessert_shop','juice_shop','ice_cream_shop']),'rapida_tiendas_600':dict(t=['fast_food_restaurant','convenience_store']),'restaurantes_600':dict(t=['restaurant'])}
def pedir(lat,lon,q):
    f={'locationFilter':{'circle':{'latLng':{'latitude':lat,'longitude':lon},'radius':q.get('d',600)}},'typeFilter':{'includedPrimaryTypes':q['pt']} if 'pt' in q else {'includedTypes':q['t']},'operatingStatus':['OPERATING_STATUS_'+q.get('e','OPERATIONAL')]}
    r_={k:v for k,v in(('minRating',q.get('lo')),('maxRating',q.get('hi'))) if v}
    if r_: f['ratingFilter']=r_
    if 'p' in q: f['priceLevels']=q['p']
    for i in range(5):
        r=ses.post('https://areainsights.googleapis.com/v1:computeInsights',headers={'X-Goog-Api-Key':K},json={'insights':['INSIGHT_COUNT'],'filter':f},timeout=20)
        if r.status_code in(429,500,503) and i<4: time.sleep(15 if r.status_code==429 else 2**i); continue
        break
    if r.status_code!=200: raise RuntimeError(f"HTTP {r.status_code}: {r.json().get('error',{}).get('message','')[:300]}".replace(K,'***'))
    return int(r.json().get('count',0))
V=pd.read_pickle(f'{S}/pq/viables_base.pkl'); p=gpd.GeoSeries(gpd.points_from_xy(V.x,V.y),crs=32614).to_crs(4326); V['lat'],V['lon']=p.y.values,p.x.values
if PRUEBA:
    z=V.iloc[0]; print(z.zona,{k:pedir(z.lat,z.lon,q) for k,q in Q.items()}); sys.exit()
F=f'{O}/google_competencia.json'; D=json.load(open(F)) if os.path.exists(F) else {'fecha':str(dt.date.today()),'n':{}}
T=[(f'{z.zona}|{z.alc}|{k}',z.lat,z.lon,q) for z in V.itertuples() for k,q in Q.items() if f'{z.zona}|{z.alc}|{k}' not in D['n']]; print('pendientes',len(T)); assert len(T)<=TOPE; t0=time.time()
try:
    with ThreadPoolExecutor(16) as ex:
        for i in range(0,len(T),160):
            b=T[i:i+160]; t1=time.time(); fs={ex.submit(pedir,*t[1:]):t[0] for t in b}
            for f in as_completed(fs):
                if not f.exception(): D['n'][fs[f]]=f.result()
                else: err=f.exception(); print(err)
            json.dump(D,open(F,'w')); time.sleep(max(0,17-(time.time()-t1)))  # ~560 por minuto
finally: json.dump(D,open(F,'w'))
print('guardadas',len(D['n']),'s',round(time.time()-t0))
