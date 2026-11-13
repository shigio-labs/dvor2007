#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorBloodFX.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UDecalComponent;

/**
 * Stage 16 (test blood, placeholder until the final character): a burst of ballistic droplets (instanced spheres, CPU traced)
 * that leave splat decals where they land, plus a pool that grows under the victim. Own textures T_Blood_Splat0..3.
 */
UCLASS()
class DVOR2007_API ADvorBloodFX : public AActor
{
	GENERATED_BODY()
public:
	ADvorBloodFX();
	virtual void Tick(float DeltaSeconds) override;
	/** Start a burst at the actor location; Vel = velocity given to the victim (droplets inherit part of it). PoolFollow: pool is placed under it later. */
	void Burst(const FVector& Vel, USceneComponent* PoolFollow, int32 NumDrops = 36, AActor* IgnoreVictim = nullptr);
	/** Stage 36: a thin jet (bleeding stump, a shot into a severed part): a few drops along Vel, no pool, the actor goes away
	 *  as soon as the drops have landed. */
	void Spurt(const FVector& Vel, int32 NumDrops, AActor* IgnoreVictim = nullptr);
	/** One splat decal on whatever is under/at Hit (attached to movable components). Stage 35: no lifespan, no fade;
	 *  stationary splats go through FDvorGore (merge + budget that never removes a mark in sight). Returns null when the spot is
	 *  already soaked. bMayCover = false for a pool that starts small and grows (it must not swallow the splats under it). */
	static UDecalComponent* SplatAt(UObject* WorldCtx, const FHitResult& Hit, float Size, bool bFresh = true, bool bMayCover = true);
	static int32 GetDecalCount() { return DecalCount; }
	static void ResetCounters() { DecalCount = 0; BurstCount = 0; }
	static int32 GetBurstCount() { return BurstCount; }

	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Drops;

protected:
	struct FDrop { FVector P, V; float R; bool bAlive; };
	TArray<FDrop> D;
	TWeakObjectPtr<USceneComponent> Follow;
	TWeakObjectPtr<AActor> Victim;
	TWeakObjectPtr<UDecalComponent> Pool;
	float T = 0.f;
	bool bLight = false;
	int32 GroundSplats = 0;
	FRandomStream Rng;
	static int32 DecalCount;
	static int32 BurstCount;
};
