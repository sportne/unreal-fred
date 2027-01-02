#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Containers/ArrayView.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Level.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Math/Float16Color.h"
#include "Modules/ModuleManager.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "SceneView.h"
#include "SceneViewExtension.h"
#include "TextureResource.h"
#include "UObject/StrongObjectPtr.h"
#include "FredWoodland.h"
#include "FredTraffic.h"
#include "FredSurfaces.h"
#include "FredWeather.h"
#include <atomic>

DEFINE_LOG_CATEGORY_STATIC(LogFredLighting, Log, All);
DEFINE_LOG_CATEGORY_STATIC(LogFredGrade, Log, All);
DEFINE_LOG_CATEGORY_STATIC(LogFredShade, Log, All);
DEFINE_LOG_CATEGORY_STATIC(LogFredAir, Log, All);
DEFINE_LOG_CATEGORY_STATIC(LogFredNight, Log, All);

namespace FredLighting
{
static TAutoConsoleVariable<int32> Pools(TEXT("Fred.Lighting.Pools"), 1, TEXT("Nearby lamp pools (0 off, 1 on)"));
static TAutoConsoleVariable<int32> Reach(TEXT("Fred.Lighting.Reach"), 1,
    TEXT("Regional lamp selection (0 original eight lights, 1 longer distance fade with up to 24 lights)"));
static TAutoConsoleVariable<float> Gain(TEXT("Fred.Lighting.Gain"), 1.f, TEXT("Lamp pool brightness multiplier (0-3)"));
static TAutoConsoleVariable<float> Haze(TEXT("Fred.Lighting.Haze"), 1.f, TEXT("Distant haze density multiplier (0-3)"));
static TAutoConsoleVariable<int32> Ambient(TEXT("Fred.Ambient"), 0,
    TEXT("Regional daylight bounce cubemap (0 off, 1 gentle, 2 strong reference)"));
static TAutoConsoleVariable<int32> Grade(TEXT("Fred.Grade"), 0,
    TEXT("Regional daylight grade (0 original, 1 manual, 2 bounded histogram)"));

static bool ExtendedRange()
{
    static const auto* Range = IConsoleManager::Get().FindTConsoleVariableDataInt(
        TEXT("r.DefaultFeature.AutoExposure.ExtendDefaultLuminanceRange"));
    return Range && Range->GetValueOnGameThread() == 1;
}

// Observe the game's blended settings and UE's existing delayed exposure readback.
// Never touch the render thread's view state from a console command.
struct FGradeMeter final : FWorldSceneViewExtension
{
    FGradeMeter(const FAutoRegister& AutoReg, UWorld* InWorld) : FWorldSceneViewExtension(AutoReg, InWorld) {}

    std::atomic<float> Exposure{0.f};
    EAutoExposureMethod Method = AEM_Manual;
    float MinInput = 1.f, MaxInput = 1.f, Bias = 0.f;
    float Slope = 0.f, Toe = 0.f, Shoulder = 0.f;
    bool bEye = false;
    float AOIntensity = 0.f, FadeRadius = 0.f, FadeDistance = 0.f;
    bool bContactShadows = false;
    bool bFog = false, bVolume = false, bFunctions = false, bShadows = false;

    void SetupView(FSceneViewFamily& Family, FSceneView& View) override
    {
        if (!View.bIsGameView || View.bIsSceneCapture) { return; }
        const auto& PP = View.FinalPostProcessSettings;
        Method = PP.AutoExposureMethod;
        MinInput = PP.AutoExposureMinBrightness;
        MaxInput = PP.AutoExposureMaxBrightness;
        Bias = PP.AutoExposureBias;
        Slope = PP.FilmSlope;
        Toe = PP.FilmToe;
        Shoulder = PP.FilmShoulder;
        bEye = Family.EngineShowFlags.EyeAdaptation;
        AOIntensity = PP.AmbientOcclusionIntensity;
        FadeRadius = PP.AmbientOcclusionFadeRadius;
        FadeDistance = PP.AmbientOcclusionFadeDistance;
        bContactShadows = Family.EngineShowFlags.ContactShadows && Family.EngineShowFlags.DynamicShadows;
        const auto& Flags = Family.EngineShowFlags;
        bFog = Flags.Fog && Flags.Materials && !Family.UseDebugViewPS()
            && !Flags.StationaryLightOverlap && !Flags.LightMapDensity;
        bVolume = bFog && Flags.VolumetricFog;
        bFunctions = Flags.Lighting && Flags.LightFunctions;
        bShadows = Flags.Lighting && Flags.DynamicShadows;
    }

    void PreRenderView_RenderThread(FRDGBuilder&, FSceneView& View) override
    {
        if (View.bIsGameView && !View.bIsSceneCapture)
        {
            Exposure.store(View.GetLastEyeAdaptationExposure(), std::memory_order_relaxed);
        }
    }

    void Report(int32 Mode) const
    {
        static const auto* QualityVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptationQuality"));
        static const auto* OverrideVar = IConsoleManager::Get().FindConsoleVariable(TEXT("r.EyeAdaptation.MethodOverride"));
        const int32 Quality = QualityVar ? QualityVar->GetInt() : -1;
        const int32 Override = OverrideVar ? OverrideVar->GetInt() : -1;
        EAutoExposureMethod Effective = Method;
        if (Quality == 1 && Effective != AEM_Manual) { Effective = AEM_Basic; }
        if (Override == 1) { Effective = AEM_Histogram; }
        if (Override == 2) { Effective = AEM_Basic; }
        if (!bEye || Override == 3) { Effective = AEM_Manual; }
        const bool bExtended = ExtendedRange();
        const auto AsEV = [&](float Input)
        {
            // The authored manual camera has physical settings off, so its min/max are ignored.
            return Effective == AEM_Manual ? 0.f : bExtended ? Input : FMath::Log2(FMath::Max(Input, .0001f));
        };
        UE_LOG(LogFredGrade, Display,
            TEXT("grade mode=%d active=%d method=%s minEV=%.4f maxEV=%.4f bias=%.4f extended=%d minInput=%.4f maxInput=%.4f exposure=%.5f eye=%d quality=%d override=%d slope=%.4f toe=%.4f shoulder=%.4f"),
            Mode, int32(Mode != 0), Effective == AEM_Histogram ? TEXT("histogram") : Effective == AEM_Basic ? TEXT("basic") : TEXT("manual"),
            AsEV(MinInput), AsEV(MaxInput), Bias, int32(bExtended), MinInput, MaxInput,
            Exposure.load(std::memory_order_relaxed), int32(bEye), Quality, Override, Slope, Toe, Shoulder);
    }
};

static UTextureCube* MakeFillCube(FLinearColor Ground, FLinearColor Sky)
{
    // UE 5.9 samples diffuse at mip count - 4 (8x8). The cosine-weighted mean of
    // a linear directional gradient scales its slope by 2/3. End at the global mean.
    constexpr int32 Edge = 16;
    UTextureCube* Cube = UTextureCube::CreateTransient(Edge, Edge, PF_FloatRGBA);
    if (!Cube) { return nullptr; }
    Cube->SRGB = false;
    Cube->NeverStream = true;
    auto& Mips = Cube->GetPlatformData()->Mips;
    for (int32 Size = Edge; Size > 0; Size /= 2)
    {
        if (Size != Edge) { Mips.Add(new FTexture2DMipMap(Size, Size, 1)); }
        auto& Data = Mips.Last().BulkData;
        Data.Lock(LOCK_READ_WRITE);
        auto* Pixels = reinterpret_cast<FFloat16Color*>(Data.Realloc(6 * Size * Size * sizeof(FFloat16Color)));
        const float Slope = Size == Edge ? 1.f : (2.f / 3.f) * FMath::Log2(float(Size)) / 3.f;
        for (int32 Face = 0; Face < 6; ++Face)
        {
            for (int32 Y = 0; Y < Size; ++Y)
            {
                for (int32 X = 0; X < Size; ++X)
                {
                    const float U = (2.f * X + 1.f) / Size - 1.f;
                    const float V = (2.f * Y + 1.f) / Size - 1.f;
                    // World Z on +X, -X, +Y, -Y, +Z, -Z, in Unreal cube face order.
                    const float Z[] = {-U, U, V, -V, 1.f, -1.f};
                    const float Up = Z[Face] / FMath::Sqrt(1.f + U * U + V * V);
                    *Pixels++ = FFloat16Color(FMath::Lerp(Ground, Sky, .5f + .5f * Slope * Up));
                }
            }
        }
        Data.Unlock();
    }
    Cube->UpdateResource();
    return Cube;
}

static void SetFill(UWorld* World, TStrongObjectPtr<UPostProcessComponent>& Fill,
    float Power, FLinearColor Ground, FLinearColor Sky)
{
    if (Power <= 0.f)
    {
        if (Fill && Fill->IsRegistered()) { Fill->UnregisterComponent(); }
        return;
    }
    if (!Fill)
    {
        UTextureCube* Cube = MakeFillCube(Ground, Sky);
        if (!Cube)
        {
            UE_LOG(LogFredLighting, Error, TEXT("Could not create the ambient cubemap."));
            return;
        }
        Fill.Reset(NewObject<UPostProcessComponent>(GetTransientPackage(), NAME_None, RF_Transient));
        Fill->bUnbound = true;
        Fill->Settings.AmbientCubemap = Cube;
        Fill->Settings.bOverride_AmbientCubemapIntensity = true;
    }
    Fill->Settings.AmbientCubemapIntensity = Power;
    if (!Fill->IsRegistered()) { Fill->RegisterComponentWithWorld(World); }
}

struct FPool
{
    float Radius;
    float Peak;
};

struct FFixture
{
    FName Mesh;
    FVector Lens;
    FPool Original;
    FPool Wide;
    FLinearColor Color;
};

// Mesh-local cm at the opal or lens center unless noted. Both arms extend along +Y.
static TConstArrayView<FFixture> FixturesFor(FName Mesh)
{
    static const FLinearColor Lantern(1.f, .56f, .25f), Road(1.f, .68f, .42f);
    // The foot of the William stairs is about 15.3 m from the nearest arm.
    // Ease the peaks on tall fittings as the wider falloff reaches street level.
    static const FFixture Types[] = {
        { TEXT("SM_MSI_FredericksburgLantern"), {0, 0, 308.35}, {780.f, 2.8f}, {1000.f, 2.85f}, Lantern },
        { TEXT("SM_Fred_CurbLantern"), {0, 0, 308.65}, {780.f, 2.8f}, {1150.f, 3.05f}, Lantern },
        { TEXT("SM_Fred_RoadwayArm"), {0, 195.68, 61.903}, {1390.f, 4.75f}, {2050.f, 4.25f}, Road },
        { TEXT("SM_Fred_LaneArm"), {0, 142.052, 31.497}, {1060.f, 3.4f}, {1500.f, 3.15f}, Road }
    };
    // Alley_South.blend combines four wall lamps with the building. Put each light
    // 12.8 cm below its opaque ivory diffuser so the underside catches the light.
    static const FName Alley(TEXT("SM_3L_Alley_South"));
    static const FFixture WallLamps[] = {
        { Alley, { 973.948, -981.512, 553}, {740.f, 2.f}, {850.f, 2.f}, Lantern },
        { Alley, { 377.359, -683.232, 553}, {740.f, 2.f}, {850.f, 2.f}, Lantern },
        { Alley, {-219.230, -384.953, 553}, {740.f, 2.f}, {850.f, 2.f}, Lantern },
        { Alley, {-815.819,  -86.673, 553}, {740.f, 2.f}, {850.f, 2.f}, Lantern }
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
        if (!Light->IsRegistered()) { Light->RegisterComponentWithWorld(World); }
    }
};

struct FStreetShade
{
    int32 Mode = 0;
    TStrongObjectPtr<UPostProcessComponent> Occlusion;
    TWeakObjectPtr<ULightComponent> ModifiedSun;
    float OldLength = 0.f, OldStrength = 0.f;
    bool bOldWorldSpace = false;

    static ULightComponent* FindSun(UWorld* World)
    {
        // MS_Sun is the city's only directional light. Actor labels are editor-only
        // and the sky sequence deliberately disables Atmosphere Sun Light.
        ULightComponent* Result = nullptr;
        for (TActorIterator<ADirectionalLight> It(World); It; ++It)
        {
            if (Result) { return nullptr; }
            Result = It->GetLightComponent();
        }
        return IsValid(Result) && Result->IsRegistered() && Result->GetMobility() == EComponentMobility::Movable
            && Result->CastShadows && Result->CastDynamicShadows ? Result : nullptr;
    }

    void RestoreSun()
    {
        if (ULightComponent* Light = ModifiedSun.Get())
        {
            Light->ContactShadowLength = OldLength;
            Light->ContactShadowLengthInWS = bOldWorldSpace;
            Light->ContactShadowCastingIntensity = OldStrength;
            Light->MarkRenderStateDirty();
        }
        ModifiedSun.Reset();
    }

    void Apply(UWorld* World, int32 Requested)
    {
        if ((Requested & 1) && !Occlusion)
        {
            Occlusion.Reset(NewObject<UPostProcessComponent>(GetTransientPackage(), NAME_None, RF_Transient));
            Occlusion->bUnbound = true;
            Occlusion->Priority = 11.f;
            auto& PP = Occlusion->Settings;
            // GTX GTAO gets its sample radius from r.GTAO.FalloffEnd. Scale
            // intensity and fade width together so the 30–80 m gradient stays
            // at the original .5 / 5000 while steps gain definition up close.
            PP.bOverride_AmbientOcclusionIntensity = true;
            PP.AmbientOcclusionIntensity = .70f;
            PP.bOverride_AmbientOcclusionFadeRadius = true;
            PP.AmbientOcclusionFadeRadius = 7000.f;
            Occlusion->RegisterComponentWithWorld(World);
        }
        else if (!(Requested & 1) && Occlusion)
        {
            Occlusion->UnregisterComponent();
            Occlusion.Reset();
        }

        if (!(Requested & 2)) { RestoreSun(); }
        else if (!ModifiedSun.IsValid())
        {
            if (ULightComponent* Light = FindSun(World))
            {
                ModifiedSun = Light;
                OldLength = Light->ContactShadowLength;
                bOldWorldSpace = Light->ContactShadowLengthInWS;
                OldStrength = Light->ContactShadowCastingIntensity;
                Light->ContactShadowLengthInWS = true;
                Light->ContactShadowLength = 12.f; // cm, independent of camera distance
                Light->ContactShadowCastingIntensity = .5f;
                Light->MarkRenderStateDirty();
            }
            else { UE_LOG(LogFredShade, Warning, TEXT("Expected a single movable city sun.")); }
        }
        Mode = Requested;
    }

    void Report(UWorld* World, const FGradeMeter& View) const
    {
        const ULightComponent* Light = FindSun(World);
        const auto Read = [](const TCHAR* Name)
        {
            const auto* Var = IConsoleManager::Get().FindConsoleVariable(Name);
            return Var ? Var->GetInt() : -1;
        };
        const auto HasOverride = [](const TCHAR* Name)
        {
            const auto* Var = IConsoleManager::Get().FindConsoleVariable(Name);
            return Var && Var->GetFloat() >= 0.f;
        };
        const bool bOverrides = HasOverride(TEXT("r.ContactShadows.OverrideLength"))
            || HasOverride(TEXT("r.ContactShadows.OverrideShadowCastingIntensity"))
            || HasOverride(TEXT("r.ContactShadows.OverrideNonShadowCastingIntensity"));
        const bool bEnabled = View.bContactShadows && Read(TEXT("r.ContactShadows")) > 0;
        UE_LOG(LogFredShade, Display,
            TEXT("shade mode=%d ao=%d intensity=%.4f fadeRadius=%.1f fadeDistance=%.1f method=%d downsample=%d spatial=%d contact=%d sun=%d length=%.2f world=%d strength=%.4f enabled=%d levels=%d overrides=%d"),
            Mode, int32(Occlusion && Occlusion->IsRegistered()), View.AOIntensity, View.FadeRadius, View.FadeDistance,
            Read(TEXT("r.AmbientOcclusion.Method")), Read(TEXT("r.GTAO.Downsample")), Read(TEXT("r.GTAO.SpatialFilter")),
            int32(Light && Light == ModifiedSun.Get()), int32(Light != nullptr), Light ? Light->ContactShadowLength : 0.f,
            int32(Light && Light->ContactShadowLengthInWS), Light ? Light->ContactShadowCastingIntensity : 0.f,
            int32(bEnabled), Read(TEXT("r.AmbientOcclusionLevels")), int32(bOverrides));
    }
};

struct FRegionalAir
{
    int32 Mode = 0;
    TStrongObjectPtr<UMaterialInterface> Cloud;
    TWeakObjectPtr<UDirectionalLightComponent> ModifiedSun;
    TStrongObjectPtr<UMaterialInterface> OldFunction;
    float OldBrightness = 0.f, OldDistance = 0.f, OldFraction = 0.f;
    bool bFading = false, bTriedLoad = false;

    bool TunedHaze() const { return Mode == 1 || Mode == 5; }

    void RestoreSun()
    {
        if (auto* Sun = ModifiedSun.Get())
        {
            if (bFading) { Sun->SetShadowDistanceFadeoutFraction(OldFraction); }
            else
            {
                Sun->SetLightFunctionMaterial(OldFunction.Get());
                Sun->SetLightFunctionDisabledBrightness(OldBrightness);
                Sun->SetLightFunctionFadeDistance(OldDistance);
            }
        }
        OldFunction.Reset();
        ModifiedSun.Reset();
        bFading = false;
    }

    void UpdateSun(UWorld* World, bool bDayClouds)
    {
        const bool bWantFade = Mode == 4;
        const bool bWantCloud = (Mode == 2 || Mode == 5) && bDayClouds;
        if (ModifiedSun.IsValid())
        {
            if (bFading ? bWantFade : bWantCloud) { return; }
            RestoreSun();
        }
        if (!bWantFade && !bWantCloud) { return; }
        // The material shares the dome's clock, solar vector and coverage.
        // Keep it resident after first use, even through a fully clear sky.
        if (bWantCloud && !bTriedLoad)
        {
            bTriedLoad = true;
            Cloud.Reset(LoadObject<UMaterialInterface>(nullptr,
                TEXT("/Game/World/Regional/Lighting/M_R20_CloudShade.M_R20_CloudShade")));
            if (!Cloud) { UE_LOG(LogFredAir, Error, TEXT("Missing regional cloud shadow material.")); }
        }
        if (bWantCloud && !Cloud) { return; }
        auto* Sun = Cast<UDirectionalLightComponent>(FStreetShade::FindSun(World));
        if (!Sun) { return; }
        ModifiedSun = Sun;
        bFading = bWantFade;
        if (bFading)
        {
            // Spread the final CSM blend over 45% of the existing range.
            OldFraction = Sun->ShadowDistanceFadeoutFraction;
            Sun->SetShadowDistanceFadeoutFraction(.45f);
        }
        else
        {
            OldFunction.Reset(Sun->LightFunctionMaterial.Get());
            OldBrightness = Sun->DisabledBrightness;
            OldDistance = Sun->LightFunctionFadeDistance;
            Sun->SetLightFunctionDisabledBrightness(1.f);
            Sun->SetLightFunctionFadeDistance(1000000.f);
            Sun->SetLightFunctionMaterial(Cloud.Get());
        }
    }

    void Report(UWorld* World, const FGradeMeter& View, const UExponentialHeightFogComponent* Fog) const
    {
        const auto Read = [](const TCHAR* Name)
        {
            const auto* Var = IConsoleManager::Get().FindConsoleVariable(Name);
            return Var ? Var->GetInt() : -1;
        };
        const auto* Sun = Cast<UDirectionalLightComponent>(FStreetShade::FindSun(World));
        const bool bFog = Fog && Fog->IsRegistered() && Fog->FogDensity > 0.f && View.bFog && Read(TEXT("r.Fog")) == 1;
        const bool bClouds = Sun && Cloud && Sun->LightFunctionMaterial.Get() == Cloud.Get();
        const bool bVolumeEnabled = View.bVolume && Read(TEXT("r.VolumetricFog")) > 0;
        const bool bFunctions = View.bFunctions && Read(TEXT("r.LightFunctionQuality")) > 0;
        const bool bShadows = View.bShadows && Read(TEXT("r.ShadowQuality")) > 0;
        UE_LOG(LogFredAir, Display,
            TEXT("air mode=%d haze=%d clouds=%d volume=%d fade=%d fog=%d density=%.6f cap=%.3f sun=%d function=%d seconds=%.3f volumeEnabled=%d gridPixel=%d gridZ=%d range=%.1f fraction=%.3f shadows=%d"),
            Mode, int32(bFog && TunedHaze()), int32(bClouds), int32(bFog && Fog->bEnableVolumetricFog),
            int32(bFading && Sun && Sun == ModifiedSun.Get()), int32(bFog),
            Fog ? Fog->FogDensity : 0.f, Fog ? Fog->FogMaxOpacity : 0.f,
            int32(Sun != nullptr), int32(bFunctions), World->GetTimeSeconds(), int32(bVolumeEnabled),
            Read(TEXT("r.VolumetricFog.GridPixelSize")), Read(TEXT("r.VolumetricFog.GridSizeZ")),
            Sun ? Sun->DynamicShadowDistanceMovableLight : 0.f, Sun ? Sun->ShadowDistanceFadeoutFraction : 0.f,
            int32(bShadows));
    }
};

struct FWorldLighting
{
    FredSurfaces::FBindings Surfaces;
    FredWeather::FState Weather;
    FStreetShade Shade;
    FRegionalAir Air;
    static constexpr int32 MaxLights = 24;
    bool bLongReach = false;
    int32 SlotBudget() const { return bLongReach ? MaxLights : 8; }
    int32 RangeCM() const { return bLongReach ? 8500 : 6500; }
    TWeakObjectPtr<UMaterialParameterCollection> Sky;
    TStrongObjectPtr<UExponentialHeightFogComponent> Fog;
    TStrongObjectPtr<UPostProcessComponent> Bounce;
    TStrongObjectPtr<UPostProcessComponent> NightFill;
    TStrongObjectPtr<UPostProcessComponent> StreetGrade;
    TSharedPtr<FGradeMeter, ESPMode::ThreadSafe> Meter;
    bool bRegional = false;
    int32 AmbientMode = 0;
    int32 GradeMode = 0;
    int32 NightMode = 0;
    float WideWeight = 0.f;
    float Coverage = .5f;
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

    void ReportAmbient() const
    {
        const bool bActive = Bounce && Bounce->IsRegistered();
        UE_LOG(LogFredLighting, Display,
            TEXT("ambient mode=%d active=%d intensity=%.5f solarZ=%.4f coverage=%.4f mips=%d"),
            AmbientMode, int32(bActive), bActive ? Bounce->Settings.AmbientCubemapIntensity : 0.f,
            SolarZ, Coverage, bActive ? Bounce->Settings.AmbientCubemap->GetNumMips() : 0);
    }

    void UpdateAmbient(UWorld* World, float Storm)
    {
        const int32 Mode = Ambient.GetValueOnGameThread();
        const float Peak = Mode == 1 ? .12f : Mode == 2 ? .30f : 0.f;
        const float Power = bHasSky ? Peak * FMath::SmoothStep(0.f, .42f, SolarZ) * (1.f - .5f * Storm) : 0.f;
        const bool bWasActive = Bounce && Bounce->IsRegistered();
        SetFill(World, Bounce, Power, FLinearColor(.96f, .80f, .65f), FLinearColor(.04f, .05f, .06f));
        if (Mode != AmbientMode || bWasActive != bool(Bounce && Bounce->IsRegistered()))
        {
            AmbientMode = Mode;
            ReportAmbient();
        }
    }

    void UpdateNight(UWorld* World, float DeltaSeconds)
    {
        // Crossfade the comparison even with the clock held. Keep sky fill
        // independent of pool selection so it never tracks the player.
        WideWeight = FMath::FInterpConstantTo(WideWeight, NightMode ? 1.f : 0.f, DeltaSeconds, 2.5f);
        const float Current = NightFill && NightFill->IsRegistered() ? NightFill->Settings.AmbientCubemapIntensity : 0.f;
        float Target = 0.f;
        if (NightMode == 2 && bHasSky)
        {
            const float Twilight = FMath::SmoothStep(-.22f, .04f, SolarZ);
            Target = (.045f + .055f * Twilight) * (1.f - FMath::SmoothStep(.11f, .25f, SolarZ));
        }
        if (Current != Target)
        {
            const float Power = FMath::FInterpConstantTo(Current, Target, DeltaSeconds, .25f);
            SetFill(World, NightFill, Power, FLinearColor(.08f, .09f, .12f), FLinearColor(.57f, .76f, 1.f));
        }
    }

    void UpdateGrade(UWorld* World)
    {
        const int32 Requested = Grade.GetValueOnGameThread();
        GradeMode = Requested == 1 || Requested == 2 ? Requested : 0;
        if (!GradeMode)
        {
            if (StreetGrade && StreetGrade->IsRegistered()) { StreetGrade->UnregisterComponent(); }
            return;
        }
        if (!StreetGrade)
        {
            StreetGrade.Reset(NewObject<UPostProcessComponent>(GetTransientPackage(), NAME_None, RF_Transient));
            StreetGrade->bUnbound = true;
            StreetGrade->Priority = 10.f; // MS_SkyExposure is unbound at priority zero.
            auto& Settings = StreetGrade->Settings;
            Settings.bOverride_FilmSlope = true;
            Settings.bOverride_FilmToe = true;
            Settings.bOverride_FilmShoulder = true;
            Settings.bOverride_AutoExposureMethod = true;
            Settings.bOverride_AutoExposureMinBrightness = true;
            Settings.bOverride_AutoExposureMaxBrightness = true;
            Settings.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
            Settings.AutoExposureApplyPhysicalCameraExposure = false;
            Settings.bOverride_AutoExposureBias = true;
            Settings.AutoExposureBias = 0.f;
            // Trim the brightest sky and deepest doorways from the street meter.
            Settings.bOverride_AutoExposureLowPercent = true;
            Settings.AutoExposureLowPercent = 25.f;
            Settings.bOverride_AutoExposureHighPercent = true;
            Settings.AutoExposureHighPercent = 80.f;
            Settings.bOverride_AutoExposureSpeedUp = true;
            Settings.AutoExposureSpeedUp = 3.f;
            Settings.bOverride_AutoExposureSpeedDown = true;
            Settings.AutoExposureSpeedDown = 2.f;
        }
        // Keep the neutral grey pivot and black point. Relax contrast near the toe
        // and roll off bright siding without introducing a cast on brick or sky.
        auto& PP = StreetGrade->Settings;
        const float Day = bHasSky ? FMath::SmoothStep(.08f, .38f, SolarZ) : 0.f;
        PP.FilmSlope = FMath::Lerp(.88f, .85f, Day);
        PP.FilmToe = FMath::Lerp(.55f, .52f, Day);
        PP.FilmShoulder = FMath::Lerp(.26f, .275f, Day);

        // UE 5.9 converts white-point bounds to 18% grey internally. At zero
        // bias, EV 0 matches the manual camera. Fade the range closed at dusk.
        const bool bAdapt = GradeMode == 2 && Day > 0.f;
        const bool bExtended = ExtendedRange();
        const float MinEV = -.20f * Day, MaxEV = .12f * Day;
        PP.AutoExposureMethod = bAdapt ? AEM_Histogram : AEM_Manual;
        PP.AutoExposureMinBrightness = !bAdapt ? 1.f : bExtended ? MinEV : FMath::Exp2(MinEV);
        PP.AutoExposureMaxBrightness = !bAdapt ? 1.f : bExtended ? MaxEV : FMath::Exp2(MaxEV);
        if (!StreetGrade->IsRegistered()) { StreetGrade->RegisterComponentWithWorld(World); }
    }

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

        Coverage = .5f;
        if (Instance) { Instance->GetScalarParameterValue(CoverageName, Coverage); }
        const float Storm = FMath::SmoothStep(.57f, 1.f, Coverage);
        if (bRegional)
        {
            UpdateAmbient(World, Storm);
            UpdateGrade(World);
            if (Air.Mode || Air.ModifiedSun.IsValid())
            {
                Air.UpdateSun(World, bHasSky && SolarZ > .08f && Coverage > 0.f && Coverage < 1.f);
            }
        }

        float Density = bHasSky ? .0022f * FMath::Clamp(Haze.GetValueOnGameThread(), 0.f, 3.f) : 0.f;
        if (Density == 0.f && !Fog) { return; }
        if (!Fog)
        {
            Fog.Reset(NewObject<UExponentialHeightFogComponent>(GetTransientPackage(), NAME_None, RF_Transient));
            Fog->SetWorldLocation(FVector(0, 0, 500));
            Fog->SetVolumetricFog(false);
            Fog->SetStartDistance(7000.f);
            Fog->SetFogCutoffDistance(1000000.f); // Keep the 41 km sky dome clear.
            Fog->SetFogHeightFalloff(.08f);
        }
        const bool bVolume = Air.Mode == 3 && Density > 0.f;
        if (Fog->bEnableVolumetricFog != bVolume)
        {
            // Keep the ordinary height fog beyond the local scattering grid.
            const auto* Defaults = GetDefault<UExponentialHeightFogComponent>();
            Fog->SetVolumetricFogStartDistance(bVolume ? 2000.f : Defaults->VolumetricFogStartDistance);
            Fog->SetVolumetricFogNearFadeInDistance(bVolume ? 3000.f : Defaults->VolumetricFogNearFadeInDistance);
            Fog->SetVolumetricFogDistance(bVolume ? 24000.f : Defaults->VolumetricFogDistance);
            Fog->SetVolumetricFogExtinctionScale(bVolume ? 2.f : Defaults->VolumetricFogExtinctionScale);
            Fog->SetVolumetricFog(bVolume);
        }
        const float Squall = bRegional ? Weather.Strength : 0.f;
        Fog->SetFogMaxOpacity(FMath::Lerp(Air.TunedHaze() ? .34f : .20f, .67f, Squall));
        Fog->SetStartDistance(FMath::Lerp(7000.f, 1600.f, Squall));
        if (Density == 0.f) { Fog->SetFogDensity(0.f); return; }
        const float Day = FMath::SmoothStep(-.17f, .23f, SolarZ);
        const float Twilight = 1.f - FMath::SmoothStep(0.f, .20f, FMath::Abs(SolarZ - .035f));
        if (Air.TunedHaze())
        {
            // Leave the nearest 70 m clear. Carry more of the sky tint across
            // the river, especially under low cloud and in the low sun.
            Density *= 1.f + Day * (.80f + .85f * Storm + .35f * Twilight);
        }
        const auto DayColor = FMath::Lerp(FLinearColor(.50f,.66f,.83f), FLinearColor(.46f,.53f,.62f), Storm);
        const auto Base = FMath::Lerp(FLinearColor(.017f,.027f,.062f), DayColor, Day);
        const auto Tint = FMath::Lerp(Base, FLinearColor(.42f,.24f,.20f), Twilight * (1.f - .65f * Storm));
        Fog->SetFogDensity(Density * (1.f + 2.4f * Squall));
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
        const float Range = float(RangeCM());
        for (const auto& Pair : Cells)
        {
            for (const FLens& Lens : Pair.Value.Lenses)
            {
                const double D2 = FVector::DistSquared(Lens.Position, View);
                if (D2 >= Range * Range) { continue; }
                const float D = static_cast<float>(FMath::Sqrt(D2));
                // Only the original eight-light selection needs the two metre priority.
                Nearby.Add({Lens, D, D - (!bLongReach && Occupant(Lens) ? 200.f : 0.f)});
            }
        }
        Nearby.Sort([](const FCandidate& A, const FCandidate& B) { return A.Score < B.Score; });
        // At crowded corners fade toward the first excluded fixture, so exchanging
        // two equally distant lamps happens in darkness. Preserve full light within
        // 35 m and at least 10 m of falloff even in an unusually dense cluster.
        const float Edge = bLongReach && Nearby.Num() > MaxLights
            ? FMath::Max(4500.f, Nearby[MaxLights].Distance) : Range;
        for (FSlot& Slot : Slots) { Slot.RangeWeight = 0.f; }
        int32 Chosen = 0;
        for (const FCandidate& Item : Nearby)
        {
            const float Weight = FMath::SmoothStep(0.f, Edge - 3500.f, Edge - Item.Distance);
            if (bLongReach && Weight < .0001f) { break; }
            FSlot* Match = Occupant(Item.Lens);
            if (Match && Match->RangeWeight > 0.f) { continue; }
            if (!Match)
            {
                for (int32 I = 0; I < SlotBudget(); ++I)
                {
                    FSlot& Slot = Slots[I];
                    if (!Slot.Lens.Type)
                    {
                        Slot.Assign(World, Item.Lens);
                        Match = &Slot;
                        break;
                    }
                }
            }
            if (Match) { Match->RangeWeight = Weight; }
            if (++Chosen == SlotBudget()) { break; }
        }
        // After a live return to eight slots keep the surviving components in
        // the original slot range without moving their lights in the world.
        if (bRegional && !bLongReach)
        {
            int32 Free = 0;
            for (int32 I = SlotBudget(); I < MaxLights; ++I)
            {
                if (Slots[I].RangeWeight == 0.f) { continue; }
                while (Free < SlotBudget() && Slots[Free].Lens.Type) { ++Free; }
                if (Free == SlotBudget()) { break; }
                Swap(Slots[Free], Slots[I]);
            }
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
            const bool bExtended = bRegional && Reach.GetValueOnGameThread() != 0;
            if (bLongReach != bExtended)
            {
                bLongReach = bExtended;
                bReselect = true;
            }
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
        if (bRegional)
        {
            UpdateNight(World, DeltaSeconds);
            Weather.Update(World, DeltaSeconds, SolarZ);
        }
        const float Scale = FMath::Clamp(Gain.GetValueOnGameThread(), 0.f, 3.f);
        for (FSlot& Slot : Slots)
        {
            if (!Slot.Lens.Type) { continue; }
            const float Target = Night * Slot.RangeWeight;
            // Ease small changes between the 10 Hz distance samples. Entirely
            // retired lamps still release their slot in at most a third of a second.
            const float Next = bLongReach && Target > 0.f
                ? FMath::FInterpTo(Slot.Weight, Target, DeltaSeconds, 12.f) : Target;
            Slot.Weight = FMath::FInterpConstantTo(Slot.Weight, Next, DeltaSeconds, 3.f);
            const FFixture& Type = *Slot.Lens.Type;
            Slot.Light->SetAttenuationRadius(FMath::Lerp(Type.Original.Radius, Type.Wide.Radius, WideWeight));
            const float Peak = FMath::Lerp(Type.Original.Peak, Type.Wide.Peak, WideWeight);
            Slot.Light->SetIntensity(Peak * Slot.Weight * Scale);
            if (Slot.Weight == 0.f && Slot.RangeWeight == 0.f)
            {
                // Never reposition a visible light. Retry any waiting candidates at the next sample.
                Slot.Lens = {};
                bReselect = true;
            }
        }
    }

    void Report(UWorld* World) const
    {
        int32 Fixtures = 0, Pending = 0, Active = 0;
        for (const auto& Pair : Cells)
        {
            Fixtures += Pair.Value.Lenses.Num();
            Pending += Pair.Value.NextActor != INDEX_NONE;
        }
        for (const FSlot& Slot : Slots) { Active += Slot.Light && Slot.Light->Intensity > 0.f; }
        UE_LOG(LogFredLighting, Display,
            TEXT("status sky=%d solarZ=%.4f factor=%.4f pools=%d gain=%.2f hazeDensity=%.5f levels=%d pending=%d fixtures=%d active=%d reach=%d budget=%d rangeCM=%d"),
            int32(bHasSky), SolarZ, Night, Pools.GetValueOnGameThread(), Gain.GetValueOnGameThread(),
            Fog ? Fog->FogDensity : 0.f, Cells.Num(), Pending, Fixtures, Active, int32(bLongReach), SlotBudget(), RangeCM());
        if (bRegional) { ReportAmbient(); }
        if (bRegional) { UE_LOG(LogFredLighting, Display, TEXT("weather %s"), *Weather.Status()); }
        if (Meter)
        {
            Meter->Report(GradeMode);
            Shade.Report(World, *Meter);
            Air.Report(World, *Meter, Fog.Get());
            const bool bFill = NightFill && NightFill->IsRegistered();
            UE_LOG(LogFredNight, Display, TEXT("night mode=%d fill=%d intensity=%.5f mips=%d"),
                NightMode, int32(bFill), bFill ? NightFill->Settings.AmbientCubemapIntensity : 0.f,
                bFill ? NightFill->Settings.AmbientCubemap->GetNumMips() : 0);
        }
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
        if (bRegional) { Weather.Stop(); }
        Shade.Apply(nullptr, 0);
        Air.RestoreSun();
        Meter.Reset();
        if (StreetGrade && StreetGrade->IsRegistered()) { StreetGrade->UnregisterComponent(); }
        if (Bounce && Bounce->IsRegistered()) { Bounce->UnregisterComponent(); }
        if (NightFill && NightFill->IsRegistered()) { NightFill->UnregisterComponent(); }
        if (Fog) { Fog->UnregisterComponent(); }
        for (FSlot& Slot : Slots) { if (Slot.Light) { Slot.Light->UnregisterComponent(); } }
    }
};
}

class FFredLightingModule final : public IModuleInterface
{
    TMap<UWorld*, FredLighting::FWorldLighting> Worlds;
    IConsoleObject* Status = nullptr;
    IConsoleObject* ShadeCommand = nullptr;
    IConsoleObject* AirCommand = nullptr;
    IConsoleObject* NightCommand = nullptr;
    IConsoleObject* RainCommand = nullptr;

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
            TEXT("Log the current sky, haze, fixture cache, lamp pool and regional lighting settings."),
            FConsoleCommandWithWorldDelegate::CreateRaw(this, &FFredLightingModule::Report));
        ShadeCommand = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Shade"),
            TEXT("Regional shadows (0 original, 1 near AO, 2 sun contacts, 3 both)"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this, &FFredLightingModule::SetShade));
        AirCommand = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Air"),
            TEXT("Regional atmosphere (0 original, 1 haze, 2 cloud shadows, 3 volumetric fog, 4 shadow fade, 5 haze + clouds)"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this, &FFredLightingModule::SetAir));
        NightCommand = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Night"),
            TEXT("Regional night lighting (0 original, 1 wider pools, 2 wider pools + cool sky fill)"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this, &FFredLightingModule::SetNight));
        RainCommand = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Rain"),
            TEXT("Regional precipitation: on/storm/off for gradual changes, dry/soaked for instant endpoints"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this, &FFredLightingModule::SetRain));
    }

    virtual void ShutdownModule() override
    {
        FredWoodland::Shutdown();
        FredTraffic::Shutdown();
        IConsoleManager::Get().UnregisterConsoleObject(Status);
        IConsoleManager::Get().UnregisterConsoleObject(ShadeCommand);
        IConsoleManager::Get().UnregisterConsoleObject(AirCommand);
        IConsoleManager::Get().UnregisterConsoleObject(NightCommand);
        IConsoleManager::Get().UnregisterConsoleObject(RainCommand);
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
            State.bRegional = Map == TEXT("L_RegionalStream");
            if (State.bRegional)
            {
                State.Air.Mode = 1;
                State.NightMode = 1;
                State.WideWeight = 1.f;
                State.Surfaces.Begin(World);
                State.Meter = FSceneViewExtensions::NewExtension<FredLighting::FGradeMeter>(World);
            }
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
            if (State->bRegional) { State->Weather.Ground.AddLevel(Level); }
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
        if (State && State->bRegional) { State->Weather.Ground.RemoveLevel(Level); }
        if (State && State->bWatching)
        {
            if (Level) { State->Cells.Remove(Level); }
            else { State->Cells.Empty(); }
            State->bReselect = true;
        }
    }

    void SetShade(const TArray<FString>& Args, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (!State || !State->bRegional) { return; }
        if (Args.Num() != 1 || Args[0].Len() != 1 || Args[0][0] < '0' || Args[0][0] > '3')
        {
            UE_LOG(LogFredShade, Warning, TEXT("Fred.Shade 0 original, 1 near AO, 2 sun contacts, 3 both"));
            return;
        }
        State->Shade.Apply(World, Args[0][0] - '0');
    }

    void SetAir(const TArray<FString>& Args, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (!State || !State->bRegional) { return; }
        if (Args.Num() != 1 || Args[0].Len() != 1 || Args[0][0] < '0' || Args[0][0] > '5')
        {
            UE_LOG(LogFredAir, Warning, TEXT("Fred.Air 0 original, 1 haze, 2 cloud shadows, 3 volumetric fog, 4 shadow fade, 5 haze + clouds"));
            return;
        }
        State->Air.Mode = Args[0][0] - '0';
        State->SampleSky(World);
    }

    void SetRain(const TArray<FString>& Args, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (!State || !State->bRegional) { return; }
        if (Args.Num() != 1 || !State->Weather.Set(Args[0]))
        {
            UE_LOG(LogFredLighting, Warning, TEXT("Use Fred.Rain on, storm, off, dry or soaked"));
        }
    }

    void SetNight(const TArray<FString>& Args, UWorld* World)
    {
        auto* State = Worlds.Find(World);
        if (!State || !State->bRegional) { return; }
        if (Args.Num() != 1 || Args[0].Len() != 1 || Args[0][0] < '0' || Args[0][0] > '2')
        {
            UE_LOG(LogFredNight, Warning, TEXT("Fred.Night 0 original, 1 wider pools, 2 wider pools + cool sky fill"));
            return;
        }
        State->NightMode = Args[0][0] - '0';
    }

    void Report(UWorld* World)
    {
        if (auto* State = Worlds.Find(World)) { State->Report(World); }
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
