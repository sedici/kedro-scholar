"""Project pipelines."""
from typing import Dict

from kedro.pipeline import Pipeline

from kedro_cic.pipelines.dspacedb import create_pipeline as create_dspacedb
from kedro_cic.pipelines.extract_dspacedb5 import (
    create_pipeline as create_extract_dspacedb5,
)
from kedro_cic.pipelines.openaire_extract import (
    create_pipeline as create_openaire_extract,
)
from kedro_cic.pipelines.extract_openalex import (
    create_pipeline as create_extract_openalex,
)
from kedro_cic.pipelines.extract_vocsedici import (
    create_pipeline as create_extract_vocsedici,
)
from kedro_cic.pipelines.googlescholar_profile_load import (
    create_pipeline as create_googlescholar_profile_load,
)
from kedro_cic.pipelines.googlescholar_profile_search_load import (
    create_pipeline as create_googlescholar_profile_search_load,
)
from kedro_cic.pipelines.load_dspacedb5 import (
    create_pipeline as create_load_dspacedb5,
)
from kedro_cic.pipelines.openaire_load import create_pipeline as create_openaire_load
from kedro_cic.pipelines.load_openalex import create_pipeline as create_load_openalex
from kedro_cic.pipelines.load_vocsedici import (
    create_pipeline as create_load_vocsedici,
)
from kedro_cic.pipelines.oai_extract import create_pipeline as create_oai_extract
from kedro_cic.pipelines.oai_load import create_pipeline as create_oai_load
from kedro_cic.pipelines.openalex_extract import (
    create_pipeline as create_openalex_extract,
)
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
        "dspacedb": create_dspacedb(),
        "extract_dspacedb5": create_extract_dspacedb5(),
        "openaire_extract": create_openaire_extract(),
        "openalex_extract": create_openalex_extract(),
        "extract_vocsedici": create_extract_vocsedici(),
        "load_dspacedb5": create_load_dspacedb5(),
        "googlescholar_profile_search_load": create_googlescholar_profile_search_load(),
        "openaire_load": create_openaire_load(),
        "load_openalex": create_load_openalex(),
        "load_vocsedici": create_load_vocsedici(),
        "oai_extract": create_oai_extract(),
        "oai_load": create_oai_load(),
        "googlescholar_profile_load": create_googlescholar_profile_load(),
        "vocsedici_extract": create_vocsedici_extract(),
        "vocsedici_load": create_vocsedici_load(),
        "webometrics_ranking_extract": create_webometrics_ranking_extract(),
        "webometrics_ranking_load": create_webometrics_ranking_load(),
        "webometrics_university_extract": create_webometrics_university_extract(),
    }
    pipelines["__default__"] = sum(pipelines.values())
    # Temporary aliases for notebooks and operational commands written with
    # the previous action-source naming convention. They are intentionally
    # excluded from __default__ to avoid duplicate execution.
    pipelines["extract_openalex"] = create_extract_openalex()
    return pipelines
