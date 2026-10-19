"""Nodes for extracting paginated Webometrics rankings."""

# The public node signature mirrors Kedro parameter inputs explicitly.
# ruff: noqa: PLR0913

import logging
import re
import time
from urllib.parse import unquote, urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

LOGGER = logging.getLogger(__name__)


def _normalize_text(value: str) -> str:
    """Normaliza espacios conservando el texto publicado por Webometrics."""
    return " ".join(value.split())


def _parse_rank(value: str) -> int | None:
    """Convierte una posición publicada o devuelve nulo para `NA`."""
    normalized = _normalize_text(value).replace(",", "")
    return int(normalized) if normalized.isdigit() else None


def _parse_edition(soup: BeautifulSoup) -> tuple[int, str]:
    """Obtiene año y edición desde el bloque `Current Edition`."""
    for block in soup.select(".ris-block"):
        label = block.select_one(".ris-label")
        value = block.select_one(".ris-value")
        if label and value and _normalize_text(label.get_text()) == "Current Edition":
            match = re.fullmatch(
                r"([A-Za-z]+) (\d{4})", _normalize_text(value.get_text())
            )
            if match:
                return int(match.group(2)), match.group(1).lower()
    raise ValueError("No se pudo identificar la edición de Webometrics.")


def _expected_page_count(soup: BeautifulSoup) -> int:
    """Obtiene el total de páginas informado por la paginación."""
    page_numbers = [1]
    for link in soup.select("ul.pagination a.page-link[href]"):
        match = re.search(r"[?&]page=(\d+)", link["href"])
        if match:
            page_numbers.append(int(match.group(1)))
    return max(page_numbers)


def parse_webometrics_ranking_page(
    html: str,
    source_url: str,
    ranking_path: str,
    page_number: int,
    extract_datetime: pd.Timestamp,
) -> tuple[pd.DataFrame, int]:
    """Convierte una página regional en instituciones y métricas."""
    soup = BeautifulSoup(html, "html.parser")
    ranking_year, ranking_edition = _parse_edition(soup)
    table = soup.find("table", class_="custom-bs-table")
    if table is None:
        raise ValueError("No se encontró la tabla de ranking de Webometrics.")

    records = []
    for row in table.select("tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) != 7:  # noqa: PLR2004
            continue
        university_link = cells[2].find("a", href=True)
        country = cells[3].select_one("span.fi")
        if university_link is None or country is None:
            continue
        university_url = urljoin(source_url, university_link["href"])
        country_code = next(
            (
                item.removeprefix("fi-")
                for item in country.get("class", [])
                if item.startswith("fi-")
            ),
            None,
        )
        records.append(
            {
                "university_name": _normalize_text(university_link.get_text()),
                "university_url": university_url,
                "university_slug": unquote(
                    urlparse(university_url).path.strip("/")
                ),
                "country_code": country_code,
                "regional_rank": _parse_rank(cells[0].get_text()),
                "world_rank": _parse_rank(cells[1].get_text()),
                "impact_rank": _parse_rank(cells[4].get_text()),
                "openness_rank": _parse_rank(cells[5].get_text()),
                "excellence_rank": _parse_rank(cells[6].get_text()),
                "ranking_path": ranking_path,
                "ranking_year": ranking_year,
                "ranking_edition": ranking_edition,
                "page_number": page_number,
                "source_url": source_url,
                "extract_datetime": extract_datetime,
            }
        )
    if not records:
        raise ValueError("La página no contiene instituciones reconocibles.")
    return pd.DataFrame.from_records(records), _expected_page_count(soup)


def _resolve_outputs(
    env: str,
    partition_key: str,
    html_pages: dict,
    universities: pd.DataFrame,
):
    """Separa las salidas de desarrollo de las particiones productivas."""
    if env == "dev":
        return {}, html_pages, {}, {partition_key: universities}
    return html_pages, {}, {partition_key: universities}, universities.head(1000)


def webometrics_ranking_extract(
    ranking_path: str,
    env: str = "dev",
    max_pages: int | None = None,
    page_delay_seconds: float = 1,
    timeout_seconds: int = 30,
    base_url: str = "https://www.webometrics.org",
):
    """Descarga y valida un ranking paginado de Webometrics."""
    if not re.fullmatch(r"[a-z0-9-]+", ranking_path):
        raise ValueError("ranking_path debe ser un segmento de URL simple.")
    if max_pages is None and env == "dev":
        max_pages = 1
    if max_pages is not None and int(max_pages) < 1:
        raise ValueError("max_pages debe ser nulo o un entero positivo.")

    session = requests.Session()
    session.headers.update(
        {"User-Agent": "kedro-scholar/1.0 (institutional research)"}
    )
    extract_datetime = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)
    frames, html_pages = [], {}
    page_number, expected_pages = 1, None
    while expected_pages is None or page_number <= expected_pages:
        source_url = f"{base_url.rstrip('/')}/{ranking_path}"
        response = session.get(
            source_url,
            params={"page": page_number},
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        frame, page_expected_pages = parse_webometrics_ranking_page(
            response.text,
            response.url,
            ranking_path,
            page_number,
            extract_datetime,
        )
        if expected_pages is None:
            expected_pages = page_expected_pages
        edition_key = (
            f"{frame['ranking_year'].iloc[0]}-{frame['ranking_edition'].iloc[0]}"
        )
        html_pages[f"{edition_key}/{ranking_path}/page-{page_number:03d}"] = (
            response.text
        )
        frames.append(frame)
        if max_pages is not None and page_number >= int(max_pages):
            break
        page_number += 1
        if page_number <= expected_pages:
            time.sleep(float(page_delay_seconds))

    universities = pd.concat(frames, ignore_index=True)
    retrieved_pages = universities["page_number"].nunique()
    ranks = universities["regional_rank"].dropna().astype(int)
    expected_universities = (
        int(ranks.max()) if retrieved_pages == expected_pages else None
    )
    ranks_are_complete = expected_universities is not None and sorted(
        ranks.tolist()
    ) == list(range(1, expected_universities + 1))
    is_complete = retrieved_pages == expected_pages and ranks_are_complete
    universities["expected_page_count"] = expected_pages
    universities["retrieved_page_count"] = retrieved_pages
    universities["expected_university_count"] = expected_universities
    universities["retrieved_university_count"] = len(universities)
    universities["is_complete_extraction"] = is_complete
    if env == "prod" and max_pages is None and not is_complete:
        raise RuntimeError("La extracción productiva de Webometrics quedó incompleta.")
    partition_key = f"{edition_key}/{ranking_path}"
    LOGGER.info(
        "Webometrics | ranking=%s | páginas=%s/%s | instituciones=%s | completa=%s",
        ranking_path,
        retrieved_pages,
        expected_pages,
        len(universities),
        is_complete,
    )
    return _resolve_outputs(env, partition_key, html_pages, universities)
