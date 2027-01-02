#include "FredDevSession.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/IConsoleManager.h"
#include "Modules/ModuleManager.h"
#include "Widgets/SViewport.h"

class FFredDevMenuModule final : public IModuleInterface
{
    IConsoleObject* Command = nullptr;
    TMap<UWorld*, TSharedPtr<FFredDevSession>> Sessions;

    virtual void StartupModule() override
    {
        FWorldDelegates::OnWorldPostActorTick.AddRaw(this, &FFredDevMenuModule::Update);
        FWorldDelegates::OnWorldCleanup.AddRaw(this, &FFredDevMenuModule::Cleanup);
        Command = IConsoleManager::Get().RegisterConsoleCommand(TEXT("Fred.Dev"),
            TEXT("Fredericksburg | open close status fly speed <m/s> walk market caroline alley william bridge sophia back dawn noon dusk night dayplay clear clouds overcast weatherplay trees shadows reset | Regional only: rain storm sunken franklin shaw (fly)"),
            FConsoleCommandWithWorldAndArgsDelegate::CreateRaw(this, &FFredDevMenuModule::Execute));
    }

    virtual void ShutdownModule() override
    {
        IConsoleManager::Get().UnregisterConsoleObject(Command);
        FWorldDelegates::OnWorldPostActorTick.RemoveAll(this);
        FWorldDelegates::OnWorldCleanup.RemoveAll(this);
        for (const auto& Pair : Sessions) { Pair.Value->Detach(); }
        Sessions.Empty();
    }

    void Update(UWorld* World, ELevelTick, float)
    {
        if (!World->IsGameWorld() || World->GetNetMode() != NM_Standalone ||
            !FSlateApplication::IsInitialized()) { return; }

        APlayerController* PC = World->GetFirstPlayerController();
        if (!World->GetGameViewport() || !IsValid(PC) || !PC->IsLocalController() || !IsValid(PC->GetCharacter()))
        {
            Cleanup(World, false, false);
            return;
        }

        TSharedPtr<FFredDevSession>& State = Sessions.FindOrAdd(World);
        if (!State || !State->Owns(PC))
        {
            if (State) { State->Detach(); }
            State = MakeShared<FFredDevSession>(PC);
            FSlateApplication::Get().RegisterInputPreProcessor(State, 0);
        }
        State->Update();
    }

    void Execute(const TArray<FString>& Args, UWorld* World)
    {
        if (const auto* State = Sessions.Find(World))
        {
            (*State)->Run(Args.Num() ? FString::Join(Args, TEXT(" ")).ToLower() : TEXT("toggle"));
        }
    }

    void Cleanup(UWorld* World, bool, bool)
    {
        if (auto State = Sessions.FindRef(World))
        {
            State->Detach();
            Sessions.Remove(World);
        }
    }
};

IMPLEMENT_MODULE(FFredDevMenuModule, FredDevMenu)

bool FFredDevSession::HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& Event)
{
    if (Event.GetKey() != EKeys::F10 && !(Panel && Event.GetKey() == EKeys::Escape)) { return false; }
    if (!PC.IsValid() || !Pawn.IsValid()) { return false; }
    UGameViewportClient* Game = Viewport.Get();
    auto View = Game ? Game->GetGameViewportWidget() : nullptr;
    const bool bPanelFocus = Panel && (Panel->HasKeyboardFocus() || Panel->HasFocusedDescendants());
    if (!bPanelFocus && (!View || (!View->HasKeyboardFocus() && !View->HasFocusedDescendants()))) { return false; }
    if (!Event.IsRepeat()) { Run(TEXT("toggle")); }
    return true;
}

void FFredDevSession::SetOpen(bool bOpen)
{
    UGameViewportClient* Game = Viewport.Get();
    if (Panel.IsValid() == bOpen || !Game) { return; }
    const bool bCanFocus = FSlateApplication::IsInitialized() && PC.IsValid() && PC->GetWorld() &&
        PC->GetWorld()->GetGameViewport() == Game;
    if (bCanFocus) { PC->FlushPressedKeys(); }
    if (bOpen)
    {
        if (!bCanFocus) { return; }
        FindSky();
        bOldIgnore = Game->IgnoreInput();
        OldLock = Game->GetMouseLockMode();
        OldCapture = Game->GetMouseCaptureMode();
        bOldCursor = PC->bShowMouseCursor;
        Panel = BuildPanel();
        Game->AddViewportWidgetContent(Panel.ToSharedRef(), 500);
        PC->SetShowMouseCursor(true);
        PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Panel).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
        Frames = 0;
        FrameStart = FPlatformTime::Seconds();
    }
    else
    {
        Game->RemoveViewportWidgetContent(Panel.ToSharedRef());
        Panel.Reset();
        if (bCanFocus)
        {
            PC->SetShowMouseCursor(bOldCursor);
            PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
        }
        Game->SetIgnoreInput(bOldIgnore);
        Game->SetMouseLockMode(OldLock);
        Game->SetMouseCaptureMode(OldCapture);
    }
}

void FFredDevSession::Detach()
{
    FWorldDelegates::LevelAddedToWorld.RemoveAll(this);
    if (FSlateApplication::IsInitialized()) { FSlateApplication::Get().UnregisterInputPreProcessor(AsShared()); }
    SetOpen(false);
    EndFlight();
    ResetLayers();
    RestoreSky();
    Panel.Reset();
}
