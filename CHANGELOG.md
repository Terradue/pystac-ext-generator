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

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.3.0] - 2026-12-22

### Added

- Add opt-in MkDocs generation with `--include-docs` and
  `generate_project(include_docs=True)`, including schema-derived field and API
  reference, tutorials, how-to guides, architecture notes, and `mkdocs.yaml`.

## [0.2.0] - 2026-12-02

### Fixed

- Resolve standard draft-07, 2019-09, and 2020-12 meta-schema and vocabulary
  references through `jsonschema`'s offline registry. Preserve recursive and
  dynamic meta-schema semantics instead of inlining them or fetching HTTP URLs
  that can return HTTP 403. Accept HTTP/HTTPS aliases and URI fragments.
- Keep draft-03, draft-04, and draft-06 generation unsupported.
- Align UTC and `Required` imports in generated code and test fixtures with
  the project's Python 3.11 minimum version and lint rules.

### Added

- Generate pytest tests for extension registration and field null/removal behavior
  on supported STAC objects, with docstrings and direct loading of local source.
- Generate extension version metadata in `src/pystac/extensions/__about__.py`
  and an empty `py.typed` marker alongside the extension module.
- Add `generate_project()` to return project artifacts keyed by relative paths.
- Add `--extension-version` to override the version inferred from a `/vX.Y.Z/`
  segment in the schema's `$id`.

### Changed

- **Breaking:** `--output` now accepts a project directory instead of a Python
  filename. Source is written to `src/pystac/extensions/<namespace>.py` and
  tests to `tests/test_<namespace>.py` beneath that directory.
- Check generated destinations for existing files before writing. `--force`
  permits overwriting generated files while preserving unrelated files.
- Expand the MkDocs documentation with project generation, test execution,
  version selection, and migration examples. Omitting `--output` still writes
  module source to stdout, and `generate()` retains its source-text API.

## [0.1.0] - 2026-10-12

### Added

- Initial project release.

[Unreleased]: https://github.com/Terradue/pystac-ext-generator/compare/0.3.0...HEAD
[0.3.0]: https://github.com/Terradue/pystac-ext-generator/compare/0.2.0...0.3.0
[0.2.0]: https://github.com/Terradue/pystac-ext-generator/compare/0.1.0...0.2.0
[0.1.0]: https://github.com/Terradue/pystac-ext-generator/releases/tag/0.1.0
