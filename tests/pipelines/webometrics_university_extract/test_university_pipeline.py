from kedro_cic.pipelines.webometrics_university_extract import create_pipeline


def test_pipeline_reads_dm_and_preserves_html_and_history():
    pipeline = create_pipeline()

    assert pipeline.nodes[0].name == "webometrics_university_extract_candidates"
    assert "ldg/webometrics/university_latinamerica_ranking" in pipeline.inputs()
    assert "raw/webometrics/university/html" in pipeline.outputs()
    assert "raw/webometrics/university/ranking_history" in pipeline.outputs()
    assert all("webometrics_university_extract" in node.tags for node in pipeline.nodes)
