import pandas as pd
import pytest
from kedro_cic.pipelines.dspacedb5_extract.pipeline import DSPACE5_TABLES
from kedro_cic.pipelines.dspacedb5_load.nodes import (
    build_dspacedb5_load_context,
    prepare_dspacedb5_table_for_load,
)
from kedro_cic.pipelines.dspacedb5_load.pipeline import create_pipeline

EXTRACT_CONTEXT = pd.DataFrame(
    [
        {
            "source_system": "dspacedb5",
            "source_label": "sedici",
            "base_url": "sedici.unlp.edu.ar",
            "institution_ror": "https://ror.org/01tjs6929",
            "source_schema": "public",
            "extract_env": "dev",
            "extract_datetime": "2026-11-29T13:16:33-03:00",
        }
    ]
)


def test_build_load_context_adds_one_utc_timestamp() -> None:
    result = build_dspacedb5_load_context(
        EXTRACT_CONTEXT,
        load_datetime="2026-11-29T13:18:24-03:00",
    )

    assert result.loc[0, "extract_datetime"] == pd.Timestamp("2026-11-29T16:16:33")
    assert result.loc[0, "load_datetime"] == pd.Timestamp("2026-11-29T16:18:24")
    assert "load_datetime" not in EXTRACT_CONTEXT.columns


def test_build_load_context_requires_one_row() -> None:
    with pytest.raises(ValueError, match="exactly one extraction context row"):
        build_dspacedb5_load_context(pd.DataFrame())


def test_build_load_context_requires_extraction_columns() -> None:
    with pytest.raises(ValueError, match="institution_ror"):
        build_dspacedb5_load_context(
            EXTRACT_CONTEXT.drop(columns="institution_ror")
        )


def test_prepare_table_preserves_dataframe() -> None:
    raw_table = pd.DataFrame({"item_id": [1], "in_archive": [True]})
    load_context = build_dspacedb5_load_context(
        EXTRACT_CONTEXT,
        load_datetime="2026-11-29T16:18:24",
    )

    assert prepare_dspacedb5_table_for_load(raw_table, load_context) is raw_table


def test_prepare_table_requires_load_datetime() -> None:
    with pytest.raises(ValueError, match="load_datetime"):
        prepare_dspacedb5_table_for_load(pd.DataFrame(), EXTRACT_CONTEXT)


def test_load_pipeline_reuses_one_namespaced_node_per_table() -> None:
    pipeline = create_pipeline()

    assert len(pipeline.nodes) == len(DSPACE5_TABLES) + 1
    assert pipeline.inputs() == {
        "raw/dspacedb5/extract_context#parquet",
        *(f"raw/dspacedb5/{table}#parquet" for table in DSPACE5_TABLES),
    }
    assert pipeline.outputs() == {
        *(f"ldg/dspacedb5/{table}" for table in DSPACE5_TABLES),
    }

    context_node = next(
        pipeline_node
        for pipeline_node in pipeline.nodes
        if pipeline_node.name == "build_load_context"
    )
    assert context_node.outputs == ["ldg/dspacedb5/extract_context"]

    table_nodes = [
        pipeline_node for pipeline_node in pipeline.nodes if pipeline_node.namespace
    ]
    assert {pipeline_node.name for pipeline_node in table_nodes} == {
        f"{table}.load_table" for table in DSPACE5_TABLES
    }
    assert all(
        "ldg/dspacedb5/extract_context" in pipeline_node.inputs
        for pipeline_node in table_nodes
    )
