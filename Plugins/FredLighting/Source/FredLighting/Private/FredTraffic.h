#pragma once

class UWorld;
class ULevel;

namespace FredTraffic
{
    void Startup();
    void Shutdown();
    void Begin(UWorld* World);
    void Added(UWorld* World, ULevel* Level);
    void Removed(UWorld* World, ULevel* Level);
    void Update(UWorld* World);
    void Cleanup(UWorld* World);

    // One complete cycle, in half-seconds. World time is independent of
    // the changing sunlight and continues through streaming transitions.
    enum EAspect { Red, Amber, Green, Walk, Hand, Segment };
    struct FPhase
    {
        EAspect Light;
        bool Walking;
        bool Waiting;
        int Remaining;
    };

    constexpr FPhase Phase(int Tick, int Axis, int Offset)
    {
        const int T = (Tick + 2 * Offset + Axis * 64) % 128;
        // 26 s green, 4 s amber, 2 s all-red. Walk for 8 s, then show
        // 17 s flashing clearance. The hand steadies before amber.
        const bool Clearance = T >= 16 && T < 50;
        return {T < 52 ? Green : T < 60 ? Amber : Red, T < 16,
                T >= 50 || (Clearance && T % 2 == 0), Clearance ? 25 - T / 2 : 0};
    }

    constexpr bool SegmentLit(int Seconds, int Index)
    {
        // ABCDEFG, least significant is the top bar. Suppress leading zeroes.
        constexpr int Masks[] = {63, 6, 91, 79, 102, 109, 125, 7, 127, 111};
        const int Value = Index < 7 ? Seconds % 10 : Seconds / 10;
        return Seconds > 0 && (Index < 7 || Value > 0) && (Masks[Value] & (1 << (Index % 7)));
    }
}
