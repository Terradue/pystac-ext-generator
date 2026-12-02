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

# Install and build

## Install from a checkout

Use Python 3.11 or later:

```bash
git clone https://github.com/Terradue/pystac-ext-generator.git
cd pystac-ext-generator
python -m pip install -e .
pystac-ext-generator --help
pystac-ext-generator --version
```

The distribution is `pystac-ext-generator`; its Python import package is
`pystac_ext_generator`. Installation provides the `pystac-ext-generator` command.
You can also invoke it with `python -m pystac_ext_generator`.

With uv, run `uv sync`, then `uv run pystac-ext-generator --help`.
If an editable installation predates a packaging change, repeat the installation.

## Run through Hatch

From the repository directory, run the CLI in Hatch's environment:

```bash
hatch run pystac-ext-generator schema.json --output my-extension
```

Alternatively, enter `hatch shell` and run `pystac-ext-generator` there. An
editable installation made inside Hatch's environment is available in that
environment; it does not install a launcher into your normal shell's PATH.
Use `python -m pip install -e .` with the Python environment you intend to run.
If Bash still points to a removed launcher after switching environments, run
`hash -r` to clear its command cache.

## Use generated modules in another project

Copy the generated `.py` module into your application or package and install its
runtime dependencies:

```bash
python -m pip install "pystac>=1.15.2,<2"
```

Also install `jsonschema>=4.26.0,<5` if you enable embedded validation or the module
uses schema-based nested union decoding. Large nested factories use
`typing-extensions>=4.16.0,<5` for typed keyword arguments. Ruff is a generation-time
dependency only.

Import classes from the generated module's name. For example,
`src/pystac/extensions/quality.py` provides `from quality import QualityExtension`
when its directory is on `PYTHONPATH`, the namespace is `quality`, and the schema
title is `Quality Extension`. Generation does not install a
module into `pystac.extensions` or register a global PySTAC accessor.

## Preview the documentation

From the repository checkout, install the documentation tools:

```bash
python -m pip install "mkdocs<2" "mkdocstrings[python]" pymdown-extensions
mkdocs serve -f mkdocs.yaml
```

Build with warnings treated as errors:

```bash
mkdocs build --strict -f mkdocs.yaml
```

The configuration uses MkDocs' built-in Read the Docs theme. API pages read the
source package from `src`.

## Run repository checks

With Hatch installed, run:

```bash
hatch run dev:format-check
hatch run dev:lint-check
hatch run dev:typecheck
hatch run dev:security
hatch run test:test
```

The test matrix covers Python 3.11–3.15. Tests generate modules from local schema
fixtures and exercise them with real PySTAC objects.
