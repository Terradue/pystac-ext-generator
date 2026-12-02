"""Check project artifacts and execute the generated tests in a fresh process."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from pystac_ext_generator import SchemaError, generate_project
from pystac_ext_generator.cli import main

from .test_generator import FIXTURES, custom, schema


@pytest.mark.parametrize("name", ["view", "file", "themes", "render", "scientific"])
def test_generated_project_tests_pass(tmp_path: Path, name: str) -> None:
    files, _ = generate_project(schema(name))
    for relative, source in files.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    assert (tmp_path / "src/pystac/extensions/py.typed").read_bytes() == b""
    config = str(Path(__file__).resolve().parents[1] / "pyproject.toml")
    commands = (
        ("pytest", "-q"),
        ("ruff", "check", "--config", config),
        ("mypy", "--config-file", config),
    )
    for command in commands:
        result = subprocess.run(
            [sys.executable, "-m", *command, str(tmp_path / "tests")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr


def test_version_inference_and_override() -> None:
    document = custom({"demo:value": {"type": "string"}})
    files, _ = generate_project(document)
    metadata = Path("src/pystac/extensions/__about__.py")
    assert '__version__ = "1.0.0"' in files[metadata]
    document["$id"] = "https://example.org/schema.json"
    with pytest.raises(SchemaError, match="extension-version"):
        generate_project(document)
    files, _ = generate_project(document, extension_version="2.0.0-beta.1")
    assert '__version__ = "2.0.0-beta.1"' in files[metadata]


def test_collision_preflight_and_force_preserve_unrelated_files(tmp_path: Path) -> None:
    existing = tmp_path / "tests/test_view.py"
    existing.parent.mkdir()
    existing.write_text("existing tests", encoding="utf-8")
    unrelated = tmp_path / "README.md"
    unrelated.write_text("keep", encoding="utf-8")
    args = [str(FIXTURES / "view.json"), "--output", str(tmp_path)]
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0
    assert not (tmp_path / "src").exists()
    assert existing.read_text() == "existing tests"
    result = CliRunner().invoke(main, [*args, "--force"])
    assert result.exit_code == 0, result.output
    assert unrelated.read_text() == "keep"
    assert "def test_" in existing.read_text()
