from kedro_cic.pipelines.openalex_load import create_pipeline

EXPECTED_NODE_COUNT = 16


def test_openalex_load_uses_canonical_raw_and_landing_datasets():
    pipeline = create_pipeline()
    nodes = {node.name: node for node in pipeline.nodes}

    assert len(nodes) == EXPECTED_NODE_COUNT
    assert "raw/openalex/work/yearly_dev" in nodes["openalex_load_stage_work"].inputs
    assert "raw/openalex/work/yearly" not in nodes["openalex_load_stage_work"].inputs
    assert "ldg/openalex/work" in nodes["openalex_load_work"].outputs
    assert "ldg/openalex/author" in nodes["openalex_load_author"].outputs
    assert "ldg/openalex/institution" in nodes["openalex_load_institution"].outputs
    assert "ldg/openalex/source" in nodes["openalex_load_source"].outputs
    assert all("openalex_load" in node.tags for node in pipeline.nodes)
