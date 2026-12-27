import sys,json,re,numpy as np,pandas as pd,geopandas as gpd
from scipy.spatial import cKDTree
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter as L
S,O=sys.argv[1:3]; V=pd.read_pickle(f'{S}/pq/viables.pkl'); C=pd.read_pickle(f'{S}/pq/colonias.pkl')
g=pd.read_pickle(f'{S}/pq/malla_26.pkl'); d=pd.read_pickle(f'{S}/pq/m_dem.pkl'); g[['altas_esp','cafes_esp']]=d[['altas_esp','cafes_esp']].values
ll=gpd.GeoSeries(gpd.points_from_xy(g.x,g.y),crs=32614).to_crs(4326); g['lat'],g['lon']=ll.y.values,ll.x.values
n=pd.read_pickle(f'{S}/pq/cafes_26.pkl'); t=cKDTree(n[['x','y']].values)
T=lambda s:' '.join(w if w in('de','del','la','los','las','y') and i else w.capitalize() for i,w in enumerate(s.lower().split()))
ac={'Veronica Anzures':'Verónica Anzures','Cuauhtemoc':'Cuauhtémoc','Juarez':'Juárez','Napoles':'Nápoles','Escandon':'Escandón','Algarin':'Algarín','San Angel':'San Ángel','Tlacoquemecatl del Valle':'Tlacoquemécatl del Valle','Sta Cruz Atoyac':'Santa Cruz Atoyac','Hipodromo':'Hipódromo','Hipodromo Condesa':'Hipódromo Condesa','Benito Juarez':'Benito Juárez','Alvaro Obregon':'Álvaro Obregón','Coyoacan':'Coyoacán'}
nom=lambda s:ac.get(T(s),T(s)); pts=[]
for _,r in V.head(30).iterrows():
    q=g[g.CVEUT.isin(r.cves)].copy(); q['s']=q.altas_esp.rank(pct=True)+((q.cafes_esp-q.cafes_400)/np.sqrt(q.cafes_esp+1)).rank(pct=True); b=q.sort_values('s').iloc[-1]
    i=t.query_ball_point([b.x,b.y],400); c=n.iloc[i]; pts.append(dict(lat=round(b.lat,5),lon=round(b.lon,5),comp=int(c.cafe.sum()),cad=int((c.cadena).sum()),nombres=[T(re.sub(r'\s+',' ',str(x)))[:32] for x in c[c.cafe].nom.head(8)]))
out=[]
for k,(_,r) in enumerate(V.iterrows()):
    o=dict(rk=int(r.rk),z=nom(r.zona),a=nom(r.alc),p=round(r.puntaje,1),t10=round(r.prob_top10*100),lo=int(r.rk_p10),hi=int(r.rk_p90),alt=round(r.altas_esp,1),caf=round(r.cafes_400,1),esp=round(r.cafes_esp,1),renta=int(round(r.renta)),src=r.fuente,eq=round(r.equilibrio),v10=round(r.venta_10pct),k={c[2:]:round(r[c]*100,2) for c in V if c.startswith('k_')},c={c[2:]:round(r[c]*100) for c in V if c.startswith('i_')},pr=round(r.presion*100),db=round(r.debiles*100))
    if k<30:o['pt']=pts[k]
    out.append(o)
geo=gpd.read_file(f'{S}/data/col/col.json').to_crs(32614); geo['geometry']=geo.geometry.simplify(22); rk={c:int(r.rk) for _,r in V.iterrows() for c in r.cves}
x0,y0,x1,y1=474500,2134500,494500,2157500; F=[]
for _,r in geo.iterrows():
    c=r.geometry.centroid
    if not(x0-800<c.x<x1+800 and y0-800<c.y<y1+800): continue
    ps=r.geometry.geoms if r.geometry.geom_type=='MultiPolygon' else [r.geometry]
    F.append([rk.get(r.CVEUT,0),T(r.NOMUT),''.join('M'+'L'.join(f'{int((x-x0)/10)},{int((y1-y)/10)}' for x,y in p.exterior.coords[:-1])+'Z' for p in ps if p.area>8000)])
F=[f for f in F if f[2]]; cen=[[int(r.rk),int((r.x-x0)/10),int((y1-r.y)/10)] for _,r in V.head(12).iterrows()]
ml=gpd.read_file(f'{S}/data/metro/stcmetro_shp/STC_Metro_lineas_utm14n.shp'); ml['geometry']=ml.geometry.simplify(15); px=lambda x,y:(int((x-x0)/10),int((y1-y)/10)); met=[]
for h in ml.geometry:
    for q in (h.geoms if h.geom_type=='MultiLineString' else [h]): met.append('M'+'L'.join('%d,%d'%px(c[0],c[1]) for c in q.coords))
nn=n[(n.x.between(x0,x1))&(n.y.between(y0,y1))]; caf=[''.join('M%d,%dh0'%px(a,b) for a,b in zip(q.x,q.y)) for q in (nn[nn.cafe],nn[nn.cadena])]
cen=[[int(r.rk),*px(r.x,r.y)] for _,r in V.iterrows()]
json.dump(dict(w=2000,h=2300,zonas=out,mapa=F,cen=cen,metro=''.join(met),cafes=caf,resenas=json.load(open(f'{O}/resenas_temas.json'))),open('pagina/datos.json','w'),ensure_ascii=False,separators=(',',':'))
# Excel
A=pd.DataFrame([{**{'Lugar':o['rk'],'Zona':o['z'],'Alcaldía':o['a'],'Puntaje':o['p'],'% de escenarios en top 10':o['t10']/100,'Lugar (p10)':o['lo'],'Lugar (p90)':o['hi'],'Aperturas esperadas a 400 m':o['alt'],'Cafeterías a 400 m':o['caf'],'Cafeterías esperadas':o['esp'],'Renta $/m² mes':o['renta'],'Fuente renta':o['src']},**{'Pct. '+k:v for k,v in o['k'].items()},'Presión competitiva (percentil)':o['pr'],**{'Presión: '+k:v for k,v in o['c'].items()},'Rivales débiles (percentil)':o['db'],'Punto sugerido (lat)':o.get('pt',{}).get('lat'),'Punto sugerido (lon)':o.get('pt',{}).get('lon'),'Cafeterías junto al punto':', '.join(o.get('pt',{}).get('nombres',[]))} for o in out])
with pd.ExcelWriter(f'{O}/zonas_cafeteria_cdmx.xlsx',engine='openpyxl') as w:
    A.to_excel(w,sheet_name='Ranking',index=False); wb=w.book; s=wb.create_sheet('Economia'); E=[('Superficie del local (m²)',60),('Ticket promedio con IVA ($)',110),('IVA',.16),('Costo de insumos (% de venta neta)',.30),('Comisión de tarjeta (%)',.03),('Personas en nómina',4),('Sueldo mensual por persona ($)',12700),('Factor de carga social y prestaciones',1.35),('Otros fijos al mes ($)',20000),('Días abiertos al mes',30)]
    s['A1']='Supuestos (editar celdas azules)'; 
    for i,(a,b) in enumerate(E,2): s.cell(i,1,a); s.cell(i,2,b).font=Font(color='0000FF')
    for i in(4,5,6): s.cell(i,2).number_format='0%'
    h=['Zona','Renta $/m²','Renta mensual','Costos fijos','Tickets/día para no perder','Tickets/día para renta = 10% de venta']
    for j,x in enumerate(h,1): s.cell(14,j,x)
    for i in range(30):
        r=15+i; s.cell(r,1,f'=Ranking!B{i+2}'); s.cell(r,2,f'=Ranking!K{i+2}'); s.cell(r,3,f'=B{r}*$B$2'); s.cell(r,4,f'=C{r}+$B$7*$B$8*$B$9+$B$10'); s.cell(r,5,f'=D{r}/($B$3/(1+$B$4)*(1-$B$5-$B$6))/$B$11'); s.cell(r,6,f'=C{r}/0.1/($B$3/(1+$B$4))/$B$11')
        for c in(2,3,4): s.cell(r,c).number_format='$#,##0'
        for c in(5,6): s.cell(r,c).number_format='0'
    pd.read_csv(f'{O}/supervivencia_variables.csv').to_excel(w,sheet_name='Supervivencia',index=False)
    rs=json.load(open(f'{O}/resenas_temas.json'))['temas']; pd.DataFrame([{'Tema o queja':k.replace('q_','Queja: '),'% general':v['general'],'IC 95% inf':v['gen_lo'],'IC 95% sup':v['gen_hi'],'% en 5 estrellas':v['cinco'],'% en 3 o menos':v['tres_o_menos'],'Estrellas promedio':v['est_media'],'% en cafeterías 4.7+':v['lugar_alto'],'% en cafeterías 4.0-':v['lugar_bajo']} for k,v in rs.items()]).to_excel(w,sheet_name='Resenas',index=False)
    for q in wb: 
        hd=14 if q.title=='Economia' else 1
        for c in q[hd]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='8F1230'); c.alignment=Alignment(wrap_text=True,vertical='top')
        for j in range(1,q.max_column+1): q.column_dimensions[L(j)].width=16
        q.column_dimensions['A'].width=40 if q.title=='Economia' else 14; 
        if q.title!='Economia': q.freeze_panes='C2'
    wb['Ranking'].column_dimensions['B'].width=28; wb['Economia']['A1'].font=Font(bold=True)
    for r in wb['Ranking'].iter_rows(min_row=2,min_col=5,max_col=5): r[0].number_format='0%'
for o in out[:12]: print(o['rk'],o['z'],o['pt'])
