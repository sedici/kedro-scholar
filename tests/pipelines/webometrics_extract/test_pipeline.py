from kedro_cic.pipelines.webometrics_extract import create_pipeline


def test_pipeline_preserves_html_and_parsed_universe():
    pipeline = create_pipeline()
    node = pipeline.nodes[0]

    assert node.name == "webometrics_extract_ranking"
    assert "raw/webometrics/ranking/html" in node.outputs
    assert "raw/webometrics/ranking/institution" in node.outputs
    assert "webometrics_extract" in node.tags
