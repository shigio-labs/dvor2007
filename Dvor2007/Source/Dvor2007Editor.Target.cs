using UnrealBuildTool;
public class Dvor2007EditorTarget : TargetRules
{
	public Dvor2007EditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("Dvor2007");
	}
}