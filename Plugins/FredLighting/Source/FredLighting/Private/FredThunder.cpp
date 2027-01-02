#include "FredThunder.h"

#include "Components/AudioComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Math/RandomStream.h"
#include "Sound/SoundWaveProcedural.h"

namespace FredThunder
{
constexpr int32 Rate = 16000;
constexpr int32 Samples = 6 * Rate;

static void Render(int16* PCM, int32 Seed, float Strength)
{
    FRandomStream Random(Seed);
    float Crack = 0.f, Body = 0.f, Roll = 0.f;
    float Echo = 0.f, Distant = 0.f;
    float Edge = 0.f, Mid = 0.f, Low = 0.f, Bass = 0.f, Drift = 0.f;
    int32 Next = 0;
    for (int32 I = 0; I < Samples; ++I)
    {
        // A cluster of short arrivals, then broader, irregular echoes.
        if (I == Next && I < 4 * Rate)
        {
            const bool bClose = I < Rate / 5;
            const float Energy = I == 0 ? 1.f : Random.FRandRange(.35f, .85f) * (1.f - I / float(5 * Rate));
            if (bClose)
            {
                Crack += Energy * Strength;
                Body += Energy;
                Roll += Energy * .55f;
                Next += Random.RandRange(700, 2400);
            }
            else
            {
                Body += Energy * .06f;
                Echo += Energy;
                Next += Random.RandRange(2800, 13300);
            }
        }

        // Progressively darker bands ring out for about 45, 240 and 740 ms.
        Crack = Crack < .00001f ? 0.f : Crack * .99861f;
        Body *= .99974f;
        Roll *= .999916f;
        // Let distant rolls swell over ~60 ms to soften separate arrivals.
        Echo *= .999874f;
        Distant += .001f * (Echo - Distant);
        const float Noise = 2.f * Random.GetFraction() - 1.f;
        Edge += .59f * (Noise * Crack - Edge);
        Mid += .14f * (Noise * Body - Mid);
        Low += .049f * (Noise * (Roll + Distant) - Low);
        Bass += .033f * (Low - Bass);
        Drift += .012f * (Bass - Drift);
        const float Mix = .38f * Edge + .7f * Mid + 4.4f * (Bass - Drift);
        const float Fade = FMath::Min(1.f, I / 16.f) * FMath::Min(1.f, (Samples - 1 - I) / float(Rate));
        PCM[I] = static_cast<int16>(30000.f * Fade * Mix / (1.f + FMath::Abs(Mix)));
    }
}

void FState::Play(UWorld* World, int32 Seed, float Strength)
{
    Stop();
    if (!World || !World->AllowAudioPlayback() || !GEngine || !GEngine->UseSound() || Strength <= 0.f)
    {
        return;
    }

    Strength = FMath::Min(Strength, 1.f);
    USoundWaveProcedural* Wave = NewObject<USoundWaveProcedural>();
    Wave->SetSampleRate(Rate);
    Wave->NumChannels = 1;
    Wave->Duration = float(Samples) / Rate;
    Wave->bLooping = false;
    if (UAudioComponent* Audio = UGameplayStatics::CreateSound2D(World, Wave, Strength))
    {
        TArray<int16> PCM;
        PCM.SetNumUninitialized(Samples);
        Render(PCM.GetData(), Seed, Strength);
        Wave->QueueAudio(reinterpret_cast<const uint8*>(PCM.GetData()), Samples * sizeof(int16));
        Voice = Audio;
        Audio->bIsUISound = false;
        Audio->Play();
        // Procedural waves keep supplying silence once their queue drains.
        Audio->StopDelayed(Wave->Duration);
    }
}

void FState::Stop()
{
    if (UAudioComponent* Audio = Voice.Get())
    {
        Audio->Stop();
    }
    Voice.Reset();
}

bool FState::Playing() const
{
    const UAudioComponent* Audio = Voice.Get();
    return Audio && Audio->IsPlaying();
}
}
