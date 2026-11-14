#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "DvorKnockable.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/**
 * Stage 16: physics stand-in for a level prop (bin, bench, fence segment, bottle, tyre...).
 * Built at runtime by ADvorWorldSetup from a static mesh component (the original is hidden and loses collision),
 * so level designers only tag actors "Knockable" (or "NoKnock" to opt out) and never need simple collision on the mesh:
 * the body is a box fitted to the mesh bounds. Object type PhysicsBody: the arcade car ignores it in its sweep and pushes it
 * with an explicit velocity change instead (ADvorDrivableCar::PushProps); the player capsule blocks it and kicks light ones.
 */
UCLASS()
class DVOR2007_API ADvorKnockable : public AActor
{
	GENERATED_BODY()
public:
	ADvorKnockable();
	UPROPERTY(VisibleAnywhere) TObjectPtr<UBoxComponent> Body;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;

	/** Copy mesh/materials/transform of Src (call between SpawnActorDeferred and FinishSpawning). */
	void SetupFrom(UStaticMeshComponent* Src, float MassKg);
	/** Spawn transform for a stand-in of Src (bounds centre, lifted 1 cm, source rotation). */
	static FTransform SpawnXf(const UStaticMeshComponent* Src);
	/** After FinishSpawning: start simulating (asleep) and hide the source. */
	void Activate();
	/** Before Activate: true if the stand-in rests on the ground (gap <= 6 cm) and does not interpenetrate other blocking geometry.
	 *  Props placed inside fences / floating / on shelves stay static (the original keeps its collision). */
	bool ValidatePlacement(FString* Why = nullptr) const;
	/** Velocity change push with a per-object cooldown (s). Returns false while cooling down. */
	bool Push(const FVector& DeltaV, const FVector& AngDeltaDeg, double Now, float Cooldown);
	float GetDisplacement() const;
	/** Perf: until the body first wakes, the original (static, cached shadows/Nanite) mesh keeps rendering and the movable copy stays hidden. */

 virtual void Tick(float Dt) override;
 bool CanCarry() const;
 void SetHeld(AActor* Holder);
 void Throw(AActor* Thrower,const FVector& Velocity);
 void Impact(const FHitResult& Hit,const FVector& Velocity);
 bool IsBroken() const {return bBroken;}
 bool IsHeld() const {return Holder.IsValid();}
 int32 ImpactHits=0;
 TWeakObjectPtr<AActor> Holder,ThrowOwner;
 float FlightTime=0.f,Integrity=100.f;
 FVector PreviousVelocity=FVector::ZeroVector,PreviousPosition=FVector::ZeroVector;
 UFUNCTION() void OnBodyHit(UPrimitiveComponent* Comp,AActor* Other,UPrimitiveComponent* OtherComp,FVector Impulse,const FHitResult& Hit);
 void Reveal();
	bool IsRevealed() const { return bRevealed; }
	float GetMass() const { return Mass; }
	FString GetOrigLabel() const { return OrigLabel; }
	/** Stage 37: the level actor this stand-in replaced (its tags say what the thing is: a small joy, a story prop). */
	AActor* GetSourceActor() const;
	int32 GetHits() const { return Hits; }

protected:
	TWeakObjectPtr<UStaticMeshComponent> Source;
	FString OrigLabel;
	FVector HomeLoc = FVector::ZeroVector;
	float Mass = 10.f;
	double LastPush = -100.0;
	int32 Hits = 0;
	bool bRevealed = false;
	bool bBreakable = false, bBroken = false;
	void BreakApart(const FVector& Velocity);
	UFUNCTION() void OnBodyWake(UPrimitiveComponent* Comp, FName Bone);
};
