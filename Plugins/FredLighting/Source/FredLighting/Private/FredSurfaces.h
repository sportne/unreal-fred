#pragma once

#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

// Only for the regional game world. Resolve the four shared instances at
// startup, then touch a component once as its streaming cell becomes visible.
// Source mesh slots, construction data and the separate square stay intact.
namespace FredSurfaces
{
struct FBindings
{
    TSet<FName> Targets;
    TMap<FName, TStrongObjectPtr<UMaterialInterface>> Materials;

    void Bind(const TCHAR* Original, const TCHAR* Replacement)
    {
        UMaterialInterface* Finish = LoadObject<UMaterialInterface>(nullptr, Replacement);
        if (!Finish)
        {
            UE_LOG(LogTemp, Error, TEXT("FredSurfaces: cannot load %s"), Replacement);
            return;
        }
        Materials.Emplace(FName(Original), TStrongObjectPtr<UMaterialInterface>(Finish));
    }

    void Add(ULevel* Level) const
    {
        if (Targets.IsEmpty() || !IsValid(Level)) { return; }
        for (AActor* Actor : Level->Actors)
        {
            if (!IsValid(Actor)) { continue; }
            for (UActorComponent* Part : Actor->GetComponents())
            {
                auto* Mesh = Cast<UStaticMeshComponent>(Part);
                if (!Mesh || !Mesh->GetStaticMesh() ||
                    !Targets.Contains(Mesh->GetStaticMesh()->GetFName())) { continue; }
                int32 Changed = 0;
                for (int32 Index = 0; Index < Mesh->GetNumMaterials(); ++Index)
                {
                    const UMaterialInterface* Old = Mesh->GetMaterial(Index);
                    if (!Old) { continue; }
                    if (const auto* Replacement = Materials.Find(Old->GetOutermost()->GetFName()))
                    {
                        Mesh->SetMaterial(Index, Replacement->Get());
                        ++Changed;
                    }
                }
                UE_LOG(LogTemp, Verbose, TEXT("FredSurfaces: %s %d"), *Mesh->GetStaticMesh()->GetName(), Changed);
            }
        }
    }

    void Begin(UWorld* World)
    {
        // Generated from actual regional material dependencies, not every stone or pane.
#include "FredFinishList.inl"
        for (ULevel* Level : World->GetLevels())
        {
            if (IsValid(Level) && Level->bIsVisible) { Add(Level); }
        }
    }
};
}
