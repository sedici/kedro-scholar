# Extracción de rankings de Webometrics

`webometrics_ranking_extract` descarga un listado paginado de instituciones, conserva
el HTML de cada página y genera un conjunto tabular con sus métricas y URLs.

La configuración inicial usa `latin-america` y modo `dev`. En desarrollo solo
consulta una cantidad limitada de páginas y escribe en datasets separados.

```bash
kedro run --pipeline webometrics_ranking_extract
```

Una extracción productiva completa debe usar `env: prod` y `max_pages: null`.
El pipeline comprueba el total de páginas y que las posiciones regionales sean
únicas y consecutivas. Las fichas individuales y su carga relacional quedan
fuera de este pipeline.
