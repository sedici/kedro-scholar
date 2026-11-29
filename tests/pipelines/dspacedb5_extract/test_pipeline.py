import pandas as pd
import pytest
from kedro_cic.pipelines.dspacedb5_extract.nodes import (
    build_dspacedb5_extract_context,
    extract_dspacedb5_table,
)
from kedro_cic.pipelines.dspacedb5_extract.pipeline import (
    DSPACE5_TABLES,
    create_pipeline,
)

OPTIONS = {
    "env": "dev",
    "source_label": "SEDICI",
    "base_url": "https://sedici.unlp.edu.ar/",
    "institution_ror": "https://ror.org/01tjs6929",
    "source_schema": "public",
}


def test_build_extract_context_normalizes_provenance() -> None:
    context = build_dspacedb5_extract_context(
        OPTIONS,
        extract_datetime="2026-11-26T21:00:00-03:00",
    )

    assert context.to_dict("records") == [
        {
            "source_system": "dspacedb5",
            "source_label": "sedici",
            "base_url": "sedici.unlp.edu.ar",
            "institution_ror": "https://ror.org/01tjs6929",
            "source_schema": "public",
            "extract_env": "dev",
            "extract_datetime": pd.Timestamp("2026-11-27T00:00:00"),
        }
    ]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("env", "test"),
        ("source_label", ""),
        ("base_url", ""),
        ("institution_ror", ""),
        ("source_schema", "public; drop schema public"),
    ],
)
def test_build_extract_context_rejects_invalid_options(field: str, value: str) -> None:
    options = {**OPTIONS, field: value}

    with pytest.raises(ValueError):
        build_dspacedb5_extract_context(options)


def test_extract_table_preserves_dataframe() -> None:
    source = pd.DataFrame({"item_id": [1], "in_archive": [True]})
    context = build_dspacedb5_extract_context(
        OPTIONS,
        extract_datetime="2026-11-27T00:00:00",
    )

    assert extract_dspacedb5_table(source, context) is source


def test_extract_table_requires_one_context_row() -> None:
    source = pd.DataFrame({"item_id": [1]})

    with pytest.raises(ValueError):
        extract_dspacedb5_table(source, pd.DataFrame())


def test_extract_pipeline_reuses_one_namespaced_node_per_table() -> None:
    pipeline = create_pipeline()

    assert len(pipeline.nodes) == len(DSPACE5_TABLES) + 1
    assert pipeline.inputs() == {
        "params:dspacedb5_extract_options",
        *(f"dspacedb5/public/{table}" for table in DSPACE5_TABLES),
    }
    assert pipeline.outputs() == {
        *(f"raw/dspacedb5/{table}#parquet" for table in DSPACE5_TABLES),
    }

    context_node = next(
        pipeline_node
        for pipeline_node in pipeline.nodes
        if pipeline_node.name == "build_extract_context"
    )
    assert context_node.outputs == ["raw/dspacedb5/extract_context#parquet"]

    table_nodes = [
        pipeline_node for pipeline_node in pipeline.nodes if pipeline_node.namespace
    ]
    assert {pipeline_node.name for pipeline_node in table_nodes} == {
        f"{table}.extract_table" for table in DSPACE5_TABLES
    }
    assert all(
        "raw/dspacedb5/extract_context#parquet" in pipeline_node.inputs
        for pipeline_node in table_nodes
    )
