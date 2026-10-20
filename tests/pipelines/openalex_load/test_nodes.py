import pandas as pd
from kedro_cic.pipelines.openalex_load.nodes import openalex_load_stage_entity


def test_stage_entity_uses_dev_preview():
    yearly_dev = pd.DataFrame({"id": ["dev"]})

    result = openalex_load_stage_entity(yearly_dev)

    assert result.equals(yearly_dev)
    assert result is not yearly_dev
