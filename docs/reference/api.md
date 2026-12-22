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

# Python API

Use `pystac_ext_generator` when embedding generation in another Python tool:

```python
import json
from pathlib import Path

from pystac_ext_generator import generate

schema = json.loads(Path("quality-schema.json").read_text(encoding="utf-8"))
source, warnings = generate(schema, include_validation=True)
Path("quality_extension.py").write_text(source, encoding="utf-8")
for warning in warnings:
    print(warning)
```

`generate()` returns source text and diagnostics. It checks the generated Python's
syntax without executing it, then normalizes imports and formats the source with Ruff.
`prefix` filters field namespaces. `include_validation=True` adds a standalone
offline validator; its default is false. The full schema is retained whenever
validation or nested union decoding requires it.

## Generation

::: pystac_ext_generator.generate
    options:
      show_root_heading: true
      show_signature_annotations: true

## Project generation

`generate_project()` returns `(files, warnings)`, where `files` maps relative
`Path` objects to UTF-8 source text (or an empty string for `py.typed`). It does
not write files. It accepts the same schema options as `generate()`, plus
`extension_version` to override the version inferred from the schema URI and
`include_docs=True` to include `mkdocs.yaml` and pages under `docs/` (default: false).

```python
from pystac_ext_generator import generate_project

files, warnings = generate_project(schema, extension_version="1.0.0")
output = Path("quality-extension")
for relative_path, source in files.items():
    destination = output / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as stream:
        stream.write(source)
for warning in warnings:
    print(warning)
```

This example uses exclusive creation to protect existing files. The CLI also
checks all destination files for collisions before writing any artifact.
See [project generation](../how-to/generate-project.md) for the layout and tests.

::: pystac_ext_generator.generate_project
    options:
      show_root_heading: true
      show_signature_annotations: true

## External resource bundling

`generate()` and `generate_project()` resolve application references automatically.
Pass their `documents` mapping to supply offline resources; missing HTTP(S)
resources are fetched. To require an offline resolution step before generation,
call `bundle()` with all application resources and leave `fetch=None`:

```python
from pystac_ext_generator.bundle import bundle

external = json.loads(Path("common-schema.json").read_text(encoding="utf-8"))
schema = bundle(schema, documents={"https://example.org/common/schema.json": external})
source, warnings = generate(schema)
```

For `bundle()`, an optional `fetch` callback loads resources absent from the
mapping. Pass `fetch_http` to opt into network access, or provide an
application-specific loader. With its default `fetch=None`, missing application
resources raise `SchemaError`. Standard draft-07, 2019-09, and 2020-12 meta-schema
references remain canonical URIs for jsonschema's offline registry.

::: pystac_ext_generator.bundle.bundle
    options:
      show_root_heading: true
      show_signature_annotations: true

::: pystac_ext_generator.bundle.fetch_http
    options:
      show_root_heading: true
      show_signature_annotations: true

## Errors

::: pystac_ext_generator.SchemaError
    options:
      show_root_heading: true

Malformed JSON, file errors, and network errors can also arise while loading
input. The CLI presents these as command errors. See [generated classes](fields.md)
for the runtime API of the emitted module.
