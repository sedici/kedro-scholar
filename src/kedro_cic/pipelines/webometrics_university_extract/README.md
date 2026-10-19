# webometrics_university_extract

Selecciona universidades desde
`ldg_webometrics.university_latinamerica_ranking` y descarga sus fichas
públicas. Conserva el HTML y normaliza el histórico publicado a una fila por
universidad, año y edición.

El entorno `dev` limita la selección a pocas universidades y permite probar el
recorrido inmediatamente después de `webometrics_ranking_load`, sin ejecutar
modelos dbt. La configuración base reserva las primeras 100 del ranking
latinoamericano para la extracción completa.

```bash
kedro run --pipeline webometrics_university_extract
```
