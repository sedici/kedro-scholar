"""Nodes for extracting bounded, reproducible batches from OpenAlex."""

# The public node signatures mirror Kedro parameter inputs explicitly.
# ruff: noqa: PLR0913, PLR0915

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


def openalex_extract_work(
    filter_value: str,
    filter_field: str,
    publication_year: int,
    entity: str = "works",
    env: str = "dev",
    institution_ror: str = "",
    query_options: dict | None = None,
    cleaner: Callable[[pd.DataFrame], pd.DataFrame] | None = None,
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    """Extrae un año y limita la paginación cuando se ejecuta en desarrollo."""
    if env not in {"dev", "prod"}:
        raise ValueError(f"Unsupported OpenAlex environment: {env}")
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
    return yearly_partition, result, result.head(1000)


def _openalex_items(value) -> list:
    """Normaliza listas provenientes de JSON o de columnas Parquet."""
    if value is None or value is pd.NA:
        return []
    if hasattr(value, "tolist") and not isinstance(value, (str, bytes, dict)):
        value = value.tolist()
    if isinstance(value, dict):
        return [value]
    if isinstance(value, (list, tuple, set)):
        return list(value)
    return []


def _openalex_relation_frame(rows: list[dict], id_column: str) -> pd.DataFrame:
    return (
        pd.DataFrame(rows, columns=["work_id", id_column])
        .dropna(subset=[id_column])
        .drop_duplicates()
        .reset_index(drop=True)
    )


def openalex_extract_author_ids(df_work: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for work in df_work[["id", "authorships"]].to_dict("records"):
        for authorship in _openalex_items(work["authorships"]):
            author = authorship.get("author") or {}
            rows.append({"work_id": work["id"], "author_id": author.get("id")})
    return _openalex_relation_frame(rows, "author_id")


def openalex_extract_institution_ids(df_work: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for work in df_work[["id", "authorships"]].to_dict("records"):
        for authorship in _openalex_items(work["authorships"]):
            for institution in _openalex_items(authorship.get("institutions")):
                rows.append(
                    {"work_id": work["id"], "institution_id": institution.get("id")}
                )
    return _openalex_relation_frame(rows, "institution_id")


def openalex_extract_source_ids(df_work: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for work in df_work[["id", "locations"]].to_dict("records"):
        for location in _openalex_items(work["locations"]):
            source = location.get("source") or {}
            rows.append({"work_id": work["id"], "source_id": source.get("id")})
    return _openalex_relation_frame(rows, "source_id")


def openalex_extract_funder_ids(df_work: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for work in df_work[["id", "funders", "awards"]].to_dict("records"):
        funder_ids = {
            funder.get("id")
            for funder in _openalex_items(work["funders"])
            if isinstance(funder, dict)
        }
        funder_ids.update(
            award.get("funder_id")
            for award in _openalex_items(work["awards"])
            if isinstance(award, dict)
        )
        rows.extend(
            {"work_id": work["id"], "funder_id": funder_id}
            for funder_id in funder_ids
        )
    return _openalex_relation_frame(rows, "funder_id")


def _openalex_short_id(openalex_id: str) -> str:
    return str(openalex_id).rstrip("/").rsplit("/", 1)[-1]


def _openalex_serialize_nested_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Serializa valores JSON anidados para producir columnas Parquet estables."""
    result = frame.copy()
    for column in result.columns:
        has_nested_values = result[column].map(
            lambda value: isinstance(value, (dict, list))
        ).any()
        if has_nested_values:
            result[column] = result[column].map(
                lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True)
                if isinstance(value, (dict, list))
                else value
            )
    return result


def _openalex_extract_entities_by_ids(
    entity: str,
    ids,
    *,
    env: str,
    institution_ror: str,
    publication_year: int,
    dev_entity_limit: int = 5,
    entity_limit: int | None = None,
    timeout=(5, 30),
    request_delay_seconds: float = 0.1,
) -> tuple[dict[str, pd.DataFrame], pd.DataFrame, pd.DataFrame]:
    """Hidrata entidades relacionadas y conserva la misma partición anual."""
    if env not in {"dev", "prod"}:
        raise ValueError(f"Unsupported OpenAlex environment: {env}")
    if isinstance(timeout, list):
        timeout = tuple(timeout)
    unique_ids = pd.Series(ids, dtype="string").dropna().drop_duplicates()
    limit = dev_entity_limit if env == "dev" else entity_limit
    selected_ids = unique_ids.head(limit).tolist() if limit is not None else unique_ids.tolist()
    records, errors = [], []
    session = requests.Session()
    extract_datetime = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)

    for openalex_id in selected_ids:
        url = f"https://api.openalex.org/{entity}/{_openalex_short_id(openalex_id)}"
        try:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            records.append(response.json())
        except requests.RequestException as error:
            errors.append(
                {"entity": entity, "openalex_id": openalex_id, "error": str(error)}
            )
        if request_delay_seconds:
            time.sleep(request_delay_seconds)

    result = _openalex_serialize_nested_columns(pd.DataFrame.from_records(records))
    result["source_system"] = "openalex"
    result["entity_type"] = entity.removesuffix("s")
    result["extract_datetime"] = extract_datetime
    result["institution_ror"] = institution_ror
    result["source_work_year"] = int(publication_year)
    result["requested_entity_count"] = len(selected_ids)
    result["available_entity_count"] = len(unique_ids)
    partitions = {} if env == "dev" else {str(publication_year): result}
    return partitions, result.head(1000), pd.DataFrame(
        errors, columns=["entity", "openalex_id", "error"]
    )


def openalex_extract_authors(
    df_ids: pd.DataFrame,
    env: str,
    institution_ror: str,
    publication_year: int,
    dev_entity_limit: int,
    entity_limit: int | None,
    timeout,
    request_delay_seconds: float,
):
    return _openalex_extract_entities_by_ids(
        "authors",
        df_ids["author_id"],
        env=env,
        institution_ror=institution_ror,
        publication_year=publication_year,
        dev_entity_limit=dev_entity_limit,
        entity_limit=entity_limit,
        timeout=timeout,
        request_delay_seconds=request_delay_seconds,
    )


def openalex_extract_institutions(
    df_ids: pd.DataFrame,
    env: str,
    institution_ror: str,
    publication_year: int,
    dev_entity_limit: int,
    entity_limit: int | None,
    timeout,
    request_delay_seconds: float,
):
    return _openalex_extract_entities_by_ids(
        "institutions",
        df_ids["institution_id"],
        env=env,
        institution_ror=institution_ror,
        publication_year=publication_year,
        dev_entity_limit=dev_entity_limit,
        entity_limit=entity_limit,
        timeout=timeout,
        request_delay_seconds=request_delay_seconds,
    )


def openalex_extract_sources(
    df_ids: pd.DataFrame,
    env: str,
    institution_ror: str,
    publication_year: int,
    dev_entity_limit: int,
    entity_limit: int | None,
    timeout,
    request_delay_seconds: float,
):
    return _openalex_extract_entities_by_ids(
        "sources",
        df_ids["source_id"],
        env=env,
        institution_ror=institution_ror,
        publication_year=publication_year,
        dev_entity_limit=dev_entity_limit,
        entity_limit=entity_limit,
        timeout=timeout,
        request_delay_seconds=request_delay_seconds,
    )
