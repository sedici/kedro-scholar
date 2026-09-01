import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))

from kedro_cic.pipelines.googlescholar_profile_load import (  # noqa: E402
    create_pipeline,
)


def test_googlescholar_profile_load_pipeline_contains_profile_nodes():
    pipeline = create_pipeline()
    nodes = {node.name: node for node in pipeline.nodes}

    parse_node = nodes["parse_googlescholar_profile"]
    assert parse_node.inputs == ["raw/googlescholar/profile/html"]
    assert parse_node.outputs == [
        "intermediate/googlescholar/profile",
        "intermediate/googlescholar/profile_publication",
        "intermediate/googlescholar/profile_coauthor",
        "intermediate/googlescholar/profile_citation_year",
    ]

    assert nodes["load_googlescholar_profile"].outputs == [
        "ldg/googlescholar/profile"
    ]
    assert nodes["load_googlescholar_profile_publication"].outputs == [
        "ldg/googlescholar/profile_publication"
    ]
    assert nodes["load_googlescholar_profile_coauthor"].outputs == [
        "ldg/googlescholar/profile_coauthor"
    ]
    assert nodes["load_googlescholar_profile_citation_year"].outputs == [
        "ldg/googlescholar/profile_citation_year"
    ]
    assert all("googlescholar_profile_load" in node.tags for node in pipeline.nodes)
