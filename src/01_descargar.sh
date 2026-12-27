#!/bin/bash
# Uso: bash 01_descargar.sh DIR_CRUDOS   (crea data/..., pq/). Fuentes: INEGI y datos.cdmx.gob.mx
set -e; cd "$1"; mkdir -p pq data/{denue15,denue19,denue26,censo10,censo20,mg,col,crimen,metro,mb,eco,afl,cat}; cd data
I=https://www.inegi.org.mx/contenidos; D=https://datos.cdmx.gob.mx/dataset; g(){ curl -sfL -C - --retry 3 -A "Mozilla/5.0" -o "$1" "$2"; }
g denue26/d.zip $I/masiva/denue/denue_09_csv.zip; g denue19/d.zip $I/masiva/denue/2019_11/denue_09_1119_csv.zip; g denue15/d.zip $I/masiva/denue/2015/denue_09_25022015_csv.zip
g censo20/d.zip $I/programas/ccpv/2020/datosabiertos/ageb_manzana/ageb_mza_urbana_09_cpv2020_csv.zip; g censo10/d.zip $I/programas/ccpv/2010/datosabiertos/ageb_y_manzana/resageburb_09_2010_csv.zip
g mg/d.zip $I/productos/prod_serv/contenidos/espanol/bvinegi/productos/geografia/marcogeo/889463807469/09_ciudaddemexico.zip
g col/col.json $D/04a1900a-0c2f-41ed-94dc-3d2d5bad4065/resource/8070ee81-9111-437e-a3dd-0c3cc6dce9f4/download/8070ee81-9111-437e-a3dd-0c3cc6dce9f4.json
for y in 2019 2024; do g crimen/c${y:2}.csv https://archivo.datos.cdmx.gob.mx/FGJ/carpetas/carpetasFGJ_$y.csv; done
g metro/d.zip $D/1b014317-ddb1-46c7-ac79-7330c652abe3/resource/288b10dd-4f21-4338-b1ed-239487820512/download/288b10dd-4f21-4338-b1ed-239487820512.zip
g mb/d.zip $D/63a08f93-e959-430f-8dc4-bf07182401e6/resource/66cd5773-d83f-4a80-8c15-8ab34851e046/download/66cd5773-d83f-4a80-8c15-8ab34851e046.zip
g eco/d.zip $D/a1d7c132-fb1b-4e8c-bb74-4bb618563eb2/resource/e764a27c-2043-42e8-a17f-5a04674b0f1b/download/e764a27c-2043-42e8-a17f-5a04674b0f1b.zip
g afl/a.csv $D/f2046fd5-51b5-4876-b008-bd65d95f9a02/resource/0e8ffe58-28bb-4dde-afcd-e5f5b4de4ccb/download/afluenciastc_simple_11_2026.csv
curl -s "https://datos.cdmx.gob.mx/api/3/action/package_show?id=informacion-catastral-de-la-ciudad-de-mexico" | grep -oE 'https[^"]*\.csv' | sort -u | while read u; do g cat/$(basename $u) $u; done
for x in denue26 denue19 denue15 censo20 censo10 metro mb eco; do (cd $x; unzip -qo d.zip); done; (cd mg; unzip -qo d.zip 'conjunto_de_datos/09a.*')
