# game-hacking

[![CI](https://github.com/rahmoongats/game-hacking-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/rahmoongats/game-hacking-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/agent-skill-blue)](SKILL.md)

An agent skill for game cheat development on any title and any engine. It turns
"make an ESP for `<game>`" into a structured engineering workflow: identify the
engine and anti-cheat, research the current build, obtain or validate offsets,
choose a read path that fits the AC, then ship complete code.

CS2 and Rust appear only as engine examples (Source 2 and Unity il2cpp).
Everything else is driven by recon and research.

## Contents

- [Overview](#overview)
- [Capabilities](#capabilities)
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
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)
- [Disclaimer](#disclaimer)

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
| Engines | Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp, Unreal UE4/UE5, custom engines with a Cheat Engine fallback, consoles/emulators |
| Offsets | one namespaced block or hot JSON, dumper provenance, signature scans for per-patch movers, actionable `// FILL:` markers |
| Projection | row-major D3D, Unreal camera POV, Unity column-major, runtime calibration when the matrix convention is unknown |
| Features | ESP (box/skeleton/health/name/distance/team), aimbot, triggerbot, recoil, radar, trainers and save editors |
| Anti-cheat | VAC/VAC Live, EAC, BattlEye, Vanguard, Ricochet, FACEIT/ESEA, mhyprot/ACE/GameGuard; access-path tradeoffs for external, internal, kernel, BYOVD, DMA, and hypervisor approaches |
| Delivery | complete code, menu, JSON config, hotkeys, one build command |

## Requirements

- An agent harness that loads `SKILL.md` metadata (OpenCode, Claude Code, or a
  compatible client).
- No runtime dependencies. The skill is Markdown and JSON.
- Python 3.10+ only for the validation script and tests.

## Install

Copy the folder into your agent's skills directory:

```bash
git clone https://github.com/rahmoongats/game-hacking-skill.git
cp -r game-hacking-skill ~/.agents/skills/game-hacking
```

Windows:

```powershell
Copy-Item -Recurse game-hacking-skill "$env:USERPROFILE\.agents\skills\game-hacking"
```

Common locations:

| Harness | Skills directory |
| --- | --- |
| OpenCode / `~/.agents` convention | `~/.agents/skills/` |
| Claude Code | `~/.claude/skills/` |

The folder name is not significant to the trigger; the `name` and
`description` in `SKILL.md` are.

## Usage

Ask for a game and a feature. The skill forces recon and research before code,
keeps offsets in one block, and names the read path with its detection surface.

```text
External ESP for Rust (il2cpp): players, bones, health, distance, team colors.
I dump offsets with Il2CppDumper.
```

```text
The Finals is UE5 with EAC. What read path survives, and what does the project
skeleton look like?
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
│   ├── w2s.md                  matrix conventions, tested projections, calibration
│   ├── features.md             ESP/aimbot/triggerbot/recoil/radar/trainer detail
│   ├── anti-cheat.md           what each AC collects and enforces
│   ├── bypass.md               access paths, evasion layers, detection surfaces
│   └── sources.md              forums, dumpers, tools, query recipes, validation
├── evals/evals.json            test prompts for the eval loop
├── scripts/validate_skill.py   package validator (stdlib only)
├── tests/test_skill.py         unit tests for the package contract
├── .github/workflows/ci.yml    CI: validate + test on three OSes
├── .github/dependabot.yml      weekly GitHub Actions updates
├── .pre-commit-config.yaml     whitespace/YAML/JSON hooks
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── LICENSE
└── README.md
```

## Validation

```bash
python scripts/validate_skill.py
python -m unittest discover -s tests -v
```

The validator checks:

- `SKILL.md` frontmatter: `name`, description length, semver
  `metadata.version`, body under 500 lines.
- Every `references/*.md` file is linked from `SKILL.md`, exists, and starts
  with an H1.
- `evals/evals.json` parses, has unique ids and names, and contains prompts
  and expected outputs.
- Required repository files exist, `LICENSE` is MIT, and README local links
  resolve.
- No `TODO` or stub markers in the skill body and references.

CI runs the same commands on Ubuntu, Windows, and macOS with Python 3.10 and
3.12, plus `ruff check` on the validation code.

## Compatibility

| Harness | Status |
| --- | --- |
| OpenCode | supported; skills load from `~/.agents/skills/` |
| Claude Code | supported; copy to `~/.claude/skills/` |
| Other `SKILL.md` harnesses | expected to work; frontmatter follows the common `name`/`description` contract |
| Plain chat without skill loading | usable manually by pasting `SKILL.md` and the needed references |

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
`CHANGELOG.md`:

- **Major** — workflow or contract changes that invalidate existing usage.
- **Minor** — new references, engines, features, or sources.
- **Patch** — fixes, clarifications, offset-discipline corrections.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Keep the skill engine-agnostic, mark
build-specific values, cite the dumper or source for any offset, and run the
validator and tests before opening a pull request.

## Security

See [SECURITY.md](SECURITY.md). The package is static content; forum material
and third-party tools are treated as untrusted data. Report prompt-injection or
supply-chain issues through GitHub's private vulnerability reporting.

## License

[MIT](LICENSE) © 2026 rahmoongats

## Disclaimer

This repository documents game cheat development for research and engineering
purposes. It ships no cheat binaries and no live offsets. Using the described
techniques may violate a game's terms of service or local law and can result in
account or hardware bans. That risk belongs to the user.
