#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Components/StaticMeshComponent.h"
#include "DvorDismember.generated.h"

class USkeletalMeshComponent;
class UMeshComponent;
class UMaterialInstanceDynamic;
class ADvorPedestrian;

/** Body segments that can come off. Severing a segment takes the more distal one of the same limb with it. */
namespace EDvorSeg
{
	enum Type : int32 { None = -1, Head = 0, UpperArmL, ForeArmL, UpperArmR, ForeArmR, ThighL, ShinL, ThighR, ShinR, Count };
}

/** A severed part or a lump of meat: a rigid body that leaves a blood trail while it flies, comes to rest and stays forever
 *  (physics and tick off). A bullet, a blow or a kick wakes it up again. */
UCLASS()
class DVOR2007_API ADvorGib : public AActor
{
	GENERATED_BODY()
public:
	ADvorGib();
	virtual void Tick(float Dt) override;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	void Launch(const FVector& Vel, const FVector& SpinDeg, float MassKg, float BleedSeconds);
	/** Bullet / blow / kick: VelChange in cm/s. */
	void Hit(const FVector& At, const FVector& VelChange, bool bBlood = true);
	void Rest();
	bool IsResting() const { return bRest; }
	bool bChunk = false;
	int32 Segment = -1, Bounces = 0, HitsTaken = 0;
	/** Gib-mode mask parameters of its fur material (also applied to its blood overlay). */
	FLinearColor GibP[4] = { FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0) };
private:
	UFUNCTION() void OnBodyHit(UPrimitiveComponent* Comp, AActor* Other, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
	bool bRest = false;
	float Age = 0.f, StillT = 0.f, TrailT = 0.f, BleedLeft = 0.f, SplatCool = 0.f;
};

/** The meat on a stump: rides the parent bone and spurts blood for a few seconds after the cut. */
UCLASS()
class DVOR2007_API UDvorStumpComponent : public UStaticMeshComponent
{
	GENERATED_BODY()
public:
	UDvorStumpComponent();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	/** MeshPoint / MeshDir: the cut in the cap mesh's own space (= the body's reference pose space). */
	void StartBleeding(const FVector& MeshPoint, const FVector& MeshDir, float Seconds);
	int32 Slot = -1, Spurts = 0;
private:
	FVector Point = FVector::ZeroVector, Dir = FVector::ForwardVector;
	float Left = 0.f, Total = 1.f, NextT = 0.f;
	bool bPooled = false;
};

/**
 * Stage 36 dismemberment for the generated 24-bone furries. No authored assets: the first cut of a species reads the
 * skeletal mesh (positions, skin weights) and builds
 *   - the nine severable segments as static meshes in reference-pose space (so a part appears exactly where the skin was),
 *   - meat caps for both sides of every cut (a fan over the cross-section),
 *   - a vertex colour override with the limb membership of every vertex (gate for the cut mask).
 * The body switches to M_FurCut_<species> (masked): pixels beyond the cut plane are discarded, the stump gets its cap, the
 * ragdoll bodies below the cut are terminated, and the part flies off as an ADvorGib.
 */
struct DVOR2007_API FDvorDismember
{
	/** Segment under a world point on the body (BoneHint: the ragdoll bone that was hit, if known). EDvorSeg::None = torso. */
	static int32 SegmentAt(const USkeletalMeshComponent* Body, const FVector& WorldPoint, FName BoneHint = NAME_None);
	static bool CanSever(const ADvorPedestrian* V);
	static bool IsSevered(const ADvorPedestrian* V, int32 Segment);
	/** Cuts Segment off (with the distal one). bExplode (head only): no part, a burst of chunks instead. Returns parts spawned. */
	static int32 Sever(ADvorPedestrian* V, int32 Segment, const FVector& Dir, float Speed, bool bExplode = false);
	/** Loose lumps of meat (bBone: skull / bone splinters). */
	static int32 Chunks(UObject* Ctx, const FVector& At, const FVector& Vel, int32 Count, float SizeCm, bool bBone = false);
	/** Copies the cut parameters of the owner (body or gib) to a material on the same component (blood overlay). */
	static void ApplyCutParams(const UMeshComponent* C, UMaterialInstanceDynamic* Mi);
	static const TCHAR* SegName(int32 Segment);
	/** Test metric: the largest drift (cm) of a severed limb's bones from their stump, over all bodies. Must stay near 0. */
	static float MaxStretch(UWorld* W);
	/** Kind of the blow about to go through ApplyPointDamage (read and cleared by the victim):
	 *  0 blunt, 1 bullet, 2 blade, 3 heavy blunt, 4 never dismembers. */
	static int32 PendingKind;
	static int32 NumSevered;
	static int32 NumExploded;
	static int32 NumChunksSpawned;
	static int32 NumPartsSpawned;
};
