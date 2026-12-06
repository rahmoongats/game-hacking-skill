# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Release status

- Release held pending legal review of `references/bypass.md` and the
  kernel-AC guidance in `SKILL.md`. No tag or GitHub release is created for
  this tree until the owner records a legal position.

## [1.0.0] - 2026-12-04

### Added

- Initial public release of the `game-hacking` agent skill.
- Workflow from recon and research through offsets, world-to-screen, features,
  anti-cheat-aware access paths, and delivery.
- Engine references for Source 2, Source 1/GoldSrc, Unity Mono, Unity il2cpp,
  Unreal UE4/UE5, and custom engines.
- Projection reference with tested row-major, Unreal POV, and Unity
  column-major implementations plus runtime calibration.
- Feature reference for ESP, aimbot, triggerbot, recoil, radar, trainers, and
  save editors.
- Anti-cheat and bypass references covering VAC, EAC, BattlEye, Vanguard,
  Ricochet, FACEIT/ESEA, mhyprot, ACE, and GameGuard, with access-path
  tradeoffs for external, internal, kernel, BYOVD, DMA, and hypervisor work.
- Source map and query recipes for UnknownCheats, GuidedHacking, MPGH,
  OwnedCore, FearlessRevolution, Cheat Engine forums, Xentax/ZenHAX, and
  public dumper repositories.
- Eval prompts, package validator, unit tests, and CI.
