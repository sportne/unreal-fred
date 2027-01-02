#pragma once

#include "CoreMinimal.h"

class UAudioComponent;
class UWorld;

namespace FredThunder
{
struct FState
{
    void Play(UWorld* World, int32 Seed, float Strength);
    void Stop();
    bool Playing() const;

private:
    TWeakObjectPtr<UAudioComponent> Voice;
};
}
