# Bypass Architecture

> Last verified: 2026-12-06
> Scope: access-path risk analysis for authorized testing. Kernel-AC paths are BLOCKED pending legal review. Undocumented AC behavior is marked community-reported.
> Sources: [anti-cheat.md](anti-cheat.md) and its primary links; [Microsoft ObRegisterCallbacks](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/wdm/nf-wdm-obregistercallbacks); [Microsoft vulnerable driver blocklist](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/design/microsoft-recommended-driver-block-rules); [ACM kernel-AC study](https://dl.acm.org/doi/fullHtml/10.1145/3664476.3670433).

A cheat is not "detected by the anti-cheat"; specific artifacts of the cheat are collected by specific sensors and correlated. So bypass work is: identify the sensors, pick an access path whose artifacts they do not collect, and reduce the artifacts they might. There is no universal technique — only per-tier choices.

## 0. Map the protection first

Before writing a line, establish what the AC actually is and what it can see:

- Services and drivers: `sc query type= driver`, `driverquery /v`, Device Manager hidden devices, `fltmc filters`, `System Informer` handles/modules.
- Protected process: can you open the game with `PROCESS_VM_READ`? What error? Does the handle lose rights after the AC loads?
- Known indicators: AC install dirs (`EasyAntiCheat`, `BattlEye`, `vgc`, `mhyprot`), driver names, service names, game launch arguments.
- Community intel: the game's UC section and the AC's own threads; state which build the reports are for.
- Behavior: does the title update weekly (offsets churn), does it ban in waves, does it HWID ban, does it screenshot?

Write the findings down as a threat model before choosing a path. Most failed projects picked the technique first and the target second.

## 1. Access paths and their artifacts

| Path | Artifacts | Defeated by | Use when |
|---|---|---|---|
| External RPM (`OpenProcess` + `ReadProcessMemory`) | process handle, syscall pattern, overlay process/window | handle stripping (kernel AC), handle/process scans | usermode AC, offline, lowest risk |
| External + direct/indirect syscalls | same handle, unhooked syscall origin; call stack anomalies | kernel telemetry, stack inspection | usermode hooks present, still no kernel bypass |
| Internal DLL (injected) | module list or VAD, threads, memory regions, PE headers, imports, hooks | module/VAD scans, thread checks, integrity checks | hooks, angle writes, engine calls |
| Manual-mapped internal | VAD entry without file backing, thread start address, PE in memory | memory scanning, thread origin checks | same as internal, hiding the module |
| Kernel driver (signed) | driver object, service, device, IOCTLs, pool allocations | driver enumeration, blocklists, CI/HVCI | kernel AC read/write, process protection |
| BYOVD (vulnerable signed driver) | service/driver load, IOCTL traffic, vulnerable binary hash | Microsoft vulnerable-driver blocklist, AC driver blocklist, HVCI | quick kernel R/W against weak AC; assume flagged on modern titles |
| DMA (PCILeech/MemProcFS/FPGA) | PCIe device, BAR/firmware, second machine | device-level checks (rare), physical access requirements | kernel/boot AC, maximum separation |
| Hypervisor (VT-x/EPT) | hypervisor CPUID bit, timing, MSRs, nested paging behavior | hypervisor detection, VBS/Hyper-V interaction | hiding a driver/process, advanced only |
| Server-side / network | traffic patterns, timing, statistical outliers | behavioral analysis | radar/aim assistance where client reads are impossible |

The lower the row, the more engineering and the more detection surface you accept. Pick the highest row that the AC tier actually permits.

## 2. Usermode AC tier

Targets: [VAC/VAC Live](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74), GameGuard/nProtect usermode components, client-side FairFight helpers.

- Open the process once with the minimum rights (`PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION` as needed), cache the handle, never reopen per frame.
- Read only the fields you draw: entity list head, slots, health/team/origin, matrix. Bulk-dumping modules every tick is both slow and a pattern.
- Do not inject. The overlay lives in its own process; no DLL in the game, no threads in the game.
- Overlay hygiene: generic window class/title, no cheat strings in resources or config, no known process names, normal window behavior (no topmost-above-everything weirdness beyond what the overlay needs).
- Direct/indirect syscalls help against usermode API hooks; they do not hide the handle or the kernel-visible syscall. Use them only when a hook is actually in the way.

```cpp
// fragment: not standalone; missing <windows.h>, pid, and process access constants.
// Minimal open, no broad rights. NtOpenProcess avoids some usermode hooks;
// the kernel still sees the handle and the access mask.
HANDLE h = OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
```

For VAC Live, behavior matters: impossible aim and instant reactions get flagged match-side regardless of how clean the reads are.

## 3. Kernel AC tier (EAC, BattlEye, Ricochet, FACEIT/ESEA)

> **BLOCKED: legal review.** The kernel-AC access paths below are retained as
> risk analysis for review only. Do not implement, test, or ship them until the
> repository owner records a legal position in `LEGAL.md`. For every kernel-AC
> target, state the account/HWID ban and driver-load risk in one line.

The defining mechanism is **handle protection**, reported for EAC/BattlEye-protected titles: a kernel callback (`ObRegisterCallbacks`) strips `PROCESS_VM_READ`/`WRITE` from new handles to the protected process. The API is documented by Microsoft; the per-AC use is community-reported, not verified. `OpenProcess` can succeed and reads still fail. Options under review (not approved), ranked by realism:

1. **Open before the AC registers callbacks.** Start your reader, wait for the game PID, open the handle, then let the launcher start the AC. Callbacks only fire on handle creation, so the existing handle may keep its rights. This is a race, not a guarantee: some ACs enumerate and close handles later, or block launch order. Verify per title; log `ReadProcessMemory` success after the match starts. Community-reported, not verified.
2. **Kernel read driver.** Your driver resolves the target with `PsLookupProcessByProcessId` and copies with `MmCopyVirtualMemory` (or walks page tables for physical reads). No handle to strip. Requires a signed driver (EV cert + Microsoft attestation) or a BYOVD loader.
3. **BYOVD.** Load a signed-but-vulnerable driver and abuse its IOCTL for arbitrary R/W. Modern EAC/BE maintain driver blocklists, Microsoft ships a [vulnerable-driver blocklist](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/design/microsoft-recommended-driver-block-rules), and HVCI blocks many of them. It is a temporary tool, not a stable architecture.
4. **DMA.** Read physical memory from a second device/machine (PCILeech + MemProcFS, or an FPGA). No process handle, no driver on the target; software AC generally cannot see it at the API level. Cost: hardware, physical access, setup complexity. Some titles add device-level checks — verify per AC.

Kernel driver pattern (read-only skeleton, retained for review; do not compile
or load):

```cpp
// fragment: not standalone; missing <ntddk.h>/<ntifs.h>, driver entry, IOCTL
// plumbing, and PEPROCESS/NTSTATUS types.
// BLOCKED: legal review - do not compile or load.
// IRP_MJ_DEVICE_CONTROL handler, simplified.
NTSTATUS Read(HANDLE pid, PVOID src, PVOID dst, SIZE_T len) {
    PEPROCESS proc = nullptr;
    if (!NT_SUCCESS(PsLookupProcessByProcessId(pid, &proc))) return STATUS_INVALID_PARAMETER;
    SIZE_T copied = 0;
    NTSTATUS st = MmCopyVirtualMemory(proc, src, PsGetCurrentProcess(), dst, len, KernelMode, &copied);
    ObDereferenceObject(proc);
    return st;
}
```

Driver hygiene: device name and symbolic link not matching the cheat, strict input validation (probe buffers, bound lengths), no inline kernel hooks (PatchGuard), no documented IOCTL names, unload cleanly. Driver objects, services, device objects, and pool tags are enumerable — "hidden" is relative.

Notes that matter:

- **PatchGuard** forbids SSDT/IDT/inline kernel patches on x64. Don't plan around hooking the kernel; use documented callbacks in your own driver or stay out of the kernel.
- **HVCI / Secure Boot**: HVCI blocks unsigned or incompatible kernel drivers; Secure Boot is a prerequisite for the VBS/HVCI stack on many systems, but it does not by itself block a driver loaded after boot. Test signing is visible and disqualifying on protected titles.
- **Screenshots / heartbeats**: some BE/EAC titles capture the screen or game state. An external overlay may not appear in a game-framebuffer capture but will appear in a desktop capture; treat visuals as observable.
- **Manual review** exists; an obvious 100% headshot account gets looked at regardless of code quality.

## 4. Internal cheats

Internal is chosen for hooks, angle writes, engine calls (traces, bone sockets), or rendering. That means the AC can see a module that isn't supposed to be there.

- Injection: manual map (no loader, no module list entry) beats `LoadLibrary`; then thread hijack/APC/early-bird to start it. Every method leaves a VAD entry, a thread start address, or both.
- Reduce artifacts: erase PE headers, encrypt strings and configuration, avoid RWX (allocate RW, flip to RX), minimize imports, no CRT bloat, sleep when idle.
- Threads: a thread whose start address is outside any known module is a classic flag. Start from inside a legitimate module when possible.
- Hooks: inline/IAT hooks are found by integrity scans; vtable swaps (Present/SwapChain) are common for overlays and also scanned. Hardware breakpoints (Dr0–3 via VEH) and page-guard hooks leave different artifacts, not none.
- Communication: named pipes and IOCTLs are enumerable; randomize names, validate the peer, don't expose a world-writable interface.

If the AC tier is kernel-level and aggressive, internal is usually the wrong choice unless the feature absolutely requires it. Say that in one line instead of pretending a manual map is invisible.

## 5. Writes, aim, and input

- **External input**: `SendInput` relative movements, smoothed, capped per tick. Raw-input hooks and AC input telemetry can see injected events; unrealistic deltas are behavior evidence.
- **Internal angle writes**: the engine's view angles or `SetViewAngles`; normalize yaw, clamp pitch, never snap more than the smoothing allows. Integrity checks may watch the angle fields or the code path.
- **Kernel/physical writes**: bypass usermode integrity checks, not server-side behavior. Same behavioral limits apply.
- **Server-side AC**: no client trick hides perfect aim. FOV, smoothing, reaction delay, and target selection are the actual "bypass" there.

## 6. Identity and environment

- HWID signals: disk/volume serial, SMBIOS UUID, MAC, `MachineGuid`, GPU/board serials. ACs correlate multiple sources; spoofing one and not the others is a stronger signal than not spoofing at all.
- VMs: CPUID hypervisor bit, timing, virtual devices, MAC OUI. Many ACs refuse to run or flag VMs; test on hardware for online titles.
- Test accounts and snapshots; never the main account for a new technique. Keep cheat artifacts out of the game directory and out of crash dumps.
- Update hygiene: pin the dumper and SDK versions; keep a read-only offset validator so a patch is caught before a ban.

## 7. Per-AC playbook

- **VAC / VAC Live**: external RPM + separate overlay; minimal handle; no injection. Live behavior detection means keep aim human. Account bans, not typically HWID ([VAC FAQ](https://help.steampowered.com/en/faqs/view/571A-97DA-70E9-FF74)).
- **EAC**: handle strip is the wall. Try early handle (cheap, verify), then kernel driver or DMA. Injection for ESP is a bad trade; screenshots exist on some titles ([EAC](https://www.easy.ac/en-us/)).
- **BattlEye**: like EAC with more manual review and HWID bans; same ranking, more caution with known driver signatures ([BattlEye](https://www.battleye.com/)).
- **Ricochet**: kernel client + server stats; expect delayed server-side enforcement. External reads are the low tier; aim behavior is the real risk ([Ricochet](https://support.activision.com/articles/ricochet-overview)).
- **Vanguard**: boot-start driver, TPM/Secure Boot, VM flags, blocklists. A software read path is visible; realistically DMA/hardware or a properly signed kernel component. Assume a high bar ([requirements](https://support-valorant.riotgames.com/hc/en-us/articles/22291331362067-Vanguard-Restrictions)).
- **FACEIT / ESEA**: kernel AC + integrity + review. Treat as hostile; recommend not doing it on an account that matters, or DMA with the same caveat ([FACEIT](https://support.faceit.com/hc/en-us/articles/9394666828188-What-is-FACEIT-Anti-cheat-and-how-does-it-work)).
- **mhyprot / ACE / GameGuard / nProtect**: handles to the game get denied/closed; debugger flags are fatal. DMA or kernel with handle-free reads; assume HWID bans. mhyprot abuse is documented ([Trend Micro](https://www.trendmicro.com/en/research/22/h/ransomware-actor-abuses-genshin-impact-anti-cheat-driver-to-kill-antivirus.html)).
- **Single-player / no AC**: no evasion needed. Offline EAC/BE titles may still load the driver — use the game's offline/launcher flag when it exists, and note the ToS/account line once.

## 8. Detection surface, quick reference

| Your artifact | Who sees it |
|---|---|
| `OpenProcess` handle | kernel callbacks, handle enumeration, usermode API hooks |
| RPM syscalls | kernel driver, ETW, syscall pattern analysis |
| Injected module | PEB module list, VAD, memory scans, thread starts |
| Manual map | VAD without file backing, PE headers in memory, thread origin |
| Inline/vtable hook | code integrity scans, module hashing, stack walks |
| Driver | service/driver enumeration, IOCTL telemetry, blocklists, CI |
| BYOVD | driver hash blocklist, HVCI, AC-specific driver list |
| Overlay window | window/process enumeration, screenshots |
| Input injection | raw input hooks, input timing stats |
| DMA | device enumeration (rare), physical access |

## 9. Operational rules

- Prototype read-only, offline, on a test account. Add writes last.
- Log every failed read with the chain that produced it; silent zeros waste days.
- Keep one build command and one offset block so a patch is a re-dump, not a rewrite.
- If a technique dies with an AC update, fall back one row in the access-path table; don't stack more evasion on a detected path.
- One line to the user about the account/HWID risk when the target is kernel-AC protected. One line, not a sermon.
