"""Project pipelines."""
from typing import Dict

from kedro.pipeline import Pipeline

from kedro_cic.pipelines.dspacedb5_extract import (
    create_pipeline as create_dspacedb5_extract,
)
from kedro_cic.pipelines.dspacedb5_load import create_pipeline as create_dspacedb5_load
from kedro_cic.pipelines.googlescholar_profile_load import (
    create_pipeline as create_googlescholar_profile_load,
)
from kedro_cic.pipelines.googlescholar_profile_search_load import (
    create_pipeline as create_googlescholar_profile_search_load,
)
from kedro_cic.pipelines.oai_extract import create_pipeline as create_oai_extract
from kedro_cic.pipelines.oai_load import create_pipeline as create_oai_load
from kedro_cic.pipelines.openaire_extract import (
    create_pipeline as create_openaire_extract,
)
from kedro_cic.pipelines.openaire_load import create_pipeline as create_openaire_load
from kedro_cic.pipelines.openalex_extract import (
    create_pipeline as create_openalex_extract,
)
from kedro_cic.pipelines.openalex_load import create_pipeline as create_openalex_load
from kedro_cic.pipelines.vocsedici_extract import (
    create_pipeline as create_vocsedici_extract,
)
from kedro_cic.pipelines.vocsedici_load import create_pipeline as create_vocsedici_load
from kedro_cic.pipelines.webometrics_ranking_extract import (
    create_pipeline as create_webometrics_ranking_extract,
)
from kedro_cic.pipelines.webometrics_ranking_load import (
    create_pipeline as create_webometrics_ranking_load,
)
from kedro_cic.pipelines.webometrics_university_extract import (
    create_pipeline as create_webometrics_university_extract,
)


def register_pipelines() -> Dict[str, Pipeline]:
    """Register the project's pipelines.

    Returns:
        A mapping from pipeline names to ``Pipeline`` objects.
    """
    pipelines = {
        "openaire_extract": create_openaire_extract(),
        "openalex_extract": create_openalex_extract(),
        "googlescholar_profile_search_load": create_googlescholar_profile_search_load(),
        "openaire_load": create_openaire_load(),
        "openalex_load": create_openalex_load(),
        "oai_extract": create_oai_extract(),
        "oai_load": create_oai_load(),
        "googlescholar_profile_load": create_googlescholar_profile_load(),
        "vocsedici_extract": create_vocsedici_extract(),
        "vocsedici_load": create_vocsedici_load(),
        "webometrics_ranking_extract": create_webometrics_ranking_extract(),
        "webometrics_ranking_load": create_webometrics_ranking_load(),
        "webometrics_university_extract": create_webometrics_university_extract(),
        "dspacedb5_extract": create_dspacedb5_extract(),
        "dspacedb5_load": create_dspacedb5_load(),
    }
    pipelines["__default__"] = sum(
        pipeline
        for name, pipeline in pipelines.items()
        if name not in {"dspacedb5_extract", "dspacedb5_load"}
    )
    return pipelines
