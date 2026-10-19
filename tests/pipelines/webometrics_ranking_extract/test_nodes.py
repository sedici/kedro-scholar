from unittest.mock import Mock, patch

import pandas as pd
import pytest
from kedro_cic.pipelines.webometrics_ranking_extract.nodes import (
    parse_webometrics_ranking_page,
    webometrics_ranking_extract,
)

EXPECTED_PAGE_COUNT = 2
RANKING_YEAR = 2026


def _ranking_html(rows: list[tuple], last_page: int = EXPECTED_PAGE_COUNT) -> str:
    table_rows = "".join(
        f"""<tr><td>{regional}</td><td>{world}</td>
        <td><a href="/{slug}"> {name} </a></td>
        <td><span class="fi fi-{country}"></span></td>
        <td>{impact}</td><td>{openness}</td><td>{excellence}</td></tr>"""
        for regional, world, slug, name, country, impact, openness, excellence in rows
    )
    return f"""<html><body><div class="ris-block">
    <div class="ris-label">Current Edition</div>
    <div class="ris-value">July 2026</div></div>
    <table class="custom-bs-table"><tbody>{table_rows}</tbody></table>
    <ul class="pagination"><li><a class="page-link"
    href="/latin-america?page={last_page}">{last_page}</a></li></ul>
    </body></html>"""


def _response(html: str, page: int) -> Mock:
    response = Mock()
    response.text = html
    response.url = f"https://www.webometrics.org/latin-america?page={page}"
    response.raise_for_status.return_value = None
    return response


def test_parse_ranking_page_preserves_metrics_url_and_edition():
    html = _ranking_html(
        [(1, 478, "universidad-nacional-de-la-plata", "Universidad Nacional de La Plata", "ar", 320, 1199, "NA")]
    )
    result, expected_pages = parse_webometrics_ranking_page(
        html,
        "https://www.webometrics.org/latin-america?page=1",
        "latin-america",
        1,
        pd.Timestamp("2026-09-15"),
    )
    assert expected_pages == EXPECTED_PAGE_COUNT
    assert result.loc[0, "university_slug"] == "universidad-nacional-de-la-plata"
    assert result.loc[0, "university_url"].endswith("/universidad-nacional-de-la-plata")
    assert result.loc[0, "country_code"] == "ar"
    assert result.loc[0, "ranking_year"] == RANKING_YEAR
    assert result.loc[0, "ranking_edition"] == "july"
    assert pd.isna(result.loc[0, "excellence_rank"])


def test_last_page_does_not_redefine_total_page_count():
    html = _ranking_html(
        [(2, 127, "unam", "UNAM", "mx", 64, 535, 233)],
        last_page=1,
    )
    _, visible_page_count = parse_webometrics_ranking_page(
        html,
        "https://www.webometrics.org/latin-america?page=2",
        "latin-america",
        EXPECTED_PAGE_COUNT,
        pd.Timestamp("2026-09-15"),
    )

    assert visible_page_count == 1


@patch("kedro_cic.pipelines.webometrics_ranking_extract.nodes.requests.Session")
def test_dev_extraction_is_bounded_and_marked_incomplete(session_class):
    page_one = _ranking_html([(1, 53, "usp", "USP", "br", 79, 227, 46)])
    session_class.return_value.get.return_value = _response(page_one, 1)
    raw_html, raw_html_dev, universities, preview = webometrics_ranking_extract(
        "latin-america", env="dev", max_pages=1, page_delay_seconds=0
    )
    assert raw_html == {} and universities == {}
    assert list(raw_html_dev) == ["2026-july/latin-america/page-001"]
    assert list(preview) == ["2026-july/latin-america"]
    preview_frame = preview["2026-july/latin-america"]
    assert preview_frame["expected_page_count"].eq(2).all()
    assert preview_frame["retrieved_page_count"].eq(1).all()
    assert not preview_frame["is_complete_extraction"].any()


@patch("kedro_cic.pipelines.webometrics_ranking_extract.nodes.requests.Session")
def test_complete_production_extraction_has_consecutive_ranks(session_class):
    page_one = _ranking_html([(1, 53, "usp", "USP", "br", 79, 227, 46)])
    page_two = _ranking_html(
        [(2, 127, "unam", "UNAM", "mx", 64, 535, 233)],
        last_page=1,
    )
    session_class.return_value.get.side_effect = [
        _response(page_one, 1),
        _response(page_two, 2),
    ]
    raw_html, _, universities, preview = webometrics_ranking_extract(
        "latin-america", env="prod", page_delay_seconds=0
    )
    assert len(raw_html) == EXPECTED_PAGE_COUNT
    assert list(universities) == ["2026-july/latin-america"]
    assert universities["2026-july/latin-america"]["regional_rank"].tolist() == [1, 2]
    assert preview["expected_university_count"].eq(EXPECTED_PAGE_COUNT).all()
    assert preview["retrieved_university_count"].eq(EXPECTED_PAGE_COUNT).all()
    assert preview["is_complete_extraction"].all()


@patch("kedro_cic.pipelines.webometrics_ranking_extract.nodes.requests.Session")
def test_production_rejects_a_gap_in_regional_ranks(session_class):
    page_one = _ranking_html([(1, 53, "usp", "USP", "br", 79, 227, 46)])
    page_two = _ranking_html([(3, 216, "ufrj", "UFRJ", "br", 243, 501, 295)])
    session_class.return_value.get.side_effect = [
        _response(page_one, 1),
        _response(page_two, 2),
    ]
    with pytest.raises(RuntimeError, match="incompleta"):
        webometrics_ranking_extract(
            "latin-america", env="prod", page_delay_seconds=0
        )


def test_rejects_non_path_filter():
    with pytest.raises(ValueError, match="ranking_path"):
        webometrics_ranking_extract("https://example.org/latin-america")
