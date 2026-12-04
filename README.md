# kedro-scholar

English | [Español](LEEME.md)

Kedro pipelines for extracting scholarly and academic data, preserving raw
artifacts, and loading relational data for downstream transformation.

## Responsibility

`kedro-scholar` connects to source systems, processes raw files, and loads
relations into PostgreSQL with their extraction and load context.

Analytical transformation and modeling are handled by [`dbt-scholar`](https://github.com/sedici/dbt-scholar).
Credentials, data dumps, and generated artifacts are not part of this repository.

## Requirements

- Python 3.10 or later.
- Access to the source and destination systems required by the selected
  pipeline.

Create a virtual environment and install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Sensitive or environment-specific configuration belongs in `conf/local/`,
which is not versioned. Shared, non-sensitive configuration lives in
`conf/base/`.

## Run a pipeline

List the registered pipelines:

```bash
kedro registry list
```

Run one pipeline by name:

```bash
kedro run --pipeline <pipeline_name>
```

Use `kedro viz` to inspect the pipeline graph and `kedro jupyter lab` to work
with the project notebooks.

## Project structure

- `src/kedro_cic/pipelines/`: pipeline and node implementations.
- `conf/`: catalog entries and shared parameters.
- `notebooks/`: source exploration and node validation.
- `docs/`: operational guides for specific sources and workflows.
- `data/`: local artifacts excluded from version control.

## Documentation

- [OAI-PMH harvesting and loading](docs/oai-harvest.md)
- [Google Scholar profile loading](docs/googlescholar-profile.md)
- [DSpace 5 extraction pipeline](src/kedro_cic/pipelines/dspacedb5_extract)
- [DSpace 5 loading pipeline](src/kedro_cic/pipelines/dspacedb5_load)
- [Contribution guide](CONTRIBUTING.md)
