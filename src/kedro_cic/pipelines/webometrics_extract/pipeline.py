"""Pipeline definition for Webometrics ranking extraction."""

from kedro.pipeline import Pipeline, node

from .nodes import extract_webometrics_ranking


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="webometrics_extract_ranking",
                func=extract_webometrics_ranking,
                inputs=[
                    "params:webometrics_extract_options.ranking_path",
                    "params:webometrics_extract_options.env",
                    "params:webometrics_extract_options.max_pages",
                    "params:webometrics_extract_options.page_delay_seconds",
                    "params:webometrics_extract_options.timeout_seconds",
                    "params:webometrics_extract_options.base_url",
                ],
                outputs=[
                    "raw/webometrics/ranking/html",
                    "raw/webometrics/ranking/html_dev",
                    "raw/webometrics/ranking/institution",
                    "raw/webometrics/ranking/institution_dev",
                ],
            )
        ],
        tags="webometrics_extract",
    )
