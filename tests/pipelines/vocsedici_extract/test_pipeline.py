import pandas as pd

from kedro_cic.pipelines.vocsedici_extract import create_pipeline
from kedro_cic.pipelines.vocsedici_extract.nodes import (
    VOCSEDICI_TABLES,
    vocsedici_extract_tables,
)


def test_vocsedici_extract_pipeline_uses_current_raw_datasets():
    pipeline = create_pipeline()
    pipeline_node = pipeline.nodes[0]

    assert pipeline_node.name == "vocsedici_extract_tables"
    assert len(pipeline_node.outputs) == len(VOCSEDICI_TABLES)
    assert all("_legacy" not in output for output in pipeline_node.outputs)
    assert "vocsedici_extract" in pipeline_node.tags


def test_vocsedici_extract_tables_adds_extract_metadata():
    base_df = pd.DataFrame({"nid": [1]})

    outputs = vocsedici_extract_tables(
        VOCSEDICI_TABLES,
        "voc_sedici",
        "dev",
        "",
        None,
        *([base_df] * len(VOCSEDICI_TABLES)),
    )

    extracted_node = outputs[0]

    assert extracted_node.loc[0, "_source_system"] == "voc"
    assert extracted_node.loc[0, "_source_table"] == "node"
    assert extracted_node.loc[0, "_source_label"] == "voc_sedici"
    assert extracted_node.loc[0, "_extract_env"] == "dev"
    assert pd.isna(extracted_node.loc[0, "_filter_param"])
    assert pd.isna(extracted_node.loc[0, "_filter_value"])
    assert pd.notna(extracted_node.loc[0, "_extract_datetime"])
