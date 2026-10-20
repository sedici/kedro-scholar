"""Pipeline definition for annual OpenAlex extraction batches."""

from kedro.pipeline import Pipeline, node

from .nodes import (
    openalex_extract_author_ids,
    openalex_extract_authors,
    openalex_extract_funder_ids,
    openalex_extract_institution_ids,
    openalex_extract_institutions,
    openalex_extract_source_ids,
    openalex_extract_sources,
    openalex_extract_work,
)

_RELATED_ENTITY_INPUTS = [
    "params:openalex_extract_options.env",
    "params:openalex_extract_options.institution_ror",
    "params:openalex_extract_options.publication_year",
    "params:openalex_extract_options.related_entity_options.dev_entity_limit",
    "params:openalex_extract_options.related_entity_options.entity_limit",
    "params:openalex_extract_options.related_entity_options.timeout",
    "params:openalex_extract_options.related_entity_options.request_delay_seconds",
]


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="openalex_extract_work",
                func=openalex_extract_work,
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
                    "memory/openalex/extracted_work",
                    "raw/openalex/work/yearly_dev",
                ],
            ),
            node(
                name="openalex_extract_author_ids",
                func=openalex_extract_author_ids,
                inputs="memory/openalex/extracted_work",
                outputs="memory/openalex/work_author",
            ),
            node(
                name="openalex_extract_institution_ids",
                func=openalex_extract_institution_ids,
                inputs="memory/openalex/extracted_work",
                outputs="memory/openalex/work_institution",
            ),
            node(
                name="openalex_extract_source_ids",
                func=openalex_extract_source_ids,
                inputs="memory/openalex/extracted_work",
                outputs="memory/openalex/work_source",
            ),
            node(
                name="openalex_extract_funder_ids",
                func=openalex_extract_funder_ids,
                inputs="memory/openalex/extracted_work",
                outputs="memory/openalex/work_funder",
            ),
            node(
                name="openalex_extract_authors",
                func=openalex_extract_authors,
                inputs=["memory/openalex/work_author", *_RELATED_ENTITY_INPUTS],
                outputs=[
                    "raw/openalex/author/yearly",
                    "raw/openalex/author/yearly_dev",
                    "raw/openalex/author/parquet/author_errors",
                ],
            ),
            node(
                name="openalex_extract_institutions",
                func=openalex_extract_institutions,
                inputs=["memory/openalex/work_institution", *_RELATED_ENTITY_INPUTS],
                outputs=[
                    "raw/openalex/institution/yearly",
                    "raw/openalex/institution/yearly_dev",
                    "raw/openalex/institution/parquet/institution_errors",
                ],
            ),
            node(
                name="openalex_extract_sources",
                func=openalex_extract_sources,
                inputs=["memory/openalex/work_source", *_RELATED_ENTITY_INPUTS],
                outputs=[
                    "raw/openalex/source/yearly",
                    "raw/openalex/source/yearly_dev",
                    "raw/openalex/source/parquet/source_errors",
                ],
            ),
        ],
        tags="openalex_extract",
    )
