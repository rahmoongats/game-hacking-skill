# Feature Implementation Notes

> Last verified: 2026-12-06
> Scope: engine-agnostic implementation notes. Netvars, bone ids, scale factors, and multipliers are placeholders to verify per build; game-specific community claims are marked.
> Sources: [Valve unit scale](https://developer.valvesoftware.com/wiki/Unit), [ImGui](https://github.com/ocornut/imgui), [Unity Camera.WorldToScreenPoint](https://docs.unity3d.com/ScriptReference/Camera.WorldToScreenPoint.html), [Epic Unreal docs](https://dev.epicgames.com/documentation/en-us/unreal-engine), [Microsoft DPI awareness](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process).

Data every drawing feature needs, read once per frame: origin, bounds (`mins`/`maxs` or head/feet), health/max, team, name, dormant/dead flag, distance. Cache per entity per tick; don't re-read the same chain in five places.

## ESP

**Box** — project the 8 corners of the entity's bounds (`mins`/`maxs`, `GetBounds` or collision bounds) and take min/max of the projected points, clamped to the screen. When only an origin is readable, project the head bone and a feet offset instead; a screen-space height estimate (`k / distance`) looks acceptable at range but drifts up close.

- Draw: 1px outline + optional fill, corner-only boxes, or full boxes. Scale thickness: `max(1, height * 0.005)`.
- Health: vertical bar on the left edge, `hp / maxHp`, color lerp green→yellow→red, numeric text optional. Read max health from the entity, don't assume 100.
- Name: from the controller/player state, not the pawn mesh. Truncate to ~16 chars, sanitize control chars.
- Distance: convert engine units. Source titles commonly use ~0.75 in (1.905 cm) per unit — verify the title's scale ([Valve](https://developer.valvesoftware.com/wiki/Unit)) → `units * 0.01905` m. Unreal: cm/100. Unity: meters already.
- Team: filter or color. Enemy-only for aim features.
- Snaplines off by default; radar has its own tab.
- Culling: max distance, on-screen margin, dormant/dead skip, and dedupe when several entity indices resolve to the same pawn.
- Text rendering: [ImGui](https://github.com/ocornut/imgui) `AddText` with a 1px black shadow offset; GDI `DrawTextW` with `GDI+`/manual shadow. Match the existing overlay's font handling.

**Skeleton** — project each joint, draw line if both ends project and are on-screen. Bone ids differ per title and model; get them from a bone-name dump rather than trusting another game's table. Typical chains:

- Source: head → neck → pelvis, shoulders → elbows → hands, pelvis → knees → feet. `m_dwBoneMatrix` / model-state bone array; translation column.
- Unreal: `GetSocketLocation` internally, or bone matrix from `USkeletalMeshComponent`; socket names (`head`, `neck_01`, `hand_l`, ...) from the SDK.
- Unity: `SkinnedMeshRenderer.bones` or Animator humanoid bones; use `Transform.get_position` internally.

If bone reads fail for an entity, skip the skeleton, keep the box.

**Chams/glow** — internal: hook the model render/material path (`DrawModelExecute` in Source, material overrides in Unreal), swap material or render color. External can't do this reliably; say so and offer glow/box instead.

## Aimbot

Pipeline per tick: pick candidate (alive, enemy, visible if traced, within FOV) → pick bone point (head default) → compute delta → smooth → apply.

- **FOV**: pixels from crosshair (screen center by default): `hypot(sx - w/2, sy - h/2) <= fovPx`. Degree check for internal: `acos(dot(forward, normalize(target - eye))) * 180/pi`, cleaner with unusual aspect ratios.
- **Target select**: smallest angular distance to crosshair, not nearest in world. Keep the current target while it stays valid (hysteresis) to avoid flicker between overlapping enemies.
- **Bones**: head/neck/chest; per-game ids from a dump. Aim at the bone origin plus a small Z offset for head.
- **Smoothing**: frame-rate independent `aim += delta * (1 - exp(-speed * dt))`; or a fixed lerp factor. Add a tiny random jitter for humanization if requested. Never "instant snap + smoothing" in the same build.
- **Internal angle math** (verify signs per engine, this is the Source convention):

```cpp
// fragment: not standalone; missing <cmath>, Vec3, Dot, target, eye.
Vec3 d = target - eye; float len = sqrtf(Dot(d, d));
float yaw   = atan2f(d.y, d.x) * (180.f / 3.14159265f);
float pitch = -asinf(d.z / len) * (180.f / 3.14159265f); // Source: +pitch looks down
// normalize yaw to [-180,180], clamp pitch to the engine limit (~±89)
```

- **External**: `SendInput` relative mouse movement for the screen-space delta, smoothed; sensitivity varies per game and user config — expose a multiplier rather than hardcoding counts-per-degree.
- **Visibility**: internal trace (`TraceRay`, `LineTraceSingleByChannel`) from eye to bone; aim through walls only if the user explicitly enables it. External visibility is a heuristic at best — don't claim false certainty.
- Gate on a held key (configurable), never on launch. Release the key → stop moving immediately.

## Triggerbot

- Source 2: local pawn `m_iIDEntIndex` → entity index; Source 1: crosshair-entity netvar; Unreal: the controller's current hit/aim actor if exposed.
- Checks: target valid, alive, enemy, within a max distance, optionally visible.
- Delay: random in `[minDelay, maxDelay]` ms per shot; burst mode fires N shots then pauses. Rate-limit to the weapon's cycle time; spamming `+attack` every tick gets you nothing but detection.
- Key-gated, off by default, disabled while the menu is open.

## Recoil control

Read the punch angle every tick — never hardcode a spray table.

- Source: `m_aimPunchAngle` (aim punch) on the local pawn; compensation for the view is `punch * 2.0` in CS titles (reported, not verified — verify per title). Compute the compensated angle as `view - punch * 2`, write it only while firing, let it decay when the punch decays. `m_aimPunchAngle` is the aim punch applied to the view; `m_viewPunchAngle` is the visual punch. Compensate the aim punch, not the visual punch.
- Unreal: recoil is applied to control rotation; read the recoil offset (or the camera's rotation delta while firing) and subtract it, or hook the recoil application function and zero the add.
- External alternative: convert the punch delta to mouse counts using the game's yaw scale and the user's sensitivity multiplier, move opposite. Less precise, survives stricter AC.
- Write angles only internally; external reads stay read-only.

## Radar

- Separate tab, off by default, drawn as a circle or rounded rect.
- Local yaw from view angles or the view matrix's forward row; rotate world delta by `-yaw`, scale world units to pixels, clamp inside the radar bounds, draw a triangle for the local player.
- Team colors, height indicator (up/down arrow when Z differs), optional map image with a world→map affine transform stored in config.

## Trainers (single-player)

- **Value editing**: Cheat Engine → scan for the displayed value → change it in-game → next scan → "find what writes" → pointer scan from module with a stable path. Patch the write instruction only when the game overwrites the value each tick; otherwise write the field directly.
- **Save editors**: identify the format first (JSON/XML/binary/compressed), parse, edit, recompute checksums (CRC32/MD5/SHA) or re-encrypt with the key found in the binary. Back up before writing. Some engines store a hash of the save inside it — patch the checker or the hash, not just the value.
- **Unity PlayerPrefs**: `HKCU\Software\<Company>\<Product>` values (and `%USERPROFILE%\AppData\LocalLow\<Company>\<Product>` files). Types: string/int/float; some games base64 or encrypt them.
- **Managed mods**: BepInEx (Mono and IL2CPP variants) or MelonLoader; Harmony patches on `TakeDamage`, `Update`, `Save`. This is often easier and more stable than memory editing for Unity titles.
- **Emulator tweaks**: the same scan logic against the emulator process (Dolphin/PCSX2/RPCS3 memory), or built-in cheats/save states.
- **Script frameworks**: SKSE/ASI for Bethesda titles, ScriptHook for Rockstar, UE4SS for Unreal — prefer the game's own scripting surface when one exists.

## Menu and config

- ImGui immediate mode, tabs by feature group: ESP / AIMBOT / MISC / CONFIG. Draggable, collapsible, remembered position.
- Config: JSON with a schema version, load at start, save on change or on exit; unknown keys ignored so old configs survive updates. Bind hotkeys in the CONFIG tab, display them in the MISC/help section.
- Input: when the menu is open, set the overlay window clickable and block game input if the overlay can (`ImGui::GetIO().WantCaptureMouse`); closed menu → `WS_EX_TRANSPARENT` click-through.
- Aimbot/triggerbot state shown in the menu (target, FOV drawn) for tuning; draw the FOV circle only when the menu is open or the feature is active.
