"""Verify schema-derived documentation and the examples readers will execute."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from html import unescape
from pathlib import Path

import pytest
from click.testing import CliRunner

from pystac_ext_generator import generate_project
from pystac_ext_generator.cli import main

from .test_generator import FIXTURES, custom, schema


def test_documentation_is_opt_in_and_deterministic() -> None:
    document = schema("view")
    default, _ = generate_project(document)
    files, _ = generate_project(document, include_docs=True)
    repeated, _ = generate_project(document, include_docs=True)
    assert files == repeated
    assert {path: files[path] for path in default} == default
    assert Path("mkdocs.yaml") not in default
    assert Path("mkdocs.yaml") in files
    assert Path("docs/reference/fields.md") in files
    config = files[Path("mkdocs.yaml")]
    for destination in re.findall(r": ([\w/-]+\.md)$", config, re.MULTILINE):
        assert Path("docs", destination) in files


@pytest.mark.parametrize("validation", [False, True])
def test_fields_models_and_validation_guidance(validation: bool) -> None:
    files, _ = generate_project(schema("render"), include_docs=True, include_validation=validation)
    fields = files[Path("docs/reference/fields.md")]
    assert "renders" in fields
    assert "dict[str, Render]" in unescape(fields)
    assert "### Render" in fields
    assert "Required by factory" in fields
    api = files[Path("docs/reference/api.md")]
    assert "::: render" in api
    assert "- Render" in api
    guidance = files[Path("docs/how-to/use-extension.md")]
    if validation:
        assert "includes `extension.validate()`" in guidance
    else:
        assert "no public extension `validate()`" in guidance


def test_schema_text_cannot_break_markdown_table() -> None:
    document = custom(
        {"demo:value": {"type": ["string", "number"], "description": "a | b\n`code` <tag>"}}
    )
    files, _ = generate_project(document, include_docs=True)
    reference = files[Path("docs/reference/fields.md")]
    assert "a &#124; b &#96;code&#96; &lt;tag&gt;" in reference
    assert "str &#124; float" in reference


@pytest.mark.parametrize("name", ["view", "file", "themes", "render", "scientific"])
def test_tutorial_runs_against_generated_source(tmp_path: Path, name: str) -> None:
    files, _ = generate_project(schema(name), include_docs=True)
    _run_tutorial(tmp_path, files)


def _run_tutorial(tmp_path: Path, files: dict[Path, str]) -> None:
    """Execute the documented example with only the generated source on PYTHONPATH."""
    for relative, content in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    tutorial = files[Path("docs/tutorials/first-steps.md")]
    example = tutorial.split("```python\n", 1)[1].split("```", 1)[0]
    result = subprocess.run(
        [sys.executable, "-c", example],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path / "src/pystac/extensions")},
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("collision", ["mkdocs.yaml", "docs/reference/fields.md"])
def test_documentation_collision_preflight_and_force(tmp_path: Path, collision: str) -> None:
    existing = tmp_path / collision
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_text("local edits", encoding="utf-8")
    custom_page = tmp_path / "docs/custom.md"
    custom_page.parent.mkdir(parents=True, exist_ok=True)
    custom_page.write_text("keep", encoding="utf-8")
    args = [str(FIXTURES / "view.json"), "-o", str(tmp_path), "--include-docs"]
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0
    assert not (tmp_path / "src").exists()
    assert existing.read_text() == "local edits"
    result = CliRunner().invoke(main, [*args, "--force"])
    assert result.exit_code == 0, result.output
    assert existing.read_text() != "local edits"
    assert custom_page.read_text() == "keep"


def test_include_docs_requires_project_output() -> None:
    result = CliRunner().invoke(main, ["missing.json", "--include-docs"])
    assert result.exit_code != 0
    assert "--include-docs requires --output" in result.output


@pytest.mark.parametrize(
    "target", ["collection", "catalog", "asset", "item_asset", "link", "summary"]
)
def test_tutorial_supports_non_item_targets(tmp_path: Path, target: str) -> None:
    fields = {"demo:value": {"type": "string"}}
    locations = {
        "collection": {"type": {"const": "Collection"}, **fields},
        "catalog": {"type": {"const": "Catalog"}, **fields},
        "asset": {"assets": {"additionalProperties": {"properties": fields}}},
        "item_asset": {"item_assets": {"additionalProperties": {"properties": fields}}},
        "link": {"links": {"items": {"properties": fields}}},
        "summary": {"summaries": {"properties": fields}},
    }
    document = custom({}, properties=locations[target])
    files, _ = generate_project(document, include_docs=True)
    reference = files[Path("docs/reference/fields.md")]
    assert f"| {target} |" in reference
    api = files[Path("docs/reference/api.md")]
    assert ("- SummariesDemoExtension" in api) == (target == "summary")
    _run_tutorial(tmp_path, files)
