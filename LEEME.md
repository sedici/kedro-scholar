# kedro-scholar

[English](README.md) | Español

Pipelines Kedro para extraer datos científicos y académicos, conservar
artefactos raw y cargar datos relacionales para su transformación posterior.

## Responsabilidad

`kedro-scholar` se conecta con los sistemas fuente, procesa archivos crudos y
carga relaciones en PostgreSQL junto con su contexto de extracción y carga.

La transformación y el modelado analítico corresponden a [`dbt-scholar`](https://github.com/sedici/dbt-scholar).
Las credenciales, los dumps y los artefactos generados no forman parte de este repositorio.

## Requisitos

- Python 3.10 o posterior.
- Acceso a los sistemas de origen y destino requeridos por el pipeline
  seleccionado.

Crear un entorno virtual e instalar las dependencias:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

La configuración sensible o propia de un entorno se guarda en `conf/local/`,
que no se versiona. La configuración compartida y no sensible se encuentra en
`conf/base/`.

## Ejecutar un pipeline

Listar los pipelines registrados:

```bash
kedro registry list
```

Ejecutar un pipeline por nombre:

```bash
kedro run --pipeline <nombre_del_pipeline>
```

`kedro viz` permite inspeccionar el grafo de pipelines y `kedro jupyter lab`
abre el entorno de trabajo con notebooks.

## Estructura del proyecto

- `src/kedro_cic/pipelines/`: implementación de pipelines y nodos.
- `conf/`: entradas del catálogo y parámetros compartidos.
- `notebooks/`: exploración de fuentes y validación de nodos.
- `docs/`: guías operativas para fuentes y flujos específicos.
- `data/`: artefactos locales excluidos del control de versiones.

## Documentación

- [Cosecha y carga OAI-PMH](docs/oai-harvest.md)
- [Carga de perfiles de Google Scholar](docs/googlescholar-profile.md)
- [Pipeline de extracción de DSpace 5](src/kedro_cic/pipelines/dspacedb5_extract)
- [Pipeline de carga de DSpace 5](src/kedro_cic/pipelines/dspacedb5_load)
- [Guía de contribución](CONTRIBUTING.md)
