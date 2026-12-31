// Stage with Groves.inl only for the optional comparison cook. One treatment
// per process, before scoring. No callbacks while running, no map saves.
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredCanopy, Log, All);
#include "Groves.inl"

namespace FredCanopy
{
using FTree = UInstancedStaticMeshComponent;
static constexpr int32 Expected = 337813;
static constexpr int32 Cut = 25000;
static const TCHAR* const Original = TEXT("/Game/RegionalVegetation/Intermediate/SM_Mid_");
static const TCHAR* const Species[] = {
    TEXT("BroadTree"), TEXT("MatureShade"), TEXT("StreetTree"), TEXT("TallWood")
};

static FString Variant(const FString& Mode, const FString& Kind)
{
    if (Mode == TEXT("sprite")) { return TEXT("/Game/CanopyTrial/SM_Sprite_") + Kind; }
    if (Mode == TEXT("directional")) { return TEXT("/Game/CanopyTrial/SM_Directional_") + Kind; }
    return Original + Kind;
}

struct FMember
{
    TWeakObjectPtr<FTree> Component;
    FString SpeciesName;
    int32 Count;
    bool WasGrouped = false;
};

struct FRun
{
    TWeakObjectPtr<UWorld> Active;
    FString Mode;
    TArray<FMember> Members;
    double Setup = 0.;

    bool Replacing() const { return Mode == TEXT("sprite") || Mode == TEXT("directional"); }
    bool Grouping() const { return Mode == TEXT("groves") || Mode == TEXT("batched"); }

    void Verify(const TCHAR* Phase, UWorld* World) const
    {
        if (!World || World != Active.Get() || Members.IsEmpty())
        {
            UE_LOG(LogFredCanopy, Error, TEXT("No active treatment")); return;
        }
        int32 Count = 0, Bad = 0, Caps = 0, Hidden = 0;
        for (const auto& Item : Members)
        {
            auto* C = Item.Component.Get();
            if (!C || !C->IsRegistered() || !C->GetStaticMesh()) { ++Bad; continue; }
            UStaticMesh* M = C->GetStaticMesh();
            Count += C->GetInstanceCount();
            Caps += C->InstanceEndCullDistance == Cut;
            const bool IsHidden = C->bHiddenInGame || !C->IsVisible();
            Hidden += IsHidden;
            Bad += C->GetWorld() != World || C->GetInstanceCount() != Item.Count ||
                   M->GetOutermost()->GetName() != Variant(Mode, Item.SpeciesName) ||
                   C->GetCollisionEnabled() != ECollisionEnabled::NoCollision ||
                   IsHidden != (Mode == TEXT("off") || Item.WasGrouped) ||
                   C->InstanceEndCullDistance != (Mode == TEXT("cut") ? Cut : 0) ||
                   M->GetNumLODs() != 2 || !C->GetMaterial(0) ||
                   C->GetMaterial(0)->GetName() != TEXT("M_Tree_Mid") ||
                   (Replacing() && (!C->bEvaluateWorldPositionOffset || !C->bWorldPositionOffsetWritesVelocity ||
                    C->GetWorldPositionOffsetDisableDistance() != 0 ||
                    !C->GetMaterial(1) || C->GetMaterial(1) != M->GetMaterial(1) ||
                    !C->GetMaterial(1)->IsMasked()));
        }
        if (Bad || Count != Expected || (Grouping() && !Hidden))
        {
            UE_LOG(LogFredCanopy, Error, TEXT("mode=%s bad=%d instances=%d"), *Mode, Bad, Count);
            return;
        }
        UE_LOG(LogFredCanopy, Display,
            TEXT("%s mode=%s components=%d instances=%d capped=%d hidden=%d setupMS=%.2f"),
            Phase, *Mode, Members.Num(), Count, Caps, Hidden, Setup);
    }

    void Apply(const TArray<FString>& Args, UWorld* World)
    {
        if (!World || !World->IsGameWorld() || Active.IsValid() || Args.Num() != 1 ||
            !World->GetMapName().EndsWith(TEXT("L_RegionalStream")))
        {
            UE_LOG(LogFredCanopy, Error, TEXT("Need a fresh regional game and a single mode")); return;
        }
        const double Start = FPlatformTime::Seconds();
        Mode = Args[0];
        if (!(Mode == TEXT("control") || Mode == TEXT("sham") || Mode == TEXT("cut") || Mode == TEXT("off")
              || Grouping() || Replacing()))
        {
            UE_LOG(LogFredCanopy, Error, TEXT("Unknown treatment")); return;
        }
        TMap<FString,UStaticMesh*> Targets;
        for (const TCHAR* Kind : Species)
        {
            UStaticMesh* Target = nullptr;
            if (Replacing())
            {
                FString Asset = Variant(Mode, Kind);
                const FString Name = FPackageName::GetShortName(Asset);
                Target = LoadObject<UStaticMesh>(nullptr, *(Asset + TEXT(".") + Name));
                if (!Target || Target->GetNumLODs() != 2 || !Target->GetMaterial(1) ||
                    !Target->GetMaterial(1)->IsMasked())
                {
                    UE_LOG(LogFredCanopy, Error, TEXT("Bad trial asset %s"), *Asset); return;
                }
            }
            Targets.Add(Kind, Target);
        }
        Members.Reset();
        TArray<FTree*> Source;
        int32 Count = 0;
        // Exact cooked asset paths exclude all foreground, custom and collision components.
        for (ULevel* Level : World->GetLevels())
        {
            if (!IsValid(Level) || !Level->bIsVisible) { continue; }
            for (AActor* Actor : Level->Actors)
            {
                if (!IsValid(Actor) || Actor->IsHidden()) { continue; }
                for (auto* Component : Actor->GetComponents())
                {
                    auto* C = Cast<FTree>(Component);
                    if (!IsValid(C) || !C->IsRegistered() || !C->GetStaticMesh()) { continue; }
                    FString Path = C->GetStaticMesh()->GetOutermost()->GetName();
                    if (!Path.RemoveFromStart(Original) || !Targets.Contains(Path)) { continue; }
                    if (C->GetCollisionEnabled() != ECollisionEnabled::NoCollision ||
                        !C->IsVisible() || C->bHiddenInGame || C->InstanceEndCullDistance ||
                        !C->GetMaterial(0) || C->GetMaterial(0)->GetName() != TEXT("M_Tree_Mid") ||
                        C->GetNumOverrideMaterials() > 1)
                    {
                        UE_LOG(LogFredCanopy, Error, TEXT("Unexpected tree owner %s"), *C->GetPathName()); return;
                    }
                    Count += C->GetInstanceCount();
                    Source.Add(C);
                    Members.Add(FMember{C, Path, C->GetInstanceCount()});
                }
            }
        }
        if (Count != Expected)
        {
            UE_LOG(LogFredCanopy, Error, TEXT("Source coverage %d of %d"), Count, Expected); return;
        }
        Active = World;
        if (Grouping())
        {
            if (!FredGroves::Apply(World, Source, 450, Mode == TEXT("batched")))
            {
                UE_LOG(LogFredCanopy, Error, TEXT("Grouping failed")); return;
            }
            for (auto& Item : Members) { Item.WasGrouped = Item.Component->bHiddenInGame; }
        }
        else if (Mode != TEXT("control"))
        {
            for (const auto& Item : Members)
            {
                auto* C = Item.Component.Get();
                if (Mode == TEXT("off")) { C->SetHiddenInGame(true); }
                else if (Mode == TEXT("cut")) { C->SetCullDistances(Cut, Cut); }
                else if (Mode == TEXT("sham")) { C->UnregisterComponent(); C->RegisterComponent(); }
                else
                {
                    // Static mesh changes are disallowed on registered static components.
                    C->UnregisterComponent();
                    const bool Success = C->SetStaticMesh(Targets.FindChecked(Item.SpeciesName));
                    C->SetEvaluateWorldPositionOffset(true);
                    C->bWorldPositionOffsetWritesVelocity = true;
                    C->SetWorldPositionOffsetDisableDistance(0);
                    C->RegisterComponent();
                    if (!Success)
                    {
                        UE_LOG(LogFredCanopy, Error, TEXT("Static mesh swap refused")); return;
                    }
                }
            }
        }
        Setup = 1000. * (FPlatformTime::Seconds() - Start);
        Verify(TEXT("applied"), World);
    }
};

static FRun Run;
static FAutoConsoleCommandWithWorldAndArgs Configure(TEXT("Fred.Canopy"),
    TEXT("<control|sprite|directional|groves|batched|cut|off|sham> Single test. cut and off measure cost only."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(&Run, &FRun::Apply));
static FAutoConsoleCommandWithWorldAndArgs Status(TEXT("Fred.Canopy.Status"),
    TEXT("Recheck the original presentation components without changing any state."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
    { Run.Verify(TEXT("status"), World); }));
}
#endif
