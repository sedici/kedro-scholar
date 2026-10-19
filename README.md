# kedro-cic

Pipelines and notebooks to ingest, integrate, and curate scientometric/bibliometric data from open scholarly sources (Kedro 1.1.1).

## Context
This repository implements (as part of the thesis work) a data integration architecture for institutional *Open Science* analytics and decision support. From a modeling perspective, it combines:
- **Integration** using **Data Vault 2.0** (normalization, lineage/traceability, and historization).
- **Presentation/consumption** using a **dimensional model** (star-schema data marts).

Layer-wise, the typical flow is: extraction/landing (raw/`ldg_`) → integration (DV/`dv_`) → exposure (DM/`dm_`).

## Quick requirements
- Python 3.10+ and `pip`.
- Install dependencies: `pip install -r requirements.txt`
- Sensitive configuration in `conf/local/` (not versioned): tokens, credentials, DSNs, and source-specific filters.

## Running
- By default, the project runs in `dev` mode (useful to iterate faster and avoid large loads). To change it for a single run, override the corresponding `...env` parameter via `--params`.
- Run the full project: `kedro run`
- Run a specific pipeline (e.g., OAI load): `kedro run --pipeline oai_load`
- Force `dev` for a single run: `kedro run --params oai_load_options.env=dev`
- Force a complete OAI load: `kedro run --pipeline oai_load --params oai_load_options.env=full`

## Available pipelines

Los desarrollos nuevos siguen la convención:

```text
<fuente>_<entidad>_<acción>
```

La fuente se escribe como una unidad, sin puntos ni guiones bajos internos. Por
ejemplo, `voc.sedici` se representa como `vocsedici` y `scholar.google` como
`googlescholar`. La entidad puede omitirse cuando el pipeline procesa la fuente
completa; la acción suele ser `extract` o `load`.

El directorio `src/kedro_cic/pipelines/` permite reconocer las implementaciones
con un `ls`. Los nombres ejecutables se definen en
`src/kedro_cic/pipeline_registry.py` y pueden consultarse con:

```bash
kedro registry list
```

Los pipelines históricos que usan `<acción>_<fuente>` se mantienen por
compatibilidad con la tesis y con ejecuciones existentes. No se deben borrar ni
renombrar sin revisar primero sus referencias y consumidores.

Examples:
- Harvest OAI-PMH: `kedro run --pipeline oai_extract`
- Load a Google Scholar profile: `kedro run --pipeline googlescholar_profile_load`
- Load UNLP profiles found in manually downloaded search results: `kedro run --pipeline googlescholar_profile_search_load`

## Visualization (Kedro-Viz)
- Start Kedro-Viz: `kedro viz`

## OAI-PMH por fuente

El procedimiento completo de configuración, cosecha, reconciliación, controles
y carga está en [docs/oai-harvest.md](docs/oai-harvest.md).

El área raw conserva el último snapshot OAI descargado, independientemente de
la institución:

```text
data/01_raw/oai/identifiers.parquet
data/01_raw/oai/records.parquet
```

La configuración local define la procedencia que se incorpora a cada fila:

```yaml
# conf/local/parameters_oai_extract.yml
oai_extract_options:
  source_key: uca
  base_url: https://repositorio.uca.edu.ar/oai
  context: request
  repository_identifier: repositorio.uca.edu.ar
  institution_ror: https://ror.org/0422kzb24
  metadata_prefix: oai_dc
  dev_page_limit: 2
  env: dev
```

La prueba acotada se ejecuta con el pipeline completo:

```bash
kedro run --pipeline oai_extract
```

El modo `dev` limita la extracción a `dev_page_limit` páginas por ventana y la
recuperación individual a `dev_identifier_limit` identificadores. La carga se
realiza después, mediante `oai_load`, cuando el snapshot fue validado.

## Perfiles de Google Scholar

La carga de perfiles descargados manualmente y sus publicaciones se documenta
en [docs/googlescholar-profile.md](docs/googlescholar-profile.md).

## Notebooks
- Start an interactive environment: `kedro jupyter lab` (or `kedro jupyter notebook`).

## Pre-merge checklist
- Ensure tokens/credentials live only in `conf/local/` (and that no secrets are hardcoded in `conf/base/`).
- Run the key pipelines or notebooks you plan to use in `main`.
- Check `git status` to confirm the changes are the expected ones before opening a PR/merging.
