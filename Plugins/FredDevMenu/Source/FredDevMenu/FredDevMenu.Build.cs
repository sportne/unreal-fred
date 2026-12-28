using UnrealBuildTool;

public class FredDevMenu : ModuleRules
{
    public FredDevMenu(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] {
            "Core", "CoreUObject", "Engine", "InputCore", "Slate", "SlateCore",
            "LevelSequence", "MovieScene", "PhysicsCore"
        });
    }
}
