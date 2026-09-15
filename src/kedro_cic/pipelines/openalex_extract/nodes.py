"""Nodes for extracting bounded, reproducible batches from OpenAlex."""

# The public node signatures mirror Kedro parameter inputs explicitly.
# ruff: noqa: PLR0913

import json
import logging
import time
from collections.abc import Callable

import pandas as pd
import requests

OPENALEX_MAX_PER_PAGE = 100
LOGGER = logging.getLogger(__name__)


def _format_filter_value(value):
    """Convierte valores Python al formato esperado por los filtros de OpenAlex."""
    if isinstance(value, bool):
        return str(value).lower()
    return value


def build_openalex_filter(
    filter_field: str,
    filter_value: str,
    publication_year: int,
    extra_filters: dict | None = None,
) -> tuple[str, dict]:
    """Construye el filtro de OpenAlex para un único año de publicación."""
    # Conserva los filtros realmente aplicados para poder reproducir el lote.
    filters = {filter_field: filter_value}
    filters.update(
        {
            key: value
            for key, value in (extra_filters or {}).items()
            if value is not None and value != ""
        }
    )
    filters.update(
        {
            "from_publication_date": f"{publication_year}-01-01",
            "to_publication_date": f"{publication_year}-12-31",
        }
    )
    filter_string = ",".join(
        f"{key}:{_format_filter_value(value)}" for key, value in filters.items()
    )
    return filter_string, filters


def _add_extraction_metadata(
    frame: pd.DataFrame,
    *,
    entity: str,
    filter_field: str,
    filter_value: str,
    institution_ror: str,
    effective_filters: dict,
    request_options: dict,
) -> pd.DataFrame:
    """Agrega la procedencia técnica necesaria para reproducir la extracción."""
    extract_datetime = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)
    result = frame.copy()
    result["source_system"] = "openalex"
    result["entity_type"] = entity.removesuffix("s")
    result["extract_datetime"] = extract_datetime
    result["institution_ror"] = institution_ror or pd.NA
    # Registra como JSON la consulta que originó cada fila.
    result["extract_filters"] = json.dumps(
        effective_filters,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    result["request_options"] = json.dumps(
        request_options,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    result["extract_filter_label"] = f"{filter_field}:{filter_value}"
    result["endpoint"] = entity
    result["api_path"] = f"/{entity}"

    # Alias requeridos por los modelos actuales de landing y Data Vault.
    result["_filter_param"] = filter_field
    result["_filter_value"] = filter_value
    result["_extract_datetime"] = extract_datetime
    return result


def _update_expected_result_count(payload: dict, current_count: int | None) -> int | None:
    """Lee meta.count y exige que permanezca estable durante la paginación."""
    page_count = payload.get("meta", {}).get("count")
    if page_count is None:
        return current_count

    page_count = int(page_count)
    if current_count is None:
        LOGGER.info("OpenAlex | universo | registros esperados=%s", page_count)
        return page_count
    if page_count != current_count:
        raise RuntimeError("OpenAlex modificó meta.count durante la paginación.")
    return current_count


def _add_completeness_metadata(
    result: pd.DataFrame,
    expected_result_count: int | None,
) -> tuple[pd.DataFrame, int, bool]:
    """Registra si las filas recuperadas completan el universo informado por la API."""
    retrieved_result_count = len(result)
    is_complete_extraction = (
        expected_result_count is not None
        and retrieved_result_count == expected_result_count
    )
    result["expected_result_count"] = expected_result_count
    result["retrieved_result_count"] = retrieved_result_count
    result["is_complete_extraction"] = is_complete_extraction
    return result, retrieved_result_count, is_complete_extraction


def _resolve_output(
    env: str,
    publication_year: int,
    result: pd.DataFrame,
) -> tuple[dict[str, pd.DataFrame], str, str]:
    """Resuelve el destino de la muestra dev o de la partición productiva anual."""
    if env == "dev":
        return {}, "raw/openalex/work/yearly_dev", "-"
    partition_name = str(publication_year)
    return (
        {partition_name: result},
        "raw/openalex/work/yearly",
        partition_name,
    )


def extract_openalex_publication_year(
    filter_value: str,
    filter_field: str,
    publication_year: int,
    entity: str = "works",
    env: str = "dev",
    institution_ror: str = "",
    query_options: dict | None = None,
    cleaner: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Extrae un año y limita la paginación cuando se ejecuta en desarrollo."""
    publication_year = int(publication_year)
    query_options = query_options or {}
    per_page = int(query_options.get("per_page", 100))
    if not 1 <= per_page <= OPENALEX_MAX_PER_PAGE:
        raise ValueError("OpenAlex per_page must be between 1 and 100.")

    max_pages = query_options.get("max_pages")
    if max_pages is None and env == "dev":
        max_pages = 1
    if max_pages is not None:
        max_pages = int(max_pages)
        if max_pages < 1:
            raise ValueError("max_pages must be null or a positive integer.")

    filter_string, effective_filters = build_openalex_filter(
        filter_field,
        filter_value,
        publication_year,
        query_options.get("extra_filters"),
    )
    timeout = query_options.get("timeout", (5, 30))
    page_delay_seconds = float(query_options.get("page_delay_seconds", 1))
    request_options = {
        "per_page": per_page,
        "max_pages": max_pages,
        "timeout": timeout,
        "page_delay_seconds": page_delay_seconds,
    }
    LOGGER.info(
        "OpenAlex | inicio | año=%s | modo=%s | filtro=%s",
        publication_year,
        env,
        filter_string,
    )
    cursor, page_number = "*", 0
    frames, expected_result_count = [], None
    session = requests.Session()
    base_url = f"https://api.openalex.org/{entity}"

    while cursor:
        params = {
            "filter": filter_string,
            "cursor": cursor,
            "per-page": per_page,
        }
        response = session.get(base_url, params=params, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        expected_result_count = _update_expected_result_count(
            payload,
            expected_result_count,
        )
        page = payload.get("results", [])
        if not page:
            break

        frame = pd.DataFrame.from_records(page)
        if cleaner:
            frame = cleaner(frame)
        frames.append(
            _add_extraction_metadata(
                frame,
                entity=entity,
                filter_field=filter_field,
                filter_value=filter_value,
                institution_ror=institution_ror,
                effective_filters=effective_filters,
                request_options=request_options,
            )
        )

        page_number += 1
        if max_pages is not None and page_number >= max_pages:
            break
        cursor = payload.get("meta", {}).get("next_cursor")
        if cursor:
            time.sleep(page_delay_seconds)

    result = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if result.empty:
        result = _add_extraction_metadata(
            result,
            entity=entity,
            filter_field=filter_field,
            filter_value=filter_value,
            institution_ror=institution_ror,
            effective_filters=effective_filters,
            request_options=request_options,
        )

    result, retrieved_result_count, is_complete_extraction = (
        _add_completeness_metadata(result, expected_result_count)
    )

    if env == "prod" and max_pages is None and not is_complete_extraction:
        raise RuntimeError(
            "La extracción completa no coincide con meta.count de OpenAlex: "
            f"esperados={expected_result_count}, recuperados={retrieved_result_count}."
        )

    yearly_partition, output_dataset, partition_label = _resolve_output(
        env,
        publication_year,
        result,
    )
    LOGGER.info(
        "OpenAlex | fin | esperados=%s | recuperados=%s | completa=%s "
        "| páginas=%s | dataset=%s | partición=%s",
        expected_result_count,
        retrieved_result_count,
        is_complete_extraction,
        page_number,
        output_dataset,
        partition_label,
    )
    return yearly_partition, result.head(1000)
