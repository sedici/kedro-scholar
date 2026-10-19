"""Pipeline definition for Webometrics university extraction."""

from kedro.pipeline import Pipeline, node

from .nodes import (
    webometrics_university_extract,
    webometrics_university_extract_candidates,
)


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="webometrics_university_extract_candidates",
                func=webometrics_university_extract_candidates,
                inputs=[
                    "ldg/webometrics/university_latinamerica_ranking",
                    "params:webometrics_university_extract_options.ranking_path",
                    "params:webometrics_university_extract_options.ranking_year",
                    "params:webometrics_university_extract_options.ranking_edition",
                    "params:webometrics_university_extract_options.university_limit",
                    "params:webometrics_university_extract_options.env",
                    "params:webometrics_university_extract_options.dev_university_limit",
                ],
                outputs="memory/webometrics/university_candidate",
            ),
            node(
                name="webometrics_university_extract",
                func=webometrics_university_extract,
                inputs=[
                    "memory/webometrics/university_candidate",
                    "params:webometrics_university_extract_options.env",
                    "params:webometrics_university_extract_options.page_delay_seconds",
                    "params:webometrics_university_extract_options.timeout_seconds",
                ],
                outputs=[
                    "raw/webometrics/university/html",
                    "raw/webometrics/university/html_dev",
                    "raw/webometrics/university/ranking_history",
                    "raw/webometrics/university/ranking_history_dev",
                ],
            ),
        ],
        tags="webometrics_university_extract",
    )
