#!/usr/bin/env python3
"""List, dry-run, or execute the skill's evaluation prompts.

`evals/evals.json` holds the prompt fixtures. `--dry-run` prints them for
review; `--agent-cmd` sends each prompt to an agent command on stdin and
stores one transcript per case under `evals/results/`. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "evals" / "evals.json"
SKILL_NAME = "game-hacking"
FIELDS = ("id", "name", "prompt", "expected_output")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
TIMEOUT_SECONDS = 300.0


@dataclass(frozen=True)
class Eval:
    id: int
    name: str
    prompt: str
    expected_output: str


def load_manifest(path: Path = MANIFEST) -> tuple[list[Eval], list[str]]:
    """Load evals.json and return (evals, errors). Evals is empty on error."""
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return [], [f"cannot read {path}: {exc}"]
    except json.JSONDecodeError as exc:
        return [], [f"{path} is not valid JSON: {exc}"]

    if not isinstance(data, dict):
        return [], [f"{path} must contain a JSON object"]
    if data.get("skill_name") != SKILL_NAME:
        errors.append(f"skill_name must be {SKILL_NAME}")
    items = data.get("evals")
    if not isinstance(items, list) or not items:
        return [], [*errors, "evals must be a non-empty array"]

    evals: list[Eval] = []
    seen_ids: set[int] = set()
    seen_names: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"eval[{index}] must be an object")
            continue
        extra = sorted(set(item) - set(FIELDS))
        if extra:
            errors.append(f"eval[{index}] has unknown field(s): {', '.join(extra)}")
        missing = [field for field in FIELDS if field not in item]
        if missing:
            errors.append(f"eval[{index}] missing field(s): {', '.join(missing)}")
            continue

        eval_id = item["id"]
        if not isinstance(eval_id, int) or isinstance(eval_id, bool) or eval_id in seen_ids:
            errors.append(f"eval[{index}] id must be a unique integer")
        else:
            seen_ids.add(eval_id)

        name = item["name"]
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or name in seen_names:
            errors.append(f"eval[{index}] name must be a unique slug")
        else:
            seen_names.add(name)

        prompt = item["prompt"]
        expected = item["expected_output"]
        if not isinstance(prompt, str) or len(prompt.strip()) < 10:
            errors.append(f"eval[{index}] prompt is missing or too short")
        if not isinstance(expected, str) or len(expected.strip()) < 10:
            errors.append(f"eval[{index}] expected_output is missing or too short")

        if (
            isinstance(eval_id, int)
            and not isinstance(eval_id, bool)
            and isinstance(name, str)
            and isinstance(prompt, str)
            and isinstance(expected, str)
        ):
            evals.append(Eval(eval_id, name, prompt, expected))

    if errors:
        return [], errors
    return sorted(evals, key=lambda spec: spec.id), []


def print_dry_run(evals: list[Eval]) -> None:
    """Print every eval field without running anything."""
    for spec in evals:
        print(f"[{spec.id}] {spec.name}")
        print(f"prompt: {spec.prompt}")
        print(f"expected: {spec.expected_output}")
        print()


def _output_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def run_eval(spec: Eval, command: str, out_dir: Path) -> dict[str, object]:
    """Run one eval with the prompt on stdin and write its transcript."""
    out_dir.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    timed_out = False
    exit_code: int | None = None
    stdout = ""
    stderr = ""
    try:
        completed = subprocess.run(
            command,
            shell=True,
            check=False,
            input=spec.prompt + "\n",
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS,
        )
        exit_code = completed.returncode
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = _output_text(exc.stdout)
        stderr = _output_text(exc.stderr)
    duration = time.monotonic() - started

    result_path = out_dir / f"{spec.name}.md"
    body = (
        f"# {spec.id}: {spec.name}\n\n"
        f"Command: `{command}`\n\n"
        f"Exit code: {'timeout' if timed_out else exit_code}\n\n"
        f"Duration: {duration:.2f}s\n\n"
        f"## Prompt\n\n{spec.prompt.strip()}\n\n"
        f"## Expected output\n\n{spec.expected_output.strip()}\n\n"
        f"## stdout\n\n{stdout or '(empty)'}\n\n"
        f"## stderr\n\n{stderr or '(empty)'}\n"
    )
    result_path.write_text(body, encoding="utf-8")

    return {
        "id": spec.id,
        "name": spec.name,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_seconds": round(duration, 3),
        "result": result_path.as_posix(),
    }


def run_evals(evals: list[Eval], command: str, out_dir: Path) -> int:
    """Run every eval and return nonzero if any command failed."""
    failed = False
    for spec in evals:
        result = run_eval(spec, command, out_dir)
        status = "timeout" if result["timed_out"] else f"exit {result['exit_code']}"
        print(f"{spec.id} {spec.name}: {status} ({result['duration_seconds']}s)")
        if result["timed_out"] or result["exit_code"] != 0:
            failed = True
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="List, dry-run, or execute the skill's eval prompts."
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="list eval ids and names")
    mode.add_argument(
        "--dry-run", action="store_true", help="print every prompt and expected output"
    )
    mode.add_argument(
        "--agent-cmd",
        metavar="CMD",
        help="shell command that reads the prompt on stdin",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "evals" / "results",
        help="transcript directory (default: evals/results)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    evals, errors = load_manifest()
    if errors:
        print(f"eval manifest failed ({len(errors)} issue(s)):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    if args.list:
        for spec in evals:
            print(f"{spec.id}\t{spec.name}")
        return 0
    if args.dry_run:
        print_dry_run(evals)
        return 0
    if not args.agent_cmd.strip():
        parser.error("--agent-cmd must not be empty")
    return run_evals(evals, args.agent_cmd, args.out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
