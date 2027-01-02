#include "FredDevSession.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
    const FLinearColor Ink(0.011f, 0.022f, 0.036f, .97f);
    const FLinearColor Mint(.27f, .89f, .74f);
    const FLinearColor Paper(.89f, .94f, .98f);
    const FLinearColor Muted(.50f, .65f, .72f);

    // Keep clicks outside the card in Slate and retain a keyboard target for F10.
    class SFredModal final : public SBorder
    {
    public:
        virtual bool SupportsKeyboardFocus() const override { return true; }
        virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override
        {
            return FReply::Handled().SetUserFocus(AsShared());
        }
    };
}

FReply FFredDevSession::Click(FString Command)
{
    Run(Command);
    return FReply::Handled();
}

FText FFredDevSession::Stats() const
{
    return FText::FromString(FrameMs > 0
        ? FString::Printf(TEXT("%.0f FPS    /    %.1f ms"), 1000. / FrameMs, FrameMs)
        : FString(TEXT("Sampling frame time...")));
}

FText FFredDevSession::SkyState(bool bWeather) const
{
    auto* Player = bWeather ? Weather.Get() : Day.Get();
    if (!Player) { return FText::FromString(TEXT("Unavailable")); }
    const double T = Player->GetCurrentTime().AsSeconds();
    if (bWeather)
    {
        return FText::FromString(FString::Printf(TEXT("%s  %03d / 180 s"),
            Player->IsPlaying() ? TEXT("Auto") : TEXT("Held"), int(T)));
    }
    const int32 Minutes = (600 + FMath::FloorToInt(T * 3.)) % 1440;
    return FText::FromString(FString::Printf(TEXT("%s  %02d:%02d"),
        Player->IsPlaying() ? TEXT("Auto") : TEXT("Held"), Minutes / 60, Minutes % 60));
}

FSlateColor FFredDevSession::ButtonTint(FString Command) const
{
    auto* Game = PC.IsValid() && PC->GetWorld() ? PC->GetWorld()->GetGameViewport() : nullptr;
    const bool Active = Command == DayPreset || Command == WeatherPreset ||
        (Command == TEXT("dayplay") && Day.IsValid() && Day->IsPlaying()) ||
        (Command == TEXT("weatherplay") && Weather.IsValid() && Weather->IsPlaying()) ||
        (Command == TEXT("walk") && !Pilot.IsValid()) ||
        (Command == TEXT("fly") && Pilot.IsValid()) ||
        (Command == TEXT("trees") && bTrees && bHasTrees) ||
        (Command == TEXT("shadows") && Game && Game->EngineShowFlags.DynamicShadows);
    return FSlateColor(Active ? FLinearColor(.024f, .235f, .193f) : FLinearColor(.053f, .098f, .14f));
}

TSharedRef<SWidget> FFredDevSession::BuildPanel()
{
    static const FSlateRoundedBoxBrush Card(Ink, 14.f);
    static const FButtonStyle Style = FButtonStyle()
        .SetNormal(FSlateRoundedBoxBrush(FLinearColor(.72f, .72f, .72f), 6.f))
        .SetHovered(FSlateRoundedBoxBrush(FLinearColor::White, 6.f, Mint, 1.2f))
        .SetPressed(FSlateRoundedBoxBrush(FLinearColor(.45f, .45f, .45f), 6.f))
        .SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(0, 1, 0, 0));
    const auto Bold = FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), 10);
    const auto Regular = FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 10);
    auto Body = SNew(SVerticalBox);
    auto Label = [](const TCHAR* Title, float Size, FLinearColor Color)
    {
        return SNew(STextBlock).Text(FText::FromString(Title)).ColorAndOpacity(Color)
            .Font(FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), Size));
    };
    auto Button = [&](const TCHAR* Title, const TCHAR* Key, bool bEnabled = true)
    {
        return SNew(SBox).HeightOverride(32)
        [
            SNew(SButton).ButtonStyle(&Style).HAlign(HAlign_Center).VAlign(VAlign_Center)
            .ContentPadding(FMargin(2, 0)).IsEnabled(bEnabled)
            .ButtonColorAndOpacity(this, &FFredDevSession::ButtonTint, FString(Key))
            .OnClicked(this, &FFredDevSession::Click, FString(Key))
            [ SNew(STextBlock).Font(Bold).ColorAndOpacity(Paper).Text(FText::FromString(Title)) ]
        ];
    };
    auto Row = [&](float Top = 0)
    {
        auto Line = SNew(SHorizontalBox);
        Body->AddSlot().AutoHeight().Padding(0, Top, 0, 5)[Line];
        return Line;
    };
    auto Add = [](TSharedRef<SHorizontalBox> Line, TSharedRef<SWidget> Child, float Share = 1)
    {
        Line->AddSlot().FillWidth(Share).VAlign(VAlign_Center).Padding(2, 0)[Child];
    };
    auto Heading = [&](const TCHAR* Name, TAttribute<FText> Value)
    {
        auto Line = Row(10);
        Add(Line, Label(Name, 10, Mint));
        Line->AddSlot().AutoWidth().Padding(2, 0)
            [SNew(STextBlock).Font(Regular).ColorAndOpacity(Muted).Text(Value)];
    };

    auto Line = Row();
    Add(Line, Label(TEXT("Fredericksburg"), 17, Paper));
    Add(Line, Button(TEXT("Close   F10"), TEXT("close")), .45f);
    Line = Row();
    Add(Line, Label(TEXT("DEVELOPER"), 10, Mint));
    Line->AddSlot().AutoWidth()[ SNew(STextBlock).Font(Bold).ColorAndOpacity(Paper).Text(this, &FFredDevSession::Stats) ];

    Heading(TEXT("TRAVEL"), FText::FromString(TEXT("Street level")));
    Line = Row();
    Add(Line, Button(TEXT("Market Square"), TEXT("market")));
    Add(Line, Button(TEXT("Caroline St"), TEXT("caroline")));
    Line = Row();
    Add(Line, Button(TEXT("Market Alley"), TEXT("alley")));
    Add(Line, Button(TEXT("William St"), TEXT("william")));
    Line = Row();
    Add(Line, Button(TEXT("Chatham Bridge"), TEXT("bridge"), bExtendedMap));
    Add(Line, Button(TEXT("Sophia St"), TEXT("sophia"), bExtendedMap));
    if (bRegionalMap)
    {
        Line = Row();
        Add(Line, Button(TEXT("Sunken Rd"), TEXT("sunken")));
        Add(Line, Button(TEXT("Franklin St"), TEXT("franklin")));
        Add(Line, Button(TEXT("Shaw Ct (fly)"), TEXT("shaw")), 1.15f);
    }

    Line = Row(9);
    Add(Line, Label(TEXT("MOVEMENT"), 10, Mint));
    Line->AddSlot().AutoWidth()[ SNew(STextBlock).Font(Regular).ColorAndOpacity(Muted)
        .Text_Lambda([Weak = AsWeak()]()
        {
            const auto Self = Weak.Pin();
            return Self ? FText::FromString(FString::Printf(TEXT("Fly speed   %g m/s"), Self->Speed)) : FText();
        }) ];
    Line = Row();
    Add(Line, Button(TEXT("Walk"), TEXT("walk")));
    Add(Line, Button(TEXT("Fly"), TEXT("fly")));
    Add(Line, Button(TEXT("Half"), TEXT("speed -")), .76f);
    Add(Line, Button(TEXT("2x"), TEXT("speed +")), .76f);
    Line = Row();
    Add(Line, Button(TEXT("Back"), TEXT("back")), .46f);
    Add(Line, Label(TEXT("WASD    /    Q down    E up"), 10, Muted));

    Heading(TEXT("TIME OF DAY"), TAttribute<FText>::CreateSP(this, &FFredDevSession::SkyState, false));
    Line = Row();
    Add(Line, Button(TEXT("Dawn"), TEXT("dawn"), Day.IsValid()));
    Add(Line, Button(TEXT("Noon"), TEXT("noon"), Day.IsValid()));
    Add(Line, Button(TEXT("Dusk"), TEXT("dusk"), Day.IsValid()));
    Add(Line, Button(TEXT("Night"), TEXT("night"), Day.IsValid()));
    Add(Line, Button(TEXT("Auto"), TEXT("dayplay"), Day.IsValid()));

    Heading(TEXT("WEATHER"), TAttribute<FText>::CreateSP(this, &FFredDevSession::SkyState, true));
    Line = Row();
    Add(Line, Button(TEXT("Clear"), TEXT("clear"), Weather.IsValid()));
    Add(Line, Button(TEXT("Clouds"), TEXT("clouds"), Weather.IsValid()));
    Add(Line, Button(TEXT("Overcast"), TEXT("overcast"), Weather.IsValid()), 1.25f);
    if (bRegionalMap) { Add(Line, Button(TEXT("Rain"), TEXT("rain"), Weather.IsValid())); }
    Add(Line, Button(TEXT("Auto"), TEXT("weatherplay"), Weather.IsValid()));
    if (bRegionalMap)
    {
        Line = Row();
        Add(Line, Button(TEXT("Thunderstorm"), TEXT("storm"), Weather.IsValid()));
        Add(Line, Label(TEXT("Lightning and thunder"), 10, Muted), 1.45f);
    }

    Heading(TEXT("VISIBILITY"), FText::FromString(TEXT("Green = visible")));
    Line = Row();
    Add(Line, Button(TEXT("Trees"), TEXT("trees"), bHasTrees));
    Add(Line, Button(TEXT("Shadows"), TEXT("shadows")));
    Add(Line, Button(TEXT("Reset sky + view"), TEXT("reset")), 1.65f);
    Line = Row(6);
    Add(Line, SNew(STextBlock).Font(Regular).ColorAndOpacity(Muted).Text(this, &FFredDevSession::Notice));

    return SNew(SFredModal).Padding(18).BorderImage(FCoreStyle::Get().GetBrush("NoBrush"))
    [
        SNew(SScaleBox).HAlign(HAlign_Left).VAlign(VAlign_Center)
        .Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
        [
            SNew(SDPIScaler).DPIScale(1.28f)
            [
                SNew(SBox).WidthOverride(352)
                [
                    SNew(SBorder).BorderImage(&Card).Padding(FMargin(16, 17, 16, 12))[Body]
                ]
            ]
        ]
    ];
}
