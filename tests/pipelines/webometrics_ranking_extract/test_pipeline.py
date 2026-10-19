from kedro_cic.pipelines.webometrics_ranking_extract import create_pipeline


def test_pipeline_preserves_html_and_parsed_universe():
    pipeline = create_pipeline()
    node = pipeline.nodes[0]

    assert node.name == "webometrics_ranking_extract"
    assert "raw/webometrics/ranking/html" in node.outputs
    assert "raw/webometrics/ranking/university" in node.outputs
    assert "webometrics_ranking_extract" in node.tags
