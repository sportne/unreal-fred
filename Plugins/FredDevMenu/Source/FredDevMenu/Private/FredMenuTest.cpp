#include "Misc/AutomationTest.h"

#if WITH_EDITOR && WITH_DEV_AUTOMATION_TESTS
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SViewport.h"
#include "Widgets/Text/STextBlock.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FFredMenuKeyboardTest, "Fredericksburg.DevMenu.Keyboard",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

class FFredKeyboardSequence final : public IAutomationLatentCommand
{
    FAutomationTestBase& Test;
    enum { Start, Open, Close, Reopen, FindFly, Escape, Resume, FindWalk, Finish, Verify } Step = Start;
    EMouseCaptureMode Capture{};
    EMouseLockMode Lock{};
    int32 Tabs = 0;

    static void Press(FSlateApplication& Slate, FKey Key)
    {
        FKeyEvent Event(Key, FModifierKeysState(), Slate.GetUserIndexForKeyboard(), false, 0, 0);
        Slate.ProcessKeyDownEvent(Event);
        Slate.ProcessKeyUpEvent(Event);
    }

    static FString FocusLabel(const TSharedPtr<SWidget>& Focus)
    {
        if (Focus && Focus->GetTypeAsString() == TEXT("SButton"))
        {
            auto Child = StaticCastSharedPtr<SButton>(Focus)->GetContent();
            if (Child->GetTypeAsString() == TEXT("STextBlock"))
            {
                return StaticCastSharedRef<STextBlock>(Child)->GetText().ToString();
            }
        }
        return {};
    }

public:
    explicit FFredKeyboardSequence(FAutomationTestBase& InTest) : Test(InTest) {}

    virtual bool Update() override
    {
        auto* Game = GEngine ? GEngine->GameViewport.Get() : nullptr;
        auto* World = Game ? Game->GetWorld() : nullptr;
        auto* PC = World && World->GetNetMode() == NM_Standalone ? World->GetFirstPlayerController() : nullptr;
        auto* Pawn = PC ? PC->GetCharacter() : nullptr;
        auto View = Game ? Game->GetGameViewportWidget() : nullptr;
        if (GetCurrentRunTime() > 30. || Tabs > 32)
        {
            Test.AddError(FString::Printf(TEXT("Timed out at keyboard step %d after %d tabs"), int(Step), Tabs));
            return true;
        }
        if (!Pawn || !View || !FSlateApplication::IsInitialized()) { return false; }
        auto& Slate = FSlateApplication::Get();
        auto* Move = Pawn->GetCharacterMovement();
        if (Step == Start)
        {
            if (!Move->IsWalking() || GetCurrentRunTime() < 0.5) { return false; }
            Capture = Game->GetMouseCaptureMode();
            Lock = Game->GetMouseLockMode();
            Slate.SetKeyboardFocus(View); // Offscreen runs lack an initial viewport click.
            Step = Open;
            return false;
        }

        // Give the viewport a tick to apply each controller input-mode change.
        const bool bGameplay = View->HasKeyboardFocus() && !PC->bShowMouseCursor && !Game->IgnoreInput()
            && Capture == Game->GetMouseCaptureMode() && Lock == Game->GetMouseLockMode();
        const bool bMenu = View->HasFocusedDescendants() && PC->bShowMouseCursor && Game->IgnoreInput()
            && Game->GetMouseCaptureMode() == EMouseCaptureMode::NoCapture;
        Test.TestTrue(TEXT("Character collision remains enabled"), Pawn->GetActorEnableCollision());
        switch (Step)
        {
        case Open: case Reopen: case Resume:
            if (!Test.TestTrue(TEXT("Viewport has gameplay focus and original mouse settings"), bGameplay)) { return true; }
            if (Step == Resume) { Test.TestTrue(TEXT("Flight survives Esc"), Move->IsFlying()); }
            Step = Step == Open ? Close : Step == Reopen ? FindFly : FindWalk;
            Press(Slate, EKeys::F10);
            break;
        case Close:
            if (!Test.TestTrue(TEXT("F10 opens the menu"), bMenu)) { return true; }
            Press(Slate, EKeys::F10);
            Step = Reopen;
            break;
        case FindFly: case FindWalk:
            if (!Test.TestTrue(TEXT("Menu retains UI focus"), bMenu)) { return true; }
            if (FocusLabel(Slate.GetKeyboardFocusedWidget()) != (Step == FindFly ? TEXT("Fly") : TEXT("Walk")))
            {
                ++Tabs;
                Press(Slate, EKeys::Tab);
                return false;
            }
            Tabs = 0;
            Press(Slate, EKeys::Enter);
            Step = Step == FindFly ? Escape : Finish;
            break;
        case Escape: case Finish:
            Test.TestTrue(TEXT("Enter changed movement mode"), Step == Escape ? Move->IsFlying() : Move->IsWalking());
            Press(Slate, EKeys::Escape);
            Step = Step == Escape ? Resume : Verify;
            break;
        case Verify:
            Test.TestTrue(TEXT("Esc restores walking and gameplay input"), bGameplay && Move->IsWalking());
            return true;
        default: break;
        }
        return false;
    }
};

bool FFredMenuKeyboardTest::RunTest(const FString&)
{
    AddCommand(new FFredKeyboardSequence(*this));
    return true;
}
#endif
