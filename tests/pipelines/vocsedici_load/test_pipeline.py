import pandas as pd

from kedro_cic.pipelines.vocsedici_load import create_pipeline
from kedro_cic.pipelines.vocsedici_load.nodes import vocsedici_load_tables


def test_vocsedici_load_pipeline_uses_current_landing_datasets():
    pipeline = create_pipeline()
    pipeline_node = pipeline.nodes[0]

    assert pipeline_node.name == "vocsedici_load_tables"
    assert len(pipeline_node.inputs) == 26
    assert len(pipeline_node.outputs) == 26
    assert all("_legacy" not in dataset for dataset in pipeline_node.inputs)
    assert all("_legacy" not in dataset for dataset in pipeline_node.outputs)
    assert "vocsedici_load" in pipeline_node.tags


def test_vocsedici_load_tables_preserves_extract_metadata_and_adds_load_datetime():
    base_df = pd.DataFrame(
        {
            "nid": [1],
            "_source_system": ["voc"],
            "_source_table": ["node"],
            "_extract_datetime": ["2026-05-11 12:00:00"],
            "_extract_date": ["2026-05-11"],
            "_source_label": ["voc_sedici"],
            "_extract_env": ["dev"],
            "_filter_param": [pd.NA],
            "_filter_value": [pd.NA],
        }
    )

    outputs = vocsedici_load_tables(*([base_df] * 26))
    loaded_node = outputs[0]

    assert loaded_node.loc[0, "_source_system"] == "voc"
    assert loaded_node.loc[0, "_source_table"] == "node"
    assert pd.notna(loaded_node.loc[0, "_extract_datetime"])
    assert pd.notna(loaded_node.loc[0, "_load_datetime"])
