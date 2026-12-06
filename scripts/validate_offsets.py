#!/usr/bin/env python3
"""Validate the offset and config examples against their JSON Schemas.

The examples are fictional templates: every `0x0` offset must have a matching
`fill` entry that names the recipe and source. Requires `jsonschema` (see
`requirements-dev.txt`).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
OFFSETS_SCHEMA = ROOT / "schema" / "offsets.schema.json"
CONFIG_SCHEMA = ROOT / "schema" / "config.schema.json"
OFFSETS_EXAMPLE = ROOT / "examples" / "offsets" / "offsets.example.json"
CONFIG_EXAMPLE = ROOT / "examples" / "config" / "config.example.json"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def schema_errors(data: object, schema_path: Path) -> list[str]:
    """Validate data against a Draft 2020-12 schema and return readable errors."""
    schema = load_json(schema_path)
    validator = jsonschema.Draft202012Validator(schema)
    errors: list[str] = []
    for error in sorted(
        validator.iter_errors(data),
        key=lambda item: [str(part) for part in item.absolute_path],
    ):
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        errors.append(f"{location}: {error.message}")
    return errors


def validate_offsets(data: object) -> list[str]:
    """Validate an offsets manifest and require provenance for every 0x0."""
    errors = schema_errors(data, OFFSETS_SCHEMA)
    if not isinstance(data, dict):
        return errors
    offsets = data.get("offsets")
    fill = data.get("fill")
    if not isinstance(offsets, dict) or not isinstance(fill, list):
        return errors

    fill_names = {
        entry.get("name")
        for entry in fill
        if isinstance(entry, dict) and isinstance(entry.get("name"), str)
    }
    for name, value in offsets.items():
        if isinstance(value, str) and value.lower() == "0x0" and name not in fill_names:
            errors.append(f"offsets.{name}: 0x0 offset needs a matching fill entry")
    return errors


def validate_config(data: object) -> list[str]:
    """Validate a config manifest."""
    return schema_errors(data, CONFIG_SCHEMA)


def main() -> int:
    errors: list[str] = []
    checks = (
        ("offsets", OFFSETS_EXAMPLE, validate_offsets),
        ("config", CONFIG_EXAMPLE, validate_config),
    )
    for label, path, validate in checks:
        try:
            data = load_json(path)
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{label}: cannot read {path}: {exc}")
            continue
        for error in validate(data):
            errors.append(f"{label} {error}")

    if errors:
        print(f"example validation failed ({len(errors)} issue(s)):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("offset and config examples passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
