"""Tests for the game-hacking skill package."""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "validate_skill.py"
SPEC = importlib.util.spec_from_file_location("validate_skill", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {MODULE_PATH}")
validate_skill: Any = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_skill)


class SkillPackageTest(unittest.TestCase):
    def test_validation_passes(self) -> None:
        self.assertEqual(validate_skill.validate(), [])

    def test_frontmatter_contract(self) -> None:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), "SKILL.md must start with frontmatter")
        end = text.find("\n---", 4)
        self.assertNotEqual(end, -1, "frontmatter must be closed")
        meta = yaml.safe_load(text[4:end])
        self.assertIsInstance(meta, dict)
        self.assertEqual(meta.get("name"), "game-hacking")
        description = meta.get("description")
        self.assertIsInstance(description, str)
        self.assertLessEqual(len(description), 1024)
        metadata = meta.get("metadata")
        self.assertIsInstance(metadata, dict)
        self.assertRegex(metadata.get("version", ""), r"^\d+\.\d+\.\d+$")

    def test_evals_are_well_formed(self) -> None:
        data = json.loads((ROOT / "evals" / "evals.json").read_text(encoding="utf-8"))
        self.assertEqual(data["skill_name"], "game-hacking")
        self.assertGreaterEqual(len(data["evals"]), 3)
        ids = [item["id"] for item in data["evals"]]
        names = [item["name"] for item in data["evals"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(names), len(set(names)))

    def test_references_are_linked_and_readable(self) -> None:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        linked = set(re.findall(r"`(references/[^`]+\.md)`", text))
        present = {f"references/{path.name}" for path in (ROOT / "references").glob("*.md")}
        self.assertEqual(linked, present)
        for rel in sorted(linked):
            body = (ROOT / rel).read_text(encoding="utf-8")
            self.assertTrue(body.startswith("# "), rel)

    def test_readme_local_links_exist(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)\s]+)\)", readme):
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            self.assertTrue((ROOT / target).exists(), target)


if __name__ == "__main__":
    unittest.main()
