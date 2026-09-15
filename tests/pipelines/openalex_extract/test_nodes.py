import json
from unittest.mock import Mock, patch

import pytest
from kedro_cic.pipelines.openalex_extract.nodes import (
    build_openalex_filter,
    extract_openalex_publication_year,
)


def test_build_openalex_filter_adds_complete_publication_year():
    filter_string, filters = build_openalex_filter(
        "authorships.institutions.ror",
        "https://ror.org/01tjs6929",
        2026,
    )

    assert "from_publication_date:2026-01-01" in filter_string
    assert "to_publication_date:2026-12-31" in filter_string
    assert filters["authorships.institutions.ror"] == "https://ror.org/01tjs6929"


@patch("kedro_cic.pipelines.openalex_extract.nodes.requests.Session")
def test_dev_extraction_does_not_write_yearly_partition(session_class):
    expected_per_page = 10
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "results": [{"id": "https://openalex.org/W1", "publication_year": 2026}],
        "meta": {"count": 25, "next_cursor": "next"},
    }
    session_class.return_value.get.return_value = response

    partitions, preview = extract_openalex_publication_year(
        "https://ror.org/01tjs6929",
        "authorships.institutions.ror",
        2026,
        env="dev",
        institution_ror="https://ror.org/01tjs6929",
        query_options={"per_page": expected_per_page, "max_pages": 1},
    )

    assert partitions == {}
    assert preview["id"].tolist() == ["https://openalex.org/W1"]
    assert session_class.return_value.get.call_count == 1
    assert "per_page" not in preview["extract_filters"].map(json.loads).iloc[0]
    assert preview["request_options"].map(json.loads).iloc[0]["per_page"] == expected_per_page
    assert "extract_date" not in preview.columns
    assert preview["expected_result_count"].eq(25).all()
    assert preview["retrieved_result_count"].eq(1).all()
    assert not preview["is_complete_extraction"].any()


def test_rejects_page_size_above_current_api_limit():
    with pytest.raises(ValueError, match="per_page"):
        extract_openalex_publication_year(
            "https://ror.org/01tjs6929",
            "authorships.institutions.ror",
            2026,
            query_options={"per_page": 200},
        )


@patch("kedro_cic.pipelines.openalex_extract.nodes.requests.Session")
def test_production_partition_identifies_year(session_class):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "results": [{"id": "https://openalex.org/W1", "publication_year": 2025}],
        "meta": {"count": 1, "next_cursor": None},
    }
    session_class.return_value.get.return_value = response

    partitions, preview = extract_openalex_publication_year(
        "I874386039",
        "authorships.institutions.lineage",
        2025,
        env="prod",
        institution_ror="https://ror.org/01tjs6929",
        query_options={"per_page": 10},
    )

    assert list(partitions) == ["2025"]
    assert preview["is_complete_extraction"].all()


@patch("kedro_cic.pipelines.openalex_extract.nodes.requests.Session")
def test_production_marks_complete_extraction_after_multiple_pages(session_class):
    expected_result_count = 2
    expected_page_count = 2
    first_response = Mock()
    first_response.raise_for_status.return_value = None
    first_response.json.return_value = {
        "results": [{"id": "https://openalex.org/W1", "publication_year": 2025}],
        "meta": {"count": expected_result_count, "next_cursor": "next"},
    }
    second_response = Mock()
    second_response.raise_for_status.return_value = None
    second_response.json.return_value = {
        "results": [{"id": "https://openalex.org/W2", "publication_year": 2025}],
        "meta": {"count": expected_result_count, "next_cursor": None},
    }
    session_class.return_value.get.side_effect = [first_response, second_response]

    partitions, preview = extract_openalex_publication_year(
        "I874386039",
        "authorships.institutions.lineage",
        2025,
        env="prod",
        institution_ror="https://ror.org/01tjs6929",
        query_options={"per_page": 1, "page_delay_seconds": 0},
    )

    assert session_class.return_value.get.call_count == expected_page_count
    assert partitions["2025"]["id"].tolist() == [
        "https://openalex.org/W1",
        "https://openalex.org/W2",
    ]
    assert preview["retrieved_result_count"].eq(expected_result_count).all()
    assert preview["is_complete_extraction"].all()


@patch("kedro_cic.pipelines.openalex_extract.nodes.requests.Session")
def test_production_rejects_incomplete_unbounded_extraction(session_class):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "results": [{"id": "https://openalex.org/W1", "publication_year": 2025}],
        "meta": {"count": 2, "next_cursor": None},
    }
    session_class.return_value.get.return_value = response

    with pytest.raises(RuntimeError, match="meta.count"):
        extract_openalex_publication_year(
            "I874386039",
            "authorships.institutions.lineage",
            2025,
            env="prod",
            institution_ror="https://ror.org/01tjs6929",
            query_options={"per_page": 10},
        )
