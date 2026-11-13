using UnrealBuildTool;
public class Dvor2007Target : TargetRules
{
	public Dvor2007Target(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Dvor2007");
	}
}