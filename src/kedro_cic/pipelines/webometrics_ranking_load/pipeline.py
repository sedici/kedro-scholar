"""Pipeline definition for Webometrics landing loads."""

from kedro.pipeline import Pipeline, node

from .nodes import webometrics_ranking_load


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="webometrics_ranking_load",
                func=webometrics_ranking_load,
                inputs=[
                    "raw/webometrics/ranking/university",
                    "raw/webometrics/ranking/university_dev",
                    "params:webometrics_ranking_extract_options.env",
                ],
                outputs="ldg/webometrics/university_latinamerica_ranking",
            )
        ],
        tags="webometrics_ranking_load",
    )
