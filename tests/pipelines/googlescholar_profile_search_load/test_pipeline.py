import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))

from kedro_cic.pipelines.googlescholar_profile_search_load import create_pipeline


def test_googlescholar_profile_search_pipeline_contains_author_node():
    pipeline = create_pipeline()
    author_node = pipeline.nodes[0]

    assert author_node.name == "load_googlescholar_profile_search_result"
    assert author_node.inputs == ["raw/googlescholar/profile_search_unlp/html"]
    assert author_node.outputs == ["ldg/googlescholar/profile_search_result"]
    assert all(
        "googlescholar_profile_search_load" in node.tags
        for node in pipeline.nodes
    )
