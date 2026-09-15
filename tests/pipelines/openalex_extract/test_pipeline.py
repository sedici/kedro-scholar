from kedro_cic.pipelines.openalex_extract import create_pipeline


def test_openalex_extract_uses_isolated_annual_outputs():
    pipeline = create_pipeline()
    node = pipeline.nodes[0]

    assert node.name == "openalex_extract_work"
    assert "raw/openalex/work/yearly" in node.outputs
    assert "raw/openalex/work/yearly_dev" in node.outputs
    assert "openalex_extract" in node.tags
