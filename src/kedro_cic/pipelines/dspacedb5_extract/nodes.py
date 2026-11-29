import re
from collections.abc import Mapping
from typing import Any

import pandas as pd


# Builds one row that describes the extraction run.
# It identifies the DSpace instance, institution, source schema, and extraction time.
# The pipeline builds it once and passes it to every table extraction node.
def build_dspacedb5_extract_context(
    options: Mapping[str, Any],
    *,
    extract_datetime: pd.Timestamp | str | None = None,
) -> pd.DataFrame:
    env = str(options.get("env", "")).strip().lower()
    if env not in {"dev", "prod"}:
        raise ValueError(f"Unsupported dspacedb5 extraction environment: {env!r}")

    source_label = str(options.get("source_label", "")).strip().lower()
    base_url = str(options.get("base_url", "")).strip().lower()
    institution_ror = str(options.get("institution_ror", "")).strip()
    source_schema = str(options.get("source_schema", "")).strip()

    if not source_label or not base_url or not institution_ror:
        raise ValueError(
            "source_label, base_url and institution_ror are required for dspacedb5"
        )
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", source_schema):
        raise ValueError(f"Invalid PostgreSQL source schema: {source_schema!r}")

    timestamp = pd.Timestamp(extract_datetime or pd.Timestamp.now(tz="UTC")).floor("s")
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)

    return pd.DataFrame(
        [
            {
                "source_system": "dspacedb5",
                "source_label": source_label,
                "base_url": re.sub(r"^https?://", "", base_url).rstrip("/"),
                "institution_ror": institution_ror,
                "source_schema": source_schema,
                "extract_env": env,
                "extract_datetime": timestamp,
            }
        ]
    )


# Extracts one table from the restored dump.
# Each table has its own node instance, and every instance receives the same context.
# The context is stored separately instead of being repeated in the raw table rows.
# Kedro writes the source rows, columns, and values unchanged to Parquet.
def extract_dspacedb5_table(
    source_table: pd.DataFrame,
    extract_context: pd.DataFrame,
) -> pd.DataFrame:
    if not isinstance(source_table, pd.DataFrame):
        raise TypeError("A DSpace 5 source table must be a pandas DataFrame")
    if not isinstance(extract_context, pd.DataFrame) or len(extract_context) != 1:
        raise ValueError("A DSpace 5 extraction must have exactly one context row")
    return source_table
