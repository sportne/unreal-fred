// Opt-in diagnostics for the packaged city. No ticking, camera writes or changes to solids.
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR

#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "UnrealEngine.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredDistance, Log, All);

namespace FredDistance
{
enum EGroup { Buildings, Trees, Roads, Terrain, Fixtures, Other, Count };
static const TCHAR* const Names[] = {
    TEXT("buildings"), TEXT("trees"), TEXT("roads"), TEXT("terrain"), TEXT("fixtures"), TEXT("other")
};

// Cooked package names survive stripping of actor labels. Keep water, sky, player
// and anything unknown outside every treatment, including 'all'.
static EGroup Classify(const FString& Path, const FString& Name)
{
    if (Path.StartsWith(TEXT("/Game/RegionalVegetation/")) || Name.Contains(TEXT("_trees_"))
        || Name == TEXT("SM_Fred_StreetTree") || Name == TEXT("SM_Fred_BroadTree")
        || Name.Contains(TEXT("_Plant_")) || Name.StartsWith(TEXT("SM_Lee_"))
        || Name.StartsWith(TEXT("SM_MSG_")) || Name == TEXT("SM_MarketCrowns") || Name == TEXT("SM_MarketTrunks")
        || Name == TEXT("SM_MarketSunLeaves") || Name == TEXT("SM_WilliamHedge")) { return Trees; }
    if (Name.StartsWith(TEXT("SM_3L_")) && !Name.Contains(TEXT("_Site_"))) { return Buildings; }
    if (Name.StartsWith(TEXT("SM_AlleyBanner_"))) { return Fixtures; }
    if (Name.Contains(TEXT("_terrain_")) || Name.Contains(TEXT("_riverbed_"))
        || Name.StartsWith(TEXT("R8gDistant_"))) { return Terrain; }
    if (Name.Contains(TEXT("_road_")) || Name.Contains(TEXT("_bridge_structure_"))
        || Name.Contains(TEXT("_rail_")) || Name.Contains(TEXT("_Apron")) || Name.Contains(TEXT("_Surface"))
        || Name.StartsWith(TEXT("SM_Paving_")) || Name.StartsWith(TEXT("SM_Crossing_"))
        || Name.StartsWith(TEXT("SM_YD_B_")) || Name == TEXT("SM_Road") || Name == TEXT("SM_Sidewalk")
        || Name == TEXT("SM_Ground") || Name.StartsWith(TEXT("SM_3L_Site_"))
        || Path.StartsWith(TEXT("/Game/World/Regional/StreetFinish/"))
        || Path.StartsWith(TEXT("/Game/MarketSquare/Streets/"))) { return Roads; }
    if (Path.StartsWith(TEXT("/Game/Streetscape/")))
    {
        return Name.EndsWith(TEXT("Lanes")) || Name.Contains(TEXT("Stall")) || Name.Contains(TEXT("CrossingEdges"))
            || Name.Contains(TEXT("BikeWilliam")) || Name.EndsWith(TEXT("ApproachBuff"))
            || Name.Contains(TEXT("Dashes")) || Name.Contains(TEXT("Stops")) ? Roads : Fixtures;
    }
    if (Name.Contains(TEXT("_Wall0")) || Name.Contains(TEXT("_Street_")) || Name.StartsWith(TEXT("SM_MSI_"))
        || Name == TEXT("SM_MarketLanternGlass") || Name == TEXT("SM_MarketAlleyLamps")
        || Name == TEXT("SM_MarketBenches") || Name == TEXT("SM_MarketBins"))
    {
        return Fixtures;
    }
    if (Name.Contains(TEXT("_Building")) || Name.Contains(TEXT("_Infill0")) || Name.StartsWith(TEXT("SM_3K_"))
        || Name.StartsWith(TEXT("SM_Caroline_")) || Name.StartsWith(TEXT("SM_Church_"))
        || Name.StartsWith(TEXT("SM_Context_")) || Path.StartsWith(TEXT("/Game/World/Regional/Source/"))
        || Path.StartsWith(TEXT("/Game/World/Regional/Far/")) || Path.StartsWith(TEXT("/Game/World/Regional/Downtown/"))
        || Path.StartsWith(TEXT("/Game/R3a/")) || Path.StartsWith(TEXT("/Game/R12/"))
        || Path.StartsWith(TEXT("/Game/Germania/")) || Path.StartsWith(TEXT("/Game/Elm/"))
        || Path.StartsWith(TEXT("/Game/Fredericksburg/"))) { return Buildings; }
    return Other;
}

struct FItem
{
    TWeakObjectPtr<UStaticMeshComponent> Mesh;
    EGroup Group;
    float Original, Cached;
    int32 Slots = 0;
    bool bProxy = false, bChanged = false, bSkip = false;

    // Mirrors UE 5.9 FrustumCull when r.DistanceCullToSphereEdge=1 and scale=1.
    double Edge(const FVector& View) const
    {
        const auto& Bounds = Mesh->Bounds;
        return FVector::Dist(Bounds.Origin, View) - Bounds.SphereRadius;
    }
};

struct FStats
{
    int32 Components = 0, Instances = 0, Limited = 0, Changed = 0, Far = 0, Eligible = 0;
    int32 Straddle = 0, Large = 0, EligibleInstances = 0, Skipped = 0, Slots = 0, Persistent = 0, Proxy = 0;
    int32 BoxFar = 0;
};

static int32 EdgeEnabled()
{
    const auto* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.DistanceCullToSphereEdge"));
    return CVar ? CVar->GetInt() : -1;
}

static float DistanceScale(const APlayerController& PC)
{
    const auto& Settings = GetCachedScalabilityCVars();
    return Settings.ViewDistanceScale * Settings.CalculateFieldOfViewDistanceScale(PC.PlayerCameraManager->GetFOVAngle());
}

struct FProbe
{
    TWeakObjectPtr<UWorld> Active;
    TMap<TWeakObjectPtr<ULevel>, TArray<FItem>> Levels;
    FString Mode;
    int32 Mask = 0, Meters = 0;
    FVector Anchor = FVector::ZeroVector;
    TWeakObjectPtr<UMaterialInterface> Simple;

    bool Fixed() const { return Mode == TEXT("simple") || Mode == TEXT("lowlod"); }
    float Cut() const { return Meters * 100.f; }

    void Apply(FItem& Item, bool bCityPart)
    {
        auto& C = *Item.Mesh.Get();
        if (Item.bSkip || !(Mask & (1 << Item.Group))) { return; }
        if (!Fixed())
        {
            // Never relax a designer limit or a cull volume. Leave the ISM's
            // own fade and per-instance distances intact, even for trees.
            if ((Item.Cached > 0 && Item.Cached <= Cut()) || (Item.Original > 0 && Item.Original <= Cut())) { return; }
            C.SetCullDistance(Cut());
            Item.bChanged = true;
            return;
        }
        // Fixed tests cover just the CityBlocks BuildingNN parts. The simple
        // cohort also requires safe material slots, lowlod needs another LOD.
        const double D = Item.Edge(Anchor);
        if (!bCityPart || D <= Cut() || (Item.Cached > 0 && D > Item.Cached)) { return; }
        if (Mode == TEXT("lowlod"))
        {
            const int32 LODs = C.GetStaticMesh()->GetNumLODs();
            if (LODs > 1 && C.GetForcedLodModel() == 0)
            {
                C.SetForcedLodModel(LODs); // One based. No mesh or collision replacement.
                Item.bChanged = true;
            }
            return;
        }
        // SetMaterial can update physical materials. Only touch visual shells
        // with no physics state, overrides or per-slot overlay to restore.
        if (C.GetCollisionEnabled() != ECollisionEnabled::NoCollision || C.IsPhysicsStateCreated()
            || C.GetNumOverrideMaterials() || !C.MaterialSlotsOverlayMaterial.IsEmpty() || !Simple.IsValid()) { return; }
        for (int32 I = 0; I < C.GetNumMaterials(); ++I)
        {
            const auto* Mat = C.GetMaterial(I);
            if (Mat && Mat != Simple.Get() && Mat->GetBlendMode() == BLEND_Opaque && !Mat->IsMasked() && !Mat->IsTwoSided())
            {
                C.SetMaterial(I, Simple.Get());
                ++Item.Slots;
            }
        }
        Item.bChanged = Item.Slots > 0;
    }

    void Add(ULevel* Level, UWorld* World)
    {
        if (World != Active.Get() || !Level || Levels.Contains(Level)) { return; }
        auto& Items = Levels.Add(Level);
        for (AActor* Actor : Level->Actors)
        {
            if (!IsValid(Actor) || Actor->IsHidden()) { continue; }
            for (auto* Component : Actor->GetComponents())
            {
                auto* C = Cast<UStaticMeshComponent>(Component);
                if (!IsValid(C) || !C->IsRegistered() || !C->GetStaticMesh() || C->bHiddenInGame) { continue; }
                const FString Name = C->GetStaticMesh()->GetName();
                const FString Path = C->GetStaticMesh()->GetOutermost()->GetName();
                // World Partition can reveal a currently invisible building proxy later.
                const bool bProxy = Name.StartsWith(TEXT("SM_Far_")) && !Path.StartsWith(TEXT("/Game/RegionalVegetation/"));
                if (!C->IsVisible() && !bProxy) { continue; }
                FItem& Item = Items.AddDefaulted_GetRef();
                Item.Mesh = C;
                Item.Group = Classify(Path, Name);
                Item.Original = C->LDMaxDrawDistance;
                Item.Cached = C->CachedMaxDrawDistance;
                Item.bProxy = bProxy;
                Item.bSkip = C->bNeverDistanceCull || C->GetLODParentPrimitive() != nullptr;
                Apply(Item, Path.StartsWith(TEXT("/Game/World/Regional/CityBlocks/")) && Name.Contains(TEXT("_Building")));
            }
        }
    }

    void Restore(TArray<FItem>& Items)
    {
        for (auto& Item : Items)
        {
            auto* C = Item.Mesh.Get();
            if (!C || !Item.bChanged) { continue; }
            if (Mode == TEXT("simple")) { C->EmptyOverrideMaterials(); }
            else if (Mode == TEXT("lowlod")) { C->SetForcedLodModel(0); }
            else
            {
                C->SetCullDistance(Item.Original);
                C->SetCachedMaxDrawDistance(Item.Cached);
            }
        }
    }

    void Remove(ULevel* Level, UWorld* World)
    {
        if (World != Active.Get()) { return; }
        if (!Level) { Stop(); return; }
        if (auto* Items = Levels.Find(Level))
        {
            Restore(*Items);
            Levels.Remove(Level);
        }
    }

    void Stop()
    {
        FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
        FWorldDelegates::LevelRemovedFromWorld.RemoveAll(this);
        FWorldDelegates::OnWorldCleanup.RemoveAll(this);
        for (auto& Pair : Levels) { Restore(Pair.Value); }
        Levels.Empty();
        Active.Reset();
        Simple.Reset();
    }

    void Cleanup(UWorld* World, bool, bool)
    {
        if (World == Active.Get()) { Stop(); }
    }

    void Command(const TArray<FString>& Args, UWorld* World);
    void Report(UWorld* World);
};

void FProbe::Command(const TArray<FString>& Args, UWorld* World)
{
    if (!World || !World->IsGameWorld() || World->GetMapName() != TEXT("L_RegionalStream")) { return; }
    Stop();
    if (Args.Num() == 1 && Args[0] == TEXT("off"))
    {
        UE_LOG(LogFredDistance, Display, TEXT("probe off"));
        return;
    }
    auto* PC = World->GetFirstPlayerController();
    if (!PC || !PC->PlayerCameraManager || EdgeEnabled() != 1 || !FMath::IsNearlyEqual(DistanceScale(*PC), 1.f)
        || Args.Num() != 2 || !Args[1].IsNumeric() || !LexTryParseString(Meters, *Args[1])
        || Meters < 1 || Meters > 10000 || FString::FromInt(Meters) != Args[1])
    {
        UE_LOG(LogFredDistance, Error, TEXT("Expected camera, edge=1, scale=1 and Fred.Distance MODE METERS"));
        return;
    }
    Mode = Args[0];
    Mask = 0;
    if (Mode == TEXT("all")) { Mask = (1 << Other) - 1; }
    else if (Fixed()) { Mask = 1 << Buildings; }
    else if (Mode != TEXT("control"))
    {
        TArray<FString> Parts;
        Mode.ParseIntoArray(Parts, TEXT("+"), false);
        if (Parts.IsEmpty()) { return; }
        for (const auto& Part : Parts)
        {
            int32 Group = 0;
            while (Group < Other && Part != Names[Group]) { ++Group; }
            if (Group == Other || (Mask & (1 << Group)))
            {
                UE_LOG(LogFredDistance, Error, TEXT("Invalid distance group %s"), *Part);
                return;
            }
            Mask |= 1 << Group;
        }
    }
    if (Mode == TEXT("simple"))
    {
        Simple = FindObject<UMaterialInterface>(nullptr, TEXT("/Game/World/Regional/M_Far.M_Far"));
        if (!Simple.IsValid() || Simple->GetBlendMode() != BLEND_Opaque || Simple->IsTwoSided())
        {
            UE_LOG(LogFredDistance, Error, TEXT("Existing opaque /Game/World/Regional/M_Far.M_Far unavailable"));
            return;
        }
    }
    Active = World;
    FRotator Rotation;
    PC->GetPlayerViewPoint(Anchor, Rotation);
    FWorldDelegates::LevelAddedToWorld.AddRaw(this, &FProbe::Add);
    FWorldDelegates::LevelRemovedFromWorld.AddRaw(this, &FProbe::Remove);
    FWorldDelegates::OnWorldCleanup.AddRaw(this, &FProbe::Cleanup);
    for (ULevel* Level : World->GetLevels())
    {
        if (IsValid(Level) && Level->bIsVisible) { Add(Level, World); }
    }
    UE_LOG(LogFredDistance, Display, TEXT("probe started %s %dm"), *Mode, Meters);
}

void FProbe::Report(UWorld* World)
{
    if (!World || Active.Get() != World) { return; }
    auto* PC = World->GetFirstPlayerController();
    if (!PC || !PC->PlayerCameraManager) { return; }
    FVector View;
    FRotator Rotation;
    PC->GetPlayerViewPoint(View, Rotation);
    FStats Stats[Count];
    int32 Drift = 0;
    for (const auto& Pair : Levels)
    {
        for (const FItem& Item : Pair.Value)
        {
            const auto* C = Item.Mesh.Get();
            if (!C || !C->IsRegistered() || !C->IsVisible() || C->bHiddenInGame || C->GetOwner()->IsHidden()) { continue; }
            const auto* ISM = Cast<UInstancedStaticMeshComponent>(C);
            const int32 Instances = ISM ? ISM->GetInstanceCount() : 1;
            FStats& S = Stats[Item.Group];
            ++S.Components;
            S.Instances += Instances;
            S.Persistent += Pair.Key.Get() == World->PersistentLevel;
            S.Proxy += Item.bProxy;
            S.Changed += Item.bChanged;
            S.Skipped += Item.bSkip;
            S.Slots += Item.Slots; // Assigned overrides, independent of which LOD is drawn.
            const double D = Item.Edge(View);
            const double Radius = C->Bounds.SphereRadius;
            const bool bFar = D > Cut();
            S.Far += bFar;
            S.Straddle += !bFar && D + 2 * Radius > Cut();
            S.Large += Radius >= Cut();
            // Long thin chunks can stay within the sphere cutoff even when
            // the entire tighter axis-aligned box lies outside that distance.
            S.BoxFar += !bFar && C->Bounds.GetBox().ComputeSquaredDistanceToPoint(View) > FMath::Square(Cut());
            // Predicted component coverage only. No claims about visibility
            // after frustum, occlusion, fading or per-instance GPU tests.
            const bool bLimited = (Item.Cached > 0 && D > Item.Cached) ||
                (ISM && ISM->InstanceEndCullDistance > 0 && D > ISM->InstanceEndCullDistance);
            S.Limited += bFar && bLimited;
            if (bFar && !bLimited && !Item.bSkip)
            {
                ++S.Eligible;
                S.EligibleInstances += Instances;
            }
            if (Item.bChanged && !Fixed()) { Drift += C->CachedMaxDrawDistance != Cut(); }
            if (Item.bChanged && Mode == TEXT("lowlod")) { Drift += C->GetForcedLodModel() != C->GetStaticMesh()->GetNumLODs(); }
            if (Item.bChanged && Mode == TEXT("simple"))
            {
                int32 Installed = 0;
                for (const auto& Mat : C->OverrideMaterials) { Installed += Mat.Get() == Simple.Get(); }
                Drift += Installed != Item.Slots;
            }
        }
    }
    UE_LOG(LogFredDistance, Display,
        TEXT("probe mode=%s meters=%d edge=%d scale=%.3f levels=%d drift=%d moved=%d x=%.2f y=%.2f z=%.2f"),
        *Mode, Meters, EdgeEnabled(), DistanceScale(*PC), Levels.Num(), Drift,
        int32(Fixed() && !Anchor.Equals(View, 1.)), View.X, View.Y, View.Z);
    for (int32 I = 0; I < Count; ++I)
    {
        const FStats& S = Stats[I];
        UE_LOG(LogFredDistance, Display,
            TEXT("group=%s components=%d instances=%d limited=%d changed=%d far=%d eligible=%d straddle=%d large=%d eligibleInstances=%d skipped=%d slots=%d persistent=%d proxy=%d boxFar=%d"),
            Names[I], S.Components, S.Instances, S.Limited, S.Changed, S.Far, S.Eligible, S.Straddle, S.Large,
            S.EligibleInstances, S.Skipped, S.Slots, S.Persistent, S.Proxy, S.BoxFar);
    }
}

static FProbe Probe;
static FAutoConsoleCommandWithWorldAndArgs Configure(TEXT("Fred.Distance"),
    TEXT("<control|buildings|trees|roads|terrain|fixtures|all|simple|lowlod> <meters> or off. Combine groups with +. simple and lowlod require a fixed camera."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(&Probe, &FProbe::Command));
static FAutoConsoleCommandWithWorldAndArgs Status(TEXT("Fred.Distance.Status"),
    TEXT("Report active distance probe and estimated group coverage."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World) { Probe.Report(World); }));
}

#endif
