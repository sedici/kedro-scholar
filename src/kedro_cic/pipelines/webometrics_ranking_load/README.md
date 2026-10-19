# webometrics_ranking_load

Carga en PostgreSQL las ediciones completas del ranking regional conservadas en
`data/01_raw/webometrics/ranking/university`.

La relación de salida es
`ldg_webometrics.university_latinamerica_ranking`. `latinamerica` representa
el recorte regional como un concepto del proyecto; `ranking_path` conserva
`latin-america`, que es el segmento utilizado por la URL de Webometrics.

En producción, cada ejecución reconstruye el contenido desde todas las particiones
crudas completas disponibles, por lo que incorporar una nueva edición no elimina
las anteriores. En desarrollo se carga únicamente `university_dev`, incluso si el
recorte está marcado como incompleto, para poder probar el recorrido extract-load.
Los HTML se conservan como evidencia de la extracción y permiten volver a
procesar una edición sin depender del estado posterior del sitio web.

```bash
kedro run --pipeline webometrics_ranking_load
```
