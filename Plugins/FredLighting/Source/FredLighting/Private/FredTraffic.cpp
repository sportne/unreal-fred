#include "FredTraffic.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "UObject/StrongObjectPtr.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredTraffic, Log, All);

namespace FredTraffic
{
static TAutoConsoleVariable<float> TimeOverride(TEXT("Fred.Traffic.Time"), -1.f,
    TEXT("Freeze the intersection clock at this many seconds. Negative restores world time."));

struct FController
{
    const TCHAR* Id;
    double X, Y, AxisX, AxisY;
    int32 Offset;
};
struct FAssignment
{
    double X, Y, Z;
    int32 Controller, Axis;
};
#include "FredTraffic.inl"

static constexpr bool TestPhases()
{
    int32 Greens = 0, Ambers = 0, BothRed = 0, Walks = 0, Clearance = 0;
    for (int32 T = 0; T < 128; ++T)
    {
        const auto A = Phase(T, 0, 0), B = Phase(T, 1, 0);
        if (A.Light != Red && B.Light != Red) { return false; }
        if ((A.Walking || A.Remaining) && A.Light != Green) { return false; }
        if ((A.Walking && (A.Waiting || A.Remaining)) || (!A.Walking && !A.Waiting && !A.Remaining))
        {
            return false;
        }
        Greens += A.Light == Green;
        Ambers += A.Light == Amber;
        BothRed += A.Light == Red && B.Light == Red;
        Walks += A.Walking;
        Clearance += A.Remaining > 0;
    }
    return Greens == 52 && Ambers == 8 && BothRed == 8 && Walks == 16 && Clearance == 34;
}
static_assert(TestPhases());
static_assert(SegmentLit(10, 0) && SegmentLit(10, 8) && !SegmentLit(10, 6) && !SegmentLit(1, 8));

struct FGroup
{
    int32 Controller, Axis;
    FPhase At(int32 Tick) const { return Phase(Tick, Axis, Controllers[Controller].Offset); }
};

static FGroup Resolve(const FTransform& Pose, bool& bPinned)
{
    const FVector P = Pose.GetTranslation();
    for (const auto& Pin : Assignments)
    {
        if (Pin.Controller != INDEX_NONE && P.Equals(FVector(Pin.X, Pin.Y, Pin.Z), 1.0))
        {
            bPinned = true;
            return {Pin.Controller, Pin.Axis};
        }
    }
    // Legacy red and green inserts have no pins. A real head here means the
    // installed geometry has drifted from the controller table.
    bPinned = false;
    const FVector Face = Pose.GetUnitAxis(EAxis::Y);
    FGroup Result{INDEX_NONE, 0};
    double Best = 4000. * 4000.;
    for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Controllers)); ++I)
    {
        const auto& C = Controllers[I];
        const double D2 = FMath::Square(P.X - C.X) + FMath::Square(P.Y - C.Y);
        if (D2 < Best)
        {
            Best = D2;
            Result = {I, FMath::Abs(Face.X * C.AxisX + Face.Y * C.AxisY) > .70710678 ? 0 : 1};
        }
    }
    return Result;
}

using FInstances = UInstancedStaticMeshComponent;

struct FDisplays
{
    TStrongObjectPtr<UStaticMesh> Meshes[4];
    TStrongObjectPtr<UMaterialInstanceDynamic> Colors[6];

    UStaticMesh* Mesh(EAspect Aspect) const
    {
        return Meshes[Aspect <= Green ? 0 : int32(Aspect) - 2].Get();
    }

    bool Load()
    {
        const TCHAR* Names[] = {TEXT("Lens"), TEXT("Walk"), TEXT("Hand"), TEXT("Bar")};
        for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Names)); ++I)
        {
            const FString Path = FString::Printf(TEXT("/Game/World/Regional/Traffic/Displays/SM_Signal%s.SM_Signal%s"),
                Names[I], Names[I]);
            Meshes[I].Reset(LoadObject<UStaticMesh>(nullptr, *Path));
            if (!Meshes[I] || !Meshes[I]->GetMaterial(0)) { return false; }
        }
        const FLinearColor Palette[] = {
            {3.8f, .018f, .036f}, {3.7f, 1.38f, .025f}, {.014f, 2.55f, .89f},
            {2.8f, 2.95f, 3.1f}, {3.45f, .32f, .01f}, {3.45f, .32f, .01f}};
        for (int32 I = 0; I < int32(UE_ARRAY_COUNT(Palette)); ++I)
        {
            Colors[I].Reset(UMaterialInstanceDynamic::Create(Meshes[0]->GetMaterial(0), GetTransientPackage()));
            if (!Colors[I]) { return false; }
            Colors[I]->SetVectorParameterValue(TEXT("Radiance"), Palette[I]);
        }
        return true;
    }
};

struct FBatch
{
    FGroup Group;
    EAspect Aspect;
    int32 Bar, Distance;
    TStrongObjectPtr<FInstances> Component;

    bool ShouldShow(int32 Tick) const
    {
        const FPhase State = Group.At(Tick);
        return Aspect == Segment ? SegmentLit(State.Remaining, Bar)
            : Aspect == Walk ? State.Walking : Aspect == Hand ? State.Waiting : State.Light == Aspect;
    }

    void Show(int32 Tick) const
    {
        const bool Visible = ShouldShow(Tick);
        if (Component->IsVisible() != Visible) { Component->SetVisibility(Visible); }
    }
};

struct FSource
{
    TWeakObjectPtr<UStaticMeshComponent> Component;
    // A static lens is hidden. For integral LED faces keep the housing
    // visible, replacing the orange diode material with the dark panel.
    TStrongObjectPtr<UMaterialInterface> Orange;
};

struct FCell
{
    TArray<FBatch> Batches;
    TArray<FSource> Replaced;
    int32 Vehicles = 0, Pedestrians = 0, Timers = 0, Unassigned = 0, Fallbacks = 0;

    void Collect(const FDisplays& Displays, UStaticMeshComponent* Part)
    {
        UStaticMesh* Asset = Part->GetStaticMesh();
        if (!Asset || !Part->IsRegistered() || !Part->IsVisible() || Part->bHiddenInGame) { return; }
        static const FName Housing(TEXT("SM_Fred_SignalHead")), Crossing(TEXT("SM_Fred_WalkHead")),
            Timer(TEXT("SM_Fred_Countdown")), Stop(TEXT("SM_Fred_SignalRed")), Go(TEXT("SM_Fred_SignalGreen"));
        const FName Name = Asset->GetFName();
        const bool Insert = Name == Stop || Name == Go;
        if (!Insert && Name != Housing && Name != Crossing && Name != Timer) { return; }

        const auto* Ism = Cast<FInstances>(Part);
        const int32 Count = Ism ? Ism->GetInstanceCount() : 1;
        int32 Distance = FMath::RoundToInt(Part->LDMaxDrawDistance);
        if (Ism && Ism->InstanceEndCullDistance > 0) { Distance = Ism->InstanceEndCullDistance; }
        TArray<FTransform, TInlineAllocator<8>> Poses;
        TArray<FGroup, TInlineAllocator<8>> Groups;
        auto Unresolved = [&](const TCHAR* Reason, int32 Instance, const FTransform& Pose)
        {
            ++Unassigned;
            UE_LOG(LogFredTraffic, Warning,
                TEXT("Unassigned signal reason=%s mesh=%s component=%s instance=%d count=%d pose=%s"),
                Reason, *Asset->GetName(), *Part->GetPathName(), Instance, Count, *Pose.ToString());
        };
        for (int32 I = 0; I < Count; ++I)
        {
            FTransform Pose = Part->GetComponentTransform();
            if (Ism && !Ism->GetInstanceTransform(I, Pose, true))
            {
                Unresolved(TEXT("missing-instance-transform"), I, Part->GetComponentTransform());
                return;
            }
            bool bPinned = false;
            const FGroup Group = Resolve(Pose, bPinned);
            if (Group.Controller == INDEX_NONE)
            {
                Unresolved(TEXT("no-controller"), I, Pose);
                return;
            }
            if (!bPinned && !Insert)
            {
                ++Fallbacks;
                UE_LOG(LogFredTraffic, Warning,
                    TEXT("Signal fallback mesh=%s component=%s instance=%d pose=%s junction=%s axis=%d"),
                    *Asset->GetName(), *Part->GetPathName(), I, *Pose.ToString(),
                    Controllers[Group.Controller].Id, Group.Axis);
            }
            Poses.Add(Pose);
            Groups.Add(Group);
        }
        if (Insert)
        {
            Replaced.AddDefaulted_GetRef().Component = Part;
            Part->SetVisibility(false);
            return;
        }
        if (Name != Housing)
        {
            if (!Part->GetMaterial(2) || !Part->GetMaterial(3))
            {
                Unresolved(TEXT("missing-material"), INDEX_NONE, Part->GetComponentTransform());
                return;
            }
            auto& Saved = Replaced.AddDefaulted_GetRef();
            Saved.Component = Part;
            Saved.Orange.Reset(Part->GetMaterial(3));
            Part->SetMaterial(3, Part->GetMaterial(2));
        }
        for (int32 I = 0; I < Count; ++I)
        {
            const FTransform& Pose = Poses[I];
            const FGroup Group = Groups[I];
            auto Add = [&](EAspect Aspect, FVector Offset, int32 Bar = -1, bool Vertical = false)
            {
                auto* Batch = Batches.FindByPredicate([&](const FBatch& B)
                {
                    return B.Group.Controller == Group.Controller && B.Group.Axis == Group.Axis
                        && B.Aspect == Aspect && B.Bar == Bar && B.Distance == Distance;
                });
                if (!Batch)
                {
                    Batch = &Batches.AddDefaulted_GetRef();
                    Batch->Group = Group;
                    Batch->Aspect = Aspect;
                    Batch->Bar = Bar;
                    Batch->Distance = Distance;
                    auto* C = NewObject<FInstances>(GetTransientPackage(), NAME_None, RF_Transient);
                    Batch->Component.Reset(C);
                    C->SetCanEverAffectNavigation(false);
                    C->SetGenerateOverlapEvents(false);
                    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                    C->SetCastShadow(false);
                    C->SetMobility(EComponentMobility::Movable);
                    C->SetStaticMesh(Displays.Mesh(Aspect));
                    C->SetMaterial(0, Displays.Colors[Aspect].Get());
                    C->SetCullDistances(Distance, Distance);
                    C->SetWorldLocation(Pose.GetLocation());
                }
                const FTransform Local(Vertical ? FQuat(FVector::YAxisVector, UE_HALF_PI) : FQuat::Identity,
                                       Offset, FVector(Vertical ? 1.45 : 1., 1., 1.));
                Batch->Component->AddInstance(Local * Pose, true);
            };
            if (Name == Housing)
            {
                ++Vehicles;
                Add(Red, {0, 41, 18});
                Add(Amber, {0, 41, -20});
                Add(Green, {0, 41, -58});
            }
            else if (Name == Crossing)
            {
                ++Pedestrians;
                Add(Hand, FVector::ZeroVector);
                Add(Walk, FVector::ZeroVector);
            }
            else
            {
                ++Timers;
                constexpr double X[] = {0, 3, 3, 0, -3, -3, 0};
                constexpr double Z[] = {10.5, 5.25, -5.25, -10.5, -5.25, 5.25, 0};
                for (int32 J = 0; J < 14; ++J)
                {
                    const int32 K = J % 7;
                    Add(Segment, {X[K] + (J < 7 ? 4.45 : -4.45), 11.65, Z[K]}, J, X[K] != 0);
                }
            }
        }
    }

    void Detach()
    {
        for (auto& B : Batches) { B.Component->UnregisterComponent(); }
        for (auto& Source : Replaced)
        {
            if (auto* Part = Source.Component.Get())
            {
                if (Source.Orange) { Part->SetMaterial(3, Source.Orange.Get()); }
                else { Part->SetVisibility(true); }
            }
        }
    }
};

struct FWorldState
{
    FDisplays Displays;
    TMap<TWeakObjectPtr<ULevel>, FCell> Cells;
    int32 Tick = INDEX_NONE;

    void Drop(ULevel* Level)
    {
        if (Level)
        {
            if (auto* Cell = Cells.Find(Level)) { Cell->Detach(); }
            Cells.Remove(Level);
        }
        else
        {
            for (auto& Pair : Cells) { Pair.Value.Detach(); }
            Cells.Empty();
        }
    }

    void Report() const
    {
        int32 Vehicles = 0, Pedestrians = 0, Timers = 0, Unassigned = 0, Batches = 0, Fallbacks = 0;
        int32 Visible[6] = {}, Mismatch = 0;
        TSet<int32> Active;
        for (const auto& Pair : Cells)
        {
            const FCell& Cell = Pair.Value;
            Vehicles += Cell.Vehicles;
            Pedestrians += Cell.Pedestrians;
            Timers += Cell.Timers;
            Unassigned += Cell.Unassigned;
            Fallbacks += Cell.Fallbacks;
            Batches += Cell.Batches.Num();
            for (const auto& B : Cell.Batches)
            {
                Active.Add(B.Group.Controller);
                const bool On = B.Component->IsVisible();
                Mismatch += !B.Component->IsRegistered() || On != B.ShouldShow(Tick);
                if (On) { Visible[B.Aspect] += B.Component->GetInstanceCount(); }
            }
        }
        Mismatch += Vehicles != Visible[Red] + Visible[Amber] + Visible[Green];
        UE_LOG(LogFredTraffic, Display,
            TEXT("status seconds=%.1f controllers=%d vehicles=%d pedestrians=%d timers=%d unassigned=%d batches=%d red=%d amber=%d green=%d walk=%d hand=%d segments=%d mismatch=%d fallback=%d"),
            Tick / 2., Active.Num(), Vehicles, Pedestrians, Timers, Unassigned, Batches, Visible[Red], Visible[Amber],
            Visible[Green], Visible[Walk], Visible[Hand], Visible[Segment], Mismatch, Fallbacks);
        for (int32 I : Active)
        {
            const auto& C = Controllers[I];
            for (int32 Axis = 0; Axis < 2; ++Axis)
            {
                const auto State = Phase(Tick, Axis, C.Offset);
                UE_LOG(LogFredTraffic, Display,
                    TEXT("junction=%s offset=%d axis=%d light=%s walk=%d hand=%d clearance=%d"),
                    C.Id, C.Offset, Axis,
                    State.Light == Green ? TEXT("green") : State.Light == Amber ? TEXT("amber") : TEXT("red"),
                    int32(State.Walking), int32(State.Waiting), State.Remaining);
            }
        }
    }
};

static TMap<UWorld*, FWorldState> Worlds;
static IConsoleObject* Status = nullptr;

void Update(UWorld* World)
{
    FWorldState* State = Worlds.Find(World);
    if (!State) { return; }
    const double Override = TimeOverride.GetValueOnGameThread();
    const double Seconds = Override >= 0. ? Override : World->GetTimeSeconds();
    const int32 Tick = FMath::FloorToInt32(FMath::Fmod(Seconds, 64.) * 2.);
    if (State->Tick == Tick) { return; }
    State->Tick = Tick;
    for (const auto& Pair : State->Cells)
    {
        for (const auto& B : Pair.Value.Batches) { B.Show(Tick); }
    }
}

void Added(UWorld* World, ULevel* Level)
{
    auto* State = Worlds.Find(World);
    if (!State || State->Cells.Contains(Level)) { return; }
    TRACE_CPUPROFILER_EVENT_SCOPE(FredTraffic_AddLevel);
    auto& Cell = State->Cells.Add(Level);
    for (AActor* Actor : Level->Actors)
    {
        if (!IsValid(Actor) || Actor->IsHidden()) { continue; }
        for (UActorComponent* Component : Actor->GetComponents())
        {
            if (auto* Part = Cast<UStaticMeshComponent>(Component)) { Cell.Collect(State->Displays, Part); }
        }
    }
    for (auto& B : Cell.Batches)
    {
        B.Show(State->Tick);
        B.Component->RegisterComponentWithWorld(World);
    }
    if (Cell.Unassigned)
    {
        UE_LOG(LogFredTraffic, Warning, TEXT("Missing controller or fitting for %d sources in %s"),
            Cell.Unassigned, *Level->GetPathName());
    }
}

void Removed(UWorld* World, ULevel* Level)
{
    if (auto* State = Worlds.Find(World)) { State->Drop(Level); }
}

void Begin(UWorld* World)
{
    if (Worlds.Contains(World)) { return; }
    auto& State = Worlds.Add(World);
    if (!State.Displays.Load())
    {
        UE_LOG(LogFredTraffic, Warning, TEXT("Signal assets unavailable. Keeping original static fixtures."));
        Worlds.Remove(World);
        return;
    }
    Update(World);
    for (ULevel* Level : World->GetLevels())
    {
        if (IsValid(Level) && Level->bIsVisible) { Added(World, Level); }
    }
}

void Cleanup(UWorld* World)
{
    Removed(World, nullptr);
    Worlds.Remove(World);
}

static void Report(UWorld* World)
{
    Update(World);
    if (auto* State = Worlds.Find(World)) { State->Report(); }
    else { UE_LOG(LogFredTraffic, Display, TEXT("No traffic controllers in this world.")); }
}

void Startup()
{
    Status = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Traffic.Status"),
        TEXT("Report loaded vehicle and pedestrian signals and current phases."),
        FConsoleCommandWithWorldDelegate::CreateStatic(&Report));
}

void Shutdown()
{
    IConsoleManager::Get().UnregisterConsoleObject(Status);
    for (auto& Pair : Worlds) { Pair.Value.Drop(nullptr); }
    Worlds.Empty();
}
}
