import pandas as pd
from kedro_cic.pipelines.oai_load.nodes import (
    oai_load_identifiers,
    oai_load_records,
    oai_load_sets,
)


def _raw_records() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "record_id": ["oai:repositorio.uca.edu.ar:1"],
            "col_id": ["col_1"],
            "title": ["Título"],
            "date_issued": ["2025"],
            "titles": [["Título", "Alternative title"]],
            "dates": [["2025", "2021-03-04"]],
            "creators": [["Autora", "Autor"]],
            "description": [["Resumen"]],
            "types": [["article"]],
            "identifiers": [["https://repositorio.uca.edu.ar/handle/1"]],
            "languages": [["spa"]],
            "subjects": [[]],
            "publishers": [["UCA"]],
            "relations": [[]],
            "rights": [["openAccess"]],
            "formats": [["application/pdf"]],
            "set_id": [["col_1", "com_1"]],
            "_extract_datetime": [pd.Timestamp("2026-08-24T12:00:00Z")],
            "_context": ["request"],
            "_source_key": ["uca"],
            "_repository_identifier": ["repositorio.uca.edu.ar"],
            "_institution_ror": ["https://ror.org/0422kzb24"],
            "_base_url": ["https://repositorio.uca.edu.ar/oai"],
            "_metadata_prefix": ["oai_dc"],
        }
    )


def test_load_records_matches_extract_contract_and_explodes_values() -> None:
    outputs = oai_load_records(_raw_records(), env="dev")
    records, creators, descriptions = outputs[:3]
    subjects = outputs[6]
    sets = outputs[11]
    titles = outputs[12]
    dates = outputs[13]

    assert len(records) == 1
    assert records.loc[0, "_source_key"] == "uca"
    assert records.loc[0, "_institution_ror"] == "https://ror.org/0422kzb24"
    assert "extract_datetime" in records.columns
    assert "load_datetime" in records.columns
    assert creators["creators"].tolist() == ["Autora", "Autor"]
    assert descriptions["description"].tolist() == ["Resumen"]
    assert subjects.empty
    assert sets["set_id"].tolist() == ["col_1", "com_1"]
    assert titles["titles"].tolist() == ["Título", "Alternative title"]
    assert dates["dates"].tolist() == ["2025", "2021-03-04"]


def test_load_records_rejects_unknown_environment() -> None:
    try:
        oai_load_records(_raw_records(), env="deev")
    except ValueError as error:
        assert "deev" in str(error)
    else:
        raise AssertionError("Un entorno desconocido debía fallar")


def test_load_identifiers_preserves_manifest_and_provenance() -> None:
    raw = pd.DataFrame(
        {
            "record_id": ["oai:example:1", "oai:example:2"],
            "datestamp": ["2026-08-24", "2026-08-25"],
            "set_id": [["col_1"], []],
            "is_deleted": [False, True],
            "_extract_datetime": [pd.Timestamp("2026-08-25T10:00:00Z")] * 2,
            "_context": ["request"] * 2,
            "_source_key": ["example"] * 2,
            "_repository_identifier": ["example.edu"] * 2,
            "_institution_ror": ["https://ror.org/example"] * 2,
            "_base_url": ["https://example.edu/oai"] * 2,
            "_metadata_prefix": ["oai_dc"] * 2,
        }
    )

    identifiers, sets = oai_load_identifiers(raw)

    assert identifiers["is_deleted"].tolist() == [False, True]
    assert identifiers["_source_key"].unique().tolist() == ["example"]
    assert sets[["record_id", "set_id"]].values.tolist() == [
        ["oai:example:1", "col_1"]
    ]


def test_load_sets_normalizes_dates_and_preserves_directory_contract() -> None:
    raw = pd.DataFrame(
        {
            "setSpec": ["com_1", "col_2", "col_2"],
            "setName": ["Comunidad", "Nombre anterior", "Colección"],
            "_extract_datetime": [
                pd.Timestamp("2025-12-06T00:00:00Z"),
                pd.Timestamp("2025-12-06T00:00:00Z"),
                pd.Timestamp("2025-12-06T00:00:00Z"),
            ],
            "_source_key": ["conicet"] * 3,
            "_repository_identifier": ["ri.conicet.gov.ar"] * 3,
            "_institution_ror": ["https://ror.org/03cqe8w59"] * 3,
            "_base_url": ["https://ri.conicet.gov.ar/oai"] * 3,
            "_context": ["request"] * 3,
        }
    )

    sets = oai_load_sets({"2025-12-06T000000000000Z__conicet": lambda: raw})

    assert sets.columns.tolist() == [
        "setSpec",
        "setName",
        "extract_datetime",
        "_source_key",
        "_repository_identifier",
        "_institution_ror",
        "_base_url",
        "_context",
        "_partition_id",
        "load_datetime",
    ]
    assert sets[["setSpec", "setName"]].values.tolist() == [
        ["com_1", "Comunidad"],
        ["col_2", "Colección"],
    ]
    assert sets["_repository_identifier"].unique().tolist() == [
        "ri.conicet.gov.ar"
    ]
    assert sets["_partition_id"].unique().tolist() == [
        "2025-12-06T000000000000Z__conicet"
    ]
    assert sets["extract_datetime"].notna().all()
    assert sets["load_datetime"].notna().all()


def test_load_sets_rejects_an_empty_incremental_batch() -> None:
    try:
        oai_load_sets({})
    except ValueError as error:
        assert "no unprocessed partitions" in str(error)
    else:
        raise AssertionError("An empty batch must not truncate the landing table")
