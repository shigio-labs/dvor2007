#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorPedestrian.generated.h"

class UCapsuleComponent;
class USkeletalMeshComponent;
class UAnimSequence;
class USkeletalMesh;

/**
 * Courtyard pedestrian: capsule + skeletal mesh (UE template mannequin, PLACEHOLDER art) playing walk/idle loops.
 * Kinematic patrol along PatrolPoints (world space, ping-pong unless bLoop), ground-following,
 * waits for the player / cars ahead, turns back when bumped into something for too long.
 */
UCLASS()
class DVOR2007_API ADvorPedestrian : public AActor
{
	GENERATED_BODY()
public:
	ADvorPedestrian();
	virtual void Tick(float DeltaSeconds) override;
	virtual void OnConstruction(const FTransform& Xf) override;

	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") TArray<FVector> PatrolPoints;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") bool bLoop = false;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float WalkSpeed = 150.f;
	/** Root speed of WalkAnim at play rate 1 (MF_Unarmed_Walk_Fwd: 450 cm / 1.5 s). */
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float AnimWalkSpeed = 300.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float PauseMin = 2.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float PauseMax = 6.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") int32 Seed = 1;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") TObjectPtr<UAnimSequence> WalkAnim;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") TObjectPtr<UAnimSequence> IdleAnim;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") TObjectPtr<USkeletalMesh> BodyMesh;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") FLinearColor Tint = FLinearColor(0.06f, 0.06f, 0.065f);
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") FLinearColor Tint2 = FLinearColor(0.03f, 0.03f, 0.03f);

	float GetTravelled() const { return Travelled; }
	int32 GetStuckCount() const { return StuckCount; }
	FString GetState() const { return State; }
	bool IsWalkingAnim() const { return bWalkingAnim; }
	/** Stage 42: runs for his life - no pause before the first step, no waiting for the player or for cars, quick turns,
	 *  a side-step round whoever stands in the way. */
	void StartFlee() { bFlee = true; PauseT = 0.f; WaitT = 0.f; BlockT = 0.f; }
	bool IsFleeing() const { return bFlee; }

	/** Hit by a car (stage 14): ragdoll on the physics asset (kinematic tumble if there is none), stops patrolling,
	 *  comes back at the first patrol point after RecoverSeconds (when the player is not right next to it). VelocityChange in cm/s. */
	UFUNCTION(BlueprintCallable, Category = "Dvor|Ped") void Knockdown(FVector VelocityChange);
	/** Stage 16: knockdown with an explicit tumble (deg/s), used by the car for the comic launch. */
	void KnockdownSpin(FVector VelocityChange, FVector SpinDeg);
	/** Body mesh (ragdoll root when down): blood pool / decals follow it. */
	USceneComponent* GetBodyComp() const;
	UFUNCTION(BlueprintCallable, Category = "Dvor|Ped") bool IsDown() const { return bDown; }
	int32 GetDownCount() const { return DownCount; }
	bool IsRagdoll() const { return bRagdoll; }
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") float RecoverSeconds = 14.f;
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") bool bAllowRagdoll = true;
	/** Stage 35: the body never gets up and never disappears; once the ragdoll settles it is frozen (no physics step, no
	 *  animation, no bone refresh, no tick) and only drawn. A car or a kick wakes it up again (WakeCorpse). */
	UPROPERTY(EditAnywhere, Category = "Dvor|Ped") bool bPersistentCorpse = false;
	bool IsCorpseFrozen() const { return bCorpseFrozen; }
	void FreezeCorpse();
	void WakeCorpse();
	/** Stage 40: for the first moments of a ragdoll the joints still try to follow the animation that plays on (the start of
	 *  a recorded death), then the body goes limp. Strength and damping of the joint motors; both fade to nothing. */
	void StartDeathMotors(float Seconds, float Spring, float Damping);
	bool IsMotorDeath() const { return MotorLen > 0.f; }
	/** The fastest any part of the falling body went (cm/s) and how high its pelvis lies over the floor it stood on. */
	float MaxFallSpeed = 0.f, DeathFloorZ = 0.f;
	float CorpseHipHeight() const;
	/** Stage 36: a bullet or a blow into the dead body. It twitches and bleeds; enough damage to a limb or the head takes it off
	 *  (FDvorDismember). Kind: 0 blunt, 1 bullet, 2 blade, 3 heavy blunt. False when the body is not a corpse. */
	bool CorpseHit(const FHitResult& Hit, const FVector& HitDir, float Damage, int32 Kind);
	uint32 SeveredMask = 0;
	float PartDamage[9] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	int32 CorpseHits = 0;
	/** Cut planes of the body material, one slot per limb (see M_FurCut). */
	FLinearColor CutA[5] = { FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0) };
	FLinearColor CutB[5] = { FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0), FLinearColor(0, 0, 0, 0) };
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> CutMid;
	UPROPERTY(Transient) TArray<TObjectPtr<class UDvorStumpComponent>> Stumps;

protected:
	virtual void BeginPlay() override;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Body;

	int32 Idx = 1, Dir = 1, StuckCount = 0;
	float PauseT = 0.f, BlockT = 0.f, WaitT = 0.f, GroundT = 0.f, GroundZ = 0.f, Yaw = 0.f, Travelled = 0.f;
	FString State = TEXT("init");
	bool bWalkingAnim = false, bAnimSet = false, bGathered = false, bFlee = false;
	FRandomStream Rng;
	TArray<TWeakObjectPtr<AActor>> Cars, Peds;
	void SetWalking(bool bWalk);
	bool Blocked(const FVector& Fwd) const;
	void Advance(bool bArrived);
	void TraceGround(const FVector& P);

	bool bDown = false, bRagdoll = false, bCorpseFrozen = false;
	float StillT = 0.f;
	float MotorT = 0.f, MotorLen = 0.f, MotorSpring = 0.f, MotorDamp = 0.f;
	void StopDeathMotors();
	int32 DownCount = 0;
	float DownT = 0.f, LieA = 0.f;
	FVector TumbleVel = FVector::ZeroVector, HomeLoc = FVector::ZeroVector;
	FTransform BodyRel0 = FTransform::Identity;
	void TickDown(float Dt);
	void Recover();
};
