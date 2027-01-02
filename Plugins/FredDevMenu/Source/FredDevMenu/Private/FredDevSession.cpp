#include "FredDevSession.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"

DEFINE_LOG_CATEGORY_STATIC(LogFredDev, Log, All);

static void RegionalRain(UWorld* World, const TCHAR* Command)
{
    if (World && !World->bIsTearingDown && !World->IsBeingCleanedUp())
    {
        IConsoleManager::Get().ProcessUserConsoleInput(Command, *GLog, World);
    }
}

FFredDevSession::FFredDevSession(APlayerController* Owner)
    : PC(Owner), Pawn(Owner->GetCharacter()), Viewport(Owner->GetWorld()->GetGameViewport())
{
    const FString Map = UWorld::RemovePIEPrefix(Owner->GetWorld()->GetMapName());
    bRegionalMap = Map == TEXT("L_RegionalStream");
    bExtendedMap = bRegionalMap || Map == TEXT("L_Fredericksburg") || Map == TEXT("L_Downtown");
    FindSky();
    FWorldDelegates::LevelAddedToWorld.AddRaw(this, &FFredDevSession::LevelAdded);
    Report(TEXT("ready"));
}

void FFredDevSession::FindSky()
{
    UWorld* World = PC->GetWorld();
    for (TActorIterator<ALevelSequenceActor> It(World); It; ++It)
    {
        const ULevelSequence* Seq = It->GetSequence();
        if (!Seq || !Seq->GetName().StartsWith(TEXT("LS_MS_"))) { continue; }
        if (Seq->GetName().EndsWith(TEXT("Day"))) { Day = It->GetSequencePlayer(); }
        if (Seq->GetName().EndsWith(TEXT("Weather"))) { Weather = It->GetSequencePlayer(); }
    }
    if (!bHasTrees)
    {
        for (TActorIterator<AActor> It(World); It; ++It)
        {
            if (It->ActorHasTag(TEXT("R5Forest"))) { bHasTrees = true; break; }
        }
    }
}

void FFredDevSession::SnapshotSky(ULevelSequencePlayer* Player)
{
    if (!OriginalSky.Contains(Player))
    {
        OriginalSky.Add(Player, FSkySnapshot{Player->GetCurrentTime().Time, Player->IsPlaying(),
                                             Player->IsPaused(), Player->IsReversed()});
    }
}

void FFredDevSession::RestoreSky()
{
    if (bRegionalMap && PC.IsValid() && OriginalSky.Contains(Weather.Get()))
    {
        RegionalRain(PC->GetWorld(), TEXT("Fred.Rain dry"));
    }
    // A replacement pawn can inherit these same players. Never evaluate Sequencer during teardown.
    for (const auto& Pair : OriginalSky)
    {
        auto* Player = Pair.Key.Get();
        UWorld* World = Player ? Player->GetWorld() : nullptr;
        if (!World || World->bIsTearingDown || World->IsBeingCleanedUp()) { continue; }
        const auto& Saved = Pair.Value;
        Player->SetPlaybackPosition({Saved.Frame, EUpdatePositionMethod::Jump});
        if (Saved.bPlaying)
        {
            if (Saved.bReversed) { Player->PlayReverse(); }
            else { Player->Play(); }
        }
        else if (Saved.bPaused) { Player->Pause(); }
        else { Player->StopAtCurrentTime(); }
    }
    OriginalSky.Reset();
}

void FFredDevSession::LevelAdded(ULevel*, UWorld* World)
{
    if (!bTrees && PC.IsValid() && PC->GetWorld() == World) { bTreesDirty = true; }
}

void FFredDevSession::SetTrees(bool bVisible)
{
    auto& Hidden = PC->HiddenPrimitiveComponents;
    bTrees = bVisible;
    bTreesDirty = false;
    if (bVisible)
    {
        Hidden.RemoveAll([this](const auto& Weak) { return Filtered.Contains(Weak); });
        Filtered.Reset();
        return;
    }

    // Weak, viewer-only masks. Never retain a streamed cell or disable trunk collision.
    for (TActorIterator<AActor> It(PC->GetWorld()); It; ++It)
    {
        if (!It->ActorHasTag(TEXT("R5Forest"))) { continue; }
        TInlineComponentArray<UPrimitiveComponent*> Components(*It);
        for (auto* Component : Components)
        {
            if (Component->bHiddenInGame || Filtered.Contains(Component) || Hidden.Contains(Component)) { continue; }
            Filtered.Add(Component);
            Hidden.Add(Component);
        }
    }
}

void FFredDevSession::ResetLayers()
{
    if (!bTrees && PC.IsValid()) { SetTrees(true); }
    if (OldShadows.IsSet())
    {
        if (auto* Game = Viewport.Get())
        {
            Game->EngineShowFlags.SetDynamicShadows(OldShadows.GetValue());
        }
        OldShadows.Reset();
    }
}

void FFredDevSession::Update()
{
    if (bTreesDirty) { SetTrees(false); }
    if (LandingDeadline > 0.)
    {
        // The first post-tick may still see the previous streaming source and camera.
        if (++LandingTicks >= 3 && Land(true))
        {
            Message = TEXT("On foot  /  WASD to move");
            Report(TEXT("landed"));
        }
        else if (FPlatformTime::Seconds() >= LandingDeadline)
        {
            LandingDeadline = 0;
            Message = TEXT("No safe floor. Flying. Try Back.");
            Report(TEXT("landing-failed"));
        }
    }
    if (Pilot.IsValid()) { Fly(); }
    if (Panel)
    {
        ++Frames;
        const double Now = FPlatformTime::Seconds();
        if (Now - FrameStart >= .4)
        {
            FrameMs = 1000. * (Now - FrameStart) / Frames;
            FrameStart = Now;
            Frames = 0;
        }
    }
}

void FFredDevSession::Run(const FString& Key)
{
    if (!PC.IsValid() || !Pawn.IsValid()) { return; }
    auto* Game = PC->GetWorld()->GetGameViewport();
    if (!Game) { return; }
    if (Key == TEXT("toggle")) { SetOpen(!Panel); }
    else if (Key == TEXT("open")) { SetOpen(true); }
    else if (Key == TEXT("close")) { SetOpen(false); }
    else if (Key == TEXT("status")) { FindSky(); }
    else if (LandingDeadline > 0. && (Key == TEXT("walk") || Key == TEXT("fly")))
    {
        Message = TEXT("Wait for the landing to finish.");
    }
    else if (Key == TEXT("fly"))
    {
        LandingDeadline = 0;
        LandingState = TEXT("flight");
        StartFlight();
        Message = TEXT("Flying  /  Q down, E up");
    }
    else if (Key == TEXT("walk"))
    {
        Message = Land(false) ? TEXT("On foot  /  WASD to move") : TEXT("No safe floor. Move over level ground.");
    }
    else if (Key.StartsWith(TEXT("speed ")))
    {
        const FString Value = Key.Mid(6);
        const float Next = Value == TEXT("+") ? Speed * 2 : Value == TEXT("-") ? Speed / 2 : FCString::Atof(*Value);
        if (FMath::IsFinite(Next) && Next > 0) { Speed = FMath::Clamp(Next, 1.f, 120.f); }
    }
    else if (Key == TEXT("back"))
    {
        if (Previous.IsSet())
        {
            const FPose Saved = Previous.GetValue();
            Travel(Saved);
        }
        else { Message = TEXT("Choose a destination first."); }
    }
    // MS01, MS02, MS04, MS06 and the regional facade in phase4b/streaming/build.py.
    else if (Key == TEXT("caroline")) { Travel({{-268.33, 916.79, 328.47}, 0, 64.032f, false}); }
    else if (Key == TEXT("alley")) { Travel({{1225.37, 4015.98, 283.75}, 6, 153.59f, false}); }
    else if (Key == TEXT("market")) { Travel({{-5867.44, 5617, 754.81}, 2, 157.703f, false}); }
    else if (Key == TEXT("william")) { Travel({{-8049.84, 4695.74, 811.68}, -4, -26.565f, false}); }
    else if (Key == TEXT("sophia") && bExtendedMap) { Travel({{2825, -17023, 123}, 4, 153.4f, false}); }
    // Near side of the Chatham stop from phase4handoff/ue_c3_walk.py.
    else if (Key == TEXT("bridge") && bExtendedMap) { Travel({{38800, -18500, 280}, 0, 155, false}); }
    // R12A comparison cameras. Start one metre high on the two walkable streets.
    // Shaw is beyond the walking boundary, so keep its captured flight pose.
    else if (bRegionalMap && Key == TEXT("sunken")) { Travel({{-123196, -4234, 1515}, -2.20f, -33.25f, false}); }
    else if (bRegionalMap && Key == TEXT("franklin")) { Travel({{-119949, -21159, 1111}, 16.52f, 146.31f, false}); }
    else if (bRegionalMap && Key == TEXT("shaw")) { Travel({{62229, 13789, 528}, 12.84f, 170.81f, true}); }
    else if (Key == TEXT("trees") && bHasTrees)
    {
        SetTrees(!bTrees);
        Message = bTrees ? TEXT("Regional trees visible") : TEXT("Trees hidden. Trunks still block travel.");
    }
    else if (Key == TEXT("shadows"))
    {
        auto& Flags = Game->EngineShowFlags;
        if (!OldShadows.IsSet()) { OldShadows = bool(Flags.DynamicShadows); }
        Flags.SetDynamicShadows(!Flags.DynamicShadows);
        Message = Flags.DynamicShadows ? TEXT("Dynamic shadows on") : TEXT("Dynamic shadows off");
    }
    else if (Key == TEXT("reset"))
    {
        ResetLayers();
        if (bRegionalMap) { RegionalRain(PC->GetWorld(), TEXT("Fred.Rain dry")); }
        for (auto* Player : { Day.Get(), Weather.Get() })
        {
            if (Player)
            {
                SnapshotSky(Player);
                Player->SetPlaybackPosition({0.f, EUpdatePositionMethod::Jump});
                Player->Play();
            }
        }
        DayPreset.Empty();
        WeatherPreset.Empty();
        Message = TEXT("Sky cycles restarted. Layers restored.");
    }
    else
    {
        // Frame times from tools/unreal/import_sky.py. The light and the
        // material collection must be evaluated together by Sequencer.
        static const TMap<FString, float> Times = {
            {TEXT("dawn"), 408}, {TEXT("noon"), 40}, {TEXT("dusk"), 152}, {TEXT("night"), 280},
            {TEXT("clear"), 130}, {TEXT("clouds"), 10}, {TEXT("overcast"), 56}
        };
        const bool bStorm = bRegionalMap && Key == TEXT("storm");
        const bool bRain = bStorm || (bRegionalMap && Key == TEXT("rain"));
        const bool bWeather = bRain || Key == TEXT("clear") || Key == TEXT("clouds") ||
                              Key == TEXT("overcast") || Key == TEXT("weatherplay");
        auto* Player = bWeather ? Weather.Get() : Day.Get();
        auto& Preset = bWeather ? WeatherPreset : DayPreset;
        if (!Player) { Message = TEXT("Sequence unavailable on this map"); }
        else if (Key == TEXT("dayplay") || Key == TEXT("weatherplay"))
        {
            if (bWeather && bRegionalMap) { RegionalRain(PC->GetWorld(), TEXT("Fred.Rain off")); }
            SnapshotSky(Player);
            Player->Play();
            Preset.Empty();
            Message = TEXT("Cycle running");
        }
        else if (const float* Time = Times.Find(bRain ? FString(TEXT("overcast")) : Key))
        {
            SnapshotSky(Player);
            Player->Pause();
            Player->SetPlaybackPosition({*Time, EUpdatePositionMethod::Jump});
            Preset = Key;
            Message = TEXT("Preset held. Select Auto to resume.");
            if (bWeather && bRegionalMap)
            {
                RegionalRain(PC->GetWorld(), bStorm ? TEXT("Fred.Rain storm") :
                    bRain ? TEXT("Fred.Rain on") : TEXT("Fred.Rain off"));
                if (bStorm) { Message = TEXT("Thunderstorm with occasional lightning and thunder."); }
                else if (bRain) { Message = TEXT("Rain building. Select another sky to let the streets dry."); }
            }
        }
        else { Message = TEXT("Command unavailable"); }
    }
    Report(Key);
}

void FFredDevSession::Report(const FString& Action) const
{
    auto* Game = PC->GetWorld()->GetGameViewport();
    UE_LOG(LogFredDev, Display,
        TEXT("action=%s map=%s menu=%d cursor=%d pose=(%s) view=(%s) mode=%d collision=%d speed=%.1f day=%.2f playing=%d weather=%.2f playing=%d trees=%d hidden=%d shadows=%d ms=%.2f landing=%s"),
        *Action, *PC->GetWorld()->GetMapName(), int(Panel.IsValid()), int(PC->bShowMouseCursor),
        *Pawn->GetActorLocation().ToString(), *Pawn->GetViewRotation().ToString(),
        int(Pawn->GetCharacterMovement()->MovementMode), int(Pawn->GetActorEnableCollision()), Speed,
        Day.IsValid() ? Day->GetCurrentTime().AsSeconds() : -1., int(Day.IsValid() && Day->IsPlaying()),
        Weather.IsValid() ? Weather->GetCurrentTime().AsSeconds() : -1., int(Weather.IsValid() && Weather->IsPlaying()),
        int(bTrees), Filtered.Num(), int(Game && Game->EngineShowFlags.DynamicShadows), FrameMs, LandingState);
}
