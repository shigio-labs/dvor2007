#pragma once
#include "CoreMinimal.h"

class UAnimSequence;
class USkeletalMeshComponent;

/**
 * Stage 40: what a furry does with its body besides walking - recorded strikes, reactions to a hit and the starts of deaths.
 * The clips are the engine mannequin's set and the two Quaternius libraries (CC0), retargeted in the editor onto every
 * species (tools/scripts/s39_retarget.py, s40_retarget.py -> /Game/Dvor2007/Anim/Lib/<species>/). A move is a clip with
 * the moments that matter marked in it; the game keeps its own timing (how long the wind-up lasts, when the blow lands)
 * and the move is stretched onto it, so the fight plays exactly as before and only looks different.
 * The animation layer (UDvorBlendAnim::Acts) lays a move over the walking body: the legs keep stepping where the body
 * really goes, the pelvis takes the crouch of the clip and the upper body is the clip.
 */
struct FDvorMove
{
	FName Name;
	UAnimSequence* Seq = nullptr;
	UAnimSequence* Next = nullptr;      // a recovery clip that follows Seq (Melee_Hook -> Melee_Hook_Rec)
	float Start = 0.f;                  // clip seconds where the move begins
	float Contact = .3f;                // clip seconds of the blow (the release of a throw)
	float End = 1.f;                    // clip seconds where it is over, counted through Seq and on into Next
	float Strike = .14f;                // the tail of the wind-up that keeps its own speed: the blow itself
	float Legs = 0.f;                   // 0: the legs keep walking under the move, 1: the whole body is the clip
	float Pelvis = .6f;                 // share of the clip's pelvis (crouch, turn) that goes into the body
	float Lean = 1.f;                   // share of the clip's bend of the back, the neck and the head; below 1 the arms move against the chest
	float Step = 50.f;                  // cm the body may step in during the wind-up
	float Reach = 60.f;                 // cm in front of the body where the striking paw is at the blow (measured per species)
	bool bAdditive = false;             // reactions: only the change against the pose the clip starts in is added
	bool IsValid() const { return Seq != nullptr; }
	float SeqLength() const;
	/** Game seconds since the move began -> clip seconds. Wind = game seconds until the blow (0: no wind-up, the clip is
	 *  simply spread over Total), Total = game seconds of the whole move. The anticipation is stretched or squeezed to fit,
	 *  the last moments before the blow keep the speed they were recorded at. */
	float ClipTime(float T, float Wind, float Total) const;
	/** The clip that plays at a clip time and the time inside it. */
	const UAnimSequence* At(float ClipSeconds, float& OutTime) const;
};

struct FDvorMoveSet
{
	FName Species;
	bool bValid = false;
	TArray<FDvorMove> Strikes;            // the blows of this species
	FDvorMove Heavy;                      // a slam from above (the bear)
	FDvorMove Throw;                      // an overhand throw (cats and their bottles)
	TArray<FDvorMove> HitLight, HitHeavy;
	FDvorMove HitHead, HitBack, Stagger, Fly;
	TArray<UAnimSequence*> DeathFront;    // hit from the front
	UAnimSequence* DeathBack = nullptr;   // hit from behind: stumbles on and folds
	UAnimSequence* DeathLeft = nullptr;
	UAnimSequence* DeathRight = nullptr;
	UAnimSequence* DeathFall = nullptr;   // thrown onto the back
};

struct FDvorMoves
{
	/** The set for the mesh on this component (loaded once per species). Null when the library has none for it. */
	static const FDvorMoveSet* Get(USkeletalMeshComponent* Comp);
	static FString Describe(const FDvorMoveSet& S);
};
