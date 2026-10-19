"""Nodes for loading Webometrics rankings."""

from __future__ import annotations

from collections.abc import Callable, Mapping

import pandas as pd

UNIVERSITY_RANKING_COLUMNS = [
    "university_name",
    "university_url",
    "university_slug",
    "country_code",
    "regional_rank",
    "world_rank",
    "impact_rank",
    "openness_rank",
    "excellence_rank",
    "ranking_path",
    "ranking_year",
    "ranking_edition",
    "page_number",
    "source_url",
    "extract_datetime",
    "expected_page_count",
    "retrieved_page_count",
    "expected_university_count",
    "retrieved_university_count",
    "is_complete_extraction",
]


def _load_partition(value: pd.DataFrame | Callable[[], pd.DataFrame]) -> pd.DataFrame:
    return value() if callable(value) else value


def webometrics_ranking_load(
    partitions: Mapping[str, pd.DataFrame | Callable[[], pd.DataFrame]],
    dev_partitions: Mapping[str, pd.DataFrame | Callable[[], pd.DataFrame]],
    env: str,
) -> pd.DataFrame:
    """Prepara el ranking productivo o su recorte de desarrollo para landing."""
    if env not in {"dev", "prod"}:
        raise ValueError("env debe ser 'dev' o 'prod'.")
    selected_partitions = dev_partitions if env == "dev" else partitions
    if not selected_partitions:
        raise ValueError("No hay particiones de ranking de Webometrics para cargar.")

    frames = []
    for partition_id, value in sorted(selected_partitions.items()):
        frame = _load_partition(value).copy()
        missing = sorted(set(UNIVERSITY_RANKING_COLUMNS).difference(frame.columns))
        if missing:
            raise ValueError(
                f"La partición {partition_id!r} no contiene columnas requeridas: "
                f"{', '.join(missing)}"
            )
        if frame.empty or (
            env == "prod"
            and not frame["is_complete_extraction"].fillna(False).all()
        ):
            raise ValueError(
                f"La partición {partition_id!r} no representa una extracción completa."
            )
        frame["source_partition"] = partition_id
        frames.append(frame)

    result = pd.concat(frames, ignore_index=True)
    grain = ["university_url", "ranking_path", "ranking_year", "ranking_edition"]
    if result.duplicated(grain).any():
        raise ValueError(
            "El ranking contiene más de una fila por institución, región y edición."
        )

    result = result.loc[:, [*UNIVERSITY_RANKING_COLUMNS, "source_partition"]]
    result["_source_system"] = "webometrics"
    result["_load_datetime"] = pd.Timestamp.now(tz="UTC").floor("s").tz_localize(None)
    return result.convert_dtypes()
