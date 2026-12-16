using UnrealBuildTool;

public class DeckShooterTarget : TargetRules
{
	public DeckShooterTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("DeckShooter");
	}
}
