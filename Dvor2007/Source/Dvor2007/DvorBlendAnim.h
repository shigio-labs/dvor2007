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
protected:
 virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
 virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* Proxy) override;
};
