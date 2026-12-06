#include "w2s.h"

#include <cmath>

namespace {

constexpr float kPi = 3.14159265358979323846f;

float Dot(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

Vec3 Sub(const Vec3& a, const Vec3& b) {
    return {a.x - b.x, a.y - b.y, a.z - b.z};
}

Vec3 Cross(const Vec3& a, const Vec3& b) {
    return {
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x,
    };
}

}  // namespace

bool W2S_RowMajor(const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const float cx = p.x * m[0] + p.y * m[4] + p.z * m[8] + m[12];
    const float cy = p.x * m[1] + p.y * m[5] + p.z * m[9] + m[13];
    const float cw = p.x * m[3] + p.y * m[7] + p.z * m[11] + m[15];
    if (cw < 0.001f) {
        return false;
    }
    const float ndcX = cx / cw;
    const float ndcY = cy / cw;
    out.x = (static_cast<float>(w) * 0.5f) * (1.0f + ndcX);
    out.y = (static_cast<float>(h) * 0.5f) * (1.0f - ndcY);
    return true;
}

bool W2S_Unreal(
    const Vec3& camLoc,
    const FRotator& rot,
    float fovDeg,
    const Vec3& p,
    Vec2& out,
    int w,
    int h
) {
    const float d2r = kPi / 180.0f;
    const float sp = std::sin(rot.pitch * d2r);
    const float cp = std::cos(rot.pitch * d2r);
    const float sy = std::sin(rot.yaw * d2r);
    const float cy = std::cos(rot.yaw * d2r);

    const Vec3 fwd{cp * cy, cp * sy, sp};
    const Vec3 right{-sy, cy, 0.0f};
    const Vec3 up = Cross(fwd, right);

    const Vec3 d = Sub(p, camLoc);
    const float z = Dot(d, fwd);
    if (z < 1.0f) {
        return false;
    }

    const float scale = (static_cast<float>(w) * 0.5f) / std::tan(fovDeg * d2r * 0.5f);
    out.x = static_cast<float>(w) * 0.5f + Dot(d, right) / z * scale;
    out.y = static_cast<float>(h) * 0.5f - Dot(d, up) / z * scale;
    return true;
}

bool W2S_Unity(const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const float cx = m[0] * p.x + m[4] * p.y + m[8] * p.z + m[12];
    const float cy = m[1] * p.x + m[5] * p.y + m[9] * p.z + m[13];
    const float cw = m[3] * p.x + m[7] * p.y + m[11] * p.z + m[15];
    if (cw < 0.001f) {
        return false;
    }
    const float nx = cx / cw;
    const float ny = cy / cw;
    out.x = (nx * 0.5f + 0.5f) * static_cast<float>(w);
    out.y = (1.0f - (ny * 0.5f + 0.5f)) * static_cast<float>(h);
    return true;
}

bool Project(ProjMode mode, const float m[16], const Vec3& p, Vec2& out, int w, int h) {
    const bool transposed =
        mode == ProjMode::TransposedFlipY || mode == ProjMode::TransposedNoFlip;
    const bool flip = mode == ProjMode::RowMajorFlipY || mode == ProjMode::TransposedFlipY;

    const int i0 = 0;
    const int i1 = transposed ? 1 : 4;
    const int i2 = transposed ? 2 : 8;
    const int i3 = transposed ? 3 : 12;
    const int j0 = transposed ? 4 : 1;
    const int j1 = transposed ? 5 : 5;
    const int j2 = transposed ? 6 : 9;
    const int j3 = transposed ? 7 : 13;
    const int k0 = transposed ? 12 : 3;
    const int k1 = transposed ? 13 : 7;
    const int k2 = transposed ? 14 : 11;
    const int k3 = 15;

    const float cx = p.x * m[i0] + p.y * m[i1] + p.z * m[i2] + m[i3];
    const float cy = p.x * m[j0] + p.y * m[j1] + p.z * m[j2] + m[j3];
    const float cw = p.x * m[k0] + p.y * m[k1] + p.z * m[k2] + m[k3];
    if (cw < 0.001f) {
        return false;
    }
    const float nx = cx / cw;
    const float ny = cy / cw;
    out.x = (nx * 0.5f + 0.5f) * static_cast<float>(w);
    out.y = (flip ? 1.0f - (ny * 0.5f + 0.5f) : ny * 0.5f + 0.5f) * static_cast<float>(h);
    return true;
}
