#pragma once

#include "CoreMinimal.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "UObject/StrongObjectPtr.h"

class UWorld;

namespace FredRain
{
struct FState
{
    void Tick(UWorld* World, FVector Eye, FRotator View, float Rain, float Dt, float Storm = 0.f);
    void Stop();
    FString Status() const;

private:
    struct FDrop
    {
        FVector Position;
        FVector Velocity;
        float Width;
        float Length;
    };

    struct FLayer
    {
        TStrongObjectPtr<UInstancedStaticMeshComponent> Field;
        TArray<FDrop> Drops;
        TArray<FTransform> Cards;

        bool Start(UWorld* World, const FVector& Eye, int32 Capacity, int32 Seed);
        void Stop();
    };

    FLayer Shower, Squall;
    double Phase = 0.;
    double Gust = 0.;
    int32 Submitted = 0;
    int32 StormStreaks = 0;
    int32 Blocked = 0;
    bool bSheltered = false;
    bool bFailed = false;

    void Draw(FLayer& Layer, const FVector& Eye, const FVector& Forward, float Density,
              float Dt, const FVector& Wind, float Storm);
};
}
