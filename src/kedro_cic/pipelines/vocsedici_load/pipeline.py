"""Pipeline definition for ``vocsedici_load``."""

from kedro.pipeline import Pipeline, node

from .nodes import vocsedici_load_tables


_INPUT_TABLES = [
    "raw/voc/node#parquet",
    "raw/voc/node_field_data#parquet",
    "raw/voc/paragraphs_item#parquet",
    "raw/voc/paragraphs_item_field_data#parquet",
    "raw/voc/paragraph__field_persona_id#parquet",
    "raw/voc/paragraph__field_institucion#parquet",
    "raw/voc/paragraph__field_fecha_inicio#parquet",
    "raw/voc/paragraph__field_fecha_fin#parquet",
    "raw/voc/node__field_nombre#parquet",
    "raw/voc/node__field_apellido#parquet",
    "raw/voc/node__field_orcid#parquet",
    "raw/voc/node__field_mail#parquet",
    "raw/voc/node__field_dni#parquet",
    "raw/voc/node__field_cuit#parquet",
    "raw/voc/node__field_telefono#parquet",
    "raw/voc/node__field_direcci_n#parquet",
    "raw/voc/node__field_google_scholar#parquet",
    "raw/voc/node__field_researchgate#parquet",
    "raw/voc/node__field_old_id#parquet",
    "raw/voc/node__field_filiacion#parquet",
    "raw/voc/node__field_nombre_institucion#parquet",
    "raw/voc/node__field_nombre_institucion_variant#parquet",
    "raw/voc/node__field_abreviatura#parquet",
    "raw/voc/node__field_id_pidu#parquet",
    "raw/voc/node__field_id_termino#parquet",
    "raw/voc/node__field_padre#parquet",
]

_OUTPUT_TABLES = [
    dataset.replace("raw/voc/", "ldg/vocsedici/").replace("#parquet", "")
    for dataset in _INPUT_TABLES
]


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="vocsedici_load_tables",
                func=vocsedici_load_tables,
                inputs=_INPUT_TABLES,
                outputs=_OUTPUT_TABLES,
            )
        ],
        tags="vocsedici_load",
    )
