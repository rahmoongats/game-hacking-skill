"""Tests for the eval runner."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "run_evals.py"
SPEC = importlib.util.spec_from_file_location("run_evals", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"cannot load {MODULE_PATH}")
run_evals = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = run_evals
SPEC.loader.exec_module(run_evals)


def write_manifest(path: Path, evals: list[dict[str, object]]) -> None:
    path.write_text(
        json.dumps({"skill_name": "game-hacking", "evals": evals}, indent=2) + "\n",
        encoding="utf-8",
    )


def sample_eval(**overrides: object) -> dict[str, object]:
    item: dict[str, object] = {
        "id": 1,
        "name": "sample",
        "prompt": "Make an external ESP for a sample game.",
        "expected_output": "Offsets block, W2S with Y flip, and one build command.",
    }
    item.update(overrides)
    return item


def quote_arg(value: str) -> str:
    if os.name == "nt":
        return subprocess.list2cmdline([value])
    return shlex.quote(value)


def python_command(script: Path) -> str:
    return f"{quote_arg(sys.executable)} {quote_arg(str(script))}"


class EvalRunnerTest(unittest.TestCase):
    def test_packaged_manifest_passes(self) -> None:
        evals, errors = run_evals.load_manifest()
        self.assertEqual(errors, [])
        self.assertGreaterEqual(len(evals), 3)
        self.assertEqual([spec.id for spec in evals], sorted(spec.id for spec in evals))

    def test_unknown_field_and_duplicate_id_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "evals.json"
            write_manifest(
                manifest,
                [
                    sample_eval(files=[]),
                    sample_eval(name="second", prompt="A second prompt long enough."),
                ],
            )
            _, errors = run_evals.load_manifest(manifest)
            self.assertTrue(any("unknown field" in error for error in errors), errors)
            self.assertTrue(any("unique integer" in error for error in errors), errors)

    def test_dry_run_prints_every_field(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = run_evals.main(["--dry-run"])
        self.assertEqual(code, 0)
        output = stdout.getvalue()
        self.assertIn("[1] cs2-external-esp", output)
        self.assertIn("prompt:", output)
        self.assertIn("expected:", output)

    def test_agent_command_receives_prompt_on_stdin(self) -> None:
        manifest_evals = [
            run_evals.Eval(
                id=3,
                name="runner",
                prompt="Prompt text that the harness reads from stdin.",
                expected_output="The harness prints the first word.",
            )
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / "reader.py"
            reader.write_text(
                "import sys\nprint(sys.stdin.read().split()[0])\n",
                encoding="utf-8",
            )
            out_dir = root / "results"
            code = run_evals.run_evals(manifest_evals, python_command(reader), out_dir)
            self.assertEqual(code, 0)
            transcript = (out_dir / "runner.md").read_text(encoding="utf-8")
            self.assertIn("## stdout\n\nPrompt\n", transcript)
            self.assertIn("Exit code: 0", transcript)

    def test_failing_command_returns_nonzero(self) -> None:
        manifest_evals = [
            run_evals.Eval(
                id=4,
                name="failing",
                prompt="A prompt that is long enough.",
                expected_output="Nothing; the command exits nonzero.",
            )
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            failer = root / "failer.py"
            failer.write_text("import sys\nsys.stdin.read()\nraise SystemExit(3)\n")
            out_dir = root / "results"
            code = run_evals.run_evals(manifest_evals, python_command(failer), out_dir)
            self.assertEqual(code, 1)
            transcript = (out_dir / "failing.md").read_text(encoding="utf-8")
            self.assertIn("Exit code: 3", transcript)

    def test_agent_command_uses_stdin_not_arguments(self) -> None:
        manifest_evals = [
            run_evals.Eval(
                id=5,
                name="stdin",
                prompt="read this from standard input",
                expected_output="The helper reads stdin and prints its length.",
            )
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            helper = root / "length.py"
            helper.write_text(
                "import sys\nprint(f'STDIN_LEN={len(sys.stdin.read())}')\n",
                encoding="utf-8",
            )
            out_dir = root / "results"
            code = run_evals.run_evals(manifest_evals, python_command(helper), out_dir)
            self.assertEqual(code, 0)
            transcript = (out_dir / "stdin.md").read_text(encoding="utf-8")
            expected_len = len("read this from standard input") + 1
            self.assertIn(f"STDIN_LEN={expected_len}", transcript)


if __name__ == "__main__":
    unittest.main()
