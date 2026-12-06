#!/usr/bin/env python3
"""Validate the game-hacking skill package.

The package is documentation plus JSON and one compiled example, so this
checks the parts that can be verified without an agent: frontmatter, referenced
files, eval manifest, and repository metadata. The separate
`scripts/validate_offsets.py` validates the JSON examples. Standard library
only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME = "game-hacking"
DESCRIPTION_LIMIT = 1024
BODY_LINE_LIMIT = 500
EVAL_FIELDS = ("id", "name", "prompt", "expected_output")
EVAL_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
STUB_MARKER = re.compile(
    r"(?im)^\s*(?:#+|//+|/\*+|\*+|<!--)?\s*"
    r"(TODO|FIXME|TBD|XXX|WIP|PLACEHOLDER|STUB|coming soon)\b"
)

REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "schema/offsets.schema.json",
    "schema/config.schema.json",
    "examples/offsets/offsets.example.json",
    "examples/config/config.example.json",
    "scripts/validate_offsets.py",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def resolve_inside(rel: str) -> Path | None:
    """Resolve rel under ROOT, or return None when it escapes the repository."""
    root = ROOT.resolve()
    resolved = (root / rel).resolve()
    if not resolved.is_relative_to(root):
        return None
    return resolved


def duplicate_keys(node: Any) -> list[str]:
    """Return duplicate mapping keys in a composed YAML node tree."""
    found: list[str] = []
    if isinstance(node, yaml.MappingNode):
        seen: set[str] = set()
        for key_node, value_node in node.value:
            key = getattr(key_node, "value", None)
            if isinstance(key, str):
                if key in seen:
                    found.append(key)
                seen.add(key)
            found.extend(duplicate_keys(value_node))
    elif isinstance(node, yaml.SequenceNode):
        for child in node.value:
            found.extend(duplicate_keys(child))
    return found


def parse_frontmatter(text: str) -> dict[str, Any]:
    """Parse a SKILL.md frontmatter block with YAML safe loading.

    Duplicate mapping keys are rejected because a silent last-wins parse would
    hide a broken contract.
    """
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    raw = text[4:end]
    try:
        data = yaml.safe_load(raw)
        duplicates = duplicate_keys(yaml.compose(raw))
    except yaml.YAMLError as exc:
        raise ValueError(str(exc)) from exc
    if duplicates:
        raise ValueError(f"duplicate key: {duplicates[0]}")
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a mapping")
    return data


def referenced_files(skill_text: str) -> set[str]:
    """Return every references/*.md path mentioned in SKILL.md."""
    return set(re.findall(r"`(references/[^`]+\.md)`", skill_text))


def validate_evals() -> list[str]:
    errors: list[str] = []
    path = ROOT / "evals" / "evals.json"
    if not path.is_file():
        return ["evals/evals.json missing"]

    try:
        data = json.loads(read(path))
    except json.JSONDecodeError as exc:
        return [f"evals/evals.json is not valid JSON: {exc}"]

    if not isinstance(data, dict):
        return ["evals/evals.json must contain a JSON object"]
    if data.get("skill_name") != SKILL_NAME:
        errors.append(f"evals/evals.json skill_name must be {SKILL_NAME}")

    items = data.get("evals")
    if not isinstance(items, list) or not items:
        return [*errors, "evals/evals.json evals must be a non-empty array"]

    seen_ids: set[int] = set()
    seen_names: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"evals/evals.json eval[{index}] must be an object")
            continue

        extra = sorted(set(item) - set(EVAL_FIELDS))
        if extra:
            errors.append(
                f"evals/evals.json eval[{index}] has unknown field(s): {', '.join(extra)}"
            )
        missing = [field for field in EVAL_FIELDS if field not in item]
        if missing:
            errors.append(f"evals/evals.json eval[{index}] missing field(s): {', '.join(missing)}")
            continue

        eval_id = item["id"]
        if not isinstance(eval_id, int) or isinstance(eval_id, bool) or eval_id in seen_ids:
            errors.append(f"evals/evals.json eval[{index}] id must be unique")
        else:
            seen_ids.add(eval_id)

        name = item["name"]
        if not isinstance(name, str) or not EVAL_NAME.fullmatch(name) or name in seen_names:
            errors.append(f"evals/evals.json eval[{index}] name must be a unique slug")
        else:
            seen_names.add(name)

        prompt = item["prompt"]
        expected = item["expected_output"]
        if not isinstance(prompt, str) or len(prompt.strip()) < 10:
            errors.append(f"evals/evals.json eval[{index}] prompt is too short")
        if not isinstance(expected, str) or len(expected.strip()) < 10:
            errors.append(f"evals/evals.json eval[{index}] expected_output is too short")

    return errors


def validate() -> list[str]:
    errors: list[str] = []

    for rel in REQUIRED_FILES:
        if not (ROOT / rel).is_file():
            errors.append(f"missing {rel}")

    skill_path = ROOT / "SKILL.md"
    if not skill_path.is_file():
        return errors

    skill_text = read(skill_path)
    try:
        meta = parse_frontmatter(skill_text)
    except ValueError as exc:
        errors.append(f"SKILL.md frontmatter is invalid YAML: {exc}")
        meta = {}

    if meta.get("name") != SKILL_NAME:
        errors.append(f"SKILL.md name must be {SKILL_NAME}")
    raw_description = meta.get("description")
    description = raw_description if isinstance(raw_description, str) else ""
    if not description:
        errors.append("SKILL.md description missing")
    elif len(description) > DESCRIPTION_LIMIT:
        errors.append(f"SKILL.md description exceeds {DESCRIPTION_LIMIT} characters")
    metadata = meta.get("metadata")
    version = metadata.get("version") if isinstance(metadata, dict) else None
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append("SKILL.md metadata.version missing or not semver")
    parts = skill_text.split("---", 2)
    body = parts[2] if len(parts) == 3 else skill_text
    if len(body.splitlines()) > BODY_LINE_LIMIT:
        errors.append(f"SKILL.md body exceeds {BODY_LINE_LIMIT} lines")

    refs = referenced_files(skill_text)
    if not refs:
        errors.append("SKILL.md links no references/*.md files")
    for rel in sorted(refs):
        path = resolve_inside(rel)
        if path is None:
            errors.append(f"SKILL.md reference escapes the repository: {rel}")
        elif not path.is_file():
            errors.append(f"SKILL.md references missing file: {rel}")
        elif not read(path).startswith("# "):
            errors.append(f"{rel} must start with an H1 heading")

    reference_dir = ROOT / "references"
    if reference_dir.is_dir():
        for path in sorted(reference_dir.glob("*.md")):
            rel = path.relative_to(ROOT).as_posix()
            if rel not in refs:
                errors.append(f"{rel} is not linked from SKILL.md")

    errors.extend(validate_evals())

    license_path = ROOT / "LICENSE"
    if license_path.is_file() and "MIT License" not in read(license_path):
        errors.append("LICENSE is not the MIT license text")

    readme_path = ROOT / "README.md"
    if readme_path.is_file():
        readme = read(readme_path)
        for target in re.findall(r"\]\(([^)\s]+)\)", readme):
            if target.startswith(("#", "http://", "https://", "mailto:")):
                continue
            resolved = resolve_inside(target)
            if resolved is None:
                errors.append(f"README link target escapes the repository: {target}")
            elif not resolved.exists():
                errors.append(f"README link target missing: {target}")

    for rel in ["SKILL.md", *sorted(refs)]:
        path = resolve_inside(rel)
        if path is None or not path.is_file():
            continue
        text = read(path)
        for match in STUB_MARKER.finditer(text):
            errors.append(f"{rel} contains {match.group(1)}")
        if "left as an exercise" in text.lower():
            errors.append(f"{rel} contains a stub marker")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        print(f"skill validation failed ({len(errors)} issue(s)):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print(f"skill validation passed: {SKILL_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
