"""Tests for the offset and config example validator."""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "validate_offsets.py"
SPEC = importlib.util.spec_from_file_location("validate_offsets", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {MODULE_PATH}")
validate_offsets = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = validate_offsets
SPEC.loader.exec_module(validate_offsets)


def load_example(relative: str) -> dict[str, object]:
    text = (ROOT / relative).read_text(encoding="utf-8")
    return json.loads(text)


def offsets_example() -> dict[str, object]:
    return load_example("examples/offsets/offsets.example.json")


def config_example() -> dict[str, object]:
    return load_example("examples/config/config.example.json")


class OffsetExampleTest(unittest.TestCase):
    def test_examples_pass(self) -> None:
        self.assertEqual(validate_offsets.validate_offsets(offsets_example()), [])
        self.assertEqual(validate_offsets.validate_config(config_example()), [])

    def test_missing_required_key(self) -> None:
        data = copy.deepcopy(offsets_example())
        del data["dumper"]
        errors = validate_offsets.validate_offsets(data)
        self.assertTrue(any("dumper" in error for error in errors), errors)

    def test_non_hex_offset(self) -> None:
        data = copy.deepcopy(offsets_example())
        offsets = data["offsets"]
        assert isinstance(offsets, dict)
        offsets["dwEntityList"] = "0xZZ"
        errors = validate_offsets.validate_offsets(data)
        self.assertTrue(any("offsets.dwEntityList" in error for error in errors), errors)

    def test_unprovenanced_zero_offset(self) -> None:
        data = copy.deepcopy(offsets_example())
        fill = data["fill"]
        assert isinstance(fill, list)
        data["fill"] = [entry for entry in fill if entry.get("name") != "dwEntityList"]
        self.assertIn(
            "offsets.dwEntityList: 0x0 offset needs a matching fill entry",
            validate_offsets.validate_offsets(data),
        )

    def test_config_requires_schema_version(self) -> None:
        data = copy.deepcopy(config_example())
        del data["schema_version"]
        errors = validate_offsets.validate_config(data)
        self.assertTrue(any("schema_version" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
