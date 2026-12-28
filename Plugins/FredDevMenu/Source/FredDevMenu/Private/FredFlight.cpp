#include "FredDevSession.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "WorldPartition/WorldPartitionSubsystem.h"

void FFredDevSession::StartFlight()
{
    if (Pilot.IsValid()) { return; }
    auto* Move = Pawn->GetCharacterMovement();
    OldSpeed = Move->MaxFlySpeed;
    OldAcceleration = Move->MaxAcceleration;
    OldBrake = Move->BrakingDecelerationFlying;
    Move->StopMovementImmediately();
    Move->SetMovementMode(MOVE_Flying);

    // ArchVis consumes mouse deltas only in PhysWalking. Block its axis callbacks
    // while flying and drive both view and motion from the local player's keys.
    Pilot.Reset(NewObject<UInputComponent>(PC.Get(), NAME_None, RF_Transient));
    Pilot->Priority = 100;
    Pilot->bBlockInput = true;
    PC->PushInputComponent(Pilot.Get());
}

void FFredDevSession::EndFlight()
{
    if (!Pilot.IsValid()) { return; }
    if (PC.IsValid()) { PC->PopInputComponent(Pilot.Get()); }
    Pilot.Reset();
    LandingDeadline = 0;
    if (Pawn.IsValid())
    {
        auto* Move = Pawn->GetCharacterMovement();
        Move->MaxFlySpeed = OldSpeed;
        Move->MaxAcceleration = OldAcceleration;
        Move->BrakingDecelerationFlying = OldBrake;
        Move->StopMovementImmediately();
        Move->SetMovementMode(MOVE_Walking);
    }
}

void FFredDevSession::Fly()
{
    auto* Move = Pawn->GetCharacterMovement();
    Move->MaxFlySpeed = Speed * 100;
    Move->MaxAcceleration = Speed * 500;
    Move->BrakingDecelerationFlying = Speed * 900;
    if (Panel || LandingDeadline > 0)
    {
        Move->StopMovementImmediately();
        return;
    }

    float X, Y;
    PC->GetInputMouseDelta(X, Y);
    const auto View = Pawn->GetViewRotation().GetNormalized();
    const double Pitch = FMath::Clamp(View.Pitch + Y * 0.15, -85., 85.);
    const double Yaw = View.Yaw + X * 0.15;
    Pawn->SetActorRotation(FRotator(0, Yaw, 0));
    PC->SetControlRotation(FRotator(Pitch, 0, 0));
    auto Axis = [this](FKey Plus, FKey Minus) { return PC->IsInputKeyDown(Plus) - PC->IsInputKeyDown(Minus); };
    Pawn->AddMovementInput(FRotator(Pitch, Yaw, 0).Vector(), Axis(EKeys::W, EKeys::S));
    Pawn->AddMovementInput(Pawn->GetActorRightVector(), Axis(EKeys::D, EKeys::A));
    Pawn->AddMovementInput(FVector::UpVector, Axis(EKeys::E, EKeys::Q));
}

bool FFredDevSession::Land(bool bTravel)
{
    if (!Pilot.IsValid()) { return true; }
    const auto* Capsule = Pawn->GetCapsuleComponent();
    const auto Shape = Capsule->GetCollisionShape();
    const FVector Here = Pawn->GetActorLocation();
    const FVector Start = Here + FVector::UpVector * (bTravel ? 160. : 0.);
    const FVector End = Here - FVector::UpVector * (bTravel ? 300. : 50000.);
    UWorld* World = PC->GetWorld();
    auto* Partition = World->GetSubsystem<UWorldPartitionSubsystem>();
    LandingState = TEXT("streaming");
    if (Partition && !Partition->IsStreamingCompleted(PC.Get())) { return false; }
    const FCollisionQueryParams Query(SCENE_QUERY_STAT(FredLanding), false, Pawn.Get());
    const FCollisionResponseParams Response(Capsule->GetCollisionResponseToChannels());
    const ECollisionChannel Channel = Capsule->GetCollisionObjectType();
    FHitResult Hit;
    LandingState = TEXT("no-surface");
    if (!World->SweepSingleByChannel(Hit, Start, End, FQuat::Identity, Channel, Shape, Query, Response)) { return false; }
    LandingState = TEXT("unsafe-surface");
    if (Hit.bStartPenetrating || !Pawn->GetCharacterMovement()->IsWalkable(Hit)) { return false; }

    const FVector Target = Hit.Location + FVector::UpVector * 2.15;
    // A return to a settled pose or a stationary Fly -> Walk already has floor clearance.
    // UE can report no movement for very small, nonzero deltas. Check the actual destination.
    const bool bInPlace = Here.Equals(Target, 0.1);
    LandingState = TEXT("blocked");
    if (World->OverlapBlockingTestByChannel(bInPlace ? Here : Target, FQuat::Identity, Channel, Shape, Query, Response)) { return false; }
    LandingState = TEXT("move-failed");
    if (!bInPlace && !Pawn->SetActorLocation(Target, false, nullptr, ETeleportType::TeleportPhysics)) { return false; }
    LandingState = bInPlace ? TEXT("in-place") : TEXT("moved");
    EndFlight();
    return true;
}

void FFredDevSession::Travel(const FPose& Dest)
{
    if (LandingDeadline > 0.)
    {
        Message = TEXT("Wait for the landing to finish.");
        return;
    }
    const FRotator View = Pawn->GetViewRotation();
    const FPose Origin{Pawn->GetActorLocation(), float(View.Pitch), float(View.Yaw), Pilot.IsValid()};
    if (!Pawn->SetActorLocationAndRotation(Dest.Center, FRotator(0, Dest.Yaw, 0), false, nullptr, ETeleportType::TeleportPhysics))
    {
        Message = TEXT("Travel failed. Previous stop kept.");
        Report(TEXT("travel-failed"));
        return;
    }
    Previous = Origin;
    StartFlight();
    Pawn->GetCharacterMovement()->StopMovementImmediately();
    PC->SetControlRotation(FRotator(Dest.Pitch, 0, 0));
    LandingTicks = 0;
    LandingState = Dest.bFly ? TEXT("flight") : TEXT("pending");
    LandingDeadline = Dest.bFly ? 0. : FPlatformTime::Seconds() + 8.;
    Message = Dest.bFly ? TEXT("Flying  /  Q down, E up") : TEXT("Checking the landing...");
}
