# Contributing

Thanks for improving the skill. Keep it engine-agnostic and evidence-based.
This project follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Scope

- One game may appear as an example only; no title-specific defaults, offsets,
  or menus belong in the shared workflow.
- Reference material goes in `references/`, linked from `SKILL.md`. Keep
  `SKILL.md` under 500 lines and put depth in the reference files.
- The skill ships methodology and symbolic offsets. It does not ship cheat
  binaries or live offsets.

## Offsets

- Every value is either symbolic, taken from a named dumper with a build/date
  comment, or marked `// FILL:` with the exact recipe.
- If you did not run the dump, mark the value as a sample or leave it `0`.
  A plausible-looking number with a fabricated build stamp is a bug.
- Structural constants (array internals, chunk sizes) may be stated, but say
  "verify" when a build can change them.

## Style

- Imperative English, short sentences, no filler.
- One offsets block per project; no magic numbers in logic.
- Code examples must be complete enough to compile or run in context. A
  deliberate fragment must start with `// fragment: not standalone` and name
  the missing includes/types. Mark platform assumptions (Windows, MSVC, D3D11)
  explicitly.
- Keep anti-cheat notes factual: sensor, artifact, consequence. No moralizing.

## Validation

Run all checks before opening a pull request:

```bash
python -m pip install -r requirements-dev.txt
ruff check scripts tests
python scripts/validate_skill.py
python -m unittest discover -s tests -v
```

Optional, if you have pre-commit installed:

```bash
pre-commit run --all-files
```

The `Makefile` wraps the same commands: `make validate`, `make test`,
`make lint`, `make evals`, and `make examples`.

## Pull request checklist

- [ ] `SKILL.md` frontmatter still has `name`, `description`, and a semver
      `metadata.version`.
- [ ] New references are linked from `SKILL.md` and start with an H1.
- [ ] Offsets are symbolic, sourced, or `// FILL:`; no fabricated values.
- [ ] `evals/evals.json` still parses and keeps unique ids/names.
- [ ] Validator and tests pass.
- [ ] `CHANGELOG.md` has an entry under `Unreleased` for user-visible changes.
