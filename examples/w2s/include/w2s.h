#pragma once

struct Vec2 {
    float x = 0.0f;
    float y = 0.0f;
};

struct Vec3 {
    float x = 0.0f;
    float y = 0.0f;
    float z = 0.0f;
};

struct FRotator {
    float pitch = 0.0f;
    float yaw = 0.0f;
    float roll = 0.0f;
};

enum class ProjMode {
    RowMajorFlipY,
    RowMajorNoFlip,
    TransposedFlipY,
    TransposedNoFlip,
};

bool W2S_RowMajor(const float m[16], const Vec3& p, Vec2& out, int w, int h);
bool W2S_Unreal(
    const Vec3& camLoc,
    const FRotator& rot,
    float fovDeg,
    const Vec3& p,
    Vec2& out,
    int w,
    int h
);
bool W2S_Unity(const float m[16], const Vec3& p, Vec2& out, int w, int h);
bool Project(ProjMode mode, const float m[16], const Vec3& p, Vec2& out, int w, int h);
