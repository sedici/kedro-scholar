import pandas as pd
import pytest
from kedro_cic.pipelines.webometrics_ranking_load.nodes import (
    UNIVERSITY_RANKING_COLUMNS,
    webometrics_ranking_load,
)


def _ranking_frame(*, complete: bool = True) -> pd.DataFrame:
    row = {
        "university_name": "Universidad Nacional de La Plata",
        "university_url": "https://www.webometrics.org/universidad-nacional-de-la-plata",
        "university_slug": "universidad-nacional-de-la-plata",
        "country_code": "ar",
        "regional_rank": 14,
        "world_rank": 478,
        "impact_rank": 320,
        "openness_rank": 1199,
        "excellence_rank": 941,
        "ranking_path": "latin-america",
        "ranking_year": 2026,
        "ranking_edition": "july",
        "page_number": 1,
        "source_url": "https://www.webometrics.org/latin-america?page=1",
        "extract_datetime": pd.Timestamp("2026-09-15"),
        "expected_page_count": 38,
        "retrieved_page_count": 38,
        "expected_university_count": 3771,
        "retrieved_university_count": 3771,
        "is_complete_extraction": complete,
    }
    return pd.DataFrame([row], columns=UNIVERSITY_RANKING_COLUMNS)


def test_prepares_complete_ranking_with_load_metadata():
    result = webometrics_ranking_load(
        {"2026-july/latin-america": lambda: _ranking_frame()},
        {},
        "prod",
    )

    assert len(result) == 1
    assert result.loc[0, "source_partition"] == "2026-july/latin-america"
    assert result.loc[0, "_source_system"] == "webometrics"
    assert "_source_table" not in result.columns
    assert pd.notna(result.loc[0, "_load_datetime"])


def test_rejects_incomplete_partition():
    with pytest.raises(ValueError, match="extracción completa"):
        webometrics_ranking_load(
            {"2026-july/latin-america": _ranking_frame(complete=False)},
            {},
            "prod",
        )


def test_rejects_duplicate_grain_across_partitions():
    with pytest.raises(ValueError, match="más de una fila"):
        webometrics_ranking_load(
            {"one": _ranking_frame(), "two": _ranking_frame()},
            {},
            "prod",
        )


def test_dev_load_uses_incomplete_preview_instead_of_production_partitions():
    result = webometrics_ranking_load(
        {"old": _ranking_frame()},
        {"2026-july/latin-america": _ranking_frame(complete=False)},
        "dev",
    )

    assert len(result) == 1
    assert result.loc[0, "source_partition"] == "2026-july/latin-america"
    assert not result.loc[0, "is_complete_extraction"]
