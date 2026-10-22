import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[3] / "src"))

from kedro_cic.pipelines.openaire_load import create_pipeline
from kedro_cic.pipelines.openaire_load.nodes import (
    openaire_load_researchproduct_pids,
)


def test_openaire_load_pipeline_reads_new_raw_layout():
    pipeline = create_pipeline()

    assert all(
        "raw/openaire/researchproduct/parquet/researchproduct" in node.inputs
        for node in pipeline.nodes
    )
    assert all("openaire_load" in node.tags for node in pipeline.nodes)


def test_openaire_load_researchproduct_pids_keeps_rows_without_extract_datetime():
    researchproducts = pd.DataFrame(
        [
            {
                "id": "researchproduct-1",
                "pids": [
                    {"scheme": "doi", "value": "10.1234/example"},
                    {"scheme": "handle", "value": "123456789/1"},
                ],
                "_filter_param": "relOrganizationId",
                "_filter_value": "https://ror.org/03cqe8w59",
            },
            {
                "id": "researchproduct-2",
                "pids": None,
                "_filter_param": "relOrganizationId",
                "_filter_value": "https://ror.org/03cqe8w59",
            },
        ]
    )

    result = openaire_load_researchproduct_pids(researchproducts)

    assert result[["scheme", "value"]].to_dict("records") == [
        {"scheme": "doi", "value": "10.1234/example"},
        {"scheme": "handle", "value": "123456789/1"},
    ]
    assert result["id"].tolist() == ["researchproduct-1"] * 2
    assert result["_extract_datetime"].isna().all()
    assert result["_load_datetime"].notna().all()
