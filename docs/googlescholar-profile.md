# Perfiles de Google Scholar

El pipeline `googlescholar_profile_load` procesa páginas HTML descargadas manualmente
desde perfiles públicos de Google Scholar. No utiliza una API oficial ni
automatiza la navegación o descarga de páginas.

## Entrada

Los HTML de perfiles se almacenan en:

```text
data/01_raw/googlescholar/profile/html/
```

Cada archivo debe identificar el perfil y la fecha de observación:

```text
<scholar_user_id>_<YYYY-MM-DD>.html
```

Ejemplo:

```text
86aXlCEAAAAJ_2026-08-31.html
```

La fecha forma parte del grano de observación. Permite conservar capturas de
varios perfiles y repetir la descarga de un mismo perfil en distintas fechas.

## Salidas

El parser separa cuatro granos:

- `profile`: una fila por perfil y fecha de observación;
- `profile_publication`: una fila por publicación observada en un perfil y fecha;
- `profile_coauthor`: una fila por coautor sugerido dentro de un perfil y fecha;
- `profile_citation_year`: una fila por año de citas mostrado en un perfil y fecha.

Antes de cargar PostgreSQL genera:

```text
data/02_intermediate/googlescholar/profile.csv
data/02_intermediate/googlescholar/profile_publication.csv
data/02_intermediate/googlescholar/profile_coauthor.csv
data/02_intermediate/googlescholar/profile_citation_year.csv
```

Luego materializa las tablas:

```text
ldg_googlescholar.profile
ldg_googlescholar.profile_publication
ldg_googlescholar.profile_coauthor
ldg_googlescholar.profile_citation_year
```

Los nombres de las tablas describen entidades observadas. Selectores HTML como
`#gsc_bdy` o `.gsc_a_tr` pertenecen a la implementación del parser y no forman
parte del contrato de datos.

## Ejecución

Para procesar únicamente perfiles y sus publicaciones:

```bash
kedro run \
  --pipeline googlescholar_profile_load
```

El pipeline `googlescholar_profile_search_load`, basado en páginas de resultados
de búsqueda de autores, continúa siendo independiente de estas tablas.

## Despliegue institucional

El código se desarrolla y valida primero en `kedro-scholar`. Para ejecutarlo en
una instalación institucional:

1. promover la versión validada del código al clon correspondiente;
2. copiar allí solamente los HTML que gobierna esa institución;
3. comprobar su configuración local y destino PostgreSQL;
4. ejecutar la rama de perfiles del pipeline;
5. validar cantidades, identificadores y fechas antes de consumir la landing con dbt.

Los HTML, CSV intermedios y configuraciones locales no se versionan.
