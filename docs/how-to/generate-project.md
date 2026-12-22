<!--
Copyright 2026 Terradue

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
-->

# Generate and test an extension project

Pass a directory to `--output`. From this repository checkout:

```bash
pystac-ext-generator tests/fixtures/view.json --output view-extension
```

This produces:

```text
view-extension/
├── src/pystac/extensions/
│   ├── view.py
│   ├── __about__.py
│   └── py.typed
└── tests/
    └── test_view.py
```

The module filename uses the selected field namespace, normalized to a Python
identifier. For schemas with unprefixed fields, it uses the schema title without
`Extension`, converted to snake case. The class name still comes from the title.

`__about__.py` contains `__version__`, inferred from the `/vX.Y.Z/` segment in
the schema's `$id`. For an unversioned schema URI, supply the version explicitly:

```bash
pystac-ext-generator schema.json --output my-extension --extension-version 1.0.0
```

The version override changes package metadata; it does not change the schema URI
used for registration. `py.typed` is an empty typing marker. Generation creates
the requested source and test layout, but does not create packaging configuration
or install the extension.

## Run the generated tests

Install pytest and the generated extension's runtime dependencies, then run:

```bash
python -m pip install pytest pystac
python -m pytest view-extension/tests
```

Extensions using embedded validation or schema-dependent union decoding also
require `jsonschema`; wide factories require `typing-extensions`.

The tests load the generated source file directly, avoiding collisions with
extensions already bundled with PySTAC. They check registration without duplicate
URIs, explicit nulls, removal through setters and `clear()`, and rejection of
unknown `apply()` arguments for supported STAC objects. These are accessor tests,
not full schema-conformance tests. Add domain examples and validation assertions
for your extension's specific constraints.

## Generate MkDocs documentation

Add `--include-docs` to generate `mkdocs.yaml` and a `docs/` tree with tutorials,
how-to guides, field and Python API reference, and architecture notes:

```bash
pystac-ext-generator tests/fixtures/view.json --output view-extension --include-docs
cd view-extension
python -m pip install mkdocs 'mkdocstrings[python]>=1.0.7' pystac jsonschema typing-extensions
python -m mkdocs build --strict
python -m mkdocs serve
```

Field names, types, descriptions, target applicability, nested classes, and
validation guidance come from the same metadata used for the Python module.
The API renderer reads the generated source directly, without requiring package
installation. Tutorials demonstrate registration; add schema-valid domain examples
before publishing. Configure deployment and repository URLs in `mkdocs.yaml`.

Documentation generation is opt-in and requires `--output`. Existing docs and
configuration are protected by the same collision checks as source files.
`--force --include-docs` replaces generated pages and configuration; custom files
at other paths are preserved. Omit `--include-docs` to leave documentation alone.
The Python equivalent is `generate_project(schema, include_docs=True)`.

## Regenerate and migrate existing commands

Existing destination files are protected. Review local edits before using
`--force`, which overwrites generated source, metadata, and tests:

```bash
pystac-ext-generator tests/fixtures/view.json --output view-extension --force
```

Unrelated files in the directory are preserved. Keep additional handwritten tests
in separate files so regeneration does not overwrite them.

Replace old commands such as `--output view_extension.py` with
`--output view-extension`. Update imports to match the generated filename and your
package setup. For a local script using `from view import ViewGeometryExtension`,
set `PYTHONPATH=view-extension/src/pystac/extensions`.

To retain single-module output, omit `--output` and redirect stdout:

```bash
pystac-ext-generator tests/fixtures/view.json > view_extension.py
```

The Python API also retains `generate()` for module source and adds
[`generate_project()`](../reference/api.md#project-generation) for all artifacts.
