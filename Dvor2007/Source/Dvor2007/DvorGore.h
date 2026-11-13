#pragma once
#include "CoreMinimal.h"

class UWorld;
class UDecalComponent;
class UMeshComponent;
class ADvorPedestrian;

/**
 * Stage 35 "мясо навсегда": persistent corpses and blood with budgets that never remove anything in sight.
 *  - corpses: a settled ragdoll freezes (ADvorPedestrian::FreezeCorpse) and is kept; above dvor.gore.maxcorpses only bodies
 *    that were not rendered recently and lie far from the camera are removed (oldest first);
 *  - floor / wall splats: no lifespan, no fade; a 40 cm spatial hash merges overlaps (a splat fully covered by a new bigger one is
 *    dropped under it, a small splat into an already full cell is skipped), and above dvor.gore.maxdecals only far or
 *    behind-the-camera marks are removed;
 *  - blood on meshes (fur, weapon, hands): a translucent overlay material (M_DvorBloodOverlay) with six blood spheres in
 *    pre-skinned local space, so a stain stays exactly where the hit landed while the mesh animates or lies as a corpse.
 */
struct DVOR2007_API FDvorGore
{
	static void RegisterCorpse(ADvorPedestrian* P);
	/** Spatial merge for a new stationary splat at P (Size = decal width, cm). False = skip it (the spot is already soaked).
	 *  bMayCover: the new splat may replace smaller splats it fully covers (not for a pool that starts small and grows). */
	static bool AdmitDecal(UWorld* W, const FVector& P, float Size, bool bMayCover);
	static void RegisterDecal(UWorld* W, UDecalComponent* D, const FVector& P, float Size);
	/** Blood stain on a mesh at a world point (radius in cm). Amount raises the overlay "Blood" coverage (0..1). */
	static void AddBlood(UMeshComponent* C, const FVector& WorldPos, float RadiusCm, float Amount = 0.f, float MaxRadiusCm = 34.f);
	static float GetBloodAmount(const UMeshComponent* C);
	static int32 GetBloodSpots(const UMeshComponent* C);
	static FString Stats(UWorld* W);
	/** Stage 35: under the craft beer new splats are pink. */
	static void SetKawaii(bool bOn);
	static bool IsKawaii();
	static int32 NumCorpses();
	static int32 NumFrozen();
	static int32 NumDecals();
	static int32 NumMerged();
	static int32 NumCulledDecals();
	static int32 NumCulledCorpses();
	static int32 NumBloodMeshes();
	/** Stage 36: severed parts and meat lumps (ADvorGib). Budget dvor.gore.maxgibs: only parts that rest out of sight and far
	 *  away are removed, small lumps first. */
	static void RegisterGib(class ADvorGib* G);
	static int32 NumGibs();
	static int32 NumGibsResting();
	static int32 MaxGibs();
	/** The stains of one mesh continue on another that shares its local space (a severed part of the same body). */
	static void CopyBlood(const UMeshComponent* From, UMeshComponent* To);
	/** Stage 36 "скользкая кровь": true when Feet (a point on the floor) lies in a big blood mark - a pool or a heavy splat.
	 *  Runners slip there, the hero's slide carries further. */
	static bool IsSlippery(UWorld* W, const FVector& Feet, float MinSize = 50.f);
};
