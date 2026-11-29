from kedro.pipeline import Pipeline, node

from .nodes import build_dspacedb5_extract_context, extract_dspacedb5_table

DSPACE5_TABLES = (
    "bitstream",
    "bundle2bitstream",
    "collection",
    "collection2item",
    "community",
    "community2collection",
    "community2community",
    "handle",
    "item",
    "item2bundle",
    "metadatafieldregistry",
    "metadataschemaregistry",
    "metadatavalue",
)


_TABLE_PIPELINE = Pipeline(
    [
        node(
            func=extract_dspacedb5_table,
            inputs=["source_table", "extract_context"],
            outputs="raw_table",
            name="extract_table",
        )
    ]
)


# Creates one namespaced pipeline instance for a DSpace table.
# The namespace maps the catalog input for that table.
# It also maps the node output to the corresponding raw Parquet dataset.
def _create_table_pipeline(table: str) -> Pipeline:
    return Pipeline(
        _TABLE_PIPELINE,
        inputs={
            "source_table": f"dspacedb5/public/{table}",
            "extract_context": "raw/dspacedb5/extract_context#parquet",
        },
        outputs={"raw_table": f"raw/dspacedb5/{table}#parquet"},
        namespace=table,
    )


# Builds the extraction graph for the supported DSpace 5 tables.
# One node creates the run context before the namespaced table nodes consume it.
def create_pipeline(**kwargs) -> Pipeline:
    context_pipeline = Pipeline(
        [
            node(
                func=build_dspacedb5_extract_context,
                inputs="params:dspacedb5_extract_options",
                outputs="raw/dspacedb5/extract_context#parquet",
                name="build_extract_context",
            )
        ]
    )
    table_pipelines = [_create_table_pipeline(table) for table in DSPACE5_TABLES]

    return Pipeline(
        [context_pipeline, *table_pipelines],
        tags="dspacedb5_extract",
    )
