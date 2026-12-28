#pragma once

#include "CoreMinimal.h"
#include "Framework/Application/IInputProcessor.h"
#include "Input/Reply.h"
#include "Styling/SlateColor.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/Character.h"
#include "Components/InputComponent.h"
#include "LevelSequencePlayer.h"
#include "UObject/StrongObjectPtr.h"

class FFredDevSession final : public IInputProcessor, public TSharedFromThis<FFredDevSession>
{
public:
    explicit FFredDevSession(APlayerController* Owner);
    void Detach();
    void Update();
    void Run(const FString& Command);
    bool Owns(APlayerController* Owner) const { return PC.Get() == Owner && Pawn.Get() == Owner->GetCharacter(); }
    virtual void Tick(float, FSlateApplication&, TSharedRef<ICursor>) override {}
    virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event) override;
    virtual const TCHAR* GetDebugName() const override { return TEXT("FredDevMenu"); }

private:
    TWeakObjectPtr<APlayerController> PC;
    TWeakObjectPtr<ACharacter> Pawn;
    TWeakObjectPtr<UGameViewportClient> Viewport;
    TSharedPtr<SWidget> Panel;
    bool bOldCursor = false;
    bool bOldIgnore = false;
    EMouseLockMode OldLock{};
    EMouseCaptureMode OldCapture{};
    FString Message = TEXT("F10 or Esc to return to the street");
    double FrameStart = 0;
    int32 Frames = 0;
    double FrameMs = 0;
    TSharedRef<SWidget> BuildPanel();
    void SetOpen(bool bOpen);
    FReply Click(FString Command);
    FText Stats() const;
    FText SkyState(bool bWeather) const;
    FText Notice() const { return FText::FromString(Message); }
    FSlateColor ButtonTint(FString Command) const;

    struct FPose
    {
        FVector Center;
        float Pitch;
        float Yaw;
        bool bFly;
    };
    TOptional<FPose> Previous;
    TStrongObjectPtr<UInputComponent> Pilot;
    float Speed = 12;
    float OldSpeed = 0;
    float OldAcceleration = 0;
    float OldBrake = 0;
    double LandingDeadline = 0;
    int32 LandingTicks = 0;
    const TCHAR* LandingState = TEXT("idle");
    void StartFlight();
    void EndFlight();
    void Fly();
    bool Land(bool bTravel);
    void Travel(const FPose& Dest);
    bool bExtendedMap = false;
    bool bRegionalMap = false;

    TWeakObjectPtr<ULevelSequencePlayer> Day;
    TWeakObjectPtr<ULevelSequencePlayer> Weather;
    struct FSkySnapshot
    {
        FFrameTime Frame;
        bool bPlaying;
        bool bPaused;
        bool bReversed;
    };
    TMap<TWeakObjectPtr<ULevelSequencePlayer>, FSkySnapshot> OriginalSky;
    void SnapshotSky(ULevelSequencePlayer* Player);
    void RestoreSky();
    FString DayPreset;
    FString WeatherPreset;
    bool bTrees = true;
    bool bHasTrees = false;
    bool bTreesDirty = false;
    TSet<TWeakObjectPtr<UPrimitiveComponent>> Filtered;
    TOptional<bool> OldShadows;
    void FindSky();
    void SetTrees(bool bVisible);
    void LevelAdded(ULevel* Level, UWorld* World);
    void ResetLayers();
    void Report(const FString& Action) const;
};
