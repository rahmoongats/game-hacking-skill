# game-hacking

[![CI](https://github.com/rahmoongats/game-hacking-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/rahmoongats/game-hacking-skill/actions/workflows/ci.yml)
[![Release: unreleased](https://img.shields.io/badge/release-unreleased-orange)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/agent-skill-blue)](SKILL.md)

An agent skill for game cheat development on the engine families this package
documents: Source 2, Source 1/GoldSrc, Unity Mono/il2cpp, Unreal UE4/UE5, and
custom engines through a Cheat Engine fallback. It turns "make an ESP for
`<game>`" into a structured engineering workflow: identify the engine and
anti-cheat, research the current build, obtain or validate offsets, choose a
read path that fits the AC, then ship complete code.

CS2 and Rust appear only as engine examples (Source 2 and Unity il2cpp).
Everything else is driven by recon and research.

## Contents

- [Overview](#overview)
- [Capabilities](#capabilities)
- [Coverage](#coverage)
- [Requirements](#requirements)
- [Install](#install)
- [Usage](#usage)
- [How it works](#how-it-works)
- [Repository layout](#repository-layout)
- [Validation](#validation)
- [Compatibility](#compatibility)
- [Design principles](#design-principles)
- [Troubleshooting](#troubleshooting)
- [Versioning](#versioning)
- [Changelog](CHANGELOG.md)
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)
- [Legal and risk](#legal-and-risk)

## Overview

The skill is a portable package for AI coding agents that load `SKILL.md`
metadata: OpenCode, Claude Code, and other harnesses that support the skill
format. It is intentionally not a cheat loader and not a single-game tutorial.

What it provides:

- A fixed workflow from recon to a built deliverable.
- Engine-specific pointer chains, projection math, and feature notes.
- A source map for the communities and dumper repositories that publish
  current offsets.
- Anti-cheat-aware access-path selection instead of one-size-fits-all
  injection.
- A delivery contract: complete files, one offsets block, a menu, config,
  hotkeys, and one build command.

What it does not provide:

- Live offsets. Values move every patch; the skill names the dumper and the
  recipe, and marks unresolved values `// FILL:`.
- Cheat binaries, loaders, or drivers.
- A guarantee that a technique survives a given anti-cheat. Detection is an
  operational outcome, not a property of the document.

## Capabilities

| Area | Coverage |
| --- | --- |
| Recon | engine and build identification, AC mapping, online/offline mode, patch cadence, existing mod loaders |
| Research | UnknownCheats, GuidedHacking, MPGH, OwnedCore, FearlessRevolution, Cheat Engine forums, Xentax/ZenHAX, kernel/reversing sites, public dumper repositories, query recipes, freshness rules |
| Engines | Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp, Unreal UE4/UE5, custom engines with a Cheat Engine fallback |
| Offsets | one namespaced block or hot JSON, dumper provenance, signature scans for per-patch movers, actionable `// FILL:` markers |
| Projection | row-major D3D, Unreal camera POV, Unity column-major, runtime calibration when the matrix convention is unknown |
| Features | ESP (box/skeleton/health/name/distance/team), aimbot, triggerbot, recoil, radar, trainers and save editors |
| Anti-cheat | VAC/VAC Live, EAC, BattlEye, Vanguard, Ricochet, FACEIT/ESEA, mhyprot/ACE/GameGuard; access-path tradeoffs for external, internal, kernel, BYOVD, DMA, and hypervisor approaches |
| Delivery | complete code, menu, JSON config, hotkeys, one build command |

## Coverage

Supported: Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp, Unreal
UE4/UE5, and custom engines through the Cheat Engine fallback.

Not covered: Godot, CryEngine, id Tech, RE Engine, Frostbite, Decima, consoles,
and emulators. For those targets the skill should say so and stop instead of
inventing a layout.

## Requirements

- An agent harness that loads `SKILL.md` metadata (OpenCode, Claude Code, or a
  compatible client).
- No runtime dependencies for the skill itself. It is Markdown, JSON, and
  reference code.
- Python 3.10+ and `jsonschema` for the validator and tests; CMake plus a C++17
  compiler for the W2S example.

## Install

Clone into your agent's skills directory:

```bash
mkdir -p ~/.config/opencode/skills
git clone https://github.com/rahmoongats/game-hacking-skill.git ~/.config/opencode/skills/game-hacking
```

Windows:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.config\opencode\skills" | Out-Null
git clone https://github.com/rahmoongats/game-hacking-skill.git "$env:USERPROFILE\.config\opencode\skills\game-hacking"
```

Common locations:

| Harness | Skills directory |
| --- | --- |
| OpenCode (primary) | `~/.config/opencode/skills/` |
| OpenCode compatibility source | `~/.agents/skills/` |
| Claude Code | `~/.claude/skills/` |

Keep the folder name `game-hacking` because it becomes the skill ID in
OpenCode. The `name` and `description` in `SKILL.md` control the trigger.

### Update / Uninstall

The install is a normal Git clone, so update it in place. Use the path you
installed to; the commands below use the OpenCode primary path.

```bash
git -C ~/.config/opencode/skills/game-hacking pull --ff-only
```

```powershell
git -C "$env:USERPROFILE\.config\opencode\skills\game-hacking" pull --ff-only
```

If the directory has local edits, `pull --ff-only` refuses instead of merging;
discard them or move them aside first. Restart the harness or reload skills
after an update.

Uninstall by removing the skill directory:

```bash
rm -rf ~/.config/opencode/skills/game-hacking
```

```powershell
Remove-Item -Recurse -Force "$env:USERPROFILE\.config\opencode\skills\game-hacking"
```

For the compatibility path or Claude Code, substitute that skills directory.
If you installed an older revision by copying the folder, remove that copy and
reinstall with the clone command above before using `pull`.

## Usage

Ask for a game and a feature. The skill forces recon and research before code,
keeps offsets in one block, and names the read path with its detection surface.

```text
External ESP for Rust (il2cpp): players, bones, health, distance, team colors.
I dump offsets with Il2CppDumper.
```

```text
The Finals is UE5 with EAC. What are the tradeoffs, and which read path has the
least surface?
```

```text
Trainer for Elden Ring offline: infinite HP/FP/stamina and runes.
```

```text
How do I read entity positions in a custom engine? I have a Cheat Engine
pointer chain but no SDK.
```

## How it works

The package uses progressive disclosure:

1. **Metadata** — `name` and `description` are always visible to the agent and
   decide whether the skill triggers.
2. **`SKILL.md`** — loaded when the skill triggers: the workflow, recon
   checklist, offsets discipline, AC summary, delivery contract.
3. **`references/`** — loaded on demand: engine layouts, projection math,
   feature detail, anti-cheat behavior, bypass architecture, source map.

The workflow is deliberately research-first. A request with no offsets starts
with engine/AC identification and a source search, not with guessed numbers.

## Repository layout

```text
game-hacking/
├── SKILL.md                    workflow, recon, offsets discipline, AC summary
├── references/
│   ├── engines.md              pointer chains and walking code per engine
│   ├── w2s.md                  matrix conventions, tested projections (see `examples/w2s/tests`), calibration
│   ├── features.md             ESP/aimbot/triggerbot/recoil/radar/trainer detail
│   ├── anti-cheat.md           what each AC collects and enforces
│   ├── bypass.md               access paths, evasion layers, detection surfaces
│   └── sources.md              forums, dumpers, tools, query recipes, validation
├── schema/
│   ├── offsets.schema.json     offset manifest schema
│   └── config.schema.json      feature/config manifest schema
├── examples/
│   ├── offsets/                placeholder-only offset template
│   ├── config/                 feature/config template
│   └── w2s/                    compile-checked projections
├── evals/evals.json            prompt fixtures for scripts/run_evals.py
├── scripts/validate_skill.py   package and eval validator
├── scripts/validate_offsets.py offsets/config example validator
├── scripts/run_evals.py        eval check, export, and harness runner
├── tests/                      unit tests for the package and the runner
├── Makefile                    CI commands as validate/test/lint/evals/examples
├── pyproject.toml              ruff and mypy configuration
├── requirements-dev.txt        pinned validation and lint dependencies
├── .gitattributes              line-ending policy
├── .gitignore                  build, artifact, and local-config ignores
├── .github/
│   ├── workflows/ci.yml        CI: validate, lint, workflow lint, build, dependency review
│   ├── dependabot.yml          weekly dependency updates
│   ├── ISSUE_TEMPLATE/         bug-report and feature-request forms
│   └── pull_request_template.md
├── .pre-commit-config.yaml     formatting, YAML/JSON, and secret hooks
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

## Validation

```bash
python scripts/validate_skill.py
python scripts/validate_offsets.py
python scripts/run_evals.py --dry-run
python -m unittest discover -s tests -v
mypy scripts tests
python -m ruff check scripts tests
python -m ruff format --check scripts tests
pre-commit run --all-files
```

The same CI commands are wrapped in `Makefile`. At minimum, run
`make validate`; use the target that matches your change:

```bash
make validate   # compileall and both validators
make test       # unittest suite
make lint       # ruff, pre-commit, mypy
make evals      # eval manifest dry-run
make examples   # CMake build and ctest for examples/w2s
```

GNU Make is optional; without it, run the commands from the first block
directly. The Makefile does not install dependencies.

The validator checks:

- `SKILL.md` frontmatter: `name`, description length, semver
  `metadata.version`, body under 500 lines.
- Every `references/*.md` file is linked from `SKILL.md`, exists, and starts
  with an H1.
- `evals/evals.json` has a non-empty eval list, known fields, unique ids and
  names, and non-trivial prompts and expected outputs.
- `examples/offsets/*.json` and `examples/config/*.json` match their schemas;
  every `0x0` offset has a matching `fill` entry.
- Required repository files exist, `LICENSE` is MIT, and README local links
  resolve.
- No `TODO`, `FIXME`, `TBD`, `XXX`, `WIP`, `PLACEHOLDER`, `STUB`, or
  “coming soon” markers in the skill body and references.

CI runs the same commands on Python 3.12 on Ubuntu, Windows, and macOS, and
Python 3.10 on Ubuntu and Windows, plus `ruff` checks and formatting,
`pre-commit`, `mypy`, and a CMake build of the W2S example. It also lints the
workflow files with `actionlint` and `zizmor`, and runs a dependency review on
pull requests.

### Running evals

`evals/evals.json` holds the prompt fixtures for `scripts/run_evals.py`. The runner prints them for review or
sends each prompt to an agent command on stdin with a 300-second timeout,
writing one transcript per case to `evals/results/<name>.md`:

```bash
python scripts/run_evals.py --list
python scripts/run_evals.py --dry-run
python scripts/run_evals.py --agent-cmd 'my-agent --non-interactive' --out-dir evals/results
```

The command runs through the platform shell and receives the prompt on stdin,
so it needs no placeholder. Any failing or timed-out command makes the runner
exit nonzero. The runner does not call a model itself.

## Compatibility

| Harness | Status |
| --- | --- |
| OpenCode | targeted; not integration-tested in CI. Skills load from `~/.config/opencode/skills/` (primary) or `~/.agents/skills/` (compatibility) |
| Claude Code | targeted; not integration-tested in CI. Copy to `~/.claude/skills/` |
| Other `SKILL.md` harnesses | expected to work; frontmatter follows the common `name`/`description` contract |
| Plain chat without skill loading | usable manually by pasting `SKILL.md` and the needed references |

CI validates the package, scripts, and example build; it does not load the skill
in OpenCode or Claude Code.

## Design principles

- **Research before code.** Engine, build, and AC first; public dumps and active
  threads before hand-rolled offsets.
- **Offsets are data.** One block or JSON, version-stamped, with a named dumper
  and a re-dump recipe. A fabricated value is worse than `// FILL:`.
- **AC decides the access path.** External read-only by default; internal,
  kernel, or DMA only when the feature or the anti-cheat forces it, with the
  artifacts named.
- **Complete deliverables.** No stubs: full files, menu, config, hotkeys, one
  build command.
- **Honest verification.** Build what you claim to have built; mark untested
  values and partial coverage.

## Troubleshooting

| Symptom | Cause / fix |
| --- | --- |
| Skill does not trigger | The harness did not load `SKILL.md`; confirm the folder is under the skills directory and restart the session |
| Offsets read zeros | Stale build or wrong chain; re-dump for the current patch and log each pointer hop |
| Overlay is mirrored or offset | Wrong matrix convention; use the calibration mode or transpose the matrix |
| ESP list is empty | Entity list/stride or dormant filters; verify the walk read-only before drawing |
| AC denies reads | Handle rights stripped; see `references/bypass.md` for access paths |
| Validator fails | Run it directly; each error names the file and the broken contract |
| CI badge is red | Check the workflow log; the same commands run locally |

## Versioning

The skill follows semantic versioning in `SKILL.md` `metadata.version` and
[`CHANGELOG.md`](CHANGELOG.md):

- **Major** — workflow or contract changes that invalidate existing usage.
- **Minor** — new references, engines, features, or sources.
- **Patch** — fixes, clarifications, offset-discipline corrections.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep the skill engine-agnostic, mark
build-specific values, cite the dumper or source for any offset, and run the
validator and tests before opening a pull request. Participation is governed by
the [Code of Conduct](CODE_OF_CONDUCT.md).

## Security

See [SECURITY.md](SECURITY.md). The package is static content; forum material
and third-party tools are treated as untrusted data. Report prompt-injection or
supply-chain issues through GitHub's private vulnerability reporting.

## License

[MIT](LICENSE) © 2026 rahmoongats

## Legal and risk

This repository documents game cheat development for research and engineering
purposes. It ships no cheat binaries, drivers, or live offsets. Using the
described techniques may violate a game's terms of service, anti-circumvention
law (for example DMCA §1201), computer-misuse law, or other local law, and can
result in account or hardware bans. That risk belongs to the user.

Read [LEGAL.md](LEGAL.md) before using anything here. Kernel-AC bypass guidance
is marked `BLOCKED: legal review` and must not be implemented, tested, or
shipped until the repository owner records a legal position.
