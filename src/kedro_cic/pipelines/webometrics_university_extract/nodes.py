"""Nodes for extracting Webometrics university pages."""

# The public node signatures mirror Kedro parameter inputs explicitly.
# ruff: noqa: PLR0913

from __future__ import annotations

import logging
import time

import pandas as pd
import requests
from bs4 import BeautifulSoup

LOGGER = logging.getLogger(__name__)

HISTORY_HEADERS = [
    "year",
    "edition",
    "world rank",
    "continent rank",
    "country rank",
    "impact rank",
    "openness rank",
    "excellence rank",
]


def _normalize_text(value: str) -> str:
    return " ".join(value.split())


def _parse_rank(value: str) -> int | None:
    normalized = _normalize_text(value).replace(",", "")
    return int(normalized) if normalized.isdigit() else None


def webometrics_university_extract_candidates(
    ranking: pd.DataFrame,
    ranking_path: str,
    ranking_year: int,
    ranking_edition: str,
    university_limit: int,
    env: str = "dev",
    dev_university_limit: int = 3,
) -> pd.DataFrame:
    """Selecciona las primeras universidades de una edición validada."""
    required = {
        "university_name",
        "university_url",
        "university_slug",
        "regional_rank",
        "ranking_path",
        "ranking_year",
        "ranking_edition",
    }
    missing = sorted(required.difference(ranking.columns))
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {', '.join(missing)}")
    if university_limit < 1 or dev_university_limit < 1:
        raise ValueError("Los límites de universidades deben ser positivos.")

    selected = ranking.loc[
        (ranking["ranking_path"] == ranking_path)
        & (ranking["ranking_year"] == int(ranking_year))
        & (ranking["ranking_edition"].str.lower() == ranking_edition.lower())
    ].copy()
    if selected.empty:
        raise ValueError("La edición solicitada no existe en landing de Webometrics.")
    if selected["university_url"].duplicated().any():
        raise ValueError("La edición contiene URLs de universidades duplicadas.")

    effective_limit = dev_university_limit if env == "dev" else university_limit
    return (
        selected.sort_values(["regional_rank", "university_url"])
        .head(effective_limit)
        .reset_index(drop=True)
    )


def parse_webometrics_university_history(
    html: str,
    university: pd.Series,
    extract_datetime: pd.Timestamp,
) -> pd.DataFrame:
    """Convierte la tabla histórica de una ficha en observaciones tipadas."""
    soup = BeautifulSoup(html, "html.parser")
    history_table = None
    for table in soup.find_all("table"):
        headers = [
            _normalize_text(header.get_text()).lower()
            for header in table.select("thead th")
        ]
        if headers == HISTORY_HEADERS:
            history_table = table
            break
    if history_table is None:
        raise ValueError("No se encontró la tabla histórica de la universidad.")

    records = []
    for row in history_table.select("tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) != len(HISTORY_HEADERS):
            continue
        year_text = _normalize_text(cells[0].get_text())
        if not year_text.isdigit():
            continue
        records.append(
            {
                "university_name": university["university_name"],
                "university_url": university["university_url"],
                "university_slug": university["university_slug"],
                "country_code": university.get("country_code"),
                "ranking_year": int(year_text),
                "ranking_edition": _normalize_text(cells[1].get_text()).lower(),
                "world_rank": _parse_rank(cells[2].get_text()),
                "continent_rank": _parse_rank(cells[3].get_text()),
                "country_rank": _parse_rank(cells[4].get_text()),
                "impact_rank": _parse_rank(cells[5].get_text()),
                "openness_rank": _parse_rank(cells[6].get_text()),
                "excellence_rank": _parse_rank(cells[7].get_text()),
                "source_url": university["university_url"],
                "extract_datetime": extract_datetime,
            }
        )
    if not records:
        raise ValueError("La ficha no contiene observaciones históricas reconocibles.")

    result = pd.DataFrame.from_records(records)
    if result.duplicated(["university_url", "ranking_year", "ranking_edition"]).any():
        raise ValueError("La ficha contiene más de una fila para la misma edición.")
    return result


def _ranks_match(left, right) -> bool:
    return (pd.isna(left) and pd.isna(right)) or left == right


def _validate_current_ranking(university: pd.Series, history: pd.DataFrame) -> None:
    current = history.loc[
        (history["ranking_year"] == int(university["ranking_year"]))
        & (
            history["ranking_edition"].str.lower()
            == str(university["ranking_edition"]).lower()
        )
    ]
    if len(current) != 1:
        raise ValueError("La ficha no contiene exactamente una edición actual.")
    current_row = current.iloc[0]
    comparisons = {
        "world_rank": "world_rank",
        "regional_rank": "continent_rank",
        "impact_rank": "impact_rank",
        "openness_rank": "openness_rank",
        "excellence_rank": "excellence_rank",
    }
    mismatches = [
        ranking_column
        for ranking_column, history_column in comparisons.items()
        if not _ranks_match(university.get(ranking_column), current_row[history_column])
    ]
    if mismatches:
        raise ValueError(
            "La edición actual de la ficha no coincide con el ranking en: "
            + ", ".join(mismatches)
        )


def _resolve_outputs(
    env: str,
    html_pages: dict[str, str],
    history_partitions: dict[str, pd.DataFrame],
    history: pd.DataFrame,
):
    if env == "dev":
        return {}, html_pages, {}, history
    return html_pages, {}, history_partitions, history.head(1000)


def webometrics_university_extract(
    universities: pd.DataFrame,
    env: str = "dev",
    page_delay_seconds: float = 1,
    timeout_seconds: int = 30,
):
    """Descarga fichas, valida la edición actual y conserva su histórico."""
    if universities.empty:
        raise ValueError("No hay universidades seleccionadas para extraer.")

    session = requests.Session()
    session.headers.update(
        {"User-Agent": "kedro-scholar/1.0 (institutional research)"}
    )
    extract_datetime = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)
    html_pages, history_partitions, frames = {}, {}, []
    for position, (_, university) in enumerate(universities.iterrows(), start=1):
        response = session.get(university["university_url"], timeout=timeout_seconds)
        response.raise_for_status()
        history = parse_webometrics_university_history(
            response.text,
            university,
            extract_datetime,
        )
        _validate_current_ranking(university, history)
        snapshot = f"{university['ranking_year']}-{university['ranking_edition']}"
        partition_key = f"{snapshot}/{university['university_slug']}"
        html_pages[partition_key] = response.text
        history_partitions[partition_key] = history
        frames.append(history)
        if position < len(universities):
            time.sleep(float(page_delay_seconds))

    result = pd.concat(frames, ignore_index=True)
    result["selected_university_count"] = len(universities)
    result["retrieved_university_count"] = result["university_url"].nunique()
    result["is_complete_extraction"] = (
        result["retrieved_university_count"] == result["selected_university_count"]
    )
    for key, frame in history_partitions.items():
        history_partitions[key] = frame.merge(
            result[
                [
                    "university_url",
                    "selected_university_count",
                    "retrieved_university_count",
                    "is_complete_extraction",
                ]
            ].drop_duplicates(),
            on="university_url",
            how="left",
            validate="many_to_one",
        )
    LOGGER.info(
        "Webometrics | fichas=%s | observaciones históricas=%s | completa=%s",
        len(universities),
        len(result),
        result["is_complete_extraction"].all(),
    )
    return _resolve_outputs(env, html_pages, history_partitions, result)
