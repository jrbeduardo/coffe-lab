"""Variables de sitio para cafeterias (2015, 2019, 2026) y una malla de 250 m. Uso: python 02_variables.py DIR_CRUDOS DIR_SALIDA"""
import sys,re,glob,unicodedata,difflib,numpy as np,pandas as pd,geopandas as gpd
from scipy.spatial import cKDTree
S,O=sys.argv[1:3]
def nm(s):
    s=unicodedata.normalize('NFKD',str(s)).encode('ascii','ignore').decode().upper(); return re.sub(r'\s+',' ',re.sub(r'[^A-Z0-9 ]',' ',s)).strip()
def xy(lon,lat):
    g=gpd.GeoSeries(gpd.points_from_xy(lon,lat),crs=4326).to_crs(32614); return np.c_[g.x,g.y]
CAFE=re.compile(r'\b(CAFE\w*|COFFEE\w*|CAFFE\w*|KAFFEE?|KAFE\w*|ESPRESSO\w*|EXPRESSO|BARISTA\w*|TOSTADOR\w*|ROASTER\w*|CAPUCHIN\w*|CAPPUC\w*|LATTE|MOKA)\b')
CAD=re.compile(r'STARBUCKS|CAFE SIRENA|CIELITO|PUNTA DEL CIELO|TIM HORTONS|COSTA COFFEE|ITALIAN COFFEE|FINCA SANTA|OXXO|DUNKIN|KRISPY|CAFFENIO|MC ?CAFE|MCDONALD|SANBORNS|VIPS')
CAT={'oficinas':r'^(54|55|52|51)','restaurantes':r'^(722511|722512|722513|722514|722516|722517|722518|722519)','bares':r'^7224','cultura_ocio':r'^71','escuelas':r'^61','univ':r'^(6113|6112)','hoteles':r'^721','comercio':r'^46','panaderia':r'^(3118|461190)','salud':r'^62','servicios':r'^81'}
EMP={'0 a 5':2.5,'6 a 10':8,'11 a 30':20,'31 a 50':40,'51 a 100':75,'101 a 250':175,'251 y':350}
def emp(p):
    for k,v in EMP.items():
        if str(p).startswith(k): return v
    return 2.5
D={}
for y in('15','19','26'):
    d=pd.read_pickle(f'{S}/pq/d{y}.pkl').dropna(subset=['lat','lon']); d['act']=d.act.str.strip(); d['id']=d.id.str.strip()
    d=d[d.lat.between(19,19.65)&d.lon.between(-99.4,-98.9)].reset_index(drop=True)
    d['emp']=d.per.map({p:emp(p) for p in d.per.unique()}); d[['x','y']]=xy(d.lon,d.lat)
    k=d.act.eq('722515'); d['n']=''; r=d.act.str.startswith('7225'); d.loc[r,'n']=d.loc[r,'nom'].map(nm)
    z=(d.raz if 'raz' in d else pd.Series('',index=d.index)).fillna('').map(lambda s:s.upper()); d['cadena']=r&(d.n.str.contains(CAD)|z.str.contains('CAFE SIRENA'))
    d['cafe']=k&d.n.str.contains(CAFE)&~d.cadena; D[y]=d
    print(y,len(d),'722515',k.sum(),'cafe independiente',d.cafe.sum(),'cadena',(k&d.cadena).sum())
# censo por AGEB
def cen(f,sep=','):
    c=pd.read_csv(f,dtype=str,encoding='utf-8-sig'); c.columns=[x.upper().replace('"','').strip() for x in c.columns]
    c=c[(c.MZA.str.zfill(3)=='000')&(c.AGEB.str.zfill(4)!='0000')]
    c['cve']='09'+c.MUN.str.zfill(3)+c.LOC.str.zfill(4)+c.AGEB.str.zfill(4); c=c.set_index('cve')
    v=['POBTOT','P_18YMAS','P_15YMAS','P_18A24','P18A24A','POB65_MAS','POB0_14','P18YM_PB','GRAPROES','PNACOE','P12YM_SOLT','P_12YMAS','PEA','POCUPADA','TVIVPARHAB','VIVPARH_CV','VPH_AUTOM','VPH_PC','VPH_INTER','VPH_TELEF','VIVPAR_DES','TVIVPAR','PROM_OCUP','VPH_1DOR','HOGJEF_F','TOTHOG']
    c=c[[q for q in v if q in c]].apply(pd.to_numeric,errors='coerce'); h=c.get('VIVPARH_CV',c.TVIVPARHAB) if 'VIVPARH_CV' in c else c.TVIVPARHAB
    return pd.DataFrame({'pob':c.POBTOT,'esc':c.GRAPROES,'posbas':c.P18YM_PB/c.P_18YMAS,'jov':c.P_18A24/c.POBTOT,'may65':c.POB65_MAS/c.POBTOT,'ninos':c.POB0_14/c.POBTOT,'nacotra':c.PNACOE/c.POBTOT,'solt':c.P12YM_SOLT/c.P_12YMAS,'ocup':c.POCUPADA/c.P_12YMAS,'auto':c.VPH_AUTOM/h,'pc':c.VPH_PC/h,'inter':c.VPH_INTER/h,'desoc':c.VIVPAR_DES/c.TVIVPAR,'hogtam':c.PROM_OCUP,'dor1':c.VPH_1DOR/h,'jefa':c.HOGJEF_F/c.TOTHOG})
c10=cen(glob.glob(f'{S}/data/censo10/*/conjunto_de_datos/*.csv')[0]); c20=cen(glob.glob(f'{S}/data/censo20/*/conjunto_de_datos/*.csv')[0])
ag=gpd.read_file(f'{S}/data/mg/conjunto_de_datos/09a.shp')
if ag.crs is None: ag=ag.set_crs('ESRI:102008')
ag=ag.set_crs(open(f'{S}/data/mg/conjunto_de_datos/09a.prj').read(),allow_override=True).to_crs(32614)
ag['km2']=ag.area/1e6; ag=ag.set_index('CVEGEO')
A=ag[['CVE_MUN','km2']].join(c20).join(c10.add_suffix('_10')); A['dens']=A.pob/A.km2; A['dens_10']=A.pob_10/A.km2
A['cx'],A['cy']=ag.centroid.x,ag.centroid.y; A.to_pickle(f'{S}/pq/ageb.pkl'); ag[['geometry']].to_pickle(f'{S}/pq/ageb_geo.pkl')
print('AGEB',len(A),'con 2020',A.esc.notna().sum(),'con ambos',(A.esc.notna()&A.esc_10.notna()).sum(), 'centro',ag.to_crs(4326).total_bounds)
# capas puntuales
cat=pd.concat([pd.read_csv(f,usecols=['valor_unitario_suelo','latitud','longitud'],encoding='utf-8') for f in glob.glob(f'{S}/data/cat/*.csv')]).dropna()
cat=cat.sample(400000,random_state=0); tc=cKDTree(xy(cat.longitud,cat.latitud)); vc=cat.valor_unitario_suelo.values
def crimen(y):
    c=pd.read_csv(f'{S}/data/crimen/c{y}.csv',usecols=['categoria_delito','latitud','longitud']).dropna(); c=c[c.categoria_delito.str.contains('TRANSE|NEGOCIO|REPARTIDOR|CUENTAHAB')]
    return cKDTree(xy(c.longitud,c.latitud)),len(c)
C={'19':crimen('19'),'24':crimen('24')}; print('delitos',C['19'][1],C['24'][1])
af=pd.read_csv(f'{S}/data/afl/a.csv'); af=af[af.anio>=2025]; fix=lambda s: s.encode('latin-1').decode('utf-8') if 'Ã' in s else s
af['k']=af.estacion.map(lambda s:nm(fix(s))); af=af.groupby(['k','fecha']).afluencia.sum().groupby('k').mean()
me=gpd.read_file(glob.glob(f'{S}/data/metro/*/*estaciones*.shp')[0]).to_crs(32614); me['k']=me.NOMBRE.map(nm)
def bus(k):
    if k in af.index: return af[k]
    m=difflib.get_close_matches(k,af.index,1,.7); return af[m[0]] if m else np.nan
u=me.drop_duplicates('k').copy(); u['a']=u.k.map(bus); print('metro sin afluencia',u[u.a.isna()].NOMBRE.tolist()); u['a']=u.a.fillna(u.a.median()); tm=cKDTree(np.c_[u.geometry.x,u.geometry.y])
mb=gpd.read_file(glob.glob(f'{S}/data/mb/*/*estaciones.shp')[0]).to_crs(32614); tb=cKDTree(np.c_[mb.geometry.x,mb.geometry.y])
ec=gpd.read_file(glob.glob(f'{S}/data/eco/*/*.shp')[0]).to_crs(32614); te=cKDTree(np.c_[ec.geometry.x,ec.geometry.y])
def wm(P,r,t,v,f):
    return np.array([f(v[i]) if len(i) else np.nan for i in t.query_ball_point(P,r,workers=4)])
aok=A.dropna(subset=['esc']); ta=cKDTree(aok[['cx','cy']].values)
def feats(P,y,propio):
    """propio: 1 si el punto es una cafeteria de ese corte (se descuenta)"""
    d=D[y]; F={}; Q=d[['x','y']].values; cnt=lambda m,r: cKDTree(Q[m]).query_ball_point(P,r,return_length=True,workers=4)
    a=d.act.str
    for k,rx in CAT.items(): F[k]=cnt(a.contains(rx).values,400)
    m=np.array([F[k] for k in('oficinas','restaurantes','cultura_ocio','escuelas','comercio','salud','servicios')],float); p=m/np.maximum(m.sum(0),1)
    F['diversidad']=-(p*np.log(np.where(p>0,p,1))).sum(0)
    F['cafes_400']=cnt(d.cafe.values,400)-propio; F['cafes_150']=cnt(d.cafe.values,150)-propio
    F['cadenas_800']=cnt((d.cadena&(d.act=='722515')).values,800)
    e=d.emp.values; F['empleo_400']=np.nan_to_num(wm(P,400,cKDTree(Q),e,np.sum))
    big=d.emp.values>=40; F['grandes_400']=cnt(big,400)
    j,i=ta.query(P,k=3); w=1/np.maximum(j,100); w/=w.sum(1,keepdims=True)
    for c in ['esc','posbas','jov','may65','nacotra','solt','auto','desoc','hogtam','dor1','dens']:
        s='' if y!='15' else '_10'; V=aok[c+s].fillna(aok[c+s].median()).values; F[c]=(V[i]*w).sum(1)
    q=np.minimum(tc.query(P,k=30)[1],len(vc)-1); F['suelo']=np.median(vc[q],1)
    t,n=C['24' if y=='26' else '19']; k=t.query_ball_point(P,400,return_length=True); F['delito_rel']=k/n*1e4
    F['metro_afl']=np.nan_to_num(wm(P,800,tm,u.a.values,np.sum)); F['metro_dist']=tm.query(P)[0]; F['mb_400']=tb.query_ball_point(P,400,return_length=True); F['ecobici_400']=te.query_ball_point(P,400,return_length=True)
    return pd.DataFrame(F)
# supervivencia
def surv(a,b):
    ca=D[a][D[a].cafe|(D[a].cadena&(D[a].act=='722515'))].reset_index(drop=True); B=D[b]; bid=B.drop_duplicates('id').set_index('id'); ca['id_ok']=ca.id.isin(bid.index)
    R=B[B.act.str.startswith('7225')].reset_index(drop=True); t=cKDTree(R[['x','y']].values); bn=R.n.values; rr=[]; sim=[]
    for h,(i,n,ok) in enumerate(zip(ca.id,ca.n,ca.id_ok)):
        if ok: rr.append(False); sim.append(difflib.SequenceMatcher(None,n,nm(bid.nom.at[i])).ratio()); continue
        ix=t.query_ball_point(ca.loc[h,['x','y']].values.astype(float),60); rr.append(any(difflib.SequenceMatcher(None,n,bn[j]).ratio()>.8 for j in ix)); sim.append(np.nan)
    ca['reid']=rr; ca['vive']=(ca.id_ok|ca.reid).astype(int); ca['vive_marca']=((ca.id_ok&(np.array(sim)>.6))|ca.reid).astype(int); return ca
for a,b in(('15','19'),('19','26')):
    ca=surv(a,b); X=feats(ca[['x','y']].values,a,ca.cafe.astype(int).values); pd.concat([ca[['id','nom','per','emp','lat','lon','x','y','mun','cadena','alta','vive','vive_marca']],X],axis=1).to_pickle(f'{S}/pq/sup_{a}_{b}.pkl')
    print(a,b,len(ca),ca.groupby('cadena')[['vive','vive_marca']].mean().round(3).to_dict())
b=ag.total_bounds; gx,gy=np.meshgrid(np.arange(b[0],b[2],250),np.arange(b[1],b[3],250)); g=gpd.GeoDataFrame(geometry=gpd.points_from_xy(gx.ravel(),gy.ravel()),crs=32614)
g=gpd.sjoin(g,ag[['geometry']],predicate='within').rename(columns={'index_right':'cve','CVEGEO':'cve'}); g=g[~g.index.duplicated()]
co=gpd.read_file(f'{S}/data/col/col.json').to_crs(32614)[['NOMDT','CVEUT','NOMUT','geometry']]; g=gpd.sjoin(g,co,predicate='within',how='left').drop(columns='index_right'); g=g[~g.index.duplicated()].reset_index(drop=True)
g['x'],g['y']=g.geometry.x,g.geometry.y; P=g[['x','y']].values
for y in('19','26'): pd.concat([g.drop(columns='geometry'),feats(P,y,0)],axis=1).to_pickle(f'{S}/pq/malla_{y}.pkl')
for y in('19','26'): D[y][D[y].cafe|(D[y].cadena&(D[y].act=='722515'))][['id','nom','per','cadena','cafe','lat','lon','x','y','alta']].to_pickle(f'{S}/pq/cafes_{y}.pkl')
print('malla',len(g),'sin colonia',g.CVEUT.isna().sum())
