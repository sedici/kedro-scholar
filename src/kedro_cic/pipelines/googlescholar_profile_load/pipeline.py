from kedro.pipeline import Pipeline, node, pipeline

from .nodes import (
    parse_googlescholar_profile,
    prepare_googlescholar_landing,
)


def create_pipeline(**kwargs) -> Pipeline:
    return pipeline(
        [
            node(
                name="parse_googlescholar_profile",
                func=parse_googlescholar_profile,
                inputs="raw/googlescholar/profile/html",
                outputs=[
                    "intermediate/googlescholar/profile",
                    "intermediate/googlescholar/profile_publication",
                    "intermediate/googlescholar/profile_coauthor",
                    "intermediate/googlescholar/profile_citation_year",
                ],
            ),
            node(
                name="load_googlescholar_profile",
                func=prepare_googlescholar_landing,
                inputs="intermediate/googlescholar/profile",
                outputs="ldg/googlescholar/profile",
            ),
            node(
                name="load_googlescholar_profile_publication",
                func=prepare_googlescholar_landing,
                inputs="intermediate/googlescholar/profile_publication",
                outputs="ldg/googlescholar/profile_publication",
            ),
            node(
                name="load_googlescholar_profile_coauthor",
                func=prepare_googlescholar_landing,
                inputs="intermediate/googlescholar/profile_coauthor",
                outputs="ldg/googlescholar/profile_coauthor",
            ),
            node(
                name="load_googlescholar_profile_citation_year",
                func=prepare_googlescholar_landing,
                inputs="intermediate/googlescholar/profile_citation_year",
                outputs="ldg/googlescholar/profile_citation_year",
            ),
        ],
        tags="googlescholar_profile_load",
    )
