"""Validate standard meta-schema references offline without flattening their scope."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING
from unittest.mock import patch

import jsonschema
import pytest
from click.testing import CliRunner

from pystac_ext_generator import SchemaError, generate
from pystac_ext_generator.bundle import bundle
from pystac_ext_generator.cli import main

from .test_generator import custom, item, module

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize("draft", ["draft-07", "draft/2019-09", "draft/2020-12"])
@pytest.mark.parametrize("scheme", ["http", "https"])
@pytest.mark.parametrize("fragment", ["", "#"])
def test_standard_meta_schema_validation_is_offline(draft: str, scheme: str, fragment: str) -> None:
    uri = f"{scheme}://json-schema.org/{draft}/schema{fragment}"
    document = custom({"demo:schema": {"$ref": uri}}, **{"$schema": uri})
    original = json.dumps(document)
    with patch("pystac_ext_generator.generator.fetch_http", side_effect=AssertionError("network")):
        generated = module(document)
        extension = generated.DemoExtension.ext(item(), True)
        extension.schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        extension.validate()
        extension.schema = {"properties": {"name": {"type": "invalid-type"}}}
        with pytest.raises(jsonschema.ValidationError):
            extension.validate()
    assert json.dumps(document) == original


@pytest.mark.parametrize("draft", ["2019-09", "2020-12"])
@pytest.mark.parametrize("scheme", ["http", "https"])
def test_vocabulary_references_and_sibling_constraints(draft: str, scheme: str) -> None:
    document = custom(
        {
            "demo:schema": {
                "$ref": f"{scheme}://json-schema.org/draft/{draft}/meta/validation",
                "required": ["type"],
            }
        },
        **{"$schema": f"https://json-schema.org/draft/{draft}/schema"},
    )
    generated = module(document)
    extension = generated.DemoExtension.ext(item(), True)
    extension.schema = {"type": "number"}
    extension.validate()
    for invalid in ({}, {"type": "unknown"}):
        extension.schema = invalid
        with pytest.raises(jsonschema.ValidationError):
            extension.validate()


@pytest.mark.parametrize("draft", ["2019-09", "2020-12"])
def test_meta_schema_pointer_fragments(draft: str) -> None:
    document = custom(
        {
            "demo:count": {
                "$ref": f"http://json-schema.org/draft/{draft}/meta/validation#/$defs/nonNegativeInteger",
            }
        },
        **{"$schema": f"https://json-schema.org/draft/{draft}/schema"},
    )
    generated = module(document)
    extension = generated.DemoExtension.ext(item(), True)
    extension.count = 1
    extension.validate()
    extension.count = -1
    with pytest.raises(jsonschema.ValidationError):
        extension.validate()


@pytest.mark.parametrize("draft", ["03", "04", "06"])
@pytest.mark.parametrize("scheme", ["http", "https"])
def test_older_drafts_remain_unsupported(draft: str, scheme: str) -> None:
    document = custom(
        {"demo:value": {"type": "string"}},
        **{"$schema": f"{scheme}://json-schema.org/draft-{draft}/schema#"},
    )
    with pytest.raises(SchemaError, match="Unsupported JSON Schema dialect"):
        generate(document)


def test_draft7_meta_schema_reference_ignores_siblings() -> None:
    document = custom(
        {
            "demo:schema": {
                "$ref": "https://json-schema.org/draft-07/schema#",
                "type": "string",
            }
        }
    )
    generated = module(document)
    extension = generated.DemoExtension.ext(item(), True)
    extension.schema = {"type": "string"}
    extension.validate()


@pytest.mark.parametrize("draft", ["2019-09", "2020-12"])
def test_modern_meta_schema_override_takes_precedence(draft: str) -> None:
    uri = f"https://json-schema.org/draft/{draft}/schema"
    document = custom({"demo:value": {"$ref": uri}}, **{"$schema": uri})
    resolved = bundle(document, documents={uri: {"type": "integer"}})
    assert resolved["properties"]["properties"]["properties"]["demo:value"] == {"type": "integer"}


@pytest.mark.parametrize("draft", ["2019-09", "2020-12"])
def test_cli_generates_project_with_modern_meta_schema(tmp_path: Path, draft: str) -> None:
    uri = f"https://json-schema.org/draft/{draft}/schema"
    document = custom({"demo:schema": {"$ref": uri}}, **{"$schema": uri})
    result = CliRunner().invoke(
        main,
        ["-", "--output", str(tmp_path), "--include-validation"],
        input=json.dumps(document),
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / "src/pystac/extensions/demo.py").is_file()
    assert (tmp_path / "tests/test_demo.py").is_file()


@pytest.mark.parametrize("keyword", ["$dynamicRef", "$recursiveRef"])
def test_custom_dynamic_references_still_report_limitations(keyword: str) -> None:
    document = custom({"demo:value": {keyword: "#"}})
    with pytest.raises(SchemaError, match="not supported by jsonref"):
        generate(document)
