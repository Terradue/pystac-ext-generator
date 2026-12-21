# pystac-ext-generator

[![PyPI - Version](https://img.shields.io/pypi/v/pystac-ext-generator.svg)](https://pypi.org/project/pystac-ext-generator)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/pystac-ext-generator.svg)](https://pypi.org/project/pystac-ext-generator)
[![GitHub Actions Workflow Status](https://img.shields.io/github/actions/workflow/status/terradue/pystac-ext-generator/package.yaml?branch=develop&event=push&label=build&logo=githubactions)](https://github.com/terradue/pystac-ext-generator/actions/workflows/package.yaml?query=branch%3Adevelop)
[![Code coverage](https://img.shields.io/codecov/c/github/terradue/pystac-ext-generator/develop?logo=codecov)](https://app.codecov.io/gh/terradue/pystac-ext-generator/tree/develop)

A Python CLI that generates an independently importable, typed **PySTAC extension
module** from a STAC Extension JSON Schema. Uses Click, Jinja2, and PySTAC;
verification uses pytest and actual PySTAC objects. Version 0.2 adds generated nested
value classes following PySTAC Render conventions.

## Install and run

Requires Python 3.11+.

```bash
python -m pip install -e '.[test]'
pystac-ext-generator tests/fixtures/view.json -o view-extension
# Or use a URL:
pystac-ext-generator \
  https://stac-extensions.github.io/view/v1.1.0/schema.json \
  -o view-extension
```

For uv: `uv sync --extra test`, then `uv run pystac-ext-generator ...`.
For Hatch: `hatch run test`.

```python
from datetime import datetime, timezone
import pystac
from view import ViewGeometryExtension

item = pystac.Item(
    id="example", geometry=None, bbox=None,
    datetime=datetime(2026, 1, 1, tzinfo=timezone.utc), properties={},
)
ext = ViewGeometryExtension.ext(item, add_if_missing=True)
ext.off_nadir = 15.0
ext.apply(sun_azimuth=180.0, sun_elevation=42.0)
item.validate()  # PySTAC validates the Item and its registered extensions.
assert item.properties["view:off_nadir"] == 15.0
```

Generated modules are lean by default: Themes, for example, requires only
`pystac>=1.15.2,<2`, with no embedded schema or JSON Schema validator. Use PySTAC's
`item.validate()` for the registered schema; its normal resolver may fetch schemas.
To retain standalone offline extension validation, generate with:

```bash
pystac-ext-generator schema.json --include-validation -o extension
```

This adds the original (or bundled) `SCHEMA` and `extension.validate()` and requires
`jsonschema>=4.26.0,<5`. Nested unions also require jsonschema and the embedded schema
when choosing the correct wrapper depends on schema validation, even without this
flag. Wide nested factories use schema-generated typed keyword dictionaries and
require `typing-extensions>=4.16.0,<5` on Python 3.11+. Generated modules do not import
the generator, Click, Jinja2, or Ruff.

Ruff formats emitted source and normalizes its imports during generation. The
generator depends on Ruff; generated applications do not. Regression tests run
Ruff format/check, strict mypy, and Bandit on real and synthetic generated modules
using this repository's settings, without generated-code suppressions.

## Generated API

- `Extension.ext(obj, add_if_missing=False)` wraps applicable Items, Assets,
  ItemAssetDefinitions, Collections, Catalogs, or Links. Applicable locations are
  discovered from the schema.
- `get_schema_uri()`, `add_to()`, `remove_from()`, and `has_extension()` manage the
  exact generated schema version. No implicit migration from another version.
- Typed getters/setters write Item `properties`, Collection/Catalog/Asset/Link
  `extra_fields`, or ItemAssetDefinition `properties`, as appropriate.
- Asset reads fall back to the owning Item, as PySTAC does. Explicit asset values,
  including null, take precedence; writes affect only the asset.
- `apply(**values)` updates only supplied Python field names. Unknown/inapplicable
  names are rejected before mutation. This is intentionally a partial-update API.
- Assigning `None` removes a field. `set_null("field")` writes explicit JSON null;
  `clear("field")` removes it. Required and nullable constraints are enforced by
  validation, not setters. Defaults are annotations and are not applied automatically.
- `Extension.summaries(collection, add_if_missing=True)` is generated when summary
  fields are discovered. It accepts lists, `pystac.RangeSummary`, and JSON Schema
  dictionaries, including switching between representations.
- Owned assets/links register on their owner. Detached assets can be wrapped with
  `add_if_missing=False`; registering or validating them requires an owner.

Use `ViewGeometryExtension.ext(item)`, not `item.ext.view`, for generated extensions.
Automatic registration in PySTAC's global accessor/hook registry is not performed.

## CLI options

```text
pystac-ext-generator SCHEMA [OPTIONS]
  -o, --output DIRECTORY       Write a project directory (default: module on stdout)
  --prefix PREFIX        Select namespace, without the colon
  --reference URI=FILE   Repeat for offline external schema mappings
  --resolve-external    Compatibility flag; external fetching is automatic
  --include-validation  Embed an offline extension validator and its schema
  --strict              Fail on generation warnings
  --force               Allow overwriting generated files
  --extension-version   Override the extension version inferred from $id
  --version
```

`SCHEMA` accepts a UTF-8 JSON file, HTTP(S) URL, or `-` for stdin. Warnings go to
stderr, keeping stdout usable as Python source. Generation is deterministic.
Existing output files are protected unless `--force` is specified.

The schema is the source of generation metadata:

- `title` supplies the class name in PascalCase, with `Extension` appended if it
  is not already present. For example, `View Geometry Extension` becomes
  `ViewGeometryExtension`, `Rendering Extension` becomes `RenderingExtension`,
  and `STAC Storage Extension` becomes `STACStorageExtension`. A title containing
  letters or digits is required; leading digits receive the `Value` prefix.
- `$id` supplies the canonical HTTP(S) registration URI. A trailing empty fragment
  (`#`) is normalized away. The input filename or URL does not override `$id`.
- Fields and targets follow the schema's STAC locations and references: Item
  `properties`, Collection/Catalog top-level fields, `assets`, `item_assets`,
  `links`, and `summaries`. Root `type.const` and `type.enum` select object types.
  Referenced `definitions` and `$defs` are followed automatically. Unused field
  definitions do not imply applicability and are not scanned as standalone fields.

These locations follow the [STAC extension conventions](https://github.com/radiantearth/stac-spec/blob/master/extensions/README.md#general-conventions).
Without `--prefix`, one namespaced extension is inferred; multiple namespaces
require selecting one. Unprefixed fields outside the reserved STAC core/common
metadata names are also discovered, including `renders`. Python keywords and
reserved method names are escaped (`demo:class` → `class_`, `demo:apply` →
`apply_field`); the JSON keys are unchanged.

The CLI options `--class-name`, `--schema-uri`, `--fields-pointer`, and `--target`
and their Python API counterparts have been removed. Supply a complete extension
schema with its title, canonical identifier, and field placement. Existing users
must update imports to the title-derived class names when regenerating modules.

### External references

Internal JSON Pointers through `definitions` or `$defs` work automatically,
including recursion. External references must be bundled; they never silently
become `Any`. Enable HTTP fetching explicitly:

```bash
pystac-ext-generator \
  https://stac-extensions.github.io/storage/v2.0.0/schema.json \
  --resolve-external -o storage-extension
```

For reproducible/offline operation, map each external canonical URL to a local file:

```bash
pystac-ext-generator tests/fixtures/storage.json \
  --reference 'https://stac-extensions.github.io/storage/v2.0.0/platforms/aws-s3.json=tests/fixtures/platforms/aws-s3.json' \
  --reference 'https://stac-extensions.github.io/storage/v2.0.0/platforms/custom-s3.json=tests/fixtures/platforms/custom-s3.json' \
  --reference 'https://stac-extensions.github.io/storage/v2.0.0/platforms/ms-azure.json=tests/fixtures/platforms/ms-azure.json' \
  -o storage-extension
```

Relative external references resolve against the schema's canonical `$id`, not the
local filename. Bundling resolves application references eagerly and preserves
cycles. Missing HTTP(S) resources are fetched automatically; `--resolve-external`
is retained for compatibility. Application documents must use the same dialect.
Standard meta-schema references remain URIs for jsonschema's offline registry.
HTTP operations use a 30-second timeout. Use trusted schema sources.

## Nested value classes (0.2)

Generate the Render example directly from the included upstream schema:

```bash
pystac-ext-generator tests/fixtures/render.json -o render-extension
```

```python
from render import Render, RenderingExtension

ext = RenderingExtension.ext(item, add_if_missing=True)
ext.renders = {
    "overview": Render.create(
        assets=["red"],
        title="Red channel",
        rescale=[[0, 10000]],
    )
}

render = ext.renders["overview"]       # Render, not dict
render.title = "Updated preview"      # Updates the backing Item properties
render.apply(colormap_name="viridis") # Typed partial update
raw = render.to_dict()                # Plain JSON dictionary
item.validate()
```

Generation produces real Python classes with:

- Typed getters/setters, a typed keyword-only `create()`, and typed partial `apply()`.
- Required factory arguments inferred from unconditional `required` constraints,
  including object `allOf` compositions. Reading a missing required member raises
  `pystac.STACError`. Conditional required constraints remain schema-validation rules.
- `from_dict(properties, copy=False)` and `to_dict()` with PySTAC-style live dictionary
  semantics, plus equality and readable representations. Unknown fields are preserved.
- Nested arrays (`list[Publication]`) and maps (`dict[str, Render]`) with recursive
  conversion in both directions. Reused references share a class; recursive record
  schemas use forward annotations rather than degrading the record to `Any`.
- Nullable/discriminated object unions, selected by schema validation. If JSON matches
  multiple different representations, the getter raises `ValueError`; inspect
  `.properties` or fix the data instead of relying on arbitrary branch ordering.

Class names use referenced definition names when meaningful, otherwise the containing
field path. Names are deterministic and collisions receive a numeric suffix. Equivalent
record shapes can share one class. `Render`, `Publication`, and recursive `Node` are
examples, not hardcoded extension-specific implementations.

**Mutation semantics:** nested object wrappers refer to their original dictionary.
Lists/maps containing wrappers are freshly constructed views: editing an object's
property is live, but adding/removing container entries requires assigning the container
back to its parent. Setting an extension or nested property serializes/copies generated
objects to plain JSON, so later mutations of the original assigned object are independent.
Asset getters can inherit an Item's value; changing such an inherited object changes the
Item's backing JSON. Assign an asset-local value first if an independent override is needed.

`create()` omits unspecified optionals and preserves explicit `None` as JSON null.
Setters and `apply()` treat `None` as removal; use `set_null(name)` for explicit null.
Validate the owning STAC object through PySTAC, or call the extension's `validate()`
when generated with `--include-validation`. Factories enforce
argument presence, not all type/value constraints. Raw JSON dictionaries are accepted
at runtime for interoperability; getters return generated classes where modeled.

**Migration from 0.1:** nested record getters now return classes. For example,
`ext.publications[0]["citation"]` becomes `ext.publications[0].citation`; use
`ext.publications[0].to_dict()` when a raw dictionary is needed. Open-ended JSON objects
without declared members (such as Render's colormap) remain dictionaries.

## Python API and architecture

```python
import json
from pathlib import Path
from pystac_ext_generator import generate
from pystac_ext_generator.bundle import bundle

schema = json.loads(Path("schema.json").read_text())
# Optional: schema = bundle(schema, documents={canonical_uri: external_schema})
source, warnings = generate(schema, prefix="my")
# For offline extension validation: generate(schema, include_validation=True)
Path("my_extension.py").write_text(source)
```

`schema.py` discovers extension fields through STAC object locations and references.
It follows `allOf`/`anyOf`/`oneOf`, common STAC double-negation asset patterns, and
summary requirements. It does not turn unrelated unused definitions into fields.
`models.py` builds the nested class graph and conversion plans.
`bundle.py` resolves application references and preserves standard meta-schema URIs.
`dialects.py` identifies supported dialects and canonical standard resources. `generator.py` builds the template
context and checks Python syntax. `templates/extension.py.j2` and `templates/models.py.j2` own generated code.

## Scope and deliberate limits

This is a generic property-wrapper generator, **not a replacement for every
handwritten semantic helper in PySTAC**.

- Supports JSON Schema draft-07, 2019-09, and 2020-12; omitted dialect means 2020-12.
  Official meta-schema and vocabulary references for these drafts resolve offline
  through jsonschema's registry, preserving their recursive/dynamic scope.
  HTTP/HTTPS aliases and fragments are supported. Older drafts remain unsupported.
- Scalar types, arrays, typed maps, nullable unions, and scalar enums/consts become
  Python annotations (`Literal` for enums). Nested records become generated classes;
  open-ended objects remain dictionaries. Dates remain strings.
- Recursive records are modeled as classes. Recursive non-object value schemas
  still use `Any` at recursion boundaries and produce a warning. Complex non-record
  intersections can also use `Any`; schema validation retains all constraints.
- Applicability through conditional schemas is approximated and produces a warning.
  Accessor availability does not imply that all branch combinations are valid;
  validate the owning STAC object after populating it.
- Runtime setter validation, migrations, custom semantic methods, and automatic
  global extension hooks are not generated. Nested factories do require unconditional
  required fields; constructors wrapping existing dictionaries permit incomplete data.
- Large nested `create()` and `apply()` APIs use generated `TypedDict`/`Unpack`
  keyword schemas to preserve typing without oversized signatures.
- Dynamic property names do not get named accessors. Homogeneous maps can wrap
  their values; heterogeneous `patternProperties` maps remain raw and produce a warning.
  Tuple arrays retain raw members with a warning. Band-level STAC attachment helpers
  are not generated, though declared nested band record fields can become value classes.
- Application-defined named-anchor references, `$dynamicRef`, `$recursiveRef`, and
  mixed-dialect bundles remain unsupported. Standard meta-schema references use
  jsonschema's offline registry to retain their recursive/dynamic semantics.
- The input must be the full extension schema. The optional embedded validator
  validates that complete document.
  Standalone field-definition fragments do not establish STAC applicability.
- Selecting a namespace generates its accessors; when embedding a schema for
  validation or union decoding, the full schema and cross-extension constraints are retained.

## Tests and build

```bash
python -m pytest -q
python -m build
```

Tests generate and import modules, then manipulate real PySTAC instances. Coverage
includes registration, owner checks, asset inheritance, item asset definitions,
collection summaries, catalog/link fields, round trips, schema constraints, safe
names/docstrings, nullable values, references, CLI output and overwrite protection.
The View and Render tests also compare generated behavior to PySTAC's own implementations.

Vendored upstream schemas keep tests offline. View, File, Scientific, and bundled
Storage, plus Render, have integration tests; Projection explicitly tests the diagnostic for
unbundled external references. See `tests/fixtures/README.md` for provenance.

GitHub Actions covers Python 3.11–3.15; tests run locally on Python 3.12.

## License

[![Apache License, Version 2.0](https://img.shields.io/badge/license-Apache%20License%202.0-blue)](https://www.apache.org/licenses/LICENSE-2.0)

When using `--output`, source lives under `src/pystac/extensions` in that
project, alongside `__about__.py` (the schema version) and an empty `py.typed`.
Tests live under `tests`; run `python -m pytest view-extension/tests`.
For the direct imports above, add the generated `src/pystac/extensions`
directory to `PYTHONPATH`. The Python `generate()` API still returns a single
module; `generate_project()` returns all project files keyed by relative paths.
Use `--extension-version` when the schema `$id` has no `/vX.Y.Z/` segment.

Generate a MkDocs site alongside the extension with `--include-docs`:

```bash
pystac-ext-generator tests/fixtures/view.json -o view-extension --include-docs
```

This adds `mkdocs.yaml` and tutorials, how-to guides, schema-derived field and API
reference, and architecture notes under `docs/`. See
[documentation generation](docs/how-to/generate-project.md#generate-mkdocs-documentation)
for build commands and overwrite behavior. The Python API accepts
`generate_project(schema, include_docs=True)`.
