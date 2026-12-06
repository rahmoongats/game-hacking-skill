# World-to-Screen

> Last verified: 2026-12-06
> Scope: projection conventions and overlay math. `examples/w2s` is compiled and unit-tested; engine matrix conventions must be confirmed per build.
> Sources: [Unity Matrix4x4](https://docs.unity3d.com/ScriptReference/Matrix4x4.html), [Unity Camera.WorldToScreenPoint](https://docs.unity3d.com/ScriptReference/Camera.WorldToScreenPoint.html), [Microsoft DPI awareness](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process), [Direct3D transforms](https://learn.microsoft.com/en-us/windows/win32/direct3d9/transforms), [Epic Unreal docs](https://dev.epicgames.com/documentation/en-us/unreal-engine); verified against `examples/w2s/tests`.

A projection is just: transform world point into camera space, divide by the perspective `w`, map NDC to pixels, flip Y for a top-left screen. Every "wrong overlay" bug is one of those four steps done with the wrong convention. Decide the convention once, per engine, and keep it in one function.

## Conventions cheat sheet

| Source | Matrix storage | Multiply order | Translation | Y |
|---|---|---|---|---|
| Source 1/2 (D3D) | row-major | row vector × matrix (`p * M`) | `m[12..14]` | flip for top-left overlay |
| Unreal | camera POV, no matrix needed | basis dots | camera location | down already, no flip |
| Unity (GL) | column-major | matrix × column vector (`M * p`) | `m[12..14]` in storage | flip (origin bottom-left) |
| Generic D3D | row-major | `p * M` | `m[12..14]` | flip |

The trap: row-major with row vectors and column-major with column vectors produce **the same index arithmetic**. So the same code often "just works" on both — until a build transposes the matrix. When projections come out mirrored or offset, the fix is usually the transpose, not a sign tweak.

## Source 1 / Source 2 (row-major, row vector)

Compiled implementation: `examples/w2s/src/w2s.cpp` (`W2S_RowMajor`);
declaration: `examples/w2s/include/w2s.h`; tests:
`examples/w2s/tests/test_w2s.cpp`.

Sanity: `m[15]` is typically 1 for a pure view-projection. If `w` at screen center is near zero, the matrix is transposed — swap the index pattern: `cx = p.x*m[0] + p.y*m[1] + p.z*m[2] + m[3]`, `cy` from `m[4..7]`, `cw` from `m[12..15]`.

## Unreal POV (rotation + FOV)

`PlayerCameraManager` gives location, `FRotator` (pitch, yaw, roll) and horizontal FOV ([Unreal docs](https://dev.epicgames.com/documentation/en-us/unreal-engine)). Build the basis, dot, scale.

Compiled implementation: `examples/w2s/src/w2s.cpp` (`W2S_Unreal`);
declaration: `examples/w2s/include/w2s.h`; tests:
`examples/w2s/tests/test_w2s.cpp`.

Roll is ignored; add a Z-axis rotation of `right`/`up` by roll only if the game uses camera roll (spectator/freecam). If the title reports vertical FOV instead, compute `scaleY` from vertical FOV and `scaleX = scaleY * aspect`.

## Unity (column-major view-projection)

Read `Camera.worldToCameraMatrix` and `Camera.projectionMatrix` and multiply them (or read the combined matrix the renderer uses). Unity `Matrix4x4` is stored column-major: `m[0..3]` is column 0 ([Unity docs](https://docs.unity3d.com/ScriptReference/Matrix4x4.html)).

Compiled implementation: `examples/w2s/src/w2s.cpp` (`W2S_Unity`);
declaration: `examples/w2s/include/w2s.h`; tests:
`examples/w2s/tests/test_w2s.cpp`.

Unity also has [`WorldToScreenPoint`](https://docs.unity3d.com/ScriptReference/Camera.WorldToScreenPoint.html), which already returns bottom-left pixels — flip Y once, not twice.

## Calibration when the convention is unknown

A point on the camera forward axis always projects to the screen center. If engine eye position and forward vector are readable, test the candidate modes on `eye + forward * 500` and keep the one landing nearest `(w/2, h/2)` inside the viewport:

Compiled implementation of all four modes: `examples/w2s/src/w2s.cpp`
(`Project`); tests: `examples/w2s/tests/test_w2s.cpp`.

Score each mode once at startup (or on hotkey), cache the winner in config, and use only that mode for the session. Do not re-calibrate per frame — a bad frame (respawn, camera cut) flips the mode and the overlay strobes.

## Overlay math

- Use the game's client rect, not the desktop: borderless vs windowed changes the origin. `GetClientRect(hwnd)` + `ClientToScreen` for the overlay position.
- DPI: call `SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2)` before creating the window ([Microsoft docs](https://learn.microsoft.com/en-us/windows/win32/hidpi/setting-the-default-dpi-awareness-for-a-process)); otherwise Windows bitmap-stretches the overlay and every coordinate is off.
- Scale box thickness, font size, and health bar width with distance or a user slider; at 1080p a 1px box is invisible, at 4K it's half a pixel after DPI scaling.
- Clip: points that project far outside the screen still have valid `w`; cull with a margin (`-64 .. w+64`), and never divide by a tiny `w`.
