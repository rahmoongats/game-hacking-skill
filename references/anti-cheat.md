# Anti-Cheat: What Each One Actually Does

> Last verified: 2026-12-06
> Scope: sensor-side summary of what each anti-cheat collects and enforces. Undocumented internals are labeled community-reported; no bypass instructions.
> Sources: [Valve VAC FAQ](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74), [Epic EAC](https://www.easy.ac/en-us/), [BattlEye](https://www.battleye.com/), [Riot Vanguard requirements](https://support-valorant.riotgames.com/hc/en-us/articles/22291331362067-Vanguard-Restrictions), [Activision Ricochet](https://support.activision.com/articles/ricochet-overview), [FACEIT Anti-Cheat](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work), [Trend Micro on mhyprot2](https://www.trendmicro.com/en/research/22/h/ransomware-actor-abuses-genshin-impact-anti-cheat-driver-to-kill-antivirus.html), [ACM kernel-AC study](https://dl.acm.org/doi/fullHtml/10.1145/3664476.3670433).

Access-path selection, handle-strip workarounds, and kernel/BYOVD/DMA tradeoffs: `references/bypass.md`. This file is the sensor side — what each AC collects.


## Quick matrix

| AC | Layer | Sees | Practical consequence |
|---|---|---|---|
| [VAC / VAC Live](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74) | usermode (game process, Steam) | module hashes, known signatures, handles, memory patterns, mid-match behavior (Live) | External read-only is the lowest surface; delayed bans, trust factor, VAC Live can end a match |
| [EAC](https://www.easy.ac/en-us/) | kernel driver + usermode | process handles (rights stripped), module integrity, threads, memory scans, heartbeat | Protected-process handles lose `VM_READ`; injection and unsigned drivers are dead ends |
| [BattlEye](https://www.battleye.com/) | kernel driver + usermode | handle access, modules, threads, window/process lists, screenshots on some titles | Same handle stripping; aggressive manual bans and HWID bans |
| [Vanguard](https://support-valorant.riotgames.com/hc/en-us/articles/22291331362067-Vanguard-Restrictions) | ring-0 boot-start driver | everything from boot, driver load, handles, TPM/Secure Boot/HVCI state | Driver loads before the game; external reads are still visible; TPM 2.0, Secure Boot, and memory integrity may be required |
| [Ricochet](https://support.activision.com/articles/ricochet-overview) | kernel + server-side | driver telemetry, server-side statistics | Server-side bans land after the fact; kernel driver on the client |
| [FACEIT / ESEA](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work) | kernel AC + client integrity | handles, modules, drivers, system state | Assume reads are logged; strict HWID/account enforcement |
| [mhyprot](https://www.trendmicro.com/en/research/22/h/ransomware-actor-abuses-genshin-impact-anti-cheat-driver-to-kill-antivirus.html) / ACE / GameGuard / nProtect | kernel or usermode+driver | handle creation, debug flags, memory access patterns | Handles on the protected process get closed or denied; debugger flags are fatal |
| FairFight / server heuristics | server-side | statistical outliers (accuracy, reaction, movement) | No client detection; bans come from behavior analysis |
| None / single-player | — | game's own integrity checks | No AC constraint; still handle crashes and save corruption |

## VAC (Valve)

Valve documents an automated system that detects identifiable cheats and issues permanent bans ([VAC FAQ](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74)). The sensor details below are community-reported, not verified:

- Usermode only; scans loaded modules, known cheat signatures, suspicious handles and memory regions.
- Delayed ban waves; Trust Factor affects matchmaking before a ban lands.
- VAC Live (CS2) can terminate a match and ban mid-game on a detection (reported, not verified).
- External overlay + RPM has the smallest footprint, but VAC still sees the handle and the overlay process. Handle stripping and remote reads through a second process reduce visibility, not eliminate it.
- Account bans are account-level, not typically HWID. Cheap accounts are not a strategy if the goal is the main.

Approach that survives best: **external read-only, separate overlay, minimal handle rights, no injection, no DLL in the game process**. Anything that writes angles or hooks rendering has to be internal and accepts the risk.

## EAC (Easy Anti-Cheat)

Epic describes EAC as a modular, layered detection system with heuristics, gameplay analysis, and report signals ([EAC](https://www.easy.ac/en-us/)); it does not publish the handle behavior below. That behavior is community-reported, not verified:

- Kernel driver registers process callbacks; handles to the protected game get rights stripped (`PROCESS_VM_READ` removed), so `ReadProcessMemory` fails even when `OpenProcess` succeeds.
- Scans modules, threads, memory regions; heartbeat and integrity checks; screenshots on some titles.
- Unsigned drivers are blocked on modern Windows (HVCI especially). Vulnerable-driver loading is a detection vector by itself.
- Handle duplication from a process that already has rights, kernel reads, or a signed driver are the only reliable ways past the handle strip — all of them increase detection surface.

Approach that survives best: **external reads that don't depend on a stripped handle** (early handle acquisition before protection attaches, or a kernel/driver read path when the user accepts the risk), overlay in a separate process, no injection. If the feature needs writes, it is internal and the AC will see the module.

## BattlEye

BattlEye documents kernel-based protection, dynamic scanning, and global account bans ([BattlEye](https://www.battleye.com/)). HWID bans and screenshots are community-reported, not verified.

- Kernel driver, handle protection similar to EAC, plus process/window enumeration and module integrity checks.
- Manual review and HWID bans are common; some titles take screenshots.
- Known-overlay process names are a bad idea; randomize window class/title and keep the overlay process clean.
- Same conclusion: external read-only with minimal artifacts, or internal with a clear acceptance of the risk.

## Vanguard (Riot)

Riot documents that Vanguard may require TPM 2.0, Secure Boot, memory integrity (HVCI/VBS), and IOMMU before a game launches ([requirements](https://support-valorant.riotgames.com/hc/en-us/articles/22291331362067-Vanguard-Restrictions)). The boot-start behavior and driver blocklist below are community-reported, not verified.

- Boot-start ring-0 driver; loads before the game, may require TPM 2.0 and Secure Boot on current Windows builds.
- Monitors driver loads, handles, and system state; blocks known vulnerable drivers.
- It is running before any user-mode code of yours, so "start the cheat before the AC" does not work.
- External reads are visible through handle telemetry; a custom signed driver is the only real kernel path and that is a legal/operational decision, not a technical one.

## Ricochet (Call of Duty)

Activision documents a PC kernel-level driver plus server-side analytics and client/server detections ([Ricochet](https://support.activision.com/articles/ricochet-overview)). Delay and resistance to spoofing are behavioral inferences, not vendor claims.

- Kernel driver on the client plus server-side behavioral analysis.
- Server-side bans are delayed and resistant to client-side spoofing (reported, not verified).
- External ESP/radar is the lowest-risk feature; aim behavior is what the server sees.

## FACEIT / ESEA

FACEIT documents a kernel driver loaded at PC boot, a client app, and a server-side SDK, with TPM 2.0, Secure Boot, and IOMMU requirements ([FACEIT](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work), [security requirements](https://support.faceit.com/hc/en-us/articles/23117181142556-Windows-Security-Requirements-FAQ)).

- Kernel AC plus client integrity and system checks; stricter than the game's own AC by design.
- Assume every handle, module, and driver is logged and reviewed.
- If the user asks for FACEIT/ESEA specifically, state the constraint and let them choose; don't pretend an external overlay is invisible.

## mhyprot / ACE / GameGuard / nProtect

- `mhyprot` (miHoYo) is a kernel driver with broad process and kernel-memory access; Trend Micro documented its abuse in a ransomware chain ([report](https://www.trendmicro.com/en/research/22/h/ransomware-actor-abuses-genshin-impact-anti-cheat-driver-to-kill-antivirus.html)). Handle denial and debugger blocking are community-reported, not verified.
- ACE (Tencent) ships kernel components with its titles; GameGuard/nProtect uses usermode hooks plus a driver.
- Handle creation itself can be flagged; opening with `PROCESS_QUERY_LIMITED_INFORMATION` and reading via a separate path is the usual workaround.
- These protect live-service titles with HWID/account bans; treat any write/hook as high risk.

## What actually gets external cheats caught

1. The handle: `OpenProcess` with broad rights on a protected process is the first artifact. Minimal rights, opened once, is the least visible.
2. The overlay: a topmost layered window with a known class/title, or a process whose name matches a cheat, is enumerable. Randomize, and keep the overlay free of strings that match known signatures.
3. The driver: unsigned or vulnerable drivers are blocked and logged.
4. The behavior: perfect snap aim, impossible reaction time, and server-side statistics outlive any client trick.
5. The leftovers: crash dumps, debug output, config files with cheat names, and Windows event logs.

## Reporting the constraint

One line, concrete, per title: "Runs EAC — protected handle strips `VM_READ`, so external reads need to attach before the driver or use a kernel path; account/HWID ban and driver-load risk are real." One line, not a sermon. If the user asks for a single-player title, skip the section entirely.
