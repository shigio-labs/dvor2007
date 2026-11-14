using UnrealBuildTool;
public class Dvor2007 : ModuleRules
{
	public Dvor2007(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "RenderCore", "RHI", "Json", "AnimationCore", "AnimGraphRuntime", "NavigationSystem", "MeshDescription", "StaticMeshDescription", "PhysicsCore", "ProceduralMeshComponent" });
	}
}
