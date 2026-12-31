// Temporary Windows Development comparison only. No actors or map edits are saved.
#if UE_BUILD_DEVELOPMENT && PLATFORM_WINDOWS && !WITH_EDITOR
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredHorizon, Log, All);

namespace FredHorizon
{
void Woodland(UWorld* World, bool Enabled);
bool CheckWoodland(UWorld* World);
void Ground(UWorld* World, bool Enabled);
bool CheckGround(UWorld* World);

struct FExperiment
{
    TWeakObjectPtr<UWorld> Active;
    FString Mode;

    void Verify(const TCHAR* Phase, UWorld* World) const
    {
        if (!World || World != Active.Get())
        {
            UE_LOG(LogFredHorizon, Error, TEXT("No active comparison on this world"));
            return;
        }
        const bool TreesOK = CheckWoodland(World);
        const bool GroundOK = CheckGround(World);
        if (!TreesOK || !GroundOK)
        {
            UE_LOG(LogFredHorizon, Error, TEXT("Invalid comparison mode=%s wood=%d ground=%d"),
                *Mode, int32(TreesOK), int32(GroundOK));
            return;
        }
        UE_LOG(LogFredHorizon, Display, TEXT("%s mode=%s wood=1 ground=1"), Phase, *Mode);
    }

    void Start(const TArray<FString>& Args, UWorld* World)
    {
        if (!World || !World->IsGameWorld() || !Mode.IsEmpty() || Args.Num() != 1 ||
            !World->GetMapName().EndsWith(TEXT("L_RegionalStream")))
        {
            UE_LOG(LogFredHorizon, Error, TEXT("Use one mode per fresh city launch"));
            return;
        }
        const bool Both = Args[0] == TEXT("both");
        const bool Trees = Both || Args[0] == TEXT("woodland");
        const bool Surfaces = Both || Args[0] == TEXT("ground");
        if (!Trees && !Surfaces && Args[0] != TEXT("control"))
        {
            UE_LOG(LogFredHorizon, Error, TEXT("Unknown horizon comparison"));
            return;
        }
        Active = World;
        Mode = Args[0];
        Woodland(World, Trees);
        Ground(World, Surfaces);
        Verify(TEXT("applied"), World);
    }
};

static FExperiment Test;
static FAutoConsoleCommandWithWorldAndArgs Configure(TEXT("Fred.Horizon"),
    TEXT("<control|woodland|ground|both> Measure one configuration per game."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(&Test, &FExperiment::Start));
static FAutoConsoleCommandWithWorldAndArgs Inspect(TEXT("Fred.Horizon.Status"),
    TEXT("Verify the active distant woodland and ground trial."),
    FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
    { Test.Verify(TEXT("status"), World); }));
}
#endif
