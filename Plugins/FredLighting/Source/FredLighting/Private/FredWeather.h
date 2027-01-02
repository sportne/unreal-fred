#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "FredRain.h"
#include "FredWet.h"
#include "FredStormSky.h"
#include "FredThunder.h"

namespace FredWeather
{
// Accumulation follows game time independently of the two sky sequences.
struct FState
{
    FredRain::FState Drops;
    FredWet::FState Ground;
    FredStormSky::FState Sky;
    FredThunder::FState Thunder;
    FRandomStream Sequence{27187};
    float Rain = 0.f, Wet = 0.f, Water = 0.f;
    float Strength = 0.f, Flash = 0.f;
    float NextStrike = 0.f, FlashAge = 1.f, RumbleIn = -1.f, Peak = 1.f;
    int32 Strikes = 0, Rumbles = 0;
    bool bShower = false, bActive = false, bStorm = false;

    bool Set(const FString& Choice)
    {
        const bool bRequest = Choice == TEXT("storm");
        if (Choice == TEXT("on") || bRequest) { bShower = true; }
        else if (Choice == TEXT("off")) { bShower = false; }
        else if (Choice == TEXT("dry") || Choice == TEXT("soaked"))
        {
            bShower = Choice == TEXT("soaked");
            Rain = Wet = Water = bShower ? 1.f : 0.f;
            Strength = 0.f;
            Sky.Stop();
        }
        else { return false; }
        if (bRequest && !bStorm)
        {
            NextStrike = 4.5f;
            Strikes = Rumbles = 0;
        }
        if (!bRequest && bStorm)
        {
            Thunder.Stop();
            RumbleIn = -1.f;
            FlashAge = 1.f;
            Flash = 0.f;
        }
        bStorm = bRequest;
        return true;
    }

    void UpdateStorm(UWorld* World, float Dt, float SolarZ)
    {
        Strength = FMath::FInterpConstantTo(Strength, bStorm ? 1.f : 0.f, Dt, .4f);
        if (bStorm)
        {
            FlashAge += Dt;
            NextStrike -= Dt;
            if (NextStrike <= 0.f)
            {
                // One glow per strike. Allow thunder to decay between strikes.
                ++Strikes;
                NextStrike = Sequence.FRandRange(13.f, 24.f);
                Peak = Strikes == 1 ? .92f : Sequence.FRandRange(.50f, 1.f);
                FlashAge = 0.f;
                RumbleIn = FMath::Lerp(4.2f, 1.6f, Peak);
            }
            else if (RumbleIn >= 0.f)
            {
                RumbleIn -= Dt;
                if (RumbleIn <= 0.f)
                {
                    ++Rumbles;
                    Thunder.Play(World, Sequence.RandRange(1, 1000000), Peak);
                    RumbleIn = -1.f;
                }
            }
            Flash = Peak * FMath::SmoothStep(0.f, .075f, FlashAge)
                * (1.f - FMath::SmoothStep(.075f, .53f, FlashAge));
        }
        Sky.Update(World, Strength, Flash, SolarZ);
    }

    void Update(UWorld* World, float Dt, float SolarZ)
    {
        if (!bActive && !bShower && Rain == 0.f && Wet == 0.f && Water == 0.f) { return; }
        if (bStorm || Strength > 0.f) { UpdateStorm(World, Dt, SolarZ); }
        Rain = FMath::FInterpConstantTo(Rain, bShower ? 1.f : 0.f, Dt, .8f);
        Wet = FMath::Clamp(Wet + Dt * (bShower ? Rain / 9.f : -1.f / 35.f), 0.f, 1.f);
        // Water collects after a film forms and drains before the paving dries.
        const float Rate = bShower ? Rain * FMath::SmoothStep(.45f, .75f, Wet) / 12.f : -1.f / 19.f;
        Water = FMath::Clamp(Water + Rate * Dt, 0.f, 1.f);
        auto* PC = World->GetFirstPlayerController();
        if (!IsValid(PC)) { return; }
        FVector Eye;
        FRotator View;
        PC->GetPlayerViewPoint(Eye, View);
        Ground.Tick(World, Eye, Wet, Water, Dt);
        Drops.Tick(World, Eye, View, Rain, Dt, Strength);
        bActive = Strength > 0.f || Rain > 0.f || Wet > 0.f || Water > 0.f;
    }

    FString Status() const
    {
        return FString::Printf(TEXT("shower=%d rain=%.4f wet=%.4f puddles=%.4f storm=%d strength=%.4f flash=%.4f strikes=%d rumbles=%d playing=%d %s %s"),
            int32(bShower), Rain, Wet, Water, int32(bStorm), Strength, Flash, Strikes, Rumbles,
            int32(Thunder.Playing()), *Drops.Status(), *Ground.Status());
    }
    void Stop() { Thunder.Stop(); Sky.Stop(); Drops.Stop(); Ground.Stop(); }
};
}
