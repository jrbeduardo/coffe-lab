"""Conteos de Places Aggregate API por zona viable (circulo de 600 m en el centro de la zona).
Uso: python 06_google_conteos.py DIR_CRUDOS resultados [--prueba]   La clave se lee de .env y nunca se imprime.
Terminos de Google: los conteos solo se guardan 30 dias, para calcular un puntaje propio; no se usan para entrenar modelos."""
import sys,os,json,time,datetime as dt,requests,pandas as pd,geopandas as gpd
from concurrent.futures import ThreadPoolExecutor
S,O=sys.argv[1:3]; PRUEBA='--prueba' in sys.argv; TOPE=1200
K=next((l.split('=',1)[1].strip().strip('"\'') for l in open('.env') if l.strip().startswith('GOOGLE_MAPS_API_KEY=')),'')
if not K: sys.exit('Falta la clave en .env')
CAFE=['coffee_shop','cafe']; CARO=['PRICE_LEVEL_MODERATE','PRICE_LEVEL_EXPENSIVE','PRICE_LEVEL_VERY_EXPENSIVE']
Q={'cafes':dict(t=CAFE),'cafes_45':dict(t=CAFE,r=4.5),'cafes_precio':dict(t=CAFE,p=CARO),'cafes_45_precio':dict(t=CAFE,r=4.5,p=CARO),'restaurantes_45':dict(t=['restaurant'],r=4.5),'afines':dict(t=['book_store','art_gallery','yoga_studio','gym','bakery'])}
def pedir(lat,lon,q):
    f={'locationFilter':{'circle':{'latLng':{'latitude':lat,'longitude':lon},'radius':600}},'typeFilter':{'includedTypes':q['t']},'operatingStatus':['OPERATING_STATUS_OPERATIONAL']}
    if 'r' in q: f['ratingFilter']={'minRating':q['r']}
    if 'p' in q: f['priceLevels']=q['p']
    for i in range(4):
        r=requests.post('https://areainsights.googleapis.com/v1:computeInsights',headers={'X-Goog-Api-Key':K},json={'insights':['INSIGHT_COUNT'],'filter':f},timeout=20)
        if r.status_code in(429,500,503) and i<3: time.sleep(2**i); continue
        break
    if r.status_code!=200: raise RuntimeError(f"HTTP {r.status_code}: {r.json().get('error',{}).get('message','')[:400]}".replace(K,'***'))
    return int(r.json().get('count',0))
V=pd.read_pickle(f'{S}/pq/viables.pkl'); p=gpd.GeoSeries(gpd.points_from_xy(V.x,V.y),crs=32614).to_crs(4326); V['lat'],V['lon']=p.y.values,p.x.values
if PRUEBA:
    z=V.iloc[0]; print('clave presente, longitud',len(K)); print(z.zona,'cafeterias:',pedir(z.lat,z.lon,Q['cafes'])); sys.exit()
F=f'{O}/google_conteos.json'; D=json.load(open(F)) if os.path.exists(F) else {'fecha':str(dt.date.today()),'n':{}}
if (dt.date.today()-dt.date.fromisoformat(D['fecha'])).days>=30: D={'fecha':str(dt.date.today()),'n':{}}
T=[(f'{z.zona}|{z.alc}|{k}',z.lat,z.lon,q) for z in V.itertuples() for k,q in Q.items() if f'{z.zona}|{z.alc}|{k}' not in D['n']]; print('consultas pendientes',len(T)); assert len(T)<=TOPE
try:
    with ThreadPoolExecutor(8) as ex:
        for i in range(0,len(T),80):
            b=T[i:i+80]
            for t,n in zip(b,ex.map(lambda t:pedir(*t[1:]),b)): D['n'][t[0]]=n
finally: json.dump(D,open(F,'w'))
print('guardadas',len(D['n']))
