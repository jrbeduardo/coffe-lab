# Dónde abrir una cafetería de autor en CDMX

Página: https://jrbeduardo.github.io/coffe-lab/

- `resultados/zonas_cafeteria_cdmx.xlsx`: ranking de 178 zonas, economía con fórmulas editables y variables de supervivencia.
- `pagina/`: mapa, calculadora y método (`index.html` lee `datos.json`; servir con `python3 -m http.server`).
- `src/`: código, en orden. Requiere Python 3.9+, geopandas, scikit-learn, statsmodels y openpyxl.

Reproducir (DIR = carpeta para ~1.5 GB de datos crudos), desde esta carpeta:

    bash src/01_descargar.sh DIR
    for y in 15 19 26; do python src/01b_extraer_denue.py $y DIR; done
    python src/02_variables.py DIR resultados
    for p in vive vive_marca final; do python src/03a_supervivencia.py DIR resultados $p; done
    python src/03b_gentrificacion.py DIR resultados
    python src/03c_demanda.py DIR resultados
    python src/04_ranking.py DIR resultados
    python src/03d_palafox.py DIR resultados            # réplica del artículo (opcional)
    python src/04b_sensibilidad_palafox.py DIR resultados
    python src/06_google_conteos.py DIR resultados      # requiere clave en .env; 1,068 consultas
    python src/06b_google_competencia.py DIR resultados # competencia; 2,314 consultas, unos 4 minutos
    python src/07_ranking_google.py DIR resultados
    python src/08_resenas.py DIR resultados 780         # reseñas; requiere Places API (New), 1,000 consultas gratis al mes
    python src/05_entregables.py DIR resultados

Las rentas (`src/rentas.csv`) se capturaron de Pincali el 26-dic-2026 y los pesos del puntaje están en `src/04_ranking.py`.

Para los pasos con Google, crear `.env` con `GOOGLE_MAPS_API_KEY=...`. Ni la clave ni los archivos `resultados/google_*.json` se incluyen en el repositorio; los pasos 06, 06b y 08 los generan.

`resultados/google_conteos.json` y `resultados/google_competencia.json` contienen conteos de Google obtenidos el 26-dic-2026. Sus términos permiten guardarlos 30 días: bórralos a más tardar el 25-ene-2027. El puntaje derivado sí se conserva.

La página se sirve desde la rama `gh-pages`, que contiene solo `pagina/`. Para actualizarla: `git subtree push --prefix pagina origin gh-pages`.
