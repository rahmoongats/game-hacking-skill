#!/usr/bin/env python3
"""Validate the game-hacking skill package.

The package is documentation plus JSON, so this checks the parts that can be
verified without an agent: frontmatter, referenced files, eval schema, and
repository metadata. Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME = "game-hacking"
DESCRIPTION_LIMIT = 1024
BODY_LINE_LIMIT = 500
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")

REQUIRED_FILES = (
    "SKILL.md",
    "README.md",
    "LICENSE",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str]:
    """Return the top-level YAML keys from a SKILL.md frontmatter block."""
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    if end == -1:
        return {}
    data: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line or line[0].isspace() or ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip("\"'")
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

    if data.get("skill_name") != SKILL_NAME:
        errors.append("evals.json skill_name does not match the skill")

    evals = data.get("evals")
    if not isinstance(evals, list) or not evals:
        return errors + ["evals.json has no evals"]

    seen_ids: set[int] = set()
    seen_names: set[str] = set()
    for index, item in enumerate(evals):
        if not isinstance(item, dict):
            errors.append(f"eval[{index}] is not an object")
            continue
        eval_id = item.get("id")
        if not isinstance(eval_id, int) or eval_id in seen_ids:
            errors.append(f"eval[{index}] id missing or duplicated")
        else:
            seen_ids.add(eval_id)
        name = item.get("name")
        if not isinstance(name, str) or not name.strip() or name in seen_names:
            errors.append(f"eval[{index}] name missing or duplicated")
        else:
            seen_names.add(name)
        for field in ("prompt", "expected_output"):
            value = item.get(field)
            if not isinstance(value, str) or len(value.strip()) < 10:
                errors.append(f"eval[{index}] {field} missing or too short")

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
    meta = parse_frontmatter(skill_text)

    if meta.get("name") != SKILL_NAME:
        errors.append(f"SKILL.md name must be {SKILL_NAME}")
    description = meta.get("description", "")
    if not description:
        errors.append("SKILL.md description missing")
    elif len(description) > DESCRIPTION_LIMIT:
        errors.append(f"SKILL.md description exceeds {DESCRIPTION_LIMIT} characters")
    if not re.search(r'(?m)^\s{2}version:\s*"?\d+\.\d+\.\d+"?\s*$', skill_text):
        errors.append("SKILL.md metadata.version missing or not semver")
    if len(skill_text.splitlines()) > BODY_LINE_LIMIT:
        errors.append(f"SKILL.md exceeds {BODY_LINE_LIMIT} lines")

    refs = referenced_files(skill_text)
    if not refs:
        errors.append("SKILL.md links no references/*.md files")
    for rel in sorted(refs):
        path = ROOT / rel
        if not path.is_file():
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
            if not (ROOT / target).exists():
                errors.append(f"README link target missing: {target}")

    for rel in ["SKILL.md", *sorted(refs)]:
        path = ROOT / rel
        if not path.is_file():
            continue
        text = read(path)
        if "TODO" in text:
            errors.append(f"{rel} contains TODO")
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
