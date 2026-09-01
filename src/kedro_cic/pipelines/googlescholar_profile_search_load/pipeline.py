from kedro.pipeline import Pipeline, node, pipeline

from .nodes import load_googlescholar_profile_search_result


def create_pipeline(**kwargs) -> Pipeline:
    return pipeline(
        [
            node(
                name="load_googlescholar_profile_search_result",
                func=load_googlescholar_profile_search_result,
                inputs="raw/googlescholar/profile_search_unlp/html",
                outputs="ldg/googlescholar/profile_search_result",
            ),
        ],
        tags="googlescholar_profile_search_load",
    )
