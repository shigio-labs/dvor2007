#pragma once
#include "CoreMinimal.h"

class UWorld;
class UStaticMeshComponent;

/**
 * Stage 43 (2026-11-16): the downloaded models in the game, as a switch.
 *   dvor.models 1 - (default) the models stand in the game: the things that can be swapped where they stand (cars,
 *                   benches, furniture) are swapped, new props are put where the table says, and the props that game code
 *                   builds from basic shapes (the outbreak's floodlights, crates, wrecks) take their meshes from the table;
 *   dvor.models 0 - the game as it was before the stage.
 * No level asset is changed. Everything comes from one table, Config/DvorModels.json, written by
 * tools/scripts/mdl_layout.py from the sizes of the imported meshes:
 *   "place"  - a mesh put at a place (optionally dropped onto the floor under it). With "when" it waits for a state of the
 *              game (SetFlag): the cordon's concrete blocks must not stand in the peaceful yard of the opening;
 *   "hide"   - boxes: the level's own things whose middle lies inside are hidden (and lose collision) while the switch is on;
 *   "remesh" - level actors found by their label or by the name of their mesh get another mesh, scaled to sit where the old
 *              one sat. The actor itself stays, with its tags, so whatever the game does with it still works;
 *   "alias"  - key -> mesh for props that game code spawns itself (Alias()).
 * Switching to 0 destroys what was placed and gives the level's things their meshes, materials and places back; props
 * built through Alias() change with the next build of their scene.
 * Labels exist only when the game runs on the editor's executable (the way the author plays it); entries that match by
 * mesh name work everywhere.
 */
struct FDvorModels
{
	/** Called by ADvorWorldSetup. */
	static void Tick(UWorld* World);
	/** A state of the game that entries with "when" wait for: "outbreak" while the yard outbreak set stands. */
	static void SetFlag(FName Flag, bool bOn);
	/** The mesh for a prop that game code builds itself: the table's while the switch is on, otherwise Default. */
	static FString Alias(const TCHAR* Key, const TCHAR* Default);
	static bool HasAlias(const TCHAR* Key);
	/** How such a prop is turned and scaled ("alias_yaw", "alias_scale" of the table). */
	static float AliasYaw(const TCHAR* Key, float Default);
	static float AliasScale(const TCHAR* Key, float Default);
	/** The name of the mesh the level gave this component: a swapped one still answers with its old name (code that finds a car by its model). */
	static FString NameOf(const UStaticMeshComponent* C);
	/** Automation: the value of dvor.models that is applied (-1 = nothing yet) and what it did. */
	static int32 Applied;
	static int32 Placed;
	static int32 Hidden;
	static int32 Remeshed;
	static int32 Missing;
};
