#pragma once
#include "CoreMinimal.h"

class UAnimSequence;
class USkeletalMeshComponent;

/**
 * Stage 39: the ready-motion library for the furries.
 * The recorded walk and run loops of the engine mannequin (8 directions each) are retargeted in the editor onto every
 * species (tools/scripts/s39_retarget.py -> /Game/Dvor2007/Anim/Lib/<species>/). Here they are loaded by species and
 * MEASURED on the species' own proportions: how fast the ground must pass under a clip so that the planted foot stands
 * still, how long one stride lasts and where the left foot lands. The animation layer (UDvorBlendAnim) picks and blends
 * the loops by the real speed and direction of the body, so the feet keep to the ground at any speed.
 */
struct FDvorLocoClip
{
	UAnimSequence* Seq = nullptr;
	float Length = 1.f;                      // seconds
	float Period = 1.f;                      // seconds of one stride (left foot down to left foot down)
	float Start = 0.f;                       // clip time of the first left-foot landing
	int32 Cycles = 1;                        // strides in the clip
	FVector2D Vel = FVector2D::ZeroVector;   // mesh space (x = left, y = forward), cm/s: ground speed with no foot slide at rate 1
	float Speed = 0.f, AngleDeg = 0.f;       // |Vel| and its direction: 0 forward, +90 left, 180 back
	float HipsZ = 90.f;                      // mean pelvis height over the clip
	float ToeZ = 5.f;                        // height of the toe bone while the foot stands in this clip
};

/** What makes a species move in its own way on top of the shared loops. */
struct FDvorLocoTraits
{
	float Cadence = 1.f;     // > 1: more, shorter steps at the same speed (skunk minces), < 1: fewer, longer (bear, hare)
	float HipDrop = 0.f;     // cm the pelvis rides lower (hyena keeps low)
	float Lean = 4.f;        // degrees of forward lean of the back at a full run
	float Bounce = 1.f;      // scale of the pelvis' up-and-down travel (cat and hare are springy)
	float Sway = 0.f;        // cm the pelvis shifts over the standing foot (bear waddles)
	float Roll = 0.f;        // degrees the body rolls over the standing foot
	float Widen = 0.f;       // cm each foot is set outwards
	float Flail = .5f;       // 0..1 loose arms while chasing
	float Reach = .6f;       // 0..1 arms go for the hero when close
	float GaitBias = .7f;    // < 1: breaks into a run earlier (gait weight = t^bias)
};

struct FDvorLocoSet
{
	FName Species;
	bool bValid = false;
	TArray<FDvorLocoClip> Walk, Jog;   // 8 directions each, sorted by AngleDeg
	float ToePlantZ = 4.f;             // toe bone height above the floor while the foot stands (mesh space)
	float LegLength = 66.f, ArmLength = 45.f;
	float WalkSpeed = 200.f, JogSpeed = 450.f;   // forward loops
	FDvorLocoClip Sprint;              // stage 40: a real sprint, straight ahead only (Quaternius)
	bool bSprint = false;
	FDvorLocoTraits Traits;
};

struct FDvorLoco
{
	/** Species key of a furry mesh ("fox", "bear_v2_fursuit", ...), empty for anything else. */
	static FString SpeciesOf(const USkeletalMeshComponent* Comp);
	/** Loads and measures the set for the mesh on this component (once per species). Null when the library has none for it. */
	static const FDvorLocoSet* Get(USkeletalMeshComponent* Comp);
	static FString Describe(const FDvorLocoSet& S);
};
