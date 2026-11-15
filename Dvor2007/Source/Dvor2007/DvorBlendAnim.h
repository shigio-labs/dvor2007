#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "DvorBlendAnim.generated.h"

/** Native two-source animation graph for generated rigs. Changes crossfade, never reset a running loop. */
UCLASS(Transient)
class DVOR2007_API UDvorBlendAnim : public UAnimInstance
{
 GENERATED_BODY()
public:
 UDvorBlendAnim();
 void PlayClip(UAnimSequence* Clip,bool Loop=true,float Rate=1.f,float Blend=.18f,bool Restart=false,float Start=0.f);
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> Requested;
 float StartSeconds=0.f;
 bool Looping=true;float Speed=1.f,BlendSeconds=.18f;int32 Serial=0;
 /** Optional two-bone hand IK after the clip (generated 24-bone rigs: LeftArm/LeftForeArm/LeftHand and Right*).
  *  Component space. The elbow keeps the bend direction of the clip unless a pole is given. Side 0 = left, 1 = right. */
 struct FHandGoal { FVector Target=FVector::ZeroVector; FVector Pole=FVector::ZeroVector; FVector Aim=FVector::ZeroVector; FQuat Rot=FQuat::Identity; float Alpha=0.f; bool bPole=false,bRot=false,bAim=false; };
 FHandGoal HandGoals[2];
 /** Aim: component-space direction the hand (fingers) should point; the wrist turns from the forearm line onto it. */
 void SetHandGoal(int32 Side,const FVector& Target,float Alpha,const FVector* Pole=nullptr,const FQuat* Rot=nullptr,const FVector* Aim=nullptr);
 void ClearHandGoals(){HandGoals[0].Alpha=HandGoals[1].Alpha=0.f;}
 /** Optional head look-at (component space): neck 40% + head 60%, limited to 70 degrees. Uses Head -> headfront as the face axis. */
 FVector LookTarget=FVector::ZeroVector;float LookAlpha=0.f;
 float LookNeckWeight=.4f,LookLimitDegrees=70.f;
 /** Optional body bend (component space): Spine02/Spine01/Spine rotate 45/33/22% of BendDegrees so the torso leans
  *  toward BendForward (applied before the hand IK and the head look). Used for staged poses (bent over, leaning in). */
 FVector BendForward=FVector::ZeroVector;float BendDegrees=0.f,BendAlpha=0.f;
 /** Stage 35 flinch (component space): the torso and the head snap along FlinchDir by FlinchDeg (spring-driven by the owner). */
 FVector FlinchDir=FVector::ZeroVector;float FlinchDeg=0.f;
 /** Stage 36: a severed bone keeps its reference pose relative to its parent, so the skin around the cut stops deforming
  *  and the meat cap on the stump fits. */
 void AddSeveredBone(FName Bone);
 /** Stage 37: extra turns of single bones after the clip (component-space axis through the bone's own joint, degrees).
  *  Listed parents first; the children follow. Seats the hero's own body on the edge of the bed (thighs, shins). */
 struct FBoneTurn { FName Bone; FVector Axis=FVector::ForwardVector; float Deg=0.f; };
 TArray<FBoneTurn> Turns;
 void SetTurns(const TArray<FBoneTurn>& T){Turns=T;}
 void ClearTurns(){Turns.Reset();}
 /** Last evaluated component-space hand positions (for props that must follow the hand). */
 FVector HandCS[2]={FVector::ZeroVector,FVector::ZeroVector};

 // ---------------------------------------------------------------- stage 39: the locomotion layer
 /** Gives the body its measured walk and run loops (FDvorLoco::Get) and the standing loop they fade into.
  *  The seed spreads the bodies of a crowd over the stride so nobody steps in time with his neighbour. */
 void SetLocomotion(const struct FDvorLocoSet* Set,UAnimSequence* Idle,int32 Seed);
 /** Call every tick while the body should move by itself: ground velocity in mesh space (x = left, y = forward, cm/s).
  *  The layer takes over from the clip players with a crossfade; any PlayClip() hands the body back to them. */
 void DriveLocomotion(const FVector2D& MeshVel,float Blend=.22f){bLoco=LocoSet!=nullptr;LocoVel=MeshVel;LocoBlend=Blend;}
 bool IsLocomotion() const {return bLoco;}
 const struct FDvorLocoSet* LocoSet=nullptr;
 UPROPERTY(Transient) TObjectPtr<UAnimSequence> LocoIdle;
 bool bLoco=false;FVector2D LocoVel=FVector2D::ZeroVector;float LocoBlend=.22f;int32 LocoSeed=0;
 /** Shaping by the owner: side tilt into a turn (degrees, + = to the left), frenzy 0..1 (loose arms, harder lean),
  *  arms going for a point (component space) and the ground under each foot against the body's own floor (cm, 0 left 1 right). */
 float LocoTilt=0.f,LocoFrenzy=0.f,LocoReachAlpha=0.f;FVector LocoReach=FVector::ZeroVector;float LocoGround[2]={0.f,0.f};
 /** Head follows a point while chasing; a staged LookAlpha wins over it. */
 FVector ChaseLook=FVector::ZeroVector;float ChaseLookAlpha=0.f;
 /** Read back (last evaluated frame): stride play rate, stride length scale, share of the run 0..1, share of moving 0..1,
  *  the speed at which the blended loops do not slide, the stride phase 0..1 (0 = left foot lands). */
 float LocoRate=1.f,LocoStride=1.f,LocoGait=0.f,LocoMove=0.f,LocoNatural=0.f,LocoPhase=0.f,LocoWeight=0.f;
 /** Foot lock: the pace trim that keeps the standing feet in place, how many times a foot was planted and how many times
  *  the lock had to let go because the leg would have been pulled too far. */
 float LocoTrim=1.f;int32 LocoLocks=0,LocoBreaks=0;
 /** Stage 40: share of the sprint loop 0..1 (straight ahead, above the run). */
 float LocoSprint=0.f;
 /** Test: no sprint loop, the charge runs on the stretched run as in stage 39 (dvor.anim.sprint 0). */
 bool bLocoNoSprint=false;

 // ---------------------------------------------------------------- stage 40: the action layer
 /** A recorded move laid over whatever the body is doing (FDvorMove). Slot 0 is the move of this moment, slot 1 the one it
  *  replaced, fading out. Seq at Time (seconds), Weight 0..1 (a reaction may go a little above 1: a harder jolt).
  *  Legs 0: the legs stay as they are and only bend to keep the feet where they stand, 1: the whole body is the clip.
  *  Pelvis: share of the clip's pelvis (crouch, turn) that goes into the body. Lean: share of its bend of the back.
  *  Additive: only what differs from the clip's own pose at RefTime is added (hit reactions). */
 struct FAct { const UAnimSequence* Seq=nullptr; float Time=0.f,Weight=0.f,Legs=0.f,Pelvis=.6f,Lean=1.f,RefTime=0.f; bool bAdditive=false; };
 FAct Acts[2];
 void ClearActs(){Acts[0]=FAct();Acts[1]=FAct();}
protected:
 virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
 virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
};
