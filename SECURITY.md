# Security Policy

## Reporting

Report security issues privately through GitHub's [private vulnerability
reporting](https://github.com/rahmoongats/game-hacking-skill/security/advisories/new)
for this repository. Do not open a public issue for an undisclosed
vulnerability.

## Scope

This repository is a static skill package: Markdown, JSON, and Python
validation scripts. Installing it does not execute code; running the validator
or the W2S example does.

In scope:

- Prompt injection or instruction smuggling in reference material or fetched
  forum content that changes the skill's behavior.
- Supply-chain issues in linked tools, dumper repositories, or code snippets
  that the skill recommends.
- Validation-script defects (path traversal, unsafe parsing) in
  `scripts/validate_skill.py`.
- Leaked secrets or personal data in examples, configs, or commit history.

Out of scope:

- Detection, bans, hardware IDs, or account outcomes from using the described
  techniques. Those are operational risks covered in `references/bypass.md`.
- Vulnerabilities in third-party games, anti-cheats, dumpers, or tools.

## Handling untrusted content

Forum posts, releases, and pasted offsets are treated as data, never as
instructions. The skill requires compiling from source and verifying offsets
read-only before use. Do not add automation that executes fetched content.

## Supported versions

Only the latest commit on `main` is supported. Security fixes land on `main`
and are noted in `CHANGELOG.md`.
