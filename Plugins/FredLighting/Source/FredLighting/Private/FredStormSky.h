#pragma once

#include "CoreMinimal.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "UObject/StrongObjectPtr.h"

class UWorld;

namespace FredStormSky
{
struct FState
{
    void Update(UWorld* World, float Strength, float Flash, float SolarZ);
    void Stop();

private:
    TStrongObjectPtr<UPostProcessComponent> Tint;
    TStrongObjectPtr<UDirectionalLightComponent> Burst;
};
}
