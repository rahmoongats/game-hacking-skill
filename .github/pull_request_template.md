## Summary

Describe the change and the problem it solves.

## Checklist

- [ ] `SKILL.md` frontmatter still has `name`, `description`, and a semver
      `metadata.version`.
- [ ] New references are linked from `SKILL.md` and start with an H1.
- [ ] Offsets are symbolic, sourced, or `// FILL:`; no fabricated values.
- [ ] `evals/evals.json` still parses and keeps unique ids/names.
- [ ] Validator and tests pass.
- [ ] `CHANGELOG.md` has an entry under `Unreleased` for user-visible changes.

## Validation

Paste the commands you ran and their results:

```text
python scripts/validate_skill.py
python scripts/validate_offsets.py
python scripts/run_evals.py --dry-run
python -m unittest discover -s tests -v
```

## Scope

- [ ] This change contains no live offsets, cheat binaries, drivers, or
      game-specific values.
- [ ] Kernel-AC guidance remains `BLOCKED: legal review`.
