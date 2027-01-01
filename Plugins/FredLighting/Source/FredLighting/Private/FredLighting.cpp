#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Containers/ArrayView.h"
#include "Engine/Level.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Modules/ModuleManager.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "UObject/StrongObjectPtr.h"
#include "FredWoodland.h"
#include "FredTraffic.h"
#include "FredSurfaces.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredLighting, Log, All);

namespace FredLighting
{
static TAutoConsoleVariable<int32> Pools(TEXT("Fred.Lighting.Pools"), 1, TEXT("Nearby lamp pools (0 off, 1 on)"));
static TAutoConsoleVariable<float> Gain(TEXT("Fred.Lighting.Gain"), 1.f, TEXT("Lamp pool brightness multiplier (0-3)"));
static TAutoConsoleVariable<float> Haze(TEXT("Fred.Lighting.Haze"), 1.f, TEXT("Distant haze density multiplier (0-3)"));

struct FFixture
{
    FName Mesh;
    FVector Lens;
    float Radius;
    float Peak;
    FLinearColor Color;
};

// Mesh-local cm at the opal or lens center unless noted. Both arms extend along +Y.
static TConstArrayView<FFixture> FixturesFor(FName Mesh)
{
    static const FLinearColor Lantern(1.f, .56f, .25f), Road(1.f, .68f, .42f);
    static const FFixture Types[] = {
        { TEXT("SM_MSI_FredericksburgLantern"), {0, 0, 308.35}, 780.f, 2.8f, Lantern },
        { TEXT("SM_Fred_CurbLantern"), {0, 0, 308.65}, 780.f, 2.8f, Lantern },
        { TEXT("SM_Fred_RoadwayArm"), {0, 195.68, 61.903}, 1390.f, 4.75f, Road },
        { TEXT("SM_Fred_LaneArm"), {0, 142.052, 31.497}, 1060.f, 3.4f, Road }
    };
    // Alley_South.blend combines four wall lamps with the building. Put each light
    // 12.8 cm below its opaque ivory diffuser so the underside catches the light.
    static const FName Alley(TEXT("SM_3L_Alley_South"));
    static const FFixture WallLamps[] = {
        { Alley, { 973.948, -981.512, 553}, 740.f, 2.f, Lantern },
        { Alley, { 377.359, -683.232, 553}, 740.f, 2.f, Lantern },
        { Alley, {-219.230, -384.953, 553}, 740.f, 2.f, Lantern },
        { Alley, {-815.819,  -86.673, 553}, 740.f, 2.f, Lantern }
    };
    if (Mesh == Alley) { return MakeArrayView(WallLamps); }
    for (const FFixture& Type : Types)
    {
        if (Type.Mesh == Mesh) { return MakeArrayView(&Type, 1); }
    }
    return {};
}

struct FLens
{
    const FFixture* Type = nullptr;
    FVector Position = FVector::ZeroVector;
};

struct FCell
{
    TArray<FLens> Lenses;
    int32 NextActor = 0;

    void Collect(const AActor& Actor)
    {
        // Include every child on M_Junction as well as single meshes and regional ISMs.
        for (UActorComponent* Component : Actor.GetComponents())
        {
            const auto* Mesh = Cast<UStaticMeshComponent>(Component);
            if (!Mesh || !Mesh->GetStaticMesh()) { continue; }
            const auto Types = FixturesFor(Mesh->GetStaticMesh()->GetFName());
            if (Types.IsEmpty() || !Mesh->IsRegistered() || !Mesh->IsVisible()) { continue; }
            auto AddFixtures = [&](const FTransform& Pose)
            {
                for (const FFixture& Type : Types)
                {
                    Lenses.Add({&Type, Pose.TransformPosition(Type.Lens)});
                }
            };
            if (const auto* Instances = Cast<UInstancedStaticMeshComponent>(Mesh))
            {
                FTransform Transform;
                for (int32 I = 0, N = Instances->GetInstanceCount(); I < N; ++I)
                {
                    if (Instances->GetInstanceTransform(I, Transform, true))
                    {
                        AddFixtures(Transform);
                    }
                }
            }
            else
            {
                AddFixtures(Mesh->GetComponentTransform());
            }
        }
    }
};

struct FSlot
{
    TStrongObjectPtr<UPointLightComponent> Light;
    FLens Lens;
    float RangeWeight = 0.f;
    float Weight = 0.f;

    void Assign(UWorld* World, const FLens& Source)
    {
        Lens = Source;
        if (!Light)
        {
            Light.Reset(NewObject<UPointLightComponent>(GetTransientPackage(), NAME_None, RF_Transient));
            Light->SetMobility(EComponentMobility::Movable);
            Light->SetCastShadows(false);
            Light->SetAffectTranslucentLighting(false);
            Light->SetIndirectLightingIntensity(0.f);
            Light->SetVolumetricScatteringIntensity(0.f);
            Light->SetSpecularScale(.22f);
            // Soft finite falloff avoids a hot spot inside the lamp at the maps' fixed exposure.
            Light->SetUseInverseSquaredFalloff(false);
            Light->SetIntensityUnits(ELightUnits::Unitless);
            Light->SetLightFalloffExponent(3.5f);
            Light->SetIntensity(0.f);
        }
        Light->SetWorldLocation(Lens.Position);
        Light->SetLightColor(Lens.Type->Color);
        Light->SetAttenuationRadius(Lens.Type->Radius);
        if (!Light->IsRegistered()) { Light->RegisterComponentWithWorld(World); }
    }
};

struct FWorldLighting
{
    FredSurfaces::FBindings Surfaces;
    static constexpr int32 MaxLights = 8;
    TWeakObjectPtr<UMaterialParameterCollection> Sky;
    TStrongObjectPtr<UExponentialHeightFogComponent> Fog;
    TMap<TWeakObjectPtr<ULevel>, FCell> Cells;
    FSlot Slots[MaxLights];
    FVector LastView = FVector::ZeroVector;
    float SampleIn = 0.f;
    float SolarZ = 0.f;
    float Night = 0.f;
    bool bHasSky = false;
    bool bWatching = false;
    bool bScanning = false;
    bool bReselect = false;

    void SampleSky(UWorld* World)
    {
        // The maps already reference the collection. Never initiate an asset load.
        if (!Sky.IsValid())
        {
            Sky = FindObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/MarketSquare/Sky/MPC_MS_Sky.MPC_MS_Sky"));
        }
        const auto* Instance = Sky.IsValid() ? World->GetParameterCollectionInstance(Sky.Get()) : nullptr;
        static const FName SolarName(TEXT("Solar")), CoverageName(TEXT("Coverage"));
        FLinearColor Sun = FLinearColor::White;
        bHasSky = Instance && Instance->GetVectorParameterValue(SolarName, Sun);
        SolarZ = bHasSky ? Sun.B : 1.f;
        Night = FMath::SmoothStep(0.f, .28f, .25f - SolarZ);

        const float Density = bHasSky ? .0022f * FMath::Clamp(Haze.GetValueOnGameThread(), 0.f, 3.f) : 0.f;
        if (Density == 0.f)
        {
            if (Fog) { Fog->SetFogDensity(0.f); }
            return;
        }
        if (!Fog)
        {
            Fog.Reset(NewObject<UExponentialHeightFogComponent>(GetTransientPackage(), NAME_None, RF_Transient));
            Fog->SetWorldLocation(FVector(0, 0, 500));
            Fog->SetVolumetricFog(false);
            Fog->SetStartDistance(7000.f);
            Fog->SetFogCutoffDistance(1000000.f); // Keep the 41 km sky dome clear.
            Fog->SetFogHeightFalloff(.08f);
            Fog->SetFogMaxOpacity(.20f);
        }
        float Coverage = .5f;
        Instance->GetScalarParameterValue(CoverageName, Coverage);
        const float Storm = FMath::SmoothStep(.57f, 1.f, Coverage);
        const float Day = FMath::SmoothStep(-.17f, .23f, SolarZ);
        const float Twilight = 1.f - FMath::SmoothStep(0.f, .20f, FMath::Abs(SolarZ - .035f));
        const auto DayColor = FMath::Lerp(FLinearColor(.50f,.66f,.83f), FLinearColor(.46f,.53f,.62f), Storm);
        const auto Base = FMath::Lerp(FLinearColor(.017f,.027f,.062f), DayColor, Day);
        const auto Tint = FMath::Lerp(Base, FLinearColor(.42f,.24f,.20f), Twilight * (1.f - .65f * Storm));
        Fog->SetFogDensity(Density);
        if (!Fog->FogInscatteringLuminance.Equals(Tint, .001f)) { Fog->SetFogInscatteringColor(Tint); }
        if (!Fog->IsRegistered()) { Fog->RegisterComponentWithWorld(World); }
    }

    void Scan()
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(FredLighting_Scan);
        // Spread dusk and large streaming bursts across frames. Cells store only static positions.
        int32 Budget = 256;
        for (auto& Pair : Cells)
        {
            ULevel* Level = Pair.Key.Get();
            FCell& Cell = Pair.Value;
            if (!Level || Cell.NextActor == INDEX_NONE) { continue; }
            const int32 Before = Cell.Lenses.Num();
            while (Budget > 0 && Cell.NextActor < Level->Actors.Num())
            {
                AActor* Actor = Level->Actors[Cell.NextActor++];
                if (IsValid(Actor) && !Actor->IsHidden()) { Cell.Collect(*Actor); }
                --Budget;
            }
            if (Cell.Lenses.Num() != Before) { bReselect = true; }
            if (Cell.NextActor >= Level->Actors.Num()) { Cell.NextActor = INDEX_NONE; }
            if (Budget == 0) { return; }
        }
        bScanning = false;
    }

    FSlot* Occupant(const FLens& Lens)
    {
        for (FSlot& Slot : Slots)
        {
            if (Slot.Lens.Type && Slot.Lens.Position.Equals(Lens.Position, .5)) { return &Slot; }
        }
        return nullptr;
    }

    void Select(UWorld* World, FVector View)
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(FredLighting_Select);
        struct FCandidate { FLens Lens; float Distance; float Score; };
        TArray<FCandidate, TInlineAllocator<32>> Nearby;
        constexpr float Range = 6500.f;
        for (const auto& Pair : Cells)
        {
            for (const FLens& Lens : Pair.Value.Lenses)
            {
                const double D2 = FVector::DistSquared(Lens.Position, View);
                if (D2 >= Range * Range) { continue; }
                const float D = static_cast<float>(FMath::Sqrt(D2));
                // A newcomer must be two metres nearer to displace a lit fixture.
                Nearby.Add({Lens, D, D - (Occupant(Lens) ? 200.f : 0.f)});
            }
        }
        Nearby.Sort([](const FCandidate& A, const FCandidate& B) { return A.Score < B.Score; });
        for (FSlot& Slot : Slots) { Slot.RangeWeight = 0.f; }
        int32 Chosen = 0;
        for (const FCandidate& Item : Nearby)
        {
            FSlot* Match = Occupant(Item.Lens);
            if (Match && Match->RangeWeight > 0.f) { continue; }
            if (!Match)
            {
                for (FSlot& Slot : Slots)
                {
                    if (!Slot.Lens.Type)
                    {
                        Slot.Assign(World, Item.Lens);
                        Match = &Slot;
                        break;
                    }
                }
            }
            if (Match) { Match->RangeWeight = FMath::SmoothStep(0.f, 3000.f, Range - Item.Distance); }
            if (++Chosen == MaxLights) { break; }
        }
        bReselect = false;
        LastView = View;
    }

    void Update(UWorld* World, float DeltaSeconds)
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(FredLighting_Update);
        SampleIn -= DeltaSeconds;
        if (SampleIn <= 0.f)
        {
            SampleIn = .1f;
            SampleSky(World);
            APlayerController* PC = World->GetFirstPlayerController();
            const bool bWant = Night > 0.f && Pools.GetValueOnGameThread() && IsValid(PC);
            if (bWant != bWatching)
            {
                bWatching = bScanning = bReselect = bWant;
                if (bWatching)
                {
                    for (ULevel* Level : World->GetLevels())
                    {
                        if (IsValid(Level) && Level->bIsVisible) { Cells.FindOrAdd(Level); }
                    }
                }
                else
                {
                    Cells.Empty();
                    for (FSlot& Slot : Slots) { Slot.RangeWeight = 0.f; }
                }
            }
            if (bWatching)
            {
                FVector View;
                FRotator Rotation;
                PC->GetPlayerViewPoint(View, Rotation);
                if (bReselect || FVector::DistSquared(LastView, View) > 625.) { Select(World, View); }
            }
        }
        if (bScanning) { Scan(); }
        const float Scale = FMath::Clamp(Gain.GetValueOnGameThread(), 0.f, 3.f);
        for (FSlot& Slot : Slots)
        {
            if (!Slot.Lens.Type) { continue; }
            Slot.Weight = FMath::FInterpConstantTo(Slot.Weight, Night * Slot.RangeWeight, DeltaSeconds, 3.f);
            Slot.Light->SetIntensity(Slot.Lens.Type->Peak * Slot.Weight * Scale);
            if (Slot.Weight == 0.f && Slot.RangeWeight == 0.f)
            {
                // Never reposition a visible light. Retry any waiting candidates at the next sample.
                Slot.Lens = {};
                bReselect = true;
            }
        }
    }

    void Report() const
    {
        int32 Fixtures = 0, Pending = 0, Active = 0;
        for (const auto& Pair : Cells)
        {
            Fixtures += Pair.Value.Lenses.Num();
            Pending += Pair.Value.NextActor != INDEX_NONE;
        }
        for (const FSlot& Slot : Slots) { Active += Slot.Light && Slot.Light->Intensity > 0.f; }
        UE_LOG(LogFredLighting, Display,
            TEXT("status sky=%d solarZ=%.4f factor=%.4f pools=%d gain=%.2f hazeDensity=%.5f levels=%d pending=%d fixtures=%d active=%d"),
            int32(bHasSky), SolarZ, Night, Pools.GetValueOnGameThread(), Gain.GetValueOnGameThread(),
            Fog ? Fog->FogDensity : 0.f, Cells.Num(), Pending, Fixtures, Active);
        for (int32 I = 0; I < MaxLights; ++I)
        {
            const FSlot& Slot = Slots[I];
            if (!Slot.Lens.Type) { continue; }
            UE_LOG(LogFredLighting, Display,
                TEXT("slot=%d mesh=%s cm=(%s) weight=%.4f target=%.4f intensity=%.4f radius=%.0f shadows=%d"),
                I, *Slot.Lens.Type->Mesh.ToString(), *Slot.Light->GetComponentLocation().ToString(),
                Slot.Weight, Night * Slot.RangeWeight, Slot.Light->Intensity, Slot.Light->AttenuationRadius,
                int32(Slot.Light->CastShadows));
        }
    }

    void Detach()
    {
        if (Fog) { Fog->UnregisterComponent(); }
        for (FSlot& Slot : Slots) { if (Slot.Light) { Slot.Light->UnregisterComponent(); } }
    }
};
}

class FFredLightingModule final : public IModuleInterface
{
    TMap<UWorld*, FredLighting::FWorldLighting> Worlds;
    IConsoleObject* Status = nullptr;

    virtual void StartupModule() override
    {
        FredWoodland::Startup();
        FredTraffic::Startup();
        FWorldDelegates::OnWorldInitializedActors.AddRaw(this, &FFredLightingModule::Begin);
        FWorldDelegates::OnWorldPostActorTick.AddRaw(this, &FFredLightingModule::Update);
        FWorldDelegates::LevelAddedToWorld.AddRaw(this, &FFredLightingModule::Added);
        FWorldDelegates::LevelRemovedFromWorld.AddRaw(this, &FFredLightingModule::Removed);
        FWorldDelegates::OnWorldCleanup.AddRaw(this, &FFredLightingModule::Cleanup);
        Status = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Lighting.Status"),
            TEXT("Log the current sky, haze, fixture cache and lamp pool."),
            FConsoleCommandWithWorldDelegate::CreateRaw(this, &FFredLightingModule::Report));
    }

    virtual void ShutdownModule() override
    {
        FredWoodland::Shutdown();
        FredTraffic::Shutdown();
        IConsoleManager::Get().UnregisterConsoleObject(Status);
        FWorldDelegates::OnWorldInitializedActors.RemoveAll(this);
        FWorldDelegates::OnWorldPostActorTick.RemoveAll(this);
        FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
        FWorldDelegates::LevelRemovedFromWorld.RemoveAll(this);
        FWorldDelegates::OnWorldCleanup.RemoveAll(this);
        for (auto& Pair : Worlds) { Pair.Value.Detach(); }
        Worlds.Empty();
    }

    void Begin(const FActorsInitializedParams& Params)
    {
        UWorld* World = Params.World;
        if (!World->IsGameWorld() || World->GetNetMode() == NM_DedicatedServer) { return; }
        const FString Map = UWorld::RemovePIEPrefix(World->GetMapName());
        if (Map == TEXT("L_MarketSquare_Main") || Map == TEXT("L_RegionalStream"))
        {
            auto& State = Worlds.FindOrAdd(World);
            if (Map == TEXT("L_RegionalStream")) { State.Surfaces.Begin(World); }
            FredTraffic::Begin(World);
        }
    }

    void Update(UWorld* World, ELevelTick, float DeltaSeconds)
    {
        if (auto* State = Worlds.Find(World))
        {
            State->Update(World, DeltaSeconds);
            FredTraffic::Update(World);
        }
    }

    void Added(ULevel* Level, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (State && Level)
        {
            State->Surfaces.Add(Level);
            FredTraffic::Added(World, Level);
        }
        if (State && State->bWatching && Level)
        {
            State->Cells.FindOrAdd(Level);
            State->bScanning = true;
        }
    }

    void Removed(ULevel* Level, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (State) { FredTraffic::Removed(World, Level); }
        if (State && State->bWatching)
        {
            if (Level) { State->Cells.Remove(Level); }
            else { State->Cells.Empty(); }
            State->bReselect = true;
        }
    }

    void Report(UWorld* World)
    {
        if (auto* State = Worlds.Find(World)) { State->Report(); }
        else { UE_LOG(LogFredLighting, Display, TEXT("No active Fredericksburg game world.")); }
    }

    void Cleanup(UWorld* World, bool, bool)
    {
        if (auto* State = Worlds.Find(World))
        {
            FredTraffic::Cleanup(World);
            State->Detach();
            Worlds.Remove(World);
        }
    }
};

IMPLEMENT_MODULE(FFredLightingModule, FredLighting)
