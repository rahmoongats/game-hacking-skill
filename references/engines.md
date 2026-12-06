# Engine Layouts and Pointer Chains

> Last verified: 2026-12-06
> Scope: symbolic engine layouts and pointer chains; no live offsets. Field names, strides, and structure constants must be re-dumped per build; community-reported details are marked.
> Sources: [cs2-dumper](https://github.com/a2x/cs2-dumper), [Valve Developer Community units](https://developer.valvesoftware.com/wiki/Unit), [Il2CppDumper](https://github.com/Perfare/Il2CppDumper), [Cpp2IL](https://github.com/SamboyCoding/Cpp2IL), [Dumper-7](https://github.com/Encryqed/Dumper-7), [Unity Matrix4x4](https://docs.unity3d.com/ScriptReference/Matrix4x4.html), [Unity Camera.WorldToScreenPoint](https://docs.unity3d.com/ScriptReference/Camera.WorldToScreenPoint.html), [Epic Unreal docs](https://dev.epicgames.com/documentation/en-us/unreal-engine).

Offsets below are **symbolic** on purpose. They move every patch; the structure does not. Get the numbers from the named dumper and keep them in one block. Where a value is a structural constant (chunk sizes, array internals), it is stated and marked "verify" if a build can change it.

## Source 2 (CS2, Deadlock)

Modules: `client.dll` (entities, local player, view matrix), `engine2.dll`, `tier0.dll`. Interfaces via `CreateInterface` when internal.

Entry points:

- `dwEntityList` → array of chunk pointers.
- Index decomposition: `chunk = list[ idx >> 9 ]`, `slot = idx & 0x1FF` (512 entries per chunk in current builds — verify with the dumper/config), `entry = chunk + entryStride * slot`, then `entity = *(entry)`.
- `dwLocalPlayerPawn` → `C_CSPlayerPawn*`. Controller via pawn's `m_hController` handle → entity list.
- `dwViewMatrix` → 16 floats, row-major, translation at `m[12..14]`.
- Crosshair entity: `m_iIDEntIndex` on the local pawn (check the current schema name).
- Team: `m_iTeamNum`. Health: `m_iHealth`. Life: `m_lifeState`. Dormant: check entity/pawn flags before drawing.
- Origin: pawn → `m_pGameSceneNode` → `m_vecAbsOrigin` (or `m_vecOrigin` on the node). World-space.
- Bones: `m_pGameSceneNode` → `m_modelState` → bone array pointer + count. Bone indices are model-specific; take them from a bone-name dump for the current model, not from memory of another title.

Walk (external):

```cpp
// fragment: not standalone; missing <cstdint>, Read<T>, client base, off namespace.
if (!client) return;
uintptr_t list = Read<uintptr_t>(client + off::dwEntityList);
if (!list) return;
for (int i = 1; i <= 64; ++i) {
    uintptr_t chunk = Read<uintptr_t>(list + 8ull * (i >> 9));
    if (!chunk) continue;
    uintptr_t entry = Read<uintptr_t>(chunk + off::entityStride * (i & 0x1FF));
    if (!entry) continue;
    uintptr_t pawn = Read<uintptr_t>(entry);      // schema-dependent indirection
    if (!pawn) continue;
    // health, team, scene node, origin ...
}
```

Notes: `entityStride` is in the offsets block. Some builds use a different level of indirection for the entry — confirm against cs2-dumper's entity list code or a current UC thread. `m_vecAbsOrigin` updates after animation; read it once per frame.

Regen: [cs2-dumper](https://github.com/a2x/cs2-dumper) (or a2x). Dump `offsets.hpp`/`offsets.json` plus `netvars`. Deadlock uses the same Source 2 schema system; module names differ.

Internal extras: schema system for netvars (`schema_class->fields`), `CGameEntitySystem` for entities, `IVEngineClient::GetViewAngles/SetViewAngles`, `IEngineTrace::TraceRay` for visibility.

## Source 1 / GoldSrc

Modules: `client.dll` (entity list, local player), `engine.dll` (view matrix, angles), `hw.dll` for GoldSrc.

Source 1:

- Entity list: `client.dll + dwEntityList` → array of `IHandleEntity*`; `entity = *(base + i * 0x10)`; skip index 0.
- Local player: `dwLocalPlayer` (index) → same array.
- Origin: `m_vecOrigin` (netvar). Eye: `m_vecViewOffset`.
- Health `m_iHealth`, team `m_iTeamNum`, life `m_lifeState`, dormant via `m_bDormant`/`IsDormant` flag.
- Bones: `m_dwBoneMatrix` → array of 3x4 matrices; head/neck/pelvis indices from a bone dump for the model. Bone origin = translation column of the matrix.
- View matrix: `engine.dll + dwViewMatrix`, row-major.
- Crosshair id: netvar name varies (`m_iCrosshairEntity`, `m_iIDEntIndex` depending on title) — dump it.
- Netvars: walk `RecvTable`s from `client.dll` interfaces (`ClientClass` → `RecvTable` → `RecvProp`), accumulate offsets; or use a netvar dumper per title.

GoldSrc:

- Entity array in the client library, flat with a fixed stride (from the title's SDK). Fields at SDK struct offsets (origin, health, team, flags).
- View matrix from the engine module; convention still row-major.
- No netvar system — offsets are compile-time constants per build/title.

## Unity Mono

Module: `mono-2.0-bdwgc.dll` (name varies: `mono.dll` in older builds). Managed assemblies in `Managed/`.

Internal resolution:

```cpp
// fragment: not standalone; missing mono headers and resolved image/domain handles.
// exports: mono_get_root_domain, mono_thread_attach, mono_class_from_name,
//          mono_class_get_field_from_name, mono_field_get_offset,
//          mono_class_vtable, mono_vtable_get_static_field_data
MonoClass* klass = mono_class_from_name(image, "Namespace", "Player");
MonoClassField* f = mono_class_get_field_from_name(klass, "health");
int offset = mono_field_get_offset(f);              // instance field offset
void* statics = mono_vtable_get_static_field_data(mono_class_vtable(domain, klass));
```

External: use a Mono dumper (e.g. a Mono/Unity explorer) to get class field offsets, then read the static-field pointer and instance offsets. Static fields live in the vtable's static data block; the class vtable pointer comes from the loaded class, so external statics require either an internal bootstrap or a pointer path from a known static.

Transforms: `Transform.m_LocalPosition` plus the parent chain; or `Transform::get_position` / `Transform::get_rotation` invoked internally. For external, cache world positions via the transform hierarchy or read the cached world position field if the build exposes one. Bones: `SkinnedMeshRenderer.bones` (array of Transform*) or the Animator's humanoid bones.

Camera: `Camera.main` static → `worldToCameraMatrix` and `projectionMatrix`, or call `Camera::WorldToScreenPoint` ([Unity docs](https://docs.unity3d.com/ScriptReference/Camera.WorldToScreenPoint.html)). Screen origin bottom-left — flip Y. Unity stores matrices column-major ([Matrix4x4](https://docs.unity3d.com/ScriptReference/Matrix4x4.html)).

## Unity il2cpp

Modules: `GameAssembly.dll` (native), `global-metadata.dat` (metadata). [Il2CppDumper](https://github.com/Perfare/Il2CppDumper)/[Cpp2IL](https://github.com/SamboyCoding/Cpp2IL) gives `dump.cs` with class fields and method RVAs.

- Class statics: `Il2CppClass` + `static_fields` (pointer to the static block). Field offsets in the dump are relative to the object/static block.
- Encrypted statics: some titles (e.g. Rust) encrypt static blocks and global pointers (reported, not verified). `dump.cs` gives the field offset, but the value needs the decrypt routine located in `GameAssembly.dll` — budget a reversing step for that chain. The gchandle table (`il2cpp_gchandle_get_target`; slot = handle >> 1, stride 0x10) is a common external fallback when the static block is wrapped.
- Instance offsets: from `dump.cs` (`// 0x18` comments) or `il2cpp_field_get_offset`.
- Arrays: `Il2CppArray` length at `+0x18`, data at `+0x20` (verify per Unity version). `List<T>`: `_items` at `+0x10`, `_size` at `+0x18` (typical — verify in dump).
- Transforms: `Component.transform` pointer → `Transform` methods `get_position`, `get_rotation`, or read the cached matrix. Bones: `SkinnedMeshRenderer.bones`, or humanoid bone transforms via Animator.
- Camera: `Camera::get_main` → `get_worldToCameraMatrix` / `get_projectionMatrix`, or `WorldToScreenPoint`.
- Names/health: field offsets straight from the dump; strings are `Il2CppString` (length at `+0x10`, UTF-16 chars at `+0x14`).

Internal is much easier for il2cpp: resolve `il2cpp_domain_get`, `il2cpp_domain_get_assemblies`, `il2cpp_class_from_name`, `il2cpp_class_get_field_from_name`, `il2cpp_field_get_offset`, then call game methods by RVA. External is viable but needs a dumper to resolve statics.

## Unreal Engine 4/5

Modules: the shipping exe (UE4 ships monolithic by default) plus `-Win64-Shipping.dll` variants. SDK offsets from [Dumper-7](https://github.com/Encryqed/Dumper-7) for the exact build.

Chains:

- `GWorld` (global) → `UWorld` → `PersistentLevel` (`ULevel*`) → `Actors` (`TArray<AActor*>`: data pointer, count, capacity).
- `GWorld` → `OwningGameInstance` → `LocalPlayers` (TArray) → `ULocalPlayer` → `PlayerController` → `AcknowledgedPawn`, `PlayerCameraManager`.
- `PlayerCameraManager` → `CameraCache.POV` (location, rotation, FOV) or the current `GetCameraCachePOV` result. FOV is horizontal degrees (verify per title and aspect-ratio settings).
- Actor: `RootComponent` → `RelativeLocation`/component-to-world; health/team/name are game-class fields at SDK offsets.
- Bones: `USkeletalMeshComponent` → `GetSocketLocation(FName)` / `GetBoneMatrix` internally; external via the component's bone array (component-to-world transform + bone matrices) — expensive and SDK-version sensitive, often better internal.
- Visibility: `LineTraceSingleByChannel`/`LineOfSightTo` internally; external has no reliable trace.
- Names: `GNames` in UE4 (`TNameEntryArray`), `FNamePool` in UE5. Use Dumper-7 output, don't hand-walk the pool.

`GWorld` and `GObjects` are signatures or global offsets per build. Dumper-7 prints them. Actor iteration must skip pending-kill actors (`bPendingKillPending`/`IsPendingKill`) and non-target classes.

## Custom / unknown engine

Ship a working skeleton and the recipe to fill it:

1. Cheat Engine: attach, find a value you can change in-game (health, ammo, position component).
2. "Find what writes/accesses" → note the instruction and base register.
3. Pointer scan for a stable path from a module (max level 3–5, allow static offsets), verify after a game restart.
4. Entity array: look for a repeated struct with a constant stride; the view matrix is often near the renderer and can be found by scanning floats that change with camera rotation.
5. Put the resulting `module + offset` chain in the offsets block; entity stride and field offsets as constants.

Walking skeleton:

```cpp
// fragment: not standalone; missing <cstdint>, Read<T>, Vec3, moduleBase, off namespace.
uintptr_t base = moduleBase + off::entityList;      // FILL from pointer scan
for (int i = 0; i < off::maxEntities; ++i) {
    uintptr_t e = Read<uintptr_t>(base + i * off::entityStride);
    if (!e) continue;
    Vec3 pos = Read<Vec3>(e + off::origin);
    int hp   = Read<int>(e + off::health);
    // ...
}
```

## Pattern scanning notes

- Scan the module's executable range: `base + SizeOfHeaders` to `base + SizeOfImage`, or parse the `.text` section from the PE headers for tight scans.
- Signature bytes with `?` wildcards; compare only non-wildcard bytes. Read the whole range once into a buffer, not one RPM per offset.
- RIP-relative resolution for `48 8B 05 <rel32>`: `target = addr + 7 + *(int32_t*)(addr + 3)`. Match instruction lengths per opcode — don't hardcode 7 for every pattern.
- Cache scan results per process lifetime; re-scan on module reload.
