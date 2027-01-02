#pragma once

#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"
#include "Materials/MaterialInstanceDynamic.h"

class UStaticMeshComponent;
class UWorld;
class ULevel;

namespace FredWet
{
// Model-space bounds in metres from the 2B shells, phase3l/caroline.py,
// phase3l/william.py and the Hall posts in phase3f/end_routes.py. The shader
// generator reads this same table. Heights approximate the canvas/soffit.
struct FShelter { double U0, V0, U1, V1, Z; };
inline constexpr FShelter Shelters[] = {
    {80.38, 25.96, 82.82, 27.08, 20.34}, // Hall, crown
    {8.10, 44.62, 9.42, 52.68, 15.24},   // 920 Caroline
    {8.57, 8.31, 11.48, 11.17, 16.32},   // Crown
    {8.12, 76.80, 9.28, 84.80, 16.976},  // Two Primitives, top edge
    {8.21, 100.40, 9.18, 106.34, 15.13}, // Picker's Supply
};

inline double RoofZ(double X, double Y)
{
    // 703 Lee's shelter is over grass, outside the material mask. Local
    // axes follow VGIN part 2311676. The Lee703 view (+64 cm eye offset)
    // puts the soffit at Z 933–936 cm. Allow 8 cm above it for the roof.
    if (FMath::Abs(X + 39887.5) < 800. && FMath::Abs(Y - 65785.5) < 800.)
    {
        const double A = X + 39887.5, B = Y - 65785.5;
        const double Span = A * .4663 + B * .8847, Depth = A * .8847 - B * .4663;
        if (Span >= 0. && Span <= 732. && Depth >= 0. && Depth <= 205.) { return 944.; }
    }
    const double U = (-2 * X + Y) * .004472135955;
    const double V = (X + 2 * Y) * .004472135955;
    for (const auto& S : Shelters)
    {
        if (U < S.U0 || U > S.U1 || V < S.V0 || V > S.V1) { continue; }
        double Z = S.Z;
        // The ground only needs the shared footprint and height cap.
        // Drops need the actual roof profile, including the turnover.
        if (&S == &Shelters[0])
        {
            Z = 19.116 + FMath::Sqrt(FMath::Max(0., 1.224*1.224 - FMath::Square(U - 81.60)));
        }
        else if (&S == &Shelters[3])
        {
            // Three canvas pitches from phase3l/caroline.py, sisters().
            const double D = FMath::Clamp(S.U1 - U, .031, 1.13);
            Z = D <= .69 ? FMath::Lerp(16.976, 15.716, (D-.031)/.659)
                : D <= .92 ? FMath::Lerp(15.716, 15.345, (D-.69)/.23)
                : FMath::Lerp(15.345, 15.155, (D-.92)/.21);
        }
        return (Z - 10.) * 100.;
    }
    return -1.e9;
}

struct FState
{
    void AddLevel(ULevel* Level);
    void RemoveLevel(ULevel* Level);
    void Tick(UWorld* World, const FVector& Eye, float Wet01, float Puddles01, float Dt);
    void Stop();
    FString Status() const;

private:
    struct FOverride
    {
        TWeakObjectPtr<UStaticMeshComponent> Mesh;
        int32 Index;
        TStrongObjectPtr<UMaterialInterface> Previous;
        UMaterialInstanceDynamic* Wet;
    };
    TMap<FName, TStrongObjectPtr<UMaterialInstanceDynamic>> Variants;
    using FOverrides = TArray<FOverride>;
    TMap<TWeakObjectPtr<ULevel>, FOverrides> Changes;
    static void Restore(FOverrides& Overrides);
    float Wetness = 0, Pools = 0;
    bool bActive = false;
};
}
