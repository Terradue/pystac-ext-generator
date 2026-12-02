# Copyright 2026 Terradue
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Identify JSON Schema dialects and locally available standard resources."""

from __future__ import annotations

from urllib.parse import urldefrag

# jsonschema-specifications ships schema data without typing metadata.
from jsonschema_specifications import REGISTRY  # type: ignore[import-untyped]

from .schema import SchemaError


def standard_uri(uri: str) -> str | None:
    """Return a canonical installed meta-schema URI, preserving its fragment.

    Both HTTP and HTTPS spellings are accepted for known standard resources.
    Unknown resources are left to the caller's normal reference loader.
    """
    base, fragment = urldefrag(uri)
    if not base.startswith(
        (
            "http://json-schema.org/draft-07/",
            "https://json-schema.org/draft-07/",
            "http://json-schema.org/draft/2019-09/",
            "https://json-schema.org/draft/2019-09/",
            "http://json-schema.org/draft/2020-12/",
            "https://json-schema.org/draft/2020-12/",
        )
    ):
        return None
    for candidate in (
        base,
        base.replace("http://", "https://", 1),
        base.replace("https://", "http://", 1),
    ):
        if candidate in REGISTRY:
            return candidate + ("#" + fragment if fragment else "")
    return None


def canonical_dialect(uri: str) -> str:
    """Identify a supported validator dialect from its HTTP or HTTPS spelling.

    Raises:
        SchemaError: If the URI does not identify a supported schema draft.
    """
    canonical = standard_uri(uri)
    supported = {
        "http://json-schema.org/draft-07/schema",
        "https://json-schema.org/draft/2019-09/schema",
        "https://json-schema.org/draft/2020-12/schema",
    }
    if canonical not in supported:
        raise SchemaError(f"Unsupported JSON Schema dialect: {uri}")
    return canonical
