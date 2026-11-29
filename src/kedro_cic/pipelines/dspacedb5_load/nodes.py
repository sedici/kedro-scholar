import pandas as pd

_CONTEXT_COLUMNS = {
    "source_system",
    "source_label",
    "base_url",
    "institution_ror",
    "source_schema",
    "extract_env",
    "extract_datetime",
}


# Adds the load time to the context produced by the extraction pipeline.
# The result keeps one row for the complete DSpace 5 batch.
# Every table load receives this same context.
def build_dspacedb5_load_context(
    extract_context: pd.DataFrame,
    *,
    load_datetime: pd.Timestamp | str | None = None,
) -> pd.DataFrame:
    if not isinstance(extract_context, pd.DataFrame) or len(extract_context) != 1:
        raise ValueError("A DSpace 5 load requires exactly one extraction context row")

    missing_columns = _CONTEXT_COLUMNS.difference(extract_context.columns)
    if missing_columns:
        raise ValueError(
            f"DSpace 5 extraction context requires: {sorted(missing_columns)}"
        )

    timestamp = pd.Timestamp(load_datetime or pd.Timestamp.now(tz="UTC")).floor("s")
    if timestamp.tzinfo is not None:
        timestamp = timestamp.tz_convert("UTC").tz_localize(None)

    load_context = extract_context.copy()
    load_context["extract_datetime"] = pd.to_datetime(
        load_context["extract_datetime"], utc=True
    ).dt.tz_convert(None)
    load_context["load_datetime"] = timestamp
    return load_context


# Prepares one raw DSpace 5 table for its relational landing table.
# Each table has its own node instance and receives the batch load context.
# The source rows, columns, and values remain unchanged.
def prepare_dspacedb5_table_for_load(
    raw_table: pd.DataFrame,
    load_context: pd.DataFrame,
) -> pd.DataFrame:
    if not isinstance(raw_table, pd.DataFrame):
        raise TypeError("A raw DSpace 5 table must be a pandas DataFrame")
    if not isinstance(load_context, pd.DataFrame) or len(load_context) != 1:
        raise ValueError("A DSpace 5 table load requires exactly one context row")
    if "load_datetime" not in load_context.columns:
        raise ValueError("DSpace 5 load context requires load_datetime")
    return raw_table
