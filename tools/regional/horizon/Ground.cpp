// Optional Windows Development comparison only. No runtime mesh generation or map saves.
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredGround, Log, All);

namespace FredHorizon
{
struct FGroundMesh
{
    const TCHAR* Path;
    int32 Original, Reduced, Kind;
};

static const FGroundMesh GroundMeshes[] = {
#include "GroundList.inl"
};

struct FGroundPair
{
    TWeakObjectPtr<UStaticMeshComponent> Source;
    TWeakObjectPtr<UStaticMeshComponent> Visual;
    int32 Index = 0;
    ECollisionEnabled::Type Collision = ECollisionEnabled::NoCollision;
    bool bFar = false;
};

struct FGroundTest
{
    TWeakObjectPtr<UWorld> Active;
    TMap<FName, int32> Paths;
    TArray<TStrongObjectPtr<UStaticMesh>> Meshes;
    TMap<TWeakObjectPtr<ULevel>, TArray<FGroundPair>> Levels;
    bool bEnabled = false;
    int32 Errors = 0, Changes = 0, Arrivals = 0, Departures = 0;

    void Add(ULevel* Level, UWorld* World)
    {
        if (!Level || Level->bIsBeingRemoved || World != Active.Get() || Levels.Contains(Level)) { return; }
        // Collect first. Constructing components changes the owner's collection.
        TArray<FGroundPair> Pairs;
        for (AActor* A : Level->Actors)
        {
            if (!IsValid(A) || A->IsHidden()) { continue; }
            for (auto* Component : A->GetComponents())
            {
                auto* C = Cast<UStaticMeshComponent>(Component);
                if (!IsValid(C) || !C->IsRegistered() || !C->GetStaticMesh() ||
                    !C->IsVisible() || C->bHiddenInGame || C->IsA<UInstancedStaticMeshComponent>()) { continue; }
                const int32* Index = Paths.Find(C->GetStaticMesh()->GetOutermost()->GetFName());
                if (!Index) { continue; }
                if (C->Mobility != EComponentMobility::Static || C->GetLODParentPrimitive() ||
                    C->bCastHiddenShadow || !C->bRenderInMainPass || C->GetStaticMesh()->GetNumLODs() != 1 ||
                    C->GetStaticMesh()->GetNumTriangles(0) != GroundMeshes[*Index].Original ||
                    C->GetNumMaterials() != Meshes[*Index]->GetStaticMaterials().Num())
                {
                    UE_LOG(LogFredGround, Error, TEXT("Unexpected ground source %s"), *C->GetPathName());
                    ++Errors;
                    continue;
                }
                auto& P = Pairs.AddDefaulted_GetRef();
                P.Source = C;
                P.Index = *Index;
                P.Collision = C->GetCollisionEnabled();
            }
        }
        if (Pairs.IsEmpty()) { return; }
        for (auto& P : Pairs)
        {
            auto* C = P.Source.Get();
            // Never touch the collision owner, even on a distant road. Keep
            // the visual separate, so hiding a component never hides its peer.
            auto* V = NewObject<UStaticMeshComponent>(C->GetOwner(), NAME_None, RF_Transient);
            V->SetMobility(EComponentMobility::Static);
            V->SetWorldTransform(C->GetComponentTransform());
            V->SetGenerateOverlapEvents(false);
            V->SetCanEverAffectNavigation(false);
            V->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            V->SetStaticMesh(Meshes[P.Index].Get());
            V->SetHiddenInGame(true);
            V->SetCastShadow(C->CastShadow);
            V->bCastStaticShadow = C->bCastStaticShadow;
            V->bCastDynamicShadow = C->bCastDynamicShadow;
            V->bUseAsOccluder = C->bUseAsOccluder;
            V->bReceivesDecals = C->bReceivesDecals;
            V->SetRenderInDepthPass(C->bRenderInDepthPass);
            V->SetCullDistance(C->LDMaxDrawDistance);
            for (int32 S = 0; S < C->GetNumMaterials(); ++S)
            {
                if (C->GetMaterial(S) != V->GetMaterial(S)) { V->SetMaterial(S, C->GetMaterial(S)); }
            }
            V->RegisterComponent();
            V->SetCachedMaxDrawDistance(C->CachedMaxDrawDistance);
            P.Visual = V;
            ++Arrivals;
        }
        Levels.Add(Level, MoveTemp(Pairs));
    }

    void Tick(UWorld* World, ELevelTick, float)
    {
        if (World != Active.Get()) { return; }
        auto* PC = World->GetFirstPlayerController();
        if (!PC || !PC->PlayerCameraManager) { return; }
        FVector Eye;
        FRotator Rotation;
        PC->GetPlayerViewPoint(Eye, Rotation);
        for (auto& Level : Levels)
        {
            for (auto& P : Level.Value)
            {
                auto* C = P.Source.Get();
                auto* V = P.Visual.Get();
                if (!C || !V || !C->IsRegistered() || !V->IsRegistered()) { continue; }
                // A 10 m band suppresses repeat flips along a tile boundary.
                // The nearest point of the whole source box must clear 250 m.
                const bool bFar = C->Bounds.GetBox().ComputeSquaredDistanceToPoint(Eye) >
                    FMath::Square(P.bFar ? 25000. : 26000.);
                if (P.bFar != bFar)
                {
                    C->SetHiddenInGame(bFar);
                    V->SetHiddenInGame(!bFar);
                    P.bFar = bFar;
                    ++Changes;
                }
            }
        }
    }

    void Remove(ULevel* Level, UWorld* World)
    {
        if (World != Active.Get() || !Level) { return; }
        if (auto* Pairs = Levels.Find(Level))
        {
            for (auto& P : *Pairs)
            {
                if (auto* C = P.Source.Get()) { C->SetHiddenInGame(false); }
                if (auto* V = P.Visual.Get()) { V->DestroyComponent(); }
                ++Departures;
            }
            Levels.Remove(Level);
        }
    }

    void Cleanup(UWorld* World, bool, bool)
    {
        if (World != Active.Get()) { return; }
        FWorldDelegates::OnWorldPostActorTick.RemoveAll(this);
        FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
        FWorldDelegates::LevelRemovedFromWorld.RemoveAll(this);
        FWorldDelegates::OnWorldCleanup.RemoveAll(this);
        Levels.Empty();
        Meshes.Empty();
        Active.Reset();
    }

    void Start(UWorld* World, bool Enabled)
    {
        Active = World;
        bEnabled = Enabled;
        if (!Enabled) { return; }
        const double StartTime = FPlatformTime::Seconds();
        FWorldDelegates::OnWorldCleanup.AddRaw(this, &FGroundTest::Cleanup);
        // Preload once at warm-up. Charge memory to this mode, avoid
        // synchronous loading inside a streaming callback during the route.
        for (const auto& Info : GroundMeshes)
        {
            const FString Name = FPackageName::GetShortName(FString(Info.Path));
            const FString ObjectPath = TEXT("/Game/HorizonGround/") + Name + TEXT(".") + Name;
            UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *ObjectPath);
            if (!M || M->GetNumLODs() != 1 || M->GetNumTriangles(0) != Info.Reduced)
            {
                UE_LOG(LogFredGround, Error, TEXT("Invalid ground mesh %s"), *ObjectPath);
                ++Errors;
                return;
            }
            Paths.Add(FName(Info.Path), Meshes.Num());
            Meshes.Emplace(M);
        }
        FWorldDelegates::LevelAddedToWorld.AddRaw(this, &FGroundTest::Add);
        FWorldDelegates::LevelRemovedFromWorld.AddRaw(this, &FGroundTest::Remove);
        FWorldDelegates::OnWorldPostActorTick.AddRaw(this, &FGroundTest::Tick);
        for (ULevel* Level : World->GetLevels())
        {
            if (IsValid(Level) && Level->bIsVisible) { Add(Level, World); }
        }
        Tick(World, LEVELTICK_All, 0.f);
        UE_LOG(LogFredGround, Display, TEXT("ground prepared assets=%d setupMS=%.2f"),
            Meshes.Num(), (FPlatformTime::Seconds() - StartTime) * 1000.);
    }

    bool Check(UWorld* World) const
    {
        if (!World || World != Active.Get()) { return false; }
        int32 Count[3] = {}, Changed[3] = {}, Before = 0, After = 0, Pending = 0, Bad = Errors;
        for (const auto& Level : Levels)
        {
            // RemoveFromWorld may unregister in batches across several ticks
            // before the LevelRemovedFromWorld delegate retires these pairs.
            if (Level.Key.IsValid() && Level.Key->bIsBeingRemoved)
            {
                Pending += Level.Value.Num();
                continue;
            }
            for (const auto& P : Level.Value)
            {
                const auto* C = P.Source.Get();
                const auto* V = P.Visual.Get();
                const auto& Info = GroundMeshes[P.Index];
                ++Count[Info.Kind];
                if (!C || !V || !C->IsRegistered() || !V->IsRegistered() ||
                    C->bHiddenInGame != P.bFar || V->bHiddenInGame == P.bFar ||
                    V->GetStaticMesh() != Meshes[P.Index].Get() ||
                    V->GetCollisionEnabled() != ECollisionEnabled::NoCollision ||
                    C->GetCollisionEnabled() != P.Collision ||
                    !C->GetComponentTransform().Equals(V->GetComponentTransform()))
                {
                    ++Bad;
                    continue;
                }
                if (P.bFar)
                {
                    ++Changed[Info.Kind];
                    Before += Info.Original;
                    After += Info.Reduced;
                }
            }
        }
        UE_LOG(LogFredGround, Display,
            TEXT("ground enabled=%d terrain=%d/%d roads=%d/%d city=%d/%d before=%d after=%d switches=%d added=%d removed=%d pending=%d errors=%d"),
            int32(bEnabled), Changed[0], Count[0], Changed[1], Count[1], Changed[2], Count[2],
            Before, After, Changes, Arrivals, Departures, Pending, Bad);
        return Bad == 0 && (!bEnabled || (Before > After && After > 0));
    }
};

static FGroundTest SurfacesTest;
void Ground(UWorld* World, bool Enabled) { SurfacesTest.Start(World, Enabled); }
bool CheckGround(UWorld* World) { return SurfacesTest.Check(World); }
}
#endif
