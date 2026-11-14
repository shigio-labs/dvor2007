#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "DvorStake.generated.h"

class ADvorCharacter;
class ADvorEnemy;
class UStaticMeshComponent;

/**
 * Stage 38 «Осиновый кол»: the author's scene between the fight in the flat and the stairwell.
 * The flat is cleared. On the landing half a floor below a furry is pasting up a notice, its back to the hero's door.
 * The hero opens his door with the chair leg in his hand and sees it over the railing: a prompt (F + the club). On F he
 * runs the two steps to the railing, vaults it, flies across the well of the stairs and comes down on the furry - the leg
 * goes into its head like a stake. The furry folds under him against the wall; he pulls at the leg twice, it stays where
 * it is; he lets go and gets up without it. The stairwell is then fought with the knife or the fists.
 * First person all the way: the camera is the scene's, the arms are the first-person arms on the leg, the body is not drawn.
 * The furry and the blood are the game's own: a real ADvorEnemy killed by a point blow (a persistent corpse of FDvorGore),
 * the leg is a prop fixed to the bone of its head.
 */
UCLASS()
class DVOR2007_API UDvorStake : public UActorComponent
{
 GENERATED_BODY()
public:
 UDvorStake();
 virtual void EndPlay(const EEndPlayReason::Type Reason) override;
 enum EPhase : uint8 { Off=0, Armed, Peek, Run, Vault, Fly, Plunge, Tug, Rise, Done };
 uint8 Phase=Off;
 float PhaseT=0.f,SceneT=0.f;
 /** The scene has the camera, the input and the hands (the hero cannot walk or strike). */
 bool Owns() const { return Phase>=Peek&&Phase<=Rise; }
 /** From the run-up on the look is the scene's too. */
 bool LookLocked() const { return Phase>=Run&&Phase<=Rise; }
 bool IsArmed() const { return Phase==Armed; }
 /** The flat is cleared: the furry is put at its notice on the landing below. False when there is nothing to do it with
  *  (no chair leg in the hero's hands, no furry to place). */
 bool Arm(ADvorCharacter* InHero);
 /** The hero has opened his door, or stands in the open doorway. */
 bool Begin();
 /** The scene was passed by (automation went straight to the stairs): the furry is taken away. */
 void Cancel();
 /** Driven by the story every frame while the scene is armed or runs. */
 void TickStake(float Dt);
 // ---- the prompt, as pictures
 int32 PromptKey=-1,PromptIcon=-1;
 float PromptRing=-1.f;
 // ---- for the automation
 float FlightSeconds=0.f,LeapCm=0.f,DropCm=0.f,TipError=-1.f,PeekSeconds=0.f,MaxSpeed=0.f;
 int32 Tugs=0,BloodBursts=0;
 bool bHit=false,bLegLeft=false,bVictimDown=false;
 /** cm between the leg left in the head and the bone of that head now (-1 when there is no leg there). */
 float LegHeadGap() const;
 TWeakObjectPtr<ADvorEnemy> Victim;
 FString VictimName;
private:
 void SetPhase(uint8 P);
 void PoseVictim(float Dt);
 void Hit();
 void Kill();
 void Finish();
 FVector VictimHead() const;
 void SetHands(const FVector& GripCam,const FQuat& PivotCam,bool bReverse,float LeftOnButt,float Weight,const FVector* LeftWorld=nullptr);
 void Say(const TCHAR* Who,const TCHAR* Text,float Sec);
 TWeakObjectPtr<ADvorCharacter> Hero;
 TWeakObjectPtr<AActor> Notice;
 UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> LegProp;
 // the path of the eyes
 FVector EyeFrom=FVector::ZeroVector,PeekEye=FVector::ZeroVector,RailEye=FVector::ZeroVector,ApexEye=FVector::ZeroVector,ImpactEye=FVector::ZeroVector,StandLoc=FVector::ZeroVector;
 FVector HeadAtHit=FVector::ZeroVector,VictimAt=FVector::ZeroVector,EyeNow=FVector::ZeroVector;
 FQuat RotFrom=FQuat::Identity,RotNow=FQuat::Identity;
 FTransform PivotInProp=FTransform::Identity;
 FVector TipInProp=FVector::ZeroVector;
 float FlyLen=.62f,FlyUp=0.f,Fold=0.f,TugNow=0.f,Sag=0.f,Shake=0.f;
 double StopUntil=0.;
 bool bStop=false,bSelfPaced=true,bSlow=false;
 uint32 Cues=0;
 bool Cue(int32 Bit,float At){if(PhaseT>=At&&!(Cues&(1u<<Bit))){Cues|=1u<<Bit;return true;}return false;}
};
