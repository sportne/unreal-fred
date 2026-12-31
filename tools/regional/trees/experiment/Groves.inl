// Optional standalone city experiment. Called once on the game thread by Fred.Canopy.
// All units in cm. No level, asset, streamed near tree or collision edits.
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Math/RandomStream.h"
#include "UnrealEngine.h"

namespace FredGroves
{
using FISM = UInstancedStaticMeshComponent;
constexpr int32 Overlap = 1200;
constexpr double Neighborhood = 1800.0;

struct FStem
{
    FISM* Source;
    FTransform World;
    FVector Center, Extent, Axis;
    int32 Seed;
    bool bInterior = false, bUsed = false;

    // Project an elliptical crown onto a proposed horizontal axis.
    double Radius(const FVector& Along) const
    {
        const double X = Along.X * Axis.X + Along.Y * Axis.Y;
        const double Y = Along.Y * Axis.X - Along.X * Axis.Y;
        return FMath::Sqrt(FMath::Square(X * Extent.X) + FMath::Square(Y * Extent.Y));
    }

    FIntPoint Cell() const
    {
        const FVector P = World.GetTranslation();
        return FIntPoint(FMath::FloorToInt32(P.X / Neighborhood), FMath::FloorToInt32(P.Y / Neighborhood));
    }
};

struct FCluster
{
    FTransform Shape;
    double AreaBefore, AreaAfter, Offset;
};

static bool Fit(const FStem& A, const FStem& B, FCluster& Pair)
{
    const double ZA = A.World.GetTranslation().Z, ZB = B.World.GetTranslation().Z;
    const double TopA = A.Center.Z + A.Extent.Z, TopB = B.Center.Z + B.Extent.Z;
    if (FMath::Abs(TopA - TopB) > 500. || FMath::Abs(ZA - ZB) > 220.) { return false; }

    FVector Along = B.Center - A.Center;
    Along.Z = 0.;
    const double D = Along.Size();
    if (D < 400. || D > 1400.) { return false; }
    Along /= D;
    const FVector Across(-Along.Y, Along.X, 0.);
    const double RA = A.Radius(Along), RB = B.Radius(Along);
    if (D > 1.20 * (RA + RB) || FMath::Min(RA, RB) < .67 * FMath::Max(RA, RB)) { return false; }

    // Match the outer ends of both crowns, the higher tip, and the combined
    // overhead footprint. Limit widening across the row and reject long gaps.
    const double HalfLength = (D + RA + RB) * .5;
    const double Width = FMath::Max(A.Radius(Across), B.Radius(Across));
    Pair.AreaBefore = A.Extent.X * A.Extent.Y + B.Extent.X * B.Extent.Y;
    const double HalfWidth = FMath::Clamp(Pair.AreaBefore / HalfLength, Width * .88, Width * 1.12);
    Pair.AreaAfter = HalfLength * HalfWidth;
    const double Ratio = Pair.AreaAfter / Pair.AreaBefore;
    if (Ratio < .86 || Ratio > 1.10 || HalfLength > 2.7 * HalfWidth) { return false; }

    const auto Bounds = A.Source->GetStaticMesh()->GetBounds();
    const double Base = FMath::Min(ZA, ZB);
    const FVector Scale(HalfLength / Bounds.BoxExtent.X, HalfWidth / Bounds.BoxExtent.Y,
        (FMath::Max(TopA, TopB) - Base) / (Bounds.Origin.Z + Bounds.BoxExtent.Z));
    const FQuat Rotation = Along.Rotation().Quaternion();
    FVector Center = A.Center + Along * (HalfLength - RA);
    Center.Z = Base + Scale.Z * Bounds.Origin.Z;
    Pair.Shape = FTransform(Rotation, Center - Rotation.RotateVector(Scale * Bounds.Origin), Scale);
    // The GPU tests transformed mesh bounds centers (not the stem). By the
    // triangle inequality this overlap covers both members for every view.
    Pair.Offset = FMath::Max(FVector::Dist(Center, A.Center), FVector::Dist(Center, B.Center));
    return Pair.Offset < Overlap - 100.;
}

// M_Tree_Mid multiplies atlas RGB by lerp(.19, .64, PerInstanceRandom).
// Re-index the existing random stream exactly for individual trees. For a pair
// select a value within 1/256 of their mean, using UE's own random generator.
struct FPalette
{
    int32 Seeds[256] = {};
    FPalette()
    {
        FRandomStream Stream(72635);
        for (int32 K = 0; K < 8192; ++K)
        {
            const int32 Seed = Stream.GetCurrentSeed();
            const int32 Bin = FMath::FloorToInt(Stream.GetFraction() * 256.f);
            Seeds[Bin] = Seed;
        }
    }
    int32 Average(int32 A, int32 B) const
    {
        const double Sum = double(FRandomStream(A).GetFraction()) + FRandomStream(B).GetFraction();
        return Seeds[FMath::FloorToInt(Sum * 128.)];
    }
};

struct FBatch
{
    TArray<FTransform> Transforms;
    TArray<FInstancedStaticMeshRandomSeed> Seeds;

    void Append(const FTransform& World, int32 Seed, const FTransform& Frame)
    {
        auto& Reset = Seeds.AddDefaulted_GetRef();
        Reset.StartInstanceIndex = Transforms.Add(World.GetRelativeTransform(Frame));
        Reset.RandomSeed = Seed;
    }

    bool Register(UWorld* World, FISM* Original, int32 MinDistance, int32 EndDistance, TArray<FISM*>& Created)
    {
        if (Transforms.IsEmpty()) { return true; }
        auto* C = NewObject<FISM>(Original->GetOwner(), NAME_None, RF_Transient);
        Created.Add(C);
        C->SetCanEverAffectNavigation(false);
        C->SetGenerateOverlapEvents(false);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        // Configure while unregistered, before static mobility takes effect.
        if (!C->SetStaticMesh(Original->GetStaticMesh())) { return false; }
        C->SetMaterial(0, Original->GetMaterial(0));
        C->SetMobility(EComponentMobility::Static);
        C->SetCastShadow(Original->CastShadow);
        C->SetupAttachment(Original->GetAttachParent());
        C->SetRelativeTransform(Original->GetRelativeTransform());
        C->InstancingRandomSeed = Original->InstancingRandomSeed;
        C->AdditionalRandomSeeds = MoveTemp(Seeds);
        C->AddInstances(Transforms, false, false, false);
        C->InstanceMinDrawDistance = MinDistance;
        C->SetCullDistances(EndDistance, EndDistance);
        if (MinDistance)
        {
            C->SetForcedLodModel(2); // R15 two crossed uprights and cap.
        }
        else if (EndDistance)
        {
            // Avoid submitting the member batch on the opposite side of the city.
            // The sphere radius also protects center-based CPU distance tests.
            C->SetCullDistance(EndDistance + float(Original->Bounds.SphereRadius) + 1000.f);
        }
        C->RegisterComponentWithWorld(World);
        return C->IsRegistered() && C->GetInstanceCount() == Transforms.Num()
            && C->GetComponentTransform().Equals(Original->GetComponentTransform(), .01)
            && C->GetCollisionEnabled() == ECollisionEnabled::NoCollision;
    }
};

// Batch only the pair proxies. Keep the same pairs, seeds, member culls
// and individual-tree batches in both experiments. A 1200 m tile combines
// four adjacent 600 m R5 owner cells and their separate edge strips.
struct FTile
{
    FISM* Anchor = nullptr;
    FBatch Proxies;

    bool Merge(FISM* C, const FBatch& Groups)
    {
        if (!Anchor) { Anchor = C; }
        if (Anchor->GetStaticMesh() != C->GetStaticMesh() || Anchor->GetMaterial(0) != C->GetMaterial(0)
            || Anchor->CastShadow != C->CastShadow) { return false; }
        const FTransform From = C->GetComponentTransform(), To = Anchor->GetComponentTransform();
        for (int32 I = 0; I < Groups.Transforms.Num(); ++I)
        {
            const FTransform Shape = Groups.Transforms[I] * From;
            Proxies.Append(Shape, Groups.Seeds[I].RandomSeed, To);
            if (!(Proxies.Transforms.Last() * To).Equals(Shape, .001)) { return false; }
        }
        return true;
    }
};

static bool Apply(UWorld* World, const TArray<UInstancedStaticMeshComponent*>& Source, int32 Meters,
    bool bBatch = false)
{
    const auto* Cull = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CullInstances"));
    if (!World || !World->IsGameWorld() || Meters < 250 || Meters > 10000 || !Cull || Cull->GetInt() != 1
        || !FMath::IsNearlyEqual(GetCachedScalabilityCVars().ViewDistanceScale, 1.f))
    {
        UE_LOG(LogFredCanopy, Warning, TEXT("groves requires 250..10000 meters, r.CullInstances=1, view scale=1"));
        return false;
    }

    const double Start = FPlatformTime::Seconds();
    TArray<FStem> Stems;
    TMap<FIntPoint, TArray<int32>> Grid;
    TArray<int32> Starts;
    Stems.Reserve(337813);
    for (auto* C : Source)
    {
        if (!IsValid(C) || !C->IsRegistered() || !C->GetStaticMesh() || !C->GetOwner()
            || C->GetOwner()->GetLevel() != World->PersistentLevel
            || !C->IsVisible() || C->bHiddenInGame || C->GetCollisionEnabled() != ECollisionEnabled::NoCollision
            || C->InstanceMinDrawDistance || C->InstanceEndCullDistance || C->GetStaticMesh()->GetNumLODs() != 2)
        {
            UE_LOG(LogFredCanopy, Warning, TEXT("groves unexpected original component %s"), *GetNameSafe(C));
            return false;
        }
        Starts.Add(Stems.Num());
        const auto Bounds = C->GetStaticMesh()->GetBounds();
        FRandomStream Stream(C->InstancingRandomSeed);
        int32 Reset = 0;
        for (int32 I = 0; I < C->GetInstanceCount(); ++I)
        {
            if (C->AdditionalRandomSeeds.IsValidIndex(Reset) && C->AdditionalRandomSeeds[Reset].StartInstanceIndex == I)
            {
                Stream.Initialize(C->AdditionalRandomSeeds[Reset++].RandomSeed);
            }
            const int32 ID = Stems.AddDefaulted();
            FStem& S = Stems[ID];
            S.Source = C;
            if (!C->GetInstanceTransform(I, S.World, true)) { return false; }
            S.Center = S.World.TransformPosition(Bounds.Origin);
            S.Extent = S.World.GetScale3D() * Bounds.BoxExtent;
            S.Axis = S.World.GetUnitAxis(EAxis::X);
            S.Seed = Stream.GetCurrentSeed();
            Stream.GetFraction();
            Grid.FindOrAdd(S.Cell()).Add(ID);
        }
    }
    if (Stems.Num() != 337813) { return false; }

    // Sample all meshes and both sides of ownership boundaries for density.
    auto Visit = [&](const FStem& S, auto Test)
    {
        const FIntPoint Key = S.Cell();
        for (int32 X = -1; X <= 1; ++X)
        for (int32 Y = -1; Y <= 1; ++Y)
        {
            const auto* Cell = Grid.Find(Key + FIntPoint(X, Y));
            if (!Cell) { continue; }
            for (const int32 ID : *Cell)
            {
                const FStem& T = Stems[ID];
                if (&S == &T || FMath::Min(T.Extent.X, T.Extent.Y) < 250.) { continue; }
                const FVector Delta = T.World.GetTranslation() - S.World.GetTranslation();
                const double D2 = Delta.SizeSquared2D();
                if (D2 <= Neighborhood * Neighborhood) { Test(ID, Delta, D2); }
            }
        }
    };

    int32 Interior = 0;
    for (int32 K = 0; K < Source.Num(); ++K)
    {
        auto* C = Source[K];
        const FString Name = C->GetStaticMesh()->GetName();
        if (Name != TEXT("SM_Mid_BroadTree") && Name != TEXT("SM_Mid_TallWood")) { continue; }
        // Only the two common woodland species are candidates. Preserve the
        // street trees and distinctive mature shade trees at all distances.
        const int32 First = Starts[K];
        for (int32 I = First; I < First + C->GetInstanceCount(); ++I)
        {
            FStem& S = Stems[I];
            int32 Sides = 0, Count = 0;
            Visit(S, [&](int32, const FVector& V, double)
            {
                ++Count;
                Sides |= FMath::Abs(V.X) > FMath::Abs(V.Y) ? (V.X > 0. ? 1 : 2) : (V.Y > 0. ? 4 : 8);
            });
            S.bInterior = Count >= 6 && Sides == 15;
            Interior += S.bInterior;
        }
    }

    const FPalette Palette;
    int32 Pairs = 0;
    TArray<FISM*> Created, Replaced;
    TMap<FIntVector, FTile> Tiles;
    auto Abort = [&]()
    {
        for (auto* Added : Created) { Added->DestroyComponent(); }
        UE_LOG(LogFredCanopy, Warning, TEXT("groves failed registration, originals retained"));
        return false;
    };
    // UE 5.9 only uploads the instance minimum if the end is positive.
    // 100 km is beyond the entire regional play area.
    auto RegisterGroups = [&](FISM* C, FBatch& Groups)
    {
        return Groups.Register(World, C, Meters * 100, 10000000, Created);
    };
    double AreaBefore = 0., AreaAfter = 0., MaxOffset = 0.;
    for (int32 K = 0; K < Source.Num(); ++K)
    {
        auto* C = Source[K];
        const FTransform Frame = C->GetComponentTransform();
        const int32 First = Starts[K], Last = First + C->GetInstanceCount();
        FBatch Groups, Members, Singles;
        double Before = 0., After = 0., Offset = 0.;
        for (int32 I = First; I < Last; ++I)
        {
            FStem& S = Stems[I];
            if (!S.bInterior || S.bUsed) { continue; }
            int32 Best = INDEX_NONE;
            double BestD2 = 1400. * 1400.;
            FCluster Chosen{};
            Visit(S, [&](int32 ID, const FVector&, double D2)
            {
                const FStem& T = Stems[ID];
                if (D2 > BestD2 || (D2 == BestD2 && Best != INDEX_NONE && ID >= Best)
                    || T.Source != C || !T.bInterior || T.bUsed) { return; }
                FCluster Candidate;
                if (!Fit(S, T, Candidate)) { return; }
                BestD2 = D2;
                Best = ID;
                Chosen = Candidate;
            });
            if (Best == INDEX_NONE) { continue; }
            FStem& T = Stems[Best];
            S.bUsed = T.bUsed = true;
            Groups.Append(Chosen.Shape, Palette.Average(S.Seed, T.Seed), Frame);
            Before += Chosen.AreaBefore;
            After += Chosen.AreaAfter;
            Offset = FMath::Max(Offset, Chosen.Offset);
        }
        // Avoid splitting a whole component for a handful of close matches.
        const int32 N = Groups.Transforms.Num();
        if (N < 8) { continue; }
        for (int32 I = First; I < Last; ++I)
        {
            const FStem& S = Stems[I];
            (S.bUsed ? Members : Singles).Append(S.World, S.Seed, Frame);
        }
        if (bBatch)
        {
            const FVector P = Frame.GetTranslation();
            const FIntVector Key(FMath::FloorToInt32(P.X / 120000.), FMath::FloorToInt32(P.Y / 120000.),
                C->GetStaticMesh()->GetName() == TEXT("SM_Mid_TallWood") ? 1 : 0);
            if (!Tiles.FindOrAdd(Key).Merge(C, Groups)) { return Abort(); }
        }
        else if (!RegisterGroups(C, Groups)) { return Abort(); }
        if (Members.Transforms.Num() != 2 * N
            || !Members.Register(World, C, 0, Meters * 100 + Overlap, Created)
            || !Singles.Register(World, C, 0, 0, Created))
        {
            return Abort();
        }
        Replaced.Add(C);
        Pairs += N;
        AreaBefore += Before;
        AreaAfter += After;
        MaxOffset = FMath::Max(MaxOffset, Offset);
    }
    if (!Pairs) { return false; }
    if (bBatch)
    {
        int32 Merged = 0;
        for (auto& Entry : Tiles)
        {
            FTile& Tile = Entry.Value;
            if (!RegisterGroups(Tile.Anchor, Tile.Proxies)) { return Abort(); }
            Merged += Tile.Proxies.Transforms.Num();
        }
        if (Merged != Pairs) { return Abort(); }
    }
    for (auto* C : Replaced) { C->SetHiddenInGame(true, false); }
    UE_LOG(LogFredCanopy, Display,
        TEXT("groves meters=%d overlap_cm=%d max_offset_cm=%.1f interior=%d pairs=%d singles=%d far=%d hidden=%d created=%d pair_area_ratio=%.5f setup_ms=%.1f batched=%d proxy_batches=%d"),
        Meters, Overlap, MaxOffset, Interior, Pairs, Stems.Num()-2*Pairs, Stems.Num()-Pairs, Replaced.Num(),
        Created.Num(), AreaAfter / AreaBefore, (FPlatformTime::Seconds() - Start) * 1000.,
        int32(bBatch), bBatch ? Tiles.Num() : Replaced.Num());
    return true;
}
}
