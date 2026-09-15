"""Pipeline definition for annual OpenAlex extraction batches."""

from kedro.pipeline import Pipeline, node

from .nodes import extract_openalex_publication_year


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="openalex_extract_work",
                func=extract_openalex_publication_year,
                inputs=[
                    "params:openalex_extract_options.work_filter_value",
                    "params:openalex_extract_options.work_filter",
                    "params:openalex_extract_options.publication_year",
                    "params:openalex_extract_options.work_endpoint",
                    "params:openalex_extract_options.env",
                    "params:openalex_extract_options.institution_ror",
                    "params:openalex_extract_options.work_query_options",
                ],
                outputs=[
                    "raw/openalex/work/yearly",
                    "raw/openalex/work/yearly_dev",
                ],
            )
        ],
        tags="openalex_extract",
    )
