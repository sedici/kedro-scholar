from kedro_cic.pipelines.openalex_extract import create_pipeline

EXPECTED_NODE_COUNT = 8


def test_openalex_extract_uses_isolated_annual_outputs():
    pipeline = create_pipeline()
    nodes = {node.name: node for node in pipeline.nodes}
    work_node = nodes["openalex_extract_work"]

    assert len(nodes) == EXPECTED_NODE_COUNT
    assert "raw/openalex/work/yearly" in work_node.outputs
    assert "memory/openalex/extracted_work" in work_node.outputs
    assert "raw/openalex/work/yearly_dev" in work_node.outputs
    assert "openalex_extract" in work_node.tags
    assert {
        "openalex_extract_author_ids",
        "openalex_extract_institution_ids",
        "openalex_extract_source_ids",
        "openalex_extract_funder_ids",
        "openalex_extract_authors",
        "openalex_extract_institutions",
        "openalex_extract_sources",
    }.issubset(nodes)
