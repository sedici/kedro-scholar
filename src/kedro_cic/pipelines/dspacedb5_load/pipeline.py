from kedro.pipeline import Pipeline, node

from kedro_cic.pipelines.dspacedb5_extract.pipeline import DSPACE5_TABLES

from .nodes import build_dspacedb5_load_context, prepare_dspacedb5_table_for_load

_TABLE_PIPELINE = Pipeline(
    [
        node(
            func=prepare_dspacedb5_table_for_load,
            inputs=["raw_table", "load_context"],
            outputs="landing_table",
            name="load_table",
        )
    ]
)


# Creates one namespaced load pipeline for a DSpace 5 table.
# The namespace maps one raw Parquet input to its relational landing output.
def _create_table_pipeline(table: str) -> Pipeline:
    return Pipeline(
        _TABLE_PIPELINE,
        inputs={
            "raw_table": f"raw/dspacedb5/{table}#parquet",
            "load_context": "ldg/dspacedb5/extract_context",
        },
        outputs={"landing_table": f"ldg/dspacedb5/{table}"},
        namespace=table,
    )


# Builds the load graph for the DSpace 5 extraction contract.
# The context node runs once before every namespaced table node consumes it.
def create_pipeline(**kwargs) -> Pipeline:
    context_pipeline = Pipeline(
        [
            node(
                func=build_dspacedb5_load_context,
                inputs="raw/dspacedb5/extract_context#parquet",
                outputs="ldg/dspacedb5/extract_context",
                name="build_load_context",
            )
        ]
    )
    table_pipelines = [_create_table_pipeline(table) for table in DSPACE5_TABLES]

    return Pipeline(
        [context_pipeline, *table_pipelines],
        tags="dspacedb5_load",
    )
