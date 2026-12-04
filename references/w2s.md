# World-to-Screen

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

```cpp
struct Vec3 { float x, y, z; };
struct Vec2 { float x, y; };
static inline float Dot(const Vec3& a, const Vec3& b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static inline Vec3  Sub(const Vec3& a, const Vec3& b) { return { a.x-b.x, a.y-b.y, a.z-b.z }; }
static inline Vec3  Cross(const Vec3& a, const Vec3& b) {
    return { a.y*b.z - a.z*b.y, a.z*b.x - a.x*b.z, a.x*b.y - a.y*b.x };
}

// Row-major 4x4, translation at m[12..14]. Source 1/2, most D3D titles.
bool W2S_RowMajor(const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const float cx = p.x*m[0] + p.y*m[4] + p.z*m[8]  + m[12];
    const float cy = p.x*m[1] + p.y*m[5] + p.z*m[9]  + m[13];
    const float cw = p.x*m[3] + p.y*m[7] + p.z*m[11] + m[15];
    if (cw < 0.001f) return false;                 // behind camera / on plane
    const float ndcX = cx / cw;
    const float ndcY = cy / cw;
    out.x = (w * 0.5f) * (1.0f + ndcX);
    out.y = (h * 0.5f) * (1.0f - ndcY);            // flip: overlay origin is top-left
    return true;
}
```

Sanity: `m[15]` is typically 1 for a pure view-projection. If `w` at screen center is near zero, the matrix is transposed — swap the index pattern: `cx = p.x*m[0] + p.y*m[1] + p.z*m[2] + m[3]`, `cy` from `m[4..7]`, `cw` from `m[12..15]`.

## Unreal POV (rotation + FOV)

`PlayerCameraManager` gives location, `FRotator` (pitch, yaw, roll) and horizontal FOV. Build the basis, dot, scale.

```cpp
struct FRotator { float pitch, yaw, roll; };

// Unreal: X forward, Y right, Z up. FOV is horizontal degrees.
bool W2S_Unreal(const Vec3& camLoc, const FRotator& rot, float fovDeg,
                const Vec3& p, Vec2& out, int w, int h) {
    const float d2r = 3.14159265f / 180.0f;
    const float sp = sinf(rot.pitch * d2r), cp = cosf(rot.pitch * d2r);
    const float sy = sinf(rot.yaw   * d2r), cy = cosf(rot.yaw   * d2r);

    const Vec3 fwd   { cp*cy, cp*sy, sp };
    const Vec3 right { -sy,   cy,    0.0f };
    const Vec3 up    = Cross(fwd, right);          // (0,0,1) at zero pitch/yaw

    const Vec3 d  = Sub(p, camLoc);
    const float z = Dot(d, fwd);
    if (z < 1.0f) return false;                    // behind camera

    const float scale = (w * 0.5f) / tanf(fovDeg * d2r * 0.5f);
    out.x = w * 0.5f + Dot(d, right) / z * scale;
    out.y = h * 0.5f - Dot(d, up)    / z * scale; // Y down
    return true;
}
```

Roll is ignored; add a Z-axis rotation of `right`/`up` by roll only if the game uses camera roll (spectator/freecam). If the title reports vertical FOV instead, compute `scaleY` from vertical FOV and `scaleX = scaleY * aspect`.

## Unity (column-major view-projection)

Read `Camera.worldToCameraMatrix` and `Camera.projectionMatrix` and multiply them (or read the combined matrix the renderer uses). Unity `Matrix4x4` is stored column-major: `m[0..3]` is column 0.

```cpp
// m = projection * view, column-major storage, column-vector multiply.
bool W2S_Unity(const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const float cx = m[0]*p.x + m[4]*p.y + m[8] *p.z + m[12];
    const float cy = m[1]*p.x + m[5]*p.y + m[9] *p.z + m[13];
    const float cw = m[3]*p.x + m[7]*p.y + m[11]*p.z + m[15];
    if (cw < 0.001f) return false;
    const float nx = cx / cw;                      // NDC -1..1
    const float ny = cy / cw;
    out.x = (nx * 0.5f + 0.5f) * w;
    out.y = (1.0f - (ny * 0.5f + 0.5f)) * h;       // Unity screen origin is bottom-left
    return true;
}
```

Unity also has `WorldToScreenPoint`, which already returns bottom-left pixels — flip Y once, not twice.

## Calibration when the convention is unknown

A point on the camera forward axis always projects to the screen center. If engine eye position and forward vector are readable, test the candidate modes on `eye + forward * 500` and keep the one landing nearest `(w/2, h/2)` inside the viewport:

```cpp
enum class ProjMode { RowMajorFlipY, RowMajorNoFlip, TransposedFlipY, TransposedNoFlip };

bool Project(ProjMode mode, const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const bool t = (mode == ProjMode::TransposedFlipY || mode == ProjMode::TransposedNoFlip);
    const bool flip = (mode == ProjMode::RowMajorFlipY || mode == ProjMode::TransposedFlipY);
    const int i0 = t ? 0 : 0, i1 = t ? 1 : 4, i2 = t ? 2 : 8,  i3 = t ? 3 : 12;
    const int j0 = t ? 4 : 1, j1 = t ? 5 : 5, j2 = t ? 6 : 9,  j3 = t ? 7 : 13;
    const int k0 = t ? 12 : 3, k1 = t ? 13 : 7, k2 = t ? 14 : 11, k3 = 15;
    const float cx = p.x*m[i0] + p.y*m[i1] + p.z*m[i2] + m[i3];
    const float cy = p.x*m[j0] + p.y*m[j1] + p.z*m[j2] + m[j3];
    const float cw = p.x*m[k0] + p.y*m[k1] + p.z*m[k2] + m[k3];
    if (cw < 0.001f) return false;
    const float nx = cx / cw, ny = cy / cw;
    out.x = (nx * 0.5f + 0.5f) * w;
    out.y = (flip ? (1.0f - (ny * 0.5f + 0.5f)) : (ny * 0.5f + 0.5f)) * h;
    return true;
}
```

Score each mode once at startup (or on hotkey), cache the winner in config, and use only that mode for the session. Do not re-calibrate per frame — a bad frame (respawn, camera cut) flips the mode and the overlay strobes.

## Overlay math

- Use the game's client rect, not the desktop: borderless vs windowed changes the origin. `GetClientRect(hwnd)` + `ClientToScreen` for the overlay position.
- DPI: call `SetProcessDpiAwarenessContext(PER_MONITOR_AWARE_V2)` before creating the window; otherwise Windows bitmap-stretches the overlay and every coordinate is off.
- Scale box thickness, font size, and health bar width with distance or a user slider; at 1080p a 1px box is invisible, at 4K it's half a pixel after DPI scaling.
- Clip: points that project far outside the screen still have valid `w`; cull with a margin (`-64 .. w+64`), and never divide by a tiny `w`.
