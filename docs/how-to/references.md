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

# Load schemas and bundle references

## Choose an input source

The positional `SCHEMA` argument accepts a UTF-8 JSON file, an HTTP(S) URL, or
`-` for stdin:

```bash
pystac-ext-generator schema.json -o my-extension
pystac-ext-generator https://stac-extensions.github.io/view/v1.1.0/schema.json -o view-extension
cat schema.json | pystac-ext-generator - > extension.py
```

The schema must have a usable `title` and an absolute HTTP(S) `$id`, regardless
of its input location. Diagnostics go to stderr and generated source goes to
stdout unless `--output` is supplied. Use trusted schema sources.

## Resolve external documents offline

Local JSON Pointers such as `#/$defs/fields` work automatically. References to
other application documents are loaded from explicit resource mappings or fetched
automatically over HTTP(S). Supply all application resources through `--reference`
to avoid network requests during generation.

```bash
pystac-ext-generator schema.json \
  --reference 'https://example.org/common/schema.json=common-schema.json' \
  -o my-extension
```

Repeat `--reference URI=FILE` for every external resource needed. The URI must
match the resource's resolved absolute URL. Relative references resolve against
the root schema's canonical `$id`, not its local filename.

## Fetch external documents

```bash
pystac-ext-generator \
  https://stac-extensions.github.io/storage/v2.0.0/schema.json \
  -o storage-extension
```

Missing external HTTP(S) resources are fetched automatically; mapped resources
are used first. `--resolve-external` remains accepted for compatibility but is
no longer required and does not change this behavior. Each HTTP operation has a
30-second timeout. Application resources in a bundle must use the same schema
dialect; equivalent HTTP/HTTPS dialect identifiers are normalized.

Bundling resolves application references eagerly and serializes cycles as local
JSON Pointers. Standard meta-schema references remain canonical URIs, as described
below. Add `--include-validation` to emit an offline extension validator
using the bundled schema. Without that flag, normal full-object validation stays
with PySTAC and its schema resolver; nested union decoding embeds the schema only
when it needs it. The root `$id` remains the registration identifier.

## Standard meta-schemas

The supported extension schema dialects are draft-07, 2019-09, and 2020-12.
References to their official meta-schemas and vocabulary schemas resolve offline
using the registry installed with `jsonschema`. HTTP and HTTPS spellings are
normalized to the canonical resource URI, preserving pointer and anchor fragments.
No `--reference` mapping is needed for these standard resources.

For example, a 2020-12 schema can declare a field containing another JSON Schema:

```json
{
  "$ref": "https://json-schema.org/draft/2020-12/schema"
}
```

Standard references remain URI references in the generated validation schema.
They are not flattened into application schemas: this preserves the recursive
and dynamic scope required by the 2019-09 and 2020-12 meta-schemas. Explicit
`--reference` mappings for the requested resource URI still take precedence.

This does not enable draft-03, draft-04, or draft-06 extension generation, nor
application-defined `$recursiveRef` or `$dynamicRef`. Those remain unsupported.

## Regenerate reproducibly

Keep the source schema and referenced files under version control, use offline
mappings, and regenerate with `--force` after reviewing schema changes. `--strict`
turns generation warnings into errors, useful when approximate conditional
applicability or conservative annotations are unacceptable for your workflow.
