from kedro.pipeline import Pipeline, node

from .nodes import (
    openaire_load_researchproduct,
    openaire_load_researchproduct_authors,
    openaire_load_researchproduct_collectedfrom,
    openaire_load_researchproduct_contributors,
    openaire_load_researchproduct_instances,
    openaire_load_researchproduct_organizations,
    openaire_load_researchproduct_originalid,
    openaire_load_researchproduct_pids,
    openaire_load_researchproduct_sources,
    openaire_load_researchproduct_subjects,
)


RAW_RESEARCHPRODUCT = "raw/openaire/researchproduct/parquet/researchproduct"


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            node(
                name="openaire_load_researchproduct",
                func=openaire_load_researchproduct,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/researchproduct",
            ),
            node(
                name="openaire_load_researchproduct_authors",
                func=openaire_load_researchproduct_authors,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_author",
            ),
            node(
                name="openaire_load_researchproduct_collectedfrom",
                func=openaire_load_researchproduct_collectedfrom,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_collectedfrom",
            ),
            node(
                name="openaire_load_researchproduct_contributors",
                func=openaire_load_researchproduct_contributors,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_contributor",
            ),
            node(
                name="openaire_load_researchproduct_instances",
                func=openaire_load_researchproduct_instances,
                inputs=RAW_RESEARCHPRODUCT,
                outputs=[
                    "ldg/openaire/map_researchproduct_instance",
                    "ldg/openaire/map_researchproduct_alternateidentifier",
                ],
            ),
            node(
                name="openaire_load_researchproduct_organizations",
                func=openaire_load_researchproduct_organizations,
                inputs=RAW_RESEARCHPRODUCT,
                outputs=[
                    "ldg/openaire/organization",
                    "ldg/openaire/map_researchproduct_organization",
                    "ldg/openaire/map_organization_pid",
                ],
            ),
            node(
                name="openaire_load_researchproduct_originalid",
                func=openaire_load_researchproduct_originalid,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_originalid",
            ),
            node(
                name="openaire_load_researchproduct_pids",
                func=openaire_load_researchproduct_pids,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_pid",
            ),
            node(
                name="openaire_load_researchproduct_sources",
                func=openaire_load_researchproduct_sources,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_source",
            ),
            node(
                name="openaire_load_researchproduct_subjects",
                func=openaire_load_researchproduct_subjects,
                inputs=RAW_RESEARCHPRODUCT,
                outputs="ldg/openaire/map_researchproduct_subject",
            ),
        ],
        tags="openaire_load",
    )
