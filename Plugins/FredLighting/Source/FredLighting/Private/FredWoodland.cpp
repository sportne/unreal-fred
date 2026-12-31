#include "FredWoodland.h"

// Packaged GTX profile. The crown fitting and handoff follow the measured
// tools/regional/horizon/Woodland.cpp comparison, including its aerial tradeoff.
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Math/RandomStream.h"
#include "Misc/CoreDelegates.h"
#include "UObject/UObjectGlobals.h"
#include "UnrealEngine.h"

namespace FredWoodland
{
DEFINE_LOG_CATEGORY_STATIC(LogFredWoodland, Log, All);

static TAutoConsoleVariable<int32> Enable(TEXT("fred.Woodland"), 0,
    TEXT("Group distant regional woodland (0 off, 1 on). Read once at map startup."));

using FTree = UInstancedStaticMeshComponent;
constexpr int32 Start = 100000; // cm
constexpr int32 Horizon = 10000000; // Positive end required for GPU instance minimum. Beyond the city.
constexpr double Reach = 2400.;
constexpr const TCHAR* Species[] = {
    TEXT("BroadTree"), TEXT("TallWood"), TEXT("MatureShade"), TEXT("StreetTree")
};

static FIntPoint Cell(const FVector& P, double Size)
{
    return FIntPoint(FMath::FloorToInt32(P.X / Size), FMath::FloorToInt32(P.Y / Size));
}

static bool SupportsHandoff(UWorld* World)
{
    const auto* Cull = IConsoleManager::Get().FindConsoleVariable(TEXT("r.CullInstances"));
    const auto* PC = World->GetFirstPlayerController();
    const auto& Settings = GetCachedScalabilityCVars();
    return PC && PC->PlayerCameraManager && Cull && Cull->GetInt() == 1 &&
        FMath::IsNearlyEqual(Settings.ViewDistanceScale, 1.f) &&
        FMath::IsNearlyEqual(Settings.CalculateFieldOfViewDistanceScale(PC->PlayerCameraManager->GetFOVAngle()), 1.f);
}

struct FStem
{
    FTree* Source;
    int32 Kind, Seed;
    FTransform Shape;
    FVector Center, Extent;
    int32 Neighbors = 0;
    int32 Peak = INDEX_NONE;
    double Best = Reach * Reach;

    double Top() const { return Center.Z + Extent.Z; }
    double Grade() const { return Shape.GetTranslation().Z; }
};

// Prioritize the actual highest crowns. A shorter stem between two peaks
// belongs to the closer compatible peak. Cross both owner and species seams.
static void Assign(TArray<FStem>& Stems)
{
    TMap<FIntPoint,TArray<int32>> Grid;
    TArray<int32> Order;
    for (int32 I = 0; I < Stems.Num(); ++I)
    {
        FStem& S = Stems[I];
        if (S.Kind >= 2) { S.Peak = I; continue; } // individual shade and street trees
        Grid.FindOrAdd(Cell(S.Center, Reach)).Add(I);
        Order.Add(I);
    }
    auto Visit = [&](int32 I, auto Test)
    {
        const FStem& A = Stems[I];
        const FIntPoint Key = Cell(A.Center, Reach);
        for (int32 X = -1; X <= 1; ++X)
        for (int32 Y = -1; Y <= 1; ++Y)
        {
            const auto* Bucket = Grid.Find(Key + FIntPoint(X, Y));
            if (!Bucket) { continue; }
            for (int32 J : *Bucket)
            {
                FStem& B = Stems[J];
                if (I != J && FMath::Abs(A.Grade() - B.Grade()) < 400.)
                {
                    Test(B, (A.Center - B.Center).SizeSquared2D());
                }
            }
        }
    };
    for (int32 I : Order)
    {
        Visit(I, [&](FStem&, double D2) { Stems[I].Neighbors += D2 < 1800. * 1800.; });
    }
    Order.Sort([&](int32 I, int32 J)
    {
        const double A = Stems[I].Top(), B = Stems[J].Top();
        return A == B ? I < J : A > B;
    });
    for (int32 I : Order)
    {
        FStem& A = Stems[I];
        if (A.Peak != INDEX_NONE) { continue; }
        A.Peak = I;
        A.Best = 0.;
        Visit(I, [&](FStem& B, double D2)
        {
            if (D2 >= B.Best || B.Top() > A.Top()) { return; }
            // Preserve gaps at sparse edges and shorten the reach at height breaks.
            const double Radius = A.Neighbors < 4 || B.Neighbors < 4 ? 1300. :
                (A.Top() - B.Top() > 800. ? Reach * .72 : Reach);
            if (D2 < Radius * Radius) { B.Peak = I; B.Best = D2; }
        });
    }
}

struct FStand
{
    int32 Count = 0;
    double Area = 0., X = 0., Y = 0., XX = 0., XY = 0., YY = 0.;

    void Add(const FStem& S, const FVector& Peak)
    {
        ++Count;
        Area += S.Extent.X * S.Extent.Y;
        const FVector Offset = S.Center - Peak;
        X += Offset.X;
        Y += Offset.Y;
        XX += Offset.X * Offset.X;
        XY += Offset.X * Offset.Y;
        YY += Offset.Y * Offset.Y;
    }

    FTransform Fit(const FStem& S, FVector& Center, double& AreaAfter) const
    {
        Center = S.Center;
        if (Count == 1) { AreaAfter += Area; return S.Shape; }
        // Principal direction of this stand, with a bounded aspect ratio.
        // Retain the peak's height and original atlas. Match total plan area
        // except for the largest stands, where a 36 m width limits stretching.
        const double A = XX / Count - FMath::Square(X / Count);
        const double B = XY / Count - X * Y / (Count * Count);
        const double D = YY / Count - FMath::Square(Y / Count);
        const double Theta = .5 * FMath::Atan2(2. * B, A - D);
        const double Ratio = 1. + .5 * FMath::Sqrt(FMath::Square(A - D) + 4. * B * B)
            / (A + D + 120000.);
        const double Along = FMath::Min(1800., FMath::Sqrt(Area * Ratio));
        const double Across = Along / Ratio;
        AreaAfter += Along * Across;
        Center += FVector(X, Y, 0.) * (.8 / Count);
        const auto Box = S.Source->GetStaticMesh()->GetBounds();
        const FVector Scale(Along / Box.BoxExtent.X, Across / Box.BoxExtent.Y, S.Shape.GetScale3D().Z);
        const FQuat Rotation(FVector::UpVector, Theta);
        return FTransform(Rotation, Center - Rotation.RotateVector(Scale * Box.Origin), Scale);
    }
};

struct FTile
{
    FTree* Anchor = nullptr;
    TArray<FTransform> Local;
    TArray<FInstancedStaticMeshRandomSeed> Seeds;

    bool Append(const FStem& S, const FTransform& Shape)
    {
        if (!Anchor) { Anchor = S.Source; }
        if (Anchor->GetStaticMesh() != S.Source->GetStaticMesh() ||
            Anchor->GetMaterial(0) != S.Source->GetMaterial(0) ||
            Anchor->CastShadow != S.Source->CastShadow) { return false; }
        const FTransform Frame = Anchor->GetComponentTransform();
        auto& Reset = Seeds.AddDefaulted_GetRef();
        Reset.StartInstanceIndex = Local.Add(Shape.GetRelativeTransform(Frame));
        Reset.RandomSeed = S.Seed; // M_Tree_Mid uses PerInstanceRandom for tint.
        return (Local.Last() * Frame).Equals(Shape, .001);
    }

    bool Register(UWorld* World, TArray<FTree*>& Created)
    {
        auto* C = NewObject<FTree>(Anchor->GetOwner(), NAME_None, RF_Transient);
        Created.Add(C);
        C->SetCanEverAffectNavigation(false);
        C->SetGenerateOverlapEvents(false);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        if (!C->SetStaticMesh(Anchor->GetStaticMesh())) { return false; }
        C->SetMaterial(0, Anchor->GetMaterial(0));
        C->SetMobility(EComponentMobility::Static);
        C->SetCastShadow(Anchor->CastShadow);
        C->SetupAttachment(Anchor->GetAttachParent());
        C->SetRelativeTransform(Anchor->GetRelativeTransform());
        C->InstancingRandomSeed = Anchor->InstancingRandomSeed;
        C->AdditionalRandomSeeds = MoveTemp(Seeds);
        C->AddInstances(Local, false, false, false);
        C->InstanceMinDrawDistance = Start;
        C->SetCullDistances(Horizon, Horizon);
        C->SetForcedLodModel(2); // two crossed uprights and a cap
        C->RegisterComponentWithWorld(World);
        return C->IsRegistered() && C->GetInstanceCount() == Local.Num() &&
            C->GetComponentTransform().Equals(Anchor->GetComponentTransform(), .01);
    }
};

struct FMember
{
    TWeakObjectPtr<FTree> Component;
    TWeakObjectPtr<UStaticMesh> Mesh;
    int32 Count;
    int32 Kind; // INDEX_NONE for a replacement batch
};

struct FRun
{
    TWeakObjectPtr<UWorld> Active;
    TArray<FMember> Members;
    bool Enabled = false, Applied = false;
    double SetupMs = 0.;
    const TCHAR* Reason = TEXT("pending");
    int32 Components = 0, Instances = 0, Batches = 0, Far = 0, Singles = 0, Overlap = 0;
    double MaxOffset = 0., AreaRatio = 1.;

    bool Apply(UWorld* World)
    {
        Reason = TEXT("view-settings");
        if (!SupportsHandoff(World)) { return false; }

        Reason = TEXT("source");
        for (AActor* Actor : World->PersistentLevel->Actors)
        {
            if (!IsValid(Actor) || Actor->IsHidden()) { continue; }
            for (auto* Component : Actor->GetComponents())
            {
                auto* C = Cast<FTree>(Component);
                if (!IsValid(C) || !C->IsRegistered() || !C->GetStaticMesh()) { continue; }
                UStaticMesh* Mesh = C->GetStaticMesh();
                FString Path = Mesh->GetOutermost()->GetName();
                if (!Path.RemoveFromStart(TEXT("/Game/RegionalVegetation/Intermediate/SM_Mid_"))) { continue; }
                int32 Kind = 0;
                while (Kind < UE_ARRAY_COUNT(Species) && Path != Species[Kind]) { ++Kind; }
                if (Kind == UE_ARRAY_COUNT(Species)) { continue; }
                if (C->GetOwner() != Actor || C->GetCollisionEnabled() != ECollisionEnabled::NoCollision || !C->IsVisible() ||
                    C->bHiddenInGame || C->InstanceMinDrawDistance || C->InstanceStartCullDistance ||
                    C->InstanceEndCullDistance || C->LDMaxDrawDistance || C->CachedMaxDrawDistance ||
                    Mesh->GetNumLODs() != 2 || !C->GetMaterial(0) ||
                    C->GetMaterial(0)->GetName() != TEXT("M_Tree_Mid")) { return false; }
                Members.Add(FMember{C, Mesh, C->GetInstanceCount(), Kind});
                ++Components;
                Instances += C->GetInstanceCount();
            }
        }
        if (!Instances) { return false; }

        TArray<FStem> Stems;
        Stems.Reserve(Instances);
        for (const auto& M : Members)
        {
            auto* C = M.Component.Get();
            const auto Box = C->GetStaticMesh()->GetBounds();
            if (Box.BoxExtent.X <= 0. || Box.BoxExtent.Y <= 0.) { return false; }
            FRandomStream Stream(C->InstancingRandomSeed);
            int32 Reset = 0;
            for (int32 I = 0; I < C->GetInstanceCount(); ++I)
            {
                if (C->AdditionalRandomSeeds.IsValidIndex(Reset) &&
                    C->AdditionalRandomSeeds[Reset].StartInstanceIndex == I)
                {
                    Stream.Initialize(C->AdditionalRandomSeeds[Reset++].RandomSeed);
                }
                auto& S = Stems.AddDefaulted_GetRef();
                if (!C->GetInstanceTransform(I, S.Shape, true) || !S.Shape.IsValid()) { return false; }
                S.Source = C;
                S.Kind = M.Kind;
                S.Seed = Stream.GetCurrentSeed();
                Stream.GetFraction();
                S.Center = S.Shape.TransformPosition(Box.Origin);
                S.Extent = S.Shape.GetScale3D() * Box.BoxExtent;
            }
        }

        Reason = TEXT("fit");
        Assign(Stems);
        TMap<int32,FStand> Stands;
        for (const auto& S : Stems) { Stands.FindOrAdd(S.Peak).Add(S, Stems[S.Peak].Center); }
        TMap<FIntVector,FTile> Tiles;
        TArray<FVector> Centers;
        Centers.SetNumUninitialized(Stems.Num());
        double Before = 0., After = 0.;
        for (const auto& Entry : Stands)
        {
            const auto& S = Stems[Entry.Key];
            const auto& Stand = Entry.Value;
            FVector& Center = Centers[Entry.Key];
            const FTransform Proxy = Stand.Fit(S, Center, After);
            const auto Key = Cell(Center, 160000.);
            if (!Tiles.FindOrAdd(FIntVector(Key.X, Key.Y, S.Kind)).Append(S, Proxy)) { return false; }
            Before += Stand.Area;
            Singles += Stand.Count == 1;
        }
        // UE culls by transformed bounds center. The triangle inequality
        // guarantees the proxy starts before any of its member cards ends.
        for (const auto& S : Stems)
        {
            MaxOffset = FMath::Max(MaxOffset, FVector::Dist(S.Center, Centers[S.Peak]));
        }
        Overlap = FMath::CeilToInt32(MaxOffset) + 100;
        if (!(Before > 0.)) { return false; }
        AreaRatio = After / Before;
        Far = Stands.Num();
        if (Far >= Instances / 2 || !Singles || Overlap > 5000 || AreaRatio < .90) { return false; }

        Reason = TEXT("registration");
        TArray<FTree*> Created;
        for (auto& Entry : Tiles)
        {
            if (!Entry.Value.Register(World, Created))
            {
                for (auto* C : Created) { C->DestroyComponent(); }
                return false;
            }
        }
        // Register all replacements before touching any originals. Cull whole
        // components outside the near range plus their bounding sphere.
        for (const auto& M : Members)
        {
            auto* C = M.Component.Get();
            C->SetCullDistances(Start + Overlap, Start + Overlap);
            C->SetCullDistance(Start + Overlap + float(C->Bounds.SphereRadius) + 1000.f);
        }
        for (auto* C : Created)
        {
            Members.Add(FMember{C, C->GetStaticMesh(), C->GetInstanceCount(), INDEX_NONE});
        }
        Batches = Created.Num();
        Reason = TEXT("verification");
        if (!Verify(World))
        {
            Restore();
            return false;
        }
        Reason = TEXT("active");
        return true;
    }

    // All original distances were checked to be zero before any changes.
    void Restore()
    {
        for (const auto& M : Members)
        {
            auto* C = M.Component.Get();
            if (!C) { continue; }
            if (M.Kind == INDEX_NONE) { C->DestroyComponent(); }
            else
            {
                C->SetCullDistances(0, 0);
                C->SetCullDistance(0.f);
            }
        }
    }

    bool Verify(UWorld* World) const
    {
        if (!World || World != Active.Get() || !SupportsHandoff(World)) { return false; }
        int32 Total = 0, Proxies = 0;
        for (const auto& M : Members)
        {
            auto* C = M.Component.Get();
            const bool Proxy = M.Kind == INDEX_NONE;
            if (!C || !C->IsRegistered() || C->GetWorld() != World || !C->GetOwner() || C->GetOwner()->IsHidden() ||
                !C->IsVisible() || C->bHiddenInGame || !M.Mesh.IsValid() || C->GetStaticMesh() != M.Mesh.Get() ||
                C->GetInstanceCount() != M.Count || C->GetCollisionEnabled() != ECollisionEnabled::NoCollision ||
                !C->GetMaterial(0) || C->GetMaterial(0)->GetName() != TEXT("M_Tree_Mid") ||
                C->InstanceMinDrawDistance != (Proxy ? Start : 0) ||
                C->InstanceEndCullDistance != (Proxy ? Horizon : Start + Overlap) ||
                (Proxy && (C->GetForcedLodModel() != 2 || C->AdditionalRandomSeeds.Num() != M.Count)) ||
                (!Proxy && C->LDMaxDrawDistance < Start + Overlap + C->Bounds.SphereRadius))
            {
                return false;
            }
            if (Proxy) { Proxies += M.Count; }
            else { Total += M.Count; }
        }
        return Total == Instances && Proxies == Far && Members.Num() == Components + Batches;
    }

    void Report(bool Status, bool Ok) const
    {
        UE_LOG(LogFredWoodland, Display,
            TEXT("%senabled=%d ok=%d components=%d instances=%d batches=%d far=%d singles=%d start_cm=%d overlap_cm=%d max_offset_cm=%.1f area_ratio=%.4f setup_ms=%.1f reason=%s"),
            Status ? TEXT("status ") : TEXT(""), int32(Enabled), int32(Ok), Components, Instances, Batches,
            Far, Singles, Enabled ? Start : 0, Overlap, MaxOffset, AreaRatio, SetupMs,
            Applied && !Ok ? TEXT("drift") : Reason);
    }
};

// Packaged single-player game. Keep only weak references after construction.
static FRun Run;
static FDelegateHandle LoadHandle, CleanupHandle, FrameHandle;
static uint64 LoadFrame;

static void CancelPending()
{
    FCoreDelegates::OnBeginFrame.Remove(FrameHandle);
    FrameHandle.Reset();
}

static void BeginFrame()
{
    // UE 5.9 executes -ExecCmds at the end of the first frame, then applies
    // scalability sinks just before the next OnBeginFrame.
    if (GFrameCounter == LoadFrame) { return; }
    CancelPending();
    UWorld* World = Run.Active.Get();
    if (!World) { return; }
    Run.Enabled = Enable.GetValueOnGameThread() == 1;
    Run.Reason = TEXT("disabled");
    if (Run.Enabled)
    {
        const double Begin = FPlatformTime::Seconds();
        Run.Applied = Run.Apply(World);
        Run.SetupMs = (FPlatformTime::Seconds() - Begin) * 1000.;
        if (!Run.Applied) { Run.Members.Empty(); }
    }
    Run.Report(false, !Run.Enabled || Run.Applied);
}

static void Loaded(UWorld* World)
{
    if (!World || !World->IsGameWorld() || World->GetNetMode() == NM_DedicatedServer ||
        World->GetOutermost()->GetName() != TEXT("/Game/World/Regional/L_RegionalStream") ||
        Run.Active.Get() == World) { return; }
    CancelPending();
    Run = FRun{};
    Run.Active = World;
    LoadFrame = GFrameCounter;
    FrameHandle = FCoreDelegates::OnBeginFrame.AddStatic(&BeginFrame);
}

static void Cleanup(UWorld* World, bool, bool)
{
    if (World != Run.Active.Get()) { return; }
    CancelPending();
    // The outgoing persistent level owns all transient batches.
    Run = FRun{};
}

static void Status(UWorld* World)
{
    if (!World || Run.Active.Get() != World)
    {
        UE_LOG(LogFredWoodland, Display, TEXT("status enabled=0 ok=0 reason=inactive"));
        return;
    }
    Run.Report(true, !FrameHandle.IsValid() && (!Run.Enabled || (Run.Applied && Run.Verify(World))));
}

static FAutoConsoleCommandWithWorld StatusCommand(TEXT("Fred.Woodland.Status"),
    TEXT("Check regional woodland components and log the startup result."),
    FConsoleCommandWithWorldDelegate::CreateStatic(&Status));

void Startup()
{
    LoadHandle = FCoreUObjectDelegates::PostLoadMapWithWorld.AddStatic(&Loaded);
    CleanupHandle = FWorldDelegates::OnWorldCleanup.AddStatic(&Cleanup);
}

void Shutdown()
{
    FCoreUObjectDelegates::PostLoadMapWithWorld.Remove(LoadHandle);
    FWorldDelegates::OnWorldCleanup.Remove(CleanupHandle);
    CancelPending();
    if (Run.Applied && Run.Active.IsValid()) { Run.Restore(); }
    Run = FRun{};
}
}
#endif
