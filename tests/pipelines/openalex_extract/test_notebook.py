import ast
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
NODES_PATH = PROJECT_ROOT / "src/kedro_cic/pipelines/openalex_extract/nodes.py"
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks/sources/openalex/openalex_extract.ipynb"


def _functions(source: str) -> dict[str, str]:
    tree = ast.parse(source)
    return {
        node.name: ast.dump(node, include_attributes=False)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def test_openalex_notebook_is_clean_safe_and_aligned_with_nodes():
    notebook = json.loads(NOTEBOOK_PATH.read_text())
    code = "\n".join(
        "".join(cell["source"])
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    )
    expected = _functions(NODES_PATH.read_text())

    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            assert cell["execution_count"] is None
            assert cell["outputs"] == []
    for name, definition in _functions(code).items():
        assert name in expected
        assert definition == expected[name]

    assert "solo puede ejecutarse con env=dev" in code
    assert "catalog.save" not in code
    assert "%load_ext kedro.ipython" not in code
