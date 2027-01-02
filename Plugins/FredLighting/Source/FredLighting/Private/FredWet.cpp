#include "FredWet.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "UObject/Package.h"

namespace FredWet
{
void FState::Tick(UWorld* World, const FVector& Eye, float Wet01, float Puddles01, float Dt)
{
    if (!World || (Wet01 <= 0 && Puddles01 <= 0))
    {
        if (bActive) { Stop(); }
        return;
    }
    if (!bActive)
    {
        auto Bind = [this](const TCHAR* Key, const TCHAR* Asset)
        {
            UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, Asset);
            if (!Parent) { UE_LOG(LogTemp, Error, TEXT("FredWet missing %s"), Asset); return; }
            auto* Instance = UMaterialInstanceDynamic::Create(Parent, GetTransientPackage());
            Variants.Emplace(FName(Key), TStrongObjectPtr<UMaterialInstanceDynamic>(Instance));
        };
        // The generator uses this same allowlist. Distinguish the two Brick packages.
#define WET_SURFACE(Source, Name) Bind(TEXT("/Game/MarketSquare/" Source), TEXT("/Game/World/Regional/Lighting/MI_R20_Wet_" Name ".MI_R20_Wet_" Name))
        WET_SURFACE("Streets/MI_3M_Asphalt", "Asphalt");
        WET_SURFACE("Streets/MI_3M_Gutter", "Gutter");
        WET_SURFACE("Streets/MI_3M_Curb", "Curb");
        WET_SURFACE("Streets/3M2/MI_3M_Stripe", "Stripe");
        WET_SURFACE("Streets/3M4/MI_3M_SiteSlab", "Slab");
        WET_SURFACE("Streets/3M4/MI_3M_Concrete", "Formed");
        WET_SURFACE("Detail/M_MS_Brick", "Paver");
        WET_SURFACE("StreetLife/M_MS_Brick", "Seat");
        WET_SURFACE("StreetLife/M_MS_Panel", "Panel");
        WET_SURFACE("StreetLife/M_MS_Cobble", "Cobble");
        WET_SURFACE("StreetLife/M_MS_Stone", "Step");
        WET_SURFACE("StreetLife/M_MS_Walk", "Walk");
#undef WET_SURFACE
        bActive = true;
        for (ULevel* Level : World->GetLevels())
        {
            if (IsValid(Level) && Level->bIsVisible) { AddLevel(Level); }
        }
    }
    if (Wetness == Wet01 && Pools == Puddles01) { return; }
    Wetness = Wet01;
    Pools = Puddles01;
    for (auto& Pair : Variants)
    {
        Pair.Value->SetScalarParameterValue(TEXT("Wetting"), Wetness);
        Pair.Value->SetScalarParameterValue(TEXT("Filling"), Pools);
    }
}

void FState::AddLevel(ULevel* Level)
{
    if (!bActive || !IsValid(Level)) { return; }
    for (AActor* Actor : Level->Actors)
    {
        if (!IsValid(Actor)) { continue; }
        for (UActorComponent* Part : Actor->GetComponents())
        {
            auto* Mesh = Cast<UStaticMeshComponent>(Part);
            if (!IsValid(Mesh) || !Mesh->GetStaticMesh()) { continue; }
            const int32 Count = Mesh->GetNumMaterials();
            for (int32 Index = 0; Index < Count; ++Index)
            {
                auto* Old = Mesh->GetMaterial(Index);
                if (!Old) { continue; }
                auto* Variant = Variants.Find(Old->GetOutermost()->GetFName());
                if (!Variant) { continue; }
                // Keep existing component overrides, including a null override
                // for slots that should fall through to the mesh on drying.
                UMaterialInterface* Prior = Mesh->OverrideMaterials.IsValidIndex(Index)
                    ? Mesh->OverrideMaterials[Index].Get() : nullptr;
                Changes.FindOrAdd(Level).Add(FOverride{Mesh, Index, TStrongObjectPtr<UMaterialInterface>(Prior), Variant->Get()});
                Mesh->SetMaterial(Index, Variant->Get());
            }
        }
    }
}

void FState::Restore(FOverrides& Overrides)
{
    for (auto& Change : Overrides)
    {
        auto* Mesh = Change.Mesh.Get();
        if (Mesh && Mesh->GetMaterial(Change.Index) == Change.Wet)
        {
            Mesh->SetMaterial(Change.Index, Change.Previous.Get());
        }
    }
}

void FState::RemoveLevel(ULevel* Level)
{
    if (!bActive || !Level) { return; }
    // A cell can be hidden then re-shown before a shower ends. Restore
    // its original overrides and release its materials when it leaves.
    if (auto* Records = Changes.Find(Level))
    {
        Restore(*Records);
        Changes.Remove(Level);
    }
}

void FState::Stop()
{
    for (auto& Pair : Changes) { Restore(Pair.Value); }
    Changes.Reset();
    Variants.Reset();
    Wetness = Pools = 0;
    bActive = false;
}

FString FState::Status() const
{
    int32 Count = 0;
    for (const auto& Pair : Changes)
    {
        for (const auto& Change : Pair.Value)
        {
            if (Change.Mesh.IsValid()) { ++Count; }
        }
    }
    return FString::Printf(TEXT("wetSlots=%d wetVariants=%d film=%.3f fillPools=%.3f"),
        Count, Variants.Num(), Wetness, Pools);
}
}
