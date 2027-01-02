#include "FredRain.h"
#include "FredWet.h"

#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Math/RandomStream.h"
#include "Math/RotationMatrix.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "UObject/UObjectGlobals.h"

namespace FredRain
{
constexpr int32 Budget = 1024;
constexpr int32 ExtraBudget = 1536;
constexpr double Radius = 1100.; // cm. Match the outer fade in create_r20_rain.py.

bool FState::FLayer::Start(UWorld* World, const FVector& Eye, int32 Capacity, int32 Seed)
{
    UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr,
        TEXT("/Game/World/Regional/Lighting/SM_R20_Rain.SM_R20_Rain"));
    if (!Mesh || !Mesh->GetMaterial(0)) { return false; }

    auto* Batch = NewObject<UInstancedStaticMeshComponent>(GetTransientPackage(), NAME_None, RF_Transient);
    Batch->SetMobility(EComponentMobility::Movable);
    Batch->SetCanEverAffectNavigation(false);
    Batch->SetGenerateOverlapEvents(false);
    Batch->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Batch->SetCastShadow(false);
    Batch->SetVisibleInRayTracing(false);
    if (!Batch->SetStaticMesh(Mesh)) { return false; }

    // One allocation and one render batch for a shower. Park unused cards
    // inside the camera near clip, where the material is also fully faded.
    Cards.Init(FTransform(FQuat::Identity, Eye, FVector(.001)), Capacity);
    Batch->AddInstances(Cards, false, false, false);
    Batch->RegisterComponentWithWorld(World);
    if (!Batch->IsRegistered())
    {
        Batch->DestroyComponent();
        return false;
    }
    Field.Reset(Batch);
    FRandomStream Stream(Seed);
    const int32 Samples = 6 * Capacity;
    Drops.Reserve(Samples);
    for (int32 I = 0; I < Samples; ++I)
    {
        auto& D = Drops.AddDefaulted_GetRef();
        D.Position = Eye + FVector(Stream.FRandRange(-1100.f, 1100.f),
                                   Stream.FRandRange(-1100.f, 1100.f),
                                   Stream.FRandRange(-1100.f, 1100.f));
        // A slight east-southeast drift follows the painted cloud field.
        D.Velocity = FVector(Stream.FRandRange(43.f, 73.f), Stream.FRandRange(12.f, 32.f),
                             -Stream.FRandRange(550.f, 820.f));
        D.Width = Stream.FRandRange(.0029f, .0043f);
        D.Length = float(-D.Velocity.Z) * Stream.FRandRange(.019f, .026f);
    }
    return true;
}

// Recycle only at the faded boundary. A jump between travel presets can
// cross many diameters in a frame, so one subtraction isn't sufficient.
static double Wrap(double Offset)
{
    if (FMath::Abs(Offset) <= Radius) { return Offset; }
    return Offset - 2. * Radius * FMath::FloorToDouble((Offset + Radius) / (2. * Radius));
}

void FState::Tick(UWorld* World, FVector Eye, FRotator View, float Rain, float Dt, float Storm)
{
    if (!World || Rain <= 0.f)
    {
        if (Shower.Field || bFailed) { Stop(); }
        return;
    }
    TRACE_CPUPROFILER_EVENT_SCOPE(FredRain);
    if (Shower.Field && Shower.Field->GetWorld() != World) { Stop(); }
    if (bFailed) { return; }
    if ((!Shower.Field && !Shower.Start(World, Eye, Budget, 20317)) ||
        (Storm > 0.f && !Squall.Field && !Squall.Start(World, Eye, ExtraBudget, 49637)))
    {
        Stop();
        bFailed = true;
        return;
    }

    Submitted = Blocked = StormStreaks = 0;
    bSheltered = Eye.Z < FredWet::RoofZ(Eye.X, Eye.Y);
    const FVector Forward = View.Vector();
    if (Storm <= 0.f)
    {
        if (Squall.Field) { Squall.Stop(); }
        Phase = Gust = 0.;
        Draw(Shower, Eye, Forward, Rain, Dt, FVector::ZeroVector, 0.f);
        return;
    }

    // Both layers follow the same gust front. Finer spray bends further
    // downwind than the heavier drops, particularly as the gust peaks.
    Phase = FMath::Fmod(Phase + Dt * .23, 2. * UE_DOUBLE_PI);
    const double Strength = 325. + 105. * FMath::Sin(4. * Phase) + 60. * FMath::Sin(11. * Phase);
    const FVector Wind = FVector(Strength, 80. + 105. * FMath::Sin(3. * Phase), -90.) * Storm;
    Gust = Wind.Size2D();
    Draw(Shower, Eye, Forward, Rain, Dt, Wind, Storm);
    const int32 Before = Submitted;
    Draw(Squall, Eye, Forward, Rain * Storm, Dt, Wind * 1.24, Storm);
    StormStreaks = Submitted - Before;
}

void FState::Draw(FLayer& Layer, const FVector& Eye, const FVector& Forward, float Density,
                  float Dt, const FVector& Wind, float Storm)
{
    const int32 Count = FMath::RoundToInt(FMath::Min(Density, 1.f) * Layer.Drops.Num());
    const float Stretch = 1.f + Storm * (&Layer == &Squall ? .28f : .58f);
    int32 Used = 0;
    for (int32 I = 0; I < Count && Used < Layer.Cards.Num(); ++I)
    {
        FDrop& D = Layer.Drops[I];
        const FVector Velocity = D.Velocity + Wind;
        FVector Offset = D.Position + Velocity * Dt - Eye;
        Offset = FVector(Wrap(Offset.X), Wrap(Offset.Y), Wrap(Offset.Z));
        D.Position = Eye + Offset;
        const double Range2 = Offset.SizeSquared();
        if (Range2 > Radius * Radius || Range2 < 95. * 95.) { continue; }
        const double Range = FMath::Sqrt(Range2);
        if (FVector::DotProduct(Forward, Offset) < .45 * Range) { continue; }
        // Keep exterior drops visible when the camera stands under cover.
        // Reject a full streak if its leading end has reached the roof.
        const float Length = D.Length * Stretch;
        const double Bottom = D.Position.Z - .5 * Length;
        if (Bottom <= FredWet::RoofZ(D.Position.X, D.Position.Y))
        {
            ++Blocked;
            continue;
        }
        if (Storm > 0.f)
        {
            // The longer slanted cards can straddle a dripline.
            const FVector End = Velocity.GetSafeNormal() * (.5 * Length);
            if (Bottom <= FredWet::RoofZ(D.Position.X + End.X, D.Position.Y + End.Y) ||
                Bottom <= FredWet::RoofZ(D.Position.X - End.X, D.Position.Y - End.Y))
            {
                ++Blocked;
                continue;
            }
        }

        // Local Y is opposite velocity. Pivot around that axis to keep the
        // ribbon visible at oblique angles while preserving foreshortening.
        const FVector Across = FVector::CrossProduct(Offset, Velocity);
        const FQuat Facing = FRotationMatrix::MakeFromYX(-Velocity, Across).ToQuat();
        const FVector Scale(Range * D.Width * .01, Length * .01, 1.);
        Layer.Cards[Used++] = FTransform(Facing, D.Position, Scale);
    }
    Submitted += Used;
    const FTransform Hidden(FQuat::Identity, Eye, FVector(.001));
    for (int32 I = Used; I < Layer.Cards.Num(); ++I) { Layer.Cards[I] = Hidden; }
    // UE 5.9 tracks per-instance transforms. No scene proxy rebuild needed.
    Layer.Field->BatchUpdateInstancesTransforms(0, Layer.Cards, false, false, true);
}

void FState::FLayer::Stop()
{
    if (Field)
    {
        Field->DestroyComponent();
        Field.Reset();
    }
    Cards.Empty();
    Drops.Empty();
}

void FState::Stop()
{
    Shower.Stop();
    Squall.Stop();
    Phase = Gust = 0.;
    Submitted = Blocked = StormStreaks = 0;
    bSheltered = bFailed = false;
}

FString FState::Status() const
{
    return FString::Printf(TEXT("field=%d streaks=%d blocked=%d sheltered=%d rainError=%d stormStreaks=%d gust=%.1f"),
        int32(Shower.Field && Shower.Field->IsRegistered()), Submitted, Blocked, int32(bSheltered), int32(bFailed),
        StormStreaks, Gust);
}
}
