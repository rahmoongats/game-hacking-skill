# game-hacking

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skill](https://img.shields.io/badge/agent-skill-blue)](SKILL.md)

An agent skill for game cheat development on any title and any engine. It turns a request like "make an ESP for `<game>`" into a structured engineering workflow: identify the engine and anti-cheat, research the current build, obtain or validate offsets, choose a read path that fits the AC, then ship complete code.

The skill is not tied to a single game. CS2 and Rust appear only as engine examples (Source 2 and Unity il2cpp); everything else is driven by recon and research.

## Capabilities

| Area | Coverage |
|---|---|
| Recon | engine and build identification, AC mapping, online/offline, patch cadence, existing mod loaders |
| Research | UnknownCheats, GuidedHacking, MPGH, OwnedCore, FearlessRevolution, Cheat Engine forums, Xentax/ZenHAX, kernel/reversing sites, public dumper repos, query recipes and validation rules |
| Engines | Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp, Unreal UE4/UE5, custom engines with a Cheat Engine fallback, consoles/emulators |
| Offsets | one namespaced block or hot JSON, dumper provenance, signature scans for per-patch movers, actionable `// FILL:` markers |
| Projection | row-major D3D, Unreal camera POV, Unity column-major, calibration when the matrix convention is unknown |
| Features | ESP (box/skeleton/health/name/distance/team), aimbot, triggerbot, recoil, radar, trainers and save editors |
| Anti-cheat | VAC/VAC Live, EAC, BattlEye, Vanguard, Ricochet, FACEIT/ESEA, mhyprot/ACE/GameGuard; access-path tradeoffs for external, internal, kernel, BYOVD, DMA, hypervisor |
| Delivery | complete code, menu, JSON config, hotkeys, one build command |

## Install

Copy the `game-hacking` folder into your agent's skills directory:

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
|---|---|
| OpenCode / `~/.agents` convention | `~/.agents/skills/` |
| Claude Code | `~/.claude/skills/` |

The skill triggers from its `SKILL.md` frontmatter. Reference files are loaded on demand.

## Usage

Ask for a game and a feature. The skill forces engine/AC recon and research before code, keeps offsets in one block, and names the read path with its detection surface.

```text
External ESP for Rust (il2cpp): players, bones, health, distance, team colors. I dump offsets with Il2CppDumper.
```

```text
The Finals is UE5 with EAC. What read path survives, and what does the project skeleton look like?
```

```text
Trainer for Elden Ring offline: infinite HP/FP/stamina and runes.
```

## Layout

```text
game-hacking/
├── SKILL.md                 workflow, recon, offsets discipline, AC summary
├── references/
│   ├── engines.md           pointer chains and walking code per engine
│   ├── w2s.md               matrix conventions, tested projections, calibration
│   ├── features.md          ESP/aimbot/triggerbot/recoil/radar/trainer detail
│   ├── anti-cheat.md        what each AC collects and enforces
│   ├── bypass.md            access paths, evasion layers, detection surfaces
│   └── sources.md           forums, dumpers, tools, query recipes, validation
├── evals/evals.json         test prompts for the eval loop
├── LICENSE
└── README.md
```

## Design principles

- **Research before code.** Engine, build, and AC first; public dumps and active threads before hand-rolled offsets.
- **Offsets are data.** One block or JSON, version-stamped, with a named dumper and a re-dump recipe. Fabricated values are worse than `// FILL:`.
- **AC decides the access path.** External read-only by default; internal, kernel, or DMA only when the feature or the anti-cheat forces it, with the artifacts named.
- **Complete deliverables.** No stubs: full files, menu, config, hotkeys, one build command.
- **Honest verification.** Build what you claim to have built; mark untested values.

## Verification

| Target | Result |
|---|---|
| CS2 (Source 2), external ESP | built with MSVC 19.44; chunked entity walk, guarded reads, row-major W2S |
| Rust (Unity il2cpp), external ESP | built; Il2CppDumper offsets, gchandle fallback, projection auto-calibration |

The research and bypass references are documentation and are not eval-graded. Offsets in the repository are symbolic or marked as samples; always pull live values from a dumper for the current build.

## Contributing

Issues and pull requests are welcome. Keep reference material engine-agnostic, mark build-specific values, and include the dumper or source for any offset you add.

## License

[MIT](LICENSE) © 2026 rahmoongats
