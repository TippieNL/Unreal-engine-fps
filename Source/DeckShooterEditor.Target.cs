using UnrealBuildTool;

public class DeckShooterEditorTarget : TargetRules
{
	public DeckShooterEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("DeckShooter");
	}
}
