import ast
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
NOTEBOOK_ROOT = PROJECT_ROOT / "notebooks/sources/oai"

ACTIVE_NOTEBOOKS = {
    "oai_extract.ipynb",
    "oai_load.ipynb",
}

EVIDENCE_NOTEBOOKS = {
    "oai_extract.ipynb",
    "oai_load.ipynb",
}

SENSITIVE_OUTPUT_PATTERNS = (
    "password",
    "passwd",
    "api_key",
    "access_token",
    "postgresql://",
    "mysql://",
)


def _functions(path: Path) -> dict[str, str]:
    tree = ast.parse(path.read_text())
    return {
        node.name: ast.dump(node, include_attributes=False)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }


def _notebook_functions(path: Path) -> tuple[dict[str, str], dict]:
    notebook = json.loads(path.read_text())
    source = "\n".join(
        "".join(cell["source"])
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    )
    tree = ast.parse(source)
    functions = {
        node.name: ast.dump(node, include_attributes=False)
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }
    return functions, notebook


def test_only_active_oai_notebooks_are_versioned() -> None:
    notebooks = {
        str(path.relative_to(NOTEBOOK_ROOT))
        for path in NOTEBOOK_ROOT.glob("**/*.ipynb")
        if ".ipynb_checkpoints" not in path.parts
    }
    assert notebooks == ACTIVE_NOTEBOOKS


def test_oai_notebook_functions_are_aligned_with_nodes() -> None:
    expected = {
        **_functions(PROJECT_ROOT / "src/kedro_cic/pipelines/oai_extract/nodes.py"),
        **_functions(PROJECT_ROOT / "src/kedro_cic/pipelines/oai_load/nodes.py"),
    }

    for relative_path in ACTIVE_NOTEBOOKS:
        functions, _ = _notebook_functions(NOTEBOOK_ROOT / relative_path)
        for name, definition in functions.items():
            assert name in expected
            assert definition == expected[name]


def test_pipeline_notebooks_are_safe_in_memory_validations() -> None:
    extract_source = (NOTEBOOK_ROOT / "oai_extract.ipynb").read_text()
    load_source = (NOTEBOOK_ROOT / "oai_load.ipynb").read_text()

    assert "oai_extract_options.env=dev" in extract_source
    assert "requires env=dev" in load_source
    assert "catalog.save" not in extract_source
    assert "catalog.save" not in load_source


def test_executable_oai_notebooks_preserve_bounded_successful_evidence() -> None:
    for relative_path in EVIDENCE_NOTEBOOKS:
        path = NOTEBOOK_ROOT / relative_path
        notebook = json.loads(path.read_text())
        code_cells = [
            cell for cell in notebook["cells"] if cell["cell_type"] == "code"
        ]
        outputs = [
            output for cell in code_cells for output in cell.get("outputs", [])
        ]

        assert path.stat().st_size < 1_000_000
        assert any(cell.get("execution_count") is not None for cell in code_cells)
        assert outputs
        assert all(output.get("output_type") != "error" for output in outputs)
        serialized_outputs = json.dumps(outputs).lower()
        assert all(
            pattern not in serialized_outputs
            for pattern in SENSITIVE_OUTPUT_PATTERNS
        )
