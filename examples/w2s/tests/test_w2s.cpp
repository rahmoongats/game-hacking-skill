#include "w2s.h"

#include <cmath>
#include <iostream>

namespace {

int failures = 0;

void Check(bool condition, const char* expression, const char* file, int line) {
    if (!condition) {
        std::cerr << file << ':' << line << ": CHECK failed: " << expression << '\n';
        ++failures;
    }
}

void CheckNear(float actual, float expected, float tolerance, const char* file, int line) {
    if (std::fabs(actual - expected) > tolerance) {
        std::cerr << file << ':' << line << ": expected " << expected << ", got " << actual
                  << '\n';
        ++failures;
    }
}

}  // namespace

#define CHECK(condition) Check((condition), #condition, __FILE__, __LINE__)
#define CHECK_NEAR(actual, expected) CheckNear((actual), (expected), 1e-4f, __FILE__, __LINE__)

int main() {
    const float identity[16] = {
        1.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 1.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 1.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 1.0f,
    };
    Vec2 out{};

    // Identity projection: the origin lands at screen center.
    CHECK(W2S_RowMajor(identity, Vec3{0.0f, 0.0f, 0.0f}, out, 800, 600));
    CHECK_NEAR(out.x, 400.0f);
    CHECK_NEAR(out.y, 300.0f);

    // Matrix translation moves the projected point.
    const float translated[16] = {
        1.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 1.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 1.0f, 0.0f,
        0.5f, 0.25f, 0.0f, 1.0f,
    };
    CHECK(W2S_RowMajor(translated, Vec3{0.0f, 0.0f, 0.0f}, out, 800, 600));
    CHECK_NEAR(out.x, 600.0f);
    CHECK_NEAR(out.y, 225.0f);

    // Zero and negative w are behind the camera or on the plane.
    const float zeroW[16] = {
        1.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 1.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 1.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 0.0f,
    };
    CHECK(!W2S_RowMajor(zeroW, Vec3{0.0f, 0.0f, 0.0f}, out, 800, 600));
    const float negativeW[16] = {
        1.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 1.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 1.0f, 0.0f,
        0.0f, 0.0f, 0.0f, -1.0f,
    };
    CHECK(!W2S_RowMajor(negativeW, Vec3{0.0f, 0.0f, 0.0f}, out, 800, 600));

    // Row-major Y flip: positive NDC Y is higher on a top-left overlay.
    Vec2 above{};
    Vec2 below{};
    CHECK(W2S_RowMajor(identity, Vec3{0.0f, 0.5f, 0.0f}, above, 800, 600));
    CHECK(W2S_RowMajor(identity, Vec3{0.0f, -0.5f, 0.0f}, below, 800, 600));
    CHECK_NEAR(above.y, 150.0f);
    CHECK_NEAR(below.y, 450.0f);
    CHECK(above.y < below.y);

    // Unity stores the combined matrix column-major and flips Y at the end.
    const float unity[16] = {
        2.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 2.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 1.0f,
        0.0f, 0.0f, 0.0f, 0.0f,
    };
    CHECK(W2S_Unity(unity, Vec3{1.0f, 1.0f, 2.0f}, out, 1920, 1080));
    CHECK_NEAR(out.x, 1920.0f);
    CHECK_NEAR(out.y, 0.0f);

    // Unreal POV at zero yaw/pitch: forward is +X, right is +Y, up is +Z.
    CHECK(W2S_Unreal(
        Vec3{0.0f, 0.0f, 0.0f},
        FRotator{0.0f, 0.0f, 0.0f},
        90.0f,
        Vec3{100.0f, 0.0f, 0.0f},
        out,
        1000,
        1000
    ));
    CHECK_NEAR(out.x, 500.0f);
    CHECK_NEAR(out.y, 500.0f);
    CHECK(W2S_Unreal(
        Vec3{0.0f, 0.0f, 0.0f},
        FRotator{0.0f, 0.0f, 0.0f},
        90.0f,
        Vec3{100.0f, 100.0f, 0.0f},
        out,
        1000,
        1000
    ));
    CHECK_NEAR(out.x, 1000.0f);
    CHECK_NEAR(out.y, 500.0f);
    CHECK(W2S_Unreal(
        Vec3{0.0f, 0.0f, 0.0f},
        FRotator{0.0f, 0.0f, 0.0f},
        90.0f,
        Vec3{100.0f, 0.0f, 100.0f},
        out,
        1000,
        1000
    ));
    CHECK_NEAR(out.x, 500.0f);
    CHECK_NEAR(out.y, 0.0f);
    CHECK(!W2S_Unreal(
        Vec3{0.0f, 0.0f, 0.0f},
        FRotator{0.0f, 0.0f, 0.0f},
        90.0f,
        Vec3{-100.0f, 0.0f, 0.0f},
        out,
        1000,
        1000
    ));

    // Calibration modes: row-major reads x from m[0],m[4]; transposed from m[0],m[1].
    const float calibration[16] = {
        1.0f, 2.0f, 0.0f, 0.0f,
        3.0f, 4.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 0.0f,
        0.0f, 0.0f, 0.0f, 1.0f,
    };
    const Vec3 point{1.0f, 1.0f, 0.0f};

    CHECK(Project(ProjMode::RowMajorFlipY, calibration, point, out, 100, 100));
    CHECK_NEAR(out.x, 250.0f);
    CHECK_NEAR(out.y, -250.0f);

    CHECK(Project(ProjMode::RowMajorNoFlip, calibration, point, out, 100, 100));
    CHECK_NEAR(out.x, 250.0f);
    CHECK_NEAR(out.y, 350.0f);

    CHECK(Project(ProjMode::TransposedFlipY, calibration, point, out, 100, 100));
    CHECK_NEAR(out.x, 200.0f);
    CHECK_NEAR(out.y, -300.0f);

    CHECK(Project(ProjMode::TransposedNoFlip, calibration, point, out, 100, 100));
    CHECK_NEAR(out.x, 200.0f);
    CHECK_NEAR(out.y, 400.0f);

    if (failures != 0) {
        std::cerr << failures << " check(s) failed\n";
        return 1;
    }
    std::cout << "all w2s checks passed\n";
    return 0;
}
