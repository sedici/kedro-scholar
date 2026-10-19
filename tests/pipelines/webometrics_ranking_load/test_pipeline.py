from kedro_cic.pipelines.webometrics_ranking_load import create_pipeline


def test_pipeline_can_select_the_development_ranking():
    pipeline = create_pipeline()
    node = pipeline.nodes[0]

    assert node.name == "webometrics_ranking_load"
    assert "raw/webometrics/ranking/university" in node.inputs
    assert "raw/webometrics/ranking/university_dev" in node.inputs
    assert "params:webometrics_ranking_extract_options.env" in node.inputs
    assert "webometrics_ranking_load" in node.tags
