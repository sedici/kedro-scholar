"""Pipeline definition for Webometrics ranking extraction."""

from kedro.pipeline import Pipeline, node

from .nodes import webometrics_ranking_extract


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="webometrics_ranking_extract",
                func=webometrics_ranking_extract,
                inputs=[
                    "params:webometrics_ranking_extract_options.ranking_path",
                    "params:webometrics_ranking_extract_options.env",
                    "params:webometrics_ranking_extract_options.max_pages",
                    "params:webometrics_ranking_extract_options.page_delay_seconds",
                    "params:webometrics_ranking_extract_options.timeout_seconds",
                    "params:webometrics_ranking_extract_options.base_url",
                ],
                outputs=[
                    "raw/webometrics/ranking/html",
                    "raw/webometrics/ranking/html_dev",
                    "raw/webometrics/ranking/university",
                    "raw/webometrics/ranking/university_dev",
                ],
            )
        ],
        tags="webometrics_ranking_extract",
    )
