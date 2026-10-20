# Extracción anual de OpenAlex

`openalex_extract` obtiene obras de OpenAlex para un único año de publicación.
A partir de esas obras descubre los autores, instituciones, fuentes y funders
relacionados. En esta etapa hidrata autores, instituciones y fuentes; los
funders quedan disponibles como relación diagnóstica, sin una consulta adicional.

Cada ejecución productiva conserva particiones identificadas por año, por
ejemplo `2026.parquet`, tanto para obras como para las entidades hidratadas.

La configuración base usa `env: dev`, una página, diez obras y hasta cinco
entidades relacionadas de cada tipo. En ese modo sólo se reemplazan los archivos
`yearly_dev.parquet`; no se escribe ninguna partición destinada a carga.

```bash
kedro run --pipeline openalex_extract
```

Para una extracción completa, definir en `conf/local/parameters_openalex_extract.yml`
el año y el modo productivo:

```yaml
openalex_extract_options:
  publication_year: 2026
  env: prod
  work_query_options:
    per_page: 100
    max_pages:
  related_entity_options:
    entity_limit:
```

Después ejecutar el mismo pipeline. La carga de las particiones anuales es una
etapa posterior y no debe ejecutarse como parte de una prueba `dev`.

El alcance directo utiliza el ROR de la UNLP:

```yaml
work_filter: authorships.institutions.ror
work_filter_value: "https://ror.org/01tjs6929"
```

El alcance de linaje institucional se configura por separado:

```yaml
work_filter: authorships.institutions.lineage
work_filter_value: I874386039
```
