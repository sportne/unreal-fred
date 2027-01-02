#include "FredStormSky.h"
#include "Engine/World.h"

namespace FredStormSky
{
void FState::Update(UWorld* World, float Strength, float Flash, float SolarZ)
{
    if (Strength <= 0.f || !World)
    {
        Stop();
        return;
    }

    if (!Tint)
    {
        Tint.Reset(NewObject<UPostProcessComponent>(GetTransientPackage(), NAME_None, RF_Transient));
        Tint->bUnbound = true;
        Tint->Priority = 20.f;
        Tint->Settings.bOverride_SceneColorTint = true;

        // A component without a light actor keeps the city's sun lookup unambiguous.
        Burst.Reset(NewObject<UDirectionalLightComponent>(GetTransientPackage(), NAME_None, RF_Transient));
        Burst->SetMobility(EComponentMobility::Movable);
        Burst->SetAtmosphereSunLight(false);
        Burst->SetForwardShadingPriority(1); // Avoid tying the sun while the burst is visible.
        Burst->SetCastShadows(false);
        Burst->SetAffectTranslucentLighting(false);
        Burst->SetIndirectLightingIntensity(0.f);
        Burst->SetVolumetricScatteringIntensity(0.f);
        Burst->SetWorldRotation(FRotator(-56., 37., 0.));
        Burst->SetLightColor(FLinearColor(.68f, .81f, 1.f));
        Burst->SetLightSourceAngle(12.f);
        Burst->SetSpecularScale(.35f);
    }

    // The painted dome is unlit. Scale its existing cloud relief and keep the
    // night baseline close to neutral so the street lamps remain readable.
    const float Day = FMath::SmoothStep(-.17f, .23f, SolarZ);
    const auto Base = FMath::Lerp(FLinearColor(.81f, .87f, .96f), FLinearColor(.44f, .53f, .65f), Day);
    const auto Peak = FMath::Lerp(FLinearColor(2.10f, 2.42f, 2.75f), FLinearColor(1.16f, 1.32f, 1.53f), Day);
    Tint->BlendWeight = Strength;
    Tint->Settings.SceneColorTint = FMath::Lerp(Base, Peak, Flash);
    Burst->SetIntensity(Strength * Flash * FMath::Lerp(.48f, 1.05f, Day));
    if (!Tint->IsRegistered()) { Tint->RegisterComponentWithWorld(World); }
    if (!Burst->IsRegistered()) { Burst->RegisterComponentWithWorld(World); }
}

void FState::Stop()
{
    if (Burst && Burst->IsRegistered()) { Burst->UnregisterComponent(); }
    if (Tint && Tint->IsRegistered()) { Tint->UnregisterComponent(); }
    Burst.Reset();
    Tint.Reset();
}
}
