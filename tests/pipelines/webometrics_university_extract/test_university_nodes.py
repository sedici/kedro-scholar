from unittest.mock import Mock, patch

import pandas as pd
import pytest
from kedro_cic.pipelines.webometrics_university_extract.nodes import (
    parse_webometrics_university_history,
    webometrics_university_extract,
    webometrics_university_extract_candidates,
)

HISTORY_ROW_COUNT = 2
DEV_UNIVERSITY_COUNT = 2


def _ranking() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "university_name": f"University {rank}",
                "university_url": f"https://www.webometrics.org/university-{rank}",
                "university_slug": f"university-{rank}",
                "country_code": "ar" if rank == DEV_UNIVERSITY_COUNT else "br",
                "regional_rank": rank,
                "world_rank": rank * 10,
                "impact_rank": rank * 20,
                "openness_rank": rank * 30,
                "excellence_rank": rank * 40,
                "ranking_path": "latin-america",
                "ranking_year": 2026,
                "ranking_edition": "july",
            }
            for rank in [3, 1, 2, 4]
        ]
    )


def _history_html(rank: int) -> str:
    return f"""<html><body><table><thead><tr>
    <th>Year</th><th>Edition</th><th>World Rank</th>
    <th>Continent Rank</th><th>Country Rank</th><th>Impact Rank</th>
    <th>Openness Rank</th><th>Excellence Rank</th></tr></thead><tbody>
    <tr><td>2026</td><td>July</td><td>{rank * 10}</td><td>{rank}</td>
    <td>1</td><td>{rank * 20}</td><td>{rank * 30}</td>
    <td>{rank * 40}</td></tr>
    <tr><td>2026</td><td>January</td><td>{rank * 10 + 2}</td>
    <td>{rank + 1}</td><td>2</td><td>{rank * 20 + 3}</td>
    <td>{rank * 30 + 4}</td><td>{rank * 40 + 5}</td></tr>
    </tbody></table></body></html>"""


def test_selects_top_universities_and_applies_dev_limit():
    result = webometrics_university_extract_candidates(
        _ranking(),
        "latin-america",
        2026,
        "july",
        university_limit=100,
        env="dev",
        dev_university_limit=3,
    )

    assert result["regional_rank"].tolist() == [1, 2, 3]


def test_parses_one_row_per_university_year_and_edition():
    university = _ranking().loc[_ranking()["regional_rank"] == 1].iloc[0]
    result = parse_webometrics_university_history(
        _history_html(1), university, pd.Timestamp("2026-09-16")
    )

    assert len(result) == HISTORY_ROW_COUNT
    assert result[["university_url", "ranking_year", "ranking_edition"]].duplicated().sum() == 0
    assert result.loc[result["ranking_edition"] == "july", "continent_rank"].iloc[0] == 1


@patch("kedro_cic.pipelines.webometrics_university_extract.nodes.requests.Session")
def test_extracts_dev_html_and_history(session_class):
    selected = webometrics_university_extract_candidates(
        _ranking(),
        "latin-america",
        2026,
        "july",
        100,
        "dev",
        DEV_UNIVERSITY_COUNT,
    )
    responses = []
    for rank in [1, 2]:
        response = Mock()
        response.text = _history_html(rank)
        response.raise_for_status.return_value = None
        responses.append(response)
    session_class.return_value.get.side_effect = responses

    html, html_dev, history, history_dev = webometrics_university_extract(
        selected, env="dev", page_delay_seconds=0
    )

    assert html == {} and history == {}
    assert len(html_dev) == DEV_UNIVERSITY_COUNT
    assert history_dev["university_url"].nunique() == DEV_UNIVERSITY_COUNT
    assert history_dev["is_complete_extraction"].all()


@patch("kedro_cic.pipelines.webometrics_university_extract.nodes.requests.Session")
def test_rejects_current_ranking_mismatch(session_class):
    selected = webometrics_university_extract_candidates(
        _ranking(), "latin-america", 2026, "july", 100, "dev", 1
    )
    response = Mock()
    response.text = _history_html(2)
    response.raise_for_status.return_value = None
    session_class.return_value.get.return_value = response

    with pytest.raises(ValueError, match="no coincide"):
        webometrics_university_extract(
            selected, env="dev", page_delay_seconds=0
        )
