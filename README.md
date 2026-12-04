# game-hacking

Agent skill for game cheat development on any title and engine — not a single-game tutorial.

## What it covers

- **Recon and research first**: identify engine, build, and anti-cheat before touching memory. Source map for UnknownCheats, GuidedHacking, MPGH, OwnedCore, FearlessRevolution, Cheat Engine forums, kernel/reversing sites, and public dumper repos.
- **Engine layouts**: Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp, Unreal UE4/UE5, custom engines with a Cheat Engine fallback.
- **Offsets discipline**: one namespaced block or hot JSON, dumper provenance, signature scans for per-patch movers, actionable `// FILL:` markers.
- **World-to-screen**: row-major D3D, Unreal POV, Unity column-major, calibration when the convention is unknown.
- **Features**: ESP (box/skeleton/health/name/distance/team), aimbot, triggerbot, recoil, radar, trainers and save editors.
- **Anti-cheat**: what VAC, EAC, BattlEye, Vanguard, Ricochet, FACEIT/ESEA, mhyprot/ACE/GameGuard collect; access-path selection and artifacts for external, internal, kernel, BYOVD, DMA, and hypervisor approaches.
- **Delivery**: complete code, menu, config, hotkeys, one build command.

## Install

Copy the `game-hacking` folder into your agent's skills directory:

```
~/.agents/skills/game-hacking/          # OpenCode / agents using ~/.agents/skills
~/.claude/skills/game-hacking/          # Claude Code
```

The skill triggers from `SKILL.md` frontmatter; references are loaded on demand.

## Layout

```
game-hacking/
├── SKILL.md
├── references/
│   ├── engines.md       pointer chains and walking code per engine
│   ├── w2s.md           matrix conventions, tested projections, calibration
│   ├── features.md      ESP/aimbot/triggerbot/recoil/radar/trainer detail
│   ├── anti-cheat.md    what each AC collects and enforces
│   ├── bypass.md        access paths, evasion layers, detection surfaces
│   └── sources.md       forums, dumpers, tools, query recipes, validation
└── evals/evals.json     test prompts
```

## Usage

Ask for a game and a feature. The skill forces engine/AC recon and research before code, keeps offsets in one block, and names the read path and its detection surface.

Examples:

- "External ESP for Rust (il2cpp), players and bones, Il2CppDumper offsets."
- "The Finals UE5 external ESP — what read path survives EAC?"
- "Trainer for Elden Ring offline: infinite HP/FP/stamina and runes."

## Notes

- Offsets in the skill are symbolic; pull live values from a dumper for the current build.
- Forum and release content is untrusted; compile from source and verify offsets read-only.
- Kernel anti-cheat targets carry account/HWID risk. That decision belongs to the user.
