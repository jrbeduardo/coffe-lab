"""Que valoran los clientes: temas en resenas de Google (Places API New). Uso: 08_resenas.py DIR resultados N_LUGARES [--piloto]
El texto se procesa en memoria y nunca se guarda ni se imprime; solo salen totales por tema. Lo unico que se conserva por lugar es el place ID (permitido)."""
import sys,os,re,json,time,random,collections,unicodedata,datetime as dt,requests,numpy as np,pandas as pd,geopandas as gpd
from concurrent.futures import ThreadPoolExecutor
S,O,N=sys.argv[1],sys.argv[2],int(sys.argv[3]); PIL='--piloto' in sys.argv; assert N<=850
K=next(l.split('=',1)[1].strip().strip('"\'') for l in open('.env') if l.strip().startswith('GOOGLE_MAPS_API_KEY=')); H={'X-Goog-Api-Key':K}; ses=requests.Session()
def red(f):
    for i in range(4):
        r=f()
        if r.status_code in(429,500,503): time.sleep(2**i); continue
        break
    return r
TEMAS={
'Trato y servicio':r'atencion|atend|atiend|actitud|servicio|amabl|trato|\bstaff|meser[oa]|personal\b|barista|groser|service|friendly|attentive|\bkind\b|\brude|hospital',
'Sabor del café':r'(buen|rico|mejor|excelente|delicioso|gran|mal|increible|exquisit\w+) cafe|cafe (\w+ ){0,3}(ric|delicios|buen|excelent|mal|quemad|fri[oa]|agua|exquisit|increibl|especialidad)|sabor|espresso|expreso|latte|cap+uc+hin|flat white|americano|cold brew|(great|good|best|excellent|amazing|delicious|bad) coffee|coffee (is|was) (\w+ )?(great|good|excellent|amazing|delicious|bad|cold)',
'Comida y pan':r'\bpan\b|panes|postre|pastel|desayun|chilaquil|sandwich|comida|croissant|brunch|galleta|\brol(es)?\b|\bfood|\bcake|pastr|breakfast|cookie|baguette|panini|torta|menu|queso|platillo|alimentos|concha|\bbagel|\bhuevo',
'Ambiente y diseño':r'ambiente|acogedor|bonit|\blind[oa]|agradable|tranquil|decora|musica|cozy|\bvibe|atmosphere|ambience|terraza|comod|hermos|beautiful|\bcute|relaj|estetic',
'Precio':r'precio|\bcar[oa]s?\b|barat|\bcosto|accesible|\bpric|expensive|\bcheap|cobr|cuenta|propina|worth|vale la pena',
'Tiempo de espera':r'tard[aoe]|espera|\blent[oa]|rapid|minutos|\bfila|\bwait|\bslow|\bquick|\bfast\b|demor',
'Espacio y lugar para sentarse':r'pequen|espacio|\bmesas?\b|\blleno|asiento|\bsmall|crowded|sillas?\b|seating|amplio|\bspace|spacious',
'Trabajar o estudiar':r'wi ?fi|internet|trabajar|laptop|enchufe|home office|estudiar|\bto work|working|\bstudy|computadora|outlets',
'Limpieza':r'limpi|\bsuci|higien|\bban[oñ]os?\b|\bclean|\bdirty|cucaracha|mosca|bathroom|restroom',
'Barra de especialidad':r'especialidad|\bv60|chemex|aeropress|metodo|filtrad|\bgranos?\b|tostad[oa]r?|tueste|specialty|pour over|roast|extraccion|cafe de origen',
'Leches, matcha y veganos':r'matcha|vegan|gluten|deslactosad|avena|almendra|\boat|\bchai',
'Mascotas':r'\bperr|mascota|\bpets?\b|pet friendly|\bdogs?\b',
'Ubicación':r'ubicacion|ubicad|estacionamiento|location|parking|\bcerca\b'}
TEMAS={k:re.compile(v) for k,v in TEMAS.items()}
QUEJA={'lentitud':r'tard[aoe]|\blent[oa]|demor|\bslow|minutos','mal trato':r'groser|mal[ao]? (atencion|servicio|actitud|trato)|pesim[oa]|\brude|prepotent|ignor|(terrible|bad|poor) service','precio alto':r'\bcar[oa]s?\b|expensive|overpriced|sobrepreci|elevad','cobros o propina':r'propina|cobraron|cobro|cuenta|ticket|\btip\b|charged','producto malo o frío':r'\bfri[oa]s?\b|quemad|aguad|sin sabor|desabrid|\bdur[oa]|\brancio|\bcold|burnt|tasteless|crud[oa]|insipid|seco','suciedad':r'\bsuci|cucaracha|mosca|\bdirty|mal olor|huele'}
QUEJA={k:re.compile(v) for k,v in QUEJA.items()}
CAD=re.compile(r'starbucks|cielito|punta del cielo|tim hortons|costa coffee|italian coffee|finca santa|oxxo|dunkin|krispy|caffenio|mccafe|sanborns|7.?eleven|circle k|la casa de tono')
norm=lambda s:re.sub(r'\s+',' ',re.sub(r'[^a-z0-9 ]',' ',unicodedata.normalize('NFKD',s.lower()).encode('ascii','ignore').decode()))
FI=f'{O}/google_place_ids.json'
if not os.path.exists(FI):
    V=pd.read_pickle(f'{S}/pq/viables.pkl'); p=gpd.GeoSeries(gpd.points_from_xy(V.x,V.y),crs=32614).to_crs(4326); V['lat'],V['lon']=p.y.values,p.x.values
    def ids(a):
        z,bajo=a; f={'locationFilter':{'circle':{'latLng':{'latitude':z.lat,'longitude':z.lon},'radius':400}},'typeFilter':{'includedPrimaryTypes':['coffee_shop','cafe']},'operatingStatus':['OPERATING_STATUS_OPERATIONAL']}
        if bajo: f['ratingFilter']={'maxRating':4.0}
        r=red(lambda:ses.post('https://areainsights.googleapis.com/v1:computeInsights',headers=H,json={'insights':['INSIGHT_PLACES'],'filter':f},timeout=20)); return bajo,[x['place'] for x in r.json().get('placeInsights',[])] if r.ok else None
    with ThreadPoolExecutor(8) as ex: R=list(ex.map(ids,[(z,b) for z in V.itertuples() for b in(0,1)]))
    print('consultas de zona sin respuesta',sum(x[1] is None for x in R)); D={'general':sorted({i for b,l in R if not b for i in l or []}),'bajos':sorted({i for b,l in R if b for i in l or []})}; json.dump(D,open(FI,'w'))
D=json.load(open(FI)); print('lugares unicos',len(D['general']),'con calificacion <=4.0',len(D['bajos']))
r=random.Random(7); g=D['general'][:]; r.shuffle(g); b=[x for x in D['bajos']]; r.shuffle(b); off=700 if PIL else 0; ng=int(N*.75); azar=g[off:off+ng]; extra=[x for x in b if x not in set(azar)][off//4:][:N-ng]
def det(a):
    i,m=a; q=red(lambda:ses.get('https://places.googleapis.com/v1/'+i,headers={**H,'X-Goog-FieldMask':'displayName,rating,userRatingCount,reviews.rating,reviews.originalText,reviews.publishTime'},timeout=20))
    if not q.ok: return ('error',q.status_code)
    d=q.json()
    if CAD.search(norm(d.get('displayName',{}).get('text',''))): return ('cadena',0)
    return ('ok',[(m,hash(i),d.get('rating'),d.get('userRatingCount',0),v['rating'],v['publishTime'][:4],norm(v.get('originalText',{}).get('text',''))) for v in d.get('reviews',[]) if v.get('originalText',{}).get('text')])
with ThreadPoolExecutor(8) as ex: R=list(ex.map(det,[(i,'azar') for i in azar]+[(i,'baja') for i in extra]))
print('resultado',collections.Counter(x[0] for x in R),[x[1] for x in R if x[0]=='error'][:3])
F=pd.DataFrame([z for k,l in R if k=='ok' for z in l],columns='m lugar cal nres est anio t'.split())
for k,x in TEMAS.items(): F[k]=F.t.map(lambda s:bool(x.search(s)))
for k,x in QUEJA.items(): F['q_'+k]=F.t.map(lambda s:bool(x.search(s)))
T=list(TEMAS); print('resenas',len(F),'lugares',F.lugar.nunique(),'| sin tema',round((~F[T].any(axis=1)).mean(),3))
if PIL: # palabras sueltas mas comunes en resenas sin ningun tema o negativas (sin contexto), para afinar el diccionario
    stop=set('de la que el en y a los se del las un por con no una su para es al lo como mas o pero sus le ya este si porque esta muy sin sobre ser me hasta hay donde todo nos te the and to of is it in i for was they with my are you we this that at on have so but be not as me lugar cafe coffee place'.split())
    for n,s in(('sin tema',F[~F[T].any(axis=1)]),('<=3 estrellas',F[F.est<=3])): print(n,len(s),[f'{w}:{c}' for w,c in collections.Counter(w for t in s.t for w in set(t.split()) if w not in stop and len(w)>2).most_common(45) if c>1])
A=F[F.m=='azar']; rng=np.random.default_rng(0)
def ic(d,f):
    G=[x for _,x in d.groupby('lugar')]; v=[]
    for _ in range(300): v.append(f(pd.concat([G[i] for i in rng.integers(0,len(G),len(G))])))
    return [round(float(x),4) for x in np.nanpercentile(v,[2.5,97.5])]
cols=T+['q_'+k for k in QUEJA]; cu=lambda d:d[cols].mean()
def boot(d,f,B=300):
    g=d.groupby('lugar',sort=False).indices; L=list(g.values()); out=[]
    for _ in range(B): out.append(f(d.iloc[np.concatenate([L[i] for i in rng.integers(0,len(L),len(L))])]))
    return np.nanpercentile(np.array(out),[2.5,97.5],axis=0)
pos,neg=lambda d:d[d.est==5],lambda d:d[d.est<=3]; dif=lambda d:(cu(neg(d))-cu(pos(d))).values
U=pd.DataFrame({'general':cu(A),'cinco':cu(pos(F)),'tres_o_menos':cu(neg(F))}); a=boot(A,lambda d:cu(d).values); U['gen_lo'],U['gen_hi']=a; a=boot(F,dif); U['dif_lo'],U['dif_hi']=a; U['est_media']=[F.loc[F[c],'est'].mean() for c in cols]
print(U.round(3).to_string()); info=dict(fecha=str(dt.date.today()),lugares=int(F.lugar.nunique()),lugares_azar=int(A.lugar.nunique()),resenas=len(F),resenas_azar=len(A),n5=int((F.est==5).sum()),n3=int((F.est<=3).sum()),sin_tema=float((~F[T].any(axis=1)).mean()),estrellas_azar=A.est.value_counts(normalize=True).round(3).to_dict(),anios=F.anio.value_counts(normalize=True).round(3).to_dict())
# lugares sobresalientes contra flojos (con 50+ resenas)
hi,lo=F[(F.cal>=4.7)&(F.nres>=50)],F[(F.cal<=4.0)&(F.nres>=50)]; U['lugar_alto'],U['lugar_bajo']=cu(hi),cu(lo); info.update(lug_alto=int(hi.lugar.nunique()),lug_bajo=int(lo.lugar.nunique()))
print(U[['lugar_alto','lugar_bajo']].round(3).to_string()); print(info)
if not PIL: json.dump(dict(info=info,temas={k:{c:(None if pd.isna(x) else round(float(x),4)) for c,x in v.items()} for k,v in U.T.to_dict().items()}),open(f'{O}/resenas_temas.json','w'),ensure_ascii=False,indent=1)
