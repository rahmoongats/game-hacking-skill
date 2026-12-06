"""Negative tests for the package validator."""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "validate_skill.py"
SPEC = importlib.util.spec_from_file_location("validate_skill", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {MODULE_PATH}")
validate_skill: Any = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_skill)

SKILL_MD = """\
---
name: game-hacking
description: test skill package
metadata:
  version: "1.0.0"
---

# Test skill

`references/engines.md`
"""

EVALS_JSON = {
    "skill_name": "game-hacking",
    "evals": [
        {
            "id": 1,
            "name": "sample",
            "prompt": "A prompt long enough to pass the schema.",
            "expected_output": "An expected output long enough to pass.",
        }
    ],
}

FOLDED_SKILL_MD = """\
---
name: game-hacking
description: >
  folded description
  across two lines
metadata:
  version: "1.0.0"
---

# Test skill

`references/engines.md`
"""

OFFSETS_JSON = {
    "game": "Example Game",
    "build": "example-build-0000",
    "dumper": "ExampleDumper 1.0",
    "date": "1970-01-01",
    "module": "client.dll",
    "offsets": {"dwEntityList": "0x0"},
    "fill": [
        {
            "name": "dwEntityList",
            "recipe": "FILL: run the dumper entity-list routine",
            "source": "FILL: dumper repository and command",
        }
    ],
}

CONFIG_JSON = {
    "schema_version": 1,
    "features": {"esp": True},
    "hotkeys": {"menu": "INSERT"},
    "menu": {"tabs": ["ESP"], "theme": "dark"},
}


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, data: object) -> None:
    write_text(path, json.dumps(data, indent=2) + "\n")


def make_package(root: Path) -> None:
    write_text(root / "SKILL.md", SKILL_MD)
    write_text(root / "README.md", "# Test\n\n[MIT](LICENSE)\n")
    write_text(root / "LICENSE", "MIT License\n")
    for name in ("CONTRIBUTING.md", "SECURITY.md", "CHANGELOG.md"):
        write_text(root / name, f"# {name}\n")
    write_text(root / "references" / "engines.md", "# Engines\n")
    write_json(root / "evals" / "evals.json", EVALS_JSON)
    write_json(root / "examples" / "offsets" / "offsets.example.json", OFFSETS_JSON)
    write_json(root / "examples" / "config" / "config.example.json", CONFIG_JSON)
    for rel in (
        "schema/offsets.schema.json",
        "schema/config.schema.json",
        "scripts/validate_offsets.py",
    ):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)


def edit_manifest(root: Path, change: Callable[[dict[str, Any]], None]) -> None:
    path = root / "evals" / "evals.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    write_json(path, data)


def duplicate_eval(
    data: dict[str, Any], *, name: str | None = None, eval_id: int | None = None
) -> None:
    evals = data["evals"]
    assert isinstance(evals, list)
    second = copy.deepcopy(evals[0])
    if name is not None:
        second["name"] = name
    if eval_id is not None:
        second["id"] = eval_id
    evals.append(second)


def append_text(path: Path, text: str) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text)


def add_marker(marker: str) -> Callable[[Path], None]:
    def mutate(root: Path) -> None:
        append_text(root / "references" / "engines.md", f"{marker}\n")

    return mutate


def add_traversal(root: Path) -> None:
    (root.parent / "outside.md").write_text("# Outside\n", encoding="utf-8")
    write_text(
        root / "SKILL.md",
        SKILL_MD.replace("`references/engines.md`", "`references/../../outside.md`"),
    )


def overlong_description(root: Path) -> None:
    write_text(
        root / "SKILL.md",
        SKILL_MD.replace("description: test skill package", "description: " + "x" * 1100),
    )


class ValidatorErrorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "pkg"
        make_package(self.root)
        self.original_root = validate_skill.ROOT
        validate_skill.ROOT = self.root
        self.addCleanup(self._restore_root)

    def _restore_root(self) -> None:
        validate_skill.ROOT = self.original_root

    def errors(self) -> list[str]:
        return validate_skill.validate()

    def fresh_package(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "pkg"
        make_package(root)
        validate_skill.ROOT = root
        return root

    def run_main(self) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = validate_skill.main()
        return code, stdout.getvalue(), stderr.getvalue()

    def test_baseline_package_passes(self) -> None:
        self.assertEqual(self.errors(), [])
        code, stdout, stderr = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("skill validation passed", stdout)
        self.assertEqual(stderr, "")

    def test_folded_description_is_accepted(self) -> None:
        write_text(self.root / "SKILL.md", FOLDED_SKILL_MD)
        self.assertEqual(self.errors(), [])

    def test_error_table_and_main_exit(self) -> None:
        cases: list[tuple[str, Callable[[Path], None], str]] = [
            (
                "missing SKILL.md",
                lambda root: (root / "SKILL.md").unlink(),
                "missing SKILL.md",
            ),
            (
                "wrong name",
                lambda root: write_text(
                    root / "SKILL.md",
                    SKILL_MD.replace("name: game-hacking", "name: other-skill"),
                ),
                "SKILL.md name must be game-hacking",
            ),
            (
                "missing description",
                lambda root: write_text(
                    root / "SKILL.md",
                    SKILL_MD.replace("description: test skill package\n", ""),
                ),
                "SKILL.md description missing",
            ),
            ("overlong description", overlong_description, "description exceeds"),
            (
                "invalid semver",
                lambda root: write_text(
                    root / "SKILL.md",
                    SKILL_MD.replace('version: "1.0.0"', 'version: "1.0"'),
                ),
                "metadata.version missing or not semver",
            ),
            (
                "invalid YAML",
                lambda root: write_text(
                    root / "SKILL.md",
                    "---\nname: game-hacking\ndescription: [unclosed\n---\n",
                ),
                "frontmatter is invalid YAML",
            ),
            (
                "duplicate frontmatter key",
                lambda root: write_text(
                    root / "SKILL.md",
                    SKILL_MD.replace("name: game-hacking", "name: game-hacking\nname: other-skill"),
                ),
                "duplicate key: name",
            ),
            (
                "over 500 lines",
                lambda root: write_text(root / "SKILL.md", SKILL_MD + "\n" + "line\n" * 501),
                "SKILL.md body exceeds 500 lines",
            ),
            (
                "missing reference",
                lambda root: (root / "references" / "engines.md").unlink(),
                "references missing file: references/engines.md",
            ),
            (
                "unlinked reference",
                lambda root: write_text(root / "references" / "extra.md", "# Extra\n"),
                "references/extra.md is not linked from SKILL.md",
            ),
            (
                "non-H1 reference",
                lambda root: write_text(root / "references" / "engines.md", "no heading\n"),
                "must start with an H1 heading",
            ),
            (
                "invalid eval JSON",
                lambda root: write_text(root / "evals" / "evals.json", "{"),
                "is not valid JSON",
            ),
            (
                "wrong skill_name",
                lambda root: edit_manifest(root, lambda data: data.update(skill_name="other")),
                "skill_name must be game-hacking",
            ),
            (
                "empty evals",
                lambda root: edit_manifest(root, lambda data: data.update(evals=[])),
                "evals must be a non-empty array",
            ),
            (
                "non-dict eval",
                lambda root: edit_manifest(root, lambda data: data.update(evals=["bad"])),
                "must be an object",
            ),
            (
                "duplicate id",
                lambda root: edit_manifest(root, lambda data: duplicate_eval(data, name="second")),
                "eval[1] id must be unique",
            ),
            (
                "duplicate name",
                lambda root: edit_manifest(root, lambda data: duplicate_eval(data, eval_id=2)),
                "eval[1] name must be a unique slug",
            ),
            (
                "short prompt",
                lambda root: edit_manifest(
                    root, lambda data: data["evals"][0].update(prompt="short")
                ),
                "eval[0] prompt is too short",
            ),
            (
                "short expected output",
                lambda root: edit_manifest(
                    root,
                    lambda data: data["evals"][0].update(expected_output="short"),
                ),
                "eval[0] expected_output is too short",
            ),
            (
                "missing LICENSE",
                lambda root: (root / "LICENSE").unlink(),
                "missing LICENSE",
            ),
            (
                "non-MIT LICENSE",
                lambda root: write_text(root / "LICENSE", "All rights reserved.\n"),
                "LICENSE is not the MIT license text",
            ),
            (
                "broken README link",
                lambda root: append_text(root / "README.md", "[missing](missing.md)\n"),
                "README link target missing: missing.md",
            ),
            ("TODO marker", add_marker("TODO"), "contains TODO"),
            ("FIXME marker", add_marker("FIXME"), "contains FIXME"),
            ("TBD marker", add_marker("TBD"), "contains TBD"),
            ("XXX marker", add_marker("XXX"), "contains XXX"),
            ("WIP marker", add_marker("WIP"), "contains WIP"),
            ("PLACEHOLDER marker", add_marker("PLACEHOLDER"), "contains PLACEHOLDER"),
            ("STUB marker", add_marker("STUB"), "contains STUB"),
            ("coming soon marker", add_marker("coming soon"), "contains coming soon"),
            (
                "path traversal",
                add_traversal,
                "reference escapes the repository",
            ),
        ]

        for label, mutate, expected in cases:
            with self.subTest(label):
                root = self.fresh_package()
                mutate(root)
                errors = self.errors()
                self.assertTrue(any(expected in error for error in errors), (label, errors))
                code, _, stderr = self.run_main()
                self.assertEqual(code, 1, label)
                self.assertIn(expected, stderr)

    def test_missing_required_file(self) -> None:
        (self.root / "CHANGELOG.md").unlink()
        self.assertIn("missing CHANGELOG.md", self.errors())

    def test_bad_frontmatter_name_and_version(self) -> None:
        write_text(
            self.root / "SKILL.md",
            SKILL_MD.replace("name: game-hacking", "name: other-skill").replace(
                'version: "1.0.0"', 'version: "1.0"'
            ),
        )
        errors = self.errors()
        self.assertTrue(any("SKILL.md name must be game-hacking" in e for e in errors))
        self.assertTrue(any("metadata.version" in e for e in errors))

    def test_reference_without_h1(self) -> None:
        write_text(self.root / "references" / "engines.md", "no heading\n")
        self.assertTrue(any("must start with an H1 heading" in error for error in self.errors()))

    def test_unlinked_reference(self) -> None:
        write_text(self.root / "references" / "extra.md", "# Extra\n")
        self.assertTrue(
            any(
                "references/extra.md is not linked from SKILL.md" in error
                for error in self.errors()
            )
        )

    def test_eval_extra_field(self) -> None:
        manifest = json.loads((self.root / "evals" / "evals.json").read_text(encoding="utf-8"))
        manifest["evals"][0]["notes"] = []
        write_json(self.root / "evals" / "evals.json", manifest)
        errors = self.errors()
        self.assertTrue(
            any("evals/evals.json" in error and "notes" in error for error in errors),
            errors,
        )

    def test_eval_duplicate_ids(self) -> None:
        manifest = json.loads((self.root / "evals" / "evals.json").read_text(encoding="utf-8"))
        second = dict(manifest["evals"][0])
        second["name"] = "second"
        manifest["evals"].append(second)
        write_json(self.root / "evals" / "evals.json", manifest)
        self.assertIn("evals/evals.json eval[1] id must be unique", self.errors())

    def test_todo_marker(self) -> None:
        with (self.root / "references" / "engines.md").open("a", encoding="utf-8") as fh:
            fh.write("TODO\n")
        self.assertIn("references/engines.md contains TODO", self.errors())

    def test_stub_words_in_prose_are_allowed(self) -> None:
        append_text(
            self.root / "references" / "engines.md",
            "No stubs are allowed in this file.\n",
        )
        self.assertEqual(self.errors(), [])

    def test_license_text(self) -> None:
        write_text(self.root / "LICENSE", "All rights reserved.\n")
        self.assertIn("LICENSE is not the MIT license text", self.errors())


if __name__ == "__main__":
    unittest.main()
